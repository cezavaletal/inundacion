"""
Fase 2 CRISP-DM: Generador de Datos Semilla Hidro-Topográficamente Coherentes (SEED_SYNTHETIC)
y Catálogo de Fuentes Públicas Oficiales del Perú.

REGLA OBLIGATORIA (Sección 7 y 10 de PLAN.md):
- Todos los registros generados por este módulo llevan el marcador inmutable `data_origin = "SEED_SYNTHETIC"`.
- Nunca se presentan como eventos oficiales reales; permiten verificar y operar los 9 módulos desde el primer despliegue.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from app.config import (
    DATASETS_DIR,
    FEATURE_COLUMNS,
    PERU_PILOT_BASINS,
    PREDICTOR_VARIABLES,
    SUSCEPTIBILITY_LEVELS,
    classify_probability_to_level,
    settings,
)


OFFICIAL_DATA_SOURCES_CATALOG: List[Dict[str, Any]] = [
    {
        "code": "SENAMHI-PISCO-PRECIP",
        "name": "SENAMHI - Producto Grillado PISCO v2.1 y Estaciones Meteorológicas",
        "source_institution": "SENAMHI",
        "data_origin": "SEED_SYNTHETIC",
        "format": "NetCDF / GeoTIFF / CSV",
        "crs": "EPSG:4326",
        "spatial_resolution": "0.05° (~5 km) remuestreado a grilla maestra",
        "temporal_coverage": "1981 - 2025 (Diario / Mensual)",
        "license": "Datos Abiertos Gubernamentales del Perú (Atribución)",
        "variables_provided": [
            "precip_accum_mm",
            "precip_max_24h_mm",
            "precip_intensity_mm_h",
            "antecedent_precip_api_mm",
            "seasonality_index",
        ],
        "limitations": "La interpolación espacial en zonas altoandinas con baja densidad de estaciones puede subestimar picos convectivos locales.",
    },
    {
        "code": "NASA-COPERNICUS-DEM30",
        "name": "NASA SRTM GL1 30m & Copernicus DEM GLO-30 (Variables Topográficas)",
        "source_institution": "NASA / Copernicus ESA",
        "data_origin": "SEED_SYNTHETIC",
        "format": "GeoTIFF",
        "crs": "EPSG:4326 / UTM 17S-19S",
        "spatial_resolution": "30 m (1 arc-second)",
        "temporal_coverage": " Línea base topográfica global",
        "license": "Dominio Público / CC-BY 4.0",
        "variables_provided": [
            "elevation_m",
            "slope_deg",
            "aspect_deg",
            "twi",
            "curvature",
            "flow_accumulation_log",
        ],
        "limitations": "Representa modelos digitales de superficie (DSM) donde el dosel arbóreo denso en la Amazonía puede requerir corrección hidro-acondicionada.",
    },
    {
        "code": "ANA-RED-HIDROGRAFICA",
        "name": "ANA - Unidades Hidrográficas Pfafstetter y Red Hidrográfica Nacional 1:100,000",
        "source_institution": "ANA (Autoridad Nacional del Agua)",
        "data_origin": "SEED_SYNTHETIC",
        "format": "Shapefile / GeoJSON",
        "crs": "EPSG:4326",
        "spatial_resolution": "Escala 1:100,000",
        "temporal_coverage": "Cartografía oficial vigente",
        "license": "Uso libre con atribución institucional (SNIRH-ANA)",
        "variables_provided": [
            "dist_river_m",
            "drainage_density_km_km2",
            "strahler_order",
            "dist_waterbody_m",
            "basin_compactness_kc",
        ],
        "limitations": "Quebradas efímeras menores de orden 1 pueden no figurar en la cartografía 1:100,000 y se complementan por umbral de acumulación de flujo.",
    },
    {
        "code": "INGEMMET-COPERNICUS-TERRITORIAL",
        "name": "INGEMMET GEOCATMIN (Geomorfología) & Copernicus WorldCover 10m (Uso de Suelo)",
        "source_institution": "INGEMMET / Copernicus / INEI",
        "data_origin": "SEED_SYNTHETIC",
        "format": "GeoTIFF / Shapefile / GeoJSON",
        "crs": "EPSG:4326",
        "spatial_resolution": "10 m (WorldCover) / 1:100,000 (GEOCATMIN)",
        "temporal_coverage": "2020 - 2025",
        "license": "CC-BY 4.0 / Datos Abiertos",
        "variables_provided": [
            "lulc_runoff_coeff",
            "pop_density_hab_km2",
            "urban_fraction",
            "infra_density_km_km2",
            "geomorph_suscept_index",
        ],
        "limitations": "Las estimaciones poblacionales grilladas son aproximaciones espaciales y no sustituyen padrones censales prediales.",
    },
    {
        "code": "INDECI-CENEPRED-HISTORICO",
        "name": "INDECI (SINPAD Emergencias por Inundación) & CENEPRED (SIGRID Escenarios)",
        "source_institution": "INDECI / CENEPRED",
        "data_origin": "SEED_SYNTHETIC",
        "format": "CSV / GeoJSON / Shapefile",
        "crs": "EPSG:4326",
        "spatial_resolution": "Puntual / Distrital (UBIGEO)",
        "temporal_coverage": "2010 - 2025",
        "license": "Datos Abiertos Gubernamentales del Perú",
        "variables_provided": [
            "historical_flood_target",
            "flood_event_target",
            "exposed_elements",
        ],
        "limitations": "Posible sesgo de reporte hacia centros poblados accesibles frente a sectores rurales remotos.",
    },
]


def _make_cell_polygon(center_lon: float, center_lat: float, half_size_deg: float = 0.011) -> Dict[str, Any]:
    """Construye un polígono GeoJSON válido en EPSG:4326 alrededor del centroide de la celda."""
    min_lon = round(center_lon - half_size_deg, 6)
    max_lon = round(center_lon + half_size_deg, 6)
    min_lat = round(center_lat - half_size_deg, 6)
    max_lat = round(center_lat + half_size_deg, 6)
    return {
        "type": "Polygon",
        "coordinates": [
            [
                [min_lon, min_lat],
                [max_lon, min_lat],
                [max_lon, max_lat],
                [min_lon, max_lat],
                [min_lon, min_lat],
            ]
        ],
    }


def generate_seed_geospatial_dataset(
    cells_per_basin: int = 80,
    seed: int = settings.random_seed,
    persist_to_disk: bool = True,
) -> Dict[str, Any]:
    """
    Genera el conjunto completo de datos semilla demostrativos (`SEED_SYNTHETIC`) para las 10 cuencas
    piloto del Perú (800 unidades espaciales por defecto), incluyendo:
    - Unidades espaciales con polígonos GeoJSON y las 21 variables predictoras.
    - Variable objetivo dual: `historical_flood_target` (Susceptibilidad) y `flood_event_target` (Ocurrencia).
    - Parches espaciales 2D (5x5) y series temporales de 15 días para el modelo híbrido CNN + LSTM.
    - Inventario de eventos históricos y elementos expuestos (8 categorías).
    """
    rng = np.random.default_rng(seed)
    records: List[Dict[str, Any]] = []
    historical_events: List[Dict[str, Any]] = []
    exposed_elements: List[Dict[str, Any]] = []

    grid_cols = 10
    grid_rows = max(1, cells_per_basin // grid_cols)
    cell_step_deg = 0.024  # ~2.6 km por celda

    base_dates = [
        date(2017, 3, 25),  # El Niño Costero 2017
        date(2019, 2, 18),  # Lluvias estacionales 2019
        date(2021, 3, 10),  # Crecidas amazónicas/andinas 2021
        date(2023, 3, 15),  # Ciclón Yaku / El Niño Costero 2023 (Out-of-Time Test)
        date(2024, 2, 22),  # Periodo húmedo 2024 (Out-of-Time Test)
        date(2025, 3, 12),  # Periodo húmedo 2025 (Out-of-Time Test)
    ]

    for basin_idx, basin in enumerate(PERU_PILOT_BASINS):
        b_code = basin["basin_code"]
        b_name = basin["basin_name"]
        b_elev = float(basin["base_elevation_m"])
        b_lat = float(basin["center_lat"])
        b_lon = float(basin["center_lon"])
        spatial_block = int(basin["spatial_block"])
        watershed = basin["watershed_region"]

        for idx in range(cells_per_basin):
            r = idx // grid_cols
            c = idx % grid_cols
            # Coordenadas centradas en la cuenca
            lat = b_lat + (r - grid_rows / 2.0) * cell_step_deg
            lon = b_lon + (c - grid_cols / 2.0) * cell_step_deg
            cell_id = f"{b_code}-{idx + 1:03d}"

            # Distancia normalizada al eje fluvial principal (el río serpentea por el centro de la grilla)
            river_row_center = (grid_rows / 2.0) + 1.1 * math.sin(c * 0.65 + basin_idx)
            dist_grid = abs(r - river_row_center)

            # 1. Variables Topográficas (6)
            dist_river_m = float(np.clip(dist_grid * 620.0 + rng.normal(0, 95.0), 15.0, 5200.0))
            slope_deg = float(
                np.clip(
                    0.8 + (dist_grid ** 1.38) * 3.2 + rng.gamma(shape=1.8, scale=1.2),
                    0.2,
                    48.0,
                )
            )
            elevation_m = float(
                max(
                    3.0,
                    b_elev + (dist_grid * 38.0) + (c * 4.5) + rng.normal(0, 12.0),
                )
            )
            aspect_deg = float(rng.uniform(0.0, 360.0))
            flow_accumulation_log = float(
                np.clip(12.2 - 1.15 * dist_grid + rng.normal(0, 0.75), 1.5, 14.5)
            )
            slope_rad = math.radians(max(slope_deg, 0.25))
            twi = float(
                np.clip(
                    flow_accumulation_log - math.log(math.tan(slope_rad) + 0.005) + rng.normal(0, 0.4),
                    3.0,
                    22.5,
                )
            )
            curvature = float(
                np.clip(-1.4 + 0.55 * dist_grid + rng.normal(0, 0.65), -4.5, 4.5)
            )

            # 2. Variables Hidrológicas (5)
            drainage_density_km_km2 = float(
                np.clip(3.4 - 0.35 * dist_grid + rng.normal(0, 0.45), 0.35, 5.5)
            )
            strahler_order = int(
                np.clip(round(6.2 - 0.85 * dist_grid + rng.normal(0, 0.5)), 1, 7)
            )
            dist_waterbody_m = float(
                np.clip(dist_river_m * rng.uniform(0.75, 1.65) + rng.uniform(0, 350), 20.0, 6500.0)
            )
            basin_compactness_kc = float(
                np.clip(1.12 + 0.09 * dist_grid + rng.normal(0, 0.08), 1.02, 1.95)
            )

            # 3. Variables Territoriales (5)
            # Mayor urbanización y agricultura en terrazas bajas y medias cerca del río
            urban_fraction = float(
                np.clip(0.58 * math.exp(-0.35 * dist_grid) + rng.uniform(0.02, 0.28), 0.01, 0.96)
            )
            pop_density_hab_km2 = float(
                np.clip(urban_fraction * 4800.0 + rng.gamma(2.0, 120.0), 15.0, 9500.0)
            )
            infra_density_km_km2 = float(
                np.clip(urban_fraction * 8.5 + 0.6 + rng.normal(0, 0.45), 0.2, 12.0)
            )
            geomorph_suscept_index = int(
                np.clip(round(5.2 - 0.85 * dist_grid + rng.normal(0, 0.45)), 1, 5)
            )
            lulc_runoff_coeff = float(
                np.clip(0.32 + 0.48 * urban_fraction + 0.04 * (5 - geomorph_suscept_index) + rng.normal(0, 0.05), 0.12, 0.94)
            )

            # 4. Variables Climáticas y Serie Temporal de 15 días (5)
            obs_date = base_dates[idx % len(base_dates)]
            obs_year = obs_date.year
            is_extreme_year = obs_year in (2017, 2023, 2025)

            regime_mult = 1.35 if watershed == "AMAZONAS" else (1.25 if is_extreme_year else 0.90)
            # Serie diaria de 15 días previos de lluvia (mm/día)
            daily_rain_15d = rng.gamma(
                shape=2.1 if is_extreme_year else 1.4,
                scale=11.5 * regime_mult,
                size=15,
            )
            # Pico pluvial en los últimos 3 días de la ventana
            daily_rain_15d[-3:] *= rng.uniform(1.6, 2.8) if is_extreme_year else rng.uniform(1.1, 1.8)
            daily_rain_15d = np.round(np.clip(daily_rain_15d, 0.5, 210.0), 2)

            precip_accum_mm = float(np.round(np.sum(daily_rain_15d), 2))
            precip_max_24h_mm = float(np.round(np.max(daily_rain_15d), 2))
            precip_intensity_mm_h = float(
                np.round(precip_max_24h_mm / rng.uniform(3.2, 6.5), 2)
            )
            # API-15 con factor de decaimiento gamma = 0.85
            decay_weights = np.array([0.85 ** (15 - d) for d in range(15)])
            antecedent_precip_api_mm = float(np.round(np.sum(daily_rain_15d * decay_weights), 2))
            seasonality_index = float(
                np.round(np.clip(0.65 + (0.22 if is_extreme_year else 0.05) + rng.normal(0, 0.07), 0.15, 0.99), 3)
            )

            # 5. Mecanismo Físico No Lineal Verdadero (Con Interacciones de Segundo Orden y Umbrales Hidrológicos)
            # Esto permite evaluar objetivamente si los modelos de IA capturan relaciones no lineales complejas
            # que el índice lineal basado en reglas no puede representar completamente.
            norm_twi = (twi - 8.0) / 5.5
            norm_slope = (12.0 - slope_deg) / 8.0
            norm_river = (1400.0 - dist_river_m) / 900.0
            norm_rain = (precip_max_24h_mm - 55.0) / 35.0
            norm_api = (antecedent_precip_api_mm - 85.0) / 45.0

            # Interacción no lineal 1: Confinamiento en llanura baja saturada (TWI alto + pendiente muy baja + API alto)
            nonlinear_saturation = 1.35 * float(twi > 11.2 and slope_deg < 5.5) * max(0.0, norm_api)
            # Interacción no lineal 2: Escorrentía urbana rápida bajo lluvia intensa en cauces de alto orden
            nonlinear_urban_surge = 1.15 * urban_fraction * max(0.0, (precip_intensity_mm_h - 12.0) / 10.0) * (strahler_order / 6.0)
            # Interacción no lineal 3: Concavidad geomorfológica junto al río
            nonlinear_channel = 1.10 * float(dist_river_m < 650.0 and curvature < -0.25 and geomorph_suscept_index >= 4)

            # Logit de Susceptibilidad Territorial (predisposición intrínseca + climatología media)
            logit_susc = (
                -1.15
                + 0.75 * norm_twi
                + 0.68 * norm_slope
                + 0.72 * norm_river
                + 0.45 * ((geomorph_suscept_index - 3.0) / 1.5)
                + 0.38 * (lulc_runoff_coeff - 0.5) * 2.0
                + 0.35 * ((drainage_density_km_km2 - 2.5) / 1.5)
                + 0.85 * nonlinear_channel
                + 0.55 * (1.35 - basin_compactness_kc)
                + rng.normal(0, 0.32)
            )
            prob_susc_true = 1.0 / (1.0 + math.exp(-logit_susc))
            historical_flood_target = 1 if prob_susc_true >= 0.50 else 0

            # Logit de Ocurrencia bajo Condiciones Meteorológicas del Periodo (Susceptibilidad + Desencadenante Climático)
            logit_event = (
                0.65 * logit_susc
                + 0.82 * norm_rain
                + 0.68 * norm_api
                + 0.85 * nonlinear_saturation
                + 0.78 * nonlinear_urban_surge
                + rng.normal(0, 0.28)
            )
            prob_event_true = 1.0 / (1.0 + math.exp(-logit_event))
            flood_event_target = 1 if prob_event_true >= 0.50 else 0

            area_km2 = round(float((cell_step_deg * 111.12) ** 2), 3)
            geom_polygon = _make_cell_polygon(lon, lat, half_size_deg=cell_step_deg / 2.0)

            record = {
                "cell_id": cell_id,
                "ubigeo": basin["ubigeo"],
                "department": basin["department"],
                "province": basin["province"],
                "district": basin["district"],
                "basin_code": b_code,
                "basin_name": b_name,
                "watershed_region": watershed,
                "spatial_block": spatial_block,
                "grid_row": r,
                "grid_col": c,
                "center_lat": round(lat, 6),
                "center_lon": round(lon, 6),
                "area_km2": area_km2,
                "obs_date": obs_date.isoformat(),
                "obs_year": obs_year,
                "data_origin": "SEED_SYNTHETIC",
                # 21 Variables Predictoras
                "elevation_m": round(elevation_m, 2),
                "slope_deg": round(slope_deg, 2),
                "aspect_deg": round(aspect_deg, 2),
                "twi": round(twi, 3),
                "curvature": round(curvature, 3),
                "flow_accumulation_log": round(flow_accumulation_log, 3),
                "precip_accum_mm": precip_accum_mm,
                "precip_max_24h_mm": precip_max_24h_mm,
                "precip_intensity_mm_h": precip_intensity_mm_h,
                "antecedent_precip_api_mm": antecedent_precip_api_mm,
                "seasonality_index": seasonality_index,
                "dist_river_m": round(dist_river_m, 2),
                "drainage_density_km_km2": round(drainage_density_km_km2, 3),
                "strahler_order": strahler_order,
                "dist_waterbody_m": round(dist_waterbody_m, 2),
                "basin_compactness_kc": round(basin_compactness_kc, 3),
                "lulc_runoff_coeff": round(lulc_runoff_coeff, 3),
                "pop_density_hab_km2": round(pop_density_hab_km2, 1),
                "urban_fraction": round(urban_fraction, 3),
                "infra_density_km_km2": round(infra_density_km_km2, 3),
                "geomorph_suscept_index": geomorph_suscept_index,
                # Secuencia climática de 15 días para la rama LSTM
                "precip_series_15d": daily_rain_15d.tolist(),
                # Targets
                "historical_flood_target": historical_flood_target,
                "flood_event_target": flood_event_target,
                "geometry": geom_polygon,
            }
            records.append(record)

            # Generar registro histórico de emergencia cuando flood_event_target == 1
            if flood_event_target == 1:
                est_pop_cell = int(round(pop_density_hab_km2 * area_km2 * rng.uniform(0.08, 0.25)))
                historical_events.append(
                    {
                        "event_id": f"SINPAD-SEED-{len(historical_events) + 1:04d}",
                        "cell_id": cell_id,
                        "event_date": obs_date.isoformat(),
                        "year": obs_year,
                        "department": basin["department"],
                        "province": basin["province"],
                        "district": basin["district"],
                        "basin_code": b_code,
                        "basin_name": b_name,
                        "lat": round(lat, 6),
                        "lon": round(lon, 6),
                        "precip_max_24h_mm": precip_max_24h_mm,
                        "precip_accum_mm": precip_accum_mm,
                        "severity": "MUY ALTA" if prob_event_true >= 0.78 else "ALTA",
                        "affected_persons_est": est_pop_cell,
                        "damaged_dwellings_est": max(1, est_pop_cell // 4),
                        "source": "SEED_SYNTHETIC (Simulación calibrada estructura SINPAD-INDECI)",
                        "data_origin": "SEED_SYNTHETIC",
                    }
                )

            # Generar inventario de elementos potencialmente expuestos en la celda (Sección 4.4)
            cell_pop = round(pop_density_hab_km2 * area_km2, 0)
            cell_dwellings = round(cell_pop / 3.8, 0)
            cell_schools = int(1 if (urban_fraction > 0.35 and idx % 3 == 0) else (2 if urban_fraction > 0.65 else 0))
            cell_health = int(1 if (urban_fraction > 0.45 and idx % 5 == 0) else 0)
            cell_roads_km = round(infra_density_km_km2 * area_km2 * 0.65, 2)
            cell_bridges = int(1 if (dist_river_m < 750 and infra_density_km_km2 > 2.5 and idx % 4 == 0) else 0)
            cell_critical = int(1 if (urban_fraction > 0.50 and idx % 6 == 0) else 0)
            cell_agri_ha = round(max(0.0, (1.0 - urban_fraction) * area_km2 * 100.0 * 0.58), 1)

            exposed_elements.append(
                {
                    "cell_id": cell_id,
                    "department": basin["department"],
                    "province": basin["province"],
                    "district": basin["district"],
                    "basin_code": b_code,
                    "basin_name": b_name,
                    "center_lat": round(lat, 6),
                    "center_lon": round(lon, 6),
                    "area_km2": area_km2,
                    "population_approx": int(cell_pop),
                    "is_population_raster_approx": True,
                    "dwellings_count": int(cell_dwellings),
                    "educational_institutions": cell_schools,
                    "health_establishments": cell_health,
                    "roads_km": cell_roads_km,
                    "bridges_count": cell_bridges,
                    "critical_infrastructure_count": cell_critical,
                    "agricultural_area_ha": cell_agri_ha,
                    "data_origin": "SEED_SYNTHETIC",
                }
            )

    df = pd.DataFrame(records)
    dataset_payload = {
        "metadata": {
            "dataset_code": "SIPGI-SEED-PERU-10BASINS-V1",
            "title": "Dataset Semilla Multicuenca del Perú (10 Cuencas Piloto, 21 Variables)",
            "data_origin": "SEED_SYNTHETIC",
            "is_synthetic_seed": True,
            "disclaimer": (
                "DATOS SEMILLA DEMOSTRATIVOS (SEED_SYNTHETIC): Generados con coherencia hidro-topográfica "
                "para validación funcional de la plataforma. No constituyen registros censales u oficiales."
            ),
            "crs": settings.default_geographic_crs,
            "total_cells": len(records),
            "total_basins": len(PERU_PILOT_BASINS),
            "total_historical_events": len(historical_events),
            "created_at": date.today().isoformat(),
            "sources_catalog": OFFICIAL_DATA_SOURCES_CATALOG,
        },
        "cells": records,
        "historical_events": historical_events,
        "exposed_elements": exposed_elements,
    }

    if persist_to_disk:
        seed_json_path = DATASETS_DIR / "seed_geospatial_peru.json"
        seed_csv_path = DATASETS_DIR / "seed_geospatial_peru.csv"
        with open(seed_json_path, "w", encoding="utf-8") as f:
            json.dump(dataset_payload, f, ensure_ascii=False)
        csv_cols = [c for c in df.columns if c not in ("geometry", "precip_series_15d")]
        df[csv_cols].to_csv(seed_csv_path, index=False, encoding="utf-8")

    return dataset_payload


def load_or_create_seed_dataset() -> Dict[str, Any]:
    """Carga el dataset semilla desde disco o lo genera si aún no existe."""
    seed_json_path = DATASETS_DIR / "seed_geospatial_peru.json"
    if seed_json_path.exists():
        with open(seed_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if len(data.get("cells", [])) >= 600:
            return data
    return generate_seed_geospatial_dataset(cells_per_basin=80, persist_to_disk=True)

