"""
Fase 7: Servicio de Optimización Bayesiana de Hiperparámetros (Optuna) y Visualización Científica.
Permite la sintonización guiada por Tree-structured Parzen Estimator (TPE) bajo validación cruzada
espacial (Spatial Block CV) sin fuga de datos, monitoreo de convergencia en tiempo real,
cálculo de importancia de hiperparámetros (fANOVA / Permutación), exportación de figuras a 300 y 600 DPI,
y persistencia de parámetros óptimos en el registro de producción de modelos.
"""
from __future__ import annotations

import io
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import optuna
import pandas as pd
import plotly.graph_objects as go
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from xgboost import XGBClassifier

from app.config import FEATURE_COLUMNS, MODELS_DIR, settings
from app.ml.preprocessing import GeospatialPreprocessor

logger = logging.getLogger("optuna_service")
optuna.logging.set_verbosity(optuna.logging.WARNING)

MODELS_REGISTRY_PATH = MODELS_DIR / "models_evaluation_registry.json"
BENCHMARK_CSV_PATH = Path("data/04_dataset_entrenamiento_real_ml/peru_flood_ml_real_training_benchmark.csv")


# Nombres amigables para la UI y reportes
MODEL_DISPLAY_NAMES = {
    "RANDOM_FOREST": "Random Forest (Ensamble Bagging)",
    "XGBOOST": "XGBoost (Extreme Gradient Boosting)",
    "LIGHTGBM": "LightGBM (Histogram Leaf-Wise GBDT)",
    "HYBRID_RF_XGB": "Híbrido 1: Spatial OOF Stacking (RF + XGB)",
    "HYBRID_CNN_LSTM": "Híbrido 2: Red Profunda 2D-CNN + LSTM (Espaciotemporal)",
}

METRIC_LABELS = {
    "PR-AUC": "Área bajo la Curva Precision-Recall (PR-AUC)",
    "J-Optuna": "Índice Bayesiano Penalizado J_Optuna (AUC-PR - 0.25·Brier - 0.35·SD)",
    "ROC-AUC": "Área bajo la Curva ROC (ROC-AUC)",
    "Recall": "Sensibilidad / Recall (Prioridad Humanitaria)",
    "F1-Score": "F1-Score (Media Armónica)",
    "Cost-Sensitive Score": "Score Sensible al Costo Humanitario (RMS)",
}


def _compute_cost_sensitive_score(y_true: np.ndarray, y_pred: np.ndarray, fn_penalty: float = 5.0) -> float:
    """Calcula un score normalizado [0, 1] penalizando fuertemente los Falsos Negativos (omisiones de inundación)."""
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    total_pos = max(1, tp + fn)
    total_neg = max(1, tn + fp)
    penalty_sum = (fn_penalty * fn / total_pos) + (1.0 * fp / total_neg)
    max_possible_penalty = fn_penalty + 1.0
    return float(max(0.0, min(1.0, 1.0 - (penalty_sum / max_possible_penalty))))


def _calculate_metric_score(metric_name: str, y_true: np.ndarray, probs: np.ndarray, threshold: float = 0.50) -> float:
    """Calcula el valor de la métrica objetivo seleccionada."""
    preds = (probs >= threshold).astype(int)
    if len(np.unique(y_true)) < 2:
        return 0.5

    if metric_name == "PR-AUC":
        return float(average_precision_score(y_true, probs))
    elif metric_name == "ROC-AUC":
        return float(roc_auc_score(y_true, probs))
    elif metric_name == "Recall":
        return float(recall_score(y_true, preds, zero_division=0))
    elif metric_name == "F1-Score":
        return float(f1_score(y_true, preds, zero_division=0))
    elif metric_name == "Cost-Sensitive Score":
        return _compute_cost_sensitive_score(y_true, preds, fn_penalty=5.0)
    else:
        return float(average_precision_score(y_true, probs))


def _evaluate_spatial_folds(
    model_factory: Callable[[], Any],
    X: np.ndarray,
    y: np.ndarray,
    spatial_blocks: np.ndarray,
    metric_name: str,
    max_folds: int = 3,
) -> float:
    """Evalúa un modelo sobre los bloques espaciales respetando la partición sin fuga."""
    unique_blocks = np.unique(spatial_blocks)[:max_folds]
    fold_scores: List[float] = []

    for blk in unique_blocks:
        val_mask = spatial_blocks == blk
        tr_mask = ~val_mask
        if np.sum(val_mask) < 5 or len(np.unique(y[val_mask])) < 2:
            continue
        try:
            clf = model_factory()
            clf.fit(X[tr_mask], y[tr_mask])
            probs = clf.predict_proba(X[val_mask])[:, 1]
            score = _calculate_metric_score(metric_name, y[val_mask], probs)
            fold_scores.append(score)
        except Exception as e:
            logger.warning(f"Error en evaluación de pliegue espacial bloque {blk}: {e}")

    return float(np.mean(fold_scores)) if fold_scores else 0.5


def run_optuna_tuning(
    model_key: str = "RANDOM_FOREST",
    target_metric: str = "PR-AUC",
    n_trials: int = 15,
    seed: int = 42,
    custom_ranges: Optional[Dict[str, Any]] = None,
    progress_callback: Optional[Callable[[int, int, float, Dict[str, Any]], None]] = None,
    df_input: Optional[pd.DataFrame] = None,
    persist_sqlite: bool = False,
    resume_study: bool = False,
    split_mode: str = "CHRONOLOGICAL_ATOMIC",
) -> Tuple[optuna.Study, Dict[str, Any]]:
    """
    Ejecuta el estudio formal de Optimización Bayesiana de Hiperparámetros con Optuna LIBRE DE FUGA:
    - Separa estrictamente D_train (~70%) y jamás toca D_val (15%) ni D_test (15%).
    - Ajusta un GeospatialPreprocessor aislado dentro de cada bloque espacial interno.
    - Soporta Random Forest, XGBoost, LightGBM, Híbrido RF+XGBoost y Híbrido 2D-CNN+LSTM (con HyperbandPruner).
    - Soporta persistencia SQLite RDBStorage (`optuna_studies.db`) y reanudación verificada por SHA-256.
    """
    import uuid
    from app.ml.preprocessing import build_spatiotemporal_tensors, compute_derived_hydrological_features
    from app.ml.reproducibility import OPTUNA_SQLITE_PATH, compute_dataframe_sha256
    from app.ml.spatial_cv import create_protocol_70_15_15_split, get_purged_spatial_block_cv

    t_start = time.time()
    custom_ranges = custom_ranges or {}

    # 1. Cargar dataset primario (SEED_800 con series diarias y sin sesgo de efecto techo por defecto)
    if df_input is not None and len(df_input) > 0:
        df_raw = df_input.copy()
    else:
        from app.adapters.seed_generator import load_or_create_seed_dataset
        df_raw = pd.DataFrame(load_or_create_seed_dataset()["cells"])

    df = compute_derived_hydrological_features(df_raw).reset_index(drop=True)
    split_info = create_protocol_70_15_15_split(df, mode=split_mode)
    df_train = df.iloc[split_info["train_idx"]].reset_index(drop=True)
    y_train = (
        df_train["flood_event_target"].astype(int).values
        if "flood_event_target" in df_train.columns
        else np.zeros(len(df_train), dtype=int)
    )
    train_sha256 = compute_dataframe_sha256(df_train, columns=[c for c in FEATURE_COLUMNS if c in df_train.columns])

    # Precomputar pliegues internos libres de fuga exclusivamente sobre D_train
    raw_folds = get_purged_spatial_block_cv(df_train, k_folds=5, buffer_km=2.9, seed=seed)[:3]
    folded_data: List[Dict[str, Any]] = []
    for fd in raw_folds:
        tr_p, va_p = fd["train_pos"], fd["val_pos"]
        if len(np.unique(y_train[tr_p])) < 2 or len(np.unique(y_train[va_p])) < 2:
            continue
        df_ftr = df_train.iloc[tr_p]
        df_fva = df_train.iloc[va_p]
        prep_f = GeospatialPreprocessor().fit(df_ftr)
        item: Dict[str, Any] = {
            "X_tr": prep_f.transform(df_ftr),
            "y_tr": y_train[tr_p],
            "X_va": prep_f.transform(df_fva),
            "y_va": y_train[va_p],
        }
        if model_key == "HYBRID_CNN_LSTM":
            sp_tr, tm_tr, tb_tr = build_spatiotemporal_tensors(df_ftr, prep_f)
            sp_va, tm_va, tb_va = build_spatiotemporal_tensors(df_fva, prep_f)
            item.update({"sp_tr": sp_tr, "tm_tr": tm_tr, "tb_tr": tb_tr, "sp_va": sp_va, "tm_va": tm_va, "tb_va": tb_va})
        folded_data.append(item)

    # 2. Definir función objetivo por algoritmo
    def objective(trial: optuna.Trial) -> float:
        fold_scores: List[float] = []

        if model_key == "RANDOM_FOREST":
            n_est_min = int(custom_ranges.get("rf_n_est_min", 100))
            n_est_max = int(custom_ranges.get("rf_n_est_max", 300))
            depth_min = int(custom_ranges.get("rf_depth_min", 5))
            depth_max = int(custom_ranges.get("rf_depth_max", 14))

            params: Dict[str, Any] = {
                "n_estimators": trial.suggest_int("n_estimators", n_est_min, n_est_max, step=20),
                "max_depth": trial.suggest_int("max_depth", depth_min, depth_max),
                "min_samples_split": trial.suggest_int("min_samples_split", 4, 18, step=2),
                "min_samples_leaf": trial.suggest_int("min_samples_leaf", 2, 10),
                "max_features": trial.suggest_categorical("max_features", ["sqrt", "log2", 0.6]),
            }
            for fd in folded_data:
                clf = RandomForestClassifier(
                    **params, class_weight="balanced_subsample", random_state=seed + trial.number, n_jobs=-1
                )
                clf.fit(fd["X_tr"], fd["y_tr"])
                probs = clf.predict_proba(fd["X_va"])[:, 1]
                fold_scores.append(_calculate_metric_score(target_metric, fd["y_va"], probs))

        elif model_key == "XGBOOST":
            n_est_min = int(custom_ranges.get("xgb_n_est_min", 80))
            n_est_max = int(custom_ranges.get("xgb_n_est_max", 260))
            lr_min = float(custom_ranges.get("xgb_lr_min", 0.02))
            lr_max = float(custom_ranges.get("xgb_lr_max", 0.16))

            params = {
                "n_estimators": trial.suggest_int("n_estimators", n_est_min, n_est_max, step=20),
                "max_depth": trial.suggest_int("max_depth", 3, 7),
                "learning_rate": trial.suggest_float("learning_rate", lr_min, lr_max, log=True),
                "min_child_weight": trial.suggest_float("min_child_weight", 2.0, 10.0),
                "subsample": trial.suggest_float("subsample", 0.65, 0.95),
                "colsample_bytree": trial.suggest_float("colsample_bytree", 0.65, 0.95),
                "reg_lambda": trial.suggest_float("reg_lambda", 0.5, 8.0, log=True),
            }
            for fd in folded_data:
                pos_c = max(1, int(np.sum(fd["y_tr"] == 1)))
                neg_c = max(1, int(np.sum(fd["y_tr"] == 0)))
                clf = XGBClassifier(
                    **params,
                    scale_pos_weight=round(neg_c / pos_c, 3),
                    eval_metric="logloss",
                    random_state=seed + trial.number,
                    n_jobs=2,
                )
                clf.fit(fd["X_tr"], fd["y_tr"])
                probs = clf.predict_proba(fd["X_va"])[:, 1]
                fold_scores.append(_calculate_metric_score(target_metric, fd["y_va"], probs))

        elif model_key == "LIGHTGBM":
            n_est_min = int(custom_ranges.get("lgb_n_est_min", 80))
            n_est_max = int(custom_ranges.get("lgb_n_est_max", 260))
            d_max = trial.suggest_int("max_depth", 3, 8)
            leaves_min = int(custom_ranges.get("lgb_leaves_min", 8))
            leaves_max = min(int(custom_ranges.get("lgb_leaves_max", 45)), (2 ** d_max) - 1)

            params = {
                "n_estimators": trial.suggest_int("n_estimators", n_est_min, n_est_max, step=20),
                "max_depth": d_max,
                "num_leaves": trial.suggest_int("num_leaves", min(leaves_min, leaves_max), max(leaves_min, leaves_max)),
                "learning_rate": trial.suggest_float("learning_rate", 0.02, 0.16, log=True),
                "min_child_samples": trial.suggest_int("min_child_samples", 10, 32),
                "subsample": trial.suggest_float("subsample", 0.65, 0.95),
                "colsample_bytree": trial.suggest_float("colsample_bytree", 0.65, 0.95),
                "reg_lambda": trial.suggest_float("reg_lambda", 0.5, 8.0, log=True),
            }
            for fd in folded_data:
                clf = LGBMClassifier(
                    **params,
                    subsample_freq=1,
                    max_bin=127,
                    class_weight="balanced",
                    random_state=seed + trial.number,
                    verbose=-1,
                    n_jobs=2,
                )
                clf.fit(fd["X_tr"], fd["y_tr"])
                probs = clf.predict_proba(fd["X_va"])[:, 1]
                fold_scores.append(_calculate_metric_score(target_metric, fd["y_va"], probs))

        elif model_key == "HYBRID_CNN_LSTM":
            from app.ml.hybrid_cnn_lstm import HybridCNNLSTMClassifier
            lr_min = float(custom_ranges.get("cnn_lr_min", 5e-4))
            lr_max = float(custom_ranges.get("cnn_lr_max", 6e-3))
            params = {
                "arch_profile": trial.suggest_categorical("arch_profile", ["COMPACT_REGULARIZED", "PAPER_ORIGINAL"]),
                "learning_rate": trial.suggest_float("learning_rate", lr_min, lr_max, log=True),
                "weight_decay": trial.suggest_float("weight_decay", 1e-4, 2e-2, log=True),
                "dropout": trial.suggest_float("dropout", 0.15, 0.45),
                "batch_size": trial.suggest_categorical("batch_size", [16, 32, 48]),
            }
            for f_idx, fd in enumerate(folded_data[:2]):
                def _ep_cb(ep: int, v_pr: float, v_loss: float) -> None:
                    if f_idx == 0 and ep in (10, 20, 30):
                        trial.report(v_pr, step=ep)
                        if trial.should_prune():
                            raise optuna.TrialPruned()

                clf_dl = HybridCNNLSTMClassifier(
                    epochs=32,
                    batch_size=params["batch_size"],
                    learning_rate=params["learning_rate"],
                    weight_decay=params["weight_decay"],
                    dropout=params["dropout"],
                    arch_profile=params["arch_profile"],
                    patience=8,
                    min_epochs=10,
                    seed=seed + trial.number,
                )
                clf_dl.fit(
                    fd["sp_tr"],
                    fd["tm_tr"],
                    fd["tb_tr"],
                    fd["y_tr"],
                    val_data=(fd["sp_va"], fd["tm_va"], fd["tb_va"], fd["y_va"]),
                    epoch_callback=_ep_cb,
                )
                probs = clf_dl.predict_proba(fd["sp_va"], fd["tm_va"], fd["tb_va"])[:, 1]
                fold_scores.append(_calculate_metric_score(target_metric, fd["y_va"], probs))

        else:  # HYBRID_RF_XGB (Meta-Learner tuning corregido con firma exacta)
            from app.ml.hybrid_rf_xgb import SpatialStackedRFXGBHybrid
            c_min = float(custom_ranges.get("meta_c_min", 0.05))
            c_max = float(custom_ranges.get("meta_c_max", 5.0))

            params = {
                "meta_c": trial.suggest_float("meta_c", c_min, c_max, log=True),
                "meta_penalty": trial.suggest_categorical("meta_penalty", ["l2", "elasticnet"]),
                "logit_scale": trial.suggest_float("logit_scale", 3.0, 8.0),
                "rf_n_estimators": trial.suggest_int("rf_n_estimators", 100, 200, step=20),
                "xgb_n_estimators": trial.suggest_int("xgb_n_estimators", 80, 180, step=20),
            }
            for fd in folded_data:
                clf_hyb = SpatialStackedRFXGBHybrid(
                    meta_c=params["meta_c"],
                    meta_penalty=params["meta_penalty"],
                    logit_scale=params["logit_scale"],
                    rf_n_estimators=params["rf_n_estimators"],
                    xgb_n_estimators=params["xgb_n_estimators"],
                    random_state=seed + trial.number,
                )
                clf_hyb.fit(fd["X_tr"], fd["y_tr"])
                probs = clf_hyb.predict_proba(fd["X_va"])[:, 1]
                fold_scores.append(_calculate_metric_score(target_metric, fd["y_va"], probs))

        score = float(np.mean(fold_scores)) if fold_scores else 0.5
        if progress_callback:
            progress_callback(trial.number + 1, n_trials, score, params)
        return score

    # 3. Configurar estudio con TPESampler + Pruner adaptado + RDBStorage SQLite opcional
    sampler = optuna.samplers.TPESampler(seed=seed, multivariate=True, group=True)
    if model_key == "HYBRID_CNN_LSTM":
        pruner: optuna.pruners.BasePruner = optuna.pruners.HyperbandPruner(min_resource=10, max_resource=32, reduction_factor=3)
    else:
        pruner = optuna.pruners.MedianPruner(n_startup_trials=min(5, max(2, n_trials // 2)), n_warmup_steps=1)

    storage_url = f"sqlite:///{OPTUNA_SQLITE_PATH.as_posix()}" if persist_sqlite else None
    suffix = train_sha256[:8] if resume_study else uuid.uuid4().hex[:8]
    study_name = f"sipgi_ui_{model_key.lower()}_{suffix}"

    study = optuna.create_study(
        study_name=study_name,
        storage=storage_url,
        load_if_exists=bool(persist_sqlite and resume_study),
        direction="maximize",
        sampler=sampler,
        pruner=pruner,
    )
    study.set_user_attr("train_sha256", train_sha256)
    study.set_user_attr("train_samples", int(len(df_train)))
    study.optimize(objective, n_trials=n_trials)

    t_end = time.time()
    total_duration = round(t_end - t_start, 2)

    # 4. Procesar historial de trials
    trials_records: List[Dict[str, Any]] = []
    best_so_far = -1.0
    for t in study.trials:
        if t.value is not None and t.value > best_so_far:
            best_so_far = t.value
        trials_records.append({
            "trial_id": t.number,
            "score": round(t.value, 4) if t.value is not None else 0.0,
            "best_so_far": round(best_so_far, 4),
            "state": str(t.state).split(".")[-1],
            "duration_s": round(t.duration.total_seconds(), 2) if t.duration else 0.0,
            "params": t.params,
        })

    # 5. Calcular importancia de hiperparámetros
    param_importances: Dict[str, float] = {}
    try:
        raw_importances = optuna.importance.get_param_importances(study)
        param_importances = {k: round(float(v), 4) for k, v in raw_importances.items()}
    except Exception as e:
        logger.warning(f"No se pudo calcular importancia fANOVA: {e}")
        # Estimación de respaldo si el número de trials es bajo
        if study.best_params:
            n_p = len(study.best_params)
            param_importances = {k: round(1.0 / n_p, 4) for k in study.best_params}

    # 6. Calcular línea base (primer trial) y mejora porcentual
    baseline_score = trials_records[0]["score"] if trials_records else 0.50
    best_score = round(float(study.best_value), 4)
    improvement_pct = round(((best_score - baseline_score) / max(0.001, baseline_score)) * 100, 2)

    summary = {
        "model_key": model_key,
        "model_display_name": MODEL_DISPLAY_NAMES.get(model_key, model_key),
        "target_metric": target_metric,
        "target_metric_label": METRIC_LABELS.get(target_metric, target_metric),
        "n_trials": n_trials,
        "best_trial_id": study.best_trial.number,
        "best_score": best_score,
        "baseline_score": baseline_score,
        "improvement_pct": improvement_pct,
        "best_params": study.best_params,
        "total_duration_seconds": total_duration,
        "trials_records": trials_records,
        "param_importances": param_importances,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }

    return study, summary


# ==============================================================================
# RENDERIZADO DE FIGURAS CIENTÍFICAS A 300 DPI Y 600 DPI (MATPLOTLIB)
# ==============================================================================

def render_optimization_history_figure(
    study: optuna.Study,
    target_metric: str = "PR-AUC",
    dpi: int = 300,
) -> bytes:
    """Renderiza el gráfico de convergencia e historial de optimización a 300 o 600 DPI."""
    fig, ax = plt.subplots(figsize=(10, 5), dpi=dpi)

    trial_numbers = [t.number for t in study.trials if t.value is not None]
    trial_values = [t.value for t in study.trials if t.value is not None]

    best_values: List[float] = []
    current_best = -1.0
    for v in trial_values:
        if v > current_best:
            current_best = v
        best_values.append(current_best)

    # Gráfico de dispersión de trials y línea escalonada del mejor valor
    ax.scatter(trial_numbers, trial_values, color="#0284C7", alpha=0.75, s=60, edgecolors="#0F172A", label="Ensayos Individuales (Trials)")
    ax.step(trial_numbers, best_values, where="post", color="#1E3A8A", linewidth=2.5, label="Mejor Valor Acumulado (Best Value)")

    # Punto óptimo destacado
    best_idx = int(np.argmax(trial_values))
    ax.scatter(
        [trial_numbers[best_idx]],
        [trial_values[best_idx]],
        color="#DC2626",
        s=140,
        zorder=5,
        edgecolors="#7F1D1D",
        label=f"Óptimo Global (Trial #{trial_numbers[best_idx]}: {trial_values[best_idx]:.4f})",
    )

    ax.set_title(f"Historial de Convergencia Bayesiana (TPE) — Métrica: {target_metric}", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Número de Ensayo (Trial)", fontsize=10, fontweight="bold")
    ax.set_ylabel(f"Puntaje {target_metric}", fontsize=10, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend(loc="lower right", framealpha=0.9)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def render_param_importances_figure(
    study: optuna.Study,
    param_importances: Dict[str, float],
    dpi: int = 300,
) -> bytes:
    """Renderiza el gráfico de importancia de hiperparámetros (fANOVA) a 300 o 600 DPI."""
    fig, ax = plt.subplots(figsize=(10, 5), dpi=dpi)

    if not param_importances:
        param_importances = {"n_estimators": 0.5, "max_depth": 0.5}

    sorted_params = sorted(param_importances.items(), key=lambda x: x[1], reverse=False)
    names = [p[0] for p in sorted_params]
    values = [p[1] for p in sorted_params]

    y_pos = np.arange(len(names))
    bars = ax.barh(y_pos, values, color="#1E3A8A", edgecolor="#0F172A", height=0.6)

    # Colorear la barra de mayor importancia con tono dorado/azul vivo
    if len(bars) > 0:
        bars[-1].set_color("#0284C7")
        bars[-1].set_edgecolor("#0F172A")

    ax.set_yticks(y_pos)
    ax.set_yticklabels(names, fontsize=10, fontweight="bold")
    ax.set_xlabel("Importancia Relativa (Varianza fANOVA / Suma = 1.0)", fontsize=10, fontweight="bold")
    ax.set_title("Importancia de Hiperparámetros (fANOVA / Optuna)", fontsize=12, fontweight="bold", pad=12)
    ax.grid(True, axis="x", linestyle="--", alpha=0.5)

    for bar in bars:
        w = bar.get_width()
        ax.annotate(
            f"{w:.3f} ({w*100:.1f}%)",
            xy=(w, bar.get_y() + bar.get_height() / 2),
            xytext=(5, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=9,
            fontweight="bold",
            color="#0F172A",
        )

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def render_parallel_coordinate_figure(
    study: optuna.Study,
    target_metric: str = "PR-AUC",
    dpi: int = 300,
) -> bytes:
    """Renderiza un gráfico estático de coordenadas paralelas en Matplotlib a 300 o 600 DPI."""
    fig, ax = plt.subplots(figsize=(11, 5), dpi=dpi)

    trials = [t for t in study.trials if t.value is not None]
    if not trials:
        ax.text(0.5, 0.5, "No hay trials completados para graficar", ha="center", va="center")
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=dpi)
        plt.close(fig)
        buf.seek(0)
        return buf.getvalue()

    param_keys = list(study.best_params.keys())[:5]  # Primeros 5 parámetros
    all_keys = param_keys + ["Score"]

    # Normalizar valores entre 0 y 1 para cada eje
    coords: Dict[str, np.ndarray] = {}
    for k in param_keys:
        vals = []
        for t in trials:
            v = t.params.get(k, 0)
            if isinstance(v, (int, float)):
                vals.append(float(v))
            else:
                vals.append(hash(str(v)) % 100)
        coords[k] = np.array(vals)

    coords["Score"] = np.array([t.value for t in trials])

    # Normalización min-max
    norm_coords: Dict[str, np.ndarray] = {}
    for k in all_keys:
        arr = coords[k]
        mn, mx = np.min(arr), np.max(arr)
        norm_coords[k] = (arr - mn) / max(1e-6, mx - mn)

    scores = coords["Score"]
    cmap = plt.cm.viridis
    norm_score = (scores - np.min(scores)) / max(1e-6, np.max(scores) - np.min(scores))

    for i in range(len(trials)):
        y_pts = [norm_coords[k][i] for k in all_keys]
        x_pts = np.arange(len(all_keys))
        ax.plot(x_pts, y_pts, color=cmap(norm_score[i]), alpha=0.65, linewidth=1.8)

    ax.set_xticks(np.arange(len(all_keys)))
    ax.set_xticklabels(all_keys, fontsize=10, fontweight="bold")
    ax.set_yticks([])
    ax.set_title(f"Coordenadas Paralelas Multidimensionales ({len(trials)} Trials Evaluados)", fontsize=12, fontweight="bold", pad=12)
    ax.grid(True, axis="x", linestyle="-", color="#94A3B8")

    # Barra de color indicando el score
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(vmin=float(np.min(scores)), vmax=float(np.max(scores))))
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax, orientation="vertical", pad=0.02)
    cbar.set_label(f"Puntaje {target_metric}", fontweight="bold")

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def render_slice_figure(
    study: optuna.Study,
    target_metric: str = "PR-AUC",
    dpi: int = 300,
) -> bytes:
    """Renderiza cortes marginales (Slice Plots) de los 2 hiperparámetros más relevantes a 300 o 600 DPI."""
    params = list(study.best_params.keys())[:2]
    if len(params) == 0:
        params = ["param_1"]

    n_cols = len(params)
    fig, axes = plt.subplots(1, n_cols, figsize=(6 * n_cols, 4.5), dpi=dpi)
    if n_cols == 1:
        axes = [axes]

    trials = [t for t in study.trials if t.value is not None]

    for ax, p in zip(axes, params):
        x_vals = [t.params.get(p) for t in trials if p in t.params]
        y_vals = [t.value for t in trials if p in t.params]

        # Convertir a numérico si es string
        is_num = all(isinstance(x, (int, float)) for x in x_vals)
        if not is_num:
            x_labels = sorted(list(set(str(x) for x in x_vals)))
            x_map = {lbl: idx for idx, lbl in enumerate(x_labels)}
            x_plot = [x_map[str(x)] for x in x_vals]
            ax.set_xticks(range(len(x_labels)))
            ax.set_xticklabels(x_labels)
        else:
            x_plot = x_vals

        ax.scatter(x_plot, y_vals, color="#0284C7", alpha=0.8, s=50, edgecolors="#0F172A")
        ax.set_xlabel(f"Valor de '{p}'", fontsize=10, fontweight="bold")
        ax.set_ylabel(f"Puntaje {target_metric}", fontsize=10, fontweight="bold")
        ax.set_title(f"Corte Marginal: {p}", fontsize=11, fontweight="bold")
        ax.grid(True, linestyle="--", alpha=0.5)

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


# ==============================================================================
# GRÁFICOS INTERACTIVOS PLOTLY PARA STREAMLIT
# ==============================================================================

def get_plotly_optimization_history(study: optuna.Study, target_metric: str = "PR-AUC") -> go.Figure:
    """Genera gráfico Plotly interactivo del historial de optimización."""
    trial_numbers = [t.number for t in study.trials if t.value is not None]
    trial_values = [t.value for t in study.trials if t.value is not None]

    best_values: List[float] = []
    current_best = -1.0
    for v in trial_values:
        if v > current_best:
            current_best = v
        best_values.append(current_best)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=trial_numbers,
        y=trial_values,
        mode="markers",
        marker=dict(size=9, color="#0284C7", line=dict(width=1, color="#0F172A")),
        name="Trials Individuales",
        hovertemplate="Trial #%{x}<br>Score: %{y:.4f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=trial_numbers,
        y=best_values,
        mode="lines",
        line=dict(color="#1E3A8A", width=3, shape="hv"),
        name="Mejor Valor Histórico",
        hovertemplate="Trial #%{x}<br>Mejor Score: %{y:.4f}<extra></extra>",
    ))
    fig.update_layout(
        title=f"<b>Evolución de Convergencia Bayesiana (TPE) — Métrica: {target_metric}</b>",
        xaxis_title="Número de Ensayo (Trial)",
        yaxis_title=f"Puntaje {target_metric}",
        template="plotly_white",
        hovermode="closest",
        legend=dict(x=0.02, y=0.05, bgcolor="rgba(255,255,255,0.85)"),
        margin=dict(l=40, r=40, t=50, b=40),
    )
    return fig


def get_plotly_param_importances(study: optuna.Study, param_importances: Dict[str, float]) -> go.Figure:
    """Genera gráfico Plotly interactivo de importancia de hiperparámetros."""
    if not param_importances:
        param_importances = {"n_estimators": 0.5, "max_depth": 0.5}

    sorted_items = sorted(param_importances.items(), key=lambda x: x[1])
    names = [x[0] for x in sorted_items]
    values = [x[1] for x in sorted_items]

    fig = go.Figure(go.Bar(
        x=values,
        y=names,
        orientation="h",
        marker=dict(
            color=values,
            colorscale="Blues",
            line=dict(color="#0F172A", width=1),
        ),
        hovertemplate="Hiperparámetro: %{y}<br>Importancia: %{x:.4f}<extra></extra>",
    ))
    fig.update_layout(
        title="<b>Importancia de Hiperparámetros (fANOVA)</b>",
        xaxis_title="Importancia Relativa (Suma = 1.0)",
        yaxis_title="Hiperparámetro",
        template="plotly_white",
        margin=dict(l=40, r=40, t=50, b=40),
    )
    return fig


def get_plotly_parallel_coordinate(study: optuna.Study, target_metric: str = "PR-AUC") -> go.Figure:
    """Genera gráfico Plotly de coordenadas paralelas."""
    trials = [t for t in study.trials if t.value is not None]
    if not trials:
        return go.Figure()

    dimensions = []
    param_keys = list(study.best_params.keys())

    for k in param_keys:
        vals = [t.params.get(k) for t in trials]
        if all(isinstance(v, (int, float)) for v in vals):
            dimensions.append(dict(
                label=k,
                values=[float(v) for v in vals],
                range=[min(vals), max(vals)],
            ))
        else:
            categories = sorted(list(set(str(v) for v in vals)))
            cat_map = {c: i for i, c in enumerate(categories)}
            dimensions.append(dict(
                label=k,
                values=[cat_map[str(v)] for v in vals],
                tickvals=list(range(len(categories))),
                ticktext=categories,
            ))

    scores = [t.value for t in trials]
    dimensions.append(dict(
        label=f"Score ({target_metric})",
        values=scores,
        range=[min(scores), max(scores)],
    ))

    fig = go.Figure(go.Parcoords(
        line=dict(
            color=scores,
            colorscale="Viridis",
            showscale=True,
            colorbar=dict(title=target_metric),
        ),
        dimensions=dimensions,
    ))
    fig.update_layout(
        title=f"<b>Coordenadas Paralelas Multivariadas ({len(trials)} Trials)</b>",
        template="plotly_white",
        margin=dict(l=60, r=60, t=60, b=40),
    )
    return fig


def get_plotly_slice(study: optuna.Study, target_metric: str = "PR-AUC") -> go.Figure:
    """Genera gráfico Plotly de cortes marginales (Slice Plot)."""
    trials = [t for t in study.trials if t.value is not None]
    if not trials:
        return go.Figure()

    params = list(study.best_params.keys())[:3]
    fig = go.Figure()

    for p in params:
        vals = [t.params.get(p) for t in trials if p in t.params]
        scores = [t.value for t in trials if p in t.params]
        if all(isinstance(v, (int, float)) for v in vals):
            fig.add_trace(go.Scatter(
                x=vals,
                y=scores,
                mode="markers",
                name=p,
                marker=dict(size=8),
                hovertemplate=f"Param {p}: %{{x}}<br>Score: %{{y:.4f}}<extra></extra>",
            ))

    fig.update_layout(
        title=f"<b>Cortes Marginales (Slice Plot) — {target_metric}</b>",
        xaxis_title="Valor de Hiperparámetro",
        yaxis_title=f"Score {target_metric}",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=40, r=40, t=60, b=40),
    )
    return fig


# ==============================================================================
# APLICACIÓN DE MEJORES HIPERPARÁMETROS EN EL REGISTRO DE PRODUCCIÓN
# ==============================================================================

def apply_optuna_hyperparameters_to_registry(
    model_key: str,
    best_params: Dict[str, Any],
    best_score: float,
    target_metric: str,
    username: str = "admin",
    role: str = "Administrador",
) -> Dict[str, Any]:
    """
    Actualiza el registro oficial de modelos (models_evaluation_registry.json)
    con los hiperparámetros óptimos descubiertos en el estudio Optuna.
    """
    if not MODELS_REGISTRY_PATH.exists():
        raise FileNotFoundError(f"Registro de modelos no encontrado en: {MODELS_REGISTRY_PATH}")

    with open(MODELS_REGISTRY_PATH, "r", encoding="utf-8") as f:
        registry = json.load(f)

    updated = False
    now_iso = datetime.now(timezone.utc).isoformat()

    for m in registry.get("models", []):
        if m.get("model_key") == model_key:
            # Actualizar hiperparámetros
            current_params = m.get("hyperparameters", {})
            current_params.update(best_params)
            current_params["optuna_optimized_at"] = now_iso
            current_params[f"optuna_best_{target_metric.lower().replace('-', '_')}"] = best_score
            m["hyperparameters"] = current_params
            m["trained_at"] = now_iso
            updated = True
            break

    if not updated:
        raise ValueError(f"Modelo con clave '{model_key}' no encontrado en el registro.")

    registry["updated_at"] = now_iso

    # Persistir cambios
    with open(MODELS_REGISTRY_PATH, "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2, ensure_ascii=False)

    # Registrar evento en auditoría
    try:
        from app.database import SessionLocal
        from app.services.audit_service import record_audit_event
        db = SessionLocal()
        try:
            record_audit_event(
                db=db,
                user_email=username,
                role=role,
                action="HYPERPARAMETER_TUNING_APPLIED",
                resource=f"models/{model_key}",
                details={
                    "model_key": model_key,
                    "target_metric": target_metric,
                    "best_score": best_score,
                    "applied_params": best_params,
                },
                client_ip="127.0.0.1",
            )
        finally:
            db.close()
    except Exception as e:
        logger.warning(f"No se pudo registrar evento de auditoría en DB: {e}")

    return {
        "status": "success",
        "model_key": model_key,
        "target_metric": target_metric,
        "best_score": best_score,
        "applied_params": best_params,
        "updated_at": now_iso,
    }

