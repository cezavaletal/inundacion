"""
Pruebas de validación de la Fase 1: Análisis del problema, diseño de arquitectura y configuración central.
"""
from pathlib import Path
from app.config import (
    settings,
    SUSCEPTIBILITY_LEVELS,
    classify_probability_to_level,
    PREDICTOR_VARIABLES,
    FEATURE_COLUMNS,
    PERU_PILOT_BASINS,
    ROLE_DEFINITIONS,
    BASE_DIR,
)


def test_architecture_docs_exist():
    """Verifica que la documentación de diseño integral y Fase 1 existan y no estén vacías."""
    root_dir = BASE_DIR.parent
    design_doc = root_dir / "DISENO_INTEGRAL_SOLUCION.md"
    phase1_doc = root_dir / "docs" / "01_comprension_negocio.md"
    assert design_doc.exists() and design_doc.stat().st_size > 5000
    assert phase1_doc.exists() and phase1_doc.stat().st_size > 500


def test_susceptibility_levels_normative_5_classes():
    """Verifica la leyenda cartográfica obligatoria de 5 niveles (Muy bajo a Muy alto)."""
    assert len(SUSCEPTIBILITY_LEVELS) == 5
    labels = [lvl["label"] for lvl in SUSCEPTIBILITY_LEVELS]
    assert labels == ["Muy bajo", "Bajo", "Moderado", "Alto", "Muy alto"]

    assert classify_probability_to_level(0.05)["level"] == 1
    assert classify_probability_to_level(0.25)["level"] == 2
    assert classify_probability_to_level(0.50)["level"] == 3
    assert classify_probability_to_level(0.70)["level"] == 4
    assert classify_probability_to_level(0.92)["level"] == 5


def test_predictor_variables_completeness():
    """Verifica que las 21 variables predictoras cubran las 4 dimensiones requeridas."""
    assert len(PREDICTOR_VARIABLES) == 21
    assert len(FEATURE_COLUMNS) == 21
    categories = {v["category"] for v in PREDICTOR_VARIABLES}
    assert categories == {"TOPOGRAFICA", "CLIMATICA", "HIDROLOGICA", "TERRITORIAL"}


def test_pilot_basins_and_spatial_blocks():
    """Verifica las 10 cuencas piloto peruanas y los 5 bloques espaciales de validación."""
    assert len(PERU_PILOT_BASINS) == 10
    spatial_blocks = {b["spatial_block"] for b in PERU_PILOT_BASINS}
    assert spatial_blocks == {1, 2, 3, 4, 5}


def test_rbac_roles_definition():
    """Verifica los 4 roles requeridos en la sección 4.8 del plan."""
    expected_roles = {"Administrador", "Investigador", "Analista", "Usuario consultor"}
    assert set(ROLE_DEFINITIONS.keys()) == expected_roles
    assert settings.random_seed == 42

