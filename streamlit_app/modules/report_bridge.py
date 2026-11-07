"""
Puente para la generación de reportes tri-formato (PDF, DOCX, XLSX), figuras 600 DPI
y tablas científicas con interpretabilidad para Streamlit.
Fase 5 de CRISP-DM / Promptuario Fase 5.
"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd
import streamlit as st

from app.services.report_service import (
    generate_all_report_formats,
    _render_scientific_susceptibility_map_png,
    _render_models_roc_pr_comparison_png,
    _render_calibration_curve_png,
    _render_shap_importance_png,
    _render_confusion_matrix_png,
)
from app.ml.orchestrator import train_and_evaluate_all_models, run_spatial_prediction
from app.ml.eda import run_complete_eda
from app.services.exposure_service import compute_geospatial_exposure_analysis
from app.adapters.seed_generator import load_or_create_seed_dataset


def generate_platform_reports(
    basin_filter: Optional[str] = None,
    department_filter: Optional[str] = None,
    model_key: Optional[str] = None,
    title: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Genera en un solo proceso los tres formatos de reporte formal (PDF, Word, Excel),
    sus firmas criptográficas SHA-256, figuras en 600 DPI y tablas científicas para UI.
    """
    b_filter = None if basin_filter in ("TODAS", "ALL", None) else basin_filter
    d_filter = None if department_filter in ("TODOS", "ALL", None) else department_filter
    final_title = title or "Reporte Operacional y de Gestión del Riesgo de Inundaciones — SIPGI-IA"

    # Ejecutar backend de generación tripartita oficial
    res = generate_all_report_formats(
        basin_filter=b_filter,
        department_filter=d_filter,
        model_key=model_key,
        title=final_title,
    )

    report_code = res["report_code"]
    res["report_id"] = report_code  # Alias

    # Leer bytes de los 3 documentos oficiales
    pdf_bytes = Path(res["files"]["pdf"]).read_bytes()
    docx_bytes = Path(res["files"]["docx"]).read_bytes()
    xlsx_bytes = Path(res["files"]["xlsx"]).read_bytes()

    res["pdf_bytes"] = pdf_bytes
    res["docx_bytes"] = docx_bytes
    res["xlsx_bytes"] = xlsx_bytes

    # Leer figuras maestras a 600 DPI
    fig_files = res.get("figures_600dpi_files", {})
    fig_map_600 = Path(fig_files["map"]).read_bytes() if "map" in fig_files and Path(fig_files["map"]).exists() else b""
    fig_roc_pr_600 = Path(fig_files["roc_pr"]).read_bytes() if "roc_pr" in fig_files and Path(fig_files["roc_pr"]).exists() else b""
    fig_cal_600 = Path(fig_files["calibration"]).read_bytes() if "calibration" in fig_files and Path(fig_files["calibration"]).exists() else b""
    fig_shap_600 = Path(fig_files["shap"]).read_bytes() if "shap" in fig_files and Path(fig_files["shap"]).exists() else b""
    fig_cm_600 = Path(fig_files["confusion_matrix"]).read_bytes() if "confusion_matrix" in fig_files and Path(fig_files["confusion_matrix"]).exists() else b""

    # Cargar datos para figuras a 300 DPI y tablas científicas
    dataset_payload = load_or_create_seed_dataset()
    eda_res = run_complete_eda(dataset_payload)
    models_reg = train_and_evaluate_all_models(dataset_payload=dataset_payload, force_retrain=False)
    active_m_key = model_key or models_reg["champion_model_key"]
    pred_res = run_spatial_prediction(dataset_payload, active_m_key, b_filter, d_filter)
    exposure_res = compute_geospatial_exposure_analysis(dataset_payload, active_m_key, b_filter, d_filter)

    # Generar versiones a 300 DPI para visualización ágil en UI
    scope_str = b_filter or d_filter or "Ámbito Nacional"
    fig_map_300 = _render_scientific_susceptibility_map_png(
        pred_res["cells"],
        title=f"Mapa de Susceptibilidad — {scope_str} ({active_m_key})",
        dpi=300,
    )
    fig_roc_pr_300 = _render_models_roc_pr_comparison_png(models_reg["models"], dpi=300)
    fig_cal_300 = _render_calibration_curve_png(models_reg["models"], dpi=300)
    fig_shap_300 = _render_shap_importance_png(pred_res.get("global_shap_top10", []), dpi=300)

    active_m_obj = next(
        (m for m in models_reg["models"] if m["model_key"] == active_m_key),
        models_reg["models"][0],
    )
    fig_cm_300 = _render_confusion_matrix_png(active_m_obj, dpi=300)

    res["figures_bytes"] = {
        "map_300": fig_map_300,
        "map_600": fig_map_600,
        "roc_pr_300": fig_roc_pr_300,
        "roc_pr_600": fig_roc_pr_600,
        "calibration_300": fig_cal_300,
        "calibration_600": fig_cal_600,
        "shap_300": fig_shap_300,
        "shap_600": fig_shap_600,
        "confusion_matrix_300": fig_cm_300,
        "confusion_matrix_600": fig_cm_600,
    }

    # Construir DataFrames para las 5 Tablas Científicas con Interpretabilidad
    # 1. Tabla de Rendimiento de Modelos y Pruebas Estadísticas
    m_rows = []
    for m in models_reg["models"]:
        mt = m["metrics_test"]
        ci = m.get("bootstrap_ci_95", {}).get("pr_auc", {})
        mc = m.get("vs_baseline_tests", {}).get("mcnemar", {})
        dl = m.get("vs_baseline_tests", {}).get("delong", {})
        ci_str = f"[{ci.get('ci95_lower', 0):.3f}, {ci.get('ci95_upper', 0):.3f}]" if ci else "N/A"
        is_champ = "🏆 SÍ" if m.get("is_selected_champion") else "NO"
        m_rows.append({
            "Modelo": m["display_name"],
            "Familia": m.get("family", ""),
            "Accuracy": round(mt.get("accuracy", 0), 4),
            "Precision": round(mt.get("precision", 0), 4),
            "Recall (Sensibilidad)": round(mt.get("recall", 0), 4),
            "Especificidad": round(mt.get("specificity", 0), 4),
            "F1-Score": round(mt.get("f1_score", 0), 4),
            "ROC-AUC": round(mt.get("roc_auc", 0), 4),
            "PR-AUC": round(mt.get("pr_auc", 0), 4),
            "PR-AUC IC 95%": ci_str,
            "Brier Score": round(mt.get("brier_score", 0), 4),
            "McNemar p-val": f"{mc.get('p_value', 1.0):.5f}",
            "DeLong p-val": f"{dl.get('p_value', 1.0):.5f}",
            "Campeón": is_champ,
        })
    df_models = pd.DataFrame(m_rows)

    # 2. Tabla de Exposición Territorial por Nivel
    exp_rows = []
    for el in exposure_res["exposure_by_susceptibility_level"]:
        exp_rows.append({
            "Nivel CENEPRED": f"{el['level']}. {el['label']}",
            "Celdas": el["cells_count"],
            "Superficie (km²)": el["surface_km2"],
            "Población Aprox.": el["population_approx"],
            "Viviendas": el["dwellings_count"],
            "Colegios": el["educational_institutions"],
            "Salud": el["health_establishments"],
            "Carreteras (km)": el["roads_km"],
            "Puentes": el["bridges_count"],
            "Infraest. Crítica": el["critical_infrastructure_count"],
            "Área Agrícola (ha)": el["agricultural_area_ha"],
        })
    df_exposure = pd.DataFrame(exp_rows)

    # 3. Tabla de Importancia Global SHAP
    shap_rows = []
    for s in pred_res.get("global_shap_top10", []):
        shap_rows.append({
            "Variable": s.get("label", ""),
            "Dimensión": s.get("category", ""),
            "Unidad": s.get("unit", ""),
            "|SHAP| Medio": s.get("mean_abs_shap", 0),
            "Importancia Relativa (%)": f"{s.get('relative_importance_pct', 0):.1f}%",
            "Dirección del Efecto": s.get("effect_direction", ""),
        })
    df_shap = pd.DataFrame(shap_rows)

    # 4. Tabla de Estadísticos EDA y VIF
    eda_rows = []
    vif_lookup = {v["variable"]: v["vif"] for v in eda_res.get("vif_multicollinearity", [])}
    for st_item in eda_res.get("descriptive_stats", []):
        eda_rows.append({
            "Variable": st_item.get("label", st_item.get("variable", "")),
            "Dimensión": st_item.get("category", ""),
            "Unidad": st_item.get("unit", ""),
            "Media": round(st_item.get("mean", 0), 2),
            "Mediana": round(st_item.get("median", 0), 2),
            "Desv. Est.": round(st_item.get("std", 0), 2),
            "Mín": round(st_item.get("min", 0), 2),
            "Máx": round(st_item.get("max", 0), 2),
            "Asimetría": round(st_item.get("skewness", 0), 3),
            "VIF": round(vif_lookup.get(st_item.get("variable", ""), 1.0), 2),
        })
    df_eda = pd.DataFrame(eda_rows)

    # 5. Muestra de Celdas de Alto Riesgo
    high_cells = [c for c in pred_res["cells"] if int(c.get("susceptibility_level", 0)) >= 4]
    cell_sample = high_cells[:150] if high_cells else pred_res["cells"][:150]
    cell_rows = []
    for c in cell_sample:
        top_v = c["top_shap_contributors"][0]["label"] if c.get("top_shap_contributors") else "N/A"
        cell_rows.append({
            "ID Celda": c.get("cell_id", ""),
            "Departamento": c.get("department", ""),
            "Provincia": c.get("province", ""),
            "Distrito": c.get("district", ""),
            "Cuenca": c.get("basin_name", ""),
            "Latitud": round(float(c.get("center_lat", 0)), 4),
            "Longitud": round(float(c.get("center_lon", 0)), 4),
            "Probabilidad": round(float(c.get("probability", 0)), 4),
            "Nivel": f"Nivel {c.get('susceptibility_level', 1)}: {c.get('level_label', '')}",
            "Elevación (m)": round(float(c.get("elevation_m", 0)), 1),
            "Pendiente (°)": round(float(c.get("slope_deg", 0)), 1),
            "TWI": round(float(c.get("twi", 0)), 2),
            "Factor Detonante Principal": top_v,
        })
    df_cells = pd.DataFrame(cell_rows)

    res["tables_dfs"] = {
        "models": df_models,
        "exposure": df_exposure,
        "shap": df_shap,
        "eda": df_eda,
        "cells": df_cells,
    }

    # Resumen Ejecutivo
    pm = pred_res["prediction_metadata"]
    ht = exposure_res["high_and_very_high_exposure_totals"]
    high_pct = (pm['high_and_very_high_cells'] / pm['total_cells_evaluated'] * 100) if pm.get('total_cells_evaluated', 0) > 0 else 0.0
    res["summary_text"] = (
        f"En el ámbito evaluado ({scope_str}) se analizaron {pm['total_cells_evaluated']:,} celdas territoriales "
        f"({pm['total_area_km2']:.2f} km²) mediante el modelo '{pm['model_display_name']}' ({active_m_key}). "
        f"Se identificaron {pm['high_and_very_high_cells']:,} celdas clasificadas en niveles Alto y Muy Alto "
        f"({pm['high_and_very_high_area_km2']:.2f} km², representando el {high_pct:.1f}% del territorio). "
        f"En estas zonas críticas se cuantifica una exposición estimada de {ht['population_approx']:,} habitantes, "
        f"{ht['dwellings_count']:,} viviendas, {ht['educational_institutions']} colegios, "
        f"{ht['health_establishments']} centros de salud y {ht['roads_km']:.1f} km de vías de comunicación."
    )

    return res
