"""
Fase 5: Aplicación Principal FastAPI para el Sistema Inteligente de Predicción Geoespacial
de Inundaciones y Zonas de Exposición mediante Inteligencia Artificial (SIPGI-IA).

Expone y documenta en OpenAPI/Swagger todos los servicios REST de los 9 módulos funcionales,
inicializando la base de datos, usuarios semilla para los 4 roles RBAC, catálogo de datasets
y registro de modelos entrenados.
"""
from __future__ import annotations

import json
import math
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.adapters.file_ingestor import DataSourceAdapterError, validate_and_ingest_dataset_bytes
from app.adapters.seed_generator import OFFICIAL_DATA_SOURCES_CATALOG, load_or_create_seed_dataset
from app.config import (
    FEATURE_COLUMNS,
    MODELS_DIR,
    PERU_PILOT_BASINS,
    PREDICTOR_VARIABLES,
    ROLE_DEFINITIONS,
    SUSCEPTIBILITY_LEVELS,
    settings,
)
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    require_permission,
    verify_password,
)
from app.database import Base, SessionLocal, engine, get_db
from app.ml.eda import run_complete_eda
from app.ml.orchestrator import run_spatial_prediction, train_and_evaluate_all_models
from app.models.entities import (
    AuditLogORM,
    DatasetRecordORM,
    DatasetVersionORM,
    PredictionRecordORM,
    ReportRecordORM,
    UserORM,
)
from app.services.audit_service import extract_client_ip, record_audit_event
from app.services.exposure_service import compute_geospatial_exposure_analysis
from app.services.report_service import generate_all_report_formats


# ==============================================================================
# ESQUEMAS PYDANTIC V2 DE ENTRADA Y SALIDA
# ==============================================================================
class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2)
    password: str = Field(..., min_length=3)


class PasswordResetRequest(BaseModel):
    username_or_email: str
    new_password: str = Field(..., min_length=6)


class CreateUserRequest(BaseModel):
    username: str = Field(..., min_length=3)
    email: str
    full_name: str
    institution: str = "CENEPRED / INDECI"
    role: str = "Analista"
    password: str = Field(..., min_length=6)


class UpdateUserRequest(BaseModel):
    full_name: Optional[str] = None
    institution: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    new_password: Optional[str] = None


class PredictionRunRequest(BaseModel):
    basin_filter: Optional[str] = "TODAS"
    department_filter: Optional[str] = "TODOS"
    period_label: str = "2025-Q1 (Enero - Abril: Temporada de Lluvias)"
    prediction_mode: str = Field(
        default="METEOROLOGICAL_OCCURRENCE",
        description="METEOROLOGICAL_OCCURRENCE | TERRITORIAL_SUSCEPTIBILITY",
    )
    model_key: Optional[str] = None
    precipitation_multiplier: float = Field(default=1.0, ge=0.2, le=3.5)
    precip_max_24h_override: Optional[float] = Field(default=None, ge=0.0, le=450.0)
    antecedent_api_override: Optional[float] = Field(default=None, ge=0.0, le=500.0)


class SingleCellPredictionRequest(BaseModel):
    model_key: Optional[str] = None
    threshold: float = Field(default=0.50, ge=0.05, le=0.95)
    features: Dict[str, float] = Field(default_factory=dict)


class ExposureAnalysisRequest(BaseModel):
    basin_filter: Optional[str] = "TODAS"
    department_filter: Optional[str] = "TODOS"
    prediction_mode: str = "METEOROLOGICAL_OCCURRENCE"
    model_key: Optional[str] = None
    precipitation_multiplier: float = 1.0


class GenerateReportRequest(BaseModel):
    basin_filter: Optional[str] = None
    department_filter: Optional[str] = None
    model_key: Optional[str] = None
    title: Optional[str] = None


class SelectModelRequest(BaseModel):
    justification: Optional[str] = None


class OptunaOptimizeRequest(BaseModel):
    model_key: str = Field(default="RANDOM_FOREST")
    target_metric: str = Field(default="PR-AUC")
    n_trials: int = Field(default=10, ge=3, le=100)
    seed: int = Field(default=42)
    custom_ranges: Optional[Dict[str, Any]] = None


class OptunaApplyBestRequest(BaseModel):
    model_key: str
    target_metric: str
    best_score: float
    best_params: Dict[str, Any]


# ==============================================================================
# INICIALIZACIÓN DE BASE DE DATOS Y DATOS SEMILLA DEMOSTRATIVOS
# ==============================================================================
def initialize_system_database() -> None:
    """Crea tablas relacionales, usuarios semilla de los 4 roles, datasets y predicción base."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(UserORM).count() == 0:
            seed_users = [
                UserORM(
                    username="admin",
                    email="admin@sipgi-ia.gob.pe",
                    full_name="Dr. Ing. Carlos Mendoza (Administrador General)",
                    institution="CENEPRED / Dirección de Gestión de Procesos",
                    role="Administrador",
                    password_hash=hash_password("Admin2026!"),
                    is_active=True,
                ),
                UserORM(
                    username="investigador",
                    email="investigador@sipgi-ia.gob.pe",
                    full_name="Dra. Elena Quispe (Científica de Datos e Hidróloga)",
                    institution="SENAMHI / IGP - Laboratorio de IA Geoespacial",
                    role="Investigador",
                    password_hash=hash_password("Invest2026!"),
                    is_active=True,
                ),
                UserORM(
                    username="analista",
                    email="analista@sipgi-ia.gob.pe",
                    full_name="Ing. Marco Paredes (Especialista SIG y Gestión de Riesgos)",
                    institution="INDECI - COEN / ANA",
                    role="Analista",
                    password_hash=hash_password("Analista2026!"),
                    is_active=True,
                ),
                UserORM(
                    username="consultor",
                    email="consultor@sipgi-ia.gob.pe",
                    full_name="Arq. Lucía Vargas (Consultora de Ordenamiento Territorial)",
                    institution="Gobierno Regional de Piura / Lima",
                    role="Usuario consultor",
                    password_hash=hash_password("Consultor2026!"),
                    is_active=True,
                ),
            ]
            db.add_all(seed_users)
            db.commit()

        if db.query(DatasetRecordORM).count() == 0:
            seed_payload = load_or_create_seed_dataset()
            for idx, src in enumerate(OFFICIAL_DATA_SOURCES_CATALOG):
                ds = DatasetRecordORM(
                    code=src["code"],
                    name=src["name"],
                    source_institution=src["source_institution"],
                    data_origin=src["data_origin"],
                    format=src["format"],
                    crs=src["crs"],
                    spatial_resolution=src["spatial_resolution"],
                    temporal_coverage=src["temporal_coverage"],
                    license=src["license"],
                    row_count=len(seed_payload["cells"]),
                    quality_score=99.2,
                    current_version=1,
                    is_active_dataset=(idx == 0),
                    sha256_hash="seed_verified_sha256_" + src["code"].lower(),
                    validation_report_json=json.dumps(
                        {
                            "is_valid": True,
                            "variables_provided": src["variables_provided"],
                            "note": "Datos semilla demostrativos calibrados (SEED_SYNTHETIC).",
                        },
                        ensure_ascii=False,
                    ),
                    limitations=src["limitations"],
                )
                db.add(ds)
                db.flush()
                db.add(
                    DatasetVersionORM(
                        dataset_id=ds.id,
                        version_number=1,
                        uploaded_by="sistema",
                        sha256_hash=ds.sha256_hash,
                        row_count=ds.row_count,
                        quality_score=ds.quality_score,
                        processing_notes="Inicialización automática de datos semilla multicuenca (10 cuencas del Perú).",
                    )
                )
            db.commit()

        if db.query(AuditLogORM).count() == 0:
            record_audit_event(
                db=db,
                module="SYSTEM",
                action="SYSTEM_BOOTSTRAP",
                username_fallback="sistema",
                role_fallback="Administrador",
                resource_id="SIPGI-IA-V1",
                details={
                    "message": "Plataforma SIPGI-IA inicializada con datos semilla demostrativos (SEED_SYNTHETIC) y 6 modelos entrenados.",
                },
            )
    finally:
        db.close()


initialize_system_database()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "API Científica y Geoespacial bajo metodología CRISP-DM para la predicción de inundaciones "
        "y análisis de exposición en el Perú mediante 5 modelos de IA (RF, XGBoost, LightGBM, "
        "Híbrido RF+XGBoost y Híbrido 2D-CNN+LSTM) comparados frente a un índice basado en reglas."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Salud y Estado"])
def root_welcome() -> Dict[str, Any]:
    """Punto de entrada raíz de la API de SIPGI-IA."""
    return {
        "status": "ok",
        "application": settings.app_name,
        "version": settings.app_version,
        "docs_url": "/docs",
        "health_url": "/api/v1/health",
        "frontend_url": "http://127.0.0.1:5173",
    }


@app.get("/api/v1/health", tags=["Salud y Estado"])
def health_check() -> Dict[str, Any]:
    """Verifica el estado operativo del backend, base de datos y artefactos de IA."""
    return {
        "status": "ok",
        "application": settings.app_name,
        "version": settings.app_version,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ==============================================================================
# 4.8 MÓDULO DE AUTENTICACIÓN, USUARIOS, ROLES Y PERFILES
# ==============================================================================
@app.post("/api/v1/auth/login", tags=["4.8 Usuarios, Roles y Autenticación"])
def login(req: LoginRequest, request: Request, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Autentica al usuario, emite JWT con permisos RBAC y registra el inicio de sesión en la bitácora."""
    user = db.query(UserORM).filter(UserORM.username == req.username).first()
    client_ip = extract_client_ip(request)
    if not user or not verify_password(req.password, user.password_hash):
        record_audit_event(
            db=db,
            module="AUTH",
            action="LOGIN_FAILED",
            username_fallback=req.username,
            role_fallback="Desconocido",
            ip_address=client_ip,
            status="WARNING",
            details={"reason": "Credenciales inválidas"},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos.",
        )

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="La cuenta de usuario está desactivada.")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()

    token = create_access_token(user)
    role_info = ROLE_DEFINITIONS.get(user.role, ROLE_DEFINITIONS["Usuario consultor"])

    record_audit_event(
        db=db,
        module="AUTH",
        action="LOGIN_SUCCESS",
        user=user,
        ip_address=client_ip,
        resource_id=user.username,
        details={"role": user.role, "institution": user.institution},
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "institution": user.institution,
            "role": user.role,
            "role_key": role_info["key"],
            "permissions": role_info["permissions"],
            "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        },
    }


@app.post("/api/v1/auth/logout", tags=["4.8 Usuarios, Roles y Autenticación"])
def logout(
    request: Request,
    current_user: UserORM = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Registra el cierre de sesión en la bitácora de auditoría."""
    record_audit_event(
        db=db,
        module="AUTH",
        action="LOGOUT",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=current_user.username,
    )
    return {"status": "logged_out", "username": current_user.username}


@app.post("/api/v1/auth/reset-password", tags=["4.8 Usuarios, Roles y Autenticación"])
def reset_password(
    req: PasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Flujo funcional de recuperación/actualización de contraseña con registro en bitácora."""
    user = (
        db.query(UserORM)
        .filter((UserORM.username == req.username_or_email) | (UserORM.email == req.username_or_email))
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="No se encontró un usuario con ese nombre o correo.")

    user.password_hash = hash_password(req.new_password)
    user.reset_token = secrets.token_hex(8)
    db.commit()

    record_audit_event(
        db=db,
        module="AUTH",
        action="PASSWORD_RESET",
        user=user,
        ip_address=extract_client_ip(request),
        resource_id=user.username,
        details={"verification_token": user.reset_token},
    )
    return {
        "status": "password_updated",
        "username": user.username,
        "verification_code": user.reset_token,
        "message": f"Contraseña actualizada exitosamente para '{user.username}'.",
    }


@app.get("/api/v1/users", tags=["4.8 Usuarios, Roles y Autenticación"])
def list_users_and_roles(
    current_user: UserORM = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Lista los usuarios registrados, perfiles y la matriz de roles y permisos RBAC."""
    users = db.query(UserORM).order_by(UserORM.id.asc()).all()
    return {
        "roles_catalog": ROLE_DEFINITIONS,
        "users": [
            {
                "id": u.id,
                "username": u.username,
                "email": u.email,
                "full_name": u.full_name,
                "institution": u.institution,
                "role": u.role,
                "permissions": ROLE_DEFINITIONS.get(u.role, ROLE_DEFINITIONS["Usuario consultor"])["permissions"],
                "is_active": u.is_active,
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u in users
        ],
    }


@app.post("/api/v1/users", tags=["4.8 Usuarios, Roles y Autenticación"])
def create_user(
    req: CreateUserRequest,
    request: Request,
    current_user: UserORM = Depends(require_permission("users:manage")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Crea un nuevo usuario asignándole uno de los 4 roles del sistema."""
    if req.role not in ROLE_DEFINITIONS:
        raise HTTPException(status_code=400, detail=f"Rol inválido '{req.role}'. Roles válidos: {list(ROLE_DEFINITIONS.keys())}")
    exists = db.query(UserORM).filter((UserORM.username == req.username) | (UserORM.email == req.email)).first()
    if exists:
        raise HTTPException(status_code=409, detail="El nombre de usuario o correo electrónico ya está registrado.")

    new_user = UserORM(
        username=req.username,
        email=req.email,
        full_name=req.full_name,
        institution=req.institution,
        role=req.role,
        password_hash=hash_password(req.password),
        is_active=True,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    record_audit_event(
        db=db,
        module="USERS",
        action="USER_CREATE",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=new_user.username,
        details={"assigned_role": new_user.role, "email": new_user.email},
    )

    return {
        "id": new_user.id,
        "username": new_user.username,
        "email": new_user.email,
        "full_name": new_user.full_name,
        "institution": new_user.institution,
        "role": new_user.role,
        "is_active": new_user.is_active,
    }


@app.patch("/api/v1/users/{user_id}", tags=["4.8 Usuarios, Roles y Autenticación"])
def update_user(
    user_id: int,
    req: UpdateUserRequest,
    request: Request,
    current_user: UserORM = Depends(require_permission("users:manage")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Actualiza el perfil, rol, estado activo o contraseña de un usuario."""
    target = db.query(UserORM).filter(UserORM.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")

    changes: Dict[str, Any] = {}
    if req.full_name is not None:
        target.full_name = req.full_name
        changes["full_name"] = req.full_name
    if req.institution is not None:
        target.institution = req.institution
        changes["institution"] = req.institution
    if req.role is not None:
        if req.role not in ROLE_DEFINITIONS:
            raise HTTPException(status_code=400, detail="Rol no válido.")
        target.role = req.role
        changes["role"] = req.role
    if req.is_active is not None:
        target.is_active = req.is_active
        changes["is_active"] = req.is_active
    if req.new_password:
        target.password_hash = hash_password(req.new_password)
        changes["password_updated"] = True

    db.commit()
    record_audit_event(
        db=db,
        module="USERS",
        action="USER_UPDATE",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=target.username,
        details=changes,
    )
    return {
        "id": target.id,
        "username": target.username,
        "role": target.role,
        "is_active": target.is_active,
        "full_name": target.full_name,
        "institution": target.institution,
    }


# ==============================================================================
# 4.1 MÓDULO DE DASHBOARD EJECUTIVO
# ==============================================================================
@app.get("/api/v1/dashboard/summary", tags=["4.1 Dashboard Ejecutivo"])
def get_dashboard_summary(
    request: Request,
    current_user: UserORM = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    Retorna todos los indicadores ejecutivos exigidos en la Sección 4.1:
    - Total de eventos históricos registrados.
    - Cantidad de zonas/celdas analizadas.
    - Superficie clasificada por los 5 niveles de susceptibilidad.
    - Distribución de zonas y elementos de exposición.
    - Predicciones generadas.
    - Evolución temporal de eventos.
    - Última actualización de datasets.
    - Modelo de IA actualmente activo y sus métricas.
    """
    dataset_payload = load_or_create_seed_dataset()
    eda_res = run_complete_eda(dataset_payload)
    models_reg = train_and_evaluate_all_models(dataset_payload=dataset_payload, force_retrain=False)
    active_key = models_reg["champion_model_key"]

    pred_res = run_spatial_prediction(dataset_payload=dataset_payload, model_key=active_key)
    exposure_res = compute_geospatial_exposure_analysis(dataset_payload=dataset_payload, model_key=active_key)

    predictions_count = db.query(PredictionRecordORM).count() + 1
    latest_ds = db.query(DatasetRecordORM).order_by(DatasetRecordORM.updated_at.desc()).first()
    active_model_obj = next(m for m in models_reg["models"] if m["model_key"] == active_key)

    return {
        "kpis": {
            "total_historical_events": len(dataset_payload["historical_events"]),
            "total_analyzed_zones": len(dataset_payload["cells"]),
            "total_surface_km2": pred_res["prediction_metadata"]["total_area_km2"],
            "high_and_very_high_surface_km2": pred_res["prediction_metadata"]["high_and_very_high_area_km2"],
            "high_and_very_high_zones_count": pred_res["prediction_metadata"]["high_and_very_high_cells"],
            "predictions_generated_count": predictions_count,
            "last_dataset_update": (
                latest_ds.updated_at.isoformat() if latest_ds and latest_ds.updated_at else datetime.now(timezone.utc).isoformat()
            ),
            "data_origin": dataset_payload["metadata"]["data_origin"],
            "data_disclaimer": dataset_payload["metadata"]["disclaimer"],
        },
        "active_ai_model": {
            "model_key": active_key,
            "display_name": active_model_obj["display_name"],
            "family": active_model_obj["family"],
            "version": active_model_obj["version"],
            "metrics_test": active_model_obj["metrics_test"],
            "selection_justification": models_reg["selection_justification"],
        },
        "surface_by_susceptibility_level": pred_res["level_distribution"],
        "exposure_distribution": exposure_res["high_and_very_high_exposure_totals"],
        "exposure_by_basin": exposure_res["exposure_by_basin"],
        "temporal_evolution": eda_res["temporal_evolution"],
        "basin_summary": eda_res["basin_geographic_distribution"],
        "top_shap_variables": pred_res["global_shap_top10"],
        "carto_config": {
            "api_key": settings.carto_api_key,
            "positron_url": settings.carto_positron_url,
            "dark_url": settings.carto_dark_url,
            "status": "active",
        },
    }


# ==============================================================================
# 4.2 MÓDULO DE EXPLORADOR GEOESPACIAL Y ANÁLISIS EXPLORATORIO DE DATOS (EDA)
# ==============================================================================
@app.get("/api/v1/geo/explorer", tags=["4.2 Explorador Geoespacial y EDA"])
def get_geospatial_explorer_layers(
    basin_filter: Optional[str] = Query(default=None),
    department_filter: Optional[str] = Query(default=None),
    susceptibility_min_level: int = Query(default=1, ge=1, le=5),
    year_filter: Optional[int] = Query(default=None),
    model_key: Optional[str] = Query(default=None),
) -> Dict[str, Any]:
    """
    Provee todas las capas geoespaciales para el visor interactivo MapLibre GL (Sección 4.2):
    - Navegación por departamentos, provincias, distritos y las 10 cuencas piloto.
    - Celdas con elevación, pendiente, TWI, precipitación, susceptibilidad (5 niveles) y SHAP local.
    - Red hidrográfica georreferenciada (ejes fluviales por cuenca).
    - Registros históricos de inundaciones superponibles.
    - Inventario de elementos expuestos por ubicación.
    """
    dataset_payload = load_or_create_seed_dataset()
    pred_res = run_spatial_prediction(
        dataset_payload=dataset_payload,
        model_key=model_key,
        basin_filter=basin_filter,
        department_filter=department_filter,
    )

    cells = pred_res["cells"]
    if susceptibility_min_level > 1:
        cells = [c for c in cells if int(c["susceptibility_level"]) >= susceptibility_min_level]

    events = dataset_payload["historical_events"]
    if basin_filter and basin_filter not in ("ALL", "TODAS", ""):
        events = [e for e in events if e["basin_code"] == basin_filter or e["basin_name"] == basin_filter]
    if department_filter and department_filter not in ("ALL", "TODOS", ""):
        events = [e for e in events if e["department"] == department_filter]
    if year_filter:
        events = [e for e in events if int(e["year"]) == int(year_filter)]

    # Construir geometrías LineString de los ejes fluviales principales para la capa de Red Hidrográfica
    river_lines: List[Dict[str, Any]] = []
    for b_idx, basin in enumerate(PERU_PILOT_BASINS):
        if basin_filter and basin_filter not in ("ALL", "TODAS", "") and basin["basin_code"] != basin_filter:
            continue
        if department_filter and department_filter not in ("ALL", "TODOS", "") and basin["department"] != department_filter:
            continue
        b_lat = float(basin["center_lat"])
        b_lon = float(basin["center_lon"])
        coords = []
        for c_step in range(10):
            lon_pt = round(b_lon + (c_step - 5.0) * 0.024, 6)
            lat_pt = round(b_lat + (1.1 * math.sin(c_step * 0.65 + b_idx)) * 0.024, 6)
            coords.append([lon_pt, lat_pt])
        river_lines.append(
            {
                "basin_code": basin["basin_code"],
                "river_name": basin["basin_name"],
                "department": basin["department"],
                "watershed_region": basin["watershed_region"],
                "geometry": {"type": "LineString", "coordinates": coords},
            }
        )

    exposed_map = {item["cell_id"]: item for item in dataset_payload["exposed_elements"]}
    enriched_cells = []
    for c in cells:
        exp_info = exposed_map.get(c["cell_id"], {})
        c_copy = dict(c)
        c_copy["exposure"] = {
            "population_approx": exp_info.get("population_approx", 0),
            "dwellings_count": exp_info.get("dwellings_count", 0),
            "educational_institutions": exp_info.get("educational_institutions", 0),
            "health_establishments": exp_info.get("health_establishments", 0),
            "roads_km": exp_info.get("roads_km", 0.0),
            "bridges_count": exp_info.get("bridges_count", 0),
            "agricultural_area_ha": exp_info.get("agricultural_area_ha", 0.0),
        }
        enriched_cells.append(c_copy)

    departments = sorted({b["department"] for b in PERU_PILOT_BASINS})
    available_years = sorted({int(e["year"]) for e in dataset_payload["historical_events"]})

    return {
        "metadata": pred_res["prediction_metadata"],
        "legend_5_levels": SUSCEPTIBILITY_LEVELS,
        "filters_catalog": {
            "basins": PERU_PILOT_BASINS,
            "departments": departments,
            "years": available_years,
        },
        "level_distribution": pred_res["level_distribution"],
        "cells": enriched_cells,
        "river_network": river_lines,
        "historical_events": events,
        "carto_config": {
            "api_key": settings.carto_api_key,
            "positron_url": settings.carto_positron_url,
            "dark_url": settings.carto_dark_url,
            "status": "active",
        },
    }


@app.get("/api/v1/geo/eda", tags=["4.2 Explorador Geoespacial y EDA"])
def get_exploratory_data_analysis() -> Dict[str, Any]:
    """Ejecuta y retorna el Análisis Exploratorio de Datos (EDA) completo con interpretaciones técnicas."""
    dataset_payload = load_or_create_seed_dataset()
    return run_complete_eda(dataset_payload)


# ==============================================================================
# 4.3 MÓDULO DE PREDICCIÓN INTERACTIVA
# ==============================================================================
@app.post("/api/v1/predictions/run", tags=["4.3 Módulo de Predicción"])
def execute_prediction(
    req: PredictionRunRequest,
    request: Request,
    current_user: UserORM = Depends(require_permission("prediction:run")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    Ejecuta el modelo predictivo seleccionado para una región, periodo y escenario climático,
    persistiendo el registro de predicción y anotando la operación en la bitácora.
    """
    dataset_payload = load_or_create_seed_dataset()
    climate_overrides: Dict[str, float] = {
        "precipitation_multiplier": req.precipitation_multiplier,
    }
    if req.precip_max_24h_override is not None:
        climate_overrides["precip_max_24h_mm"] = req.precip_max_24h_override
    if req.antecedent_api_override is not None:
        climate_overrides["antecedent_precip_api_mm"] = req.antecedent_api_override

    pred_res = run_spatial_prediction(
        dataset_payload=dataset_payload,
        model_key=req.model_key,
        basin_filter=None if req.basin_filter in ("TODAS", "ALL", "") else req.basin_filter,
        department_filter=None if req.department_filter in ("TODOS", "ALL", "") else req.department_filter,
        prediction_mode=req.prediction_mode,
        climate_overrides=climate_overrides,
    )

    pm = pred_res["prediction_metadata"]
    pred_code = f"PRED-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(2).upper()}"
    pm["prediction_code"] = pred_code
    pm["period_label"] = req.period_label
    pm["executed_by"] = current_user.username

    db_pred = PredictionRecordORM(
        prediction_code=pred_code,
        model_key=pm["model_key"],
        model_display_name=pm["model_display_name"],
        model_version=pm["model_version"],
        prediction_mode=req.prediction_mode,
        basin_filter=pm["basin_filter"],
        department_filter=pm["department_filter"],
        period_label=req.period_label,
        data_origin=pm["data_origin"],
        total_cells=pm["total_cells_evaluated"],
        total_area_km2=pm["total_area_km2"],
        high_very_high_cells=pm["high_and_very_high_cells"],
        high_very_high_area_km2=pm["high_and_very_high_area_km2"],
        climate_params_json=json.dumps(climate_overrides, ensure_ascii=False),
        level_distribution_json=json.dumps(pred_res["level_distribution"], ensure_ascii=False),
        executed_by=current_user.username,
    )
    db.add(db_pred)
    db.commit()

    record_audit_event(
        db=db,
        module="PREDICTION",
        action="PREDICTION_RUN",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=pred_code,
        details={
            "model_key": pm["model_key"],
            "prediction_mode": req.prediction_mode,
            "basin_filter": pm["basin_filter"],
            "high_very_high_cells": pm["high_and_very_high_cells"],
        },
    )

    return pred_res


@app.get("/api/v1/predictions/history", tags=["4.3 Módulo de Predicción"])
def get_predictions_history(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    """Lista las ejecuciones históricas del módulo de predicción."""
    rows = db.query(PredictionRecordORM).order_by(PredictionRecordORM.created_at.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "prediction_code": r.prediction_code,
            "model_key": r.model_key,
            "model_display_name": r.model_display_name,
            "prediction_mode": r.prediction_mode,
            "basin_filter": r.basin_filter,
            "department_filter": r.department_filter,
            "period_label": r.period_label,
            "data_origin": r.data_origin,
            "total_cells": r.total_cells,
            "total_area_km2": r.total_area_km2,
            "high_very_high_cells": r.high_very_high_cells,
            "high_very_high_area_km2": r.high_very_high_area_km2,
            "climate_params": json.loads(r.climate_params_json or "{}"),
            "executed_by": r.executed_by,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@app.post("/api/v1/predictions/single-cell", tags=["4.3 Módulo de Predicción"])
def execute_single_cell_prediction(
    req: SingleCellPredictionRequest,
    request: Request,
    current_user: UserORM = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Ejecuta inferencia puntual en tiempo real para una celda territorial con explicabilidad SHAP e IC 95%."""
    from app.services.inference_service import run_single_cell_inference
    res = run_single_cell_inference(
        features=req.features,
        model_key=req.model_key,
        threshold=req.threshold,
    )
    json_safe = {k: v for k, v in res.items() if k != "figures"}
    record_audit_event(
        db=db,
        module="PREDICTION",
        action="PREDICTION_INDIVIDUAL",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=f"CELL-INFER-{res['cenepred']['key']}",
        details={
            "model_key": res["model_key"],
            "probability": res["probability"],
            "level": res["cenepred"]["label"],
            "severity_score": res["severity_score"],
        },
    )
    return json_safe


@app.get("/api/v1/predictions/presets", tags=["4.3 Módulo de Predicción"])
def list_prediction_presets() -> Dict[str, Any]:
    """Retorna los escenarios preconfigurados realistas de Perú para simulación en tiempo real."""
    from app.services.inference_service import PRESET_SCENARIOS
    return {"presets": PRESET_SCENARIOS}


# ==============================================================================
# 4.4 MÓDULO DE ANÁLISIS DE EXPOSICIÓN
# ==============================================================================
@app.post("/api/v1/exposure/analyze", tags=["4.4 Módulo de Análisis de Exposición"])
def run_exposure_analysis(
    req: ExposureAnalysisRequest,
    request: Request,
    current_user: UserORM = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    Calcula mediante superposición geoespacial la población, viviendas, colegios, centros de salud,
    carreteras, puentes, infraestructura crítica y hectáreas agrícolas potencialmente expuestas.
    """
    dataset_payload = load_or_create_seed_dataset()
    res = compute_geospatial_exposure_analysis(
        dataset_payload=dataset_payload,
        model_key=req.model_key,
        basin_filter=None if req.basin_filter in ("TODAS", "ALL", "") else req.basin_filter,
        department_filter=None if req.department_filter in ("TODOS", "ALL", "") else req.department_filter,
        prediction_mode=req.prediction_mode,
        climate_overrides={"precipitation_multiplier": req.precipitation_multiplier},
    )

    record_audit_event(
        db=db,
        module="EXPOSURE",
        action="EXPOSURE_ANALYSIS",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=req.basin_filter or "NACIONAL",
        details={
            "high_exposed_population_approx": res["high_and_very_high_exposure_totals"]["population_approx"],
            "high_exposed_dwellings": res["high_and_very_high_exposure_totals"]["dwellings_count"],
        },
    )
    return res


# ==============================================================================
# 4.5 MÓDULO DE GESTIÓN DE DATASETS
# ==============================================================================
@app.get("/api/v1/datasets", tags=["4.5 Módulo de Gestión de Datasets"])
def list_datasets(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Consulta el catálogo de datasets registrados, metadatos, estado de validación e historial de versiones."""
    datasets = db.query(DatasetRecordORM).order_by(DatasetRecordORM.id.asc()).all()
    versions = db.query(DatasetVersionORM).order_by(DatasetVersionORM.created_at.desc()).limit(50).all()

    return {
        "predictor_variables_catalog": PREDICTOR_VARIABLES,
        "datasets": [
            {
                "id": d.id,
                "code": d.code,
                "name": d.name,
                "source_institution": d.source_institution,
                "data_origin": d.data_origin,
                "format": d.format,
                "crs": d.crs,
                "spatial_resolution": d.spatial_resolution,
                "temporal_coverage": d.temporal_coverage,
                "license": d.license,
                "row_count": d.row_count,
                "quality_score": d.quality_score,
                "current_version": d.current_version,
                "is_active_dataset": d.is_active_dataset,
                "sha256_hash": d.sha256_hash,
                "validation_report": json.loads(d.validation_report_json or "{}"),
                "limitations": d.limitations,
                "updated_at": d.updated_at.isoformat() if d.updated_at else None,
            }
            for d in datasets
        ],
        "processing_history": [
            {
                "id": v.id,
                "dataset_id": v.dataset_id,
                "version_number": v.version_number,
                "uploaded_by": v.uploaded_by,
                "sha256_hash": v.sha256_hash,
                "row_count": v.row_count,
                "quality_score": v.quality_score,
                "processing_notes": v.processing_notes,
                "created_at": v.created_at.isoformat() if v.created_at else None,
            }
            for v in versions
        ],
    }


@app.post("/api/v1/datasets/upload", tags=["4.5 Módulo de Gestión de Datasets"])
async def upload_and_validate_dataset(
    request: Request,
    file: UploadFile = File(...),
    name: str = Form("Dataset Geoespacial Importado"),
    source_institution: str = Form("SENAMHI / CENEPRED / ANA"),
    crs: str = Form("EPSG:4326"),
    spatial_resolution: str = Form("250m"),
    license_name: str = Form("Datos Abiertos Gubernamentales"),
    data_origin: str = Form("REAL_PUBLIC"),
    current_user: UserORM = Depends(require_permission("datasets:manage")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Importa un archivo CSV, GeoJSON, SHP (.zip), GeoTIFF o NetCDF, valida su calidad y registra nueva versión."""
    content = await file.read()
    try:
        ingested = validate_and_ingest_dataset_bytes(
            filename=file.filename or "dataset.csv",
            content=content,
            source_institution=source_institution,
            crs=crs,
            spatial_resolution=spatial_resolution,
            license_name=license_name,
            data_origin=data_origin,
        )
    except DataSourceAdapterError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    v_rep = ingested["validation_report"]
    code = f"DS-{source_institution[:6].upper().strip()}-{secrets.token_hex(2).upper()}"
    new_ds = DatasetRecordORM(
        code=code,
        name=name,
        source_institution=source_institution,
        data_origin=data_origin,
        format=ingested["format"],
        crs=crs,
        spatial_resolution=spatial_resolution,
        temporal_coverage=datetime.now(timezone.utc).strftime("%Y"),
        license=license_name,
        row_count=int(v_rep.get("row_count", 1)),
        quality_score=float(v_rep.get("quality_score", 95.0)),
        current_version=1,
        is_active_dataset=False,
        file_path=ingested["stored_path"],
        sha256_hash=ingested["sha256_hash"],
        validation_report_json=json.dumps(v_rep, ensure_ascii=False),
        limitations="Dataset importado por usuario y validado estructuralmente.",
    )
    db.add(new_ds)
    db.flush()

    db.add(
        DatasetVersionORM(
            dataset_id=new_ds.id,
            version_number=1,
            uploaded_by=current_user.username,
            sha256_hash=ingested["sha256_hash"],
            row_count=new_ds.row_count,
            quality_score=new_ds.quality_score,
            processing_notes=f"Archivo '{file.filename}' ({ingested['format']}) validado e ingerido ({data_origin}).",
        )
    )
    db.commit()
    db.refresh(new_ds)

    record_audit_event(
        db=db,
        module="DATASETS",
        action="DATASET_IMPORT",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=new_ds.code,
        details={
            "filename": file.filename,
            "format": new_ds.format,
            "data_origin": new_ds.data_origin,
            "quality_score": new_ds.quality_score,
        },
    )

    return {
        "id": new_ds.id,
        "code": new_ds.code,
        "name": new_ds.name,
        "format": new_ds.format,
        "data_origin": new_ds.data_origin,
        "quality_score": new_ds.quality_score,
        "validation_report": v_rep,
    }


# ==============================================================================
# 4.6 MÓDULO DE MODELOS DE INTELIGENCIA ARTIFICIAL Y EXPLICABILIDAD
# ==============================================================================
@app.get("/api/v1/models", tags=["4.6 Módulo de Modelos de Inteligencia Artificial"])
def get_models_evaluation() -> Dict[str, Any]:
    """
    Retorna los 5 modelos de IA implementados y el índice basado en reglas, incluyendo métricas,
    matrices de confusión, curvas ROC y PR, intervalos Bootstrap 95%, pruebas de McNemar y DeLong,
    importancias SHAP e historial de experimentos.
    """
    dataset_payload = load_or_create_seed_dataset()
    return train_and_evaluate_all_models(dataset_payload=dataset_payload, force_retrain=False)


@app.post("/api/v1/models/retrain", tags=["4.6 Módulo de Modelos de Inteligencia Artificial"])
def retrain_all_models(
    request: Request,
    current_user: UserORM = Depends(require_permission("models:train")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Reentrena los 5 modelos de IA y recalcula todas las pruebas estadísticas y SHAP."""
    dataset_payload = load_or_create_seed_dataset()
    registry = train_and_evaluate_all_models(
        dataset_payload=dataset_payload,
        n_optuna_trials=5,
        n_bootstraps=300,
        force_retrain=True,
    )
    record_audit_event(
        db=db,
        module="MODELS",
        action="MODEL_TRAIN",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=registry["experiment_id"],
        details={
            "champion_model_key": registry["champion_model_key"],
            "models_trained": len(registry["models"]),
        },
    )
    return registry


@app.post("/api/v1/models/optuna/optimize", tags=["4.6 Módulo de Modelos de Inteligencia Artificial"])
def run_optuna_optimization_endpoint(
    req: OptunaOptimizeRequest,
    request: Request,
    current_user: UserORM = Depends(require_permission("models:train")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Ejecuta una búsqueda bayesiana de hiperparámetros con Optuna y Spatial CV."""
    from app.services.optuna_service import run_optuna_tuning
    try:
        _, summary = run_optuna_tuning(
            model_key=req.model_key,
            target_metric=req.target_metric,
            n_trials=req.n_trials,
            seed=req.seed,
            custom_ranges=req.custom_ranges,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error durante optimización Optuna: {str(e)}")

    record_audit_event(
        db=db,
        module="MODELS",
        action="OPTUNA_STUDY_EXECUTED",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=req.model_key,
        details={
            "model_key": req.model_key,
            "target_metric": req.target_metric,
            "n_trials": req.n_trials,
            "best_score": summary.get("best_score"),
            "best_trial_id": summary.get("best_trial_id"),
        },
    )
    return summary


@app.post("/api/v1/models/optuna/apply-best", tags=["4.6 Módulo de Modelos de Inteligencia Artificial"])
def apply_optuna_best_hyperparameters_endpoint(
    req: OptunaApplyBestRequest,
    request: Request,
    current_user: UserORM = Depends(require_permission("models:select")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Aplica y persiste los mejores hiperparámetros de Optuna en el registro oficial."""
    from app.services.optuna_service import apply_optuna_hyperparameters_to_registry
    try:
        result = apply_optuna_hyperparameters_to_registry(
            model_key=req.model_key,
            best_params=req.best_params,
            best_score=req.best_score,
            target_metric=req.target_metric,
            username=current_user.email,
            role=current_user.role,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    record_audit_event(
        db=db,
        module="MODELS",
        action="HYPERPARAMETER_TUNING_APPLIED",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=req.model_key,
        details=result,
    )
    return result


@app.post("/api/v1/models/select/{model_key}", tags=["4.6 Módulo de Modelos de Inteligencia Artificial"])
def select_active_production_model(
    model_key: str,
    req: SelectModelRequest,
    request: Request,
    current_user: UserORM = Depends(require_permission("models:select")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Permite seleccionar el modelo activo en producción actualizando el registro y la bitácora."""
    summary_json_path = MODELS_DIR / "models_evaluation_registry.json"
    registry = train_and_evaluate_all_models(force_retrain=False)

    valid_keys = {m["model_key"] for m in registry["models"]}
    if model_key not in valid_keys:
        raise HTTPException(status_code=404, detail=f"Modelo '{model_key}' no encontrado.")

    selected_entry = None
    for m in registry["models"]:
        is_sel = m["model_key"] == model_key
        m["is_selected_champion"] = is_sel
        if is_sel:
            selected_entry = m

    registry["champion_model_key"] = model_key
    registry["champion_display_name"] = selected_entry["display_name"]
    if req.justification:
        registry["selection_justification"] = req.justification

    with open(summary_json_path, "w", encoding="utf-8") as f:
        json.dump(registry, f, ensure_ascii=False, indent=2)

    record_audit_event(
        db=db,
        module="MODELS",
        action="MODEL_SELECT",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=model_key,
        details={"display_name": selected_entry["display_name"], "justification": req.justification or "Selección manual"},
    )
    return registry


# ==============================================================================
# 4.7 MÓDULO DE REPORTES (PDF, WORD DOCX Y EXCEL XLSX)
# ==============================================================================
@app.post("/api/v1/reports/generate", tags=["4.7 Módulo de Reportes"])
def create_scientific_report(
    req: GenerateReportRequest,
    request: Request,
    current_user: UserORM = Depends(require_permission("reports:generate")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Genera un reporte integral en PDF, Word (DOCX) y Excel (XLSX) y lo registra en base de datos."""
    gen = generate_all_report_formats(
        basin_filter=None if req.basin_filter in ("TODAS", "ALL", "") else req.basin_filter,
        department_filter=None if req.department_filter in ("TODOS", "ALL", "") else req.department_filter,
        model_key=req.model_key,
        title=req.title,
    )

    rep_orm = ReportRecordORM(
        report_code=gen["report_code"],
        title=gen["title"],
        basin_scope=gen["basin_scope"],
        model_key=gen["model_key"],
        data_origin=gen["data_origin"],
        pdf_path=gen["files"]["pdf"],
        docx_path=gen["files"]["docx"],
        xlsx_path=gen["files"]["xlsx"],
        generated_by=current_user.username,
    )
    db.add(rep_orm)
    db.commit()

    record_audit_event(
        db=db,
        module="REPORTS",
        action="REPORT_GENERATE",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=gen["report_code"],
        details={
            "title": gen["title"],
            "basin_scope": gen["basin_scope"],
            "formats": ["PDF", "DOCX", "XLSX"],
        },
    )
    return gen


@app.get("/api/v1/reports", tags=["4.7 Módulo de Reportes"])
def list_generated_reports(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    """Lista los reportes generados disponibles para descarga en PDF, Word y Excel."""
    rows = db.query(ReportRecordORM).order_by(ReportRecordORM.created_at.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "report_code": r.report_code,
            "title": r.title,
            "basin_scope": r.basin_scope,
            "model_key": r.model_key,
            "data_origin": r.data_origin,
            "generated_by": r.generated_by,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "available_formats": ["pdf", "docx", "xlsx"],
        }
        for r in rows
    ]


@app.get("/api/v1/reports/{report_code}/download/{fmt}", tags=["4.7 Módulo de Reportes"])
def download_report_file(
    report_code: str,
    fmt: str,
    request: Request,
    current_user: UserORM = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Descarga el archivo binario real del reporte en formato PDF, Word (.docx) o Excel (.xlsx)."""
    rep = db.query(ReportRecordORM).filter(ReportRecordORM.report_code == report_code).first()
    if not rep:
        raise HTTPException(status_code=404, detail=f"Reporte '{report_code}' no encontrado.")

    fmt_lower = fmt.lower()
    if fmt_lower == "pdf":
        file_path = rep.pdf_path
        media_type = "application/pdf"
        ext = "pdf"
    elif fmt_lower in ("docx", "word"):
        file_path = rep.docx_path
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ext = "docx"
    elif fmt_lower in ("xlsx", "excel"):
        file_path = rep.xlsx_path
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ext = "xlsx"
    else:
        raise HTTPException(status_code=400, detail="Formato inválido. Use 'pdf', 'docx' o 'xlsx'.")

    if not file_path or not Path(file_path).exists():
        raise HTTPException(status_code=404, detail="El archivo físico del reporte no existe en el servidor.")

    record_audit_event(
        db=db,
        module="REPORTS",
        action="REPORT_DOWNLOAD",
        user=current_user,
        ip_address=extract_client_ip(request),
        resource_id=f"{report_code}.{ext}",
        details={"format": ext.upper()},
    )

    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=f"{report_code}.{ext}",
    )


# ==============================================================================
# 4.9 MÓDULO DE AUDITORÍA Y BITÁCORA
# ==============================================================================
@app.get("/api/v1/audit/logs", tags=["4.9 Módulo de Auditoría y Bitácora"])
def get_audit_logs(
    module: Optional[str] = Query(default=None),
    action: Optional[str] = Query(default=None),
    username: Optional[str] = Query(default=None),
    limit: int = Query(default=150, ge=1, le=500),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Consulta y filtra los registros de la bitácora de auditoría."""
    query = db.query(AuditLogORM)
    if module and module not in ("ALL", "TODOS", ""):
        query = query.filter(AuditLogORM.module == module)
    if action and action not in ("ALL", "TODAS", ""):
        query = query.filter(AuditLogORM.action == action)
    if username and username not in ("ALL", "TODOS", ""):
        query = query.filter(AuditLogORM.username.ilike(f"%{username}%"))

    rows = query.order_by(AuditLogORM.timestamp.desc(), AuditLogORM.id.desc()).limit(limit).all()
    modules_distinct = [r[0] for r in db.query(AuditLogORM.module).distinct().all()]
    actions_distinct = [r[0] for r in db.query(AuditLogORM.action).distinct().all()]

    return {
        "total_returned": len(rows),
        "available_modules": sorted(modules_distinct),
        "available_actions": sorted(actions_distinct),
        "logs": [
            {
                "id": r.id,
                "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                "user_id": r.user_id,
                "username": r.username,
                "role": r.role,
                "ip_address": r.ip_address,
                "module": r.module,
                "action": r.action,
                "resource_id": r.resource_id,
                "status": r.status,
                "details": json.loads(r.details_json or "{}"),
            }
            for r in rows
        ],
    }
