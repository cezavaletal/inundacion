"""
Fase 2 CRISP-DM: Adaptadores e Ingestores de Datasets Públicos Reales (CSV, GeoJSON, SHP, GeoTIFF, NetCDF).
Permite validar estructura, CRS, calidad de datos y versionamiento sin mezclar datos semilla con reales.
"""
from __future__ import annotations

import hashlib
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from app.config import DATASETS_DIR, FEATURE_COLUMNS, settings


SUPPORTED_DATASET_FORMATS = {"CSV", "GEOJSON", "SHP", "GEOTIFF", "NETCDF"}


class DataSourceAdapterError(Exception):
    """Excepción lanzada cuando un archivo importado no supera la validación técnica."""


def compute_sha256_bytes(content: bytes) -> str:
    """Calcula el hash SHA-256 para trazabilidad y versionamiento de datasets."""
    return hashlib.sha256(content).hexdigest()


def detect_file_format(filename: str) -> str:
    """Detecta el formato geoespacial o tabular a partir de la extensión del archivo."""
    lower = filename.lower()
    if lower.endswith(".csv"):
        return "CSV"
    if lower.endswith(".geojson") or lower.endswith(".json"):
        return "GEOJSON"
    if lower.endswith(".zip") or lower.endswith(".shp"):
        return "SHP"
    if lower.endswith(".tif") or lower.endswith(".tiff"):
        return "GEOTIFF"
    if lower.endswith(".nc") or lower.endswith(".netcdf"):
        return "NETCDF"
    raise DataSourceAdapterError(
        f"Formato de archivo no soportado para '{filename}'. Formatos permitidos: CSV, GeoJSON, SHP (.zip), GeoTIFF, NetCDF."
    )


def validate_and_ingest_dataset_bytes(
    filename: str,
    content: bytes,
    source_institution: str = "USUARIO / FUENTE EXTERNA",
    crs: str = "EPSG:4326",
    spatial_resolution: str = "250m - 1km",
    license_name: str = "Datos Abiertos / Institucional",
    data_origin: str = "REAL_PUBLIC",
) -> Dict[str, Any]:
    """
    Valida estructura, rango geográfico y calidad de un archivo de dataset importado y genera
    su reporte de validación técnica y metadatos versionados.
    """
    if not content:
        raise DataSourceAdapterError("El archivo proporcionado está vacío.")

    fmt = detect_file_format(filename)
    sha256_hash = compute_sha256_bytes(content)
    validation_report: Dict[str, Any] = {
        "format_detected": fmt,
        "crs_declared": crs,
        "sha256": sha256_hash,
        "file_size_bytes": len(content),
        "is_valid": True,
        "warnings": [],
        "errors": [],
        "row_count": 0,
        "columns_detected": [],
        "matched_predictor_variables": [],
        "missing_values_summary": {},
        "spatial_bounds": None,
        "quality_score": 100.0,
    }

    df: Optional[pd.DataFrame] = None

    try:
        if fmt == "CSV":
            df = pd.read_csv(io.BytesIO(content))
        elif fmt == "GEOJSON":
            geo_obj = json.loads(content.decode("utf-8"))
            if geo_obj.get("type") == "FeatureCollection":
                features = geo_obj.get("features", [])
                rows = []
                for feat in features:
                    props = dict(feat.get("properties") or {})
                    geom = feat.get("geometry") or {}
                    if geom.get("type") == "Point" and len(geom.get("coordinates", [])) >= 2:
                        props.setdefault("center_lon", geom["coordinates"][0])
                        props.setdefault("center_lat", geom["coordinates"][1])
                    rows.append(props)
                df = pd.DataFrame(rows)
            elif isinstance(geo_obj, dict) and "cells" in geo_obj:
                df = pd.DataFrame(geo_obj["cells"])
            else:
                raise DataSourceAdapterError("El archivo GeoJSON debe ser un FeatureCollection válido.")
        elif fmt == "SHP":
            # Verifica estructura de archivo ZIP con componentes Shapefile (.shp, .shx, .dbf)
            if zipfile.is_zipfile(io.BytesIO(content)):
                with zipfile.ZipFile(io.BytesIO(content)) as zf:
                    names = [n.lower() for n in zf.namelist()]
                    has_shp = any(n.endswith(".shp") for n in names)
                    has_dbf = any(n.endswith(".dbf") for n in names)
                    if not (has_shp and has_dbf):
                        raise DataSourceAdapterError(
                            "El archivo ZIP de Shapefile debe contener al menos los componentes .shp y .dbf."
                        )
                    validation_report["columns_detected"] = ["geometry_shp", "attributes_dbf"]
                    validation_report["row_count"] = len(names)
            else:
                validation_report["warnings"].append(
                    "Se recibió un archivo .shp individual; se recomienda empaquetar .shp, .shx, .dbf y .prj en un archivo .zip."
                )
        elif fmt == "GEOTIFF":
            # Verifica cabecera TIFF (II* o MM*)
            header = content[:4]
            if header not in (b"II*\x00", b"MM\x00*"):
                raise DataSourceAdapterError("El archivo no posee una cabecera binaria GeoTIFF válida (II* / MM*).")
            validation_report["columns_detected"] = ["raster_band_1"]
            validation_report["row_count"] = 1
        elif fmt == "NETCDF":
            # Verifica cabecera CDF o HDF5
            header = content[:4]
            if not (header.startswith(b"CDF") or header == b"\x89HDF"):
                raise DataSourceAdapterError("El archivo no posee una cabecera NetCDF (CDF / HDF5) válida.")
            validation_report["columns_detected"] = ["netcdf_grid_variable"]
            validation_report["row_count"] = 1
    except DataSourceAdapterError:
        raise
    except Exception as exc:
        raise DataSourceAdapterError(f"Error al procesar el archivo '{filename}': {exc}") from exc

    if df is not None:
        validation_report["row_count"] = int(len(df))
        validation_report["columns_detected"] = list(df.columns)
        matched_vars = [c for c in FEATURE_COLUMNS if c in df.columns]
        validation_report["matched_predictor_variables"] = matched_vars

        # Resumen de valores faltantes
        null_counts = df.isnull().sum().to_dict()
        validation_report["missing_values_summary"] = {
            str(k): int(v) for k, v in null_counts.items() if v > 0
        }
        total_cells = max(1, df.shape[0] * max(1, df.shape[1]))
        null_ratio = float(df.isnull().sum().sum()) / total_cells

        # Verificación de coordenadas en el ámbito territorial del Perú
        lat_col = next((c for c in ("center_lat", "lat", "latitude", "latitud") if c in df.columns), None)
        lon_col = next((c for c in ("center_lon", "lon", "longitude", "longitud") if c in df.columns), None)
        if lat_col and lon_col and len(df) > 0:
            min_lat, max_lat = float(df[lat_col].min()), float(df[lat_col].max())
            min_lon, max_lon = float(df[lon_col].min()), float(df[lon_col].max())
            validation_report["spatial_bounds"] = {
                "min_lat": round(min_lat, 5),
                "max_lat": round(max_lat, 5),
                "min_lon": round(min_lon, 5),
                "max_lon": round(max_lon, 5),
            }
            if min_lat < -19.0 or max_lat > 0.5 or min_lon < -82.0 or max_lon > -68.0:
                validation_report["warnings"].append(
                    "Algunas coordenadas exceden la envolvente geográfica continental del Perú ([-18.5°, 0°] Lat, [-81.5°, -68.5°] Lon)."
                )

        # Puntaje de calidad (0 a 100)
        completeness_score = max(0.0, 100.0 * (1.0 - null_ratio))
        var_coverage_bonus = min(15.0, len(matched_vars) * 0.7)
        validation_report["quality_score"] = round(min(100.0, 0.85 * completeness_score + var_coverage_bonus), 2)

    # Persistir copia versionada en el almacén de datasets
    safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_", ".") else "_" for ch in filename)
    stored_filename = f"{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{sha256_hash[:8]}_{safe_name}"
    stored_path = DATASETS_DIR / stored_filename
    with open(stored_path, "wb") as f:
        f.write(content)

    return {
        "filename": filename,
        "stored_path": str(stored_path),
        "format": fmt,
        "source_institution": source_institution,
        "data_origin": data_origin,
        "crs": crs,
        "spatial_resolution": spatial_resolution,
        "license": license_name,
        "sha256_hash": sha256_hash,
        "validation_report": validation_report,
    }

