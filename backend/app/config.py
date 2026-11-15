"""
Configuración central, constantes científicas, catálogo de cuencas, variables predictoras
y niveles normativos de susceptibilidad para la plataforma SIPGI-IA (Fase 1 CRISP-DM).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = BASE_DIR / "artifacts"
DATASETS_DIR = ARTIFACTS_DIR / "datasets"
MODELS_DIR = ARTIFACTS_DIR / "models"
REPORTS_DIR = ARTIFACTS_DIR / "reports"

for directory in (ARTIFACTS_DIR, DATASETS_DIR, MODELS_DIR, REPORTS_DIR):
    directory.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    """Configuración general del sistema cargada desde variables de entorno o valores por defecto."""

    app_name: str = "SIPGI-IA: Sistema Inteligente de Predicción Geoespacial de Inundaciones"
    app_version: str = "1.0.0"
    environment: str = "development"
    random_seed: int = 42

    database_url: str = f"sqlite:///{(ARTIFACTS_DIR / 'sipgi_ia.db').as_posix()}"
    postgres_url: str = "postgresql+psycopg2://sipgi_user:sipgi_secure_2026@db:5432/sipgi_postgis"

    jwt_secret_key: str = "sipgi-ia-peru-geospatial-flood-prediction-secret-key-2026"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    default_geographic_crs: str = "EPSG:4326"
    default_metric_crs_17s: str = "EPSG:32717"
    default_metric_crs_18s: str = "EPSG:32718"
    default_metric_crs_19s: str = "EPSG:32719"

    carto_api_key: str = "cb1_5493_1_eb81a711177d38570312b258"
    carto_positron_url: str = "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}.png?key=cb1_5493_1_eb81a711177d38570312b258"
    carto_dark_url: str = "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png?key=cb1_5493_1_eb81a711177d38570312b258"
    esri_satellite_url: str = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()


# ==============================================================================
# LEYENDA CARTOGRÁFICA NORMATIVA DE 5 NIVELES DE SUSCEPTIBILIDAD (SECCIÓN 4.2)
# ==============================================================================
SUSCEPTIBILITY_LEVELS: List[Dict[str, Any]] = [
    {
        "level": 1,
        "key": "MUY_BAJO",
        "label": "Muy bajo",
        "min_prob": 0.00,
        "max_prob": 0.20,
        "color_hex": "#1a9850",
        "description": "Terrenos elevados o de fuerte pendiente con drenaje eficiente y nula recurrencia histórica.",
    },
    {
        "level": 2,
        "key": "BAJO",
        "label": "Bajo",
        "min_prob": 0.20,
        "max_prob": 0.40,
        "color_hex": "#91cf60",
        "description": "Sectores de ladera media o terrazas altas con baja acumulación de flujo superficial.",
    },
    {
        "level": 3,
        "key": "MODERADO",
        "label": "Moderado",
        "min_prob": 0.40,
        "max_prob": 0.60,
        "color_hex": "#fee08b",
        "description": "Terrazas intermedias y zonas de transición con susceptibilidad condicionada a lluvias intensas.",
    },
    {
        "level": 4,
        "key": "ALTO",
        "label": "Alto",
        "min_prob": 0.60,
        "max_prob": 0.80,
        "color_hex": "#fc8d59",
        "description": "Llanuras aluviales y sectores próximos a cauces principales con alta propensión a anegamiento.",
    },
    {
        "level": 5,
        "key": "MUY_ALTO",
        "label": "Muy alto",
        "min_prob": 0.80,
        "max_prob": 1.01,
        "color_hex": "#d73027",
        "description": "Terrazas bajas inundables, depresiones topográficas y fajas marginales con recurrencia crítica.",
    },
]


def classify_probability_to_level(prob: float) -> Dict[str, Any]:
    """Convierte una probabilidad continua [0, 1] al nivel normativo de susceptibilidad (1 a 5)."""
    p = max(0.0, min(1.0, float(prob)))
    for item in SUSCEPTIBILITY_LEVELS:
        if item["min_prob"] <= p < item["max_prob"]:
            return item
    return SUSCEPTIBILITY_LEVELS[-1]


# ==============================================================================
# CATÁLOGO DE LAS 21 VARIABLES PREDICTORAS (FASE 3 CRISP-DM)
# ==============================================================================
PREDICTOR_VARIABLES: List[Dict[str, Any]] = [
    # Variables Topográficas (6)
    {
        "name": "elevation_m",
        "label": "Elevación del terreno",
        "category": "TOPOGRAFICA",
        "unit": "m s.n.m.",
        "source": "NASA SRTM 30m / Copernicus DEM",
        "expected_direction": "negative",
        "description": "Altitud ortométrica sobre el nivel medio del mar.",
    },
    {
        "name": "slope_deg",
        "label": "Pendiente del terreno",
        "category": "TOPOGRAFICA",
        "unit": "grados (°)",
        "source": "Derivado DEM (SRTM/Copernicus)",
        "expected_direction": "negative",
        "description": "Gradiente de inclinación local de la superficie topográfica.",
    },
    {
        "name": "aspect_deg",
        "label": "Orientación del terreno (Aspecto)",
        "category": "TOPOGRAFICA",
        "unit": "grados acimutales (°)",
        "source": "Derivado DEM (SRTM/Copernicus)",
        "expected_direction": "neutral",
        "description": "Dirección azimutal de la máxima pendiente de la ladera.",
    },
    {
        "name": "twi",
        "label": "Índice Topográfico de Humedad (TWI)",
        "category": "TOPOGRAFICA",
        "unit": "adimensional",
        "source": "Derivado Hidrológico DEM: ln(a / tan(β))",
        "expected_direction": "positive",
        "description": "Cuantifica el control topográfico sobre la acumulación espacial de humedad.",
    },
    {
        "name": "curvature",
        "label": "Curvatura del terreno",
        "category": "TOPOGRAFICA",
        "unit": "1/100 m",
        "source": "Derivado Morfométrico DEM",
        "expected_direction": "negative",
        "description": "Segunda derivada de la elevación; valores negativos indican concavidad y convergencia de flujo.",
    },
    {
        "name": "flow_accumulation_log",
        "label": "Acumulación de flujo (log)",
        "category": "TOPOGRAFICA",
        "unit": "ln(celdas)",
        "source": "Dirección de flujo D8 sobre DEM",
        "expected_direction": "positive",
        "description": "Logaritmo del número de celdas aguas arriba que drenan hacia la unidad evaluada.",
    },
    # Variables Climáticas (5)
    {
        "name": "precip_accum_mm",
        "label": "Precipitación acumulada",
        "category": "CLIMATICA",
        "unit": "mm",
        "source": "SENAMHI (PISCO / Estaciones)",
        "expected_direction": "positive",
        "description": "Lámina total de agua precipitada durante la ventana de análisis.",
    },
    {
        "name": "precip_max_24h_mm",
        "label": "Precipitación máxima en 24h",
        "category": "CLIMATICA",
        "unit": "mm/día",
        "source": "SENAMHI (PISCO Diario)",
        "expected_direction": "positive",
        "description": "Valor pico de precipitación diaria que desencadena saturación y escorrentía directa.",
    },
    {
        "name": "precip_intensity_mm_h",
        "label": "Intensidad de precipitación",
        "category": "CLIMATICA",
        "unit": "mm/h",
        "source": "SENAMHI / Satélite GPM-CHIRPS",
        "expected_direction": "positive",
        "description": "Tasa horaria máxima estimada durante el evento pluvial.",
    },
    {
        "name": "antecedent_precip_api_mm",
        "label": "Precipitación antecedente (API-15)",
        "category": "CLIMATICA",
        "unit": "mm",
        "source": "Serie temporal SENAMHI (15 días previos)",
        "expected_direction": "positive",
        "description": "Índice ponderado con decaimiento exponencial que representa la humedad previa del suelo.",
    },
    {
        "name": "seasonality_index",
        "label": "Estacionalidad climática",
        "category": "CLIMATICA",
        "unit": "índice [0-1]",
        "source": "Climatología SENAMHI",
        "expected_direction": "positive",
        "description": "Índice de concentración estacional de lluvias y fase austral/FEN.",
    },
    # Variables Hidrológicas (5)
    {
        "name": "dist_river_m",
        "label": "Distancia a ríos principales",
        "category": "HIDROLOGICA",
        "unit": "m",
        "source": "ANA (Red Hidrográfica Nacional)",
        "expected_direction": "negative",
        "description": "Distancia euclidiana horizontal al cauce fluvial activo más próximo.",
    },
    {
        "name": "drainage_density_km_km2",
        "label": "Densidad de drenaje",
        "category": "HIDROLOGICA",
        "unit": "km/km²",
        "source": "ANA (Unidades Hidrográficas)",
        "expected_direction": "positive",
        "description": "Longitud total de cursos fluviales por unidad de superficie de la subcuenca.",
    },
    {
        "name": "strahler_order",
        "label": "Orden de corrientes (Strahler)",
        "category": "HIDROLOGICA",
        "unit": "orden (1-7)",
        "source": "ANA / Derivación Hidrológica",
        "expected_direction": "positive",
        "description": "Jerarquía de ramificación tributaria del cauce que influencia la celda.",
    },
    {
        "name": "dist_waterbody_m",
        "label": "Proximidad a cuerpos de agua",
        "category": "HIDROLOGICA",
        "unit": "m",
        "source": "ANA / Copernicus Water Bodies",
        "expected_direction": "negative",
        "description": "Distancia a lagunas, reservorios, esteros o humedales permanentes/estacionales.",
    },
    {
        "name": "basin_compactness_kc",
        "label": "Compacidad de cuenca (Gravelius Kc)",
        "category": "HIDROLOGICA",
        "unit": "adimensional",
        "source": "ANA (Morfometría de Cuencas)",
        "expected_direction": "negative",
        "description": "Relación entre el perímetro de la cuenca y el de un círculo de igual área (Kc cercano a 1 concentra crecidas).",
    },
    # Variables Territoriales (5)
    {
        "name": "lulc_runoff_coeff",
        "label": "Uso y cobertura del suelo (Coef. escorrentía)",
        "category": "TERRITORIAL",
        "unit": "coeficiente [0-1]",
        "source": "Copernicus WorldCover 10m / MINAM",
        "expected_direction": "positive",
        "description": "Capacidad de generación de escorrentía superficial según cobertura terrestre.",
    },
    {
        "name": "pop_density_hab_km2",
        "label": "Densidad poblacional",
        "category": "TERRITORIAL",
        "unit": "hab/km²",
        "source": "INEI / WorldPop / CENEPRED",
        "expected_direction": "positive",
        "description": "Concentración demográfica por kilómetro cuadrado en la unidad espacial.",
    },
    {
        "name": "urban_fraction",
        "label": "Fracción de zonas urbanizadas",
        "category": "TERRITORIAL",
        "unit": "proporción [0-1]",
        "source": "Copernicus Global Human Settlement / SIGRID",
        "expected_direction": "positive",
        "description": "Porcentaje de superficie impermeabilizada por edificaciones y pavimento.",
    },
    {
        "name": "infra_density_km_km2",
        "label": "Densidad de infraestructura vial y drenaje",
        "category": "TERRITORIAL",
        "unit": "km/km²",
        "source": "MTC / Provías / OSM / SIGRID",
        "expected_direction": "positive",
        "description": "Densidad de redes viales y obras lineales que interactúan con la escorrentía.",
    },
    {
        "name": "geomorph_suscept_index",
        "label": "Características geomorfológicas",
        "category": "TERRITORIAL",
        "unit": "escala ordinal (1-5)",
        "source": "INGEMMET (GEOCATMIN)",
        "expected_direction": "positive",
        "description": "Nivel de predisposición geomorfológica (5: Llanura inundable/terraza baja, 1: Macizo rocoso).",
    },
]

FEATURE_COLUMNS: List[str] = [v["name"] for v in PREDICTOR_VARIABLES]


# ==============================================================================
# CATÁLOGO DE CUENCAS HIDROGRÁFICAS PILOTO DEL PERÚ (10 REGIONES / 5 BLOQUES CV)
# ==============================================================================
PERU_PILOT_BASINS: List[Dict[str, Any]] = [
    {
        "basin_code": "UH-PIURA",
        "basin_name": "Cuenca del Río Piura",
        "department": "Piura",
        "province": "Piura",
        "district": "Castilla / Catacaos / Tambogrande",
        "ubigeo": "200104",
        "watershed_region": "PACIFICO",
        "spatial_block": 1,
        "center_lat": -5.225,
        "center_lon": -80.632,
        "utm_epsg": "EPSG:32717",
        "base_elevation_m": 32.0,
        "climate_regime": "ARIDO_FEN_EXTREMO",
    },
    {
        "basin_code": "UH-TUMBES",
        "basin_name": "Cuenca del Río Tumbes",
        "department": "Tumbes",
        "province": "Tumbes",
        "district": "Tumbes / Corrales / San Jacinto",
        "ubigeo": "240101",
        "watershed_region": "PACIFICO",
        "spatial_block": 1,
        "center_lat": -3.571,
        "center_lon": -80.459,
        "utm_epsg": "EPSG:32717",
        "base_elevation_m": 18.0,
        "climate_regime": "TROPICAL_COSTERO_FEN",
    },
    {
        "basin_code": "UH-CHANCAY",
        "basin_name": "Cuenca Chancay-Lambayeque y La Leche",
        "department": "Lambayeque",
        "province": "Chiclayo / Lambayeque",
        "district": "José Leonardo Ortiz / Íllimo / Pacora",
        "ubigeo": "140101",
        "watershed_region": "PACIFICO",
        "spatial_block": 2,
        "center_lat": -6.701,
        "center_lon": -79.845,
        "utm_epsg": "EPSG:32717",
        "base_elevation_m": 45.0,
        "climate_regime": "ARIDO_FEN_EXTREMO",
    },
    {
        "basin_code": "UH-MOCHE",
        "basin_name": "Cuenca del Río Moche y Quebrada San Ildefonso",
        "department": "La Libertad",
        "province": "Trujillo",
        "district": "Trujillo / El Porvenir / Laredo",
        "ubigeo": "130101",
        "watershed_region": "PACIFICO",
        "spatial_block": 2,
        "center_lat": -8.109,
        "center_lon": -78.985,
        "utm_epsg": "EPSG:32717",
        "base_elevation_m": 68.0,
        "climate_regime": "ARIDO_QUEBRADAS",
    },
    {
        "basin_code": "UH-RIMAC",
        "basin_name": "Cuenca del Río Rímac y Lurín",
        "department": "Lima",
        "province": "Lima",
        "district": "Lurigancho-Chosica / Chaclacayo / San Juan de Lurigancho",
        "ubigeo": "150118",
        "watershed_region": "PACIFICO",
        "spatial_block": 3,
        "center_lat": -11.965,
        "center_lon": -76.768,
        "utm_epsg": "EPSG:32718",
        "base_elevation_m": 620.0,
        "climate_regime": "CUENCA_TORRENCIAL_ANDINO_COSTERA",
    },
    {
        "basin_code": "UH-HUALLAGA",
        "basin_name": "Cuenca del Bajo y Medio Río Huallaga",
        "department": "San Martín",
        "province": "San Martín / Picota",
        "district": "Tarapoto / Picota / Juanjuí",
        "ubigeo": "220901",
        "watershed_region": "AMAZONAS",
        "spatial_block": 4,
        "center_lat": -6.820,
        "center_lon": -76.330,
        "utm_epsg": "EPSG:32718",
        "base_elevation_m": 240.0,
        "climate_regime": "FLUVIAL_AMAZONICO_ALTO",
    },
    {
        "basin_code": "UH-AMAZONAS",
        "basin_name": "Confluencia Marañón - Ucayali - Amazonas",
        "department": "Loreto",
        "province": "Maynas",
        "district": "Iquitos / Belén / Punchana",
        "ubigeo": "160101",
        "watershed_region": "AMAZONAS",
        "spatial_block": 4,
        "center_lat": -3.765,
        "center_lon": -73.245,
        "utm_epsg": "EPSG:32718",
        "base_elevation_m": 98.0,
        "climate_regime": "LLANURA_MEANDRICA_AMAZONICA",
    },
    {
        "basin_code": "UH-CHILI",
        "basin_name": "Cuenca Quilca-Chili",
        "department": "Arequipa",
        "province": "Arequipa",
        "district": "Arequipa / Yanahuara / Cerro Colorado",
        "ubigeo": "040101",
        "watershed_region": "PACIFICO",
        "spatial_block": 5,
        "center_lat": -16.404,
        "center_lon": -71.539,
        "utm_epsg": "EPSG:32719",
        "base_elevation_m": 2325.0,
        "base_slope_factor": 1.3,
        "climate_regime": "SEMIARIDO_TORRENTERAS_VOLCANICAS",
    },
    {
        "basin_code": "UH-VILCANOTA",
        "basin_name": "Cuenca del Río Vilcanota-Urubamba",
        "department": "Cusco",
        "province": "Urubamba / Calca",
        "district": "Pisac / Calca / Urubamba",
        "ubigeo": "081301",
        "watershed_region": "AMAZONAS",
        "spatial_block": 5,
        "center_lat": -13.315,
        "center_lon": -72.042,
        "utm_epsg": "EPSG:32718",
        "base_elevation_m": 2870.0,
        "climate_regime": "VALLE_INTERANDINO_PLUVIAL",
    },
    {
        "basin_code": "UH-RAMIS",
        "basin_name": "Cuenca del Río Ramis e Ilave (Hoya del Titicaca)",
        "department": "Puno",
        "province": "San Román / Azángaro",
        "district": "Juliaca / Samán / Taraco",
        "ubigeo": "211101",
        "watershed_region": "TITICACA",
        "spatial_block": 5,
        "center_lat": -15.382,
        "center_lon": -70.015,
        "utm_epsg": "EPSG:32719",
        "base_elevation_m": 3824.0,
        "climate_regime": "ALTIPLANO_LACUSTRE_ENDORREICO",
    },
]


# ==============================================================================
# ROLES Y PERMISOS DEL SISTEMA (SECCIÓN 4.8)
# ==============================================================================
ROLE_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "Administrador": {
        "key": "ADMIN",
        "description": "Control total del sistema, usuarios, roles, auditoría, datasets, modelos y reportes.",
        "permissions": [
            "dashboard:view",
            "geo:view",
            "prediction:run",
            "exposure:analyze",
            "datasets:manage",
            "models:train",
            "models:select",
            "reports:generate",
            "users:manage",
            "audit:view",
        ],
    },
    "Investigador": {
        "key": "RESEARCHER",
        "description": "Entrenamiento de modelos de IA, pruebas estadísticas (McNemar/DeLong/Bootstrap), SHAP y EDA.",
        "permissions": [
            "dashboard:view",
            "geo:view",
            "prediction:run",
            "exposure:analyze",
            "datasets:manage",
            "models:train",
            "models:select",
            "reports:generate",
        ],
    },
    "Analista": {
        "key": "ANALYST",
        "description": "Gestión de datasets, ejecución de predicciones, análisis de exposición y generación de reportes.",
        "permissions": [
            "dashboard:view",
            "geo:view",
            "prediction:run",
            "exposure:analyze",
            "datasets:manage",
            "reports:generate",
        ],
    },
    "Usuario consultor": {
        "key": "CONSULTANT",
        "description": "Consulta de dashboard, explorador geoespacial, mapas de susceptibilidad/exposición y descarga de reportes.",
        "permissions": [
            "dashboard:view",
            "geo:view",
            "reports:generate",
        ],
    },
}

