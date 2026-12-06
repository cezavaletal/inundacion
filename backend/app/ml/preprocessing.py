"""
Fase 3 CRISP-DM: Pipeline Reproducible de Preparación de Datos Geoespaciales e Ingeniería de Características.

Implementa:
- Limpieza, imputación y tratamiento de valores faltantes/atípicos (ajustado exclusivamente en entrenamiento).
- Homogeneización de Sistemas de Referencia de Coordenadas (CRS: EPSG:4326 <-> UTM 17S/18S/19S con PyProj).
- Cálculo de variables derivadas (TWI, API-15, componentes cíclicos de orientación).
- Extracción de parches espaciales 2D (K x K x C) y secuencias temporales 1D (T x C) para el modelo híbrido CNN + LSTM.
- Estandarización estricta libre de fuga de información (Data Leakage).
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from pyproj import Transformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import RobustScaler, StandardScaler

from app.config import FEATURE_COLUMNS, settings


SPATIAL_PATCH_CHANNELS = [
    "elevation_m",
    "slope_deg",
    "twi",
    "dist_river_m",
    "lulc_runoff_coeff",
]


def reproject_coordinates_to_utm(
    lons: np.ndarray | List[float],
    lats: np.ndarray | List[float],
    target_epsg: str = "EPSG:32718",
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Homogeneiza coordenadas geográficas (EPSG:4326) al sistema métrico proyectado UTM
    correspondiente al huso peruano (EPSG:32717, EPSG:32718 o EPSG:32719).
    """
    transformer = Transformer.from_crs(
        settings.default_geographic_crs,
        target_epsg,
        always_xy=True,
    )
    easting, northing = transformer.transform(np.asarray(lons, dtype=float), np.asarray(lats, dtype=float))
    return np.asarray(easting, dtype=float), np.asarray(northing, dtype=float)


def compute_derived_hydrological_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Verifica o recalcula variables derivadas topográficas, climáticas e hidrológicas
    garantizando consistencia física cuando se integran nuevas fuentes de datos.
    """
    out = df.copy()

    if "twi" not in out.columns and {"flow_accumulation_log", "slope_deg"}.issubset(out.columns):
        slope_rad = np.radians(np.clip(out["slope_deg"].astype(float), 0.25, 85.0))
        out["twi"] = out["flow_accumulation_log"].astype(float) - np.log(np.tan(slope_rad) + 0.005)

    if "antecedent_precip_api_mm" not in out.columns and "precip_accum_mm" in out.columns:
        out["antecedent_precip_api_mm"] = (out["precip_accum_mm"].astype(float) * 0.48).round(2)

    # Componentes trigonométricos de orientación del terreno (evita discontinuidad 0° == 360°)
    if "aspect_deg" in out.columns:
        aspect_rad = np.radians(out["aspect_deg"].astype(float))
        out["aspect_sin"] = np.sin(aspect_rad).round(4)
        out["aspect_cos"] = np.cos(aspect_rad).round(4)

    return out


class GeospatialPreprocessor:
    """
    Transformador reproducible que ajusta sus parámetros estadísticos (imputación por mediana,
    recorte de outliers por cuantiles robustos y estandarización Z-score) EXCLUSIVAMENTE
    sobre el subconjunto de entrenamiento para impedir fuga de información (Data Leakage).
    """

    def __init__(self, feature_columns: Optional[List[str]] = None):
        self.feature_columns: List[str] = list(feature_columns or FEATURE_COLUMNS)
        self.imputer = SimpleImputer(strategy="median")
        self.scaler = StandardScaler()
        self.lower_bounds_: Optional[np.ndarray] = None
        self.upper_bounds_: Optional[np.ndarray] = None
        self.is_fitted_: bool = False

    def fit(self, df_train: pd.DataFrame) -> "GeospatialPreprocessor":
        """Ajusta umbrales de valores atípicos, imputador y escalador solo en datos de entrenamiento."""
        X_raw = df_train[self.feature_columns].astype(float).values
        X_imp = self.imputer.fit_transform(X_raw)
        # Límites intercuantílicos robustos (percentil 0.5% a 99.5%) calculados solo en train
        self.lower_bounds_ = np.percentile(X_imp, 0.5, axis=0)
        self.upper_bounds_ = np.percentile(X_imp, 99.5, axis=0)
        X_clipped = np.clip(X_imp, self.lower_bounds_, self.upper_bounds_)
        self.scaler.fit(X_clipped)
        self.is_fitted_ = True
        return self

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        """Transforma un DataFrame aplicando los parámetros aprendidos en entrenamiento."""
        if not self.is_fitted_:
            raise RuntimeError("GeospatialPreprocessor debe ajustarse con .fit(df_train) antes de .transform().")
        X_raw = df[self.feature_columns].astype(float).values
        X_imp = self.imputer.transform(X_raw)
        X_clipped = np.clip(X_imp, self.lower_bounds_, self.upper_bounds_)
        return self.scaler.transform(X_clipped)

    def fit_transform(self, df_train: pd.DataFrame) -> np.ndarray:
        """Ajusta y transforma el subconjunto de entrenamiento."""
        return self.fit(df_train).transform(df_train)


def build_spatiotemporal_tensors(
    df: pd.DataFrame,
    preprocessor: GeospatialPreprocessor,
    patch_size: int = 5,
    seq_len: int = 15,
    reference_lookup_df: Optional[pd.DataFrame] = None,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Construye los tres tensores de entrada requeridos por el modelo híbrido 2D-CNN + LSTM
    GARANTIZANDO AISLAMIENTO ESPACIAL LIBRE DE FUGA (corrección Vector L1):
    - Si `reference_lookup_df` es `None`, el diccionario de vecindad `grid_lookup` se construye
      EXCLUSIVAMENTE con las celdas presentes en `df` (la partición actual: train, val o test por separado),
      impidiendo que los parches 5x5 de entrenamiento lean atributos de validación o prueba.
    1. `X_spatial_patches`: Tensor (N, C_spatial, K, K) representando la vecindad topográfica/hidrológica.
    2. `X_temporal_seq`: Tensor (N, T, 3) con la serie diaria de 15 días de:
       [precipitación diaria normalizada, precipitación acumulada móvil, índice API dinámico].
    3. `X_tabular`: Matriz (N, 21) con las variables predictoras estandarizadas.
    """
    X_tabular = preprocessor.transform(df)
    n_samples = len(df)
    half_k = patch_size // 2
    n_channels = len(SPATIAL_PATCH_CHANNELS)

    # Índices de los canales espaciales dentro de FEATURE_COLUMNS
    channel_indices = [preprocessor.feature_columns.index(ch) for ch in SPATIAL_PATCH_CHANNELS]

    lookup_df = reference_lookup_df if reference_lookup_df is not None else df
    X_lookup_tab = X_tabular if reference_lookup_df is None else preprocessor.transform(lookup_df)
    n_lookup = len(lookup_df)

    # Mapa rápido por (basin_code, grid_row, grid_col) -> vector de canales estandarizados AISLADO a la partición
    grid_lookup: Dict[Tuple[str, int, int], np.ndarray] = {}
    lk_basins = lookup_df["basin_code"].astype(str).values if "basin_code" in lookup_df.columns else np.repeat("DEFAULT", n_lookup)
    lk_rows = lookup_df["grid_row"].astype(int).values if "grid_row" in lookup_df.columns else np.arange(n_lookup) // 10
    lk_cols = lookup_df["grid_col"].astype(int).values if "grid_col" in lookup_df.columns else np.arange(n_lookup) % 10

    for idx in range(n_lookup):
        grid_lookup[(lk_basins[idx], int(lk_rows[idx]), int(lk_cols[idx]))] = X_lookup_tab[idx, channel_indices]

    basin_codes = df["basin_code"].astype(str).values if "basin_code" in df.columns else np.repeat("DEFAULT", n_samples)
    grid_rows = df["grid_row"].astype(int).values if "grid_row" in df.columns else np.arange(n_samples) // 10
    grid_cols = df["grid_col"].astype(int).values if "grid_col" in df.columns else np.arange(n_samples) % 10

    X_spatial_patches = np.zeros((n_samples, n_channels, patch_size, patch_size), dtype=np.float32)
    for idx in range(n_samples):
        b_code = basin_codes[idx]
        r0 = int(grid_rows[idx])
        c0 = int(grid_cols[idx])
        center_vec = X_tabular[idx, channel_indices]
        for dr in range(-half_k, half_k + 1):
            for dc in range(-half_k, half_k + 1):
                neighbor_vec = grid_lookup.get((b_code, r0 + dr, c0 + dc), center_vec)
                X_spatial_patches[idx, :, dr + half_k, dc + half_k] = neighbor_vec

    # Construcción de secuencias temporales (N, 15, 3)
    X_temporal_seq = np.zeros((n_samples, seq_len, 3), dtype=np.float32)
    has_series = "precip_series_15d" in df.columns
    for idx in range(n_samples):
        if has_series and isinstance(df.iloc[idx]["precip_series_15d"], list) and len(df.iloc[idx]["precip_series_15d"]) == seq_len:
            rain_seq = np.asarray(df.iloc[idx]["precip_series_15d"], dtype=np.float32)
        else:
            # Reconstrucción determinista a partir de precip_accum_mm y precip_max_24h_mm cuando el archivo externo no trae serie diaria
            total_rain = float(df.iloc[idx]["precip_accum_mm"])
            max_rain = float(df.iloc[idx]["precip_max_24h_mm"])
            base_daily = max(0.0, (total_rain - max_rain) / max(1, seq_len - 1))
            rain_seq = np.full(seq_len, base_daily, dtype=np.float32)
            rain_seq[-1] = max_rain

        cum_rain = np.cumsum(rain_seq)
        api_running = np.zeros(seq_len, dtype=np.float32)
        running_val = 0.0
        for t_step in range(seq_len):
            running_val = 0.85 * running_val + rain_seq[t_step]
            api_running[t_step] = running_val

        # Normalización de escala física estable
        X_temporal_seq[idx, :, 0] = rain_seq / 80.0
        X_temporal_seq[idx, :, 1] = cum_rain / 350.0
        X_temporal_seq[idx, :, 2] = api_running / 150.0

    return X_spatial_patches, X_temporal_seq, X_tabular.astype(np.float32)

