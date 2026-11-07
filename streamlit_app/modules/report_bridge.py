"""
Puente para la generación de reportes tri-formato (PDF, DOCX, XLSX) desde Streamlit.
"""
from __future__ import annotations

from typing import Any, Dict, Optional
import streamlit as st

from app.services.report_service import generate_all_report_formats


def generate_platform_reports(
    basin_filter: Optional[str] = None,
    department_filter: Optional[str] = None,
    model_key: Optional[str] = None,
    title: Optional[str] = None
) -> Dict[str, Any]:
    """Genera en un solo proceso los tres formatos de reporte formal (PDF, Word, Excel)."""
    b_filter = None if basin_filter == "TODAS" else basin_filter
    d_filter = None if department_filter == "TODOS" else department_filter
    
    return generate_all_report_formats(
        basin_filter=b_filter,
        department_filter=d_filter,
        model_key=model_key,
        title=title or "Reporte Operacional y de Gestión del Riesgo de Inundaciones - SIPGI-IA"
    )

