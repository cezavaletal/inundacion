"""
Puente analítico reactivo entre la interfaz de usuario Streamlit y el servicio Optuna (Fase 7).
Gestiona la ejecución de estudios, exportación a Excel y JSON, renderizado dual 300/600 DPI,
y actualización del registro oficial de modelos.
"""
from __future__ import annotations

import io
import json
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd
import streamlit as st

from app.services.optuna_service import (
    MODEL_DISPLAY_NAMES,
    METRIC_LABELS,
    run_optuna_tuning,
    render_optimization_history_figure,
    render_param_importances_figure,
    render_parallel_coordinate_figure,
    render_slice_figure,
    get_plotly_optimization_history,
    get_plotly_param_importances,
    get_plotly_parallel_coordinate,
    get_plotly_slice,
    apply_optuna_hyperparameters_to_registry,
)
from streamlit_app.modules.ml_bridge import load_models_registry, load_models_bundle


def get_available_models() -> Dict[str, str]:
    """Retorna los modelos disponibles para optimización bayesiana."""
    return MODEL_DISPLAY_NAMES


def get_available_metrics() -> Dict[str, str]:
    """Retorna las métricas objetivo soportadas."""
    return METRIC_LABELS


def execute_optuna_optimization_session(
    model_key: str,
    target_metric: str,
    n_trials: int,
    seed: int,
    custom_ranges: Dict[str, Any],
    progress_bar,
    status_text,
    df_input: Optional[pd.DataFrame] = None,
    persist_sqlite: bool = True,
    resume_study: bool = False,
) -> Tuple[Any, Dict[str, Any]]:
    """Ejecuta el estudio Optuna exclusivamente sobre D_train (~70%) actualizando la barra reactiva."""
    def _ui_callback(curr_trial: int, total_trials: int, score: float, params: Dict[str, Any]):
        frac = min(1.0, curr_trial / max(1, total_trials))
        progress_bar.progress(frac)
        param_snippet = ", ".join(f"{k}={v}" for k, v in list(params.items())[:2])
        status_text.markdown(
            f"🔄 **Trial {curr_trial}/{total_trials}** evaluado | "
            f"**{target_metric}:** `{score:.4f}` | *{param_snippet}*"
        )

    study, summary = run_optuna_tuning(
        model_key=model_key,
        target_metric=target_metric,
        n_trials=n_trials,
        seed=seed,
        custom_ranges=custom_ranges,
        progress_callback=_ui_callback,
        df_input=df_input,
        persist_sqlite=persist_sqlite,
        resume_study=resume_study,
    )

    # Persistir en session_state para mantener la UI reactiva entre pestañas
    st.session_state["optuna_last_study"] = study
    st.session_state["optuna_last_summary"] = summary
    st.session_state["optuna_last_model_key"] = model_key
    st.session_state["optuna_last_metric"] = target_metric

    return study, summary


def build_trials_dataframe(summary: Dict[str, Any]) -> pd.DataFrame:
    """Convierte los registros de trials en un DataFrame limpio para la UI y Excel."""
    records = summary.get("trials_records", [])
    if not records:
        return pd.DataFrame()

    rows = []
    for r in records:
        row = {
            "Trial #": r["trial_id"],
            f"Score ({summary.get('target_metric', 'Métrica')})": r["score"],
            "Mejor Hasta Ahora": r["best_so_far"],
            "Estado": r["state"],
            "Duración (s)": r["duration_s"],
        }
        # Desempaquetar parámetros
        for p_k, p_v in r.get("params", {}).items():
            if isinstance(p_v, float):
                row[f"param_{p_k}"] = round(p_v, 4)
            else:
                row[f"param_{p_k}"] = p_v
        rows.append(row)

    df = pd.DataFrame(rows)
    return df


def generate_trials_excel_workbook(df_trials: pd.DataFrame, summary: Dict[str, Any]) -> bytes:
    """Genera un archivo Excel profesional con el registro completo de ensayos y metadatos."""
    wb = openpyxl.Workbook()
    # Hoja 1: Ensayos
    ws1 = wb.active
    ws1.title = "Historial_Trials"

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    cell_border = Border(
        left=Side(style="thin", color="E2E8F0"),
        right=Side(style="thin", color="E2E8F0"),
        top=Side(style="thin", color="E2E8F0"),
        bottom=Side(style="thin", color="E2E8F0"),
    )

    # Escribir cabeceras
    cols = list(df_trials.columns)
    for c_idx, col_name in enumerate(cols, start=1):
        cell = ws1.cell(row=1, column=c_idx, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Escribir filas
    for r_idx, row_vals in enumerate(df_trials.itertuples(index=False), start=2):
        for c_idx, val in enumerate(row_vals, start=1):
            cell = ws1.cell(row=r_idx, column=c_idx, value=val)
            cell.border = cell_border
            if isinstance(val, (int, float)):
                cell.alignment = Alignment(horizontal="right")
            else:
                cell.alignment = Alignment(horizontal="center")

    # Autoajuste de anchos
    for col in ws1.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws1.column_dimensions[col_letter].width = max(max_len + 3, 12)

    # Hoja 2: Metadatos y Mejores Hiperparámetros
    ws2 = wb.create_sheet(title="Mejores_Parametros")
    meta_rows = [
        ("Algoritmo", summary.get("model_display_name", "")),
        ("Clave Técnica", summary.get("model_key", "")),
        ("Métrica Optimizada", summary.get("target_metric_label", "")),
        ("Total de Trials Evaluados", summary.get("n_trials", 0)),
        ("Trial Ganador (#)", summary.get("best_trial_id", 0)),
        ("Mejor Score Obtenido", summary.get("best_score", 0.0)),
        ("Línea Base (Trial #0)", summary.get("baseline_score", 0.0)),
        ("Mejora Porcentual", f"+{summary.get('improvement_pct', 0.0)}%"),
        ("Duración Total (s)", summary.get("total_duration_seconds", 0.0)),
        ("Fecha y Hora UTC", summary.get("timestamp_utc", "")),
    ]

    ws2.cell(row=1, column=1, value="Atributo").font = header_font
    ws2.cell(row=1, column=1).fill = header_fill
    ws2.cell(row=1, column=2, value="Valor").font = header_font
    ws2.cell(row=1, column=2).fill = header_fill

    for r_idx, (k, v) in enumerate(meta_rows, start=2):
        ws2.cell(row=r_idx, column=1, value=k).font = Font(bold=True)
        ws2.cell(row=r_idx, column=2, value=str(v))

    # Agregar parámetros óptimos
    start_r = len(meta_rows) + 4
    ws2.cell(row=start_r, column=1, value="Hiperparámetro").font = header_font
    ws2.cell(row=start_r, column=1).fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    ws2.cell(row=start_r, column=2, value="Valor Óptimo").font = header_font
    ws2.cell(row=start_r, column=2).fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")

    for idx, (pk, pv) in enumerate(summary.get("best_params", {}).items(), start=start_r + 1):
        ws2.cell(row=idx, column=1, value=pk).font = Font(name="Courier New", bold=True)
        ws2.cell(row=idx, column=2, value=str(pv))

    ws2.column_dimensions["A"].width = 30
    ws2.column_dimensions["B"].width = 45

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def export_best_params_to_json(summary: Dict[str, Any]) -> str:
    """Retorna un string JSON estructurado con los mejores hiperparámetros y metadatos."""
    payload = {
        "model_key": summary.get("model_key"),
        "model_display_name": summary.get("model_display_name"),
        "target_metric": summary.get("target_metric"),
        "best_trial_id": summary.get("best_trial_id"),
        "best_score": summary.get("best_score"),
        "baseline_score": summary.get("baseline_score"),
        "improvement_pct": summary.get("improvement_pct"),
        "total_trials": summary.get("n_trials"),
        "total_duration_seconds": summary.get("total_duration_seconds"),
        "timestamp_utc": summary.get("timestamp_utc"),
        "best_hyperparameters": summary.get("best_params", {}),
        "param_importances_fanova": summary.get("param_importances", {}),
        "sampling_algorithm": "Tree-structured Parzen Estimator (TPESampler)",
        "cross_validation": "Spatial Block Cross-Validation (Leakage-Free)",
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def apply_best_params_to_system(
    summary: Dict[str, Any],
    username: str = "admin",
    role: str = "Administrador",
) -> Dict[str, Any]:
    """Aplica los mejores hiperparámetros en el archivo de registro y limpia la caché."""
    model_key = summary["model_key"]
    best_params = summary["best_params"]
    best_score = summary["best_score"]
    target_metric = summary["target_metric"]

    res = apply_optuna_hyperparameters_to_registry(
        model_key=model_key,
        best_params=best_params,
        best_score=best_score,
        target_metric=target_metric,
        username=username,
        role=role,
    )

    # Limpiar cachés si existen decoradores de Streamlit sin lanzar AttributeError
    if hasattr(load_models_registry, "clear"):
        load_models_registry.clear()
    if hasattr(load_models_bundle, "clear"):
        load_models_bundle.clear()
    return res

