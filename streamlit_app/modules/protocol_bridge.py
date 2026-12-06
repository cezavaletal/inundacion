"""
Fase 6 del Desarrollo / Entregable 9 del Protocolo Científico SIPGI-IA:
Puente Analítico entre `app.ml.protocol_runner` y la Consola Científica en Streamlit (`12_🔬_Laboratorio_Protocolo_70_15_15.py`).
Incluye:
- Carga y auditoría SHA-256 de datasets (`SEED_800` JSON nativo, `BENCHMARK_2000` CSV, sesión o archivo subido).
- Recuperación de experimentos persistidos (`experiments_index.json`) para evitar pérdida de resultados.
- Construcción de tablas comparativas de validación (15%) vs prueba sellada (15%), trazabilidad de hiperparámetros y pruebas Q1.
- Generación de figuras científicas editoriales (300/600 DPI): curvas de aprendizaje con corte Early Stopping,
  tríptico ROC/PR/Calibración, importancia SHAP + Atención LSTM 15d y cartografía CENEPRED de riesgo y residuos.
- Generación automática de informes científicos reproducibles en Markdown (`.md`), Excel multipestaña (`.xlsx`) y Word (`.docx`).
"""
from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
import pandas as pd

from app.adapters.seed_generator import load_or_create_seed_dataset
from app.config import FEATURE_COLUMNS
from app.ml.preprocessing import compute_derived_hydrological_features
from app.ml.reproducibility import (
    ExperimentArtifactManager,
    audit_dataset_viability_and_bias,
    compute_dataframe_sha256,
)
from app.ml.spatial_cv import create_protocol_70_15_15_split


MODEL_COLORS: Dict[str, str] = {
    "RULE_BASELINE": "#64748b",
    "RANDOM_FOREST": "#16a34a",
    "XGBOOST": "#dc2626",
    "LIGHTGBM": "#2563eb",
    "HYBRID_RF_XGB": "#7c3aed",
    "HYBRID_CNN_LSTM": "#ea580c",
}


def load_protocol_dataset_source(
    source_mode: str,
    session_df: Optional[pd.DataFrame] = None,
    uploaded_file: Any = None,
) -> Tuple[pd.DataFrame, str, str]:
    """Retorna `(df, source_label, sha256_hex)` garantizando preservación de `precip_series_15d` en `SEED_800`."""
    root_dir = Path(__file__).resolve().parent.parent.parent

    if source_mode == "UPLOAD" and uploaded_file is not None:
        fname = getattr(uploaded_file, "name", "uploaded_dataset.csv")
        if fname.lower().endswith(".json"):
            raw_j = json.load(uploaded_file)
            cells = raw_j["cells"] if isinstance(raw_j, dict) and "cells" in raw_j else raw_j
            df = pd.DataFrame(cells)
        else:
            df = pd.read_csv(uploaded_file)
        label = f"Archivo Cargado: {fname}"
    elif source_mode == "SESSION" and session_df is not None and len(session_df) > 0:
        df = session_df.copy()
        label = "Dataset Activo en Sesión Streamlit"
    elif source_mode == "BENCHMARK_2000":
        bench_p = root_dir / "data" / "dataset_2000_datos.csv"
        df = pd.read_csv(bench_p)
        label = "BENCHMARK_2000 (dataset_2000_datos.csv — Auditoría Efecto Techo)"
    else:
        payload = load_or_create_seed_dataset()
        df = pd.DataFrame(payload["cells"])
        label = "SEED_800 (seed_geospatial_peru.json — Corpus Primario con Series 15d)"

    df = compute_derived_hydrological_features(df)
    if "flood_event_target" not in df.columns:
        df["flood_event_target"] = df.get("historical_flood_target", pd.Series(np.zeros(len(df), dtype=int))).astype(int)

    cols_hash = [c for c in FEATURE_COLUMNS + ["flood_event_target"] if c in df.columns]
    sha256_hex = compute_dataframe_sha256(df, columns=cols_hash)
    return df, label, sha256_hex


def preview_partition_and_viability(
    df: pd.DataFrame,
    split_mode: str,
    embargo_days: int,
    spatial_buffer_km: float,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Previsualiza instantáneamente el diagnóstico de viabilidad y los tamaños exactos 70/15/15 antes de entrenar."""
    viab = audit_dataset_viability_and_bias(df)
    split_res = create_protocol_70_15_15_split(
        df, mode=split_mode, embargo_days=embargo_days, spatial_buffer_km=spatial_buffer_km
    )
    return viab, split_res["summary"]


def list_saved_protocol_runs() -> List[Dict[str, Any]]:
    """Lista las ejecuciones persistidas en disco en orden cronológico inverso."""
    idx = ExperimentArtifactManager.load_index()
    valid = [item for item in reversed(idx) if Path(item.get("manifest_path", "")).exists()]
    return valid


def load_saved_protocol_manifest(manifest_path: str) -> Dict[str, Any]:
    with open(manifest_path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_protocol_dataframes(manifest: Dict[str, Any]) -> Dict[str, pd.DataFrame]:
    """Construye todas las tablas analíticas estructuradas del experimento para UI y exportación."""
    models = manifest.get("models", [])

    # 1. Tabla principal de desempeño en Validación (15%) y Prueba Sellada (15%)
    perf_rows: List[Dict[str, Any]] = []
    hp_rows: List[Dict[str, Any]] = []
    ci_rows: List[Dict[str, Any]] = []

    for m in models:
        mv = m["metrics_val_opt"]
        mt05 = m["metrics_test_050"]
        mto = m["metrics_test_opt"]
        cal = m["test_calibration_diagnostics"]
        pi = m["test_predictive_intervals"]
        moran = m["test_residuals_morans_i"]
        stop = m["training_stopping"]

        perf_rows.append(
            {
                "Modelo": ("🏆 " if m["is_selected_champion"] else "") + m["display_name"],
                "Clave": m["model_key"],
                "Umbral τ* (D_val)": m["optimal_threshold"],
                "Calibración": m["calibration"]["selected_method"],
                "Val AUC-PR": mv["pr_auc"],
                "Val Brier": mv["brier_score"],
                "Test AUC-ROC": mto["roc_auc"],
                "Test AUC-PR": mto["pr_auc"],
                "Test F1 (τ*)": mto["f1_score"],
                "Test Recall (τ*)": mto["recall"],
                "Test F1 (0.50)": mt05["f1_score"],
                "Test Brier": cal["brier_score"],
                "Test ECE": cal["ece"],
                "BSS (Skill R²)": cal["brier_skill_score_r2"],
                "Tjur R²": cal["tjur_discrimination_r2"],
                "Cobertura IC 90%": pi["empirical_group_coverage"],
                "I Moran Res. (p)": f"{moran['morans_i']:.3f} ({moran['p_value']:.3f})",
            }
        )

        hp_trace = m["hyperparameters_trace"]
        opt = m["optuna_tuning"]
        hp_rows.append(
            {
                "Modelo": m["display_name"],
                "Modo Sintonización": "Optuna TPE" if opt.get("tuned") else opt.get("mode", "Fijo"),
                "Trials (Compl./Podados)": f"{opt.get('trials_completed', 0)} / {opt.get('trials_pruned', 0)}",
                "Mejor J_Optuna (D_train)": opt.get("best_objective_j"),
                "Iteración/Época Parada": stop.get("best_iteration_or_epoch"),
                "Early Stopping Activo": "Sí" if stop.get("stopped_early") else "No",
                "Tiempo Fit (s)": stop.get("fit_seconds"),
                "Valores Iniciales Propuestos": json.dumps(hp_trace["initial_proposed"], ensure_ascii=False),
                "Parámetros Seleccionados": json.dumps(hp_trace["selected_after_tuning"], ensure_ascii=False),
                "Referencia Anexo A Artículo": json.dumps(hp_trace["paper_annex_a_reference"], ensure_ascii=False),
            }
        )

        ci = m["test_bootstrap_ci_95"]
        ci_rows.append(
            {
                "Modelo": m["display_name"],
                "AUC-ROC [IC 95%]": f"{ci['roc_auc']['mean']:.4f} [{ci['roc_auc']['ci95_lower']:.4f}, {ci['roc_auc']['ci95_upper']:.4f}]",
                "AUC-PR [IC 95%]": f"{ci['pr_auc']['mean']:.4f} [{ci['pr_auc']['ci95_lower']:.4f}, {ci['pr_auc']['ci95_upper']:.4f}]",
                "F1-Score [IC 95%]": f"{ci['f1_score']['mean']:.4f} [{ci['f1_score']['ci95_lower']:.4f}, {ci['f1_score']['ci95_upper']:.4f}]",
                "Recall [IC 95%]": f"{ci['recall']['mean']:.4f} [{ci['recall']['ci95_lower']:.4f}, {ci['recall']['ci95_upper']:.4f}]",
                "Specificity [IC 95%]": f"{ci['specificity']['mean']:.4f} [{ci['specificity']['ci95_lower']:.4f}, {ci['specificity']['ci95_upper']:.4f}]",
            }
        )

    # 2. Tabla de pruebas estadísticas frente a Línea Base AHP con corrección Holm-Bonferroni y FDR
    stat_bat = manifest.get("statistical_hypothesis_battery_test", {})
    vs_base = stat_bat.get("models_vs_baseline_corrected", [])
    stat_rows: List[Dict[str, Any]] = []
    for r in vs_base:
        stat_rows.append(
            {
                "Modelo IA": r["display_name"],
                "Δ AUC-ROC vs AHP": r["delta_roc_auc"],
                "DeLong Z": r["delong_z"],
                "DeLong p (crudo)": r["p_value"],
                "DeLong p (Holm-Bonferroni)": r["p_holm_bonferroni"],
                "DeLong p (FDR B-H)": r["p_benjamini_hochberg"],
                "McNemar χ²": r["mcnemar_chi2"],
                "McNemar p": r["mcnemar_p_value"],
                "Diebold-Mariano HLN (Brier)": r["dm_brier_hln"],
                "DM p (Holm)": r["dm_brier_p_holm"],
                "Rechaza H0 (α=0.05 Holm)": "Sí" if r["significant_holm_005"] else "No",
            }
        )

    # 3. Comparaciones pareadas del Campeón frente a los demás modelos de IA
    champ_rows: List[Dict[str, Any]] = []
    for c in manifest.get("statistical_tests_suite", {}).get("champion_vs_challengers_tests", []):
        champ_rows.append(
            {
                "Campeón": c["champion_key"],
                "Modelo Comparado": c["challenger_name"],
                "Δ AUC-ROC": c["delong"]["delta_auc"],
                "DeLong p": c["delong"]["p_value"],
                "McNemar χ²": c["mcnemar"]["statistic_chi2"],
                "McNemar p": c["mcnemar"]["p_value"],
                "Diebold-Mariano HLN": c["diebold_mariano_brier"]["dm_hln_statistic"],
                "DM p (Holm)": c["diebold_mariano_brier"].get("p_holm_adjusted", c["diebold_mariano_brier"]["p_value"]),
            }
        )

    return {
        "performance": pd.DataFrame(perf_rows),
        "hyperparameters": pd.DataFrame(hp_rows),
        "bootstrap_ci": pd.DataFrame(ci_rows),
        "vs_baseline_stats": pd.DataFrame(stat_rows),
        "champion_vs_others": pd.DataFrame(champ_rows),
    }


def plot_learning_curves_grid(manifest: Dict[str, Any]) -> plt.Figure:
    """Grafica las curvas de aprendizaje (`train_loss` vs `val_loss`) y marca el punto óptimo de Early Stopping."""
    curve_models = [
        m for m in manifest.get("models", []) if len(m.get("training_stopping", {}).get("learning_curve", [])) >= 2
    ]
    n_m = max(1, len(curve_models))
    ncols = 2 if n_m > 1 else 1
    nrows = int(np.ceil(n_m / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(13, 4.2 * nrows), squeeze=False)
    flat_axes = axes.ravel()

    for idx, m in enumerate(curve_models):
        ax = flat_axes[idx]
        lc = pd.DataFrame(m["training_stopping"]["learning_curve"])
        col_hex = MODEL_COLORS.get(m["model_key"], "#1e40af")
        ax.plot(lc["step"], lc["train_loss"], label="Train Loss (D_train 70%)", color=col_hex, lw=1.8, alpha=0.85)
        if "val_loss" in lc.columns:
            ax.plot(lc["step"], lc["val_loss"], "--", label="Val Loss (D_val 15%)", color="#0f172a", lw=2.0)
        best_step = m["training_stopping"].get("best_iteration_or_epoch")
        if best_step is not None:
            ax.axvline(best_step, color="#dc2626", linestyle=":", lw=1.5, label=f"Óptimo restaurado ({best_step})")
        ax.set_title(f"{m['display_name']}", fontsize=10, fontweight="bold")
        ax.set_xlabel("Época / Iteración / Árboles")
        ax.set_ylabel("Log-Loss / BCE")
        ax.grid(alpha=0.28)
        ax.legend(fontsize=8)

    for extra_idx in range(len(curve_models), len(flat_axes)):
        flat_axes[extra_idx].axis("off")

    fig.suptitle("Curvas de Aprendizaje y Restauración de Pesos por Early Stopping (D_train vs D_val)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    return fig


def plot_roc_pr_calibration_triptych(manifest: Dict[str, Any]) -> plt.Figure:
    """Genera el tríptico científico sobre la bóveda sellada D_test (15%): ROC, PR y Calibración."""
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.8))
    for m in manifest.get("models", []):
        mk = m["model_key"]
        color = MODEL_COLORS.get(mk, "#334155")
        lw = 2.4 if m["is_selected_champion"] else 1.5
        mt = m["metrics_test_opt"]
        cal = m["test_calibration_diagnostics"]

        axes[0].plot(
            mt["roc_curve"]["fpr"],
            mt["roc_curve"]["tpr"],
            color=color,
            lw=lw,
            label=f"{m['display_name'][:22]} ({mt['roc_auc']:.3f})",
        )
        axes[1].plot(
            mt["pr_curve"]["recall"],
            mt["pr_curve"]["precision"],
            color=color,
            lw=lw,
            label=f"{m['display_name'][:22]} ({mt['pr_auc']:.3f})",
        )
        bins_df = pd.DataFrame(cal.get("reliability_bins", []))
        if len(bins_df) > 0:
            axes[2].plot(
                bins_df["mean_predicted_prob"],
                bins_df["observed_frequency"],
                "o-",
                color=color,
                lw=lw,
                markersize=4,
                label=f"{m['display_name'][:18]} (Brier={cal['brier_score']:.3f})",
            )

    axes[0].plot([0, 1], [0, 1], "k--", lw=0.9, alpha=0.6)
    axes[2].plot([0, 1], [0, 1], "k--", lw=0.9, alpha=0.6, label="Calibración perfecta")
    axes[0].set(title="(a) Curvas ROC en Prueba Sellada D_test (15%)", xlabel="1 − Especificidad (FPR)", ylabel="Sensibilidad (TPR)")
    axes[1].set(title="(b) Curvas Precision-Recall en D_test (15%)", xlabel="Sensibilidad (Recall)", ylabel="Precisión")
    axes[2].set(title="(c) Diagrama de Confiabilidad y Calibración", xlabel="Probabilidad Predicha Media", ylabel="Frecuencia Empírica")
    for ax in axes:
        ax.grid(alpha=0.28)
        ax.legend(fontsize=7.3, loc="best")
    fig.tight_layout()
    return fig


def plot_shap_and_temporal_attention(manifest: Dict[str, Any], model_key: str) -> plt.Figure:
    """Grafica el Top-12 de importancia global SHAP del modelo elegido y la atención temporal 15d de CNN+LSTM."""
    models = manifest.get("models", [])
    target_m = next((m for m in models if m["model_key"] == model_key), models[0])
    cnn_m = next((m for m in models if m["model_key"] == "HYBRID_CNN_LSTM"), None)
    attn = cnn_m.get("training_stopping", {}).get("mean_temporal_attention_15d") if cnn_m else None

    ncols = 2 if attn else 1
    fig, axes = plt.subplots(1, ncols, figsize=(14 if ncols == 2 else 8, 5.0), squeeze=False)
    ax0 = axes[0, 0]

    shap_df = pd.DataFrame(target_m.get("shap_global_importance", [])[:12]).iloc[::-1]
    if len(shap_df) > 0:
        val_col = "mean_abs_shap" if "mean_abs_shap" in shap_df.columns else shap_df.select_dtypes("number").columns[0]
        lbl_col = "label" if "label" in shap_df.columns else ("feature" if "feature" in shap_df.columns else shap_df.columns[0])
        ax0.barh(shap_df[lbl_col], shap_df[val_col], color=MODEL_COLORS.get(model_key, "#2563eb"), alpha=0.88)
        ax0.set_title(f"(a) Top-12 Importancia Global SHAP — {target_m['display_name']}", fontsize=10, fontweight="bold")
        ax0.set_xlabel("Contribución Marginal Media |φ_j|")
        ax0.grid(axis="x", alpha=0.3)

    if attn and ncols == 2:
        ax1 = axes[0, 1]
        days_lbl = [f"t-{14 - i}" if i < 14 else "t0" for i in range(len(attn))]
        attn_pct = np.asarray(attn, dtype=float) * 100.0
        bars = ax1.bar(days_lbl, attn_pct, color="#ea580c", alpha=0.85)
        for b in bars[-3:]:
            b.set_color("#dc2626")
        ax1.axhline(100.0 / max(1, len(attn)), color="#475569", linestyle="--", lw=1.1, label="Atención uniforme (6.67%)")
        ax1.set_title("(b) Perfil de Atención Temporal Softmax 15d (2D-CNN+LSTM)", fontsize=10, fontweight="bold")
        ax1.set_ylabel("Peso Medio de Atención (%)")
        ax1.set_xlabel("Ventana Pluviométrica Antecedente")
        ax1.tick_params(axis="x", rotation=45)
        ax1.grid(axis="y", alpha=0.3)
        ax1.legend(fontsize=8)

    fig.tight_layout()
    return fig


def plot_geospatial_risk_and_residuals(manifest: Dict[str, Any], model_key: str) -> Optional[plt.Figure]:
    """Representa geoespacialmente los niveles CENEPRED predichos y los residuos espaciales en D_test."""
    test_csv = manifest.get("artifacts", {}).get("test_predictions_csv")
    if not test_csv or not Path(test_csv).exists():
        return None
    df_te = pd.read_csv(test_csv)
    prob_col = f"prob_{model_key}"
    if prob_col not in df_te.columns or not {"center_lon", "center_lat"}.issubset(df_te.columns):
        return None

    probs = df_te[prob_col].values
    residuals = df_te["flood_event_target"].values - probs
    m_info = next((m for m in manifest["models"] if m["model_key"] == model_key), manifest["models"][0])
    moran = m_info["test_residuals_morans_i"]

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.6))
    sc0 = axes[0].scatter(
        df_te["center_lon"], df_te["center_lat"], c=probs, cmap="RdYlGn_r", vmin=0.0, vmax=1.0, s=42, edgecolors="k", linewidths=0.3
    )
    plt.colorbar(sc0, ax=axes[0], label="Probabilidad Calibrada de Inundación p̂(s)")
    axes[0].set(
        title=f"(a) Mapa Geoespacial de Susceptibilidad/Amenaza ({model_key})",
        xlabel="Longitud (° O, EPSG:4326)",
        ylabel="Latitud (° S, EPSG:4326)",
    )
    axes[0].grid(alpha=0.3)

    sc1 = axes[1].scatter(
        df_te["center_lon"], df_te["center_lat"], c=residuals, cmap="coolwarm", vmin=-1.0, vmax=1.0, s=42, edgecolors="k", linewidths=0.3
    )
    plt.colorbar(sc1, ax=axes[1], label="Residuo Probabilístico (y − p̂)")
    axes[1].set(
        title=f"(b) Residuos Espaciales | I de Moran = {moran['morans_i']:.3f} (p = {moran['p_value']:.3f})",
        xlabel="Longitud (° O, EPSG:4326)",
        ylabel="Latitud (° S, EPSG:4326)",
    )
    axes[1].grid(alpha=0.3)
    fig.tight_layout()
    return fig


def _df_to_gfm_table(df: pd.DataFrame) -> str:
    """Convierte un DataFrame a tabla GitHub-Flavored Markdown sin requerir el paquete opcional `tabulate`."""
    if df is None or len(df.columns) == 0:
        return "_Sin datos disponibles._"
    cols = [str(c) for c in df.columns]
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join(["---"] * len(cols)) + " |"
    body = [
        "| " + " | ".join(str(v).replace("|", "\\|") for v in row) + " |"
        for row in df.itertuples(index=False, name=None)
    ]
    return "\n".join([header, sep] + body)


def generate_scientific_markdown_report(manifest: Dict[str, Any], tables: Dict[str, pd.DataFrame]) -> str:
    """Genera un informe científico estructurado en Markdown listo para anexo metodológico Q1."""
    rep = manifest["reproducibility"]
    hw = rep["hardware_and_env"]
    sp = manifest["split_summary"]
    ch = manifest["champion_test_headline"]
    fr = manifest["statistical_hypothesis_battery_test"]["friedman_omnibus"]

    lines = [
        f"# Informe Científico Reproducible — `{manifest['experiment_id']}`",
        "",
        f"- **Protocolo:** `{manifest['protocol_version']}`",
        f"- **Fecha UTC:** `{manifest['created_at_utc']}`",
        f"- **Dataset:** `{rep['dataset_name']}` (`SHA-256: {rep['dataset_sha256'][:16]}...`)",
        f"- **Semilla determinista:** `{rep['seed']}` | **Hardware:** `{hw['os_platform']}` ({hw['cpu_count_logical']} hilos CPU, RAM {hw['ram_total_gb']} GB)",
        "",
        "## 1. Partición 70 / 15 / 15 Libre de Fuga Espaciotemporal",
        f"- **Modo:** `{sp['mode']}` — {sp['notes']}",
        f"- **Entrenamiento (D_train):** `{sp['train_count']}` celdas ({sp['train_pct']}%) | Fechas: `{sp['train_dates']}`",
        f"- **Validación Externa (D_val):** `{sp['val_count']}` celdas ({sp['val_pct']}%) | Fechas: `{sp['val_dates']}`",
        f"- **Prueba Final Sellada (D_test):** `{sp['test_count']}` celdas ({sp['test_pct']}%) | Fechas: `{sp['test_dates']}`",
        "",
        "## 2. Modelo Campeón Seleccionado en D_val y Resultado en Bóveda D_test",
        f"- **Campeón:** **{ch['champion_name']}** (`{ch['champion_key']}`, umbral operativo $\\tau^* = {ch['optimal_threshold']}$)",
        f"- **Métricas en D_test (15%):** `AUC-ROC = {ch['roc_auc']:.4f}`, `AUC-PR = {ch['pr_auc']:.4f}`, `F1 = {ch['f1_score']:.4f}`, `Recall = {ch['recall']:.4f}`, `Brier = {ch['brier_score']:.4f}`, `ECE = {ch['ece']:.4f}`",
        f"- **Prueba Ómnibus de Friedman / Iman-Davenport:** `F_ID = {fr.get('iman_davenport_f', 0.0)}`, `p = {fr.get('iman_davenport_p_value', 1.0)}`",
        "",
        "## 3. Tabla Comparativa de Rendimiento y Calibración",
        _df_to_gfm_table(tables["performance"]),
        "",
        "## 4. Pruebas Estadísticas Pareadas Frente a Línea Base AHP (Ajuste Holm-Bonferroni)",
        _df_to_gfm_table(tables["vs_baseline_stats"]) if len(tables["vs_baseline_stats"]) else "_Sin modelos IA comparados._",
        "",
        "## 5. Trazabilidad de Hiperparámetros (Iniciales vs. Optimizados vs. Anexo A)",
        _df_to_gfm_table(tables["hyperparameters"]),
    ]
    return "\n".join(lines)


def generate_scientific_excel_report(manifest: Dict[str, Any], tables: Dict[str, pd.DataFrame]) -> bytes:
    """Exporta un libro Excel `.xlsx` multipestaña con formato editorial corporativo."""
    buf = io.BytesIO()
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")

    meta_df = pd.DataFrame(
        [
            {"Atributo": "Experiment ID", "Valor": manifest["experiment_id"]},
            {"Atributo": "Protocolo", "Valor": manifest["protocol_version"]},
            {"Atributo": "Dataset", "Valor": manifest["reproducibility"]["dataset_name"]},
            {"Atributo": "Dataset SHA-256", "Valor": manifest["reproducibility"]["dataset_sha256"]},
            {"Atributo": "Modo Partición", "Valor": manifest["split_summary"]["mode"]},
            {"Atributo": "Filas Train / Val / Test", "Valor": f"{manifest['split_summary']['train_count']} / {manifest['split_summary']['val_count']} / {manifest['split_summary']['test_count']}"},
            {"Atributo": "Modelo Campeón (D_val)", "Valor": manifest["champion_test_headline"]["champion_name"]},
            {"Atributo": "Campeón Test AUC-ROC", "Valor": manifest["champion_test_headline"]["roc_auc"]},
            {"Atributo": "Campeón Test Brier", "Valor": manifest["champion_test_headline"]["brier_score"]},
        ]
    )

    sheets_order = [
        ("01_Resumen_Control", meta_df),
        ("02_Desempeno_Calibracion", tables["performance"]),
        ("03_Intervalos_Bootstrap95", tables["bootstrap_ci"]),
        ("04_Pruebas_vs_AHP_Holm", tables["vs_baseline_stats"]),
        ("05_Campeon_vs_Modelos", tables["champion_vs_others"]),
        ("06_Hiperparametros_Traza", tables["hyperparameters"]),
    ]

    for sheet_name, df_sheet in sheets_order:
        ws = wb.create_sheet(title=sheet_name[:31])
        if df_sheet is None or len(df_sheet.columns) == 0:
            ws.cell(row=1, column=1, value="Sin registros aplicables en esta corrida.")
            continue
        for c_i, col_name in enumerate(df_sheet.columns, start=1):
            c = ws.cell(row=1, column=c_i, value=str(col_name))
            c.fill = header_fill
            c.font = header_font
            c.alignment = Alignment(horizontal="center", vertical="center")
        for r_i, row_tup in enumerate(df_sheet.itertuples(index=False), start=2):
            for c_i, val in enumerate(row_tup, start=1):
                ws.cell(row=r_i, column=c_i, value=val)
        for col_cells in ws.columns:
            max_l = max(len(str(cell.value or "")) for cell in col_cells)
            ws.column_dimensions[get_column_letter(col_cells[0].column)].width = min(55, max(13, max_l + 3))

    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def generate_scientific_docx_report(manifest: Dict[str, Any], tables: Dict[str, pd.DataFrame]) -> Optional[bytes]:
    """Genera un informe científico editable en formato Microsoft Word (`.docx`)."""
    try:
        from docx import Document
    except ImportError:
        return None

    doc = Document()
    doc.add_heading(f"Informe Científico SIPGI-IA — {manifest['experiment_id']}", level=1)
    sp = manifest["split_summary"]
    ch = manifest["champion_test_headline"]
    rep = manifest["reproducibility"]

    doc.add_paragraph(
        f"Protocolo: {manifest['protocol_version']} | Semilla: {rep['seed']} | "
        f"Dataset: {rep['dataset_name']} (SHA-256: {rep['dataset_sha256'][:16]}...)."
    )

    doc.add_heading("1. Partición 70/15/15 y Prevención de Data Leakage", level=2)
    doc.add_paragraph(
        f"Modo aplicado: {sp['mode']}. {sp['notes']} "
        f"Distribución efectiva: Entrenamiento = {sp['train_count']} ({sp['train_pct']}%), "
        f"Validación Externa = {sp['val_count']} ({sp['val_pct']}%), "
        f"Prueba Sellada = {sp['test_count']} ({sp['test_pct']}%)."
    )

    doc.add_heading("2. Selección del Modelo Campeón y Evaluación Final", level=2)
    doc.add_paragraph(
        f"Campeón seleccionado sobre D_val (15%): {ch['champion_name']} (τ* = {ch['optimal_threshold']}). "
        f"En la evaluación única sobre D_test (15%) alcanzó AUC-ROC = {ch['roc_auc']:.4f}, "
        f"AUC-PR = {ch['pr_auc']:.4f}, F1 = {ch['f1_score']:.4f}, Recall = {ch['recall']:.4f}, "
        f"Brier = {ch['brier_score']:.4f} y ECE = {ch['ece']:.4f}."
    )

    for sec_title, tbl_key in [
        ("3. Comparación de Modelos en D_val y D_test", "performance"),
        ("4. Pruebas Estadísticas Pareadas con Corrección de Holm-Bonferroni", "vs_baseline_stats"),
        ("5. Intervalos de Confianza Bootstrap Estratificado (95%)", "bootstrap_ci"),
    ]:
        df_t = tables.get(tbl_key)
        if df_t is not None and len(df_t) > 0:
            doc.add_heading(sec_title, level=2)
            t = doc.add_table(rows=1, cols=len(df_t.columns))
            t.style = "Table Grid"
            for j, col_n in enumerate(df_t.columns):
                t.rows[0].cells[j].text = str(col_n)
            for row_vals in df_t.itertuples(index=False):
                cells = t.add_row().cells
                for j, v in enumerate(row_vals):
                    cells[j].text = str(v)

    out = io.BytesIO()
    doc.save(out)
    out.seek(0)
    return out.getvalue()
