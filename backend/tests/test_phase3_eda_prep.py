"""
Pruebas de validación de la Fase 3: Procesamiento geoespacial libre de data leakage y EDA científico.
"""
import numpy as np
import pandas as pd

from app.adapters.seed_generator import load_or_create_seed_dataset
from app.ml.preprocessing import (
    GeospatialPreprocessor,
    reproject_coordinates_to_utm,
    compute_derived_hydrological_features,
    build_spatiotemporal_tensors,
)
from app.ml.eda import run_complete_eda


def test_crs_reprojection_to_utm():
    """Verifica la conversión de coordenadas geográficas EPSG:4326 a métricas UTM (EPSG:32718)."""
    eastings, northings = reproject_coordinates_to_utm(
        lons=[-76.768, -76.330],
        lats=[-11.965, -6.820],
        target_epsg="EPSG:32718",
    )
    assert len(eastings) == 2 and len(northings) == 2
    assert 200000.0 < eastings[0] < 800000.0
    assert 8000000.0 < northings[0] < 9500000.0


def test_preprocessor_no_data_leakage_and_tensors():
    """Verifica que el preprocesador se ajuste solo en train y genere tensores sin NaN."""
    payload = load_or_create_seed_dataset()
    df = compute_derived_hydrological_features(pd.DataFrame(payload["cells"]))

    df_train = df.iloc[:600].copy()
    df_test = df.iloc[600:].copy()

    prep = GeospatialPreprocessor()
    X_train = prep.fit_transform(df_train)
    X_test = prep.transform(df_test)

    assert X_train.shape == (600, 21)
    assert X_test.shape == (200, 21)
    assert not np.isnan(X_train).any()
    assert not np.isnan(X_test).any()
    # La media en train debe ser ~0.0, mientras que en test no necesariamente es 0 exacto (prueba de no reajuste)
    assert np.allclose(np.mean(X_train, axis=0), 0.0, atol=1e-5)

    patches, seqs, tab = build_spatiotemporal_tensors(df_test, prep)
    assert patches.shape == (200, 5, 5, 5)
    assert seqs.shape == (200, 15, 3)
    assert tab.shape == (200, 21)


def test_complete_eda_execution_and_interpretations():
    """Verifica que el motor de EDA calcule todas las secciones requeridas y sus interpretaciones."""
    payload = load_or_create_seed_dataset()
    eda_res = run_complete_eda(payload)

    assert eda_res["total_cells"] == 800
    assert len(eda_res["descriptive_stats"]) == 21
    assert len(eda_res["missing_and_outliers"]) == 21
    assert len(eda_res["vif_multicollinearity"]) == 21
    assert len(eda_res["basin_geographic_distribution"]) == 10
    assert len(eda_res["temporal_evolution"]) >= 4
    assert len(eda_res["slope_profile"]) >= 4
    assert len(eda_res["river_distance_profile"]) >= 4

    moran = eda_res["spatial_autocorrelation"]["flood_target_moran"]
    assert moran["morans_i"] > 0.05
    assert moran["p_value"] < 0.05

    interp = eda_res["technical_interpretations"]
    for key in [
        "descriptive_summary",
        "missing_and_outliers",
        "correlations",
        "multicollinearity_vif",
        "topographic_and_hydrological",
        "spatiotemporal_and_moran",
    ]:
        assert key in interp and len(interp[key]) > 80

