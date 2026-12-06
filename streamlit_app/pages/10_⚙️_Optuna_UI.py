"""
SIPGI-IA: Módulo de Optimización de Hiperparámetros con Optuna (Fase 7).
Permite configurar espacios de búsqueda bayesiana (TPE) bajo validación cruzada espacial,
monitorear la convergencia de trials en tiempo real, visualizar importancia de hiperparámetros (fANOVA),
coordenadas paralelas, cortes marginales y exportar figuras en ultra-alta resolución (300 y 600 DPI).
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

# Configuración obligatoria de rutas
_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_BACKEND_DIR = _ROOT_DIR / "backend"
for _p in [str(_BACKEND_DIR), str(_ROOT_DIR)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import streamlit as st
import pandas as pd
import numpy as np

from streamlit_app.config import APP_TITLE, APP_VERSION
from streamlit_app.modules.ui_helpers import (
    init_session_state,
    render_sidebar_header,
    export_figure_buttons,
    render_sidebar_data_controls,
    ensure_dataset_loaded,
)
from streamlit_app.modules.database import log_audit_event
from streamlit_app.modules.optuna_bridge import (
    get_available_models,
    get_available_metrics,
    execute_optuna_optimization_session,
    build_trials_dataframe,
    generate_trials_excel_workbook,
    export_best_params_to_json,
    apply_best_params_to_system,
)
from app.services.optuna_service import (
    render_optimization_history_figure,
    render_param_importances_figure,
    render_parallel_coordinate_figure,
    render_slice_figure,
    get_plotly_optimization_history,
    get_plotly_param_importances,
    get_plotly_parallel_coordinate,
    get_plotly_slice,
)

st.set_page_config(
    page_title="Optuna UI | SIPGI-IA",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()
ensure_dataset_loaded()

# ==============================================================================
# BARRA LATERAL: CONFIGURACIÓN DEL ESTUDIO OPTUNA
# ==============================================================================
with st.sidebar:
    st.title("⚙️ Optuna AutoML")
    st.caption("Fase 4 & 5 CRISP-DM | Sintonización Bayesiana TPE")
    st.divider()

    st.subheader("1. Selección del Modelo")
    models_dict = get_available_models()
    selected_model_name = st.selectbox(
        "Algoritmo a Optimizar:",
        list(models_dict.values()),
        index=0,
        help="Seleccione el algoritmo del ensamble que desea someter a optimización bayesiana.",
    )
    # Obtener clave técnica
    selected_model_key = [k for k, v in models_dict.items() if v == selected_model_name][0]

    st.subheader("2. Métrica Objetivo")
    metrics_dict = get_available_metrics()
    selected_metric_label = st.selectbox(
        "Métrica a Maximizar:",
        list(metrics_dict.values()),
        index=0,
        help="Se recomienda PR-AUC para datos con desbalance hidrológico natural.",
    )
    selected_metric_key = [k for k, v in metrics_dict.items() if v == selected_metric_label][0]

    st.subheader("3. Parámetros del Ensayo")
    col_t1, col_t2 = st.columns(2)
    with col_t1:
        n_trials_input = st.number_input("Nº Trials:", min_value=3, max_value=80, value=12, step=1)
    with col_t2:
        seed_input = st.number_input("Semilla:", min_value=1, max_value=9999, value=42, step=1)

    # Rangos dinámicos según el modelo
    with st.expander("🛠️ Rangos de Búsqueda Personalizados", expanded=False):
        custom_ranges = {}
        if selected_model_key == "RANDOM_FOREST":
            rf_nest = st.slider("Rango de Árboles (n_estimators):", 40, 300, (60, 240), step=20)
            custom_ranges["rf_n_est_min"] = rf_nest[0]
            custom_ranges["rf_n_est_max"] = rf_nest[1]
            rf_depth = st.slider("Profundidad Máxima (max_depth):", 3, 20, (4, 14))
            custom_ranges["rf_depth_min"] = rf_depth[0]
            custom_ranges["rf_depth_max"] = rf_depth[1]
        elif selected_model_key == "XGBOOST":
            xgb_nest = st.slider("Rango de Árboles (n_estimators):", 40, 300, (60, 220), step=20)
            custom_ranges["xgb_n_est_min"] = xgb_nest[0]
            custom_ranges["xgb_n_est_max"] = xgb_nest[1]
            xgb_lr = st.slider("Tasa de Aprendizaje (learning_rate):", 0.01, 0.30, (0.02, 0.18))
            custom_ranges["xgb_lr_min"] = xgb_lr[0]
            custom_ranges["xgb_lr_max"] = xgb_lr[1]
        elif selected_model_key == "LIGHTGBM":
            lgb_nest = st.slider("Rango de Árboles (n_estimators):", 40, 300, (60, 220), step=20)
            custom_ranges["lgb_n_est_min"] = lgb_nest[0]
            custom_ranges["lgb_n_est_max"] = lgb_nest[1]
            lgb_leaves = st.slider("Número de Hojas (num_leaves):", 10, 60, (15, 45))
            custom_ranges["lgb_leaves_min"] = lgb_leaves[0]
            custom_ranges["lgb_leaves_max"] = lgb_leaves[1]
        elif selected_model_key == "HYBRID_CNN_LSTM":
            cnn_ep = st.slider("Épocas Máximas (con Hyperband + Early Stopping):", 15, 70, 32, step=5)
            custom_ranges["cnn_max_epochs"] = cnn_ep
        else:
            meta_c = st.slider("Regularización C Meta-Learner:", 0.01, 10.0, (0.05, 5.0))
            custom_ranges["meta_c_min"] = meta_c[0]
            custom_ranges["meta_c_max"] = meta_c[1]

    persist_sqlite_ui = st.checkbox("💾 Persistir en SQLite (optuna_studies.db)", value=True)
    resume_study_ui = st.checkbox("🔄 Reanudar estudio existente", value=False)

    st.markdown("---")
    start_optimization_btn = st.button("🚀 Iniciar Optimización Bayesiana", type="primary", use_container_width=True)
    st.divider()
    render_sidebar_data_controls()


# ==============================================================================
# ENCABEZADO Y CONTEXTO
# ==============================================================================
st.title("⚙️ Optimización Bayesiana de Hiperparámetros con Optuna UI")
st.markdown(
    "**Laboratorio Científico AutoML:** Sintonización guiada por *Tree-structured Parzen Estimator* (TPE) "
    "con validación cruzada por bloques espaciales (*Spatial Block CV*) para prevenir el sobreajuste territorial."
)

col_b1, col_b2, col_b3, col_b4 = st.columns(4)
with col_b1:
    st.info("🎯 **Muestreador:** `TPESampler (Bayesiano)`")
with col_b2:
    st.info("🗺️ **Validación:** `Spatial CV (Sin Data Leakage)`")
with col_b3:
    st.info("🔬 **Importancia:** `fANOVA / Permutación`")
with col_b4:
    st.info("📐 **Resolución:** `300 y 600 DPI (Editorial Q1)`")

st.markdown("---")


# ==============================================================================
# EJECUCIÓN DEL ESTUDIO
# ==============================================================================
if start_optimization_btn:
    st.subheader(f"🔄 Ejecutando Estudio Optuna: `{selected_model_name}`")
    progress_bar = st.progress(0.0)
    status_text = st.empty()

    with st.spinner("Inicializando bloques espaciales y evaluador TPE..."):
        try:
            study, summary = execute_optuna_optimization_session(
                model_key=selected_model_key,
                target_metric=selected_metric_key,
                n_trials=int(n_trials_input),
                seed=int(seed_input),
                custom_ranges=custom_ranges,
                progress_bar=progress_bar,
                status_text=status_text,
                df_input=st.session_state.get("custom_dataset"),
                persist_sqlite=bool(persist_sqlite_ui),
                resume_study=bool(resume_study_ui),
            )
            progress_bar.progress(1.0)
            status_text.success(f"✅ ¡Optimización completada! Mejor {selected_metric_key}: `{summary['best_score']:.4f}`")
            log_audit_event(
                category="EXPERIMENTOS_IA",
                action=f"Estudio Optuna completado para {selected_model_key} ({selected_metric_key}={summary['best_score']:.4f})",
                username=st.session_state.username,
                role=st.session_state.user_role,
            )
        except Exception as e:
            st.error(f"❌ Error al ejecutar estudio Optuna: {e}")
            st.stop()


# ==============================================================================
# VERIFICACIÓN DE ESTADO DEL ESTUDIO EN SESIÓN
# ==============================================================================
study = st.session_state.get("optuna_last_study")
summary = st.session_state.get("optuna_last_summary")

if study is None or summary is None:
    st.warning("⚠️ No se ha ejecutado ningún estudio Optuna en esta sesión.")
    st.markdown("""
    ### 🧭 ¿Cómo comenzar?
    1. En la **barra lateral**, selecciona el modelo a optimizar (ej. *Random Forest*, *XGBoost* o *LightGBM*).
    2. Elige la **métrica objetivo** a maximizar (recomendado: `PR-AUC` para desbalance hídrico).
    3. Define el **número de trials** (ej. 10 a 20) y presiona **🚀 Iniciar Optimización Bayesiana**.
    """)

    col_demo1, col_demo2 = st.columns([1, 2])
    with col_demo1:
        if st.button("⚡ Ejecutar Estudio Demostrativo Rápido (8 Trials)", type="secondary", use_container_width=True):
            p_bar = st.progress(0.0)
            s_txt = st.empty()
            with st.spinner("Ejecutando optimización rápida demostrativa..."):
                study, summary = execute_optuna_optimization_session(
                    model_key="RANDOM_FOREST",
                    target_metric="PR-AUC",
                    n_trials=8,
                    seed=42,
                    custom_ranges={},
                    progress_bar=p_bar,
                    status_text=s_txt,
                )
                st.rerun()
    st.stop()


# ==============================================================================
# KPIS EJECUTIVOS DEL ESTUDIO COMPLETADO
# ==============================================================================
st.markdown(f"### 🏆 Resultados del Estudio: `{summary['model_display_name']}`")

kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
with kpi1:
    st.metric(
        label=f"Mejor Score ({summary['target_metric']})",
        value=f"{summary['best_score']:.4f}",
        delta=f"+{summary['improvement_pct']}% vs Base" if summary["improvement_pct"] >= 0 else f"{summary['improvement_pct']}%",
    )
with kpi2:
    st.metric(label="Trial Ganador", value=f"#{summary['best_trial_id']}")
with kpi3:
    st.metric(label="Score Inicial (Trial #0)", value=f"{summary['baseline_score']:.4f}")
with kpi4:
    st.metric(label="Total Trials Evaluados", value=f"{summary['n_trials']} Ensayos")
with kpi5:
    avg_t = round(summary["total_duration_seconds"] / max(1, summary["n_trials"]), 2)
    st.metric(label="Duración Total", value=f"{summary['total_duration_seconds']} s", delta=f"{avg_t} s/trial")

st.markdown("---")


# ==============================================================================
# PESTAÑAS ANALÍTICAS
# ==============================================================================
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 1. Historial de Convergencia & Trials",
    "🔬 2. Importancia & Coordenadas Paralelas",
    "🔍 3. Cortes Marginales (Slice Plots)",
    "💾 4. Ficha Técnica & Aplicar a Producción",
])

# ------------------------------------------------------------------------------
# TAB 1: HISTORIAL DE CONVERGENCIA & TABLA DE TRIALS
# ------------------------------------------------------------------------------
with tab1:
    st.markdown("#### 📈 Evolución y Convergencia de Ensayos (Optimization History)")
    st.caption(
        "Muestra la trayectoria de dispersión de cada combinación evaluada por el muestreador TPE frente a la curva "
        "escalonada del mejor valor acumulado."
    )

    # Gráfico Plotly interactivo
    fig_hist_plotly = get_plotly_optimization_history(study, target_metric=summary["target_metric"])
    st.plotly_chart(fig_hist_plotly, use_container_width=True)

    # Botones de exportación científica dual DPI
    c_btn1, c_btn2, _ = st.columns([1, 1, 2])
    with c_btn1:
        png_hist_300 = render_optimization_history_figure(study, target_metric=summary["target_metric"], dpi=300)
        st.download_button(
            label="📥 Descargar Gráfico PNG (300 DPI)",
            data=png_hist_300,
            file_name=f"optuna_convergence_300dpi_{summary['model_key']}.png",
            mime="image/png",
            use_container_width=True,
        )
    with c_btn2:
        png_hist_600 = render_optimization_history_figure(study, target_metric=summary["target_metric"], dpi=600)
        st.download_button(
            label="🔬 Descargar Gráfico PNG (600 DPI Q1)",
            data=png_hist_600,
            file_name=f"optuna_convergence_600dpi_editorial_{summary['model_key']}.png",
            mime="image/png",
            use_container_width=True,
        )

    st.info(
        "💡 **Interpretación de la Convergencia:** Una curva que alcanza rápidamente una meseta horizontal indica que el "
        "algoritmo TPE ha explotado eficientemente el hipervolumen de configuraciones óptimas sin desperdiciar iteraciones en "
        "regiones subóptimas."
    )

    st.markdown("---")
    st.markdown("#### 📋 Registro Detallado de Ensayos (Trials Registry)")
    df_trials = build_trials_dataframe(summary)

    col_flt, col_exp = st.columns([2, 1])
    with col_flt:
        view_opt = st.radio("Mostrar Ensayos:", ["Todos los Trials", "Top 5 Mejores", "Top 10 Mejores"], horizontal=True)
    with col_exp:
        excel_bytes = generate_trials_excel_workbook(df_trials, summary)
        st.download_button(
            label="📥 Descargar Tabla en Excel (.xlsx)",
            data=excel_bytes,
            file_name=f"optuna_trials_registry_{summary['model_key']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    if view_opt == "Top 5 Mejores":
        score_col = [c for c in df_trials.columns if "Score" in c][0]
        df_display = df_trials.sort_values(by=score_col, ascending=False).head(5)
    elif view_opt == "Top 10 Mejores":
        score_col = [c for c in df_trials.columns if "Score" in c][0]
        df_display = df_trials.sort_values(by=score_col, ascending=False).head(10)
    else:
        df_display = df_trials

    st.dataframe(df_display, use_container_width=True, height=320)


# ------------------------------------------------------------------------------
# TAB 2: IMPORTANCIA (fANOVA) & COORDENADAS PARALELAS
# ------------------------------------------------------------------------------
with tab2:
    st.markdown("#### 🔬 Importancia de Hiperparámetros (fANOVA / Varianza Explicada)")
    st.caption(
        "Cuantifica la fracción de varianza en la métrica objetivo atribuible a cada hiperparámetro individual. "
        "Permite identificar qué parámetros son críticos y cuáles tienen un impacto marginal despreciable."
    )

    col_imp1, col_imp2 = st.columns([2, 1])
    with col_imp1:
        fig_imp_plotly = get_plotly_param_importances(study, summary.get("param_importances", {}))
        st.plotly_chart(fig_imp_plotly, use_container_width=True)
    with col_imp2:
        st.markdown("##### 📊 Desglose de Importancia")
        imp_items = sorted(summary.get("param_importances", {}).items(), key=lambda x: x[1], reverse=True)
        for p_name, p_val in imp_items:
            st.write(f"• **`{p_name}`:** `{p_val:.4f}` ({p_val*100:.1f}%)")

        c_imp_btn1, c_imp_btn2 = st.columns(2)
        with c_imp_btn1:
            png_imp_300 = render_param_importances_figure(study, summary.get("param_importances", {}), dpi=300)
            st.download_button(
                label="📥 PNG 300 DPI",
                data=png_imp_300,
                file_name=f"optuna_importances_300dpi_{summary['model_key']}.png",
                mime="image/png",
                use_container_width=True,
            )
        with c_imp_btn2:
            png_imp_600 = render_param_importances_figure(study, summary.get("param_importances", {}), dpi=600)
            st.download_button(
                label="🔬 PNG 600 DPI",
                data=png_imp_600,
                file_name=f"optuna_importances_600dpi_{summary['model_key']}.png",
                mime="image/png",
                use_container_width=True,
            )

    st.markdown("---")
    st.markdown("#### 🌐 Coordenadas Paralelas Multivariadas")
    st.caption(
        "Visualiza las trayectorias de combinación de hiperparámetros que conducen a los scores más altos "
        "(gradiente amarillo/verde vs azul oscuro)."
    )

    fig_pc_plotly = get_plotly_parallel_coordinate(study, target_metric=summary["target_metric"])
    st.plotly_chart(fig_pc_plotly, use_container_width=True)

    c_pc_btn1, c_pc_btn2, _ = st.columns([1, 1, 2])
    with c_pc_btn1:
        png_pc_300 = render_parallel_coordinate_figure(study, target_metric=summary["target_metric"], dpi=300)
        st.download_button(
            label="📥 Descargar Coordenadas PNG (300 DPI)",
            data=png_pc_300,
            file_name=f"optuna_parallel_coord_300dpi_{summary['model_key']}.png",
            mime="image/png",
            use_container_width=True,
        )
    with c_pc_btn2:
        png_pc_600 = render_parallel_coordinate_figure(study, target_metric=summary["target_metric"], dpi=600)
        st.download_button(
            label="🔬 Descargar Coordenadas PNG (600 DPI Q1)",
            data=png_pc_600,
            file_name=f"optuna_parallel_coord_600dpi_{summary['model_key']}.png",
            mime="image/png",
            use_container_width=True,
        )


# ------------------------------------------------------------------------------
# TAB 3: CORTES MARGINALES (SLICE PLOT)
# ------------------------------------------------------------------------------
with tab3:
    st.markdown("#### 🔍 Cortes Marginales (Slice Plots)")
    st.caption(
        "Proyección 2D del score frente a valores individuales de hiperparámetros para evaluar regiones de estabilidad, "
        "convexidad y posibles cuellos de botella de sobreajuste."
    )

    fig_slice_plotly = get_plotly_slice(study, target_metric=summary["target_metric"])
    st.plotly_chart(fig_slice_plotly, use_container_width=True)

    c_sl_btn1, c_sl_btn2, _ = st.columns([1, 1, 2])
    with c_sl_btn1:
        png_sl_300 = render_slice_figure(study, target_metric=summary["target_metric"], dpi=300)
        st.download_button(
            label="📥 Descargar Cortes PNG (300 DPI)",
            data=png_sl_300,
            file_name=f"optuna_slice_300dpi_{summary['model_key']}.png",
            mime="image/png",
            use_container_width=True,
        )
    with c_sl_btn2:
        png_sl_600 = render_slice_figure(study, target_metric=summary["target_metric"], dpi=600)
        st.download_button(
            label="🔬 Descargar Cortes PNG (600 DPI Q1)",
            data=png_sl_600,
            file_name=f"optuna_slice_600dpi_{summary['model_key']}.png",
            mime="image/png",
            use_container_width=True,
        )

    st.info(
        "💡 **Rigor de Modelado:** Al usar Validación Cruzada por Bloques Espaciales, los puntos evaluados representan "
        "la capacidad de generalización sobre subcuencas geográficas no vistas durante el ajuste, protegiendo al modelo "
        "contra la memorización espuria de patrones locales."
    )


# ------------------------------------------------------------------------------
# TAB 4: FICHA TÉCNICA & APLICACIÓN EN PRODUCCIÓN
# ------------------------------------------------------------------------------
with tab4:
    st.markdown("#### 💾 Ficha Técnica de Hiperparámetros Óptimos")
    st.caption(
        "Valores calibrados para el trial ganador, listos para su exportación formal en JSON y sincronización "
        "inmutable en el registro de producción de la plataforma."
    )

    col_meta, col_params = st.columns(2)
    with col_meta:
        st.markdown("##### 📌 Resumen de Sintonización")
        st.markdown(f"""
        - **Algoritmo:** `{summary['model_display_name']}`
        - **Identificador Técnico:** `{summary['model_key']}`
        - **Métrica Optimizada:** `{summary['target_metric_label']}`
        - **Puntaje Obtenido:** `{summary['best_score']:.4f}`
        - **Número de Trial Ganador:** `Trial #{summary['best_trial_id']}`
        - **Mejora Frente a Baseline:** `+{summary['improvement_pct']}%`
        - **Fecha de Ejecución (UTC):** `{summary['timestamp_utc']}`
        - **Estrategia de Muestreo:** `TPESampler (Bayesian Gaussian Mixture)`
        """)

    with col_params:
        st.markdown("##### ⚙️ Parámetros Seleccionados")
        for pk, pv in summary.get("best_params", {}).items():
            if isinstance(pv, float):
                st.markdown(f"• **`{pk}`:** `{pv:.6f}`")
            else:
                st.markdown(f"• **`{pk}`:** `{pv}`")

    st.markdown("---")
    st.markdown("##### 📤 Exportación y Actualización en Producción")

    json_str = export_best_params_to_json(summary)

    col_d_json, col_apply = st.columns(2)
    with col_d_json:
        st.download_button(
            label="📥 Descargar Ficha Técnica en JSON",
            data=json_str,
            file_name=f"optuna_best_hyperparameters_{summary['model_key']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json",
            use_container_width=True,
        )

    with col_apply:
        # Control RBAC para aplicar a producción
        can_apply = st.session_state.user_role in ("Administrador", "Investigador")
        if can_apply:
            if st.button("🚀 Aplicar Hiperparámetros al Modelo de Producción", type="primary", use_container_width=True):
                with st.spinner("Actualizando registro oficial y bitácora de auditoría..."):
                    try:
                        res = apply_best_params_to_system(
                            summary=summary,
                            username=st.session_state.username,
                            role=st.session_state.user_role,
                        )
                        st.success(
                            f"✅ ¡Hiperparámetros actualizados exitosamente en `models_evaluation_registry.json`! "
                            f"Nuevo score registrado: `{res['best_score']:.4f}`"
                        )
                        st.info("💡 **Portal Gerencial Actualizado:** Los nuevos hiperparámetros se reflejan automáticamente en el [Portal Ejecutivo Gerencial (Angular)](http://localhost:4200).")
                        log_audit_event(
                            category="MODELOS",
                            action=f"Hiperparámetros Optuna aplicados para {summary['model_key']} por {st.session_state.username}",
                            username=st.session_state.username,
                            role=st.session_state.user_role,
                        )
                    except Exception as ex:
                        st.error(f"❌ Error al aplicar hiperparámetros: {ex}")
        else:
            st.warning(f"🔒 El rol `{st.session_state.user_role}` no tiene permisos para actualizar modelos en producción (`models:select`). Cambie a 'Administrador' o 'Investigador' en la barra lateral.")

    with st.expander("👁️ Ver JSON Estructurado Completo", expanded=False):
        st.code(json_str, language="json")

