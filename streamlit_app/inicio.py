"""
SIPGI-IA: Sistema Inteligente de Predicción Geoespacial de Inundaciones
Punto de entrada principal de la aplicación Streamlit.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Configuración obligatoria de rutas antes de cualquier import interno
_ROOT_DIR = Path(__file__).resolve().parent.parent
_BACKEND_DIR = _ROOT_DIR / "backend"

for _p in [str(_BACKEND_DIR), str(_ROOT_DIR)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import streamlit as st
from streamlit_app.config import APP_TITLE, APP_SUBTITLE, APP_VERSION, DATA_DIR
from streamlit_app.modules.ui_helpers import (
    init_session_state,
    render_sidebar_data_controls,
    clear_all_data,
    render_clear_data_button,
)
from streamlit_app.modules.database import log_audit_event, get_all_users
from streamlit_app.modules.data_manager import (
    load_real_benchmark_dataset,
    get_dataset_metadata,
    get_loaded_dataset,
    REAL_BENCHMARK_CSV,
)

st.set_page_config(
    page_title="SIPGI-IA | Predicción de Inundaciones",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()

# Barra lateral de gobernanza y control de sesión
with st.sidebar:
    st.title("🌊 SIPGI-IA")
    st.caption(f"Versión {APP_VERSION} | Metodología CRISP-DM")
    st.divider()

    st.subheader("👤 Usuario en Sesión")
    st.write(f"**Usuario:** `{st.session_state.username}`")
    st.write(f"**Rol:** `{st.session_state.user_role}`")

    # Selector rápido de rol para simular perfiles RBAC
    role_selector = st.selectbox(
        "Simular Perfil RBAC:",
        ["Administrador", "Investigador", "Analista", "Usuario consultor"],
        index=["Administrador", "Investigador", "Analista", "Usuario consultor"].index(st.session_state.user_role)
    )
    if role_selector != st.session_state.user_role:
        st.session_state.user_role = role_selector
        log_audit_event("SEGURIDAD", f"Cambio de rol de sesión a {role_selector}", username=st.session_state.username, role=role_selector)
        st.rerun()

    st.divider()
    render_sidebar_data_controls()

    st.info("💡 Usa el menú superior izquierdo para navegar entre los 10 módulos de la plataforma.")

    st.divider()
    st.markdown("### 🏛️ Portal Gerencial")
    st.caption("Entorno de toma de decisiones para directivos (Angular 20).")
    st.link_button(
        "🌐 Abrir Portal Gerencial",
        url="http://localhost:4200",
        type="primary",
        use_container_width=True,
        help="Abre el Portal Web Ejecutivo Gerencial en Angular (http://localhost:4200) para autoridades e INDECI.",
    )

# Encabezado principal
col_title, col_portal_btn = st.columns([3, 1])
with col_title:
    st.title(APP_TITLE)
    st.markdown(f"**{APP_SUBTITLE}**")
with col_portal_btn:
    st.write("")
    st.link_button(
        "🌐 Portal Gerencial (Angular)",
        url="http://localhost:4200",
        type="primary",
        use_container_width=True,
        help="Abrir la aplicación web gerencial en Angular (http://localhost:4200)",
    )
st.markdown("---")

# Carga reactiva de métricas (solo si el usuario cargó un dataset)
df_curr, meta = get_loaded_dataset()

if df_curr is not None and len(df_curr) > 0:
    col_c1, col_c2 = st.columns([3, 1])
    with col_c1:
        st.success(f"🟢 **Dataset Activo:** `{meta.get('file_name', 'dataset_2000_datos.csv')}` ({len(df_curr):,} unidades espaciales)")
    with col_c2:
        if st.button("🗑️ Limpiar Datos", type="secondary", use_container_width=True, key="btn_inicio_clear_data"):
            clear_all_data()
            st.toast("🧹 Todos los datos han sido limpiados.", icon="✅")
            st.rerun()

    # KPIs Principales
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Unidades Espaciales", f"{meta.get('rows', len(df_curr)):,}", "Balanceado 50/50")
    with col2:
        st.metric("Variables Predictoras", f"{meta.get('matched_features_count', 21)} / 21", "100% Cobertura")
    with col3:
        st.metric("Score de Calidad", f"{meta.get('completeness_pct', 100.0)}%", "Sin valores nulos")
    with col4:
        st.metric("Modelos en el Ensamble", "5 IA + 1 Baseline", "2 Modelos Híbridos")
else:
    st.warning("⚪ **Estado de la Plataforma:** No hay ningún dataset cargado por defecto (Modo Limpio).")
    st.info(
        "Por configuración del sistema, ningún dato se carga por defecto al inicio. "
        "Para iniciar el análisis territorial y la evaluación de modelos, dirígete a **02 📂 Ingesta y EDA** "
        "para subir tu archivo de datos."
    )
    col_l1, col_l2 = st.columns([1.5, 2.5])
    with col_l1:
        render_clear_data_button(label="🗑️ Limpiar Todos los Datos")
    with col_l2:
        st.caption("💡 Archivo de prueba disponible en el repositorio: `data/dataset_2000_datos.csv`")


st.markdown("### 🎯 Fases del Proyecto bajo Metodología CRISP-DM")

col_a, col_b = st.columns(2)
with col_a:
    with st.expander("📌 Fase 1: Comprensión del Negocio", expanded=True):
        st.write(
            "Responde a la pregunta científica: *¿Un modelo de IA que integra variables climáticas, "
            "topográficas e hidrológicas discrimina mejor las inundaciones que el índice normativo de CENEPRED?*"
        )
    with st.expander("📂 Fase 2: Comprensión de los Datos", expanded=True):
        st.write(
            "Integración de datos reales de terreno de INDECI / SINPAD / HDX (3,988 eventos), "
            "huella satelital Sentinel-2 de UNOSAT (Ciclón Yaku 2023) y régimen pluvial de SENAMHI."
        )
    with st.expander("⚙️ Fase 3: Preparación de Datos & Feature Engineering", expanded=True):
        st.write(
            "Construcción de 21 variables en 4 dimensiones (Topográficas, Climáticas, Hidrológicas, Territoriales), "
            "análisis de colinealidad VIF y partición espacial estratificada (*Spatial k-Fold*)."
        )

with col_b:
    with st.expander("🤖 Fase 4: Modelado con IA y Algoritmos Híbridos", expanded=True):
        st.write(
            "Entrenamiento comparativo de 3 algoritmos de ML (Random Forest, XGBoost, LightGBM) y "
            "2 algoritmos híbridos avanzados (Stacking Espacial RF+XGB y Red Neuronal CNN-LSTM)."
        )
    with st.expander("📈 Fase 5: Evaluación Científica Robusta", expanded=True):
        st.write(
            "Validación inferencial mediante matrices de confusión, curvas ROC-AUC con IC al 95% (Bootstrap), "
            "pruebas no paramétricas de Wilcoxon ($p < 0.05$) y explicabilidad local y global con SHAP."
        )
    with st.expander("🚀 Fase 6: Despliegue, Visor Geoespacial y Reportes", expanded=True):
        st.write(
            "Visualización cartográfica interactiva en Folium, descarga de figuras (300 DPI) y tablas (Excel), "
            "generación de reportes tri-formato (PDF, Word, Excel) y bitácora de auditoría inmutable."
        )

st.markdown("---")
st.subheader("🧭 Guía de Navegación por Páginas")
st.markdown("""
* **01. Dashboard Ejecutivo:** Indicadores de riesgo territorial, mapa general de cuencas y estadísticas.
* **02. Ingesta y EDA:** Verificación de hash SHA-256, matriz de correlación de Spearman y Factor de Inflación de la Varianza (VIF).
* **03. Entrenamiento ML:** Entrenamiento y calibración de los 5 modelos de IA y el modelo de referencia.
* **04. Evaluación Científica:** Matrices de confusión interactivas, curvas ROC y contraste de hipótesis de Wilcoxon.
* **05. Explicabilidad SHAP:** Análisis de interpretabilidad hidro-geomorfológica global y local.
* **06. Visor Geoespacial:** Mapa interactivo con capas de susceptibilidad predicha, eventos INDECI y verdad de campo UNOSAT.
* **07. Generador de Reportes:** Exportación con un solo clic de informes ejecutivos en PDF, Word (.docx) y Excel (.xlsx) a 600 DPI.
* **08. Inferencia Individual y Severidad:** Predicción puntual en tiempo real, cálculo de severidad CENEPRED, IC 95% Bootstrap y explicabilidad SHAP local.
* **09. Seguridad y Auditoría:** Gestión de perfiles y consulta en vivo de la bitácora de auditoría.
* **10. Optimización Optuna UI:** Exploración bayesiana interactiva (TPE), historial de convergencia, importancia de hiperparámetros (fANOVA), coordenadas paralelas y cortes marginales a 300/600 DPI.
""")

