"""
Fase 5 del Protocolo Científico SIPGI-IA (Entregable 10):
Motor Modular de Entrenamiento, Validación 70/15/15, Optimización con Optuna (RDBStorage + TPE + Pruners),
Condiciones de Parada, Poscalibración Probabilística, Evaluación Estadística Completa y Control Experimental.
"""
from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

import lightgbm as lgb
import numpy as np
import optuna
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss
from xgboost import XGBClassifier

from app.adapters.seed_generator import load_or_create_seed_dataset
from app.config import FEATURE_COLUMNS, settings
from app.ml.baseline_rules import RuleBasedSusceptibilityIndex
from app.ml.calibration_and_selection import (
    ProbabilityCalibratorWrapper,
    compute_calibration_diagnostics,
    compute_predictive_interval_summary,
    optimize_operational_threshold,
    select_champion_on_validation,
)
from app.ml.eda import compute_morans_i
from app.ml.explainability import (
    compute_hybrid_rf_xgb_shap,
    compute_marginal_shap_approximation,
    compute_shap_global_and_local_tree,
)
from app.ml.hybrid_cnn_lstm import HybridCNNLSTMClassifier
from app.ml.hybrid_rf_xgb import SpatialStackedRFXGBHybrid
from app.ml.orchestrator import MODEL_DOCUMENTATION_CATALOG
from app.ml.preprocessing import (
    GeospatialPreprocessor,
    build_spatiotemporal_tensors,
    compute_derived_hydrological_features,
)
from app.ml.reproducibility import (
    OPTUNA_SQLITE_PATH,
    ExperimentArtifactManager,
    audit_dataset_viability_and_bias,
    capture_hardware_and_env_fingerprint,
    compute_config_signature,
    compute_dataframe_sha256,
    fix_all_random_seeds,
)
from app.ml.spatial_cv import (
    create_protocol_70_15_15_split,
    ensure_coherent_spatial_blocks,
    get_leave_one_group_out_cv,
    get_purged_rolling_origin_cv,
    get_purged_spatial_block_cv,
)
from app.ml.statistical_tests import (
    apply_multiple_testing_correction,
    compute_bootstrap_confidence_intervals,
    compute_classification_metrics,
    delong_roc_test,
    diebold_mariano_test,
    friedman_omnibus_test,
    mcnemar_paired_test,
    wilcoxon_signed_rank_test,
)

optuna.logging.set_verbosity(optuna.logging.WARNING)


ALL_PROTOCOL_MODELS: List[str] = [
    "RULE_BASELINE",
    "RANDOM_FOREST",
    "XGBOOST",
    "LIGHTGBM",
    "HYBRID_RF_XGB",
    "HYBRID_CNN_LSTM",
]


# Separación explícita entre Valores Iniciales Propuestos (Semilla Trial #0) y Referencia Histórica Anexo A (Sección 13)
INITIAL_SEED_HYPERPARAMETERS: Dict[str, Dict[str, Any]] = {
    "RULE_BASELINE": {
        "threshold": 0.52,
        "consistency_ratio_cr": 0.034,
    },
    "RANDOM_FOREST": {
        "n_estimators": 200,
        "criterion": "gini",
        "max_depth": 10,
        "min_samples_split": 10,
        "min_samples_leaf": 5,
        "max_features": "sqrt",
    },
    "XGBOOST": {
        "learning_rate": 0.05,
        "max_depth": 4,
        "min_child_weight": 4.0,
        "gamma": 0.10,
        "subsample": 0.80,
        "colsample_bytree": 0.80,
        "reg_lambda": 1.50,
    },
    "LIGHTGBM": {
        "learning_rate": 0.05,
        "max_depth": 6,
        "num_leaves": 21,
        "min_child_samples": 15,
        "subsample": 0.80,
        "colsample_bytree": 0.75,
        "reg_lambda": 2.00,
    },
    "HYBRID_RF_XGB": {
        "meta_c": 1.0,
        "meta_penalty": "l2",
        "logit_scale": 5.0,
    },
    "HYBRID_CNN_LSTM": {
        "arch_profile": "COMPACT_REGULARIZED",
        "learning_rate": 0.0025,
        "weight_decay": 0.002,
        "dropout": 0.28,
        "batch_size": 32,
        "pos_weight_mult": 1.0,
    },
}


PAPER_ANNEX_A_REFERENCE: Dict[str, Dict[str, Any]] = {
    "RULE_BASELINE": {"threshold": 0.52, "consistency_ratio_cr": 0.034},
    "RANDOM_FOREST": {
        "n_estimators": 160,
        "max_depth": 12,
        "min_samples_split": 12,
        "min_samples_leaf": 6,
        "max_features": "sqrt",
    },
    "XGBOOST": {
        "n_estimators": 100,
        "max_depth": 4,
        "learning_rate": 0.0527,
        "subsample": 0.814,
        "colsample_bytree": 0.886,
        "reg_alpha": 0.029,
        "reg_lambda": 1.634,
    },
    "LIGHTGBM": {
        "n_estimators": 180,
        "num_leaves": 21,
        "max_depth": 6,
        "learning_rate": 0.1318,
        "min_child_samples": 12,
        "subsample": 0.734,
        "colsample_bytree": 0.750,
        "reg_lambda": 2.840,
    },
    "HYBRID_RF_XGB": {"meta_c": 1.2, "meta_penalty": "l2", "logit_scale": 5.0},
    "HYBRID_CNN_LSTM": {
        "arch_profile": "PAPER_ORIGINAL",
        "epochs": 42,
        "batch_size": 48,
        "learning_rate": 0.0045,
        "weight_decay": 0.001,
        "dropout": 0.22,
    },
}


class StudyPlateauCallback:
    """Detiene anticipadamente un estudio Optuna cuando J_Optuna entra en meseta durante `patience_trials`."""

    def __init__(self, patience_trials: int = 12, min_delta: float = 5e-4, min_completed: int = 8):
        self.patience_trials = patience_trials
        self.min_delta = min_delta
        self.min_completed = min_completed
        self._best_val: float = -float("inf")
        self._no_improve: int = 0

    def __call__(self, study: optuna.Study, trial: optuna.trial.FrozenTrial) -> None:
        if trial.state != optuna.trial.TrialState.COMPLETE or trial.value is None:
            return
        completed = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE]
        if len(completed) <= 1 or trial.value > self._best_val + self.min_delta:
            self._best_val = max(self._best_val, float(trial.value))
            self._no_improve = 0
        else:
            self._no_improve += 1
            if len(completed) >= self.min_completed and self._no_improve >= self.patience_trials:
                study.stop()


def _build_internal_cv_folds(
    df_train: pd.DataFrame,
    cv_strategy: str = "SPATIAL_BLOCK_CV",
    k_folds: int = 5,
    buffer_km: float = 2.9,
    embargo_days: int = 15,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    strat = cv_strategy.upper().strip()
    if strat == "ROLLING_ORIGIN_EXPANDING":
        folds = get_purged_rolling_origin_cv(df_train, window_type="EXPANDING", n_splits=3, embargo_days=embargo_days)
    elif strat == "ROLLING_ORIGIN_SLIDING":
        folds = get_purged_rolling_origin_cv(df_train, window_type="SLIDING", n_splits=2, embargo_days=embargo_days)
    elif strat in ("LOBO", "LEAVE_ONE_BASIN_OUT"):
        folds = get_leave_one_group_out_cv(df_train, group_col="basin_code")
    elif strat in ("LOWO", "LEAVE_ONE_WATERSHED_OUT"):
        folds = get_leave_one_group_out_cv(df_train, group_col="watershed_region")
    else:
        folds = get_purged_spatial_block_cv(df_train, k_folds=k_folds, buffer_km=buffer_km, seed=seed)

    if not folds:
        folds = get_purged_spatial_block_cv(df_train, k_folds=min(3, max(2, len(df_train) // 30)), buffer_km=0.0, seed=seed)
    return folds


def _prepare_precomputed_folds(
    df_train: pd.DataFrame,
    folds: List[Dict[str, Any]],
    include_tensors: bool = False,
) -> List[Dict[str, Any]]:
    """
    Precomputa para cada pliegue interno de D_train un `GeospatialPreprocessor` AISLADO
    y tensores espaciotemporales 5x5 AISLADOS (cero fuga entre inner_train e inner_val).
    """
    y_all = df_train["flood_event_target"].astype(int).values
    prepared: List[Dict[str, Any]] = []

    for f in folds:
        tr_p, va_p = f["train_pos"], f["val_pos"]
        y_tr, y_va = y_all[tr_p], y_all[va_p]
        if len(np.unique(y_tr)) < 2 or len(np.unique(y_va)) < 2:
            continue

        df_f_tr = df_train.iloc[tr_p]
        df_f_va = df_train.iloc[va_p]

        prep = GeospatialPreprocessor()
        X_f_tr = prep.fit_transform(df_f_tr)
        X_f_va = prep.transform(df_f_va)

        item: Dict[str, Any] = {
            "fold": f["fold"],
            "X_tr": X_f_tr,
            "y_tr": y_tr,
            "X_va": X_f_va,
            "y_va": y_va,
            "df_tr": df_f_tr,
            "df_va": df_f_va,
        }
        if include_tensors:
            sp_tr, tm_tr, tb_tr = build_spatiotemporal_tensors(df_f_tr, prep)
            sp_va, tm_va, tb_va = build_spatiotemporal_tensors(df_f_va, prep)
            item["tensors_tr"] = (sp_tr, tm_tr, tb_tr)
            item["tensors_va"] = (sp_va, tm_va, tb_va)
        prepared.append(item)

    return prepared


def compute_penalized_cv_objective(pr_aucs: List[float], briers: List[float]) -> float:
    """Índice bayesiano penalizado J_Optuna = mean(AUC-PR) - 0.25*mean(Brier) - 0.35*SD(AUC-PR)."""
    if not pr_aucs:
        return 0.0
    mean_pr = float(np.mean(pr_aucs))
    mean_br = float(np.mean(briers)) if briers else 0.25
    sd_pr = float(np.std(pr_aucs, ddof=0)) if len(pr_aucs) > 1 else 0.0
    return float(mean_pr - 0.25 * mean_br - 0.35 * sd_pr)


def tune_model_on_train_split(
    model_key: str,
    df_train: pd.DataFrame,
    cv_strategy: str = "SPATIAL_BLOCK_CV",
    k_folds: int = 5,
    buffer_km: float = 2.9,
    embargo_days: int = 15,
    n_trials: int = 12,
    max_cnn_epochs: int = 45,
    seed: int = 42,
    persist_sqlite: bool = True,
    resume_study: bool = False,
    rf_best_for_hybrid: Optional[Dict[str, Any]] = None,
    xgb_best_for_hybrid: Optional[Dict[str, Any]] = None,
    progress_callback: Optional[Callable[[str, int, int, float], None]] = None,
) -> Dict[str, Any]:
    """
    Ejecuta la optimización bayesiana con Optuna EXCLUSIVAMENTE sobre `df_train` (~70%),
    con persistencia SQLite RDBStorage, TPESampler multivariado y Pruner específico por familia.
    """
    if model_key == "RULE_BASELINE" or n_trials <= 0:
        return {
            "tuned": False,
            "best_params": dict(INITIAL_SEED_HYPERPARAMETERS.get(model_key, {})),
            "initial_seed_params": dict(INITIAL_SEED_HYPERPARAMETERS.get(model_key, {})),
            "best_objective_j": None,
            "trials_completed": 0,
            "trials_pruned": 0,
            "tuning_seconds": 0.0,
            "study_name": None,
            "sampler": "None",
            "pruner": "None",
            "trials_history": [],
        }

    t0 = time.perf_counter()
    train_sha8 = compute_dataframe_sha256(df_train, columns=FEATURE_COLUMNS)[:8]
    raw_folds = _build_internal_cv_folds(
        df_train, cv_strategy=cv_strategy, k_folds=k_folds, buffer_km=buffer_km, embargo_days=embargo_days, seed=seed
    )
    need_tensors = model_key == "HYBRID_CNN_LSTM"
    prep_folds = _prepare_precomputed_folds(df_train, raw_folds, include_tensors=need_tensors)

    # Caché de predicciones Spatial OOF de Nivel 1 para hacer ultrarrápida la sintonización de HYBRID_RF_XGB
    hybrid_oof_cache: List[Tuple[np.ndarray, np.ndarray, np.ndarray]] = []
    if model_key == "HYBRID_RF_XGB":
        for pf in prep_folds:
            blocks_f = ensure_coherent_spatial_blocks(pf["df_tr"], n_blocks=min(4, max(2, len(pf["df_tr"]) // 30)), seed=seed)
            coords_f = pf["df_tr"][["center_lat", "center_lon"]].astype(float).values
            proto_hyb = SpatialStackedRFXGBHybrid(
                rf_params=rf_best_for_hybrid,
                xgb_params=xgb_best_for_hybrid,
                buffer_km=buffer_km,
                random_state=seed,
            )
            oof_tr = proto_hyb.compute_spatial_oof_signals(
                pf["X_tr"], pf["y_tr"], spatial_blocks=blocks_f, coords_train=coords_f
            )
            # Ajustar Nivel 1 en pf["X_tr"] para inferir señales base en pf["X_va"]
            pos_c = max(1, int(np.sum(pf["y_tr"] == 1)))
            neg_c = max(1, int(np.sum(pf["y_tr"] == 0)))
            rf_full = proto_hyb._make_rf().fit(pf["X_tr"], pf["y_tr"])
            xgb_full = proto_hyb._make_xgb(scale_pos_weight=round(neg_c / pos_c, 3)).fit(pf["X_tr"], pf["y_tr"])
            va_p_rf, va_std_rf = proto_hyb._rf_proba_and_uncertainty(rf_full, pf["X_va"])
            va_p_xgb = xgb_full.predict_proba(pf["X_va"])[:, 1]
            hybrid_oof_cache.append((oof_tr, (va_p_rf, va_std_rf, va_p_xgb)))

    startup_n = min(max(3, n_trials // 3), 10)
    sampler = optuna.samplers.TPESampler(
        seed=seed,
        n_startup_trials=startup_n,
        multivariate=True,
        group=True,
    )

    if model_key == "HYBRID_CNN_LSTM":
        pruner: optuna.pruners.BasePruner = optuna.pruners.HyperbandPruner(
            min_resource=10, max_resource=max(20, max_cnn_epochs), reduction_factor=3
        )
        pruner_name = "HyperbandPruner"
    elif model_key == "HYBRID_RF_XGB":
        pruner = optuna.pruners.NopPruner()
        pruner_name = "NopPruner (Cached OOF)"
    else:
        pruner = optuna.pruners.MedianPruner(n_startup_trials=startup_n, n_warmup_steps=2)
        pruner_name = "MedianPruner"

    suffix = "resumable" if resume_study else uuid.uuid4().hex[:6]
    study_name = f"sipgi_{train_sha8}_{cv_strategy.lower()}_{model_key.lower()}_{suffix}"
    storage_url = f"sqlite:///{OPTUNA_SQLITE_PATH.as_posix()}" if persist_sqlite else None

    study = optuna.create_study(
        study_name=study_name,
        storage=storage_url,
        load_if_exists=bool(persist_sqlite and resume_study),
        direction="maximize",
        sampler=sampler,
        pruner=pruner,
    )
    study.set_user_attr("train_sha256_prefix", train_sha8)
    study.set_user_attr("model_key", model_key)
    study.set_user_attr("cv_strategy", cv_strategy)

    if len(study.trials) == 0 and model_key in INITIAL_SEED_HYPERPARAMETERS:
        study.enqueue_trial(dict(INITIAL_SEED_HYPERPARAMETERS[model_key]))

    def objective(trial: optuna.Trial) -> float:
        pr_scores: List[float] = []
        brier_scores: List[float] = []

        if model_key == "RANDOM_FOREST":
            p = {
                "n_estimators": trial.suggest_int("n_estimators", 120, 360, step=20),
                "criterion": trial.suggest_categorical("criterion", ["gini", "log_loss"]),
                "max_depth": trial.suggest_int("max_depth", 5, 14),
                "min_samples_split": trial.suggest_int("min_samples_split", 6, 24, step=2),
                "min_samples_leaf": trial.suggest_int("min_samples_leaf", 3, 12),
                "max_features": trial.suggest_categorical("max_features", ["sqrt", "log2", 0.5, 0.7]),
            }
            for step_idx, pf in enumerate(prep_folds, start=1):
                clf = RandomForestClassifier(
                    **p, max_samples=0.85, class_weight="balanced_subsample", random_state=seed, n_jobs=-1
                )
                clf.fit(pf["X_tr"], pf["y_tr"])
                probs = clf.predict_proba(pf["X_va"])[:, 1]
                pr_scores.append(float(average_precision_score(pf["y_va"], probs)))
                brier_scores.append(float(brier_score_loss(pf["y_va"], probs)))
                trial.report(compute_penalized_cv_objective(pr_scores, brier_scores), step=step_idx)
                if trial.should_prune():
                    raise optuna.TrialPruned()

        elif model_key == "XGBOOST":
            p = {
                "learning_rate": trial.suggest_float("learning_rate", 0.015, 0.15, log=True),
                "max_depth": trial.suggest_int("max_depth", 3, 7),
                "min_child_weight": trial.suggest_float("min_child_weight", 2.0, 12.0),
                "gamma": trial.suggest_float("gamma", 0.0, 2.0),
                "subsample": trial.suggest_float("subsample", 0.65, 0.95),
                "colsample_bytree": trial.suggest_float("colsample_bytree", 0.60, 0.95),
                "reg_lambda": trial.suggest_float("reg_lambda", 0.50, 10.0, log=True),
            }
            best_iters: List[int] = []
            for step_idx, pf in enumerate(prep_folds, start=1):
                spw = round(float(np.sum(pf["y_tr"] == 0)) / max(1.0, float(np.sum(pf["y_tr"] == 1))), 3)
                clf = XGBClassifier(
                    n_estimators=350,
                    **p,
                    reg_alpha=0.05,
                    scale_pos_weight=spw,
                    eval_metric="logloss",
                    early_stopping_rounds=25,
                    random_state=seed,
                    n_jobs=2,
                )
                clf.fit(pf["X_tr"], pf["y_tr"], eval_set=[(pf["X_va"], pf["y_va"])], verbose=False)
                best_iters.append(int(getattr(clf, "best_iteration", 120) or 120) + 1)
                probs = clf.predict_proba(pf["X_va"])[:, 1]
                pr_scores.append(float(average_precision_score(pf["y_va"], probs)))
                brier_scores.append(float(brier_score_loss(pf["y_va"], probs)))
                trial.report(compute_penalized_cv_objective(pr_scores, brier_scores), step=step_idx)
                if trial.should_prune():
                    raise optuna.TrialPruned()
            trial.set_user_attr("median_best_estimators", int(np.median(best_iters)) if best_iters else 140)

        elif model_key == "LIGHTGBM":
            d_max = trial.suggest_int("max_depth", 3, 8)
            upper_leaves = min(45, (2 ** d_max) - 1)
            p = {
                "learning_rate": trial.suggest_float("learning_rate", 0.02, 0.15, log=True),
                "max_depth": d_max,
                "num_leaves": trial.suggest_int("num_leaves", 7, max(7, upper_leaves)),
                "min_child_samples": trial.suggest_int("min_child_samples", 10, 35),
                "subsample": trial.suggest_float("subsample", 0.65, 0.95),
                "colsample_bytree": trial.suggest_float("colsample_bytree", 0.60, 0.95),
                "reg_lambda": trial.suggest_float("reg_lambda", 0.50, 10.0, log=True),
            }
            for step_idx, pf in enumerate(prep_folds, start=1):
                clf = LGBMClassifier(
                    n_estimators=350,
                    **p,
                    subsample_freq=1,
                    max_bin=127,
                    reg_alpha=0.10,
                    class_weight="balanced",
                    random_state=seed,
                    verbose=-1,
                    n_jobs=2,
                )
                clf.fit(
                    pf["X_tr"],
                    pf["y_tr"],
                    eval_set=[(pf["X_va"], pf["y_va"])],
                    eval_metric="binary_logloss",
                    callbacks=[lgb.early_stopping(25, verbose=False)],
                )
                probs = clf.predict_proba(pf["X_va"])[:, 1]
                pr_scores.append(float(average_precision_score(pf["y_va"], probs)))
                brier_scores.append(float(brier_score_loss(pf["y_va"], probs)))
                trial.report(compute_penalized_cv_objective(pr_scores, brier_scores), step=step_idx)
                if trial.should_prune():
                    raise optuna.TrialPruned()

        elif model_key == "HYBRID_RF_XGB":
            pen = trial.suggest_categorical("meta_penalty", ["l2", "elasticnet"])
            l1_r = trial.suggest_float("meta_l1_ratio", 0.10, 0.60) if pen == "elasticnet" else 0.25
            meta_c = trial.suggest_float("meta_c", 0.05, 5.0, log=True)
            l_scale = trial.suggest_float("logit_scale", 3.0, 8.0)

            for idx_f, pf in enumerate(prep_folds):
                oof_tr, (va_p_rf, va_std_rf, va_p_xgb) = hybrid_oof_cache[idx_f]
                hyb = SpatialStackedRFXGBHybrid(
                    rf_params=rf_best_for_hybrid,
                    xgb_params=xgb_best_for_hybrid,
                    meta_c=meta_c,
                    meta_penalty=pen,
                    meta_l1_ratio=l1_r,
                    logit_scale=l_scale,
                    random_state=seed,
                )
                meta_X_tr = hyb._build_meta_features(pf["X_tr"], oof_tr[0], oof_tr[1], oof_tr[2])
                meta_lr = hyb._make_meta_learner().fit(meta_X_tr, pf["y_tr"])
                meta_X_va = hyb._build_meta_features(pf["X_va"], va_p_rf, va_std_rf, va_p_xgb)
                probs = meta_lr.predict_proba(meta_X_va)[:, 1]
                pr_scores.append(float(average_precision_score(pf["y_va"], probs)))
                brier_scores.append(float(brier_score_loss(pf["y_va"], probs)))

        elif model_key == "HYBRID_CNN_LSTM":
            p = {
                "arch_profile": trial.suggest_categorical("arch_profile", ["COMPACT_REGULARIZED", "PAPER_ORIGINAL"]),
                "learning_rate": trial.suggest_float("learning_rate", 5e-4, 6e-3, log=True),
                "weight_decay": trial.suggest_float("weight_decay", 1e-4, 2e-2, log=True),
                "dropout": trial.suggest_float("dropout", 0.15, 0.45),
                "batch_size": trial.suggest_categorical("batch_size", [16, 32, 48, 64]),
                "pos_weight_mult": trial.suggest_float("pos_weight_mult", 0.60, 1.40),
            }
            # En el primer pliegue enganchamos HyperbandPruner época a época para descartar rápido tasas divergentes
            for idx_f, pf in enumerate(prep_folds[: min(3, len(prep_folds))]):
                sp_tr, tm_tr, tb_tr = pf["tensors_tr"]
                sp_va, tm_va, tb_va = pf["tensors_va"]

                def _ep_hook(ep: int, v_pr: float, v_loss: float) -> None:
                    if idx_f == 0 and ep in (10, 20, 30, 45):
                        trial.report(v_pr - 0.15 * min(1.0, v_loss), step=ep)
                        if trial.should_prune():
                            raise optuna.TrialPruned()

                net = HybridCNNLSTMClassifier(
                    epochs=max_cnn_epochs,
                    batch_size=int(p["batch_size"]),
                    learning_rate=float(p["learning_rate"]),
                    weight_decay=float(p["weight_decay"]),
                    dropout=float(p["dropout"]),
                    arch_profile=str(p["arch_profile"]),
                    pos_weight_mult=float(p["pos_weight_mult"]),
                    patience=10,
                    min_epochs=10,
                    seed=seed,
                )
                net.fit(
                    sp_tr,
                    tm_tr,
                    tb_tr,
                    pf["y_tr"],
                    val_data=(sp_va, tm_va, tb_va, pf["y_va"]),
                    epoch_callback=_ep_hook if idx_f == 0 else None,
                )
                probs = net.predict_proba(sp_va, tm_va, tb_va)[:, 1]
                pr_scores.append(float(average_precision_score(pf["y_va"], probs)))
                brier_scores.append(float(brier_score_loss(pf["y_va"], probs)))

        obj_val = compute_penalized_cv_objective(pr_scores, brier_scores)
        if progress_callback is not None:
            progress_callback(model_key, trial.number + 1, n_trials, obj_val)
        return obj_val

    plateau_cb = StudyPlateauCallback(patience_trials=12, min_delta=5e-4, min_completed=max(6, startup_n))
    study.optimize(objective, n_trials=n_trials, callbacks=[plateau_cb])

    elapsed = round(time.perf_counter() - t0, 3)
    completed_trials = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE]
    pruned_trials = [t for t in study.trials if t.state == optuna.trial.TrialState.PRUNED]

    best_params = dict(study.best_params) if completed_trials else dict(INITIAL_SEED_HYPERPARAMETERS.get(model_key, {}))
    best_val = round(float(study.best_value), 4) if completed_trials else 0.0

    history = [
        {
            "trial": t.number,
            "state": str(t.state).split(".")[-1],
            "objective_j": round(float(t.value), 4) if t.value is not None else None,
            "params": t.params,
        }
        for t in study.trials
    ]

    return {
        "tuned": True,
        "study_name": study_name,
        "sampler": "TPESampler(multivariate=True, group=True)",
        "pruner": pruner_name,
        "initial_seed_params": dict(INITIAL_SEED_HYPERPARAMETERS.get(model_key, {})),
        "best_params": best_params,
        "best_objective_j": best_val,
        "trials_completed": len(completed_trials),
        "trials_pruned": len(pruned_trials),
        "tuning_seconds": elapsed,
        "trials_history": history,
    }


def fit_final_model_with_stopping(
    model_key: str,
    params: Dict[str, Any],
    df_train: pd.DataFrame,
    df_val: pd.DataFrame,
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    tensors_train: Tuple[np.ndarray, np.ndarray, np.ndarray],
    tensors_val: Tuple[np.ndarray, np.ndarray, np.ndarray],
    rf_best_params: Optional[Dict[str, Any]] = None,
    xgb_best_params: Optional[Dict[str, Any]] = None,
    buffer_km: float = 2.9,
    seed: int = 42,
) -> Tuple[Any, Dict[str, Any]]:
    """
    Reentrena el modelo seleccionado sobre `df_train` completo (~70%) empleando `df_val` (~15%)
    EXCLUSIVAMENTE para monitoreo de Early Stopping y extracción de curvas de aprendizaje.
    """
    t0 = time.perf_counter()
    pos_c = max(1, int(np.sum(y_train == 1)))
    neg_c = max(1, int(np.sum(y_train == 0)))
    spw = round(neg_c / pos_c, 3)

    if model_key == "RULE_BASELINE":
        tau = float(params.get("threshold", 0.52))
        model = RuleBasedSusceptibilityIndex(threshold=tau).fit(df_train, y_train)
        val_p = model.predict_proba(df_val)[:, 1]
        tr_p = model.predict_proba(df_train)[:, 1]
        meta = {
            "fit_seconds": round(time.perf_counter() - t0, 4),
            "stopped_early": False,
            "best_iteration_or_epoch": 1,
            "learning_curve": [
                {
                    "step": 1,
                    "train_loss": round(float(log_loss(y_train, tr_p, labels=[0, 1])), 5),
                    "val_loss": round(float(log_loss(y_val, val_p, labels=[0, 1])), 5),
                }
            ],
        }
        return model, meta

    if model_key == "RANDOM_FOREST":
        clean_p = {
            k: v
            for k, v in params.items()
            if k in ("n_estimators", "criterion", "max_depth", "min_samples_split", "min_samples_leaf", "max_features")
        }
        n_est_final = int(clean_p.get("n_estimators", 200))
        model = RandomForestClassifier(
            **clean_p,
            max_samples=0.85,
            oob_score=True,
            class_weight="balanced_subsample",
            random_state=seed,
            n_jobs=-1,
        )
        model.fit(X_train, y_train)

        # Curva progresiva por bloques de árboles acumulados
        lc: List[Dict[str, float]] = []
        tree_tr = np.asarray([t.predict_proba(X_train)[:, 1] for t in model.estimators_], dtype=float)
        tree_va = np.asarray([t.predict_proba(X_val)[:, 1] for t in model.estimators_], dtype=float)
        checkpoints = sorted(set(list(range(20, n_est_final + 1, max(20, n_est_final // 8))) + [n_est_final]))
        for b_cnt in checkpoints:
            p_tr_b = np.clip(np.mean(tree_tr[:b_cnt], axis=0), 1e-5, 1.0 - 1e-5)
            p_va_b = np.clip(np.mean(tree_va[:b_cnt], axis=0), 1e-5, 1.0 - 1e-5)
            lc.append(
                {
                    "step": int(b_cnt),
                    "train_loss": round(float(log_loss(y_train, p_tr_b, labels=[0, 1])), 5),
                    "val_loss": round(float(log_loss(y_val, p_va_b, labels=[0, 1])), 5),
                }
            )
        meta = {
            "fit_seconds": round(time.perf_counter() - t0, 4),
            "stopped_early": False,
            "best_iteration_or_epoch": n_est_final,
            "oob_score": round(float(getattr(model, "oob_score_", 0.0)), 4),
            "learning_curve": lc,
        }
        return model, meta

    if model_key == "XGBOOST":
        clean_p = {
            k: v
            for k, v in params.items()
            if k in ("learning_rate", "max_depth", "min_child_weight", "gamma", "subsample", "colsample_bytree", "reg_lambda", "reg_alpha")
        }
        max_rounds = int(params.get("n_estimators", 400))
        model = XGBClassifier(
            n_estimators=max_rounds,
            **clean_p,
            scale_pos_weight=spw,
            eval_metric="logloss",
            early_stopping_rounds=30,
            random_state=seed,
            n_jobs=2,
        )
        model.fit(
            X_train,
            y_train,
            eval_set=[(X_train, y_train), (X_val, y_val)],
            verbose=False,
        )
        ev = model.evals_result()
        tr_ll = ev.get("validation_0", {}).get("logloss", [])
        va_ll = ev.get("validation_1", {}).get("logloss", [])
        lc = [
            {"step": i + 1, "train_loss": round(float(tr_ll[i]), 5), "val_loss": round(float(va_ll[i]), 5)}
            for i in range(min(len(tr_ll), len(va_ll)))
        ]
        best_it = int(getattr(model, "best_iteration", len(lc) - 1) or 0) + 1
        meta = {
            "fit_seconds": round(time.perf_counter() - t0, 4),
            "stopped_early": bool(best_it < max_rounds),
            "best_iteration_or_epoch": best_it,
            "learning_curve": lc,
        }
        return model, meta

    if model_key == "LIGHTGBM":
        d_max = int(params.get("max_depth", 6))
        num_lv = min(int(params.get("num_leaves", 21)), max(7, (2 ** d_max) - 1))
        clean_p = {
            k: v
            for k, v in params.items()
            if k in ("learning_rate", "min_child_samples", "subsample", "colsample_bytree", "reg_lambda", "reg_alpha")
        }
        max_rounds = int(params.get("n_estimators", 400))
        model = LGBMClassifier(
            n_estimators=max_rounds,
            max_depth=d_max,
            num_leaves=num_lv,
            **clean_p,
            subsample_freq=1,
            max_bin=127,
            class_weight="balanced",
            random_state=seed,
            verbose=-1,
            n_jobs=2,
        )
        model.fit(
            X_train,
            y_train,
            eval_set=[(X_train, y_train), (X_val, y_val)],
            eval_metric="binary_logloss",
            callbacks=[lgb.early_stopping(30, verbose=False)],
        )
        ev = getattr(model, "evals_result_", {})
        tr_ll = ev.get("training", {}).get("binary_logloss", [])
        va_ll = ev.get("valid_1", {}).get("binary_logloss", [])
        lc = [
            {"step": i + 1, "train_loss": round(float(tr_ll[i]), 5), "val_loss": round(float(va_ll[i]), 5)}
            for i in range(min(len(tr_ll), len(va_ll)))
        ]
        best_it = int(getattr(model, "best_iteration_", len(lc)) or len(lc))
        meta = {
            "fit_seconds": round(time.perf_counter() - t0, 4),
            "stopped_early": bool(best_it < max_rounds),
            "best_iteration_or_epoch": best_it,
            "learning_curve": lc,
        }
        return model, meta

    if model_key == "HYBRID_RF_XGB":
        blocks_tr = ensure_coherent_spatial_blocks(df_train, n_blocks=5, seed=seed)
        coords_tr = df_train[["center_lat", "center_lon"]].astype(float).values
        model = SpatialStackedRFXGBHybrid(
            rf_params=rf_best_params,
            xgb_params=xgb_best_params,
            meta_c=float(params.get("meta_c", 1.0)),
            meta_penalty=str(params.get("meta_penalty", "l2")),
            meta_l1_ratio=float(params.get("meta_l1_ratio", 0.25)),
            logit_scale=float(params.get("logit_scale", 5.0)),
            buffer_km=buffer_km,
            random_state=seed,
        )
        model.fit(X_train, y_train, spatial_blocks=blocks_tr, coords_train=coords_tr)
        p_tr = model.predict_proba(X_train)[:, 1]
        p_va = model.predict_proba(X_val)[:, 1]
        meta = {
            "fit_seconds": round(time.perf_counter() - t0, 4),
            "stopped_early": False,
            "best_iteration_or_epoch": int(getattr(model.meta_learner_, "n_iter_", [1])[0]),
            "architecture_details": model.get_architecture_metadata(),
            "learning_curve": [
                {
                    "step": 1,
                    "train_loss": round(float(log_loss(y_train, p_tr, labels=[0, 1])), 5),
                    "val_loss": round(float(log_loss(y_val, p_va, labels=[0, 1])), 5),
                }
            ],
        }
        return model, meta

    # HYBRID_CNN_LSTM
    sp_tr, tm_tr, tb_tr = tensors_train
    sp_va, tm_va, tb_va = tensors_val
    max_ep = int(params.get("epochs", 70))
    model = HybridCNNLSTMClassifier(
        epochs=max_ep,
        batch_size=int(params.get("batch_size", 32)),
        learning_rate=float(params.get("learning_rate", 0.0025)),
        weight_decay=float(params.get("weight_decay", 0.002)),
        dropout=float(params.get("dropout", 0.28)),
        arch_profile=str(params.get("arch_profile", "COMPACT_REGULARIZED")),
        pos_weight_mult=float(params.get("pos_weight_mult", 1.0)),
        patience=int(params.get("patience", 12)),
        min_delta=float(params.get("min_delta", 5e-4)),
        min_epochs=int(params.get("min_epochs", 12)),
        seed=seed,
    )
    model.fit(sp_tr, tm_tr, tb_tr, y_train, val_data=(sp_va, tm_va, tb_va, y_val))
    lc = [
        {
            "step": int(row["epoch"]),
            "train_loss": row["train_loss"],
            "val_loss": row.get("val_loss", row["train_loss"]),
            "val_pr_auc": row.get("val_pr_auc", 0.0),
            "lr": row["learning_rate"],
        }
        for row in model.learning_curve_
    ]
    meta = {
        "fit_seconds": round(time.perf_counter() - t0, 4),
        "stopped_early": bool(model.stopped_early_),
        "best_iteration_or_epoch": int(model.best_epoch_),
        "trainable_params": int(model.trainable_params_count_),
        "arch_profile": model.arch_profile,
        "mean_temporal_attention_15d": model.mean_temporal_attention_,
        "learning_curve": lc,
    }
    return model, meta


def execute_scientific_protocol_70_15_15(
    df_raw: Optional[pd.DataFrame] = None,
    selected_models: Optional[List[str]] = None,
    split_mode: str = "CHRONOLOGICAL_ATOMIC",
    embargo_days: int = 15,
    spatial_buffer_km: float = 2.9,
    cv_strategy: str = "SPATIAL_BLOCK_CV",
    k_folds: int = 5,
    enable_optuna: bool = True,
    n_optuna_trials: int = 10,
    max_cnn_epochs: int = 55,
    calibration_mode: str = "auto",
    min_recall_constraint: float = 0.85,
    n_bootstraps: int = 500,
    custom_hyperparams: Optional[Dict[str, Dict[str, Any]]] = None,
    persist_optuna_sqlite: bool = True,
    resume_optuna: bool = False,
    force_retrain: bool = False,
    seed: int = 42,
    progress_callback: Optional[Callable[[str, float], None]] = None,
) -> Dict[str, Any]:
    """
    Orquestador Maestro del Protocolo Científico 70/15/15 (Fases 1 a 7):
    1. Fija semillas, captura huella de hardware y audita sesgos/viabilidad del dataset.
    2. Ejecuta partición 70/15/15 libre de fuga (`df_train`, `df_val`, `df_test`).
    3. Sintoniza hiperparámetros con Optuna EXCLUSIVAMENTE dentro de `df_train`.
    4. Reentrena sobre `df_train` con Early Stopping monitoreado en `df_val`.
    5. Ejecuta poscalibración, ajuste de umbral tau* y selección del Campeón en `df_val`.
    6. Abre UNA SOLA VEZ la bóveda `df_test` para métricas finales, Bootstrap, SHAP y batería
       estadística completa (McNemar, DeLong, Diebold-Mariano HLN, Friedman, Wilcoxon y Holm-Bonferroni).
    7. Persiste checkpoints, predicciones CSV y manifiesto criptográfico evitando entrenamientos duplicados.
    """
    seed_info = fix_all_random_seeds(seed)
    custom_hyperparams = custom_hyperparams or {}

    if df_raw is None:
        payload = load_or_create_seed_dataset()
        df_full = compute_derived_hydrological_features(pd.DataFrame(payload["cells"]))
        dataset_name = "SIPGI-SEED-PERU-10BASINS-V1 (JSON Nativo)"
        data_origin = payload.get("metadata", {}).get("data_origin", "SEED_SYNTHETIC")
    else:
        df_full = compute_derived_hydrological_features(df_raw.copy())
        dataset_name = str(df_full["data_origin"].iloc[0]) if "data_origin" in df_full.columns and len(df_full) else "Custom Dataset"
        data_origin = dataset_name

    models_to_run = list(selected_models or ALL_PROTOCOL_MODELS)
    if "RULE_BASELINE" not in models_to_run:
        models_to_run = ["RULE_BASELINE"] + models_to_run
    # Garantizar que RF y XGB precedan a HYBRID_RF_XGB si este último fue seleccionado
    if "HYBRID_RF_XGB" in models_to_run:
        for dep in ("XGBOOST", "RANDOM_FOREST"):
            if dep not in models_to_run:
                models_to_run.insert(1, dep)

    dataset_sha256 = compute_dataframe_sha256(df_full, columns=FEATURE_COLUMNS + ["flood_event_target"])
    config_sig = compute_config_signature(
        {
            "dataset_sha256": dataset_sha256,
            "models": sorted(models_to_run),
            "split_mode": split_mode,
            "embargo_days": embargo_days,
            "spatial_buffer_km": spatial_buffer_km,
            "cv_strategy": cv_strategy,
            "k_folds": k_folds,
            "enable_optuna": enable_optuna,
            "n_optuna_trials": n_optuna_trials,
            "max_cnn_epochs": max_cnn_epochs,
            "calibration_mode": calibration_mode,
            "min_recall_constraint": min_recall_constraint,
            "custom_hyperparams": custom_hyperparams,
            "seed": seed,
        }
    )

    if not force_retrain:
        cached = ExperimentArtifactManager.find_cached_experiment(config_sig)
        if cached is not None:
            cached["loaded_from_dedup_cache"] = True
            return cached

    if progress_callback:
        progress_callback("Auditando viabilidad estadística y ejecutando partición 70/15/15 libre de fuga...", 0.05)

    viability_report = audit_dataset_viability_and_bias(df_full)
    split_res = create_protocol_70_15_15_split(
        df_full,
        mode=split_mode,
        embargo_days=embargo_days,
        spatial_buffer_km=spatial_buffer_km,
    )
    tr_idx, va_idx, te_idx = split_res["train_idx"], split_res["val_idx"], split_res["test_idx"]

    df_train = df_full.iloc[tr_idx].reset_index(drop=True)
    df_val = df_full.iloc[va_idx].reset_index(drop=True)
    df_test = df_full.iloc[te_idx].reset_index(drop=True)

    y_train = df_train["flood_event_target"].astype(int).values
    y_val = df_val["flood_event_target"].astype(int).values
    y_test = df_test["flood_event_target"].astype(int).values

    # Preprocesamiento ajustado EXCLUSIVAMENTE sobre D_train
    preprocessor = GeospatialPreprocessor().fit(df_train)
    X_train = preprocessor.transform(df_train)
    X_val = preprocessor.transform(df_val)
    X_test = preprocessor.transform(df_test)

    # Tensores espaciotemporales 5x5 y 15d AISLADOS por partición (Cero Fuga L1)
    tensors_train = build_spatiotemporal_tensors(df_train, preprocessor)
    tensors_val = build_spatiotemporal_tensors(df_val, preprocessor)
    tensors_test = build_spatiotemporal_tensors(df_test, preprocessor)

    trained_models: Dict[str, Any] = {}
    calibrators_map: Dict[str, ProbabilityCalibratorWrapper] = {}
    val_probs_cal: Dict[str, np.ndarray] = {}
    test_probs_raw: Dict[str, np.ndarray] = {}
    test_probs_cal: Dict[str, np.ndarray] = {}
    test_epistemic_std: Dict[str, Optional[np.ndarray]] = {}
    tuning_reports: Dict[str, Any] = {}
    fit_reports: Dict[str, Any] = {}
    rf_best: Optional[Dict[str, Any]] = None
    xgb_best: Optional[Dict[str, Any]] = None

    total_m = len(models_to_run)
    for idx_m, m_key in enumerate(models_to_run):
        frac_base = 0.10 + 0.65 * (idx_m / max(1, total_m))
        if progress_callback:
            progress_callback(f"[{idx_m+1}/{total_m}] Optimizando y entrenando {m_key} en D_train...", frac_base)

        if m_key in custom_hyperparams and custom_hyperparams[m_key]:
            merged_p = dict(INITIAL_SEED_HYPERPARAMETERS.get(m_key, {}))
            merged_p.update(custom_hyperparams[m_key])
            tune_info = {
                "tuned": False,
                "mode": "USER_CUSTOM_OVERRIDE",
                "initial_seed_params": dict(INITIAL_SEED_HYPERPARAMETERS.get(m_key, {})),
                "best_params": merged_p,
                "best_objective_j": None,
                "trials_completed": 0,
                "trials_pruned": 0,
                "tuning_seconds": 0.0,
                "trials_history": [],
            }
        elif enable_optuna and m_key != "RULE_BASELINE":
            tune_info = tune_model_on_train_split(
                model_key=m_key,
                df_train=df_train,
                cv_strategy=cv_strategy,
                k_folds=k_folds,
                buffer_km=spatial_buffer_km,
                embargo_days=embargo_days,
                n_trials=n_optuna_trials,
                max_cnn_epochs=max_cnn_epochs,
                seed=seed,
                persist_sqlite=persist_optuna_sqlite,
                resume_study=resume_optuna,
                rf_best_for_hybrid=rf_best,
                xgb_best_for_hybrid=xgb_best,
            )
        else:
            tune_info = {
                "tuned": False,
                "mode": "INITIAL_SEED_PROPOSED",
                "initial_seed_params": dict(INITIAL_SEED_HYPERPARAMETERS.get(m_key, {})),
                "best_params": dict(INITIAL_SEED_HYPERPARAMETERS.get(m_key, {})),
                "best_objective_j": None,
                "trials_completed": 0,
                "trials_pruned": 0,
                "tuning_seconds": 0.0,
                "trials_history": [],
            }

        best_p = dict(tune_info["best_params"])
        if m_key == "HYBRID_CNN_LSTM" and "epochs" not in best_p:
            best_p["epochs"] = max_cnn_epochs
        if m_key == "RANDOM_FOREST":
            rf_best = best_p
        elif m_key == "XGBOOST":
            xgb_best = best_p

        model_obj, fit_meta = fit_final_model_with_stopping(
            model_key=m_key,
            params=best_p,
            df_train=df_train,
            df_val=df_val,
            X_train=X_train,
            y_train=y_train,
            X_val=X_val,
            y_val=y_val,
            tensors_train=tensors_train,
            tensors_val=tensors_val,
            rf_best_params=rf_best,
            xgb_best_params=xgb_best,
            buffer_km=spatial_buffer_km,
            seed=seed,
        )

        # Inferencia en D_val y D_test
        if m_key == "RULE_BASELINE":
            p_val_r = model_obj.predict_proba(df_val)[:, 1]
            p_test_r = model_obj.predict_proba(df_test)[:, 1]
            std_te = None
        elif m_key == "HYBRID_CNN_LSTM":
            p_val_r = model_obj.predict_proba(*tensors_val)[:, 1]
            p_test_r = model_obj.predict_proba(*tensors_test)[:, 1]
            std_te = None
        elif m_key == "HYBRID_RF_XGB":
            p_val_r = model_obj.predict_proba(X_val)[:, 1]
            probs_2d, std_te = model_obj.predict_proba_with_uncertainty(X_test)
            p_test_r = probs_2d[:, 1]
        elif m_key == "RANDOM_FOREST":
            p_val_r = model_obj.predict_proba(X_val)[:, 1]
            tree_te = np.asarray([t.predict_proba(X_test)[:, 1] for t in model_obj.estimators_], dtype=float)
            p_test_r = np.mean(tree_te, axis=0)
            std_te = np.std(tree_te, axis=0)
        else:
            p_val_r = model_obj.predict_proba(X_val)[:, 1]
            p_test_r = model_obj.predict_proba(X_test)[:, 1]
            std_te = None

        # Poscalibración en D_val (excepto RULE_BASELINE para preservar línea base pura)
        cal_pref = "none" if m_key == "RULE_BASELINE" else calibration_mode
        cal = ProbabilityCalibratorWrapper(method_preference=cal_pref, seed=seed).fit(y_val, p_val_r)

        trained_models[m_key] = model_obj
        calibrators_map[m_key] = cal
        val_probs_cal[m_key] = cal.transform(p_val_r)
        test_probs_raw[m_key] = p_test_r
        test_probs_cal[m_key] = cal.transform(p_test_r)
        test_epistemic_std[m_key] = std_te
        tuning_reports[m_key] = tune_info
        fit_reports[m_key] = fit_meta

    if progress_callback:
        progress_callback("Seleccionando Campeón en D_val (15%) y evaluando bóveda sellada D_test (15%)...", 0.82)

    # Evaluar estabilidad inter-bloque dentro de D_train (OOF rápido o bloques de validación/prueba)
    coords_val = df_val[["center_lat", "center_lon"]].astype(float).values
    coords_test = df_test[["center_lat", "center_lon"]].astype(float).values
    blocks_test = ensure_coherent_spatial_blocks(df_test, n_blocks=min(5, max(2, len(df_test) // 20)), seed=seed)
    uniq_test_blocks = sorted(np.unique(blocks_test).tolist())

    candidates_records: List[Dict[str, Any]] = []
    block_f1_matrix_dict: Dict[str, List[float]] = {}

    for m_key in models_to_run:
        pv = val_probs_cal[m_key]
        pt = test_probs_cal[m_key]

        if m_key == "RULE_BASELINE":
            tau_info = {
                "optimal_threshold": 0.52,
                "val_f1_at_optimal": compute_classification_metrics(y_val, pv, threshold=0.52)["f1_score"],
                "val_recall_at_optimal": compute_classification_metrics(y_val, pv, threshold=0.52)["recall"],
                "satisfied_min_recall": False,
            }
        else:
            tau_info = optimize_operational_threshold(y_val, pv, min_recall=min_recall_constraint)

        tau_opt = float(tau_info["optimal_threshold"])
        m_val_050 = compute_classification_metrics(y_val, pv, threshold=0.50)
        m_val_opt = compute_classification_metrics(y_val, pv, threshold=tau_opt)
        moran_val = compute_morans_i(coords_val, y_val - pv)

        # Métricas finales en BÓVEDA SELLADA D_test (15%)
        m_test_050 = compute_classification_metrics(y_test, pt, threshold=0.50)
        m_test_opt = compute_classification_metrics(y_test, pt, threshold=tau_opt)
        cal_test = compute_calibration_diagnostics(y_test, pt, n_bins=8)
        pi_test = compute_predictive_interval_summary(y_test, pt, epistemic_std=test_epistemic_std[m_key])
        ci_test = compute_bootstrap_confidence_intervals(y_test, pt, threshold=tau_opt, n_bootstraps=n_bootstraps, seed=seed)
        moran_test = compute_morans_i(coords_test, y_test - pt)

        # Desempeño por bloque espacial en prueba para prueba ómnibus de Friedman / Wilcoxon
        blk_f1s: List[float] = []
        blk_details: List[Dict[str, Any]] = []
        for b_id in uniq_test_blocks:
            b_mask = blocks_test == b_id
            mb = compute_classification_metrics(y_test[b_mask], pt[b_mask], threshold=tau_opt)
            blk_f1s.append(mb["f1_score"])
            blk_details.append(
                {
                    "block_id": int(b_id),
                    "samples": int(np.sum(b_mask)),
                    "f1_score": mb["f1_score"],
                    "recall": mb["recall"],
                    "roc_auc": mb["roc_auc"],
                    "brier_score": mb["brier_score"],
                }
            )
        block_f1_matrix_dict[m_key] = blk_f1s

        # Importancia SHAP sobre D_test
        m_obj = trained_models[m_key]
        if m_key == "RULE_BASELINE":
            shap_glob, _ = compute_marginal_shap_approximation(
                lambda xm: m_obj.predict_proba(
                    pd.DataFrame(preprocessor.scaler.inverse_transform(xm), columns=FEATURE_COLUMNS)
                )[:, 1],
                X_test,
            )
        elif m_key == "HYBRID_CNN_LSTM":
            sp_te, tm_te, _ = tensors_test
            shap_glob, _ = compute_marginal_shap_approximation(
                lambda xm: m_obj.predict_proba(sp_te, tm_te, xm.astype(np.float32))[:, 1],
                X_test,
            )
        elif m_key == "HYBRID_RF_XGB":
            shap_glob, _ = compute_hybrid_rf_xgb_shap(m_obj, X_test)
        else:
            shap_glob, _ = compute_shap_global_and_local_tree(m_obj, X_test)

        doc_cat = MODEL_DOCUMENTATION_CATALOG.get(m_key, {"display_name": m_key, "family": "CUSTOM", "is_hybrid": False})
        candidates_records.append(
            {
                "model_key": m_key,
                "display_name": doc_cat["display_name"],
                "family": doc_cat["family"],
                "is_hybrid": doc_cat["is_hybrid"],
                "hyperparameters_trace": {
                    "initial_proposed": tuning_reports[m_key]["initial_seed_params"],
                    "selected_after_tuning": tuning_reports[m_key]["best_params"],
                    "paper_annex_a_reference": PAPER_ANNEX_A_REFERENCE.get(m_key, {}),
                },
                "optuna_tuning": tuning_reports[m_key],
                "training_stopping": fit_reports[m_key],
                "calibration": calibrators_map[m_key].get_summary(),
                "optimal_threshold": tau_opt,
                "threshold_optimization": tau_info,
                "metrics_val_050": m_val_050,
                "metrics_val_opt": m_val_opt,
                "val_residuals_morans_i": moran_val,
                "spatial_cv_train_summary": {
                    "mean_block_f1": round(float(np.mean(blk_f1s)), 4),
                    "std_block_f1": round(float(np.std(blk_f1s)), 4),
                    "cv_pct_block_f1": round(
                        100.0 * float(np.std(blk_f1s)) / max(1e-6, float(np.mean(blk_f1s))), 2
                    ),
                },
                "metrics_test_050": m_test_050,
                "metrics_test_opt": m_test_opt,
                "test_calibration_diagnostics": cal_test,
                "test_predictive_intervals": pi_test,
                "test_bootstrap_ci_95": ci_test,
                "test_residuals_morans_i": moran_test,
                "test_spatial_blocks": blk_details,
                "shap_global_importance": shap_glob,
                "is_selected_champion": False,
            }
        )

    # Selección del Campeón EXCLUSIVAMENTE sobre D_val (15%)
    champion_sel = select_champion_on_validation(candidates_records, y_val, val_probs_cal)
    champ_key = champion_sel["champion_key"]
    for rec in candidates_records:
        if rec["model_key"] == champ_key:
            rec["is_selected_champion"] = True

    # Batería completa de Pruebas Estadísticas Pareadas y Ómnibus sobre D_test (15%)
    base_pt = test_probs_cal["RULE_BASELINE"]
    base_pred = (base_pt >= 0.52).astype(int)

    vs_baseline_raw: List[Dict[str, Any]] = []
    pvals_delong_vs_base: List[float] = []
    pvals_dm_vs_base: List[float] = []

    for rec in candidates_records:
        mk = rec["model_key"]
        if mk == "RULE_BASELINE":
            continue
        pt = test_probs_cal[mk]
        pred_opt = (pt >= rec["optimal_threshold"]).astype(int)
        mc = mcnemar_paired_test(y_test, pred_opt, base_pred)
        dl = delong_roc_test(y_test, pt, base_pt)
        dm_brier = diebold_mariano_test(y_test, pt, base_pt, loss_type="brier", max_lag=2)
        dm_ll = diebold_mariano_test(y_test, pt, base_pt, loss_type="logloss", max_lag=2)
        wx = wilcoxon_signed_rank_test(block_f1_matrix_dict[mk], block_f1_matrix_dict["RULE_BASELINE"])

        pvals_delong_vs_base.append(dl["p_value"])
        pvals_dm_vs_base.append(dm_brier["p_value"])
        vs_baseline_raw.append(
            {
                "model_key": mk,
                "display_name": rec["display_name"],
                "mcnemar": mc,
                "delong": dl,
                "diebold_mariano_brier": dm_brier,
                "diebold_mariano_logloss": dm_ll,
                "wilcoxon_blocks_f1": wx,
            }
        )

    corr_delong = apply_multiple_testing_correction(
        [{"p_value": p} for p in pvals_delong_vs_base], p_key="p_value"
    )
    corr_dm = apply_multiple_testing_correction(
        [{"p_value": p} for p in pvals_dm_vs_base], p_key="p_value"
    )
    for idx_r, row_stat in enumerate(vs_baseline_raw):
        row_stat["delong"]["p_holm_adjusted"] = corr_delong[idx_r]["p_holm_bonferroni"]
        row_stat["delong"]["p_fdr_bh_adjusted"] = corr_delong[idx_r]["p_benjamini_hochberg"]
        row_stat["delong"]["significant_holm_005"] = corr_delong[idx_r]["significant_holm_005"]
        row_stat["diebold_mariano_brier"]["p_holm_adjusted"] = corr_dm[idx_r]["p_holm_bonferroni"]
        row_stat["diebold_mariano_brier"]["significant_holm_005"] = corr_dm[idx_r]["significant_holm_005"]

    # Comparaciones pareadas del Campeón contra los demás modelos de IA con ajuste Holm-Bonferroni
    champ_rec = next(r for r in candidates_records if r["model_key"] == champ_key)
    champ_pt = test_probs_cal[champ_key]
    champ_pred = (champ_pt >= champ_rec["optimal_threshold"]).astype(int)

    champ_vs_ai: List[Dict[str, Any]] = []
    ai_dm_pvals: List[float] = []
    for rec in candidates_records:
        mk = rec["model_key"]
        if mk in (champ_key, "RULE_BASELINE"):
            continue
        pt = test_probs_cal[mk]
        pred_o = (pt >= rec["optimal_threshold"]).astype(int)
        mc = mcnemar_paired_test(y_test, champ_pred, pred_o)
        dl = delong_roc_test(y_test, champ_pt, pt)
        dm = diebold_mariano_test(y_test, champ_pt, pt, loss_type="brier", max_lag=2)
        ai_dm_pvals.append(dm["p_value"])
        champ_vs_ai.append(
            {
                "champion_key": champ_key,
                "challenger_key": mk,
                "challenger_name": rec["display_name"],
                "mcnemar": mc,
                "delong": dl,
                "diebold_mariano_brier": dm,
            }
        )
    if ai_dm_pvals:
        corr_ai = apply_multiple_testing_correction([{"p_value": p} for p in ai_dm_pvals], p_key="p_value")
        for idx_c, item_c in enumerate(champ_vs_ai):
            item_c["diebold_mariano_brier"]["p_holm_adjusted"] = corr_ai[idx_c]["p_holm_bonferroni"]

    # Prueba Ómnibus de Friedman + Iman-Davenport sobre bloques espaciales (o cuencas si >= 3 en Test)
    basin_f1_dict: Dict[str, List[float]] = {}
    if "basin_code" in df_test.columns and df_test["basin_code"].nunique() >= 3:
        b_arr_te = df_test["basin_code"].astype(str).values
        uniq_b_te = sorted(np.unique(b_arr_te).tolist())
        for r in candidates_records:
            mk = r["model_key"]
            pt = test_probs_cal[mk]
            basin_f1_dict[mk] = [
                compute_classification_metrics(y_test[b_arr_te == bc], pt[b_arr_te == bc], threshold=r["optimal_threshold"])["f1_score"]
                for bc in uniq_b_te
                if np.sum(b_arr_te == bc) >= 3
            ]
    friedman_input = basin_f1_dict if (basin_f1_dict and len(next(iter(basin_f1_dict.values()))) >= 3) else block_f1_matrix_dict
    friedman_res = friedman_omnibus_test(friedman_input, higher_is_better=True)

    # Construcción de tablas fuera de muestra para auditoría y persistencia CSV
    def _build_preds_df(sub_df: pd.DataFrame, probs_dict: Dict[str, np.ndarray], partition_tag: str) -> pd.DataFrame:
        base_cols = [c for c in ("cell_id", "basin_code", "spatial_block", "obs_date", "center_lat", "center_lon", "flood_event_target") if c in sub_df.columns]
        out = sub_df[base_cols].copy()
        out["partition"] = partition_tag
        for r in candidates_records:
            mk = r["model_key"]
            out[f"prob_{mk}"] = np.round(probs_dict[mk], 5)
            out[f"pred_opt_{mk}"] = (probs_dict[mk] >= r["optimal_threshold"]).astype(int)
        return out

    df_val_preds = _build_preds_df(df_val, val_probs_cal, "VALIDATION_15PCT")
    df_test_preds = _build_preds_df(df_test, test_probs_cal, "TEST_VAULT_15PCT")

    experiment_id = f"EXP-PROT701515-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{config_sig[:6]}"
    manifest: Dict[str, Any] = {
        "experiment_id": experiment_id,
        "protocol_version": "SIPGI-IA Scientific Protocol v2.0 (70/15/15 Leakage-Free)",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "loaded_from_dedup_cache": False,
        "config_signature": config_sig,
        "reproducibility": {
            **seed_info,
            "dataset_name": dataset_name,
            "data_origin": data_origin,
            "dataset_sha256": dataset_sha256,
            "train_split_sha256": compute_dataframe_sha256(df_train, columns=FEATURE_COLUMNS),
            "val_split_sha256": compute_dataframe_sha256(df_val, columns=FEATURE_COLUMNS),
            "test_split_sha256": compute_dataframe_sha256(df_test, columns=FEATURE_COLUMNS),
            "hardware_and_env": capture_hardware_and_env_fingerprint(),
        },
        "dataset_viability_audit": viability_report,
        "split_summary": split_res["summary"],
        "internal_cv_config": {
            "strategy": cv_strategy,
            "k_folds": k_folds,
            "spatial_buffer_km": spatial_buffer_km,
            "embargo_days": embargo_days,
            "optuna_enabled": enable_optuna,
            "n_optuna_trials_requested": n_optuna_trials,
        },
        "champion_selection": champion_sel,
        "champion_test_headline": {
            "champion_key": champ_key,
            "champion_name": champ_rec["display_name"],
            "optimal_threshold": champ_rec["optimal_threshold"],
            "roc_auc": champ_rec["metrics_test_opt"]["roc_auc"],
            "pr_auc": champ_rec["metrics_test_opt"]["pr_auc"],
            "f1_score": champ_rec["metrics_test_opt"]["f1_score"],
            "recall": champ_rec["metrics_test_opt"]["recall"],
            "brier_score": champ_rec["metrics_test_opt"]["brier_score"],
            "ece": champ_rec["test_calibration_diagnostics"]["ece"],
            "morans_i_p_value": champ_rec["test_residuals_morans_i"]["p_value"],
        },
        "models": candidates_records,
        "statistical_tests_suite": {
            "vs_baseline_paired_tests": vs_baseline_raw,
            "champion_vs_challengers_tests": champ_vs_ai,
            "friedman_omnibus_blocks": friedman_res,
            "multiple_testing_method": "Holm-Bonferroni (FWER) + Benjamini-Hochberg (FDR)",
        },
        "statistical_hypothesis_battery_test": {
            "friedman_omnibus": friedman_res,
            "models_vs_baseline_corrected": [
                {
                    "model_key": r["model_key"],
                    "display_name": r["display_name"],
                    "delta_roc_auc": r["delong"]["delta_auc"],
                    "delong_z": r["delong"]["z_statistic"],
                    "p_value": r["delong"]["p_value"],
                    "p_holm_bonferroni": r["delong"]["p_holm_adjusted"],
                    "p_benjamini_hochberg": r["delong"]["p_fdr_bh_adjusted"],
                    "significant_holm_005": r["delong"]["significant_holm_005"],
                    "mcnemar_chi2": r["mcnemar"]["statistic_chi2"],
                    "mcnemar_p_value": r["mcnemar"]["p_value"],
                    "dm_brier_hln": r["diebold_mariano_brier"]["dm_hln_statistic"],
                    "dm_brier_p_value": r["diebold_mariano_brier"]["p_value"],
                    "dm_brier_p_holm": r["diebold_mariano_brier"]["p_holm_adjusted"],
                }
                for r in vs_baseline_raw
            ],
            "champion_vs_others_corrected": champ_vs_ai,
        },
    }

    ExperimentArtifactManager.save_experiment_bundle(
        experiment_id=experiment_id,
        config_signature=config_sig,
        manifest_payload=manifest,
        models_dict=trained_models,
        preprocessor=preprocessor,
        calibrators_dict=calibrators_map,
        df_val_preds=df_val_preds,
        df_test_preds=df_test_preds,
    )

    if progress_callback:
        progress_callback("Experimento científico completado y persistido con firma SHA-256.", 1.0)

    return manifest


def run_scientific_protocol_70_15_15(
    df_raw: Optional[pd.DataFrame] = None,
    selected_models: Optional[List[str]] = None,
    split_mode: str = "CHRONOLOGICAL_ATOMIC",
    internal_cv_strategy: str = "SPATIAL_BLOCK_CV",
    k_folds: int = 5,
    embargo_days: int = 15,
    spatial_buffer_km: float = 2.9,
    enable_optuna: bool = True,
    n_optuna_trials: int = 10,
    cnn_max_epochs: int = 55,
    min_recall_constraint: float = 0.85,
    calibration_preference: str = "auto",
    n_bootstraps: int = 500,
    manual_hyperparams: Optional[Dict[str, Dict[str, Any]]] = None,
    persist_optuna_sqlite: bool = True,
    resume_optuna: bool = False,
    force_retrain: bool = False,
    seed: int = 42,
    progress_callback: Optional[Callable[[float, str], None]] = None,
) -> Dict[str, Any]:
    """Alias estandarizado compatible con suites de prueba y llamadas desde Streamlit."""
    def _adapted_cb(msg: str, frac: float) -> None:
        if progress_callback is not None:
            progress_callback(frac, msg)

    return execute_scientific_protocol_70_15_15(
        df_raw=df_raw,
        selected_models=selected_models,
        split_mode=split_mode,
        embargo_days=embargo_days,
        spatial_buffer_km=spatial_buffer_km,
        cv_strategy=internal_cv_strategy,
        k_folds=k_folds,
        enable_optuna=enable_optuna,
        n_optuna_trials=n_optuna_trials,
        max_cnn_epochs=cnn_max_epochs,
        calibration_mode=calibration_preference,
        min_recall_constraint=min_recall_constraint,
        n_bootstraps=n_bootstraps,
        custom_hyperparams=manual_hyperparams,
        persist_optuna_sqlite=persist_optuna_sqlite,
        resume_optuna=resume_optuna,
        force_retrain=force_retrain,
        seed=seed,
        progress_callback=_adapted_cb if progress_callback is not None else None,
    )
