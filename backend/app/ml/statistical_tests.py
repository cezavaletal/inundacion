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
    has_both_classes = len(np.unique(y_true_arr)) >= 2
    roc_auc = float(roc_auc_score(y_true_arr, y_prob_arr)) if has_both_classes else float(acc)
    pr_auc = float(average_precision_score(y_true_arr, y_prob_arr)) if has_both_classes else float(rec if np.mean(y_true_arr) > 0 else acc)
    brier = float(brier_score_loss(y_true_arr, y_prob_arr))

    # Puntos diezmados a ~45 nodos para visualización científica exacta en ECharts
    if has_both_classes:
        fpr, tpr, roc_thresh = roc_curve(y_true_arr, y_prob_arr)
    else:
        fpr, tpr = np.array([0.0, 1.0]), np.array([0.0, 1.0])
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


def diebold_mariano_test(
    y_true: np.ndarray,
    y_prob_a: np.ndarray,
    y_prob_b: np.ndarray,
    loss_type: str = "brier",
    max_lag: int = 3,
) -> Dict[str, Any]:
    """
    Prueba de Diebold-Mariano Modificada (Harvey, Leybourne & Newbold, 1997) con estimador
    de varianza consistente ante heterocedasticidad y autocorrelación de Newey-West (HAC)
    para comparar errores probabilísticos de pronóstico (Brier cuadrático o Log-Loss)
    considerando dependencia serial/espacial residual.
    - d_t < 0 indica que Modelo A tiene menor pérdida esperada que Modelo B.
    """
    yt = np.asarray(y_true, dtype=float)
    pa = np.clip(np.asarray(y_prob_a, dtype=float), 1e-6, 1.0 - 1e-6)
    pb = np.clip(np.asarray(y_prob_b, dtype=float), 1e-6, 1.0 - 1e-6)
    n = len(yt)

    if loss_type.lower() == "logloss":
        loss_a = -(yt * np.log(pa) + (1.0 - yt) * np.log(1.0 - pa))
        loss_b = -(yt * np.log(pb) + (1.0 - yt) * np.log(1.0 - pb))
    else:
        loss_a = (yt - pa) ** 2
        loss_b = (yt - pb) ** 2

    d = loss_a - loss_b
    d_mean = float(np.mean(d))
    if n < 8 or np.allclose(d, d[0], atol=1e-12):
        return {
            "loss_type": loss_type,
            "mean_loss_diff_a_minus_b": round(d_mean, 5),
            "dm_hln_statistic": 0.0,
            "p_value": 1.0,
            "significant_alpha_005": False,
            "better_model": "TIE",
        }

    d_centered = d - d_mean
    gamma_0 = float(np.dot(d_centered, d_centered) / n)
    L = max(0, min(int(max_lag), n // 4))
    nw_var = gamma_0
    for lag in range(1, L + 1):
        weight = 1.0 - (lag / (L + 1.0))  # Kernel de Bartlett (Newey-West, garantizado semidefinido positivo)
        gamma_k = float(np.dot(d_centered[lag:], d_centered[:-lag]) / n)
        nw_var += 2.0 * weight * gamma_k

    var_d_bar = max(1e-15, nw_var / n)
    dm_raw = d_mean / np.sqrt(var_d_bar)
    # Corrección de muestra finita HLN (1997) para horizonte efectivo h = L + 1
    h_eff = L + 1
    hln_num = n + 1.0 - 2.0 * h_eff + (h_eff * (h_eff - 1.0)) / n
    hln_factor = np.sqrt(max(0.1, hln_num / n))
    dm_hln = float(dm_raw * hln_factor)
    p_val = float(2.0 * stats.t.sf(abs(dm_hln), df=max(1, n - 1)))

    return {
        "loss_type": loss_type,
        "mean_loss_a": round(float(np.mean(loss_a)), 5),
        "mean_loss_b": round(float(np.mean(loss_b)), 5),
        "mean_loss_diff_a_minus_b": round(d_mean, 5),
        "dm_hln_statistic": round(dm_hln, 4),
        "p_value": round(max(1e-6, p_val), 6),
        "significant_alpha_005": bool(p_val < 0.05),
        "better_model": "MODEL_A" if d_mean < -1e-9 else ("MODEL_B" if d_mean > 1e-9 else "TIE"),
    }


def friedman_omnibus_test(
    block_scores_by_model: Dict[str, List[float]],
    higher_is_better: bool = True,
) -> Dict[str, Any]:
    """
    Prueba ómnibus no paramétrica de Friedman (1940) con corrección F de Iman-Davenport (1980)
    sobre K bloques espaciales o cuencas independientes y M algoritmos comparados.
    """
    model_keys = list(block_scores_by_model.keys())
    m_models = len(model_keys)
    if m_models < 3:
        return {"applicable": False, "reason": "Friedman requiere al menos M >= 3 modelos."}

    mat = np.column_stack([np.asarray(block_scores_by_model[k], dtype=float) for k in model_keys])
    n_blocks = mat.shape[0]
    if n_blocks < 3:
        return {"applicable": False, "reason": "Friedman requiere al menos N >= 3 bloques/cuencas independientes."}

    # Rangos por fila (bloque): rango 1 al mejor desempeño
    ranks = np.zeros_like(mat)
    for i in range(n_blocks):
        row = -mat[i] if higher_is_better else mat[i]
        ranks[i] = stats.rankdata(row, method="average")

    mean_ranks = np.mean(ranks, axis=0)
    stat_chi2, p_chi2 = stats.friedmanchisquare(*[mat[:, j] for j in range(m_models)])
    stat_chi2 = float(stat_chi2)
    p_chi2 = float(p_chi2)

    # Estadístico F de Iman-Davenport (menos conservador que chi2 en K moderado)
    denom = max(1e-9, n_blocks * (m_models - 1) - stat_chi2)
    f_id = float(((n_blocks - 1) * stat_chi2) / denom)
    df1 = m_models - 1
    df2 = (m_models - 1) * (n_blocks - 1)
    p_id = float(stats.f.sf(f_id, df1, df2))

    # Distancia crítica de Nemenyi al 5% (referencia descriptiva)
    q_alpha_approx = 2.850 if m_models == 6 else 2.728
    cd_nemenyi = float(q_alpha_approx * np.sqrt((m_models * (m_models + 1.0)) / (6.0 * n_blocks)))

    return {
        "applicable": True,
        "n_blocks": int(n_blocks),
        "n_models": int(m_models),
        "friedman_chi2": round(stat_chi2, 4),
        "friedman_p_value": round(max(1e-6, p_chi2), 6),
        "iman_davenport_f": round(f_id, 4),
        "iman_davenport_p_value": round(max(1e-6, p_id), 6),
        "significant_alpha_005": bool(p_id < 0.05),
        "nemenyi_critical_difference_005": round(cd_nemenyi, 4),
        "mean_ranks": {model_keys[j]: round(float(mean_ranks[j]), 3) for j in range(m_models)},
    }


def wilcoxon_signed_rank_test(
    scores_a: List[float] | np.ndarray,
    scores_b: List[float] | np.ndarray,
) -> Dict[str, Any]:
    """
    Prueba pareada no paramétrica de rangos con signo de Wilcoxon sobre desempeños por cuenca/bloque.
    Nota científica: exige al menos 6 bloques con diferencias no nulas para alcanzar p < 0.05 bilateral exacta.
    """
    sa = np.asarray(scores_a, dtype=float)
    sb = np.asarray(scores_b, dtype=float)
    diffs = sa - sb
    nonzero = diffs[np.abs(diffs) > 1e-9]
    if len(nonzero) < 5:
        return {
            "applicable": False,
            "n_nonzero_pairs": int(len(nonzero)),
            "statistic_w": 0.0,
            "p_value": 1.0,
            "significant_alpha_005": False,
            "note": "Muestra de bloques insuficiente (< 5 diferencias no nulas) para inferencia Wilcoxon potente.",
        }

    res = stats.wilcoxon(sa, sb, zero_method="wilcox", alternative="two-sided")
    return {
        "applicable": True,
        "n_nonzero_pairs": int(len(nonzero)),
        "median_diff_a_minus_b": round(float(np.median(diffs)), 4),
        "statistic_w": round(float(res.statistic), 4),
        "p_value": round(max(1e-6, float(res.pvalue)), 6),
        "significant_alpha_005": bool(res.pvalue < 0.05),
    }


def apply_multiple_testing_correction(
    comparisons: List[Dict[str, Any]],
    p_key: str = "p_value",
    alpha: float = 0.05,
) -> List[Dict[str, Any]]:
    """
    Aplica corrección por comparaciones múltiples sobre una familia de contrastes de hipótesis:
    1. Procedimiento escalonado de Holm-Bonferroni (control fuerte de FWER <= alpha).
    2. Procedimiento de Benjamini-Hochberg (control de tasa de falsos descubrimientos FDR <= alpha).
    """
    m = len(comparisons)
    if m == 0:
        return []

    raw_p = np.array([float(item.get(p_key, 1.0)) for item in comparisons], dtype=float)
    order = np.argsort(raw_p)

    # 1. Holm-Bonferroni step-down
    holm_adj = np.zeros(m, dtype=float)
    running_max = 0.0
    for rank_idx, orig_idx in enumerate(order):
        adj = raw_p[orig_idx] * (m - rank_idx)
        running_max = max(running_max, adj)
        holm_adj[orig_idx] = min(1.0, running_max)

    # 2. Benjamini-Hochberg step-up
    bh_adj = np.zeros(m, dtype=float)
    running_min = 1.0
    for rank_rev in range(m - 1, -1, -1):
        orig_idx = order[rank_rev]
        adj = raw_p[orig_idx] * m / (rank_rev + 1.0)
        running_min = min(running_min, adj)
        bh_adj[orig_idx] = min(1.0, running_min)

    enriched: List[Dict[str, Any]] = []
    for idx, item in enumerate(comparisons):
        out = dict(item)
        out["p_holm_bonferroni"] = round(max(1e-6, float(holm_adj[idx])), 6)
        out["p_benjamini_hochberg"] = round(max(1e-6, float(bh_adj[idx])), 6)
        out["significant_holm_005"] = bool(holm_adj[idx] < alpha)
        out["significant_fdr_005"] = bool(bh_adj[idx] < alpha)
        enriched.append(out)
    return enriched

