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
        st.session_state.active_dataset = "REAL_BENCHMARK"
    if "selected_basin" not in st.session_state:
        st.session_state.selected_basin = "TODAS"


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
):
    """
    Renderiza el encabezado estándar en la barra lateral con título, subtítulo
    y opcionalmente la información del usuario autenticado y perfil RBAC.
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


