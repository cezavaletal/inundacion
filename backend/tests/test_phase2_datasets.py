"""
Pruebas de validación de la Fase 2: Identificación, generación de datos semilla y adaptadores de datasets.
"""
import json
import zipfile
import io
import pandas as pd
import pytest

from app.adapters.seed_generator import (
    generate_seed_geospatial_dataset,
    load_or_create_seed_dataset,
    OFFICIAL_DATA_SOURCES_CATALOG,
)
from app.adapters.file_ingestor import (
    validate_and_ingest_dataset_bytes,
    DataSourceAdapterError,
)
from app.config import FEATURE_COLUMNS


def test_seed_dataset_generation_and_integrity():
    """Verifica que el dataset semilla contenga las 10 cuencas, 21 variables y etiqueta SEED_SYNTHETIC."""
    payload = load_or_create_seed_dataset()
    meta = payload["metadata"]
    cells = payload["cells"]
    events = payload["historical_events"]
    exposed = payload["exposed_elements"]

    assert meta["data_origin"] == "SEED_SYNTHETIC"
    assert meta["is_synthetic_seed"] is True
    assert len(cells) == 800
    assert len(exposed) == 800
    assert len(events) > 50

    sample = cells[0]
    for col in FEATURE_COLUMNS:
        assert col in sample, f"Falta la variable predictora {col}"
    assert sample["data_origin"] == "SEED_SYNTHETIC"
    assert sample["geometry"]["type"] == "Polygon"
    assert len(sample["precip_series_15d"]) == 15


def test_exposed_elements_categories_and_census_disclaimer():
    """Verifica las 8 categorías de elementos expuestos y la marca de aproximación poblacional."""
    payload = load_or_create_seed_dataset()
    exp0 = payload["exposed_elements"][0]
    required_keys = [
        "population_approx",
        "is_population_raster_approx",
        "dwellings_count",
        "educational_institutions",
        "health_establishments",
        "roads_km",
        "bridges_count",
        "critical_infrastructure_count",
        "agricultural_area_ha",
    ]
    for k in required_keys:
        assert k in exp0
    assert exp0["is_population_raster_approx"] is True


def test_csv_and_geojson_adapter_validation():
    """Verifica la validación e ingesta real de archivos CSV y GeoJSON."""
    csv_content = (
        "cell_id,center_lat,center_lon,elevation_m,slope_deg,twi,precip_max_24h_mm\n"
        "REAL-001,-5.194,-80.632,29.5,1.8,14.2,95.4\n"
        "REAL-002,-11.965,-76.768,615.0,8.4,9.1,42.0\n"
    ).encode("utf-8")

    res = validate_and_ingest_dataset_bytes(
        filename="estaciones_senamhi_muestra.csv",
        content=csv_content,
        source_institution="SENAMHI",
        data_origin="REAL_PUBLIC",
    )
    assert res["format"] == "CSV"
    assert res["data_origin"] == "REAL_PUBLIC"
    assert res["validation_report"]["row_count"] == 2
    assert "twi" in res["validation_report"]["matched_predictor_variables"]

    geojson_obj = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"cell_id": "GJ-01", "elevation_m": 45.0, "slope_deg": 2.1},
                "geometry": {"type": "Point", "coordinates": [-80.63, -5.20]},
            }
        ],
    }
    res_gj = validate_and_ingest_dataset_bytes(
        filename="puntos_control.geojson",
        content=json.dumps(geojson_obj).encode("utf-8"),
        source_institution="CENEPRED",
        data_origin="REAL_PUBLIC",
    )
    assert res_gj["format"] == "GEOJSON"
    assert res_gj["validation_report"]["row_count"] == 1


def test_shapefile_zip_and_geotiff_validation():
    """Verifica el adaptador para archivos Shapefile (.zip) y GeoTIFF (.tif)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("cuenca.shp", b"0000")
        zf.writestr("cuenca.dbf", b"0000")
        zf.writestr("cuenca.shx", b"0000")
    res_shp = validate_and_ingest_dataset_bytes(
        filename="cuenca_ana.zip",
        content=buf.getvalue(),
        source_institution="ANA",
    )
    assert res_shp["format"] == "SHP"
    assert res_shp["validation_report"]["is_valid"] is True

    # GeoTIFF válido (Little-endian II*\x00)
    res_tif = validate_and_ingest_dataset_bytes(
        filename="dem_srtm_30m.tif",
        content=b"II*\x00" + b"\x00" * 32,
        source_institution="NASA SRTM",
    )
    assert res_tif["format"] == "GEOTIFF"

    with pytest.raises(DataSourceAdapterError):
        validate_and_ingest_dataset_bytes("invalido.exe", b"1234")

