"""
Fase 5: Esquema Relacional y Geoespacial de Base de Datos (Usuarios, Roles, Auditoría,
Datasets Versionados, Modelos de IA, Predicciones, Exposición y Reportes).
"""
from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserORM(Base):
    """Tabla de usuarios, roles y perfiles (Sección 4.8)."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(128), unique=True, nullable=False, index=True)
    full_name = Column(String(128), nullable=False)
    institution = Column(String(128), default="CENEPRED / INDECI / GORE")
    role = Column(String(48), nullable=False, default="Usuario consultor")
    password_hash = Column(String(256), nullable=False)
    is_active = Column(Boolean, default=True)
    reset_token = Column(String(128), nullable=True)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class AuditLogORM(Base):
    """Tabla de auditoría y bitácora inmutable de operaciones (Sección 4.9)."""

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    username = Column(String(64), nullable=False, default="sistema", index=True)
    role = Column(String(48), nullable=False, default="Sistema")
    ip_address = Column(String(64), nullable=False, default="127.0.0.1")
    module = Column(String(64), nullable=False, index=True)
    action = Column(String(96), nullable=False, index=True)
    resource_id = Column(String(128), nullable=True)
    status = Column(String(24), nullable=False, default="SUCCESS")
    details_json = Column(Text, nullable=False, default="{}")


class DatasetRecordORM(Base):
    """Catálogo y versionamiento de datasets geoespaciales (Sección 4.5)."""

    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(180), nullable=False)
    source_institution = Column(String(96), nullable=False)
    data_origin = Column(String(32), nullable=False, default="SEED_SYNTHETIC")
    format = Column(String(32), nullable=False)
    crs = Column(String(32), nullable=False, default="EPSG:4326")
    spatial_resolution = Column(String(64), nullable=False, default="250m - 1km")
    temporal_coverage = Column(String(64), nullable=False, default="2010 - 2025")
    license = Column(String(128), nullable=False, default="Datos Abiertos")
    row_count = Column(Integer, nullable=False, default=800)
    quality_score = Column(Float, nullable=False, default=98.5)
    current_version = Column(Integer, nullable=False, default=1)
    is_active_dataset = Column(Boolean, nullable=False, default=False)
    file_path = Column(String(256), nullable=True)
    sha256_hash = Column(String(128), nullable=True)
    validation_report_json = Column(Text, nullable=False, default="{}")
    limitations = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow)


class DatasetVersionORM(Base):
    """Historial de procesamiento y versiones de cada dataset."""

    __tablename__ = "dataset_versions"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False, default=1)
    uploaded_by = Column(String(64), nullable=False, default="sistema")
    sha256_hash = Column(String(128), nullable=False)
    row_count = Column(Integer, nullable=False, default=0)
    quality_score = Column(Float, nullable=False, default=100.0)
    processing_notes = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class PredictionRecordORM(Base):
    """Historial de ejecuciones del módulo de predicción (Sección 4.3)."""

    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    prediction_code = Column(String(64), unique=True, nullable=False, index=True)
    model_key = Column(String(64), nullable=False)
    model_display_name = Column(String(128), nullable=False)
    model_version = Column(String(32), nullable=False, default="v1.0.0")
    prediction_mode = Column(String(64), nullable=False)
    basin_filter = Column(String(64), nullable=False, default="TODAS LAS CUENCAS")
    department_filter = Column(String(64), nullable=False, default="TODOS LOS DEPARTAMENTOS")
    period_label = Column(String(64), nullable=False, default="2025-Q1 (Temporada de Lluvias)")
    data_origin = Column(String(32), nullable=False, default="SEED_SYNTHETIC")
    total_cells = Column(Integer, nullable=False, default=800)
    total_area_km2 = Column(Float, nullable=False, default=0.0)
    high_very_high_cells = Column(Integer, nullable=False, default=0)
    high_very_high_area_km2 = Column(Float, nullable=False, default=0.0)
    climate_params_json = Column(Text, nullable=False, default="{}")
    level_distribution_json = Column(Text, nullable=False, default="[]")
    executed_by = Column(String(64), nullable=False, default="sistema")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ReportRecordORM(Base):
    """Historial de reportes generados en PDF, Word (DOCX) y Excel (XLSX) (Sección 4.7)."""

    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    report_code = Column(String(64), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    basin_scope = Column(String(96), nullable=False, default="Nacional / 10 Cuencas Piloto")
    model_key = Column(String(64), nullable=False)
    data_origin = Column(String(32), nullable=False, default="SEED_SYNTHETIC")
    pdf_path = Column(String(256), nullable=True)
    docx_path = Column(String(256), nullable=True)
    xlsx_path = Column(String(256), nullable=True)
    generated_by = Column(String(64), nullable=False, default="admin")
    created_at = Column(DateTime(timezone=True), default=utcnow)

