"""
Secciones 5.3, 7, 8 y 9 del Protocolo Científico SIPGI-IA:
Poscalibración Probabilística en D_val (Platt / Isotónica), Diagnóstico de Calibración (ECE, MCE, BSS, Tjur R²),
Cobertura de Intervalos Predictivos, Optimización Restringida de Umbral Operativo (tau*)
y Selección Multicriterio del Modelo Campeón con Navaja de Ockham Estadística.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, f1_score, log_loss, recall_score
from sklearn.model_selection import StratifiedKFold

from app.ml.statistical_tests import delong_roc_test


def _safe_logit(probs: np.ndarray, eps: float = 1e-5) -> np.ndarray:
    p = np.clip(np.asarray(probs, dtype=float), eps, 1.0 - eps)
    return np.log(p / (1.0 - p))


def compute_calibration_diagnostics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    n_bins: int = 8,
) -> Dict[str, Any]:
    """
    Calcula métricas estrictamente propias de calibración e incertidumbre probabilística:
    - Brier Score y Log-Loss (entropía cruzada binaria).
    - Brier Skill Score (BSS = 1 - Brier / Brier_climatologia): análogo probabilístico riguroso de R².
    - Coeficiente de discriminación R² de Tjur (E[p | Y=1] - E[p | Y=0]).
    - Expected Calibration Error (ECE) y Maximum Calibration Error (MCE) en octiles/deciles.
    - Curva de confiabilidad (diagrama de calibración).
    """
    yt = np.asarray(y_true, dtype=int)
    yp = np.clip(np.asarray(y_prob, dtype=float), 1e-6, 1.0 - 1e-6)
    n = max(1, len(yt))

    brier = float(brier_score_loss(yt, yp))
    ll = float(log_loss(yt, yp, labels=[0, 1]))
    prevalence = float(np.mean(yt))
    brier_ref = max(1e-9, prevalence * (1.0 - prevalence))
    bss = 1.0 - (brier / brier_ref)

    pos_mean = float(np.mean(yp[yt == 1])) if np.any(yt == 1) else 0.0
    neg_mean = float(np.mean(yp[yt == 0])) if np.any(yt == 0) else 0.0
    tjur_r2 = pos_mean - neg_mean

    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    mce = 0.0
    bins_report: List[Dict[str, Any]] = []

    for b in range(n_bins):
        low, high = bin_edges[b], bin_edges[b + 1]
        if b == n_bins - 1:
            mask = (yp >= low) & (yp <= high)
        else:
            mask = (yp >= low) & (yp < high)
        cnt = int(np.sum(mask))
        if cnt > 0:
            mean_p = float(np.mean(yp[mask]))
            obs_f = float(np.mean(yt[mask]))
            gap = abs(mean_p - obs_f)
            ece += (cnt / n) * gap
            mce = max(mce, gap)
            bins_report.append(
                {
                    "bin_index": b + 1,
                    "range": f"[{low:.2f}, {high:.2f}]",
                    "count": cnt,
                    "mean_predicted_prob": round(mean_p, 4),
                    "observed_frequency": round(obs_f, 4),
                    "abs_calibration_gap": round(gap, 4),
                }
            )

    return {
        "brier_score": round(brier, 4),
        "log_loss": round(ll, 4),
        "brier_skill_score_r2": round(float(bss), 4),
        "tjur_discrimination_r2": round(float(tjur_r2), 4),
        "ece": round(float(ece), 4),
        "mce": round(float(mce), 4),
        "reliability_bins": bins_report,
    }


def compute_predictive_interval_summary(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    epistemic_std: Optional[np.ndarray] = None,
    confidence: float = 0.90,
) -> Dict[str, float]:
    """
    Cuantifica intervalos de incertidumbre predictiva sobre la probabilidad de inundación p(s)
    y verifica cobertura empírica calibrada por bandas.
    """
    yt = np.asarray(y_true, dtype=float)
    yp = np.clip(np.asarray(y_prob, dtype=float), 1e-4, 1.0 - 1e-4)
    z_val = 1.64485 if abs(confidence - 0.90) < 0.02 else 1.95996

    if epistemic_std is not None:
        sigma = np.asarray(epistemic_std, dtype=float)
    else:
        # Desviación estándar epistémica aproximada en escala de probabilidad binomial local
        sigma = np.sqrt(yp * (1.0 - yp) / 25.0)

    lower = np.clip(yp - z_val * sigma, 0.0, 1.0)
    upper = np.clip(yp + z_val * sigma, 0.0, 1.0)
    mean_width = float(np.mean(upper - lower))

    # Consistencia probabilística: E[Y] dentro del intervalo agregado por deciles/grupos
    covered_bins = 0
    total_bins = 0
    order = np.argsort(yp)
    chunks = np.array_split(order, min(10, max(2, len(yp) // 12)))
    for ch in chunks:
        if len(ch) < 3:
            continue
        total_bins += 1
        emp_rate = float(np.mean(yt[ch]))
        lo_b = max(0.0, float(np.mean(lower[ch])) - 1.645 * np.sqrt(emp_rate * (1.0 - emp_rate) / len(ch)))
        hi_b = min(1.0, float(np.mean(upper[ch])) + 1.645 * np.sqrt(emp_rate * (1.0 - emp_rate) / len(ch)))
        if lo_b <= emp_rate <= hi_b:
            covered_bins += 1

    coverage_rate = float(covered_bins / max(1, total_bins))
    return {
        "confidence_level": round(confidence, 2),
        "mean_interval_width": round(mean_width, 4),
        "mean_epistemic_std": round(float(np.mean(sigma)), 4),
        "empirical_group_coverage": round(coverage_rate, 4),
    }


class ProbabilityCalibratorWrapper:
    """
    Poscalibrador probabilístico ajustado exclusivamente sobre D_val (15%):
    Compara mediante CV interna en D_val `raw` vs `platt_sigmoid` (siempre) vs `isotonic` (solo si N_val >= 250).
    Adopta la transformación únicamente si reduce el Brier Score en al menos `min_brier_gain = 0.001`.
    """

    def __init__(self, method_preference: str = "auto", min_brier_gain: float = 0.001, seed: int = 42):
        self.method_preference = method_preference
        self.min_brier_gain = min_brier_gain
        self.seed = seed
        self.selected_method_: str = "raw"
        self.platt_model_: Optional[LogisticRegression] = None
        self.isotonic_model_: Optional[IsotonicRegression] = None
        self.brier_before_: float = 0.0
        self.brier_after_: float = 0.0

    def fit(self, y_val: np.ndarray, p_val_raw: np.ndarray) -> "ProbabilityCalibratorWrapper":
        yv = np.asarray(y_val, dtype=int)
        pv = np.clip(np.asarray(p_val_raw, dtype=float), 1e-5, 1.0 - 1e-5)
        self.brier_before_ = float(brier_score_loss(yv, pv))
        self.brier_after_ = self.brier_before_

        if self.method_preference == "none" or len(np.unique(yv)) < 2 or len(yv) < 20:
            self.selected_method_ = "raw"
            return self

        # Evaluación OOF de 3 folds en D_val para evitar sobreajuste del propio calibrador
        skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=self.seed)
        oof_platt = np.zeros_like(pv)
        oof_iso = np.zeros_like(pv)
        allow_iso = len(yv) >= 250 and self.method_preference in ("auto", "isotonic")

        logits = _safe_logit(pv).reshape(-1, 1)
        for tr_i, va_i in skf.split(logits, yv):
            lr = LogisticRegression(C=10.0, solver="lbfgs", random_state=self.seed)
            lr.fit(logits[tr_i], yv[tr_i])
            oof_platt[va_i] = lr.predict_proba(logits[va_i])[:, 1]

            if allow_iso:
                iso = IsotonicRegression(out_of_bounds="clip")
                iso.fit(pv[tr_i], yv[tr_i])
                oof_iso[va_i] = iso.transform(pv[va_i])

        brier_platt = float(brier_score_loss(yv, oof_platt))
        brier_iso = float(brier_score_loss(yv, oof_iso)) if allow_iso else 999.0

        best_cand = "raw"
        best_brier = self.brier_before_

        if self.method_preference in ("auto", "platt", "sigmoid"):
            if self.brier_before_ - brier_platt >= self.min_brier_gain:
                best_cand = "platt_sigmoid"
                best_brier = brier_platt

        if allow_iso and (self.brier_before_ - brier_iso >= self.min_brier_gain) and (brier_iso < best_brier):
            best_cand = "isotonic"
            best_brier = brier_iso

        self.selected_method_ = best_cand
        self.brier_after_ = best_brier

        if best_cand == "platt_sigmoid":
            self.platt_model_ = LogisticRegression(C=10.0, solver="lbfgs", random_state=self.seed)
            self.platt_model_.fit(logits, yv)
        elif best_cand == "isotonic":
            self.isotonic_model_ = IsotonicRegression(out_of_bounds="clip")
            self.isotonic_model_.fit(pv, yv)

        return self

    def transform(self, p_raw: np.ndarray) -> np.ndarray:
        pv = np.clip(np.asarray(p_raw, dtype=float), 1e-5, 1.0 - 1e-5)
        if self.selected_method_ == "platt_sigmoid" and self.platt_model_ is not None:
            logits = _safe_logit(pv).reshape(-1, 1)
            return np.clip(self.platt_model_.predict_proba(logits)[:, 1], 1e-5, 1.0 - 1e-5)
        if self.selected_method_ == "isotonic" and self.isotonic_model_ is not None:
            return np.clip(self.isotonic_model_.transform(pv), 1e-5, 1.0 - 1e-5)
        return pv

    def get_summary(self) -> Dict[str, Any]:
        return {
            "selected_method": self.selected_method_,
            "val_brier_before": round(self.brier_before_, 4),
            "val_brier_after_oof": round(self.brier_after_, 4),
            "brier_improvement": round(self.brier_before_ - self.brier_after_, 4),
        }


def optimize_operational_threshold(
    y_val: np.ndarray,
    p_val: np.ndarray,
    min_recall: float = 0.85,
) -> Dict[str, float]:
    """
    Determina en D_val (15%) el umbral operativo óptimo tau* en [0.25, 0.75] que maximiza F1
    sujeto a la restricción humanitaria Recall >= `min_recall` (respaldo F_beta=2 si ningún umbral cumple).
    """
    yv = np.asarray(y_val, dtype=int)
    pv = np.asarray(p_val, dtype=float)
    grid = np.linspace(0.25, 0.75, 101)

    best_tau = 0.50
    best_f1 = -1.0
    best_rec = 0.0
    feasible_found = False

    for tau in grid:
        preds = (pv >= tau).astype(int)
        rec = float(recall_score(yv, preds, zero_division=0))
        f1 = float(f1_score(yv, preds, zero_division=0))
        if rec >= min_recall and f1 > best_f1:
            feasible_found = True
            best_f1 = f1
            best_tau = float(tau)
            best_rec = rec

    if not feasible_found:
        best_f2 = -1.0
        for tau in grid:
            preds = (pv >= tau).astype(int)
            tp = float(np.sum((yv == 1) & (preds == 1)))
            fp = float(np.sum((yv == 0) & (preds == 1)))
            fn = float(np.sum((yv == 1) & (preds == 0)))
            f2 = (5.0 * tp) / max(1.0, 5.0 * tp + 4.0 * fn + fp)
            if f2 > best_f2:
                best_f2 = f2
                best_tau = float(tau)
                best_rec = float(recall_score(yv, preds, zero_division=0))
                best_f1 = float(f1_score(yv, preds, zero_division=0))

    return {
        "optimal_threshold": round(best_tau, 3),
        "val_f1_at_optimal": round(max(0.0, best_f1), 4),
        "val_recall_at_optimal": round(best_rec, 4),
        "satisfied_min_recall": bool(feasible_found),
    }


COMPLEXITY_PARSIMONY_RANK = {
    "XGBOOST": 1,
    "RANDOM_FOREST": 2,
    "LIGHTGBM": 3,
    "HYBRID_RF_XGB": 4,
    "HYBRID_CNN_LSTM": 5,
}


def select_champion_on_validation(
    candidates: List[Dict[str, Any]],
    y_val: np.ndarray,
    val_probs_map: Dict[str, np.ndarray],
) -> Dict[str, Any]:
    """
    Selecciona el modelo campeón exclusivamente sobre D_val (15%) mediante el puntaje multicriterio S_champ
    (Entregable 7) y aplica desempate por parsimonia (Navaja de Ockham Estadística) cuando |ΔS| < 0.005
    y DeLong p >= 0.05 en D_val.
    """
    ai_models = [c for c in candidates if c["model_key"] != "RULE_BASELINE"]
    for cand in ai_models:
        mv = cand["metrics_val_opt"]
        std_blk = cand["spatial_cv_train_summary"]["std_block_f1"]
        moran_p = cand["val_residuals_morans_i"]["p_value"]
        moran_penalty = 0.05 if moran_p < 0.05 else 0.0

        s_champ = (
            0.30 * mv["pr_auc"]
            + 0.25 * mv["recall"]
            + 0.15 * mv["f1_score"]
            + 0.15 * (1.0 - mv["brier_score"])
            + 0.15 * mv["roc_auc"]
            - 0.10 * std_blk
            - moran_penalty
        )
        cand["s_champ_validation_score"] = round(float(s_champ), 4)
        cand["moran_penalty_applied"] = moran_penalty

    ai_models.sort(key=lambda m: m["s_champ_validation_score"], reverse=True)
    top1 = ai_models[0]
    tie_break_applied = False
    tie_break_reason = "Ganador directo por máximo puntaje compuesto S_champ en validación D_val (15%)."

    if len(ai_models) >= 2:
        top2 = ai_models[1]
        if abs(top1["s_champ_validation_score"] - top2["s_champ_validation_score"]) < 0.005:
            dl = delong_roc_test(y_val, val_probs_map[top1["model_key"]], val_probs_map[top2["model_key"]])
            if dl["p_value"] >= 0.05:
                # Orden lexicográfico: 1) menor Brier en validación, 2) menor dispersión inter-bloque, 3) parsimonia
                key1 = (
                    round(top1["metrics_val_opt"]["brier_score"], 4),
                    round(top1["spatial_cv_train_summary"]["std_block_f1"], 4),
                    COMPLEXITY_PARSIMONY_RANK.get(top1["model_key"], 99),
                )
                key2 = (
                    round(top2["metrics_val_opt"]["brier_score"], 4),
                    round(top2["spatial_cv_train_summary"]["std_block_f1"], 4),
                    COMPLEXITY_PARSIMONY_RANK.get(top2["model_key"], 99),
                )
                if key2 < key1:
                    top1 = top2
                    tie_break_applied = True
                    tie_break_reason = (
                        f"Empate estadístico en D_val (|ΔS_champ| < 0.005 y DeLong p = {dl['p_value']:.4f} >= 0.05); "
                        f"seleccionado '{top1['display_name']}' por mejor calibración Brier / estabilidad / parsimonia."
                    )

    return {
        "champion_key": top1["model_key"],
        "champion_display_name": top1["display_name"],
        "champion_s_champ_score": top1["s_champ_validation_score"],
        "tie_break_applied": tie_break_applied,
        "selection_rule_explanation": tie_break_reason,
        "ranking_table": [
            {
                "rank": idx + 1,
                "model_key": m["model_key"],
                "display_name": m["display_name"],
                "s_champ_score": m["s_champ_validation_score"],
                "val_pr_auc": m["metrics_val_opt"]["pr_auc"],
                "val_recall": m["metrics_val_opt"]["recall"],
                "val_brier": m["metrics_val_opt"]["brier_score"],
                "optimal_threshold": m["optimal_threshold"],
            }
            for idx, m in enumerate(ai_models)
        ],
    }
