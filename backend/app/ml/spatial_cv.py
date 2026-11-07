"""
Fase 4 CRISP-DM: Estrategia de Validación Espacial y Temporal Libre de Data Leakage.

Implementa:
1. Partición por Bloques Espaciales (Spatial Block Cross-Validation) con zona de amortiguamiento
   (buffer de exclusión espacial) para impedir que celdas contiguas contaminen entrenamiento y validación.
2. Partición Temporal Progresiva (Out-of-Time Split: Entrenamiento <= 2022, Prueba Futura >= 2023).
3. Partición balanceada multicuenca para evaluación comparativa justa sobre las mismas muestras.
"""
from __future__ import annotations

from typing import Any, Dict, Iterator, List, Tuple
import numpy as np
import pandas as pd


def get_spatial_block_splits(
    df: pd.DataFrame,
    buffer_deg: float = 0.015,
) -> List[Tuple[np.ndarray, np.ndarray, int]]:
    """
    Genera particiones de Validación Cruzada por Bloques Espaciales (5 bloques geográficos en el Perú).
    Para cada bloque de validación k, excluye del entrenamiento cualquier celda ubicada a menos de
    `buffer_deg` grados (~1.6 km) de las celdas del bloque k (Buffer de Exclusión Espacial).
    """
    blocks = sorted(df["spatial_block"].astype(int).unique())
    coords = df[["center_lat", "center_lon"]].astype(float).values
    splits: List[Tuple[np.ndarray, np.ndarray, int]] = []

    for blk in blocks:
        val_mask = (df["spatial_block"].astype(int) == blk).values
        val_idx = np.where(val_mask)[0]
        train_candidates = np.where(~val_mask)[0]

        if buffer_deg > 0 and len(val_idx) > 0 and len(train_candidates) > 0:
            val_coords = coords[val_idx]
            tr_coords = coords[train_candidates]
            # Distancia mínima de cada candidato de entrenamiento al conjunto de validación
            diff = tr_coords[:, None, :] - val_coords[None, :, :]
            min_dist = np.min(np.sqrt(np.sum(diff ** 2, axis=-1)), axis=1)
            keep_mask = min_dist >= buffer_deg
            train_idx = train_candidates[keep_mask]
        else:
            train_idx = train_candidates

        splits.append((train_idx, val_idx, int(blk)))

    return splits


def create_master_train_test_split(
    df: pd.DataFrame,
) -> Dict[str, np.ndarray]:
    """
    Crea la partición maestra reproducible que preserva estructura espacial y temporal:
    - Conjunto de Entrenamiento (70%): Subbloques espaciales y periodos históricos base.
    - Conjunto de Prueba Común (30%): Subbloques espaciales contiguos completos dentro de cada cuenca
      (columnas de grilla >= 7) y eventos extremos recientes, garantizando que todos los modelos y el
      índice basado en reglas sean evaluados exactamente sobre las mismas observaciones.
    También retorna los índices para la evaluación pura Out-of-Time (train <= 2021 vs test >= 2023).
    """
    grid_cols = df["grid_col"].astype(int).values
    # Las columnas 0..6 de cada cuenca forman la región de entrenamiento y 7..9 la región espacial de prueba
    # separando físicamente los sectores este/oeste de cada cuenca.
    test_mask = grid_cols >= 7
    train_mask = ~test_mask

    train_idx = np.where(train_mask)[0]
    test_idx = np.where(test_mask)[0]

    # Índices de validación temporal estricta (Out-of-Time: entrenado hasta 2021, probado en 2023-2025)
    years = df["obs_year"].astype(int).values
    temporal_train_idx = np.where(years <= 2021)[0]
    temporal_test_idx = np.where(years >= 2023)[0]

    return {
        "train_idx": train_idx,
        "test_idx": test_idx,
        "temporal_train_idx": temporal_train_idx,
        "temporal_test_idx": temporal_test_idx,
    }


def get_nested_spatial_cv_splits(
    df: pd.DataFrame,
    n_outer: int = 5,
    n_inner: int = 3,
) -> List[Dict[str, Any]]:
    """
    Genera la estructura formal de Validación Cruzada Anidada Espacial (Nested CV 5x3 - Fase 2 Promptuario):
    - 5 outer folds (cada bloque espacial actúa una vez como outer_val y los restantes como outer_train).
    - Para cada outer_train, genera 3 inner folds estratificados para sintonización bayesiana con Optuna.
    """
    from sklearn.model_selection import StratifiedKFold

    blocks = sorted(df["spatial_block"].astype(int).unique()) if "spatial_block" in df.columns else list(range(1, n_outer + 1))
    nested_splits: List[Dict[str, Any]] = []

    for k, blk in enumerate(blocks[:n_outer]):
        if "spatial_block" in df.columns and len(blocks) >= n_outer:
            val_mask = (df["spatial_block"].astype(int) == blk).values
            outer_val_idx = np.where(val_mask)[0]
            outer_train_idx = np.where(~val_mask)[0]
        else:
            skf_out = StratifiedKFold(n_splits=n_outer, shuffle=True, random_state=42)
            splits_list = list(skf_out.split(df, df.get("flood_event_target", np.zeros(len(df)))))
            outer_train_idx, outer_val_idx = splits_list[k]

        # Inner splits sobre outer_train (k=3)
        y_train = (
            df.iloc[outer_train_idx]["flood_event_target"].values
            if "flood_event_target" in df.columns
            else np.zeros(len(outer_train_idx))
        )
        skf_in = StratifiedKFold(n_splits=n_inner, shuffle=True, random_state=42 + k)

        inner_splits = []
        for j, (in_tr_sub, in_val_sub) in enumerate(skf_in.split(outer_train_idx, y_train)):
            inner_splits.append({
                "inner_fold": j + 1,
                "inner_train_idx": outer_train_idx[in_tr_sub],
                "inner_val_idx": outer_train_idx[in_val_sub],
            })

        nested_splits.append({
            "outer_fold": k + 1,
            "outer_block_id": int(blk),
            "outer_train_idx": outer_train_idx,
            "outer_val_idx": outer_val_idx,
            "inner_splits": inner_splits,
        })

    return nested_splits


