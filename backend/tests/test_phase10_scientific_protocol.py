"""
Pruebas Automatizadas del Protocolo Científico 70 / 15 / 15 (Fase 5 — Entregable 10):
Verifica:
1. Ausencia total de solapamiento y fuga entre D_train (70%), D_val (15%) y D_test (15%) en modos E1 y E2.
2. Correcta detección automática del efecto techo y VIF singular en `BENCHMARK_2000` vs `SEED_800`.
3. Funcionamiento real de Optuna sobre `HYBRID_RF_XGB` (corregido) y `HYBRID_CNN_LSTM` con persistencia SQLite.
4. Ejecución de extremo a extremo de `run_scientific_protocol_70_15_15` con los 6 modelos, Early Stopping,
   calibración Platt, selección de campeón en D_val, pruebas de Diebold-Mariano, Friedman, Wilcoxon,
   corrección de Holm-Bonferroni, guardado de checkpoints y caché de deduplicación.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from app.adapters.seed_generator import load_or_create_seed_dataset
from app.ml.protocol_runner import run_scientific_protocol_70_15_15
from app.ml.reproducibility import OPTUNA_SQLITE_PATH, audit_dataset_viability_and_bias
from app.ml.spatial_cv import (
    create_protocol_70_15_15_split,
    get_leave_one_group_out_cv,
    get_purged_rolling_origin_cv,
    get_purged_spatial_block_cv,
)
from app.services.optuna_service import run_optuna_tuning


def _get_seed_df() -> pd.DataFrame:
    return pd.DataFrame(load_or_create_seed_dataset()["cells"])


def test_viability_audit_detects_ceiling_bias_vs_seed():
    df_seed = _get_seed_df()
    rep_seed = audit_dataset_viability_and_bias(df_seed)
    assert rep_seed["ceiling_bias_detected"] is False
    assert rep_seed["has_native_15d_precip_series"] is True
    assert rep_seed["sample_viability"]["hybrid_rf_xgb_viable"] is True

    bench_path = Path("data/dataset_2000_datos.csv")
    if bench_path.exists():
        df_bench = pd.read_csv(bench_path)
        rep_bench = audit_dataset_viability_and_bias(df_bench)
        assert rep_bench["ceiling_bias_detected"] is True
        assert rep_bench["max_vif"] > 1000.0


def test_protocol_70_15_15_splits_zero_overlap_and_internal_cv():
    df = _get_seed_df()

    # E1: Cronológico atómico por campaña
    s_chrono = create_protocol_70_15_15_split(df, mode="CHRONOLOGICAL_ATOMIC")
    tr, va, te = set(s_chrono["train_idx"]), set(s_chrono["val_idx"]), set(s_chrono["test_idx"])
    assert len(tr & va) == 0 and len(tr & te) == 0 and len(va & te) == 0
    assert len(tr) == 540 and len(va) == 130 and len(te) == 130
    assert df.iloc[list(tr)]["obs_date"].max() < df.iloc[list(va)]["obs_date"].min()
    assert df.iloc[list(va)]["obs_date"].max() < df.iloc[list(te)]["obs_date"].min()

    # E2-A: Cuencas completas disjuntas
    s_geo = create_protocol_70_15_15_split(df, mode="GEOGRAPHIC_WHOLE_BASIN")
    tr_b = set(df.iloc[s_geo["train_idx"]]["basin_code"].unique())
    va_b = set(df.iloc[s_geo["val_idx"]]["basin_code"].unique())
    te_b = set(df.iloc[s_geo["test_idx"]]["basin_code"].unique())
    assert len(tr_b & va_b) == 0 and len(tr_b & te_b) == 0 and len(va_b & te_b) == 0

    # Validación cruzada interna restringida a D_train
    df_train = df.iloc[s_chrono["train_idx"]].reset_index(drop=True)
    sp_folds = get_purged_spatial_block_cv(df_train, k_folds=5, buffer_km=2.9)
    ro_folds = get_purged_rolling_origin_cv(df_train, window_type="EXPANDING")
    lobo_folds = get_leave_one_group_out_cv(df_train, group_col="basin_code")
    assert len(sp_folds) == 5
    assert len(ro_folds) == 3
    assert len(lobo_folds) == 10


def test_optuna_hybrid_rf_xgb_and_cnn_lstm_sqlite_persistence():
    df = _get_seed_df()
    study_hyb, sum_hyb = run_optuna_tuning(
        model_key="HYBRID_RF_XGB",
        target_metric="PR-AUC",
        n_trials=2,
        seed=42,
        df_input=df,
        persist_sqlite=True,
    )
    assert sum_hyb["best_score"] > 0.70  # Verifica que ya no falle silenciosamente a 0.50
    assert OPTUNA_SQLITE_PATH.exists()

    study_dl, sum_dl = run_optuna_tuning(
        model_key="HYBRID_CNN_LSTM",
        target_metric="PR-AUC",
        n_trials=2,
        seed=42,
        df_input=df,
        persist_sqlite=True,
    )
    assert sum_dl["best_score"] > 0.70


def test_end_to_end_scientific_protocol_70_15_15_and_dedup():
    df = _get_seed_df()
    manifest = run_scientific_protocol_70_15_15(
        df_raw=df,
        selected_models=None,  # Los 6 modelos completos
        split_mode="CHRONOLOGICAL_ATOMIC",
        internal_cv_strategy="SPATIAL_BLOCK_CV",
        n_optuna_trials=2,
        cnn_max_epochs=18,
        n_bootstraps=100,
        persist_optuna_sqlite=True,
        force_retrain=True,
        seed=42,
    )

    assert manifest["loaded_from_dedup_cache"] is False
    assert len(manifest["models"]) == 6
    champ_key = manifest["champion_selection"]["champion_key"]
    assert champ_key != "RULE_BASELINE"
    assert manifest["champion_test_headline"]["roc_auc"] > 0.85

    # Verificar batería estadística Q1 completa
    stat_bat = manifest["statistical_hypothesis_battery_test"]
    assert len(stat_bat["models_vs_baseline_corrected"]) == 5
    for row in stat_bat["models_vs_baseline_corrected"]:
        assert "p_holm_bonferroni" in row
        assert "dm_brier_hln" in row

    # Verificar artefactos y checkpoints en disco
    art = manifest["artifacts"]
    assert Path(art["full_bundle_joblib"]).exists()
    assert Path(art["val_predictions_csv"]).exists()
    assert Path(art["test_predictions_csv"]).exists()
    assert "HYBRID_CNN_LSTM" in art["model_checkpoints"]

    # Segunda invocación idéntica debe servirse instantáneamente desde caché de deduplicación
    manifest_cached = run_scientific_protocol_70_15_15(
        df_raw=df,
        selected_models=None,
        split_mode="CHRONOLOGICAL_ATOMIC",
        internal_cv_strategy="SPATIAL_BLOCK_CV",
        n_optuna_trials=2,
        cnn_max_epochs=18,
        n_bootstraps=100,
        persist_optuna_sqlite=True,
        force_retrain=False,
        seed=42,
    )
    assert manifest_cached["loaded_from_dedup_cache"] is True
    assert manifest_cached["experiment_id"] == manifest["experiment_id"]
