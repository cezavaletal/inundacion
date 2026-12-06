"""
Página 12: Laboratorio Integral del Protocolo Científico 70 / 15 / 15 (Sección 11 — 14 Paneles Oficiales).
Permite configurar, auditar, optimizar con Optuna (SQLite), supervisar curvas de aprendizaje,
evaluar estadísticamente (McNemar, DeLong, Diebold-Mariano HLN, Friedman, Wilcoxon, Holm-Bonferroni),
inspeccionar SHAP + Atención Temporal 15d, visualizar riesgos geoespaciales, descargar checkpoints (.pt/.joblib)
y generar automáticamente informes científicos (Markdown, Excel .xlsx y Word .docx).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_BACKEND_DIR = _ROOT_DIR / "backend"
for _p in [str(_BACKEND_DIR), str(_ROOT_DIR)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pandas as pd
import streamlit as st

from app.ml.protocol_runner import (
    ALL_PROTOCOL_MODELS,
    INITIAL_SEED_HYPERPARAMETERS,
    run_scientific_protocol_70_15_15,
)
from streamlit_app.modules.database import log_audit_event
from streamlit_app.modules.protocol_bridge import (
    build_protocol_dataframes,
    generate_scientific_docx_report,
    generate_scientific_excel_report,
    generate_scientific_markdown_report,
    list_saved_protocol_runs,
    load_protocol_dataset_source,
    load_saved_protocol_manifest,
    plot_geospatial_risk_and_residuals,
    plot_learning_curves_grid,
    plot_roc_pr_calibration_triptych,
    plot_shap_and_temporal_attention,
    preview_partition_and_viability,
)
from streamlit_app.modules.ui_helpers import (
    init_session_state,
    render_scientific_figure_card,
    render_scientific_table,
    render_sidebar_data_controls,
)

st.set_page_config(
    page_title="Protocolo 70/15/15 | SIPGI-IA",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()
if "protocol_running_lock" not in st.session_state:
    st.session_state.protocol_running_lock = False

render_sidebar_data_controls()
log_audit_event(
    "PROTOCOLO_70_15_15",
    "Acceso a Consola Científica de 14 Paneles (Protocolo 70/15/15)",
    username=st.session_state.username,
    role=st.session_state.user_role,
)

st.title("🔬 Laboratorio Científico de Entrenamiento, Validación 70/15/15 y Optimización")
st.caption(
    "Protocolo Q1 libre de fuga espaciotemporal · Aislamiento D_train (70%) / D_val (15%) / D_test (15%) · "
    "Optuna RDBStorage SQLite · Calibración Platt/Isotónica · McNemar, DeLong, Diebold-Mariano HLN, Friedman y Holm"
)

# ==============================================================================
# PANELES 1 Y 2: CONFIGURACIÓN DE DATASETS + EXPLORACIÓN Y VIABILIDAD
# ==============================================================================
st.header("1–2. Configuración de Datasets, Exploración y Viabilidad Experimental")
col_src1, col_src2 = st.columns([1.6, 1.4])
with col_src1:
    source_options = {
        "🟢 Corpus Primario SEED_800 (JSON nativo con series diarias 15d, 10 cuencas, 2017–2025)": "SEED_800",
        "🟡 Corpus Auditoría BENCHMARK_2000 (CSV 2,000 filas — Control Efecto Techo)": "BENCHMARK_2000",
        "📤 Cargar archivo externo (CSV / JSON — incl. Validación País Externo)": "UPLOAD",
    }
    if st.session_state.get("custom_dataset") is not None:
        source_options = {"🔵 Dataset Activo en Sesión Streamlit": "SESSION", **source_options}

    chosen_src_lbl = st.selectbox("Fuente de Datos Experimental:", list(source_options.keys()), index=0)
    chosen_src_mode = source_options[chosen_src_lbl]

with col_src2:
    uploaded_ds = None
    if chosen_src_mode == "UPLOAD":
        uploaded_ds = st.file_uploader("Subir CSV o JSON con las 21 variables físicas:", type=["csv", "json"])

if chosen_src_mode == "UPLOAD" and uploaded_ds is None:
    st.info("Sube un archivo CSV o JSON para iniciar el diagnóstico automático.")
    st.stop()

df_exp, ds_label, ds_sha256 = load_protocol_dataset_source(
    chosen_src_mode, session_df=st.session_state.get("custom_dataset"), uploaded_file=uploaded_ds
)

# ==============================================================================
# PANELES 3, 4, 5 Y 6: PARTICIÓN 70/15/15, MODELOS, CV INTERNA Y OPTUNA
# ==============================================================================
st.header("3–6. Configuración Experimental: Partición 70/15/15, Modelos, CV y Optuna")

tab_cfg_split, tab_cfg_models, tab_cfg_cv_opt = st.tabs(
    ["📐 3. Partición 70/15/15", "🤖 4. Selección e Hiperparámetros por Modelo", "⚙️ 5–6. Validación Cruzada Interna y Optuna"]
)

with tab_cfg_split:
    c_sp1, c_sp2, c_sp3 = st.columns(3)
    with c_sp1:
        split_label_map = {
            "E1: Bloques Cronológicos Atómicos + Embargo (Principal)": "CHRONOLOGICAL_ATOMIC",
            "E2-A: Cuencas Hidrográficas Completas Fuera (Geográfico)": "GEOGRAPHIC_WHOLE_BASIN",
            "E2-B: Sub-bloques Contiguos con Buffer Haversine": "GEOGRAPHIC_CONTIGUOUS_BUFFER",
        }
        sel_split_lbl = st.selectbox("Diseño de Partición 70 / 15 / 15:", list(split_label_map.keys()), index=0)
        split_mode = split_label_map[sel_split_lbl]
    with c_sp2:
        embargo_days = st.slider("Embargo Temporal Hidrológico (días):", min_value=0, max_value=30, value=15, step=1)
    with c_sp3:
        spatial_buffer_km = st.slider(
            "Buffer Métrico de Exclusión Espacial (km):", min_value=0.0, max_value=10.0, value=2.9, step=0.1
        )

    viab_preview, split_preview = preview_partition_and_viability(
        df_exp, split_mode=split_mode, embargo_days=embargo_days, spatial_buffer_km=spatial_buffer_km
    )

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Muestra Total (SHA-256)", f"{len(df_exp):,}", f"{ds_sha256[:10]}...")
    k2.metric("D_train (~70%)", f"{split_preview['train_count']} ({split_preview['train_pct']}%)", f"Pos: {100*split_preview['train_pos_rate']:.1f}%")
    k3.metric("D_val (~15%)", f"{split_preview['val_count']} ({split_preview['val_pct']}%)", f"Pos: {100*split_preview['val_pos_rate']:.1f}%")
    k4.metric("D_test Bóveda (~15%)", f"{split_preview['test_count']} ({split_preview['test_pct']}%)", f"Pos: {100*split_preview['test_pos_rate']:.1f}%")
    k5.metric("EPV Meta RF+XGB / VIF Máx", f"{viab_preview['sample_viability']['hybrid_rf_xgb_meta_epv']}", f"VIF={viab_preview['max_vif']}")

    st.caption(
        f"**Fechas Train:** `{split_preview['train_dates']}` · **Fechas Val:** `{split_preview['val_dates']}` · "
        f"**Fechas Test:** `{split_preview['test_dates']}` · **Detalle:** {split_preview['notes']}"
    )
    for w_msg in viab_preview.get("methodological_warnings", []):
        st.warning(f"⚠️ {w_msg}")

with tab_cfg_models:
    st.markdown(
        "Selecciona un **modelo individual** o el **ensamble completo de 6 modelos** (la línea base `RULE_BASELINE` se incluye "
        "automáticamente como control para las pruebas pareadas de hipótesis). Si activas edición manual en un modelo, se aplicarán "
        "esos valores exactos en lugar de búsqueda libre."
    )
    selectable_ai = [m for m in ALL_PROTOCOL_MODELS if m != "RULE_BASELINE"]
    chosen_models = st.multiselect(
        "Modelos de IA a Entrenar y Comparar:",
        options=selectable_ai,
        default=selectable_ai,
    )
    custom_hp_overrides: Dict[str, Dict[str, Any]] = {}
    use_manual_hp = st.checkbox("🛠️ Personalizar manualmente hiperparámetros iniciales / fijos", value=False)
    if use_manual_hp:
        mc1, mc2, mc3 = st.columns(3)
        with mc1:
            st.markdown("**Random Forest & XGBoost**")
            rf_est = st.number_input("RF n_estimators", 80, 400, INITIAL_SEED_HYPERPARAMETERS["RANDOM_FOREST"]["n_estimators"], 20)
            rf_dep = st.slider("RF max_depth", 4, 16, INITIAL_SEED_HYPERPARAMETERS["RANDOM_FOREST"]["max_depth"])
            xgb_lr = st.number_input("XGB learning_rate", 0.01, 0.20, INITIAL_SEED_HYPERPARAMETERS["XGBOOST"]["learning_rate"], 0.01, format="%.3f")
            xgb_dep = st.slider("XGB max_depth", 3, 8, INITIAL_SEED_HYPERPARAMETERS["XGBOOST"]["max_depth"])
            custom_hp_overrides["RANDOM_FOREST"] = {"n_estimators": int(rf_est), "max_depth": int(rf_dep)}
            custom_hp_overrides["XGBOOST"] = {"learning_rate": float(xgb_lr), "max_depth": int(xgb_dep)}
        with mc2:
            st.markdown("**LightGBM & Híbrido RF+XGB**")
            lgb_lv = st.slider("LightGBM num_leaves", 7, 45, INITIAL_SEED_HYPERPARAMETERS["LIGHTGBM"]["num_leaves"])
            lgb_mcs = st.slider("LightGBM min_child_samples", 8, 40, INITIAL_SEED_HYPERPARAMETERS["LIGHTGBM"]["min_child_samples"])
            hyb_c = st.number_input("Híbrido RF+XGB meta_c (L2)", 0.05, 5.0, INITIAL_SEED_HYPERPARAMETERS["HYBRID_RF_XGB"]["meta_c"], 0.1)
            custom_hp_overrides["LIGHTGBM"] = {"num_leaves": int(lgb_lv), "min_child_samples": int(lgb_mcs)}
            custom_hp_overrides["HYBRID_RF_XGB"] = {"meta_c": float(hyb_c)}
        with mc3:
            st.markdown("**Híbrido 2D-CNN + LSTM**")
            cnn_prof = st.selectbox("Perfil de Capacidad CNN+LSTM", ["COMPACT_REGULARIZED", "PAPER_ORIGINAL"], index=0)
            cnn_lr = st.number_input("CNN+LSTM learning_rate", 0.0005, 0.0080, 0.0025, 0.0005, format="%.4f")
            cnn_drop = st.slider("CNN+LSTM dropout", 0.10, 0.50, 0.28, 0.02)
            custom_hp_overrides["HYBRID_CNN_LSTM"] = {
                "arch_profile": cnn_prof,
                "learning_rate": float(cnn_lr),
                "dropout": float(cnn_drop),
            }

with tab_cfg_cv_opt:
    co1, co2, co3 = st.columns(3)
    with co1:
        cv_map = {
            "Purged Spatial Block Group CV (Principal)": "SPATIAL_BLOCK_CV",
            "Rolling-Origin Ventana Expansiva (Temporal)": "ROLLING_ORIGIN_EXPANDING",
            "Rolling-Origin Ventana Deslizante (Deriva)": "ROLLING_ORIGIN_SLIDING",
            "Leave-One-Basin-Out (LOBO — Cuencas)": "LOBO",
            "Leave-One-Watershed-Out (LOWO — Vertientes)": "LOWO",
        }
        sel_cv_lbl = st.selectbox("Validación Cruzada Interna (solo dentro de D_train):", list(cv_map.keys()), index=0)
        cv_strategy = cv_map[sel_cv_lbl]
        k_folds_in = st.slider("Número de Folds Internos (K):", min_value=3, max_value=10, value=5)
    with co2:
        enable_optuna = st.checkbox("🧬 Activar Optimización Bayesiana Optuna (TPE + Pruner)", value=True)
        n_trials_opt = st.slider("Trials Optuna por Modelo (Límite seguro CPU):", min_value=2, max_value=50, value=8)
        persist_sqlite = st.checkbox("💾 Persistir estudios en SQLite (optuna_studies.db)", value=True)
        resume_optuna = st.checkbox("🔄 Reanudar estudio previo si coincide SHA-256", value=False)
    with co3:
        cnn_max_epochs = st.slider("Épocas Máximas 2D-CNN+LSTM (con Early Stopping):", min_value=15, max_value=90, value=40)
        min_recall_req = st.slider("Restricción Sensibilidad Mínima τ* (D_val):", min_value=0.70, max_value=0.95, value=0.85, step=0.01)
        calibration_pref = st.selectbox("Poscalibración en D_val:", ["auto", "platt", "none"], index=0)
        n_bootstraps = st.select_slider("Iteraciones Bootstrap IC 95%:", options=[100, 300, 500, 1000], value=500)

# ==============================================================================
# PANEL 7: EJECUCIÓN, CONTROL DE DUPLICADOS Y RECUPERACIÓN DE CORRIDAS
# ==============================================================================
st.header("7. Ejecución Supervisada, Control de Duplicados y Registro de Experimentos")

exec_col1, exec_col2, exec_col3 = st.columns([1.4, 1.2, 1.4])
with exec_col1:
    force_retrain = st.checkbox(
        "♻️ Forzar reentrenamiento (ignorar caché SHA-256 si existe corrida idéntica)", value=False
    )
    seed_val = st.number_input("Semilla Aleatoria Global (`SEED`):", min_value=1, max_value=99999, value=42)
with exec_col2:
    est_seconds = len(chosen_models) * (n_trials_opt * 1.4 if enable_optuna else 1.2) + (12 if "HYBRID_CNN_LSTM" in chosen_models else 2)
    st.info(f"⏱️ **Presupuesto estimado CPU:** `~{int(est_seconds)}–{int(est_seconds*1.8)} s`\n\n🔒 Protección activa contra doble ejecución.")
with exec_col3:
    run_btn = st.button(
        "🚀 Ejecutar Protocolo Científico 70/15/15",
        type="primary",
        use_container_width=True,
        disabled=(len(chosen_models) == 0 or st.session_state.protocol_running_lock),
    )

saved_runs = list_saved_protocol_runs()
if saved_runs:
    with st.expander(f"📂 Recuperar Experimento Persistido Previo ({len(saved_runs)} corridas auditadas en disco)", expanded=False):
        sel_saved = st.selectbox(
            "Seleccionar corrida:",
            options=saved_runs,
            format_func=lambda r: (
                f"{r['experiment_id']} | {r.get('split_mode')} | Campeón: {r.get('champion_model_key')} "
                f"(AUC={r.get('test_roc_auc_champion')}, Brier={r.get('test_brier_champion')})"
            ),
        )
        if st.button("📥 Cargar Manifiesto Seleccionado"):
            st.session_state.active_protocol_manifest = load_saved_protocol_manifest(sel_saved["manifest_path"])
            st.toast(f"Experimento `{sel_saved['experiment_id']}` restaurado sin pérdida.", icon="✅")
            st.rerun()

if run_btn:
    st.session_state.protocol_running_lock = True
    pbar = st.progress(0.0)
    pstatus = st.empty()

    def _ui_progress(frac: float, msg: str) -> None:
        pbar.progress(min(1.0, max(0.0, float(frac))))
        pstatus.markdown(f"🔬 **{int(frac * 100)}%** — {msg}")

    try:
        manifest_out = run_scientific_protocol_70_15_15(
            df_raw=df_exp,
            selected_models=["RULE_BASELINE"] + chosen_models,
            split_mode=split_mode,
            internal_cv_strategy=cv_strategy,
            k_folds=int(k_folds_in),
            embargo_days=int(embargo_days),
            spatial_buffer_km=float(spatial_buffer_km),
            enable_optuna=bool(enable_optuna),
            n_optuna_trials=int(n_trials_opt),
            cnn_max_epochs=int(cnn_max_epochs),
            min_recall_constraint=float(min_recall_req),
            calibration_preference=calibration_pref,
            n_bootstraps=int(n_bootstraps),
            manual_hyperparams=custom_hp_overrides if use_manual_hp else None,
            persist_optuna_sqlite=bool(persist_sqlite),
            resume_optuna=bool(resume_optuna),
            force_retrain=bool(force_retrain),
            seed=int(seed_val),
            progress_callback=_ui_progress,
        )
        st.session_state.active_protocol_manifest = manifest_out
        if manifest_out.get("loaded_from_dedup_cache"):
            pstatus.success(
                f"⚡ Configuración idéntica detectada por firma SHA-256 (`{manifest_out['config_signature'][:12]}...`): "
                f"resultado recuperado instantáneamente desde caché (`{manifest_out['experiment_id']}`) evitando entrenamiento duplicado."
            )
        else:
            pstatus.success(f"✅ Experimento `{manifest_out['experiment_id']}` completado y sellado criptográficamente.")
        log_audit_event(
            "PROTOCOLO_70_15_15",
            f"Corrida {manifest_out['experiment_id']} (cache={manifest_out.get('loaded_from_dedup_cache')})",
            username=st.session_state.username,
            role=st.session_state.user_role,
        )
    finally:
        st.session_state.protocol_running_lock = False

manifest = st.session_state.get("active_protocol_manifest")
if not manifest:
    st.info("👆 Configura los parámetros experimentales y pulsa **Ejecutar Protocolo Científico 70/15/15** (o carga una corrida previa).")
    st.stop()

# ==============================================================================
# PANELES 8 A 14: RESULTADOS, CURVAS, PRUEBAS Q1, SHAP, MAPA, MODELOS E INFORMES
# ==============================================================================
st.divider()
ch_head = manifest["champion_test_headline"]
st.success(
    f"🏆 **Modelo Campeón (seleccionado en D_val 15%):** `{ch_head['champion_name']}` (τ* = `{ch_head['optimal_threshold']}`) — "
    f"**Bóveda Sellada D_test (15%):** `AUC-ROC = {ch_head['roc_auc']:.4f}` · `AUC-PR = {ch_head['pr_auc']:.4f}` · "
    f"`F1 = {ch_head['f1_score']:.4f}` · `Recall = {ch_head['recall']:.4f}` · `Brier = {ch_head['brier_score']:.4f}` · "
    f"`ECE = {ch_head['ece']:.4f}` · `I Moran p = {ch_head['morans_i_p_value']:.3f}`"
)

tables = build_protocol_dataframes(manifest)

res_tabs = st.tabs(
    [
        "📉 8. Curvas de Aprendizaje",
        "📊 9. Comparación y Calibración",
        "🧪 10. Evaluación Estadística Q1",
        "🔍 11. Interpretabilidad SHAP + Atención",
        "🗺️ 12. Riesgo Geoespacial y Residuos",
        "💾 13–14. Descarga de Modelos e Informes",
    ]
)

with res_tabs[0]:
    fig_lc = plot_learning_curves_grid(manifest)
    render_scientific_figure_card(
        "8. Curvas de Aprendizaje (D_train 70% vs D_val 15%) y Restauración de Mejores Pesos",
        fig_lc,
        "Muestra la evolución de la pérdida logística en entrenamiento y validación externa. La línea vertical roja "
        "marca la época o iteración óptima restaurada automáticamente por Early Stopping antes de sobreajustar.",
        key_prefix=f"lc_{manifest['experiment_id']}",
    )
    render_scientific_table(
        "Trazabilidad de Hiperparámetros: Valores Iniciales Propuestos vs. Seleccionados vs. Anexo A",
        tables["hyperparameters"],
        "Distingue explícitamente los valores semilla propuestos, los óptimos hallados por Optuna dentro de D_train y los valores de referencia del manuscrito.",
        key_prefix=f"hp_{manifest['experiment_id']}",
    )

with res_tabs[1]:
    render_scientific_table(
        "9. Matriz Comparativa en Validación (15%) y Prueba Sellada (15%) con Calibración y Cobertura",
        tables["performance"],
        "Compara precisión, sensibilidad (a τ=0.50 y τ* calibrado), Brier Score, ECE, Brier Skill Score (BSS), R² de Tjur, cobertura de intervalos 90% e Índice I de Moran residual.",
        key_prefix=f"perf_{manifest['experiment_id']}",
    )
    fig_trip = plot_roc_pr_calibration_triptych(manifest)
    render_scientific_figure_card(
        "Tríptico Probabilístico en Bóveda Sellada D_test (15%): ROC, Precision-Recall y Confiabilidad",
        fig_trip,
        "Evalúa simultáneamente discriminación libre de umbral (ROC y PR) y confiabilidad empírica de probabilidades calibradas.",
        key_prefix=f"trip_{manifest['experiment_id']}",
    )
    render_scientific_table(
        "Intervalos de Confianza Bootstrap Estratificado al 95% sobre D_test",
        tables["bootstrap_ci"],
        "Cuantifica la incertidumbre muestral no paramétrica sobre el conjunto de prueba independiente.",
        key_prefix=f"boot_{manifest['experiment_id']}",
    )

with res_tabs[2]:
    fr_info = manifest["statistical_hypothesis_battery_test"]["friedman_omnibus"]
    if fr_info.get("applicable"):
        st.info(
            f"📐 **Prueba Ómnibus No Paramétrica de Friedman / Iman-Davenport ({fr_info['n_blocks']} bloques territoriales):** "
            f"`χ²_F = {fr_info['friedman_chi2']}` (`p = {fr_info['friedman_p_value']}`) · "
            f"`F_ID = {fr_info['iman_davenport_f']}` (`p = {fr_info['iman_davenport_p_value']}`) · "
            f"Diferencia Crítica Nemenyi (α=0.05) = `{fr_info['nemenyi_critical_difference_005']}` · "
            f"Rangos medios: `{fr_info['mean_ranks']}`"
        )
    render_scientific_table(
        "10A. Pruebas Pareadas frente al Índice Normativo AHP (McNemar, DeLong y Diebold-Mariano HLN con Ajuste Holm-Bonferroni)",
        tables["vs_baseline_stats"],
        "Contrasta H0 frente al baseline institucional corrigiendo la tasa de error familiar (FWER) mediante Holm-Bonferroni y FDR de Benjamini-Hochberg, además de Diebold-Mariano con varianza HAC Newey-West.",
        key_prefix=f"stat_base_{manifest['experiment_id']}",
    )
    if len(tables["champion_vs_others"]) > 0:
        render_scientific_table(
            "10B. Contraste Pareado del Modelo Campeón frente a los Demás Algoritmos de IA",
            tables["champion_vs_others"],
            "Evalúa si la ventaja del campeón sobre los demás modelos de IA es estadísticamente significativa o constituye paridad técnica.",
            key_prefix=f"stat_champ_{manifest['experiment_id']}",
        )

with res_tabs[3]:
    avail_m = [m["model_key"] for m in manifest["models"]]
    sel_shap_m = st.selectbox(
        "Seleccionar modelo para auditar importancia global SHAP:",
        options=avail_m,
        index=avail_m.index(ch_head["champion_key"]) if ch_head["champion_key"] in avail_m else 0,
    )
    fig_shap = plot_shap_and_temporal_attention(manifest, sel_shap_m)
    render_scientific_figure_card(
        "11. Explicabilidad Física Global (SHAP) y Memoria Pluviométrica de 15 Días (Atención LSTM)",
        fig_shap,
        "Audita la contribución marginal de cada factor condicionante/desencadenante y la concentración de atención temporal en las 72 h previas al desborde.",
        key_prefix=f"shap_{sel_shap_m}_{manifest['experiment_id']}",
    )

with res_tabs[4]:
    sel_map_m = st.selectbox(
        "Modelo para cartografía espacial sobre D_test:",
        options=[m["model_key"] for m in manifest["models"]],
        index=[m["model_key"] for m in manifest["models"]].index(ch_head["champion_key"]),
        key="sel_map_model_prot",
    )
    fig_geo = plot_geospatial_risk_and_residuals(manifest, sel_map_m)
    if fig_geo is not None:
        render_scientific_figure_card(
            "12. Cartografía Geoespacial de Probabilidad de Inundación y Diagnóstico Espacial de Residuos",
            fig_geo,
            "Verifica visual y estadísticamente (I de Moran p > 0.05) que los errores de predicción no dejan clústeres geográficos no modelados.",
            key_prefix=f"geo_{sel_map_m}_{manifest['experiment_id']}",
        )

with res_tabs[5]:
    st.subheader("13. Descarga Directa de Modelos Entrenados, Checkpoints y Predicciones Auditadas")
    art = manifest.get("artifacts", {})
    dl_c1, dl_c2, dl_c3 = st.columns(3)
    bundle_p = Path(art.get("full_bundle_joblib", ""))
    if bundle_p.exists():
        with dl_c1:
            st.download_button(
                "📦 Descargar Bundle Completo (.joblib)",
                data=bundle_p.read_bytes(),
                file_name=f"{manifest['experiment_id']}_bundle.joblib",
                mime="application/octet-stream",
                use_container_width=True,
            )
            st.caption(f"SHA-256: `{art.get('full_bundle_sha256', '')[:20]}...`")
    val_p = Path(art.get("val_predictions_csv", ""))
    if val_p.exists():
        with dl_c2:
            st.download_button(
                "📄 Predicciones Validación 15% (.csv)",
                data=val_p.read_bytes(),
                file_name=f"{manifest['experiment_id']}_predictions_val.csv",
                mime="text/csv",
                use_container_width=True,
            )
    test_p = Path(art.get("test_predictions_csv", ""))
    if test_p.exists():
        with dl_c3:
            st.download_button(
                "🔒 Predicciones Prueba Sellada 15% (.csv)",
                data=test_p.read_bytes(),
                file_name=f"{manifest['experiment_id']}_predictions_test.csv",
                mime="text/csv",
                use_container_width=True,
            )

    with st.expander("🧩 Descargar Checkpoints Individuales por Algoritmo (.joblib / .pt PyTorch)", expanded=False):
        ckpts = art.get("model_checkpoints", {})
        ck_cols = st.columns(min(3, max(1, len(ckpts))))
        for idx_k, (mk, ck_info) in enumerate(ckpts.items()):
            cp = Path(ck_info["path"])
            if cp.exists():
                with ck_cols[idx_k % len(ck_cols)]:
                    st.download_button(
                        f"⬇️ {mk} ({cp.suffix})",
                        data=cp.read_bytes(),
                        file_name=f"{manifest['experiment_id']}_{cp.name}",
                        mime="application/octet-stream",
                        key=f"dl_ckpt_{mk}_{manifest['experiment_id']}",
                        use_container_width=True,
                    )
                    st.caption(f"`SHA-256: {ck_info['sha256'][:14]}...`")

    st.divider()
    st.subheader("14. Generación Automática de Informes Científicos Reproducibles")
    md_rep = generate_scientific_markdown_report(manifest, tables)
    xlsx_rep = generate_scientific_excel_report(manifest, tables)
    docx_rep = generate_scientific_docx_report(manifest, tables)

    r_c1, r_c2, r_c3, r_c4 = st.columns(4)
    with r_c1:
        st.download_button(
            "📝 Informe Científico (.md)",
            data=md_rep.encode("utf-8"),
            file_name=f"Informe_Cientifico_{manifest['experiment_id']}.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with r_c2:
        st.download_button(
            "📊 Libro Multipestaña (.xlsx)",
            data=xlsx_rep,
            file_name=f"Tablas_Protocolo_{manifest['experiment_id']}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    with r_c3:
        if docx_rep is not None:
            st.download_button(
                "📘 Manuscrito Técnico (.docx)",
                data=docx_rep,
                file_name=f"Informe_Cientifico_{manifest['experiment_id']}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
    with r_c4:
        st.download_button(
            "🧾 Manifiesto Completo (.json)",
            data=json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
            file_name=f"Manifest_{manifest['experiment_id']}.json",
            mime="application/json",
            use_container_width=True,
        )
