"""
Módulo de gestión y carga de datasets reales para Streamlit con caché de alta velocidad.
"""
from __future__ import annotations

import hashlib
from typing import Any, Dict, Optional, Tuple
import pandas as pd
import streamlit as st

from streamlit_app.config import (
    REAL_BENCHMARK_CSV,
    REAL_FLOODS_INDEC_CSV,
    REAL_EXPOSURE_CSV,
    FEATURE_COLUMNS,
)


@st.cache_data(show_spinner=False)
def load_real_benchmark_dataset() -> pd.DataFrame:
    """Carga el dataset benchmark oficial de 2,000 unidades espaciales calibradas con 21 variables."""
    if REAL_BENCHMARK_CSV.exists():
        df = pd.read_csv(REAL_BENCHMARK_CSV)
        return df
    return pd.DataFrame()


def get_loaded_dataset() -> Tuple[Optional[pd.DataFrame], Optional[Dict[str, Any]]]:
    """
    Retorna el dataset y metadata cargados en memoria en la sesión.
    Si no hay ningún dataset cargado (estado limpio por defecto), retorna (None, None).
    """
    if "custom_dataset" in st.session_state and st.session_state.custom_dataset is not None:
        return st.session_state.custom_dataset, st.session_state.get("custom_metadata")
    if st.session_state.get("active_dataset") == "REAL_BENCHMARK":
        df = load_real_benchmark_dataset()
        meta = get_dataset_metadata(df, REAL_BENCHMARK_CSV)
        return df, meta
    return None, None



@st.cache_data(show_spinner=False)
def load_real_indeci_floods() -> pd.DataFrame:
    """Carga los 3,988 eventos de inundación real del INDECI / HDX."""
    if REAL_FLOODS_INDEC_CSV.exists():
        df = pd.read_csv(REAL_FLOODS_INDEC_CSV)
        return df
    return pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_real_exposure_data() -> pd.DataFrame:
    """Carga la matriz de 196 provincias del Perú con indicadores de exposición HeiGIT / HDX."""
    if REAL_EXPOSURE_CSV.exists():
        df = pd.read_csv(REAL_EXPOSURE_CSV)
        return df
    return pd.DataFrame()


def compute_file_sha256(path) -> str:
    """Calcula el hash SHA-256 de un archivo físico."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def get_dataset_metadata(df: pd.DataFrame, file_path) -> Dict[str, Any]:
    """Genera un reporte de auditoría y calidad del dataset cargado."""
    sha256_hash = compute_file_sha256(file_path) if file_path.exists() else "N/A"
    matched_features = [col for col in FEATURE_COLUMNS if col in df.columns]
    
    null_count = int(df.isnull().sum().sum())
    total_cells = max(1, df.shape[0] * df.shape[1])
    completeness = round((1.0 - (null_count / total_cells)) * 100.0, 2)
    
    lat_col = next((c for c in ("center_lat", "latitude", "lat") if c in df.columns), None)
    lon_col = next((c for c in ("center_lon", "longitude", "lon") if c in df.columns), None)
    
    bounds = {}
    if lat_col and lon_col and len(df) > 0:
        bounds = {
            "min_lat": round(float(df[lat_col].min()), 4),
            "max_lat": round(float(df[lat_col].max()), 4),
            "min_lon": round(float(df[lon_col].min()), 4),
            "max_lon": round(float(df[lon_col].max()), 4),
        }

    return {
        "file_name": file_path.name,
        "sha256": sha256_hash,
        "rows": len(df),
        "columns_count": len(df.columns),
        "matched_features_count": len(matched_features),
        "completeness_pct": completeness,
        "null_cells": null_count,
        "bounds": bounds,
        "data_origin": df["data_origin"].iloc[0] if "data_origin" in df.columns else "REAL_PUBLIC"
    }

