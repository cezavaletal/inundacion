"""
Fase 4 CRISP-DM: Modelo Híbrido 1 — Random Forest + XGBoost mediante Generalización Apilada
Espacialmente Consciente con Modulación Hidro-Topográfica (Spatial OOF Stacked Hybrid).

JUSTIFICACIÓN CIENTÍFICA Y ARQUITECTÓNICA (Sección 3 Fase 4 de PLAN.md):
Este modelo NO es un promedio simple de probabilidades. Integra dos paradigmas complementarios:
1. Nivel 1A (Random Forest - Reducción de Varianza por Bagging): Provee tanto la probabilidad
   estimada como la dispersión inter-árbol (incertidumbre epistémica sigma_RF entre los árboles).
2. Nivel 1B (XGBoost - Reducción de Sesgo por Gradiente de 2.º Orden): Provee la probabilidad
   y el margen logit no acotado sobre fronteras de decisión no lineales.
3. Generación libre de Data Leakage: Las predicciones de Nivel 1 para entrenar el Nivel 2 se
   obtienen estrictamente Fuera de Muestra sobre los Bloques Espaciales (Spatial Out-of-Fold).
4. Nivel 2 (Meta-Learner Contextual con Modulación Topográfica): Un clasificador logístico
   regularizado aprende a combinar (p_RF, p_XGB, sigma_RF, logit_XGB, desacuerdo |p_RF - p_XGB|)
   modulados por el régimen hidro-topográfico de la celda (TWI, pendiente, distancia a río y API),
   ponderando dinámicamente qué modelo base es más confiable en llanuras aluviales vs. laderas.
"""
from __future__ import annotations

from typing import Any, Dict, Optional
import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier

from app.config import FEATURE_COLUMNS, settings


class SpatialStackedRFXGBHybrid(BaseEstimator, ClassifierMixin):
    """
    Arquitectura Híbrida de 2 Niveles (Random Forest + XGBoost) con incertidumbre inter-árbol
    y modulación hidro-topográfica entrenada mediante Spatial Out-of-Fold.
    """

    def __init__(
        self,
        rf_params: Optional[Dict[str, Any]] = None,
        xgb_params: Optional[Dict[str, Any]] = None,
        meta_c: float = 1.2,
        random_state: int = settings.random_seed,
    ):
        self.rf_params = rf_params or {
            "n_estimators": 180,
            "max_depth": 9,
            "min_samples_split": 5,
            "min_samples_leaf": 2,
            "max_features": "sqrt",
        }
        self.xgb_params = xgb_params or {
            "n_estimators": 160,
            "max_depth": 5,
            "learning_rate": 0.06,
            "subsample": 0.85,
            "colsample_bytree": 0.80,
            "reg_alpha": 0.15,
            "reg_lambda": 1.5,
        }
        self.meta_c = meta_c
        self.random_state = random_state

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
        clean_p = {k: v for k, v in self.xgb_params.items() if k not in ("scale_pos_weight", "best_spatial_cv_pr_auc")}
        return XGBClassifier(
            **clean_p,
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            random_state=self.random_state,
            n_jobs=2,
        )

    @staticmethod
    def _rf_proba_and_uncertainty(rf: RandomForestClassifier, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Calcula la probabilidad media de RF y la desviación estándar entre sus árboles individuales."""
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
        """
        Construye el vector de meta-características de 11 dimensiones que alimenta el Nivel 2:
        - Probabilidades calibradas p_RF y p_XGB
        - Incertidumbre epistémica entre árboles de RF (std_RF)
        - Logit acotado de XGBoost
        - Divergencia entre paradigmas |p_RF - p_XGB|
        - Producto sinérgico p_RF * p_XGB
        - Modulación contextual: TWI * p_XGB y Pendiente * p_RF
        """
        eps = 1e-5
        p_xgb_clip = np.clip(p_xgb, eps, 1.0 - eps)
        logit_xgb = np.log(p_xgb_clip / (1.0 - p_xgb_clip)) / 5.0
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

    def fit(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        spatial_blocks: Optional[np.ndarray] = None,
    ) -> "SpatialStackedRFXGBHybrid":
        """
        Entrena Nivel 1 mediante predicciones Out-of-Fold sobre los bloques espaciales y ajusta
        el Meta-Learner de Nivel 2 libre de sobreajuste, reentrenando finalmente Nivel 1 en X_train.
        """
        n_samples = len(X_train)
        pos_c = max(1, int(np.sum(y_train == 1)))
        neg_c = max(1, int(np.sum(y_train == 0)))
        spw = round(neg_c / pos_c, 3)

        oof_p_rf = np.zeros(n_samples, dtype=float)
        oof_std_rf = np.zeros(n_samples, dtype=float)
        oof_p_xgb = np.zeros(n_samples, dtype=float)

        if spatial_blocks is None:
            spatial_blocks = np.arange(n_samples) % 5

        unique_blocks = np.unique(spatial_blocks)
        for blk in unique_blocks:
            val_mask = spatial_blocks == blk
            tr_mask = ~val_mask
            rf_fold = self._make_rf()
            xgb_fold = self._make_xgb(scale_pos_weight=spw)

            rf_fold.fit(X_train[tr_mask], y_train[tr_mask])
            xgb_fold.fit(X_train[tr_mask], y_train[tr_mask])

            p_rf_f, std_rf_f = self._rf_proba_and_uncertainty(rf_fold, X_train[val_mask])
            p_xgb_f = xgb_fold.predict_proba(X_train[val_mask])[:, 1]

            oof_p_rf[val_mask] = p_rf_f
            oof_std_rf[val_mask] = std_rf_f
            oof_p_xgb[val_mask] = p_xgb_f

        meta_X_oof = self._build_meta_features(X_train, oof_p_rf, oof_std_rf, oof_p_xgb)
        self.meta_learner_ = LogisticRegression(
            C=self.meta_c,
            class_weight="balanced",
            max_iter=500,
            random_state=self.random_state,
        )
        self.meta_learner_.fit(meta_X_oof, y_train)

        # Ajuste final de los modelos de Nivel 1 sobre todo el conjunto de entrenamiento
        self.rf_model_ = self._make_rf().fit(X_train, y_train)
        self.xgb_model_ = self._make_xgb(scale_pos_weight=spw).fit(X_train, y_train)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Predice la probabilidad final combinando Nivel 1 (RF y XGBoost) y Nivel 2 (Meta-Learner)."""
        if self.rf_model_ is None or self.xgb_model_ is None or self.meta_learner_ is None:
            raise RuntimeError("El modelo híbrido RF+XGBoost no ha sido entrenado.")
        p_rf, std_rf = self._rf_proba_and_uncertainty(self.rf_model_, X)
        p_xgb = self.xgb_model_.predict_proba(X)[:, 1]
        meta_X = self._build_meta_features(X, p_rf, std_rf, p_xgb)
        return self.meta_learner_.predict_proba(meta_X)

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
            "context_twi",
            "context_dist_river",
        ]
        return {
            "integration_strategy": "Spatial Out-of-Fold Stacked Generalization con Modulación Hidro-Topográfica",
            "meta_features": dict(zip(names, [round(float(c), 4) for c in coefs])),
            "meta_intercept": round(float(self.meta_learner_.intercept_[0]), 4) if self.meta_learner_ is not None else 0.0,
        }

