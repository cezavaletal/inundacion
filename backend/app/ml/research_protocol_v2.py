"""
Motor de Protocolo Científico v2 (SIPGI-IA) — Evidencia reproducible para el artículo.

Responde a la brecha de conocimiento documentada en `articulo/brecha_de_conocimiento.md`:
la superioridad de ML sobre AHP en el Perú solo se ha mostrado con validaciones aleatorias,
de cuenca única y reportando AUC. Este motor evalúa los seis modelos bajo cuatro experimentos:

E1. Validación cruzada ANIDADA por bloques espaciales con buffer de exclusión:
    - Bucle externo: un bloque espacial por pliegue; se excluyen del entrenamiento las celdas
      a menos de `buffer_deg` del bloque de prueba. Produce predicciones fuera de pliegue (OOF)
      para TODAS las celdas.
    - Bucle interno: Optuna TPE sobre leave-one-block-out (también con buffer) dentro del
      entrenamiento externo, maximizando AUC-PR. Ningún dato del bloque externo interviene
      en la selección de hiperparámetros.
E2. Validación temporal estricta Out-of-Time: preprocesamiento, ajuste de hiperparámetros y
    entrenamiento SOLO con años <= `oot_train_max_year`; evaluación en años >= `oot_test_min_year`.
E3. Transferencia multicuenca: dejar fuera una vertiente (Pacífico/Amazonas/Titicaca) y dejar
    fuera una cuenca, con hiperparámetros congelados del E1.
E4. Sensibilidad al muestreo negativo: mismos positivos con negativos FÁCILES (laderas lejanas),
    ALEATORIOS y DIFÍCILES (transición llanura-ladera) para cuantificar el efecto techo.

Para cada experimento se reportan métricas con IC Bootstrap estratificado, calibración
(Brier, descomposición de Murphy, ECE, pendiente/intercepto de calibración), pruebas pareadas
DeLong y McNemar con corrección de Holm, e I de Moran sobre residuos. Todos los parámetros de
entrenamiento, validación e hiperparámetros quedan registrados para la sección de Métodos.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
import optuna
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from xgboost import XGBClassifier

from app.config import FEATURE_COLUMNS
from app.ml.baseline_rules import RuleBasedSusceptibilityIndex
from app.ml.eda import compute_morans_i
from app.ml.hybrid_cnn_lstm import HybridCNNLSTMClassifier
from app.ml.hybrid_rf_xgb import SpatialStackedRFXGBHybrid
from app.ml.preprocessing import (
    GeospatialPreprocessor,
    build_spatiotemporal_tensors,
    compute_derived_hydrological_features,
)
from app.ml.statistical_tests import (
    compute_classification_metrics,
    delong_roc_test,
    mcnemar_paired_test,
)

optuna.logging.set_verbosity(optuna.logging.WARNING)

ENGINE_VERSION = "2.0.0"
DEG_TO_KM = 111.32

MODEL_ORDER: List[str] = [
    "RULE_BASELINE",
    "RANDOM_FOREST",
    "XGBOOST",
    "LIGHTGBM",
    "HYBRID_RF_XGB",
    "HYBRID_CNN_LSTM",
]
MODEL_LABELS: Dict[str, str] = {
    "RULE_BASELINE": "AHP (referencia)",
    "RANDOM_FOREST": "Random Forest",
    "XGBOOST": "XGBoost",
    "LIGHTGBM": "LightGBM",
    "HYBRID_RF_XGB": "Híbrido RF+XGB",
    "HYBRID_CNN_LSTM": "Híbrido 2D-CNN+LSTM",
}
TUNED_MODELS: List[str] = ["RANDOM_FOREST", "XGBOOST", "LIGHTGBM"]

# Espacios de búsqueda bayesiana (se documentan tal cual en la sección de Métodos).
# Formato: ("int", low, high, step) | ("float", low, high, log) | ("cat", [opciones])
SEARCH_SPACES: Dict[str, Dict[str, tuple]] = {
    "RANDOM_FOREST": {
        "n_estimators": ("int", 120, 320, 20),
        "max_depth": ("int", 4, 14, 1),
        "min_samples_split": ("int", 2, 14, 1),
        "min_samples_leaf": ("int", 1, 8, 1),
        "max_features": ("cat", ["sqrt", "log2", 0.6]),
    },
    "XGBOOST": {
        "n_estimators": ("int", 100, 320, 20),
        "max_depth": ("int", 3, 7, 1),
        "learning_rate": ("float", 0.02, 0.20, True),
        "subsample": ("float", 0.60, 0.95, False),
        "colsample_bytree": ("float", 0.60, 0.95, False),
        "min_child_weight": ("int", 1, 8, 1),
        "reg_alpha": ("float", 1e-3, 2.0, True),
        "reg_lambda": ("float", 0.5, 5.0, True),
    },
    "LIGHTGBM": {
        "n_estimators": ("int", 90, 330, 30),
        "num_leaves": ("int", 8, 48, 1),
        "max_depth": ("int", 3, 8, 1),
        "learning_rate": ("float", 0.02, 0.20, True),
        "min_child_samples": ("int", 5, 30, 1),
        "subsample": ("float", 0.60, 0.95, False),
        "colsample_bytree": ("float", 0.60, 0.95, False),
        "reg_alpha": ("float", 1e-3, 2.0, True),
        "reg_lambda": ("float", 0.2, 4.0, True),
    },
}

# Parámetros fijos (no optimizados) de cada estimador.
FIXED_PARAMS: Dict[str, Dict[str, Any]] = {
    "RANDOM_FOREST": {"class_weight": "balanced_subsample", "criterion": "gini", "bootstrap": True},
    "XGBOOST": {"objective": "binary:logistic", "eval_metric": "logloss", "tree_method": "hist",
                "scale_pos_weight": "n_neg / n_pos (calculado en cada partición de entrenamiento)"},
    "LIGHTGBM": {"objective": "binary", "class_weight": "balanced", "subsample_freq": 1,
                 "boosting_type": "gbdt"},
    "HYBRID_RF_XGB": {"level_1": "RF + XGBoost con los hiperparámetros optimizados del mismo pliegue",
                      "level_1_oof": "leave-one-block-out interno sobre los bloques de entrenamiento",
                      "meta_learner": "Regresión logística L2", "meta_C": 1.2,
                      "meta_class_weight": "balanced", "meta_features": 11},
    "HYBRID_CNN_LSTM": {"cnn_input": "parches 5x5x5 (elevación, pendiente, TWI, dist. río, LULC)",
                        "cnn": "2 x [Conv2d 3x3 + BatchNorm2d + GELU] + AdaptiveAvgPool2d",
                        "lstm_input": "15 días x 3 (lluvia diaria, acumulada, API k=0,85)",
                        "lstm_hidden": 24, "attention": "softmax temporal aditiva",
                        "fusion_mlp": "48-20-1, BatchNorm1d, Dropout",
                        "loss": "BCEWithLogitsLoss ponderada (pos_weight = n_neg / n_pos)",
                        "optimizer": "AdamW", "scheduler": "CosineAnnealingLR"},
    "RULE_BASELINE": {"method": "AHP (Saaty)", "weights": {
        "slope_deg": 0.20, "dist_river_m": 0.20, "precip_max_24h_mm": 0.20,
        "twi": 0.18, "geomorph_suscept_index": 0.12, "lulc_runoff_coeff": 0.10},
        "consistency_ratio": 0.034, "trained": False},
}


@dataclass
class ProtocolConfig:
    """Parámetros completos del protocolo. Todo lo que aquí figura se exporta para el artículo."""

    seed: int = 42
    buffer_deg: float = 0.015
    n_optuna_trials: int = 15
    optuna_metric: str = "AUC-PR"
    n_bootstraps: int = 1000
    decision_threshold: float = 0.50
    ahp_threshold: float = 0.52
    calibration_bins: int = 10
    moran_k_neighbors: int = 8
    oot_train_max_year: Optional[int] = 2021
    oot_test_min_year: Optional[int] = 2023
    cnn_epochs: int = 42
    cnn_batch_size: int = 48
    cnn_learning_rate: float = 0.0045
    cnn_weight_decay: float = 1e-3
    cnn_dropout: float = 0.22
    include_cnn_lstm: bool = True
    run_spatial_cv: bool = True
    run_out_of_time: bool = True
    run_transfer: bool = True
    run_negative_sampling: bool = True
    transfer_groupings: Tuple[str, ...] = ("watershed_region", "basin_name")
    negative_sampling_models: Tuple[str, ...] = ("RULE_BASELINE", "RANDOM_FOREST", "XGBOOST", "LIGHTGBM")
    alpha: float = 0.05

    @property
    def buffer_km(self) -> float:
        return round(self.buffer_deg * DEG_TO_KM, 3)

    def threshold(self, model_key: str) -> float:
        return self.ahp_threshold if model_key == "RULE_BASELINE" else self.decision_threshold

    def models(self) -> List[str]:
        return [m for m in MODEL_ORDER if self.include_cnn_lstm or m != "HYBRID_CNN_LSTM"]


ProgressFn = Callable[[float, str], None]


def _noop_progress(_frac: float, _msg: str) -> None:
    return None


# =============================================================================
# Utilidades de partición espacial
# =============================================================================
def buffered_group_splits(
    groups: np.ndarray,
    coords: np.ndarray,
    buffer_deg: float,
    candidate_idx: Optional[np.ndarray] = None,
) -> List[Dict[str, Any]]:
    """
    Leave-one-group-out con zona de exclusión: para cada grupo de prueba se retiran del
    entrenamiento las celdas situadas a menos de `buffer_deg` de cualquier celda de prueba.
    `candidate_idx` restringe la partición a un subconjunto (bucle interno).
    """
    idx_all = np.arange(len(groups)) if candidate_idx is None else np.asarray(candidate_idx)
    g = np.asarray(groups)[idx_all]
    out: List[Dict[str, Any]] = []
    for grp in pd.unique(g):
        te = idx_all[g == grp]
        tr_cand = idx_all[g != grp]
        removed = 0
        if buffer_deg > 0 and len(te) and len(tr_cand):
            d = np.full(len(tr_cand), np.inf)
            te_xy = coords[te]
            for start in range(0, len(tr_cand), 512):
                chunk = coords[tr_cand[start:start + 512]]
                diff = chunk[:, None, :] - te_xy[None, :, :]
                d[start:start + 512] = np.sqrt((diff ** 2).sum(-1)).min(1)
            keep = d >= buffer_deg
            removed = int((~keep).sum())
            tr_cand = tr_cand[keep]
        out.append({"group": grp, "train_idx": tr_cand, "test_idx": te, "removed_by_buffer": removed})
    return out


# =============================================================================
# Construcción de estimadores y búsqueda bayesiana
# =============================================================================
def _suggest(trial: optuna.Trial, name: str, spec: tuple) -> Any:
    kind = spec[0]
    if kind == "int":
        return trial.suggest_int(name, spec[1], spec[2], step=spec[3])
    if kind == "float":
        return trial.suggest_float(name, spec[1], spec[2], log=bool(spec[3]))
    return trial.suggest_categorical(name, spec[1])


def make_estimator(model_key: str, params: Dict[str, Any], y_train: np.ndarray, seed: int):
    spw = float(max(1, int((y_train == 0).sum())) / max(1, int((y_train == 1).sum())))
    if model_key == "RANDOM_FOREST":
        return RandomForestClassifier(**params, class_weight="balanced_subsample",
                                      random_state=seed, n_jobs=-1)
    if model_key == "XGBOOST":
        return XGBClassifier(**params, scale_pos_weight=spw, eval_metric="logloss",
                             tree_method="hist", random_state=seed, n_jobs=4)
    if model_key == "LIGHTGBM":
        return LGBMClassifier(**params, class_weight="balanced", subsample_freq=1,
                              random_state=seed, verbose=-1, n_jobs=4)
    raise ValueError(model_key)


def tune_hyperparameters(
    model_key: str,
    X: np.ndarray,
    y: np.ndarray,
    inner_splits: List[Dict[str, Any]],
    cfg: ProtocolConfig,
) -> Dict[str, Any]:
    """Optuna TPE maximizando la AUC-PR media sobre los pliegues espaciales internos."""
    space = SEARCH_SPACES[model_key]
    usable = [s for s in inner_splits
              if len(s["train_idx"]) >= 10 and len(np.unique(y[s["test_idx"]])) == 2
              and len(np.unique(y[s["train_idx"]])) == 2]

    def objective(trial: optuna.Trial) -> float:
        params = {k: _suggest(trial, k, spec) for k, spec in space.items()}
        scores = []
        for s in usable:
            est = make_estimator(model_key, params, y[s["train_idx"]], cfg.seed)
            est.fit(X[s["train_idx"]], y[s["train_idx"]])
            p = est.predict_proba(X[s["test_idx"]])[:, 1]
            scores.append(average_precision_score(y[s["test_idx"]], p))
        return float(np.mean(scores)) if scores else 0.0

    study = optuna.create_study(direction="maximize",
                                sampler=optuna.samplers.TPESampler(seed=cfg.seed))
    study.optimize(objective, n_trials=cfg.n_optuna_trials)
    return {
        "best_params": dict(study.best_params),
        "best_inner_score": round(float(study.best_value), 4),
        "inner_folds_used": len(usable),
        "trials": [{"trial": t.number, "score": None if t.value is None else round(float(t.value), 4),
                    **t.params} for t in study.trials],
    }


def consolidate_params(per_fold: List[Dict[str, Any]], model_key: str) -> Dict[str, Any]:
    """Mediana (numéricos) o moda (categóricos) de los mejores hiperparámetros por pliegue."""
    if not per_fold:
        return {}
    out: Dict[str, Any] = {}
    for name, spec in SEARCH_SPACES[model_key].items():
        vals = [p[name] for p in per_fold if name in p]
        if not vals:
            continue
        if spec[0] == "cat":
            out[name] = pd.Series([str(v) for v in vals]).mode().iloc[0]
            for opt in spec[1]:
                if str(opt) == out[name]:
                    out[name] = opt
        elif spec[0] == "int":
            out[name] = int(round(float(np.median(vals))))
        else:
            out[name] = round(float(np.median(vals)), 5)
    return out


# =============================================================================
# Entrenamiento de un pliegue (los seis modelos sobre exactamente las mismas celdas)
# =============================================================================
def train_and_predict_fold(
    df: pd.DataFrame,
    tr_idx: np.ndarray,
    te_idx: np.ndarray,
    cfg: ProtocolConfig,
    models: Sequence[str],
    frozen_params: Optional[Dict[str, Dict[str, Any]]] = None,
    inner_group_col: str = "spatial_block",
    progress: ProgressFn = _noop_progress,
    progress_span: Tuple[float, float] = (0.0, 1.0),
) -> Dict[str, Any]:
    y = df["flood_event_target"].astype(int).values
    coords = df[["center_lat", "center_lon"]].astype(float).values
    df_tr, df_te = df.iloc[tr_idx], df.iloc[te_idx]
    y_tr = y[tr_idx]

    prep = GeospatialPreprocessor()
    X_tr = prep.fit_transform(df_tr)
    X_te = prep.transform(df_te)

    groups_tr = df_tr[inner_group_col].astype(str).values
    inner = buffered_group_splits(groups_tr, coords[tr_idx], cfg.buffer_deg)

    probs: Dict[str, np.ndarray] = {}
    params_used: Dict[str, Dict[str, Any]] = {}
    tuning: Dict[str, Dict[str, Any]] = {}
    extras: Dict[str, Any] = {"n_inner_folds": len(inner)}
    lo, hi = progress_span
    steps = max(1, len(models))

    for i, m in enumerate(models):
        progress(lo + (hi - lo) * i / steps, f"{MODEL_LABELS[m]}")
        if m == "RULE_BASELINE":
            probs[m] = RuleBasedSusceptibilityIndex().predict_proba(df_te)[:, 1]
            params_used[m] = {"weights": FIXED_PARAMS[m]["weights"]}
        elif m in TUNED_MODELS:
            if frozen_params and m in frozen_params:
                best = dict(frozen_params[m])
            else:
                res = tune_hyperparameters(m, X_tr, y_tr, inner, cfg)
                best = res["best_params"]
                tuning[m] = res
            est = make_estimator(m, best, y_tr, cfg.seed).fit(X_tr, y_tr)
            probs[m] = est.predict_proba(X_te)[:, 1]
            params_used[m] = best
        elif m == "HYBRID_RF_XGB":
            rf_p = params_used.get("RANDOM_FOREST") or (frozen_params or {}).get("RANDOM_FOREST")
            xgb_p = params_used.get("XGBOOST") or (frozen_params or {}).get("XGBOOST")
            hyb = SpatialStackedRFXGBHybrid(rf_params=rf_p, xgb_params=xgb_p, random_state=cfg.seed)
            hyb.fit(X_tr, y_tr, spatial_blocks=groups_tr)
            probs[m] = hyb.predict_proba(X_te)[:, 1]
            meta = hyb.get_architecture_metadata()
            params_used[m] = {"rf_params": hyb.rf_params, "xgb_params": hyb.xgb_params,
                              "meta_C": hyb.meta_c, "meta_coefficients": meta["meta_features"],
                              "meta_intercept": meta["meta_intercept"]}
        elif m == "HYBRID_CNN_LSTM":
            sp, tm, tb = build_spatiotemporal_tensors(df, prep)
            net = HybridCNNLSTMClassifier(epochs=cfg.cnn_epochs, batch_size=cfg.cnn_batch_size,
                                          learning_rate=cfg.cnn_learning_rate,
                                          weight_decay=cfg.cnn_weight_decay,
                                          dropout=cfg.cnn_dropout, seed=cfg.seed)
            net.fit(sp[tr_idx], tm[tr_idx], tb[tr_idx], y_tr)
            probs[m] = net.predict_proba(sp[te_idx], tm[te_idx], tb[te_idx])[:, 1]
            params_used[m] = {"epochs": cfg.cnn_epochs, "batch_size": cfg.cnn_batch_size,
                              "learning_rate": cfg.cnn_learning_rate,
                              "weight_decay": cfg.cnn_weight_decay, "dropout": cfg.cnn_dropout}
            extras["cnn_attention_15d"] = net.mean_temporal_attention_
    return {"probs": probs, "params": params_used, "tuning": tuning, "extras": extras}


# =============================================================================
# Estadística: bootstrap, calibración, pruebas pareadas con Holm
# =============================================================================
def _point_metrics(y: np.ndarray, p: np.ndarray, thr: float) -> Dict[str, float]:
    yh = (p >= thr).astype(int)
    tp = float(((y == 1) & (yh == 1)).sum()); tn = float(((y == 0) & (yh == 0)).sum())
    fp = float(((y == 0) & (yh == 1)).sum()); fn = float(((y == 1) & (yh == 0)).sum())
    prec = tp / max(1.0, tp + fp); rec = tp / max(1.0, tp + fn)
    return {
        "accuracy": (tp + tn) / max(1.0, len(y)), "precision": prec, "recall": rec,
        "specificity": tn / max(1.0, tn + fp), "f1_score": 2 * prec * rec / max(1e-9, prec + rec),
        "roc_auc": float(roc_auc_score(y, p)), "pr_auc": float(average_precision_score(y, p)),
        "brier_score": float(np.mean((p - y) ** 2)),
    }


def stratified_bootstrap_ci(y: np.ndarray, p: np.ndarray, cfg: ProtocolConfig, thr: float) -> Dict[str, Dict[str, float]]:
    rng = np.random.default_rng(cfg.seed)
    pos, neg = np.where(y == 1)[0], np.where(y == 0)[0]
    samples: Dict[str, List[float]] = {}
    for _ in range(cfg.n_bootstraps):
        b = np.concatenate([rng.choice(pos, len(pos)), rng.choice(neg, len(neg))])
        for k, v in _point_metrics(y[b], p[b], thr).items():
            samples.setdefault(k, []).append(v)
    return {k: {"ci95_lower": round(float(np.percentile(v, 2.5)), 4),
                "ci95_upper": round(float(np.percentile(v, 97.5)), 4),
                "std_error": round(float(np.std(v, ddof=1)), 4)} for k, v in samples.items()}


def calibration_diagnostics(y: np.ndarray, p: np.ndarray, n_bins: int = 10) -> Dict[str, Any]:
    """Brier + descomposición de Murphy, ECE/MCE, pendiente e intercepto de calibración."""
    p = np.clip(p, 1e-6, 1 - 1e-6)
    bins = np.linspace(0, 1, n_bins + 1)
    ids = np.clip(np.digitize(p, bins[1:-1]), 0, n_bins - 1)
    base = y.mean()
    rel = res = ece = mce = 0.0
    table = []
    for b in range(n_bins):
        mask = ids == b
        if not mask.any():
            continue
        w = mask.mean(); conf = p[mask].mean(); obs = y[mask].mean()
        rel += w * (conf - obs) ** 2; res += w * (obs - base) ** 2
        ece += w * abs(conf - obs); mce = max(mce, abs(conf - obs))
        table.append({"bin": b + 1, "n": int(mask.sum()), "mean_predicted": round(float(conf), 4),
                      "observed_frequency": round(float(obs), 4)})
    logit = np.log(p / (1 - p)).reshape(-1, 1)
    try:
        lr = LogisticRegression(C=1e6, max_iter=1000).fit(logit, y)
        slope, intercept = float(lr.coef_[0][0]), float(lr.intercept_[0])
    except Exception:
        slope, intercept = float("nan"), float("nan")
    return {
        "brier_score": round(float(np.mean((p - y) ** 2)), 4),
        "brier_reliability": round(float(rel), 4),
        "brier_resolution": round(float(res), 4),
        "brier_uncertainty": round(float(base * (1 - base)), 4),
        "ece": round(float(ece), 4), "mce": round(float(mce), 4),
        "calibration_slope": round(slope, 4), "calibration_intercept": round(intercept, 4),
        "reliability_table": table,
    }


def holm_correction(p_values: List[float]) -> List[float]:
    m = len(p_values)
    order = np.argsort(p_values)
    adj = np.empty(m)
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p_values[idx]))
        adj[idx] = running
    return adj.tolist()


def evaluate_predictions(
    y: np.ndarray,
    probs: Dict[str, np.ndarray],
    cfg: ProtocolConfig,
    coords: Optional[np.ndarray] = None,
    with_bootstrap: bool = True,
) -> Dict[str, Any]:
    """Métricas, IC95, calibración, Moran de residuos y pruebas pareadas (Holm) sobre un mismo conjunto."""
    models = [m for m in MODEL_ORDER if m in probs]
    per_model: Dict[str, Any] = {}
    single_class = len(np.unique(y)) < 2
    for m in models:
        p = np.asarray(probs[m], dtype=float)
        if single_class:
            yh = (p >= cfg.threshold(m)).astype(int)
            per_model[m] = {"metrics": {"accuracy": round(float((yh == y).mean()), 4),
                                        "recall": None, "roc_auc": None, "single_class": True}}
            continue
        met = compute_classification_metrics(y, p, threshold=cfg.threshold(m))
        entry: Dict[str, Any] = {
            "metrics": {k: met[k] for k in ("accuracy", "precision", "recall", "specificity",
                                             "f1_score", "roc_auc", "pr_auc", "brier_score")},
            "confusion_matrix": met["confusion_matrix"],
            "roc_curve": met["roc_curve"], "pr_curve": met["pr_curve"],
            "calibration": calibration_diagnostics(y, p, cfg.calibration_bins),
        }
        if with_bootstrap and cfg.n_bootstraps > 0:
            entry["bootstrap_ci95"] = stratified_bootstrap_ci(y, p, cfg, cfg.threshold(m))
        if coords is not None and len(y) >= 10:
            entry["residual_morans_i"] = compute_morans_i(coords, y - p, k_neighbors=cfg.moran_k_neighbors)
        per_model[m] = entry

    pairwise: List[Dict[str, Any]] = []
    if not single_class:
        for i, a in enumerate(models):
            for b in models[i + 1:]:
                pa, pb = probs[a], probs[b]
                dl = delong_roc_test(y, pa, pb)
                mc = mcnemar_paired_test(y, (pa >= cfg.threshold(a)).astype(int),
                                         (pb >= cfg.threshold(b)).astype(int))
                pairwise.append({"model_a": a, "model_b": b, "vs_baseline": "RULE_BASELINE" in (a, b),
                                 "delta_auc": dl["delta_auc"], "delong_z": dl["z_statistic"],
                                 "delong_p": dl["p_value"],
                                 "mcnemar_n10": mc["a_correct_b_wrong_n10"],
                                 "mcnemar_n01": mc["a_wrong_b_correct_n01"],
                                 "mcnemar_chi2": mc["statistic_chi2"], "mcnemar_p": mc["p_value"]})
        for fam in (True, False):
            rows = [r for r in pairwise if r["vs_baseline"] == fam]
            if not rows:
                continue
            for key in ("delong_p", "mcnemar_p"):
                adj = holm_correction([r[key] for r in rows])
                for r, v in zip(rows, adj):
                    r[key + "_holm"] = round(float(v), 6)
                    r[key.replace("_p", "") + "_significant"] = bool(v < cfg.alpha)
    return {"n": int(len(y)), "prevalence": round(float(np.mean(y)), 4),
            "per_model": per_model, "pairwise": pairwise}


# =============================================================================
# Experimentos
# =============================================================================
def run_spatial_nested_cv(df: pd.DataFrame, cfg: ProtocolConfig, progress: ProgressFn) -> Dict[str, Any]:
    y = df["flood_event_target"].astype(int).values
    coords = df[["center_lat", "center_lon"]].astype(float).values
    models = cfg.models()
    outer = buffered_group_splits(df["spatial_block"].astype(str).values, coords, cfg.buffer_deg)
    oof = {m: np.full(len(df), np.nan) for m in models}
    folds: List[Dict[str, Any]] = []
    best_by_model: Dict[str, List[Dict[str, Any]]] = {m: [] for m in TUNED_MODELS}
    attention: List[List[float]] = []

    for k, s in enumerate(outer):
        span = (k / len(outer), (k + 1) / len(outer))
        res = train_and_predict_fold(
            df, s["train_idx"], s["test_idx"], cfg, models,
            progress=lambda f, msg, k=k: progress(f, f"E1 · pliegue {k + 1}/{len(outer)} · {msg}"),
            progress_span=span,
        )
        te = s["test_idx"]
        for m in models:
            oof[m][te] = res["probs"][m]
        for m in TUNED_MODELS:
            if m in res["params"]:
                best_by_model[m].append(res["params"][m])
        if "cnn_attention_15d" in res["extras"]:
            attention.append(res["extras"]["cnn_attention_15d"])
        fold_metrics = {}
        for m in models:
            if len(np.unique(y[te])) == 2:
                pm = _point_metrics(y[te], res["probs"][m], cfg.threshold(m))
                fold_metrics[m] = {k2: round(v, 4) for k2, v in pm.items()}
        folds.append({
            "fold": k + 1, "spatial_block": str(s["group"]),
            "basins": sorted(df.iloc[te]["basin_name"].astype(str).unique().tolist()),
            "n_train": int(len(s["train_idx"])), "n_removed_by_buffer": s["removed_by_buffer"],
            "n_test": int(len(te)), "test_prevalence": round(float(y[te].mean()), 4),
            "n_inner_folds": res["extras"]["n_inner_folds"],
            "best_params": res["params"],
            "inner_best_score": {m: v["best_inner_score"] for m, v in res["tuning"].items()},
            "optuna_trials": {m: v["trials"] for m, v in res["tuning"].items()},
            "metrics": fold_metrics,
        })

    evaluation = evaluate_predictions(y, oof, cfg, coords=coords)
    stability = {}
    for m in models:
        f1s = [f["metrics"][m]["f1_score"] for f in folds if m in f["metrics"]]
        if f1s:
            mu, sd = float(np.mean(f1s)), float(np.std(f1s, ddof=1)) if len(f1s) > 1 else 0.0
            stability[m] = {"mean_f1": round(mu, 4), "sd_f1": round(sd, 4),
                            "cv_f1_pct": round(100 * sd / mu, 2) if mu else None}
    consolidated = {m: consolidate_params(best_by_model[m], m) for m in TUNED_MODELS if best_by_model[m]}
    return {
        "description": "Validación cruzada anidada por bloques espaciales con buffer (OOF de todas las celdas)",
        "n_outer_folds": len(outer), "folds": folds, "evaluation": evaluation,
        "block_stability": stability, "consolidated_hyperparameters": consolidated,
        "cnn_attention_mean_15d": np.round(np.mean(attention, axis=0), 4).tolist() if attention else None,
        "oof_predictions": {m: np.round(v, 5).tolist() for m, v in oof.items()},
    }


def run_out_of_time(df: pd.DataFrame, cfg: ProtocolConfig, progress: ProgressFn) -> Dict[str, Any]:
    years = df["obs_year"].astype(int).values
    tr = np.where(years <= cfg.oot_train_max_year)[0]
    te = np.where(years >= cfg.oot_test_min_year)[0]
    y = df["flood_event_target"].astype(int).values
    if len(tr) < 30 or len(te) < 30 or len(np.unique(y[tr])) < 2:
        return {"skipped": True,
                "reason": (f"Años disponibles {sorted(set(years.tolist()))}: no hay datos suficientes "
                           f"para entrenar <= {cfg.oot_train_max_year} y probar >= {cfg.oot_test_min_year}.")}
    res = train_and_predict_fold(df, tr, te, cfg, cfg.models(),
                                 progress=lambda f, msg: progress(f, f"E2 Out-of-Time · {msg}"))
    coords = df[["center_lat", "center_lon"]].astype(float).values[te]
    return {
        "description": "Entrenamiento y ajuste con años <= corte; evaluación en años >= inicio de prueba",
        "train_years": sorted(set(years[tr].tolist())), "test_years": sorted(set(years[te].tolist())),
        "n_train": int(len(tr)), "n_test": int(len(te)),
        "best_params": res["params"],
        "inner_best_score": {m: v["best_inner_score"] for m, v in res["tuning"].items()},
        "evaluation": evaluate_predictions(y[te], res["probs"], cfg, coords=coords),
    }


def run_transfer(df: pd.DataFrame, cfg: ProtocolConfig, frozen: Dict[str, Dict[str, Any]],
                 progress: ProgressFn) -> Dict[str, Any]:
    y = df["flood_event_target"].astype(int).values
    coords = df[["center_lat", "center_lon"]].astype(float).values
    out: Dict[str, Any] = {"frozen_hyperparameters": frozen}
    groupings = [g for g in cfg.transfer_groupings if g in df.columns and df[g].nunique() >= 2]
    for gi, gcol in enumerate(groupings):
        splits = buffered_group_splits(df[gcol].astype(str).values, coords, cfg.buffer_deg)
        oof = {m: np.full(len(df), np.nan) for m in cfg.models()}
        rows = []
        for k, s in enumerate(splits):
            if len(np.unique(y[s["train_idx"]])) < 2:
                continue
            frac0 = (gi + k / len(splits)) / len(groupings)
            res = train_and_predict_fold(
                df, s["train_idx"], s["test_idx"], cfg, cfg.models(), frozen_params=frozen,
                progress=lambda f, msg, g=s["group"]: progress(f, f"E3 · fuera: {g} · {msg}"),
                progress_span=(frac0, frac0 + 1 / (len(groupings) * len(splits))),
            )
            te = s["test_idx"]
            row = {"held_out": str(s["group"]), "n_train": int(len(s["train_idx"])),
                   "n_test": int(len(te)), "test_prevalence": round(float(y[te].mean()), 4)}
            for m in cfg.models():
                oof[m][te] = res["probs"][m]
                if len(np.unique(y[te])) == 2:
                    pm = _point_metrics(y[te], res["probs"][m], cfg.threshold(m))
                    row[m] = {k2: round(v, 4) for k2, v in pm.items()}
                else:
                    yh = (res["probs"][m] >= cfg.threshold(m)).astype(int)
                    row[m] = {"accuracy": round(float((yh == y[te]).mean()), 4), "roc_auc": None}
            rows.append(row)
        valid = ~np.isnan(oof[cfg.models()[0]])
        out[gcol] = {
            "n_groups": len(splits), "per_group": rows,
            "pooled": evaluate_predictions(y[valid], {m: v[valid] for m, v in oof.items()}, cfg,
                                           coords=None, with_bootstrap=True),
        }
    return out


def build_negative_scenarios(df: pd.DataFrame, seed: int) -> Dict[str, np.ndarray]:
    """Devuelve índices (todos los positivos + mitad de negativos) para tres esquemas de muestreo."""
    y = df["flood_event_target"].astype(int).values
    pos, neg = np.where(y == 1)[0], np.where(y == 0)[0]
    n_k = len(neg) // 2
    sub = df.iloc[neg]
    easiness = (sub["dist_river_m"].rank(pct=True) + sub["slope_deg"].rank(pct=True)
                + (-sub["twi"]).rank(pct=True)).values / 3.0
    order = np.argsort(easiness)
    rng = np.random.default_rng(seed)
    return {
        "FACIL (laderas lejanas)": np.sort(np.concatenate([pos, neg[order[-n_k:]]])),
        "ALEATORIO": np.sort(np.concatenate([pos, rng.choice(neg, n_k, replace=False)])),
        "DIFICIL (transicion llanura-ladera)": np.sort(np.concatenate([pos, neg[order[:n_k]]])),
    }


def run_negative_sampling(df: pd.DataFrame, cfg: ProtocolConfig, frozen: Dict[str, Dict[str, Any]],
                          progress: ProgressFn) -> Dict[str, Any]:
    scenarios = build_negative_scenarios(df, cfg.seed)
    models = [m for m in cfg.negative_sampling_models if m in cfg.models()]
    y_full = df["flood_event_target"].astype(int).values
    out: Dict[str, Any] = {"frozen_hyperparameters": frozen, "models": models, "scenarios": {}}
    for si, (name, idx) in enumerate(scenarios.items()):
        sub = df.iloc[idx].reset_index(drop=True)
        y = sub["flood_event_target"].astype(int).values
        coords = sub[["center_lat", "center_lon"]].astype(float).values
        splits = buffered_group_splits(sub["spatial_block"].astype(str).values, coords, cfg.buffer_deg)
        oof = {m: np.full(len(sub), np.nan) for m in models}
        for k, s in enumerate(splits):
            if len(np.unique(y[s["train_idx"]])) < 2:
                continue
            frac0 = (si + k / len(splits)) / len(scenarios)
            res = train_and_predict_fold(
                sub, s["train_idx"], s["test_idx"], cfg, models, frozen_params=frozen,
                progress=lambda f, msg, n=name: progress(f, f"E4 · {n} · {msg}"),
                progress_span=(frac0, frac0 + 1 / (len(scenarios) * len(splits))),
            )
            for m in models:
                oof[m][s["test_idx"]] = res["probs"][m]
        neg_rows = sub[y == 0]
        pos_rows = df[y_full == 1]
        out["scenarios"][name] = {
            "n": int(len(sub)), "n_negatives": int((y == 0).sum()),
            "negatives_profile": {
                "slope_deg_range": [round(float(neg_rows["slope_deg"].min()), 2), round(float(neg_rows["slope_deg"].max()), 2)],
                "slope_deg_mean": round(float(neg_rows["slope_deg"].mean()), 2),
                "dist_river_m_mean": round(float(neg_rows["dist_river_m"].mean()), 1),
            },
            "positives_profile": {
                "slope_deg_mean": round(float(pos_rows["slope_deg"].mean()), 2),
                "dist_river_m_mean": round(float(pos_rows["dist_river_m"].mean()), 1),
            },
            "evaluation": evaluate_predictions(y, oof, cfg, coords=None, with_bootstrap=False),
        }
    return out


# =============================================================================
# Orquestación, trazabilidad y exportación
# =============================================================================
def _dataset_fingerprint(df: pd.DataFrame) -> str:
    cols = [c for c in df.columns if c != "geometry"]
    payload = df[cols].to_csv(index=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _software_versions() -> Dict[str, str]:
    import lightgbm, scipy, shap, sklearn, torch, xgboost  # noqa: E401
    return {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
            "scikit-learn": sklearn.__version__, "xgboost": xgboost.__version__,
            "lightgbm": lightgbm.__version__, "torch": torch.__version__, "optuna": optuna.__version__,
            "scipy": scipy.__version__, "shap": shap.__version__, "platform": platform.platform()}


def prepare_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    required = set(FEATURE_COLUMNS) | {"flood_event_target", "spatial_block", "center_lat", "center_lon"}
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"Faltan columnas requeridas por el protocolo: {missing}")
    out = compute_derived_hydrological_features(df.copy()).reset_index(drop=True)
    out["flood_event_target"] = out["flood_event_target"].astype(int)
    if "basin_name" not in out.columns:
        out["basin_name"] = "SIN_CUENCA"
    if "basin_code" not in out.columns:
        out["basin_code"] = out["basin_name"]
    return out


def run_research_protocol(
    df_raw: pd.DataFrame,
    cfg: Optional[ProtocolConfig] = None,
    data_origin: str = "DESCONOCIDO",
    dataset_name: str = "dataset",
    progress: ProgressFn = _noop_progress,
) -> Dict[str, Any]:
    cfg = cfg or ProtocolConfig()
    t0 = time.time()
    df = prepare_dataframe(df_raw)
    y = df["flood_event_target"].values
    results: Dict[str, Any] = {
        "engine_version": ENGINE_VERSION,
        "run_id": datetime.now(timezone.utc).strftime("PROT2-%Y%m%dT%H%M%SZ"),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "config": {**asdict(cfg), "buffer_km": cfg.buffer_km, "models": cfg.models()},
        "dataset": {
            "name": dataset_name, "data_origin": data_origin, "sha256": _dataset_fingerprint(df_raw),
            "n_cells": int(len(df)), "n_positive": int(y.sum()), "n_negative": int((y == 0).sum()),
            "prevalence": round(float(y.mean()), 4), "n_features": len(FEATURE_COLUMNS),
            "features": list(FEATURE_COLUMNS),
            "n_basins": int(df["basin_name"].nunique()),
            "basins": sorted(df["basin_name"].astype(str).unique().tolist()),
            "n_spatial_blocks": int(df["spatial_block"].nunique()),
            "watershed_regions": sorted(df["watershed_region"].astype(str).unique().tolist())
            if "watershed_region" in df.columns else [],
            "years": sorted(df["obs_year"].astype(int).unique().tolist()) if "obs_year" in df.columns else [],
        },
        "search_spaces": {m: {k: list(v) if not isinstance(v, list) else v for k, v in s.items()}
                          for m, s in SEARCH_SPACES.items()},
        "fixed_params": FIXED_PARAMS,
        "software": _software_versions(),
        "experiments": {},
    }
    plan = [("spatial_cv", cfg.run_spatial_cv), ("out_of_time", cfg.run_out_of_time and "obs_year" in df.columns),
            ("transfer", cfg.run_transfer), ("negative_sampling", cfg.run_negative_sampling)]
    active = [p for p, on in plan if on]
    weights = {"spatial_cv": 0.45, "out_of_time": 0.15, "transfer": 0.25, "negative_sampling": 0.15}
    total_w = sum(weights[a] for a in active) or 1.0
    done = 0.0

    def sub_progress(name: str) -> ProgressFn:
        start = done
        return lambda f, msg: progress(min(0.999, (start + weights[name] * f) / total_w), msg)

    frozen: Dict[str, Dict[str, Any]] = {}
    if "spatial_cv" in active:
        e1 = run_spatial_nested_cv(df, cfg, sub_progress("spatial_cv"))
        results["experiments"]["spatial_cv"] = e1
        frozen = e1["consolidated_hyperparameters"]
        done += weights["spatial_cv"]
    if not frozen:
        frozen = {"RANDOM_FOREST": {"n_estimators": 200, "max_depth": 9, "min_samples_split": 5,
                                    "min_samples_leaf": 2, "max_features": "sqrt"},
                  "XGBOOST": {"n_estimators": 180, "max_depth": 5, "learning_rate": 0.06, "subsample": 0.85,
                              "colsample_bytree": 0.8, "min_child_weight": 2, "reg_alpha": 0.1, "reg_lambda": 1.5},
                  "LIGHTGBM": {"n_estimators": 180, "num_leaves": 24, "max_depth": 6, "learning_rate": 0.06,
                               "min_child_samples": 15, "subsample": 0.85, "colsample_bytree": 0.8,
                               "reg_alpha": 0.1, "reg_lambda": 1.0}}
    if "out_of_time" in active:
        results["experiments"]["out_of_time"] = run_out_of_time(df, cfg, sub_progress("out_of_time"))
        done += weights["out_of_time"]
    if "transfer" in active:
        results["experiments"]["transfer"] = run_transfer(df, cfg, frozen, sub_progress("transfer"))
        done += weights["transfer"]
    if "negative_sampling" in active:
        results["experiments"]["negative_sampling"] = run_negative_sampling(
            df, cfg, frozen, sub_progress("negative_sampling"))
        done += weights["negative_sampling"]
    results["runtime_seconds"] = round(time.time() - t0, 1)
    progress(1.0, "Protocolo completado")
    return results


# ----------------------------------------------------------------------------- tablas
def _fmt_ci(entry: Dict[str, Any], key: str) -> str:
    v = entry["metrics"].get(key)
    ci = entry.get("bootstrap_ci95", {}).get(key)
    if v is None:
        return "—"
    return f"{v:.4f} [{ci['ci95_lower']:.3f}–{ci['ci95_upper']:.3f}]" if ci else f"{v:.4f}"


def metrics_table(evaluation: Dict[str, Any], extra: Optional[Dict[str, Dict[str, Any]]] = None) -> pd.DataFrame:
    rows = []
    for m in MODEL_ORDER:
        e = evaluation["per_model"].get(m)
        if not e or e["metrics"].get("single_class"):
            continue
        mt, cal = e["metrics"], e.get("calibration", {})
        row = {"Modelo": MODEL_LABELS[m], "Exactitud": mt["accuracy"], "Precisión": mt["precision"],
               "Recall": mt["recall"], "Especificidad": mt["specificity"],
               "F1 [IC95]": _fmt_ci(e, "f1_score"), "AUC-ROC [IC95]": _fmt_ci(e, "roc_auc"),
               "AUC-PR": mt["pr_auc"], "Brier [IC95]": _fmt_ci(e, "brier_score"),
               "ECE": cal.get("ece"), "Pend. calib.": cal.get("calibration_slope"),
               "FN": e["confusion_matrix"]["fn"], "FP": e["confusion_matrix"]["fp"]}
        if "residual_morans_i" in e:
            mi = e["residual_morans_i"]
            row["I Moran res. (p)"] = f"{mi['morans_i']:.3f} ({mi['p_value']:.3f})"
        if extra and m in extra:
            row.update(extra[m])
        rows.append(row)
    return pd.DataFrame(rows)


def pairwise_table(evaluation: Dict[str, Any], only_baseline: bool = False) -> pd.DataFrame:
    rows = []
    for r in evaluation.get("pairwise", []):
        if only_baseline and not r["vs_baseline"]:
            continue
        a, b = r["model_a"], r["model_b"]
        sign = 1
        if only_baseline and a == "RULE_BASELINE":
            a, b, sign = b, a, -1
        rows.append({"Modelo A": MODEL_LABELS[a], "Modelo B": MODEL_LABELS[b],
                     "ΔAUC (A−B)": round(sign * r["delta_auc"], 4), "Z DeLong": round(sign * r["delong_z"], 3),
                     "p DeLong": r["delong_p"], "p DeLong (Holm)": r.get("delong_p_holm"),
                     "n10/n01": f"{r['mcnemar_n10']}/{r['mcnemar_n01']}" if sign == 1 else f"{r['mcnemar_n01']}/{r['mcnemar_n10']}",
                     "χ² McNemar": r["mcnemar_chi2"], "p McNemar": r["mcnemar_p"],
                     "p McNemar (Holm)": r.get("mcnemar_p_holm")})
    return pd.DataFrame(rows)


def _fmt_param(v: Any) -> Any:
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, np.integer)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        return int(v) if float(v).is_integer() and abs(v) >= 1 else float(f"{v:.4g}")
    return str(v)


def build_tables(results: Dict[str, Any]) -> Dict[str, pd.DataFrame]:
    """Tablas listas para el artículo (también se usan en Streamlit y en el Excel)."""
    cfg = results["config"]
    ds = results["dataset"]
    t: Dict[str, pd.DataFrame] = {}
    t["01_Protocolo"] = pd.DataFrame([
        ("Conjunto de datos", ds["name"]), ("Origen de los datos", ds["data_origin"]),
        ("SHA-256", ds["sha256"]), ("Unidades espaciales (n)", ds["n_cells"]),
        ("Positivos / negativos", f"{ds['n_positive']} / {ds['n_negative']} (prevalencia {ds['prevalence']:.2%})"),
        ("Predictores", ds["n_features"]), ("Cuencas", ds["n_basins"]),
        ("Bloques espaciales", ds["n_spatial_blocks"]), ("Vertientes", ", ".join(ds["watershed_regions"])),
        ("Años", ", ".join(map(str, ds["years"]))),
        ("Bucle externo", f"Leave-one-block-out ({ds['n_spatial_blocks']} bloques)"),
        ("Zona de exclusión (buffer)", f"{cfg['buffer_deg']}° ≈ {cfg['buffer_km']} km"),
        ("Bucle interno", "Leave-one-block-out sobre los bloques de entrenamiento externo, con el mismo buffer"),
        ("Optimización", f"Optuna TPE, {cfg['n_optuna_trials']} ensayos por modelo y pliegue, maximizando {cfg['optuna_metric']}"),
        ("Hiperparámetros congelados (E3, E4)", "Mediana (numéricos) / moda (categóricos) de los óptimos por pliegue del E1"),
        ("Out-of-Time", f"Entrenamiento ≤ {cfg['oot_train_max_year']}; prueba ≥ {cfg['oot_test_min_year']}"),
        ("Umbral de decisión", f"{cfg['decision_threshold']} (modelos de IA); {cfg.get('ahp_threshold', 0.52)} (AHP)"),
        ("Bootstrap", f"Estratificado por clase, B = {cfg['n_bootstraps']}, percentiles 2,5–97,5"),
        ("Calibración", f"Brier + descomposición de Murphy, ECE/MCE ({cfg['calibration_bins']} bins), pendiente/intercepto logit"),
        ("Pruebas pareadas", f"DeLong (AUC) y McNemar (errores), corrección de Holm, α = {cfg['alpha']}"),
        ("Autocorrelación residual", f"I de Moran global, k = {cfg['moran_k_neighbors']} vecinos IDW, 199 permutaciones"),
        ("Semilla", cfg["seed"]), ("Tiempo de ejecución (s)", results.get("runtime_seconds")),
        ("Motor", f"research_protocol_v2 {results['engine_version']} · {results['run_id']}"),
    ], columns=["Parámetro", "Valor"])

    rows = []
    for m, space in results["search_spaces"].items():
        for name, spec in space.items():
            if spec[0] == "cat":
                rng = "{" + ", ".join(map(str, spec[1])) + "}"
            elif spec[0] == "int":
                rng = f"[{spec[1]}, {spec[2]}] paso {spec[3]}"
            else:
                rng = f"[{spec[1]}, {spec[2]}]" + (" log" if spec[3] else "")
            rows.append({"Modelo": MODEL_LABELS[m], "Hiperparámetro": name, "Tipo": spec[0], "Rango de búsqueda": rng})
    t["02_Espacio_busqueda"] = pd.DataFrame(rows)

    rows = []
    for m, fp in results["fixed_params"].items():
        for k, v in fp.items():
            rows.append({"Modelo": MODEL_LABELS.get(m, m), "Parámetro fijo": k,
                         "Valor": json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v})
    rows += [{"Modelo": MODEL_LABELS["HYBRID_CNN_LSTM"], "Parámetro fijo": k, "Valor": cfg[c]}
             for k, c in [("epochs", "cnn_epochs"), ("batch_size", "cnn_batch_size"),
                          ("learning_rate", "cnn_learning_rate"), ("weight_decay", "cnn_weight_decay"),
                          ("dropout", "cnn_dropout")]]
    t["03_Parametros_fijos"] = pd.DataFrame(rows)

    e1 = results["experiments"].get("spatial_cv")
    if e1:
        rows = []
        for f in e1["folds"]:
            for m in TUNED_MODELS:
                if m in f["best_params"]:
                    rows.append({"Pliegue": f["fold"], "Bloque": f["spatial_block"], "Modelo": MODEL_LABELS[m],
                                 "AUC-PR interna": f["inner_best_score"].get(m),
                                 **{k: _fmt_param(v) for k, v in f["best_params"][m].items()}})
        t["04_Hiperparametros_por_pliegue"] = pd.DataFrame(rows)
        rows = [{"Modelo": MODEL_LABELS[m], "Hiperparámetro": k, "Valor consolidado": str(_fmt_param(v))}
                for m, p in e1["consolidated_hyperparameters"].items() for k, v in p.items()]
        t["05_Hiperparametros_consolidados"] = pd.DataFrame(rows)
        t["06_Pliegues_E1"] = pd.DataFrame([{
            "Pliegue": f["fold"], "Bloque": f["spatial_block"], "Cuencas": "; ".join(f["basins"]),
            "n entrenamiento": f["n_train"], "Excluidas por buffer": f["n_removed_by_buffer"],
            "n prueba": f["n_test"], "Prevalencia prueba": f["test_prevalence"],
            "Pliegues internos": f["n_inner_folds"],
            **{f"F1 {MODEL_LABELS[m]}": f["metrics"].get(m, {}).get("f1_score") for m in results["config"]["models"]},
        } for f in e1["folds"]])
        extra = {m: {"CV F1 entre bloques (%)": s["cv_f1_pct"]} for m, s in e1["block_stability"].items()}
        t["07_Metricas_E1_CV_espacial"] = metrics_table(e1["evaluation"], extra)
        t["08_Pruebas_E1_vs_AHP"] = pairwise_table(e1["evaluation"], only_baseline=True)
        t["09_Pruebas_E1_todos"] = pairwise_table(e1["evaluation"])
        rows = []
        for m, e in e1["evaluation"]["per_model"].items():
            c = e.get("calibration", {})
            rows.append({"Modelo": MODEL_LABELS[m], **{k: c.get(k) for k in (
                "brier_score", "brier_reliability", "brier_resolution", "brier_uncertainty",
                "ece", "mce", "calibration_slope", "calibration_intercept")}})
        t["10_Calibracion_E1"] = pd.DataFrame(rows)

    e2 = results["experiments"].get("out_of_time")
    if e2 and not e2.get("skipped"):
        t["11_Metricas_E2_OOT"] = metrics_table(e2["evaluation"])
        t["12_Pruebas_E2_vs_AHP"] = pairwise_table(e2["evaluation"], only_baseline=True)
        rows = [{"Modelo": MODEL_LABELS[m], **{k: _fmt_param(v) for k, v in p.items()}}
                for m, p in e2["best_params"].items() if m in TUNED_MODELS]
        t["13_Hiperparametros_E2_OOT"] = pd.DataFrame(rows)

    e3 = results["experiments"].get("transfer")
    if e3:
        for gcol, tag in (("watershed_region", "vertiente"), ("basin_name", "cuenca")):
            if gcol not in e3:
                continue
            rows = []
            for r in e3[gcol]["per_group"]:
                row = {f"Fuera ({tag})": r["held_out"], "n entrenamiento": r["n_train"], "n prueba": r["n_test"],
                       "Prevalencia": r["test_prevalence"]}
                for m in results["config"]["models"]:
                    met = r.get(m, {})
                    row[f"AUC {MODEL_LABELS[m]}"] = met.get("roc_auc")
                    row[f"F1 {MODEL_LABELS[m]}"] = met.get("f1_score")
                rows.append(row)
            t[f"14_Transferencia_{tag}"] = pd.DataFrame(rows)
            t[f"15_Transferencia_{tag}_global"] = metrics_table(e3[gcol]["pooled"])

    e4 = results["experiments"].get("negative_sampling")
    if e4:
        rows = []
        for name, sc in e4["scenarios"].items():
            ev = sc["evaluation"]
            row = {"Escenario": name, "n": sc["n"], "Negativos": sc["n_negatives"],
                   "Pendiente negativos (°)": f"{sc['negatives_profile']['slope_deg_range'][0]}–{sc['negatives_profile']['slope_deg_range'][1]} (media {sc['negatives_profile']['slope_deg_mean']})",
                   "Dist. río negativos (m)": sc["negatives_profile"]["dist_river_m_mean"]}
            for m in e4["models"]:
                mt = ev["per_model"].get(m, {}).get("metrics", {})
                row[f"AUC {MODEL_LABELS[m]}"] = mt.get("roc_auc")
                row[f"F1 {MODEL_LABELS[m]}"] = mt.get("f1_score")
            for r in ev["pairwise"]:
                if r["vs_baseline"] and "XGBOOST" in (r["model_a"], r["model_b"]):
                    s = -1 if r["model_a"] == "RULE_BASELINE" else 1
                    row["ΔAUC XGB−AHP"] = round(s * r["delta_auc"], 4)
                    row["p DeLong (Holm)"] = r.get("delong_p_holm")
            rows.append(row)
        t["16_Muestreo_negativo"] = pd.DataFrame(rows)

    t["17_Software"] = pd.DataFrame(list(results["software"].items()), columns=["Paquete", "Versión"])
    return t


def _md_table(df: pd.DataFrame) -> str:
    if df is None or df.empty:
        return "_(sin datos)_\n"
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r.values) + " |")
    return "\n".join(lines) + "\n"


def _num(x: Any, nd: int = 4) -> str:
    return "—" if x is None else f"{x:.{nd}f}".replace(".", ",")


def build_methods_markdown(results: Dict[str, Any]) -> str:
    """Anexo metodológico en español con los parámetros reales de la corrida, listo para el artículo."""
    cfg, ds = results["config"], results["dataset"]
    tables = build_tables(results)
    e1 = results["experiments"].get("spatial_cv")
    e2 = results["experiments"].get("out_of_time")
    md: List[str] = []
    md.append(f"# Anexo metodológico — Protocolo SIPGI-IA v2 ({results['run_id']})\n")
    md.append(f"Generado automáticamente por `research_protocol_v2` {results['engine_version']} el "
              f"{results['created_at'][:19].replace('T', ' ')} UTC. Tiempo de cómputo: {results.get('runtime_seconds')} s.\n")
    if ds["data_origin"].upper().startswith("SEED"):
        md.append("> **Advertencia de origen de datos.** El conjunto evaluado está etiquetado como "
                  f"`{ds['data_origin']}` (calibrado sintético). Los resultados validan el protocolo y el "
                  "comportamiento relativo de los modelos; no deben presentarse como desempeño observado "
                  "sobre inventarios reales del Perú.\n")

    md.append("## 1. Redacción sugerida para Materiales y Métodos\n")
    md.append(
        f"Se evaluaron seis enfoques ({', '.join(MODEL_LABELS[m] for m in cfg['models'])}) sobre "
        f"n = {ds['n_cells']} unidades espaciales de {ds['n_basins']} cuencas "
        f"({ds['n_positive']} positivas; prevalencia {_num(ds['prevalence'] * 100, 2)} %), descritas por "
        f"{ds['n_features']} predictores. La validación espacial empleó una validación cruzada anidada por "
        f"bloques: en el bucle externo cada uno de los {ds['n_spatial_blocks']} bloques espaciales actuó una vez "
        f"como conjunto de prueba y se excluyeron del entrenamiento las celdas situadas a menos de "
        f"{_num(cfg['buffer_deg'], 3)}° (≈ {_num(cfg['buffer_km'], 2)} km) del bloque de prueba. En el bucle "
        f"interno, los hiperparámetros de Random Forest, XGBoost y LightGBM se optimizaron con Optuna "
        f"(muestreador TPE, semilla {cfg['seed']}, {cfg['n_optuna_trials']} ensayos por modelo y pliegue) "
        f"maximizando la AUC-PR media de una validación leave-one-block-out con el mismo buffer, aplicada "
        f"exclusivamente sobre los bloques de entrenamiento externo. La imputación por mediana, el recorte "
        f"winsorizado (percentiles 0,5–99,5) y la estandarización Z se ajustaron solo con los datos de "
        f"entrenamiento de cada partición. El híbrido RF+XGB reutilizó los hiperparámetros óptimos del pliegue "
        f"y generó sus meta-características fuera de pliegue por bloques; la red 2D-CNN+LSTM se entrenó con "
        f"hiperparámetros fijos ({cfg['cnn_epochs']} épocas, lote {cfg['cnn_batch_size']}, AdamW con tasa "
        f"{cfg['cnn_learning_rate']}, decaimiento {cfg['cnn_weight_decay']}, dropout {cfg['cnn_dropout']}). "
        f"Las predicciones fuera de pliegue de todas las celdas se evaluaron con un umbral de "
        f"{_num(cfg['decision_threshold'], 2)} para los modelos de IA y {_num(cfg.get('ahp_threshold', 0.52), 2)} para AHP, intervalos de confianza al 95 % por Bootstrap estratificado "
        f"(B = {cfg['n_bootstraps']}), calibración (puntaje de Brier y su descomposición de Murphy, ECE con "
        f"{cfg['calibration_bins']} intervalos, pendiente e intercepto de calibración), pruebas pareadas de "
        f"DeLong y McNemar con corrección de Holm (α = {cfg['alpha']}) e índice I de Moran sobre los residuos.\n")
    if e2 and not e2.get("skipped"):
        md.append(
            f"La generalización temporal se evaluó con una partición Out-of-Time estricta: el preprocesamiento, "
            f"la optimización de hiperparámetros y el entrenamiento usaron solo los años "
            f"{', '.join(map(str, e2['train_years']))} (n = {e2['n_train']}) y la evaluación se realizó sobre "
            f"{', '.join(map(str, e2['test_years']))} (n = {e2['n_test']}).\n")
    if "transfer" in results["experiments"]:
        md.append(
            "La transferibilidad multicuenca se evaluó dejando fuera, alternativamente, una vertiente "
            "hidrográfica completa y una cuenca completa, con los hiperparámetros congelados en la mediana "
            "(numéricos) o moda (categóricos) de los óptimos por pliegue de la validación espacial.\n")
    if "negative_sampling" in results["experiments"]:
        md.append(
            "Para cuantificar el efecto techo por muestreo negativo se repitió la validación espacial "
            "manteniendo todos los positivos y la mitad de los negativos seleccionados de tres formas: los más "
            "fáciles (mayor distancia al río, mayor pendiente y menor TWI), una muestra aleatoria y los más "
            "difíciles (franja de transición llanura-ladera).\n")

    md.append("\n## 2. Protocolo y parámetros de entrenamiento\n")
    md.append(_md_table(tables["01_Protocolo"]))
    md.append("\n## 3. Espacios de búsqueda de hiperparámetros\n")
    md.append(_md_table(tables["02_Espacio_busqueda"]))
    md.append("\n## 4. Parámetros fijos\n")
    md.append(_md_table(tables["03_Parametros_fijos"]))
    if e1:
        md.append("\n## 5. Hiperparámetros óptimos por pliegue (bucle interno)\n")
        md.append(_md_table(tables["04_Hiperparametros_por_pliegue"]))
        md.append("\n## 6. Hiperparámetros consolidados (reportables en el artículo)\n")
        md.append(_md_table(tables["05_Hiperparametros_consolidados"]))
        md.append("\n## 7. Composición de los pliegues espaciales\n")
        md.append(_md_table(tables["06_Pliegues_E1"]))
        if sum(f["n_removed_by_buffer"] for f in e1["folds"]) == 0:
            md.append("\n> **Nota.** El buffer no excluyó ninguna celda: los bloques espaciales están formados por "
                      "cuencas completas separadas más de " + _num(cfg["buffer_km"], 2) + " km entre sí. La independencia "
                      "espacial proviene de la separación por cuenca, no del buffer; redáctese así en el artículo.\n")
        md.append("\n## 8. E1 — Desempeño en validación cruzada espacial anidada (OOF)\n")
        md.append(_md_table(tables["07_Metricas_E1_CV_espacial"]))
        md.append("\n### Pruebas pareadas frente a AHP (Holm sobre 5 comparaciones)\n")
        md.append(_md_table(tables["08_Pruebas_E1_vs_AHP"]))
        md.append("\n### Pruebas pareadas entre modelos de IA (Holm sobre la familia)\n")
        md.append(_md_table(tables["09_Pruebas_E1_todos"][~tables["09_Pruebas_E1_todos"]["Modelo A"].eq(MODEL_LABELS["RULE_BASELINE"])]))
        md.append("\n### Calibración\n")
        md.append(_md_table(tables["10_Calibracion_E1"]))
        if e1.get("cnn_attention_mean_15d"):
            att = e1["cnn_attention_mean_15d"]
            md.append(f"\nAtención temporal media de la 2D-CNN+LSTM (t−14 … t0): {att}. "
                      f"Últimas 72 h: {_num(100 * sum(att[-3:]), 2)} %.\n")
    if e2:
        md.append("\n## 9. E2 — Validación temporal Out-of-Time\n")
        if e2.get("skipped"):
            md.append(f"_Omitida: {e2['reason']}_\n")
        else:
            md.append(_md_table(tables["11_Metricas_E2_OOT"]))
            md.append("\n### Pruebas frente a AHP\n")
            md.append(_md_table(tables["12_Pruebas_E2_vs_AHP"]))
            md.append("\n### Hiperparámetros óptimos del modelo Out-of-Time\n")
            md.append(_md_table(tables["13_Hiperparametros_E2_OOT"]))
    for tag in ("vertiente", "cuenca"):
        if f"14_Transferencia_{tag}" in tables:
            md.append(f"\n## 10. E3 — Transferencia: dejar fuera una {tag}\n")
            md.append(_md_table(tables[f"14_Transferencia_{tag}"]))
            md.append("\nDesempeño agregado sobre todas las predicciones fuera de grupo:\n\n")
            md.append(_md_table(tables[f"15_Transferencia_{tag}_global"]))
    if "16_Muestreo_negativo" in tables:
        md.append("\n## 11. E4 — Sensibilidad al muestreo negativo (efecto techo)\n")
        md.append(_md_table(tables["16_Muestreo_negativo"]))
    md.append("\n## 12. Entorno de software\n")
    md.append(_md_table(tables["17_Software"]))
    return "\n".join(md)


def _json_default(o: Any) -> Any:
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, tuple):
        return list(o)
    return str(o)


def export_results(results: Dict[str, Any], out_dir: Path) -> Dict[str, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {"json": out_dir / "protocolo_v2_resultados.json",
             "xlsx": out_dir / "protocolo_v2_tablas.xlsx",
             "md": out_dir / "protocolo_v2_anexo_metodologico.md"}
    with open(paths["json"], "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=_json_default)
    with pd.ExcelWriter(paths["xlsx"], engine="openpyxl") as xw:
        for name, tdf in build_tables(results).items():
            tdf.to_excel(xw, sheet_name=name[:31], index=False)
    paths["md"].write_text(build_methods_markdown(results), encoding="utf-8")
    return paths


def results_to_excel_bytes(results: Dict[str, Any]) -> bytes:
    import io
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for name, tdf in build_tables(results).items():
            tdf.to_excel(xw, sheet_name=name[:31], index=False)
    return buf.getvalue()


def results_to_json_str(results: Dict[str, Any]) -> str:
    return json.dumps(results, ensure_ascii=False, indent=2, default=_json_default)


# =============================================================================
# CLI: python -m app.ml.research_protocol_v2 --dataset seed
# =============================================================================
def load_named_dataset(name: str) -> Tuple[pd.DataFrame, str, str]:
    root = Path(__file__).resolve().parents[3]
    if name == "seed":
        p = root / "backend" / "artifacts" / "datasets" / "seed_geospatial_peru.json"
        payload = json.loads(p.read_text(encoding="utf-8"))
        df = pd.DataFrame(payload["cells"]).drop(columns=["geometry"], errors="ignore")
        return df, payload["metadata"].get("data_origin", "SEED_SYNTHETIC"), payload["metadata"].get("dataset_code", p.name)
    if name == "benchmark":
        p = root / "data" / "04_dataset_entrenamiento_real_ml" / "peru_flood_ml_real_training_benchmark.csv"
        df = pd.read_csv(p)
        origin = str(df["data_origin"].iloc[0]) if "data_origin" in df.columns else "REAL_CALIBRATED_PUBLIC"
        return df, origin, p.name
    p = Path(name)
    df = pd.read_csv(p)
    origin = str(df["data_origin"].iloc[0]) if "data_origin" in df.columns else "DESCONOCIDO"
    return df, origin, p.name


def main(argv: Optional[List[str]] = None) -> None:
    ap = argparse.ArgumentParser(description="Protocolo científico v2 de SIPGI-IA")
    ap.add_argument("--dataset", default="seed", help="seed | benchmark | ruta a CSV")
    ap.add_argument("--trials", type=int, default=15)
    ap.add_argument("--bootstraps", type=int, default=1000)
    ap.add_argument("--buffer-deg", type=float, default=0.015)
    ap.add_argument("--no-cnn", action="store_true")
    ap.add_argument("--skip", nargs="*", default=[], choices=["spatial_cv", "out_of_time", "transfer", "negative_sampling"])
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)

    df, origin, name = load_named_dataset(a.dataset)
    cfg = ProtocolConfig(n_optuna_trials=a.trials, n_bootstraps=a.bootstraps, buffer_deg=a.buffer_deg,
                         include_cnn_lstm=not a.no_cnn,
                         run_spatial_cv="spatial_cv" not in a.skip, run_out_of_time="out_of_time" not in a.skip,
                         run_transfer="transfer" not in a.skip, run_negative_sampling="negative_sampling" not in a.skip)
    last = [-1]

    def prog(f: float, msg: str) -> None:
        pct = int(f * 100)
        if pct != last[0]:
            last[0] = pct
            print(f"[{pct:3d}%] {msg}", flush=True)

    res = run_research_protocol(df, cfg, data_origin=origin, dataset_name=name, progress=prog)
    out = Path(a.out) if a.out else Path(__file__).resolve().parents[2] / "artifacts" / "research_v2" / res["run_id"]
    paths = export_results(res, out)
    for k, p in paths.items():
        print(f"{k}: {p}")


if __name__ == "__main__":
    main()
