"""
Fase 3 y 4 CRISP-DM / Protocolo Científico SIPGI-IA (Secciones 4 y 6):
Estrategia de Partición 70/15/15 y Validación Cruzada Espaciotemporal Libre de Data Leakage.

Implementa:
1. Particiones Maestras 70/15/15:
   - E1 (`CHRONOLOGICAL_ATOMIC`): Bloques cronológicos atómicos por campaña/fecha con embargo hidrológico
     de 15 días (`embargo_days=15`) para proteger la ventana antecedente API_15 y LSTM.
   - E2-A (`GEOGRAPHIC_WHOLE_BASIN`): Retención de cuencas completas (70% train / 10% val / 20% test).
   - E2-B (`GEOGRAPHIC_CONTIGUOUS_BUFFER`): Sub-bloques espaciales contiguos con buffer métrico Haversine (>= 2.9 km / 5.5 km).
2. Generadores de Validación Cruzada Interna (restringidos estrictamente a D_train):
   - `get_purged_spatial_block_cv`: Spatial Block Group CV (K=5) con buffer geodésico en km y coherencia automática de bloques.
   - `get_purged_rolling_origin_cv`: Rolling-Origin (Expanding Window y Sliding Window) agrupado por fecha con embargo de 15 días.
   - `get_leave_one_group_out_cv`: Leave-One-Basin-Out (LOBO) y Leave-One-Watershed-Out (LOWO).
3. Retrocompatibilidad total con `get_spatial_block_splits`, `create_master_train_test_split` y `get_nested_spatial_cv_splits`
   (corrigiendo Vector L2 en el bucle interno de Nested CV).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans


EARTH_RADIUS_KM = 6371.0088


def compute_haversine_min_dist_km(coords_train: np.ndarray, coords_eval: np.ndarray) -> np.ndarray:
    """
    Calcula para cada punto en `coords_train` (N, 2: lat, lon) su distancia geodésica mínima
    en kilómetros hacia cualquier punto de `coords_eval` (M, 2: lat, lon).
    """
    if len(coords_train) == 0 or len(coords_eval) == 0:
        return np.full(len(coords_train), np.inf, dtype=float)

    lat1 = np.radians(coords_train[:, 0])[:, None]
    lon1 = np.radians(coords_train[:, 1])[:, None]
    lat2 = np.radians(coords_eval[:, 0])[None, :]
    lon2 = np.radians(coords_eval[:, 1])[None, :]

    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * (np.sin(dlon / 2.0) ** 2)
    c = 2.0 * np.arcsin(np.clip(np.sqrt(a), 0.0, 1.0))
    dist_km = EARTH_RADIUS_KM * c
    return np.min(dist_km, axis=1)


def ensure_coherent_spatial_blocks(df: pd.DataFrame, n_blocks: int = 5, seed: int = 42) -> np.ndarray:
    """
    Verifica si la columna `spatial_block` es geográficamente disjunta por cuenca.
    Si una misma cuenca tiene múltiples bloques mezclados aleatoriamente (como ocurre en `BENCHMARK_2000`),
    reconstruye automáticamente `n_blocks` clústeres geoespaciales contiguos vía KMeans sobre coordenadas.
    """
    if "spatial_block" in df.columns and "basin_code" in df.columns:
        blocks_per_basin = df.groupby("basin_code")["spatial_block"].nunique()
        if int(blocks_per_basin.max()) == 1 and df["spatial_block"].nunique() >= 2:
            return df["spatial_block"].astype(int).values

    if {"center_lat", "center_lon"}.issubset(df.columns) and len(df) >= n_blocks * 5:
        coords = df[["center_lat", "center_lon"]].astype(float).values
        km = KMeans(n_clusters=n_blocks, random_state=seed, n_init=10)
        labels = km.fit_predict(coords) + 1
        return labels.astype(int)

    if "spatial_block" in df.columns:
        return df["spatial_block"].astype(int).values
    return (np.arange(len(df)) % n_blocks) + 1


def create_protocol_70_15_15_split(
    df: pd.DataFrame,
    mode: str = "CHRONOLOGICAL_ATOMIC",
    embargo_days: int = 15,
    spatial_buffer_km: float = 2.9,
    val_basins: Optional[List[str]] = None,
    test_basins: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Implementa el Protocolo Oficial de Partición 70/15/15 (Entregable 3):
    - `CHRONOLOGICAL_ATOMIC` (Experimento Principal E1):
      * Si el dataset tiene campañas discretas (ej. `SEED_800` con 6 campañas separadas > 300 días),
        agrupa atómicamente por `obs_date` sin partir tormentas (4 campañas train = 67.5%, 1 val = 16.25%, 1 test = 16.25%).
      * Si el dataset tiene fechas diarias continuas (ej. `BENCHMARK_2000`), aplica corte cronológico
        con purga de embargo hidrológico `embargo_days` (15 días) tras train y tras val.
    - `GEOGRAPHIC_WHOLE_BASIN` (Experimento Geográfico E2-A):
      Retiene cuencas completas fuera de entrenamiento (por defecto `UH-MOCHE` en val y `UH-PIURA` + `UH-RAMIS` en test).
    - `GEOGRAPHIC_CONTIGUOUS_BUFFER` (Experimento Local E2-B):
      Divide columnas/sectores espaciales contiguos aplicando zona de exclusión métrica Haversine `spatial_buffer_km`.
    """
    n_total = len(df)
    mode_norm = mode.upper().strip()

    if mode_norm == "GEOGRAPHIC_WHOLE_BASIN" and "basin_code" in df.columns:
        basins_all = sorted(df["basin_code"].astype(str).unique().tolist())
        if len(basins_all) >= 5:
            default_test = [b for b in ("UH-PIURA", "UH-RAMIS") if b in basins_all] or [basins_all[-1]]
            rem = [b for b in basins_all if b not in (test_basins or default_test)]
            default_val = [b for b in ("UH-MOCHE", "UH-LA-LECHE") if b in rem][:1] or [rem[-1]]
            v_basins = val_basins or default_val
            t_basins = test_basins or default_test

            b_arr = df["basin_code"].astype(str).values
            val_mask = np.isin(b_arr, v_basins)
            test_mask = np.isin(b_arr, t_basins)
            train_mask = ~(val_mask | test_mask)

            train_idx = np.where(train_mask)[0]
            val_idx = np.where(val_mask)[0]
            test_idx = np.where(test_mask)[0]
            purged_idx = np.array([], dtype=int)
            notes = (
                f"Retención de cuencas completas disjuntas: Train={len(basins_all)-len(v_basins)-len(t_basins)} cuencas, "
                f"Val={v_basins}, Test={t_basins}."
            )
        else:
            mode_norm = "GEOGRAPHIC_CONTIGUOUS_BUFFER"

    if mode_norm == "GEOGRAPHIC_CONTIGUOUS_BUFFER":
        if "grid_col" in df.columns and df["grid_col"].nunique() >= 8:
            gcols = df["grid_col"].astype(float).values
            q70 = np.quantile(gcols, 0.70)
            q85 = np.quantile(gcols, 0.85)
            raw_tr = np.where(gcols < q70)[0]
            raw_va = np.where((gcols >= q70) & (gcols < q85))[0]
            raw_te = np.where(gcols >= q85)[0]
        else:
            lons = df["center_lon"].astype(float).values
            q70, q85 = np.quantile(lons, [0.70, 0.85])
            raw_tr = np.where(lons < q70)[0]
            raw_va = np.where((lons >= q70) & (lons < q85))[0]
            raw_te = np.where(lons >= q85)[0]

        coords = df[["center_lat", "center_lon"]].astype(float).values
        eval_union = np.concatenate([raw_va, raw_te])
        d_tr = compute_haversine_min_dist_km(coords[raw_tr], coords[eval_union])
        train_idx = raw_tr[d_tr >= spatial_buffer_km]

        d_va = compute_haversine_min_dist_km(coords[raw_va], coords[raw_te])
        val_idx = raw_va[d_va >= spatial_buffer_km]
        test_idx = raw_te
        kept = set(train_idx.tolist()) | set(val_idx.tolist()) | set(test_idx.tolist())
        purged_idx = np.array([i for i in range(n_total) if i not in kept], dtype=int)
        notes = f"Sub-bloques contiguos con buffer métrico Haversine de {spatial_buffer_km:.2f} km ({len(purged_idx)} celdas purgadas en frontera)."

    elif mode_norm != "GEOGRAPHIC_WHOLE_BASIN":
        # Modo Principal E1: CHRONOLOGICAL_ATOMIC / PURGED_CHRONOLOGICAL
        dts = pd.to_datetime(df["obs_date"]) if "obs_date" in df.columns else pd.Series(pd.date_range("2020-01-01", periods=n_total))
        unique_dts = np.sort(dts.unique())

        if len(unique_dts) <= 12:
            # Campañas discretas (ej. SEED_800 con 6 campañas): agrupamiento atómico indivisible
            cum_counts = np.array([int((dts <= d).sum()) for d in unique_dts])
            # Elegir campaña de corte más cercana al 70% dejando al menos 2 campañas para Val y Test
            max_tr_pos = max(0, len(unique_dts) - 3)
            tr_pos = int(np.argmin(np.abs(cum_counts[: max_tr_pos + 1] / n_total - 0.70)))
            rem_dts = unique_dts[tr_pos + 1 :]
            mid_rem = max(1, len(rem_dts) // 2)
            t_cut1 = unique_dts[tr_pos]
            t_cut2 = rem_dts[mid_rem - 1]

            train_idx = np.where((dts <= t_cut1).values)[0]
            val_idx = np.where(((dts > t_cut1) & (dts <= t_cut2)).values)[0]
            test_idx = np.where((dts > t_cut2).values)[0]
            purged_idx = np.array([], dtype=int)
            gap1_d = int((pd.Timestamp(dts.iloc[val_idx].min()) - pd.Timestamp(dts.iloc[train_idx].max())).days)
            gap2_d = int((pd.Timestamp(dts.iloc[test_idx].min()) - pd.Timestamp(dts.iloc[val_idx].max())).days)
            notes = (
                f"Partición cronológica atómica por campaña sin partir eventos: "
                f"brecha Train->Val = {gap1_d} días, brecha Val->Test = {gap2_d} días (>= {embargo_days} d)."
            )
        else:
            # Fechas continuas: corte cronológico con purga explícita de `embargo_days`
            t_cut1 = dts.quantile(0.68)
            t_cut2 = dts.quantile(0.84)
            emb_delta = pd.Timedelta(days=int(embargo_days))
            tr_mask = (dts <= t_cut1).values
            va_mask = ((dts > t_cut1 + emb_delta) & (dts <= t_cut2)).values
            te_mask = (dts > t_cut2 + emb_delta).values

            train_idx = np.where(tr_mask)[0]
            val_idx = np.where(va_mask)[0]
            test_idx = np.where(te_mask)[0]
            purged_idx = np.where(~(tr_mask | va_mask | te_mask))[0]
            notes = (
                f"Partición cronológica continua con purga de embargo hidrológico de {embargo_days} días "
                f"({len(purged_idx)} registros purgados en fronteras temporales)."
            )

    y_col = df["flood_event_target"].astype(int).values if "flood_event_target" in df.columns else np.zeros(n_total, dtype=int)
    return {
        "mode": mode_norm,
        "train_idx": train_idx,
        "val_idx": val_idx,
        "test_idx": test_idx,
        "purged_idx": purged_idx,
        "summary": {
            "mode": mode_norm,
            "total_rows": n_total,
            "train_count": int(len(train_idx)),
            "val_count": int(len(val_idx)),
            "test_count": int(len(test_idx)),
            "purged_count": int(len(purged_idx)),
            "train_pct": round(100.0 * len(train_idx) / max(1, n_total), 2),
            "val_pct": round(100.0 * len(val_idx) / max(1, n_total), 2),
            "test_pct": round(100.0 * len(test_idx) / max(1, n_total), 2),
            "train_pos_rate": round(float(np.mean(y_col[train_idx])), 4) if len(train_idx) else 0.0,
            "val_pos_rate": round(float(np.mean(y_col[val_idx])), 4) if len(val_idx) else 0.0,
            "test_pos_rate": round(float(np.mean(y_col[test_idx])), 4) if len(test_idx) else 0.0,
            "train_dates": (
                f"{df.iloc[train_idx]['obs_date'].min()} .. {df.iloc[train_idx]['obs_date'].max()}"
                if "obs_date" in df.columns and len(train_idx)
                else "N/A"
            ),
            "val_dates": (
                f"{df.iloc[val_idx]['obs_date'].min()} .. {df.iloc[val_idx]['obs_date'].max()}"
                if "obs_date" in df.columns and len(val_idx)
                else "N/A"
            ),
            "test_dates": (
                f"{df.iloc[test_idx]['obs_date'].min()} .. {df.iloc[test_idx]['obs_date'].max()}"
                if "obs_date" in df.columns and len(test_idx)
                else "N/A"
            ),
            "embargo_days": int(embargo_days),
            "spatial_buffer_km": round(float(spatial_buffer_km), 2),
            "notes": notes,
        },
    }


def get_purged_spatial_block_cv(
    df_train: pd.DataFrame,
    k_folds: int = 5,
    buffer_km: float = 2.9,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """
    Genera pliegues internos de Validación Cruzada por Bloques Espaciales Purgados
    EXCLUSIVAMENTE dentro de `df_train` (posiciones relativas 0 .. len(df_train)-1),
    aplicando distancia geodésica Haversine `buffer_km` y garantizando bloques espacialmente coherentes.
    """
    coherent_blocks = ensure_coherent_spatial_blocks(df_train, n_blocks=k_folds, seed=seed)
    unique_blocks = sorted(np.unique(coherent_blocks).tolist())
    coords = (
        df_train[["center_lat", "center_lon"]].astype(float).values
        if {"center_lat", "center_lon"}.issubset(df_train.columns)
        else None
    )

    folds: List[Dict[str, Any]] = []
    for fold_num, blk in enumerate(unique_blocks, start=1):
        val_mask = coherent_blocks == blk
        val_pos = np.where(val_mask)[0]
        cand_tr = np.where(~val_mask)[0]

        if coords is not None and buffer_km > 0 and len(val_pos) > 0 and len(cand_tr) > 0:
            min_d = compute_haversine_min_dist_km(coords[cand_tr], coords[val_pos])
            tr_pos = cand_tr[min_d >= buffer_km]
            purged_count = int(len(cand_tr) - len(tr_pos))
        else:
            tr_pos = cand_tr
            purged_count = 0

        if len(tr_pos) >= 15 and len(val_pos) >= 5:
            folds.append(
                {
                    "fold": fold_num,
                    "block_id": int(blk),
                    "train_pos": tr_pos,
                    "val_pos": val_pos,
                    "purged_buffer_cells": purged_count,
                }
            )
    return folds


def get_purged_rolling_origin_cv(
    df_train: pd.DataFrame,
    window_type: str = "EXPANDING",
    n_splits: int = 3,
    embargo_days: int = 15,
    sliding_campaigns: int = 2,
) -> List[Dict[str, Any]]:
    """
    Genera pliegues temporales Rolling-Origin (Expanding Window o Sliding Window) agrupados por fecha/campaña
    dentro de `df_train` con embargo temporal `embargo_days`.
    """
    if "obs_date" not in df_train.columns:
        return []

    dts = pd.to_datetime(df_train["obs_date"])
    unique_dts = np.sort(dts.unique())
    w_mode = window_type.upper().strip()
    folds: List[Dict[str, Any]] = []

    if len(unique_dts) <= 12 and len(unique_dts) >= 2:
        # Por campaña discreta
        start_k = 1 if w_mode == "EXPANDING" else min(sliding_campaigns, len(unique_dts) - 1)
        for idx_k in range(start_k, len(unique_dts)):
            val_dt = unique_dts[idx_k]
            if w_mode == "SLIDING":
                low_idx = max(0, idx_k - sliding_campaigns)
                tr_dts = unique_dts[low_idx:idx_k]
            else:
                tr_dts = unique_dts[:idx_k]

            tr_pos = np.where(dts.isin(tr_dts).values)[0]
            val_pos = np.where((dts == val_dt).values)[0]
            if len(tr_pos) >= 20 and len(val_pos) >= 10:
                folds.append(
                    {
                        "fold": len(folds) + 1,
                        "window_type": w_mode,
                        "train_pos": tr_pos,
                        "val_pos": val_pos,
                        "origin_date": str(pd.Timestamp(tr_dts[-1]).date()),
                        "eval_date": str(pd.Timestamp(val_dt).date()),
                    }
                )
    elif len(unique_dts) > 12:
        # Bloques cuantílicos por fechas continuas con embargo
        quantiles = np.linspace(0.35, 0.90, n_splits + 1)
        emb = pd.Timedelta(days=int(embargo_days))
        span_days = max(30, int((dts.max() - dts.min()).days * 0.45))
        for k in range(n_splits):
            t_orig = dts.quantile(quantiles[k])
            t_next = dts.quantile(quantiles[k + 1]) if k + 1 < len(quantiles) else dts.max()
            if w_mode == "SLIDING":
                t_low = t_orig - pd.Timedelta(days=span_days)
                tr_pos = np.where(((dts >= t_low) & (dts <= t_orig)).values)[0]
            else:
                tr_pos = np.where((dts <= t_orig).values)[0]
            val_pos = np.where(((dts > t_orig + emb) & (dts <= t_next + emb)).values)[0]
            if len(tr_pos) >= 25 and len(val_pos) >= 10:
                folds.append(
                    {
                        "fold": len(folds) + 1,
                        "window_type": w_mode,
                        "train_pos": tr_pos,
                        "val_pos": val_pos,
                        "origin_date": str(pd.Timestamp(t_orig).date()),
                        "eval_date": str(pd.Timestamp(t_next).date()),
                    }
                )
    return folds


def get_leave_one_group_out_cv(
    df_subset: pd.DataFrame,
    group_col: str = "basin_code",
) -> List[Dict[str, Any]]:
    """
    Implementa Leave-One-Basin-Out (LOBO, `group_col='basin_code'`) y
    Leave-One-Watershed-Out (LOWO, `group_col='watershed_region'`).
    """
    if group_col not in df_subset.columns:
        return []
    groups = sorted(df_subset[group_col].astype(str).unique().tolist())
    g_arr = df_subset[group_col].astype(str).values
    folds: List[Dict[str, Any]] = []
    for idx, g_val in enumerate(groups, start=1):
        val_pos = np.where(g_arr == g_val)[0]
        tr_pos = np.where(g_arr != g_val)[0]
        if len(tr_pos) >= 20 and len(val_pos) >= 5:
            folds.append(
                {
                    "fold": idx,
                    "held_out_group": g_val,
                    "group_column": group_col,
                    "train_pos": tr_pos,
                    "val_pos": val_pos,
                }
            )
    return folds


# ==============================================================================
# FUNCIONES DE RETROCOMPATIBILIDAD (CON CORRECCIÓN DE FUGA EN NESTED CV)
# ==============================================================================

def get_spatial_block_splits(
    df: pd.DataFrame,
    buffer_deg: float = 0.015,
) -> List[Tuple[np.ndarray, np.ndarray, int]]:
    """
    Genera particiones de Validación Cruzada por Bloques Espaciales (5 bloques geográficos en el Perú)
    aplicando exclusión espacial alrededor del bloque evaluado.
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
    Partición maestra clásica 70/30 contigua + índices Out-of-Time preservada por retrocompatibilidad
    con la suite de pruebas de las Fases 1 a 9.
    """
    grid_cols = df["grid_col"].astype(int).values
    test_mask = grid_cols >= 7
    train_mask = ~test_mask

    train_idx = np.where(train_mask)[0]
    test_idx = np.where(test_mask)[0]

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
    buffer_km: float = 2.9,
) -> List[Dict[str, Any]]:
    """
    Estructura formal de Validación Cruzada Anidada Espacial (Nested CV 5x3) CORREGIDA (sin fuga L2):
    - 5 outer folds basados en bloques espaciales coherentes con buffer Haversine `buffer_km`.
    - 3 inner folds basados en sub-bloques espaciales/cuencas dentro de `outer_train` (nunca aleatorio puro).
    """
    coherent_outer = ensure_coherent_spatial_blocks(df, n_blocks=n_outer, seed=42)
    blocks = sorted(np.unique(coherent_outer).tolist())[:n_outer]
    coords = (
        df[["center_lat", "center_lon"]].astype(float).values
        if {"center_lat", "center_lon"}.issubset(df.columns)
        else None
    )

    nested_splits: List[Dict[str, Any]] = []
    for k, blk in enumerate(blocks):
        val_mask = coherent_outer == blk
        outer_val_idx = np.where(val_mask)[0]
        cand_outer_tr = np.where(~val_mask)[0]

        if coords is not None and buffer_km > 0 and len(outer_val_idx) > 0 and len(cand_outer_tr) > 0:
            min_d = compute_haversine_min_dist_km(coords[cand_outer_tr], coords[outer_val_idx])
            outer_train_idx = cand_outer_tr[min_d >= buffer_km]
        else:
            outer_train_idx = cand_outer_tr

        df_outer_tr = df.iloc[outer_train_idx]
        inner_blocks = ensure_coherent_spatial_blocks(df_outer_tr, n_blocks=n_inner, seed=42 + k)
        uniq_in = sorted(np.unique(inner_blocks).tolist())[:n_inner]

        inner_splits = []
        for j, in_blk in enumerate(uniq_in):
            in_val_sub = np.where(inner_blocks == in_blk)[0]
            cand_in_tr = np.where(inner_blocks != in_blk)[0]
            if coords is not None and buffer_km > 0 and len(in_val_sub) > 0 and len(cand_in_tr) > 0:
                tr_coords = coords[outer_train_idx[cand_in_tr]]
                va_coords = coords[outer_train_idx[in_val_sub]]
                d_in = compute_haversine_min_dist_km(tr_coords, va_coords)
                in_tr_sub = cand_in_tr[d_in >= buffer_km]
            else:
                in_tr_sub = cand_in_tr

            inner_splits.append(
                {
                    "inner_fold": j + 1,
                    "inner_train_idx": outer_train_idx[in_tr_sub],
                    "inner_val_idx": outer_train_idx[in_val_sub],
                }
            )

        nested_splits.append(
            {
                "outer_fold": k + 1,
                "outer_block_id": int(blk),
                "outer_train_idx": outer_train_idx,
                "outer_val_idx": outer_val_idx,
                "inner_splits": inner_splits,
            }
        )

    return nested_splits
