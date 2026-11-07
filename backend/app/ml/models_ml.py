"""
Fase 4 CRISP-DM: Implementación y Optimización de Hiperparámetros con Optuna para los 3 Modelos Individuales:
1. Random Forest (Scikit-learn)
2. XGBoost (Extreme Gradient Boosting)
3. LightGBM (Light Gradient Boosting Machine)
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple
import numpy as np
import optuna
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score
from xgboost import XGBClassifier

from app.config import settings

optuna.logging.set_verbosity(optuna.logging.WARNING)


def _compute_spatial_cv_pr_auc(
    estimator_factory,
    X_train: np.ndarray,
    y_train: np.ndarray,
    spatial_blocks_train: np.ndarray,
) -> float:
    """Evalúa un estimador mediante Validación Cruzada por Bloques Espaciales optimizando PR-AUC."""
    unique_blocks = np.unique(spatial_blocks_train)
    scores: List[float] = []
    for blk in unique_blocks:
        val_mask = spatial_blocks_train == blk
        tr_mask = ~val_mask
        if np.sum(val_mask) < 5 or len(np.unique(y_train[val_mask])) < 2:
            continue
        model = estimator_factory()
        model.fit(X_train[tr_mask], y_train[tr_mask])
        probs = model.predict_proba(X_train[val_mask])[:, 1]
        scores.append(float(average_precision_score(y_train[val_mask], probs)))
    return float(np.mean(scores)) if scores else 0.5


def train_and_tune_random_forest(
    X_train: np.ndarray,
    y_train: np.ndarray,
    spatial_blocks_train: np.ndarray,
    n_trials: int = 8,
    seed: int = settings.random_seed,
) -> Tuple[RandomForestClassifier, Dict[str, Any]]:
    """Entrena y optimiza Random Forest mediante Optuna sobre pliegues espaciales."""

    def objective(trial: optuna.Trial) -> float:
        params = {
            "n_estimators": trial.suggest_int("n_estimators", 120, 260, step=20),
            "max_depth": trial.suggest_int("max_depth", 5, 12),
            "min_samples_split": trial.suggest_int("min_samples_split", 4, 14),
            "min_samples_leaf": trial.suggest_int("min_samples_leaf", 2, 8),
            "max_features": trial.suggest_categorical("max_features", ["sqrt", "log2", 0.6]),
        }
        return _compute_spatial_cv_pr_auc(
            lambda: RandomForestClassifier(
                **params,
                class_weight="balanced_subsample",
                random_state=seed,
                n_jobs=-1,
            ),
            X_train,
            y_train,
            spatial_blocks_train,
        )

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", sampler=sampler)
    study.optimize(objective, n_trials=n_trials)

    best_params = dict(study.best_params)
    best_model = RandomForestClassifier(
        **best_params,
        class_weight="balanced_subsample",
        random_state=seed,
        n_jobs=-1,
    )
    best_model.fit(X_train, y_train)
    best_params["class_weight"] = "balanced_subsample"
    best_params["best_spatial_cv_pr_auc"] = round(float(study.best_value), 4)
    return best_model, best_params


def train_and_tune_xgboost(
    X_train: np.ndarray,
    y_train: np.ndarray,
    spatial_blocks_train: np.ndarray,
    n_trials: int = 8,
    seed: int = settings.random_seed,
) -> Tuple[XGBClassifier, Dict[str, Any]]:
    """Entrena y optimiza XGBoost mediante Optuna con regularización L1/L2 y compensación de desbalance."""
    pos_count = max(1, int(np.sum(y_train == 1)))
    neg_count = max(1, int(np.sum(y_train == 0)))
    base_spw = round(neg_count / pos_count, 3)

    def objective(trial: optuna.Trial) -> float:
        params = {
            "n_estimators": trial.suggest_int("n_estimators", 100, 220, step=20),
            "max_depth": trial.suggest_int("max_depth", 3, 7),
            "learning_rate": trial.suggest_float("learning_rate", 0.03, 0.14, log=True),
            "subsample": trial.suggest_float("subsample", 0.70, 0.95),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.65, 0.95),
            "reg_alpha": trial.suggest_float("reg_alpha", 0.01, 2.0, log=True),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.5, 5.0, log=True),
        }
        return _compute_spatial_cv_pr_auc(
            lambda: XGBClassifier(
                **params,
                scale_pos_weight=base_spw,
                eval_metric="logloss",
                random_state=seed,
                n_jobs=2,
            ),
            X_train,
            y_train,
            spatial_blocks_train,
        )

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", sampler=sampler)
    study.optimize(objective, n_trials=n_trials)

    best_params = dict(study.best_params)
    best_model = XGBClassifier(
        **best_params,
        scale_pos_weight=base_spw,
        eval_metric="logloss",
        random_state=seed,
        n_jobs=2,
    )
    best_model.fit(X_train, y_train)
    best_params["scale_pos_weight"] = base_spw
    best_params["best_spatial_cv_pr_auc"] = round(float(study.best_value), 4)
    return best_model, best_params


def train_and_tune_lightgbm(
    X_train: np.ndarray,
    y_train: np.ndarray,
    spatial_blocks_train: np.ndarray,
    n_trials: int = 8,
    seed: int = settings.random_seed,
) -> Tuple[LGBMClassifier, Dict[str, Any]]:
    """Entrena y optimiza LightGBM (crecimiento leaf-wise) mediante Optuna."""

    def objective(trial: optuna.Trial) -> float:
        params = {
            "n_estimators": trial.suggest_int("n_estimators", 90, 210, step=30),
            "num_leaves": trial.suggest_int("num_leaves", 15, 45),
            "max_depth": trial.suggest_int("max_depth", 3, 8),
            "learning_rate": trial.suggest_float("learning_rate", 0.03, 0.14, log=True),
            "min_child_samples": trial.suggest_int("min_child_samples", 10, 30),
            "subsample": trial.suggest_float("subsample", 0.70, 0.95),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.65, 0.95),
            "reg_alpha": trial.suggest_float("reg_alpha", 0.01, 2.0, log=True),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.2, 4.0, log=True),
        }
        return _compute_spatial_cv_pr_auc(
            lambda: LGBMClassifier(
                **params,
                class_weight="balanced",
                random_state=seed,
                verbose=-1,
                n_jobs=2,
            ),
            X_train,
            y_train,
            spatial_blocks_train,
        )

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", sampler=sampler)
    study.optimize(objective, n_trials=n_trials)

    best_params = dict(study.best_params)
    best_model = LGBMClassifier(
        **best_params,
        class_weight="balanced",
        random_state=seed,
        verbose=-1,
        n_jobs=2,
    )
    best_model.fit(X_train, y_train)
    best_params["class_weight"] = "balanced"
    best_params["best_spatial_cv_pr_auc"] = round(float(study.best_value), 4)
    return best_model, best_params

