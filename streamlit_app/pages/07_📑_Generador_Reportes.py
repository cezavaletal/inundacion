"""
Página 07: Generación de Reportes Operacionales y Científicos en PDF, Word y Excel
Fase 6 y 8 de CRISP-DM
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_BACKEND_DIR = _ROOT_DIR / "backend"

for _p in [str(_BACKEND_DIR), str(_ROOT_DIR)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import streamlit as st
import pandas as pd

from streamlit_app.modules.ui_helpers import init_session_state
from streamlit_app.modules.database import log_audit_event
from streamlit_app.modules.data_manager import load_real_benchmark_dataset
from streamlit_app.modules.report_bridge import generate_platform_reports
from streamlit_app.modules.ml_bridge import load_models_registry

init_session_state()
log_audit_event("REPORTES", "Acceso al Generador de Reportes Tri-Formato", username=st.session_state.username, role=st.session_state.user_role)

st.title("📑 Generación de Reportes Oficiales en PDF, Word y Excel")
st.caption("Fase 6 CRISP-DM: Generación automatizada de informes formales según las 10 secciones de la Sección 4.7.")
st.markdown("---")

df_benchmark = load_real_benchmark_dataset()
registry = load_models_registry()

cuencas = ["TODAS"] + sorted(df_benchmark["basin_name"].dropna().unique().tolist())
departamentos = ["TODOS"] + sorted(df_benchmark["department"].dropna().unique().tolist())
modelos_disponibles = [m["model_key"] for m in registry.get("models", [])] if registry else ["HYBRID_RF_XGB", "RANDOM_FOREST", "XGBOOST"]

col1, col2, col3 = st.columns(3)
with col1:
    sel_cuenca = st.selectbox("Ámbito de Cuenca:", cuencas)
with col2:
    sel_depto = st.selectbox("Ámbito Departamental:", departamentos)
with col3:
    sel_modelo = st.selectbox("Modelo Base para el Reporte:", modelos_disponibles)

report_title = st.text_input(
    "Título Oficial del Reporte:",
    value=f"Informe de Susceptibilidad y Exposición a Inundaciones — Cuenca {sel_cuenca}"
)

st.markdown("---")

if st.button("🚀 Generar Paquete de Reportes Tri-Formato", type="primary", use_container_width=True):
    with st.spinner("Compilando análisis geoespacial, tablas estadísticas, gráficos de alta resolución y mapas..."):
        try:
            reports_pack = generate_platform_reports(
                basin_filter=sel_cuenca,
                department_filter=sel_depto,
                model_key=sel_modelo,
                title=report_title
            )

            log_audit_event(
                "REPORTES",
                f"Reportes generados exitosamente: {reports_pack.get('report_id')}",
                username=st.session_state.username,
                role=st.session_state.user_role,
                resource_id=reports_pack.get("report_id")
            )

            st.success(f"✅ ¡Reportes generados exitosamente! Código de Registro: `{reports_pack.get('report_id')}`")

            # Botones de descarga de los 3 formatos
            st.markdown("### 📥 Descarga Inmediata de Archivos Generados")
            col_pdf, col_docx, col_xlsx = st.columns(3)

            with col_pdf:
                st.download_button(
                    label="📕 Descargar Informe en PDF",
                    data=reports_pack["pdf_bytes"],
                    file_name=f"{reports_pack.get('report_id')}_informe.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
                st.caption("Documento formal con resumen ejecutivo, figuras 300 DPI y matrices.")

            with col_docx:
                st.download_button(
                    label="📘 Descargar Informe en Word (.docx)",
                    data=reports_pack["docx_bytes"],
                    file_name=f"{reports_pack.get('report_id')}_informe.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True
                )
                st.caption("Texto técnico editable formateado para anexar a tesis o peritajes.")

            with col_xlsx:
                st.download_button(
                    label="📗 Descargar Libro en Excel (.xlsx)",
                    data=reports_pack["xlsx_bytes"],
                    file_name=f"{reports_pack.get('report_id')}_datos.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
                st.caption("Libro de cálculo multi-hoja con métricas, variables y predicciones.")

            # Resumen Ejecutivo generado
            st.markdown("---")
            st.subheader("📝 Resumen Ejecutivo del Informe Generado")
            st.write(reports_pack.get("summary_text", "Resumen generado satisfactoriamente."))

        except Exception as e:
            st.error(f"Error al compilar reportes: {e}")

