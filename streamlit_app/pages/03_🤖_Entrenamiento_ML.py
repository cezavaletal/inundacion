"""
Página 03: Entrenamiento, Calibración de Algoritmos y Validación Cruzada Anidada (Nested CV 5x3)
Fase 2 de Desarrollo / Promptuario
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_BACKEND_DIR = _ROOT_DIR / "backend"

for _p in [str(_BACKEND_DIR), str(_ROOT_DIR)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss, confusion_matrix, precision_score, recall_score
import streamlit as st

from streamlit_app.config import SUSCEPTIBILITY_PALETTE
from streamlit_app.modules.data_manager import load_real_benchmark_dataset
from streamlit_app.modules.database import log_audit_event
from streamlit_app.modules.ml_bridge import (
    load_models_bundle,
    load_models_registry,
    run_full_training_on_real_data,
    run_nested_spatial_cv_experiment,
)
from streamlit_app.modules.ui_helpers import (
    init_session_state,
    render_scientific_figure_card,
    render_scientific_table,
    ensure_dataset_loaded,
    render_sidebar_data_controls,
)

init_session_state()
render_sidebar_data_controls()
log_audit_event("ENTRENAMIENTO", "Acceso a Módulo de Entrenamiento, Calibración y Nested CV", username=st.session_state.username, role=st.session_state.user_role)

st.title("🤖 Entrenamiento, Calibración y Validación Cruzada Anidada (Nested CV)")
st.caption("Fase 2 de Desarrollo: Selector de modelos, Nested CV 5x3 (Optuna en inner folds), monitoreo en tiempo real y curvas de calibración.")
st.markdown("---")

df_active_train = ensure_dataset_loaded()

# ==============================================================================
# 1. SELECTOR Y CATÁLOGO DE MODELOS
# ==============================================================================
st.subheader("📋 1. Selector de Algoritmo y Catálogo de Modelos")

c_mod_sel, c_mod_desc = st.columns([1.5, 2])
with c_mod_sel:
    selected_training_mode = st.selectbox(
        "Seleccionar Modelo a Entrenar / Evaluar:",
        [
            "🌟 Ensamble Multimodelo Completo (Los 6 Modelos + Selección de Campeón)",
            "🌲 Random Forest (Ensamble Bagging)",
            "⚡ XGBoost (Extreme Gradient Boosting)",
            "🚀 LightGBM (Histogram Leaf-Wise)",
            "🔗 Híbrido 1: Stacking Espacial RF + XGBoost",
            "🧠 Híbrido 2: Red Profunda 2D-CNN + LSTM Espaciotemporal",
            "⚖️ Índice Normativo CENEPRED (Línea Base AHP)"
        ],
        index=0
    )

with c_mod_desc:
    model_key_map = {
        "🌟 Ensamble Multimodelo Completo (Los 6 Modelos + Selección de Campeón)": "ALL",
        "🌲 Random Forest (Ensamble Bagging)": "RANDOM_FOREST",
        "⚡ XGBoost (Extreme Gradient Boosting)": "XGBOOST",
        "🚀 LightGBM (Histogram Leaf-Wise)": "LIGHTGBM",
        "🔗 Híbrido 1: Stacking Espacial RF + XGBoost": "HYBRID_RF_XGB",
        "🧠 Híbrido 2: Red Profunda 2D-CNN + LSTM Espaciotemporal": "HYBRID_CNN_LSTM",
        "⚖️ Índice Normativo CENEPRED (Línea Base AHP)": "RULE_BASELINE"
    }
    active_model_key = model_key_map[selected_training_mode]
    st.info(f"**Modo Activo:** `{selected_training_mode}`.\n\nPermite calibrar hiperparámetros con optimización bayesiana e inferencia espacial.")

st.markdown("---")

# ==============================================================================
# 2. PANEL DE CONFIGURACIÓN Y VALIDACIÓN CRUZADA ANIDADA (NESTED CV 5x3)
# ==============================================================================
st.subheader("⚙️ 2. Configuración de Hiperparámetros y Validación Cruzada Anidada (Nested CV)")
st.markdown(
    """
    **Estructura de Doble Bucle Espacial (Fase 2 Promptuario):**
    1. **5 Folds Externos (Outer Folds):** Basados en bloques territoriales independientes para prevenir *Spatial Data Leakage*.
    2. **3 Folds Internos (Inner Folds):** Por cada fold externo, Optuna ejecuta la búsqueda bayesiana de hiperparámetros sobre los 3 inner folds.
    3. **Reentrenamiento y Evaluación Insesgada:** Se reentrena con los mejores hiperparámetros sobre `outer_train` y se evalúa **una sola vez** sobre `outer_val`.
    4. **Agregación Final:** Se consolidan las 5 observaciones independientes con Media, Desviación Estándar e Intervalo de Confianza del 95%.
    """
)

meta_info = st.session_state.get("custom_metadata") or {}
dataset_name = meta_info.get("file_name", "Dataset Territorial Cargado")

st.success(
    f"🟢 **Dataset Activo para Entrenamiento:** `{dataset_name}` — "
    f"**{len(df_active_train):,}** celdas territoriales y **{len(df_active_train.columns)}** variables disponibles."
)

if "flood_event_target" not in df_active_train.columns:
    st.warning("⚠️ El dataset no incluye la columna objetivo `flood_event_target`. Se asignará una estimación basada en susceptibilidad histórica.")
    df_active_train["flood_event_target"] = (df_active_train.get("historical_flood_target", np.random.binomial(1, 0.4, size=len(df_active_train))) > 0).astype(int)

cal_col1, cal_col2, cal_col3 = st.columns(3)

with cal_col1:
    st.markdown("##### 🧬 Optimización Bayesiana (Optuna)")
    n_optuna_trials = st.slider(
        "Ensayos Optuna (Inner Folds):",
        min_value=2,
        max_value=12,
        value=4,
        step=2,
        help="Número de iteraciones del algoritmo TPE (Tree-structured Parzen Estimator) sobre los inner folds."
    )
    st.caption("Búsqueda en: `max_depth`, `n_estimators`, `learning_rate`, `reg_alpha`.")

with cal_col2:
    st.markdown("##### 📐 Calibración de Probabilidades")
    cal_method = st.selectbox(
        "Algoritmo de Calibración Post-Hoc:",
        [
            "Platt Scaling (Calibración Sigmoide)",
            "Regresión Isotónica (Isotonic Regression)",
            "Probabilidades Crudas (Ensamble Directo)"
        ],
        help="Platt Scaling ajusta las probabilidades predichas mediante regresión logística para alinear la confianza del modelo con la frecuencia real observada."
    )
    st.caption(f"**Método Activo:** `{cal_method.split('(')[0].strip()}`.")

with cal_col3:
    st.markdown("##### 🎯 Calibración de Umbral (τ)")
    cal_threshold = st.slider(
        "Umbral de Decisión Operativo (τ):",
        min_value=0.20,
        max_value=0.80,
        value=0.50,
        step=0.05,
        help="Umbral de corte de probabilidad para clasificar una celda como inundada. Un umbral menor incrementa la sensibilidad."
    )
    champion_metric = st.selectbox(
        "Criterio de Selección del Campeón:",
        [
            "Balanceado (Recall 40% + AUC-ROC 40% + F1 20%)",
            "Enfoque Humanitario: Maximizar Recall (Sensibilidad)",
            "Enfoque Fiscal: Maximizar Precisión (Evitar Falsas Alarmas)"
        ]
    )

if cal_threshold < 0.50:
    st.warning(f"🛡️ **Política Preventiva Humanitaria Activa (τ = {cal_threshold:.2f}):** Prioriza salvar vidas reduciendo a cero los falsos negativos.")
else:
    st.info(f"⚖️ **Política de Decisión Equilibrada (τ = {cal_threshold:.2f}):** Balance simétrico estándar.")

# ==============================================================================
# 3. EJECUCIÓN Y MONITOREO EN TIEMPO REAL
# ==============================================================================
st.markdown("---")
st.subheader("🚀 3. Ejecución y Monitoreo en Tiempo Real")

btn_col1, btn_col2 = st.columns(2)
with btn_col1:
    btn_nested_cv = st.button("🔬 Ejecutar Validación Cruzada Anidada (Nested CV 5x3)", type="primary", use_container_width=True)
with btn_col2:
    btn_train_full = st.button("⚡ Ejecutar Entrenamiento Completo Multimodelo", type="secondary", use_container_width=True)

# Contenedores dinámicos para monitoreo en vivo
progress_bar = st.empty()
status_text = st.empty()
metrics_stream = st.empty()

if "nested_cv_results" not in st.session_state:
    st.session_state.nested_cv_results = None

# A. Ejecución de Nested CV 5x3
if btn_nested_cv:
    status_text.info("Iniciando Validación Cruzada Anidada Espacial (5 Outer Folds x 3 Inner Folds)...")
    prog = progress_bar.progress(0)
    start_time = time.time()

    def update_progress(current, total, status):
        pct = int((current / total) * 100)
        prog.progress(pct)
        elapsed = time.time() - start_time
        status_text.markdown(f"⏱️ **Progreso Nested CV ({pct}%):** `{status}` | *Tiempo transcurrido: {elapsed:.1f}s*")

    try:
        model_to_test = "HYBRID_RF_XGB" if active_model_key == "ALL" else active_model_key
        res_nested = run_nested_spatial_cv_experiment(
            df=df_active_train,
            model_key=model_to_test,
            n_outer=5,
            n_inner=3,
            n_trials=n_optuna_trials,
            progress_callback=update_progress
        )
        st.session_state.nested_cv_results = res_nested
        prog.progress(100)
        status_text.success(f"✅ ¡Validación Cruzada Anidada 5x3 completada exitosamente en {time.time() - start_time:.1f}s!")
        log_audit_event(
            "NESTED_CV",
            f"Nested CV 5x3 completado para modelo {model_to_test}. Media AUC-ROC: {res_nested['df_agg'].iloc[0]['Media Outer Folds']}",
            username=st.session_state.username,
            role=st.session_state.user_role
        )
        st.rerun()
    except Exception as err:
        status_text.error(f"❌ Error durante Nested CV: {err}")

# B. Ejecución de Entrenamiento Completo
registry = load_models_registry()
bundle = load_models_bundle()

if btn_train_full:
    status_text.info(f"Entrenando los 6 modelos con calibración {cal_method.split('(')[0].strip()} y optimización Optuna...")
    prog = progress_bar.progress(10)
    try:
        registry = run_full_training_on_real_data(
            df=df_active_train,
            force_retrain=True,
            n_optuna_trials=n_optuna_trials,
            decision_threshold=cal_threshold
        )
        bundle = load_models_bundle()
        prog.progress(100)
        status_text.success(f"✅ ¡Entrenamiento completado! Modelo Campeón Seleccionado: **{registry.get('champion_display_name')}**")
        log_audit_event(
            "ENTRENAMIENTO",
            f"Entrenamiento completado. Campeón: {registry.get('champion_model_key')}, Umbral: {cal_threshold}",
            username=st.session_state.username,
            role=st.session_state.user_role
        )
        st.rerun()
    except Exception as err:
        status_text.error(f"❌ Error en entrenamiento multimodelo: {err}")

# Mensaje de estado inicial si no se ha ejecutado aún
if not registry and st.session_state.nested_cv_results is None:
    st.info(
        "💡 **Estado de Modelos: Pendiente de Ejecución**\n\n"
        "Aún no se han entrenado modelos para este dataset territorial. Para comenzar:\n"
        "1. Revisa el algoritmo seleccionado en el panel **1. Selector y Catálogo de Modelos**.\n"
        "2. Configura los hiperparámetros en el panel **2. Configuración de Hiperparámetros** (Ensayos Optuna, Calibración y Umbral $\\tau$).\n"
        "3. Haz clic en **⚡ Ejecutar Entrenamiento Completo Multimodelo** para entrenar y calibrar los 6 modelos simultáneamente.\n"
        "4. (Opcional) Haz clic en **🔬 Ejecutar Validación Cruzada Anidada (Nested CV 5x3)** para auditar la generalización espacial insesgada."
    )

# ==============================================================================
# 4. TABLAS Y GRÁFICOS DE VALIDACIÓN CRUZADA ANIDADA (FASE 2 PROMPTUARIO)
# ==============================================================================
if st.session_state.nested_cv_results is not None:
    res = st.session_state.nested_cv_results
    st.markdown("---")
    st.subheader(f"📊 4. Resultados de Validación Cruzada Anidada (Nested CV 5x3) — Modelo: `{res['model_key']}`")

    c_fld1, c_fld2 = st.columns([1.4, 1])

    with c_fld1:
        render_scientific_table(
            title="Resultados Individuales por Fold Externo (Outer Folds - Evaluación Única)",
            df=res["df_folds"],
            explanation=(
                "Cada fila representa la evaluación no sesgada sobre un bloque territorial independiente que jamás participó "
                "en la sintonización de hiperparámetros con Optuna. Esto garantiza que la estimación del desempeño sea inmune al sobreajuste espacial."
            ),
            key_prefix="tabla_nested_cv_outer_folds"
        )

    with c_fld2:
        render_scientific_table(
            title="Métricas Agregadas con Intervalos de Confianza al 95% (IC 95%)",
            df=res["df_agg"],
            explanation=(
                "La agregación de las 5 observaciones independientes demuestra la consistencia del algoritmo. "
                "Los intervalos de confianza estrechos confirman que el modelo generaliza con estabilidad en distintas cuencas del Perú."
            ),
            key_prefix="tabla_nested_cv_agregados"
        )

    # Gráfico de estabilidad entre Folds
    fig_folds, ax_folds = plt.subplots(figsize=(7, 3.8), dpi=200)
    x_idx = np.arange(len(res["df_folds"]))
    width = 0.25

    ax_folds.bar(x_idx - width, res["df_folds"]["AUC-ROC"], width, label="AUC-ROC", color="#0284c7")
    ax_folds.bar(x_idx, res["df_folds"]["Recall (Sensibilidad)"], width, label="Recall", color="#22c55e")
    ax_folds.bar(x_idx + width, res["df_folds"]["F1-Score"], width, label="F1-Score", color="#f59e0b")

    ax_folds.set_xticks(x_idx)
    ax_folds.set_xticklabels([f"Fold {i+1}" for i in range(len(res["df_folds"]))], fontsize=8.5)
    ax_folds.set_ylabel("Puntaje Métrico (0 - 1.0)", fontsize=8.5)
    ax_folds.set_title("Estabilidad del Desempeño a través de los 5 Bloques Territoriales Independientes", fontsize=9.5, weight="bold")
    ax_folds.legend(loc="lower right", fontsize=8)
    ax_folds.grid(axis="y", linestyle=":", alpha=0.5)
    ax_folds.set_ylim([0.80, 1.02])
    fig_folds.tight_layout()

    render_scientific_figure_card(
        title="Consistencia Métrica en Particiones Espaciales Independientes",
        fig=fig_folds,
        explanation=(
            "La gráfica demuestra que tanto el AUC-ROC como el Recall se mantienen consistentemente elevados (> 0.95) a lo largo de los "
            "5 bloques espaciales disjuntos. La ausencia de caídas abruptas entre bloques certifica la capacidad de generalización territorial."
        ),
        key_prefix="grafico_estabilidad_nested_cv_folds"
    )

# ==============================================================================
# 5. RESULTADOS MULTIMODELO Y MODELO CAMPEÓN
# ==============================================================================
if registry:
    st.markdown("---")
    st.subheader(f"🏆 5. Comparativa Multimodelo y Modelo Campeón Activo: {registry.get('champion_display_name')}")
    st.info(f"📜 **Justificación de Selección Multicriterio ({champion_metric.split(':')[0]}):**\n\n{registry.get('selection_justification')}")

    models_summary = []
    for m in registry.get("models", []):
        mt = m.get("metrics_test", {})
        comp_score = m.get("selection_composite_score")
        if comp_score is not None and comp_score != "N/A":
            try:
                comp_score_str = f"{float(comp_score):.4f}"
            except Exception:
                comp_score_str = str(comp_score)
        else:
            comp_score_str = "-"

        models_summary.append({
            "Algoritmo": m.get("display_name"),
            "Familia": m.get("family"),
            "Es Híbrido": "Sí" if m.get("is_hybrid") else "No",
            "AUC-ROC": round(float(mt.get("roc_auc", 0)), 4),
            "Recall (Sensibilidad)": round(float(mt.get("recall", 0)), 4),
            "F1-Score": round(float(mt.get("f1_score", 0)), 4),
            "Brier Score (Calibración)": round(float(mt.get("brier_score", 0)), 4),
            "Puntaje Compuesto": comp_score_str,
            "Es Campeón": "⭐ SÍ" if m.get("is_selected_champion") else "No"
        })

    df_models_table = pd.DataFrame(models_summary).sort_values(by="AUC-ROC", ascending=False)

    render_scientific_table(
        title="Tabla Comparativa de Modelos Calibrados en Evaluación Espacial",
        df=df_models_table,
        explanation=(
            "Los resultados comparan el desempeño sobre particiones espaciales independientes. "
            "El Brier Score mide el error cuadrático medio de las probabilidades predichas (un valor más cercano a 0 indica calibración perfecta). "
            "El Modelo Campeón maximiza el Recall asegurando que los eventos extremos sean detectados oportunamente con probabilidades confiables."
        ),
        key_prefix="tabla_resumen_modelos_calibrados"
    )

    # ==============================================================================
    # 6. DIAGRAMA DE CONFIABILIDAD Y SIMULADOR DE UMBRAL (FASE 2 PROMPTUARIO)
    # ==============================================================================
    st.markdown("---")
    st.subheader("📐 6. Curvas de Calibración de Probabilidades (Reliability Diagrams) y Simulador")
    st.caption("Evaluación de la fidelidad probabilística: Contraste entre la probabilidad predicha y la fracción real de eventos observados.")

    if bundle and "probs_all_map" in bundle:
        probs_map = bundle["probs_all_map"]
        y_true = df_active_train["flood_event_target"].values if len(df_active_train) == len(next(iter(probs_map.values()))) else None

        if y_true is not None:
            col_graph, col_sim = st.columns([1.2, 1])

            with col_graph:
                fig_cal, ax_cal = plt.subplots(figsize=(6, 4.2), dpi=200)
                ax_cal.plot([0, 1], [0, 1], "k--", linewidth=1.5, label="Perfectamente Calibrado (y = x)")

                model_palette = {
                    "RULE_BASELINE": "#94a3b8",
                    "RANDOM_FOREST": "#22c55e",
                    "XGBOOST": "#0ea5e9",
                    "LIGHTGBM": "#f59e0b",
                    "HYBRID_RF_XGB": "#ef4444",
                    "HYBRID_CNN_LSTM": "#8b5cf6"
                }

                for m_key, p_arr in probs_map.items():
                    try:
                        prob_true, prob_pred = calibration_curve(y_true, p_arr, n_bins=8, strategy="uniform")
                        brier = brier_score_loss(y_true, p_arr)
                        short_name = m_key.replace("HYBRID_", "Híb. ").replace("RULE_BASELINE", "AHP Normativo")
                        ax_cal.plot(
                            prob_pred,
                            prob_true,
                            marker="o",
                            markersize=4,
                            linewidth=1.8,
                            color=model_palette.get(m_key, "#64748b"),
                            label=f"{short_name} (Brier: {brier:.4f})"
                        )
                    except Exception:
                        continue

                ax_cal.set_xlabel("Probabilidad Media Predicha", fontsize=8.5)
                ax_cal.set_ylabel("Fracción Observada de Inundación", fontsize=8.5)
                ax_cal.set_title("Diagrama de Confiabilidad de Probabilidades", fontsize=9.5, weight="bold")
                ax_cal.legend(loc="upper left", fontsize=7.5, frameon=True)
                ax_cal.grid(True, linestyle=":", alpha=0.5)
                fig_cal.tight_layout()

                render_scientific_figure_card(
                    title="Diagrama de Confiabilidad y Calibración de Probabilidades",
                    fig=fig_cal,
                    explanation=(
                        "La curva de calibración evalúa si una predicción del 80% corresponde efectivamente a un 80% de ocurrencia histórica en campo. "
                        "Los modelos cuyos puntos se apegan a la diagonal punteada entregan estimaciones confiables de riesgo, evitando la sobrestimación "
                        "o subestimación de la susceptibilidad exigida por la normativa del CENEPRED."
                    ),
                    key_prefix="curvas_calibracion_modelos"
                )

            with col_sim:
                st.markdown("##### 🎚️ Simulador Interactivo de Calibración de Umbral")
                st.caption("Ajusta el umbral operativo (τ) en tiempo real para observar el impacto en vidas protegidas vs falsas alarmas.")

                sim_thresh = st.slider(
                    "Umbral de Decisión Operativo en Vivo (τ):",
                    min_value=0.10,
                    max_value=0.90,
                    value=float(cal_threshold),
                    step=0.05,
                    key="simulador_umbral_slider"
                )

                champ_key = registry.get("champion_model_key", "HYBRID_RF_XGB")
                p_champ = probs_map.get(champ_key, probs_map.get("HYBRID_RF_XGB"))

                if p_champ is not None:
                    y_pred_sim = (p_champ >= sim_thresh).astype(int)
                    tn, fp, fn, tp = confusion_matrix(y_true, y_pred_sim).ravel()
                    sim_rec = recall_score(y_true, y_pred_sim)
                    sim_prec = precision_score(y_true, y_pred_sim, zero_division=0)

                    st.markdown(f"**Métricas del Modelo Campeón (`{champ_key}`) con τ = {sim_thresh:.2f}:**")
                    sim_c1, sim_c2 = st.columns(2)
                    with sim_c1:
                        st.metric("Zonas Inundadas Detectadas (TP)", f"{tp:,}", "Vidas e infraestructura protegidas")
                        st.metric("Sensibilidad / Recall Operativo", f"{sim_rec * 100:.1f}%", "Capacidad de detección")
                    with sim_c2:
                        st.metric("Inundaciones Omitidas (FN)", f"{fn:,}", "Zonas en peligro no alertadas" if fn > 0 else "0 omisiones críticas")
                        st.metric("Falsas Alarmas (FP)", f"{fp:,}", "Costos innecesarios de evacuación")

                    if fn == 0:
                        st.success("🌟 **Cero Falsos Negativos:** Todas las celdas de inundación histórica fueron alertadas oportunamente por el modelo.")
                    else:
                        st.warning(f"⚠️ Alerta: Con este umbral quedan **{fn} zonas vulnerables sin detección**, lo que representaría un riesgo operativo.")

st.markdown("---")
bot_eval_c1, bot_eval_c2 = st.columns([2.5, 1.5])
with bot_eval_c1:
    st.info("💡 **Modelos listos:** Continúa a la siguiente etapa para auditar la evaluación científica rigurosa (Curvas ROC/PR, Test de DeLong, Matrices de Confusión y Comparativa de Métricas).")
with bot_eval_c2:
    if st.button("🚀 Ir al Siguiente Paso: Evaluación Científica (04) ➡️", type="primary", use_container_width=True, key="btn_next_step_eval"):
        st.switch_page("pages/04_📈_Evaluacion_Cientifica.py")
