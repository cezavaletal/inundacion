"""
Configuración central de la plataforma SIPGI-IA para la interfaz Streamlit.
"""
from pathlib import Path
import sys

# Agregar la raíz y el backend al path de Python
BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
DATA_DIR = BASE_DIR / "data"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Constantes de la aplicación
APP_TITLE = "SIPGI-IA: Sistema Inteligente de Predicción Geoespacial de Inundaciones"
APP_SUBTITLE = "Plataforma de Predicción de Inundaciones y Zonas de Exposición mediante IA y Metodología CRISP-DM"
APP_VERSION = "1.0.0"

# Rutas de datos reales
REAL_BENCHMARK_CSV = DATA_DIR / "dataset_2000_datos.csv"
if not REAL_BENCHMARK_CSV.exists():
    REAL_BENCHMARK_CSV = DATA_DIR / "04_dataset_entrenamiento_real_ml" / "peru_flood_ml_real_training_benchmark.csv"
REAL_FLOODS_INDEC_CSV = DATA_DIR / "01_eventos_historicos_indeci_hdx" / "peru_inundaciones_historicas_filtrado.csv"
REAL_EXPOSURE_CSV = DATA_DIR / "03_exposicion_provincial_heigit_hdx" / "peru_heigit_flood_exposure_provinces_real.csv"
REAL_UNOSAT_SHP_DIR = DATA_DIR / "02_huella_satelital_unosat_piura_lambayeque" / "shapefiles" / "FL0230321PER_SHP"

# Base de datos y artefactos
DB_PATH = BACKEND_DIR / "artifacts" / "sipgi_ia.db"
MODELS_REGISTRY_JSON = BACKEND_DIR / "artifacts" / "models" / "models_evaluation_registry.json"
MODELS_BUNDLE_JOBLIB = BACKEND_DIR / "artifacts" / "models" / "trained_models_bundle.joblib"
REPORTS_DIR = BACKEND_DIR / "artifacts" / "reports"

# Clave de API para Cartografía CARTO Basemaps
CARTO_API_KEY = "cb1_5493_1_eb81a711177d38570312b258"

# Paleta de colores normativa CENEPRED para Susceptibilidad
SUSCEPTIBILITY_PALETTE = {
    "MUY_ALTO": "#d73027",  # Rojo crítico
    "ALTO": "#fc8d59",      # Naranja
    "MODERADO": "#fee08b",  # Amarillo
    "BAJO": "#91cf60",      # Verde claro
    "MUY_BAJO": "#1a9850",  # Verde oscuro
}

# 21 variables predictoras oficiales
FEATURE_COLUMNS = [
    "elevation_m", "slope_deg", "aspect_deg", "twi", "curvature", "flow_accumulation_log",
    "precip_accum_mm", "precip_max_24h_mm", "precip_intensity_mm_h", "antecedent_precip_api_mm", "seasonality_index",
    "dist_river_m", "drainage_density_km_km2", "strahler_order", "dist_waterbody_m", "basin_compactness_kc",
    "lulc_runoff_coeff", "pop_density_hab_km2", "urban_fraction", "infra_density_km_km2", "geomorph_suscept_index"
]

