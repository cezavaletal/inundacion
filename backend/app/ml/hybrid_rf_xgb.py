"""
Fase 4 CRISP-DM / Protocolo Científico SIPGI-IA (Secciones 5 y 8):
Modelo Híbrido 1 — Random Forest + XGBoost mediante Generalización Apilada Espacialmente Consciente
con Incertidumbre Epistémica Inter-Árbol y Modulación Hidro-Topográfica (Spatial OOF Stacked Hybrid).

Incorpora correcciones del protocolo:
1. Buffer geodésico Haversine (`coords` + `buffer_km`) durante la generación de predicciones Out-of-Fold
   en Nivel 1 para eliminar fuga espacial entre bloques adyacentes (Vector L3).
2. Soporte para penalización L2 y ElasticNet (`meta_penalty`, `meta_l1_ratio`) y escalamiento `logit_scale`.
3. Retrocompatibilidad explícita con alias `meta_C` y parámetros rápidos de Optuna.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple
import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier

from app.config import FEATURE_COLUMNS, settings
from app.ml.spatial_cv import compute_haversine_min_dist_km


class SpatialStackedRFXGBHybrid(BaseEstimator, ClassifierMixin):
    """
    Arquitectura Híbrida de 2 Niveles (Random Forest + XGBoost) con incertidumbre inter-árbol
    y modulación hidro-topográfica entrenada mediante Spatial Out-of-Fold libre de fuga.
    """

    def __init__(
        self,
        rf_params: Optional[Dict[str, Any]] = None,
        xgb_params: Optional[Dict[str, Any]] = None,
        meta_c: float = 1.2,
        meta_C: Optional[float] = None,
        meta_penalty: str = "l2",
        meta_l1_ratio: float = 0.25,
        logit_scale: float = 5.0,
        buffer_km: float = 1.67,
        rf_n_estimators: Optional[int] = None,
        xgb_n_estimators: Optional[int] = None,
        xgb_learning_rate: Optional[float] = None,
        random_state: int = settings.random_seed,
    ):
        base_rf = dict(
            rf_params
            or {
                "n_estimators": 180,
                "max_depth": 9,
                "min_samples_split": 5,
                "min_samples_leaf": 2,
                "max_features": "sqrt",
            }
        )
        base_xgb = dict(
            xgb_params
            or {
                "n_estimators": 160,
                "max_depth": 5,
                "learning_rate": 0.06,
                "subsample": 0.85,
                "colsample_bytree": 0.80,
                "reg_alpha": 0.15,
                "reg_lambda": 1.5,
            }
        )
        if rf_n_estimators is not None:
            base_rf["n_estimators"] = int(rf_n_estimators)
        if xgb_n_estimators is not None:
            base_xgb["n_estimators"] = int(xgb_n_estimators)
        if xgb_learning_rate is not None:
            base_xgb["learning_rate"] = float(xgb_learning_rate)

        self.rf_params = base_rf
        self.xgb_params = base_xgb
        self.meta_c = float(meta_C if meta_C is not None else meta_c)
        self.meta_C = meta_C
        self.meta_penalty = meta_penalty
        self.meta_l1_ratio = float(meta_l1_ratio)
        self.logit_scale = float(logit_scale)
        self.buffer_km = float(buffer_km)
        self.rf_n_estimators = rf_n_estimators
        self.xgb_n_estimators = xgb_n_estimators
        self.xgb_learning_rate = xgb_learning_rate
        self.random_state = int(random_state)

        self.rf_model_: Optional[RandomForestClassifier] = None
        self.xgb_model_: Optional[XGBClassifier] = None
        self.meta_learner_: Optional[LogisticRegression] = None
        self.context_indices_ = [
            FEATURE_COLUMNS.index("twi"),
            FEATURE_COLUMNS.index("slope_deg"),
            FEATURE_COLUMNS.index("dist_river_m"),
            FEATURE_COLUMNS.index("antecedent_precip_api_mm"),
        ]

    def _make_rf(self) -> RandomForestClassifier:
        clean_p = {k: v for k, v in self.rf_params.items() if k not in ("class_weight", "best_spatial_cv_pr_auc")}
        return RandomForestClassifier(
            **clean_p,
            class_weight="balanced_subsample",
            random_state=self.random_state,
            n_jobs=-1,
        )

    def _make_xgb(self, scale_pos_weight: float = 1.0) -> XGBClassifier:
        clean_p = {
            k: v
            for k, v in self.xgb_params.items()
            if k not in ("scale_pos_weight", "best_spatial_cv_pr_auc", "best_iteration")
        }
        return XGBClassifier(
            **clean_p,
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            random_state=self.random_state,
            n_jobs=2,
        )

    @staticmethod
    def _rf_proba_and_uncertainty(rf: RandomForestClassifier, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Calcula la probabilidad media de RF y la desviación estándar epistémica entre sus árboles."""
        tree_preds = np.asarray([tree.predict_proba(X)[:, 1] for tree in rf.estimators_], dtype=float)
        mean_prob = np.mean(tree_preds, axis=0)
        std_uncertainty = np.std(tree_preds, axis=0)
        return mean_prob, std_uncertainty

    def _build_meta_features(
        self,
        X: np.ndarray,
        p_rf: np.ndarray,
        std_rf: np.ndarray,
        p_xgb: np.ndarray,
    ) -> np.ndarray:
        """Construye el vector de 11 meta-características contextuales para el Nivel 2."""
        eps = 1e-5
        p_xgb_clip = np.clip(p_xgb, eps, 1.0 - eps)
        scale_div = max(1.0, self.logit_scale)
        logit_xgb = np.log(p_xgb_clip / (1.0 - p_xgb_clip)) / scale_div
        disagreement = np.abs(p_rf - p_xgb)
        synergy = p_rf * p_xgb

        ctx = X[:, self.context_indices_]  # [twi_z, slope_z, dist_river_z, api_z]
        twi_mod_xgb = ctx[:, 0] * p_xgb
        slope_mod_rf = ctx[:, 1] * p_rf
        api_mod_synergy = ctx[:, 3] * synergy

        return np.column_stack(
            [
                p_rf,
                p_xgb,
                std_rf,
                logit_xgb,
                disagreement,
                synergy,
                twi_mod_xgb,
                slope_mod_rf,
                api_mod_synergy,
                ctx[:, 0],
                ctx[:, 2],
            ]
        )

    def _make_meta_learner(self) -> LogisticRegression:
        if self.meta_penalty == "elasticnet":
            return LogisticRegression(
                C=self.meta_c,
                l1_ratio=self.meta_l1_ratio,
                solver="saga",
                class_weight="balanced",
                max_iter=1000,
                random_state=self.random_state,
            )
        return LogisticRegression(
            C=self.meta_c,
            solver="lbfgs",
            class_weight="balanced",
            max_iter=1000,
            random_state=self.random_state,
        )

    def compute_spatial_oof_signals(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        spatial_blocks: Optional[np.ndarray] = None,
        coords_train: Optional[np.ndarray] = None,
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Genera señales Out-of-Fold espaciales aplicando buffer Haversine opcional."""
        n_samples = len(X_train)
        pos_c = max(1, int(np.sum(y_train == 1)))
        neg_c = max(1, int(np.sum(y_train == 0)))
        spw = round(neg_c / pos_c, 3)

        oof_p_rf = np.zeros(n_samples, dtype=float)
        oof_std_rf = np.zeros(n_samples, dtype=float)
        oof_p_xgb = np.zeros(n_samples, dtype=float)

        if spatial_blocks is None or len(np.unique(spatial_blocks)) < 2:
            spatial_blocks = np.arange(n_samples) % 5

        unique_blocks = np.unique(spatial_blocks)
        for blk in unique_blocks:
            val_mask = spatial_blocks == blk
            cand_tr = np.where(~val_mask)[0]
            val_pos = np.where(val_mask)[0]

            if coords_train is not None and self.buffer_km > 0 and len(cand_tr) > 15 and len(val_pos) > 0:
                min_d = compute_haversine_min_dist_km(coords_train[cand_tr], coords_train[val_pos])
                kept_tr = cand_tr[min_d >= self.buffer_km]
                if len(kept_tr) >= 15 and len(np.unique(y_train[kept_tr])) >= 2:
                    cand_tr = kept_tr

            rf_fold = self._make_rf()
            xgb_fold = self._make_xgb(scale_pos_weight=spw)

            rf_fold.fit(X_train[cand_tr], y_train[cand_tr])
            xgb_fold.fit(X_train[cand_tr], y_train[cand_tr])

            p_rf_f, std_rf_f = self._rf_proba_and_uncertainty(rf_fold, X_train[val_pos])
            p_xgb_f = xgb_fold.predict_proba(X_train[val_pos])[:, 1]

            oof_p_rf[val_pos] = p_rf_f
            oof_std_rf[val_pos] = std_rf_f
            oof_p_xgb[val_pos] = p_xgb_f

        return oof_p_rf, oof_std_rf, oof_p_xgb

    def fit(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        spatial_blocks: Optional[np.ndarray] = None,
        coords_train: Optional[np.ndarray] = None,
        cached_oof: Optional[Tuple[np.ndarray, np.ndarray, np.ndarray]] = None,
    ) -> "SpatialStackedRFXGBHybrid":
        """Entrena Nivel 1 mediante Spatial OOF, ajusta Nivel 2 y reentrena Nivel 1 en `X_train`."""
        pos_c = max(1, int(np.sum(y_train == 1)))
        neg_c = max(1, int(np.sum(y_train == 0)))
        spw = round(neg_c / pos_c, 3)

        if cached_oof is not None:
            oof_p_rf, oof_std_rf, oof_p_xgb = cached_oof
        else:
            oof_p_rf, oof_std_rf, oof_p_xgb = self.compute_spatial_oof_signals(
                X_train, y_train, spatial_blocks=spatial_blocks, coords_train=coords_train
            )

        meta_X_oof = self._build_meta_features(X_train, oof_p_rf, oof_std_rf, oof_p_xgb)
        self.meta_learner_ = self._make_meta_learner()
        self.meta_learner_.fit(meta_X_oof, y_train)

        self.rf_model_ = self._make_rf().fit(X_train, y_train)
        self.xgb_model_ = self._make_xgb(scale_pos_weight=spw).fit(X_train, y_train)
        return self

    def predict_proba_with_uncertainty(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Retorna matriz de probabilidades (N, 2) y vector de incertidumbre inter-árbol sigma_RF (N,)."""
        if self.rf_model_ is None or self.xgb_model_ is None or self.meta_learner_ is None:
            raise RuntimeError("El modelo híbrido RF+XGBoost no ha sido entrenado.")
        p_rf, std_rf = self._rf_proba_and_uncertainty(self.rf_model_, X)
        p_xgb = self.xgb_model_.predict_proba(X)[:, 1]
        meta_X = self._build_meta_features(X, p_rf, std_rf, p_xgb)
        return self.meta_learner_.predict_proba(meta_X), std_rf

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Predice la probabilidad final combinando Nivel 1 (RF y XGBoost) y Nivel 2 (Meta-Learner)."""
        probs, _ = self.predict_proba_with_uncertainty(X)
        return probs

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Predicción binaria a umbral 0.50."""
        return (self.predict_proba(X)[:, 1] >= 0.50).astype(int)

    def get_architecture_metadata(self) -> Dict[str, Any]:
        """Retorna los pesos aprendidos por el Meta-Learner para auditoría científica."""
        coefs = self.meta_learner_.coef_[0].tolist() if self.meta_learner_ is not None else []
        names = [
            "prob_RF_oof",
            "prob_XGB_oof",
            "uncertainty_std_RF",
            "logit_XGB",
            "disagreement_abs",
            "synergy_product",
            "twi_x_prob_XGB",
            "slope_x_prob_RF",
            "api_x_synergy",
            "twi_direct",
            "dist_river_direct",
        ]
        return {
            "fusion_strategy": "Two-Stage Spatial Out-of-Fold Stacking with Hydro-Topographic Modulation",
            "level_1_models": ["RandomForestClassifier", "XGBClassifier"],
            "level_2_meta_learner": f"LogisticRegression({self.meta_penalty.upper()}, C={self.meta_c})",
            "meta_penalty": self.meta_penalty,
            "logit_scale": self.logit_scale,
            "spatial_buffer_km": self.buffer_km,
            "meta_features_weights": {n: round(c, 4) for n, c in zip(names, coefs)},
            "intercept": round(float(self.meta_learner_.intercept_[0]), 4) if self.meta_learner_ else 0.0,
        }
