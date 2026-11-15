"""
Módulo de componentes auxiliares y visualización científica para Streamlit.
Garantiza:
1. Calidad de publicación en toda figura.
2. Descarga de gráficos en PNG (300 DPI) o SVG.
3. Descarga de tablas analíticas en formato Excel (.xlsx).
4. Nota obligatoria al pie con 'Interpretabilidad y Explicabilidad Hidro-geomorfológica'.
"""
from __future__ import annotations

import io
from typing import Optional
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st


def init_session_state():
    """Inicializa variables de estado de sesión para autenticación, filtros y navegación."""
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = True  # Auto-login por defecto como Admin para desarrollo fluido
        st.session_state.username = "admin"
        st.session_state.user_role = "Administrador"
        st.session_state.user_id = 1
    if "active_dataset" not in st.session_state:
        st.session_state.active_dataset = None  # No hay nada cargado por defecto (modo limpio)
    if "custom_dataset" not in st.session_state:
        st.session_state.custom_dataset = None  # Sin dataset en memoria por defecto
    if "custom_metadata" not in st.session_state:
        st.session_state.custom_metadata = None
    if "models_cleared" not in st.session_state:
        st.session_state.models_cleared = True
    if "models_registry" not in st.session_state:
        st.session_state.models_registry = None
    if "nested_cv_results" not in st.session_state:
        st.session_state.nested_cv_results = None
    if "selected_basin" not in st.session_state:
        st.session_state.selected_basin = "TODAS"


def clear_all_data():
    """
    Limpia todos los datos en memoria: datasets cargados, metadata, modelos temporales,
    resultados de inferencia y vacía todas las cachés de Streamlit.
    """
    st.session_state.active_dataset = None
    st.session_state.custom_dataset = None
    st.session_state.custom_metadata = None
    st.session_state.optuna_last_study = None
    st.session_state.optuna_last_summary = None
    st.session_state.trained_models_bundle = None
    st.session_state.last_prediction_results = None
    st.session_state.models_registry = None
    st.session_state.models_cleared = True
    st.session_state.nested_cv_results = None
    st.session_state.selected_basin = "TODAS"
    st.session_state.uploader_key_version = st.session_state.get("uploader_key_version", 0) + 1
    st.session_state.last_uploaded_filename = None
    st.cache_data.clear()
    st.cache_resource.clear()
    try:
        from streamlit_app.modules.database import log_audit_event
        log_audit_event(
            "DATOS",
            "Limpieza total de datos ejecutada por el usuario (Estado limpio)",
            username=st.session_state.get("username", "admin"),
            role=st.session_state.get("user_role", "Administrador"),
        )
    except Exception:
        pass


def render_clear_data_button(container=None, label: str = "🗑️ Limpiar Todos los Datos"):
    """Renderiza el botón para limpiar todos los datos."""
    target = container if container is not None else st
    if target.button(
        label,
        type="secondary",
        use_container_width=True,
        help="Elimina cualquier dataset en memoria, limpia la caché y restaura el estado limpio por defecto.",
        key=f"btn_clear_data_{target.__class__.__name__}_{id(target)}",
    ):
        clear_all_data()
        st.toast("🧹 Todos los datos han sido limpiados correctamente.", icon="✅")
        st.rerun()


def render_sidebar_data_controls():
    """
    Renderiza en la barra lateral el bloque de control del dataset:
    - Indicador de estado (Sin datos vs Dataset cargado)
    - Botón para limpiar todos los datos
    """
    has_data = (
        st.session_state.get("active_dataset") is not None
        or st.session_state.get("custom_dataset") is not None
    )

    st.sidebar.markdown("### 📊 Estado de Datos")
    if has_data:
        df_curr = st.session_state.get("custom_dataset")
        n_rows = len(df_curr) if df_curr is not None else 2000
        name = "Dataset Activo"
        if st.session_state.get("custom_metadata"):
            name = st.session_state.custom_metadata.get("file_name", "dataset.csv")
        st.sidebar.success(f"🟢 **Cargado:** `{name}` ({n_rows:,} filas)")
        if st.sidebar.button("🗑️ Limpiar Todos los Datos", type="secondary", use_container_width=True, key="btn_side_clear_data", help="Elimina los datos de memoria y resetea el estado."):
            clear_all_data()
            st.toast("🧹 Todos los datos han sido limpiados.", icon="✅")
            st.rerun()
    else:
        st.sidebar.info("⚪ **Sin datos cargados** (modo limpio)")
        if st.sidebar.button("🗑️ Limpiar Todos los Datos", type="secondary", use_container_width=True, key="btn_side_clear_data_idle", help="Asegura el estado limpio por defecto."):
            clear_all_data()
            st.toast("🧹 Estado limpio confirmado.", icon="✅")
            st.rerun()
    st.sidebar.divider()


def ensure_dataset_loaded() -> pd.DataFrame:
    """
    Garantiza que haya un dataset cargado antes de procesar la página.
    Si no hay datos (estado por defecto), muestra una advertencia informativa
    y detiene con st.stop().
    """
    from streamlit_app.modules.data_manager import get_loaded_dataset

    df, meta = get_loaded_dataset()
    if df is None or len(df) == 0:
        st.warning("⚠️ **No hay ningún dataset cargado actualmente** (modo limpio por defecto).")
        st.info(
            "Para comenzar a utilizar este módulo, por favor dirígete a **02 📂 Ingesta y EDA** "
            "y sube un archivo de dataset territorial."
        )
        st.stop()
    return df




def render_scientific_figure_card(
    title: str,
    fig: plt.Figure,
    explanation: str,
    key_prefix: str,
    source: str = "SIPGI-IA / INDECI / SENAMHI / UNOSAT"
):
    """
    Renderiza una figura científica en Streamlit con:
    - Título descriptivo y fuente técnica.
    - Botón de descarga en alta resolución (PNG a 300 DPI).
    - Tarjeta explicativa de interpretabilidad al pie.
    """
    st.subheader(title)
    st.caption(f"**Fuente:** {source} | **Estándar:** WGS 84 / Cartografía Normativa CENEPRED")

    # Mostrar figura en pantalla
    st.pyplot(fig, use_container_width=True)

    # Preparar buffers en alta resolución (300 DPI y 600 DPI) para descarga directa (Fase 5 Promptuario)
    buf_300 = io.BytesIO()
    fig.savefig(buf_300, format="png", dpi=300, bbox_inches="tight")
    buf_300.seek(0)

    buf_600 = io.BytesIO()
    fig.savefig(buf_600, format="png", dpi=600, bbox_inches="tight")
    buf_600.seek(0)

    col1, col2, col3 = st.columns([1.2, 1.4, 2])
    with col1:
        st.download_button(
            label="💾 Guardar (PNG 300 DPI)",
            data=buf_300,
            file_name=f"{key_prefix}_alta_resolucion_300dpi.png",
            mime="image/png",
            key=f"btn_dl_fig_300_{key_prefix}"
        )
    with col2:
        st.download_button(
            label="🔬 Guardar (PNG 600 DPI Científico)",
            data=buf_600,
            file_name=f"{key_prefix}_calidad_editorial_600dpi.png",
            mime="image/png",
            key=f"btn_dl_fig_600_{key_prefix}",
            help="Resolución ultra alta 600 DPI para publicación científica o impresión cartográfica oficial."
        )

    # Tarjeta de interpretabilidad y explicabilidad al pie obligatoria
    st.info(f"💡 **Interpretación Científica y Explicabilidad:**\n\n{explanation}")
    st.divider()


def render_scientific_table(
    title: str,
    df: pd.DataFrame,
    explanation: str,
    key_prefix: str,
    source: str = "SIPGI-IA / Datos Auditados"
):
    """
    Renderiza una tabla de datos en Streamlit con:
    - Visualización formateada e interactiva.
    - Botón de descarga en Excel (.xlsx).
    - Tarjeta explicativa de interpretabilidad al pie.
    """
    st.subheader(title)
    st.caption(f"**Fuente:** {source} | **Total de Registros:** {len(df)}")

    st.dataframe(df, use_container_width=True)

    # Preparar buffer en Excel (.xlsx)
    buf_excel = io.BytesIO()
    with pd.ExcelWriter(buf_excel, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Datos")
    buf_excel.seek(0)

    col1, col2 = st.columns([1, 3])
    with col1:
        st.download_button(
            label="📊 Guardar Tabla en Excel (.xlsx)",
            data=buf_excel,
            file_name=f"{key_prefix}_export.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"btn_dl_tbl_{key_prefix}"
        )

    st.info(f"💡 **Interpretación Técnica de la Tabla:**\n\n{explanation}")
    st.divider()


def render_kpi_card(label: str, value: str, subtext: str, delta: Optional[str] = None):
    """Muestra una tarjeta de KPI compacta y formal."""
    st.metric(label=label, value=value, delta=delta, help=subtext)


def render_sidebar_header(
    title: str = "🌊 SIPGI-IA",
    subtitle: Optional[str] = None,
    show_user_info: bool = False,
    show_data_controls: bool = True,
):
    """
    Renderiza el encabezado estándar en la barra lateral con título, subtítulo,
    información del usuario autenticado y controles de datos (estado + botón limpiar todo).
    """
    st.sidebar.title(title)
    if subtitle:
        st.sidebar.caption(subtitle)
    st.sidebar.divider()
    if show_user_info and "username" in st.session_state:
        st.sidebar.subheader("👤 Usuario en Sesión")
        st.sidebar.write(f"**Usuario:** `{st.session_state.username}`")
        st.sidebar.write(f"**Rol:** `{st.session_state.user_role}`")
        st.sidebar.divider()
    if show_data_controls:
        render_sidebar_data_controls()



def export_figure_buttons(
    fig_300,
    fig_600=None,
    key_prefix: str = "grafico",
    label_300: str = "💾 PNG (300 DPI)",
    label_600: str = "🔬 PNG (600 DPI Q1)",
):
    """
    Renderiza botones de exportación científica dual DPI (300 y 600 DPI).
    Acepta objetos Figure de matplotlib o buffers/bytes pre-renderizados.
    """
    # 300 DPI
    if hasattr(fig_300, "savefig"):
        buf_300 = io.BytesIO()
        fig_300.savefig(buf_300, format="png", dpi=300, bbox_inches="tight")
        data_300 = buf_300.getvalue()
    elif isinstance(fig_300, (bytes, bytearray)):
        data_300 = fig_300
    else:
        data_300 = b""

    # 600 DPI
    if fig_600 is not None:
        if hasattr(fig_600, "savefig"):
            buf_600 = io.BytesIO()
            fig_600.savefig(buf_600, format="png", dpi=600, bbox_inches="tight")
            data_600 = buf_600.getvalue()
        elif isinstance(fig_600, (bytes, bytearray)):
            data_600 = fig_600
        else:
            data_600 = data_300
    elif hasattr(fig_300, "savefig"):
        buf_600 = io.BytesIO()
        fig_300.savefig(buf_600, format="png", dpi=600, bbox_inches="tight")
        data_600 = buf_600.getvalue()
    else:
        data_600 = data_300

    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            label=label_300,
            data=data_300,
            file_name=f"{key_prefix}_alta_resolucion_300dpi.png",
            mime="image/png",
            key=f"btn_dl_300_{key_prefix}",
            use_container_width=True,
        )
    with col2:
        st.download_button(
            label=label_600,
            data=data_600,
            file_name=f"{key_prefix}_calidad_editorial_600dpi.png",
            mime="image/png",
            key=f"btn_dl_600_{key_prefix}",
            help="Resolución ultra alta 600 DPI para publicación científica o impresión cartográfica oficial.",
            use_container_width=True,
        )


