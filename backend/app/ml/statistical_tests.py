"""
Fase 4 y 5 CRISP-DM: Evaluación Estadística Rigurosa y Pruebas de Hipótesis entre Modelos.

Implementa:
1. Métricas completas: Matriz de confusión, Accuracy, Precision, Recall (Sensibilidad),
   Especificidad, F1-score, Curvas ROC, AUC-ROC, Curvas Precision-Recall y AUC-PR.
2. Bootstrap Estratificado (B = 1000 iteraciones) para Intervalos de Confianza al 95%.
3. Prueba de McNemar (con corrección de continuidad de Edwards y prueba exacta binomial)
   para comparar errores de clasificación sobre las mismas observaciones.
4. Prueba No Paramétrica de DeLong para comparar estadísticamente curvas ROC correlacionadas.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple
import numpy as np
from scipy import stats
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)


def compute_classification_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.50,
) -> Dict[str, Any]:
    """Calcula todas las métricas puntuales y las curvas ROC y Precision-Recall."""
    y_true_arr = np.asarray(y_true, dtype=int)
    y_prob_arr = np.clip(np.asarray(y_prob, dtype=float), 1e-6, 1.0 - 1e-6)
    y_pred_arr = (y_prob_arr >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(y_true_arr, y_pred_arr, labels=[0, 1]).ravel()
    acc = float(accuracy_score(y_true_arr, y_pred_arr))
    prec = float(precision_score(y_true_arr, y_pred_arr, zero_division=0))
    rec = float(recall_score(y_true_arr, y_pred_arr, zero_division=0))  # Sensibilidad
    spec = float(tn / max(1, (tn + fp)))  # Especificidad
    f1 = float(f1_score(y_true_arr, y_pred_arr, zero_division=0))
    roc_auc = float(roc_auc_score(y_true_arr, y_prob_arr))
    pr_auc = float(average_precision_score(y_true_arr, y_prob_arr))
    brier = float(brier_score_loss(y_true_arr, y_prob_arr))

    # Puntos diezmados a ~45 nodos para visualización científica exacta en ECharts
    fpr, tpr, roc_thresh = roc_curve(y_true_arr, y_prob_arr)
    roc_idx = np.linspace(0, len(fpr) - 1, min(45, len(fpr)), dtype=int)

    prec_curve, rec_curve, _ = precision_recall_curve(y_true_arr, y_prob_arr)
    pr_idx = np.linspace(0, len(prec_curve) - 1, min(45, len(prec_curve)), dtype=int)

    # Puntaje compuesto para Gestión del Riesgo (Penaliza fuertemente Falsos Negativos)
    risk_composite_score = (
        0.35 * pr_auc
        + 0.30 * rec
        + 0.20 * f1
        + 0.15 * roc_auc
    )

    return {
        "threshold": round(float(threshold), 3),
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "sensitivity": round(rec, 4),
        "specificity": round(spec, 4),
        "f1_score": round(f1, 4),
        "roc_auc": round(roc_auc, 4),
        "pr_auc": round(pr_auc, 4),
        "brier_score": round(brier, 4),
        "risk_management_score": round(float(risk_composite_score), 4),
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
        "roc_curve": {
            "fpr": np.round(fpr[roc_idx], 4).tolist(),
            "tpr": np.round(tpr[roc_idx], 4).tolist(),
        },
        "pr_curve": {
            "recall": np.round(rec_curve[pr_idx], 4).tolist(),
            "precision": np.round(prec_curve[pr_idx], 4).tolist(),
        },
    }


def compute_bootstrap_confidence_intervals(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.50,
    n_bootstraps: int = 1000,
    seed: int = 42,
) -> Dict[str, Dict[str, float]]:
    """
    Calcula intervalos de confianza al 95% (percentiles 2.5% y 97.5%) mediante Bootstrap
    Estratificado sobre las predicciones del conjunto de evaluación.
    """
    rng = np.random.default_rng(seed)
    y_t = np.asarray(y_true, dtype=int)
    y_p = np.asarray(y_prob, dtype=float)
    y_hat = (y_p >= threshold).astype(int)

    pos_idx = np.where(y_t == 1)[0]
    neg_idx = np.where(y_t == 0)[0]
    n_pos = len(pos_idx)
    n_neg = len(neg_idx)

    metrics_samples: Dict[str, List[float]] = {
        "accuracy": [],
        "precision": [],
        "recall": [],
        "specificity": [],
        "f1_score": [],
        "roc_auc": [],
        "pr_auc": [],
    }

    for _ in range(n_bootstraps):
        b_pos = rng.choice(pos_idx, size=n_pos, replace=True)
        b_neg = rng.choice(neg_idx, size=n_neg, replace=True)
        b_idx = np.concatenate([b_pos, b_neg])

        yt_b = y_t[b_idx]
        yp_b = y_p[b_idx]
        yh_b = y_hat[b_idx]

        tp = float(np.sum((yt_b == 1) & (yh_b == 1)))
        tn = float(np.sum((yt_b == 0) & (yh_b == 0)))
        fp = float(np.sum((yt_b == 0) & (yh_b == 1)))
        fn = float(np.sum((yt_b == 1) & (yh_b == 0)))

        acc = (tp + tn) / max(1.0, tp + tn + fp + fn)
        prec = tp / max(1.0, tp + fp)
        rec = tp / max(1.0, tp + fn)
        spec = tn / max(1.0, tn + fp)
        f1 = (2.0 * prec * rec) / max(1e-9, prec + rec)

        metrics_samples["accuracy"].append(acc)
        metrics_samples["precision"].append(prec)
        metrics_samples["recall"].append(rec)
        metrics_samples["specificity"].append(spec)
        metrics_samples["f1_score"].append(f1)
        metrics_samples["roc_auc"].append(float(roc_auc_score(yt_b, yp_b)))
        metrics_samples["pr_auc"].append(float(average_precision_score(yt_b, yp_b)))

    ci_result: Dict[str, Dict[str, float]] = {}
    for m_name, vals in metrics_samples.items():
        arr = np.asarray(vals, dtype=float)
        ci_result[m_name] = {
            "mean": round(float(np.mean(arr)), 4),
            "std_error": round(float(np.std(arr, ddof=1)), 4),
            "ci95_lower": round(float(np.percentile(arr, 2.5)), 4),
            "ci95_upper": round(float(np.percentile(arr, 97.5)), 4),
        }
    return ci_result


def mcnemar_paired_test(
    y_true: np.ndarray,
    y_pred_a: np.ndarray,
    y_pred_b: np.ndarray,
) -> Dict[str, Any]:
    """
    Prueba de McNemar para comparar los errores de clasificación de dos modelos A y B
    evaluados sobre exactamente las mismas observaciones.
    - n10 (b): Modelo A acierta y Modelo B falla.
    - n01 (c): Modelo A falla y Modelo B acierta.
    """
    yt = np.asarray(y_true, dtype=int)
    ya = np.asarray(y_pred_a, dtype=int)
    yb = np.asarray(y_pred_b, dtype=int)

    correct_a = ya == yt
    correct_b = yb == yt

    n11 = int(np.sum(correct_a & correct_b))
    n10 = int(np.sum(correct_a & (~correct_b)))  # b: A correcto, B incorrecto
    n01 = int(np.sum((~correct_a) & correct_b))  # c: A incorrecto, B correcto
    n00 = int(np.sum((~correct_a) & (~correct_b)))

    discordant = n10 + n01
    if discordant == 0:
        chi2_stat = 0.0
        p_val = 1.0
    else:
        # Estadístico Chi-cuadrado con corrección de continuidad de Edwards
        chi2_stat = float(((abs(n10 - n01) - 1.0) ** 2) / discordant)
        if discordant < 25:
            # Prueba binomial exacta bilateral cuando b + c < 25
            p_val = float(stats.binomtest(k=min(n10, n01), n=discordant, p=0.5, alternative="two-sided").pvalue)
        else:
            p_val = float(1.0 - stats.chi2.cdf(chi2_stat, df=1))

    return {
        "both_correct_n11": n11,
        "a_correct_b_wrong_n10": n10,
        "a_wrong_b_correct_n01": n01,
        "both_wrong_n00": n00,
        "statistic_chi2": round(chi2_stat, 4),
        "p_value": round(max(1e-6, p_val), 6),
        "significant_alpha_005": bool(p_val < 0.05),
        "better_model": "MODEL_A" if n10 > n01 else ("MODEL_B" if n01 > n10 else "TIE"),
    }


def _delong_structural_components(y_true: np.ndarray, y_scores: np.ndarray) -> Tuple[float, np.ndarray, np.ndarray]:
    """
    Calcula el estadístico AUC de Mann-Whitney y los componentes estructurales V10 y V01
    de DeLong et al. (1988) para una curva ROC.
    """
    pos_scores = y_scores[y_true == 1]
    neg_scores = y_scores[y_true == 0]
    m = len(pos_scores)
    n = len(neg_scores)

    # Matriz de comparación (m x n): I(X_i > Y_j) + 0.5 * I(X_i == Y_j)
    diff = pos_scores[:, None] - neg_scores[None, :]
    psi = np.where(diff > 0, 1.0, np.where(diff == 0, 0.5, 0.0))

    auc = float(np.mean(psi))
    v10 = np.mean(psi, axis=1)  # Media sobre negativos para cada positivo (m,)
    v01 = np.mean(psi, axis=0)  # Media sobre positivos para cada negativo (n,)
    return auc, v10, v01


def delong_roc_test(
    y_true: np.ndarray,
    y_prob_a: np.ndarray,
    y_prob_b: np.ndarray,
) -> Dict[str, Any]:
    """
    Prueba No Paramétrica de DeLong (1988) para contrastar H0: AUC(Modelo A) == AUC(Modelo B)
    sobre dos curvas ROC correlacionadas evaluadas en las mismas observaciones.
    """
    yt = np.asarray(y_true, dtype=int)
    pa = np.asarray(y_prob_a, dtype=float)
    pb = np.asarray(y_prob_b, dtype=float)

    auc_a, v10_a, v01_a = _delong_structural_components(yt, pa)
    auc_b, v10_b, v01_b = _delong_structural_components(yt, pb)

    m = len(v10_a)
    n = len(v01_a)

    s10 = np.cov(np.vstack([v10_a, v10_b]), ddof=1)
    s01 = np.cov(np.vstack([v01_a, v01_b]), ddof=1)
    cov_matrix = (s10 / max(1, m)) + (s01 / max(1, n))

    var_diff = float(cov_matrix[0, 0] + cov_matrix[1, 1] - 2.0 * cov_matrix[0, 1])
    delta_auc = auc_a - auc_b

    if var_diff <= 1e-12:
        z_stat = 0.0
        p_val = 1.0
    else:
        z_stat = float(delta_auc / np.sqrt(var_diff))
        p_val = float(2.0 * (1.0 - stats.norm.cdf(abs(z_stat))))

    return {
        "auc_a": round(auc_a, 4),
        "auc_b": round(auc_b, 4),
        "delta_auc": round(delta_auc, 4),
        "z_statistic": round(z_stat, 4),
        "p_value": round(max(1e-6, p_val), 6),
        "significant_alpha_005": bool(p_val < 0.05),
    }

