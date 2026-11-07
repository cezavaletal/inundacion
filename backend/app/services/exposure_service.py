"""
Fase 5 y 7: Servicio de Análisis Geoespacial de Exposición Territorial (Sección 4.4 de PLAN.md).

Identifica y cuantifica mediante superposición geoespacial (Shapely Polygon / Point intersection)
los elementos potencialmente expuestos en cada nivel de susceptibilidad:
1. Población (con advertencia normativa explícita sobre estimación espacial rasterizada vs. censo exacto).
2. Viviendas.
3. Instituciones educativas.
4. Establecimientos de salud.
5. Carreteras (km).
6. Puentes.
7. Infraestructura crítica.
8. Áreas agrícolas (ha).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
import numpy as np
from shapely.geometry import Point, shape

from app.adapters.seed_generator import load_or_create_seed_dataset
from app.config import SUSCEPTIBILITY_LEVELS
from app.ml.orchestrator import run_spatial_prediction


def compute_geospatial_exposure_analysis(
    dataset_payload: Optional[Dict[str, Any]] = None,
    model_key: Optional[str] = None,
    basin_filter: Optional[str] = None,
    department_filter: Optional[str] = None,
    prediction_mode: str = "METEOROLOGICAL_OCCURRENCE",
    climate_overrides: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Ejecuta la superposición geoespacial entre los polígonos predichos y el inventario territorial
    de elementos expuestos verificando intersección geométrica real con Shapely.
    """
    if dataset_payload is None:
        dataset_payload = load_or_create_seed_dataset()

    pred_result = run_spatial_prediction(
        dataset_payload=dataset_payload,
        model_key=model_key,
        basin_filter=basin_filter,
        department_filter=department_filter,
        prediction_mode=prediction_mode,
        climate_overrides=climate_overrides,
    )

    exposed_catalog = {item["cell_id"]: item for item in dataset_payload.get("exposed_elements", [])}

    # Acumuladores por nivel de susceptibilidad (1 a 5)
    by_level: Dict[int, Dict[str, Any]] = {}
    for lvl in SUSCEPTIBILITY_LEVELS:
        l_num = int(lvl["level"])
        by_level[l_num] = {
            "level": l_num,
            "key": lvl["key"],
            "label": lvl["label"],
            "color_hex": lvl["color_hex"],
            "cells_count": 0,
            "surface_km2": 0.0,
            "population_approx": 0,
            "dwellings_count": 0,
            "educational_institutions": 0,
            "health_establishments": 0,
            "roads_km": 0.0,
            "bridges_count": 0,
            "critical_infrastructure_count": 0,
            "agricultural_area_ha": 0.0,
        }

    # Acumuladores por cuenca hidrográfica para zonas de exposición Alta y Muy Alta (Niveles 4 y 5)
    by_basin_high_exposure: Dict[str, Dict[str, Any]] = {}
    critical_sectors: List[Dict[str, Any]] = []

    for pred_cell in pred_result["cells"]:
        c_id = pred_cell["cell_id"]
        lvl_num = int(pred_cell["susceptibility_level"])
        exp_item = exposed_catalog.get(c_id)
        if not exp_item:
            continue

        # Verificación geométrica de superposición espacial mediante Shapely
        poly_geom = shape(pred_cell["geometry"])
        pt_geom = Point(float(exp_item["center_lon"]), float(exp_item["center_lat"]))
        if not poly_geom.contains(pt_geom) and not poly_geom.touches(pt_geom):
            continue

        agg = by_level[lvl_num]
        agg["cells_count"] += 1
        agg["surface_km2"] = round(agg["surface_km2"] + float(pred_cell["area_km2"]), 2)
        agg["population_approx"] += int(exp_item["population_approx"])
        agg["dwellings_count"] += int(exp_item["dwellings_count"])
        agg["educational_institutions"] += int(exp_item["educational_institutions"])
        agg["health_establishments"] += int(exp_item["health_establishments"])
        agg["roads_km"] = round(agg["roads_km"] + float(exp_item["roads_km"]), 2)
        agg["bridges_count"] += int(exp_item["bridges_count"])
        agg["critical_infrastructure_count"] += int(exp_item["critical_infrastructure_count"])
        agg["agricultural_area_ha"] = round(agg["agricultural_area_ha"] + float(exp_item["agricultural_area_ha"]), 1)

        if lvl_num >= 4:
            b_code = pred_cell["basin_code"]
            if b_code not in by_basin_high_exposure:
                by_basin_high_exposure[b_code] = {
                    "basin_code": b_code,
                    "basin_name": pred_cell["basin_name"],
                    "department": pred_cell["department"],
                    "exposed_cells_high_very_high": 0,
                    "exposed_area_km2": 0.0,
                    "population_approx": 0,
                    "dwellings_count": 0,
                    "educational_institutions": 0,
                    "health_establishments": 0,
                    "roads_km": 0.0,
                    "bridges_count": 0,
                    "critical_infrastructure_count": 0,
                    "agricultural_area_ha": 0.0,
                }
            b_agg = by_basin_high_exposure[b_code]
            b_agg["exposed_cells_high_very_high"] += 1
            b_agg["exposed_area_km2"] = round(b_agg["exposed_area_km2"] + float(pred_cell["area_km2"]), 2)
            b_agg["population_approx"] += int(exp_item["population_approx"])
            b_agg["dwellings_count"] += int(exp_item["dwellings_count"])
            b_agg["educational_institutions"] += int(exp_item["educational_institutions"])
            b_agg["health_establishments"] += int(exp_item["health_establishments"])
            b_agg["roads_km"] = round(b_agg["roads_km"] + float(exp_item["roads_km"]), 2)
            b_agg["bridges_count"] += int(exp_item["bridges_count"])
            b_agg["critical_infrastructure_count"] += int(exp_item["critical_infrastructure_count"])
            b_agg["agricultural_area_ha"] = round(
                b_agg["agricultural_area_ha"] + float(exp_item["agricultural_area_ha"]), 1
            )

            critical_sectors.append(
                {
                    "cell_id": c_id,
                    "department": pred_cell["department"],
                    "province": pred_cell["province"],
                    "district": pred_cell["district"],
                    "basin_name": pred_cell["basin_name"],
                    "center_lat": pred_cell["center_lat"],
                    "center_lon": pred_cell["center_lon"],
                    "probability": pred_cell["probability"],
                    "susceptibility_level": lvl_num,
                    "level_label": pred_cell["level_label"],
                    "color_hex": pred_cell["color_hex"],
                    "population_approx": int(exp_item["population_approx"]),
                    "dwellings_count": int(exp_item["dwellings_count"]),
                    "educational_institutions": int(exp_item["educational_institutions"]),
                    "health_establishments": int(exp_item["health_establishments"]),
                    "roads_km": float(exp_item["roads_km"]),
                    "bridges_count": int(exp_item["bridges_count"]),
                    "critical_infrastructure_count": int(exp_item["critical_infrastructure_count"]),
                    "agricultural_area_ha": float(exp_item["agricultural_area_ha"]),
                    "top_shap_driver": (
                        pred_cell["top_shap_contributors"][0]["label"]
                        if pred_cell.get("top_shap_contributors")
                        else "TWI"
                    ),
                }
            )

    critical_sectors.sort(key=lambda x: (x["probability"], x["population_approx"]), reverse=True)
    basin_list = sorted(by_basin_high_exposure.values(), key=lambda x: x["population_approx"], reverse=True)

    # Totales en zonas de Susceptibilidad/Amenaza Alta y Muy Alta (Niveles 4 y 5)
    high_totals = {
        "surface_km2": round(by_level[4]["surface_km2"] + by_level[5]["surface_km2"], 2),
        "population_approx": by_level[4]["population_approx"] + by_level[5]["population_approx"],
        "dwellings_count": by_level[4]["dwellings_count"] + by_level[5]["dwellings_count"],
        "educational_institutions": by_level[4]["educational_institutions"] + by_level[5]["educational_institutions"],
        "health_establishments": by_level[4]["health_establishments"] + by_level[5]["health_establishments"],
        "roads_km": round(by_level[4]["roads_km"] + by_level[5]["roads_km"], 2),
        "bridges_count": by_level[4]["bridges_count"] + by_level[5]["bridges_count"],
        "critical_infrastructure_count": (
            by_level[4]["critical_infrastructure_count"] + by_level[5]["critical_infrastructure_count"]
        ),
        "agricultural_area_ha": round(by_level[4]["agricultural_area_ha"] + by_level[5]["agricultural_area_ha"], 1),
    }

    return {
        "metadata": pred_result["prediction_metadata"],
        "conceptual_and_census_disclaimers": {
            "population_raster_disclaimer": (
                "NOTA METODOLÓGICA OBLIGATORIA (Sección 4.4): Las cifras de población expuesta provienen de "
                "aproximaciones de densidad demográfica rasterizada superpuestas espacialmente sobre la grilla "
                "de predicción y NO deben presentarse como conteos censales prediales exactos."
            ),
            "susceptibility_vs_risk_disclaimer": (
                "DIFERENCIACIÓN CONCEPTUAL (Fase 5 CENEPRED): Este análisis cuantifica la EXPOSICIÓN territorial "
                "(presencia de personas, viviendas, infraestructura y agro en zonas de susceptibilidad/amenaza "
                "Alta y Muy Alta). No constituye por sí mismo un mapa de RIESGO definitivo, el cual requiere "
                "incorporar adicionalmente estudios locales de vulnerabilidad física, fragilidad y resiliencia."
            ),
        },
        "high_and_very_high_exposure_totals": high_totals,
        "exposure_by_susceptibility_level": [by_level[k] for k in sorted(by_level.keys())],
        "exposure_by_basin": basin_list,
        "top_critical_exposed_sectors": critical_sectors[:80],
    }

