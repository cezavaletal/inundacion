"""
Sección 10 del Protocolo Científico SIPGI-IA:
Reproducibilidad Computacional, Huella de Hardware/Entorno, Auditoría de Viabilidad/Sesgos,
Versionado Criptográfico SHA-256, Almacenamiento de Checkpoints y Control de Experimentos.
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
import platform
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
import torch

from app.config import ARTIFACTS_DIR, FEATURE_COLUMNS, settings


EXPERIMENTS_DIR = ARTIFACTS_DIR / "experiments"
CHECKPOINTS_DIR = ARTIFACTS_DIR / "checkpoints"
OPTUNA_SQLITE_PATH = ARTIFACTS_DIR / "optuna_studies.db"
EXPERIMENTS_INDEX_PATH = EXPERIMENTS_DIR / "experiments_index.json"

for _d in (EXPERIMENTS_DIR, CHECKPOINTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def fix_all_random_seeds(seed: int = settings.random_seed) -> Dict[str, Any]:
    """Fija determinísticamente todas las semillas pseudoaleatorias del ecosistema científico."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    if hasattr(torch.backends, "cudnn"):
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
    return {
        "seed": int(seed),
        "pythonhashseed": os.environ["PYTHONHASHSEED"],
        "cudnn_deterministic": True,
    }


def compute_file_sha256(path: Path) -> str:
    """Calcula el hash criptográfico SHA-256 de un archivo en disco."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dataframe_sha256(df: pd.DataFrame, columns: Optional[List[str]] = None) -> str:
    """Calcula una huella SHA-256 determinista e invariante al orden de memoria sobre un DataFrame."""
    sub = df[columns].copy() if columns else df.copy()
    # Excluir columnas con objetos no serializables o listas mutables convirtiéndolas a JSON canónico
    norm_cols: Dict[str, Any] = {}
    for c in sub.columns:
        if sub[c].dtype == "object":
            norm_cols[c] = sub[c].map(
                lambda v: json.dumps(v, sort_keys=True, ensure_ascii=False)
                if isinstance(v, (list, dict))
                else str(v)
            )
        elif np.issubdtype(sub[c].dtype, np.floating):
            norm_cols[c] = np.round(sub[c].astype(float), 6)
        else:
            norm_cols[c] = sub[c]
    canon_df = pd.DataFrame(norm_cols)
    csv_bytes = canon_df.to_csv(index=False).encode("utf-8")
    return hashlib.sha256(csv_bytes).hexdigest()


def compute_config_signature(config_payload: Dict[str, Any]) -> str:
    """Genera firma SHA-256 canónica de una configuración experimental para evitar corridas duplicadas."""
    raw = json.dumps(config_payload, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _get_system_ram_gb() -> Optional[float]:
    """Obtiene la memoria RAM física total del sistema sin depender de paquetes externos."""
    try:
        if os.name == "nt":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(stat)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            return round(float(stat.ullTotalPhys) / (1024.0 ** 3), 2)
        if hasattr(os, "sysconf") and "SC_PAGE_SIZE" in os.sysconf_names and "SC_PHYS_PAGES" in os.sysconf_names:
            total = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
            return round(float(total) / (1024.0 ** 3), 2)
    except Exception:
        pass
    return None


def capture_hardware_and_env_fingerprint() -> Dict[str, Any]:
    """Registra hardware, sistema operativo y versiones exactas de librerías científicas."""
    import lightgbm
    import optuna
    import scipy
    import shap
    import sklearn
    import xgboost

    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    return {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "os_platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count_logical": os.cpu_count(),
        "ram_total_gb": _get_system_ram_gb(),
        "cuda_available": bool(torch.cuda.is_available()),
        "gpu_device_name": gpu_name,
        "python_version": platform.python_version(),
        "library_versions": {
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scipy": scipy.__version__,
            "scikit_learn": sklearn.__version__,
            "xgboost": xgboost.__version__,
            "lightgbm": lightgbm.__version__,
            "pytorch": torch.__version__,
            "optuna": optuna.__version__,
            "shap": shap.__version__,
        },
    }


def audit_dataset_viability_and_bias(
    df: pd.DataFrame,
    target_col: str = "flood_event_target",
    train_ratio: float = 0.70,
) -> Dict[str, Any]:
    """
    Ejecuta el diagnóstico automático de la Fase 1 sobre cualquier dataset cargado:
    - Completitud, tamaño muestral efectivo y balance de clases.
    - Detección de sesgo por muestreo negativo trivialmente separable (efecto techo).
    - Detección de multicolinealidad extrema (VIF y pares cuasi-singulares |r| > 0.98).
    - Disponibilidad real vs reconstrucción determinista de `precip_series_15d`.
    - Razón Eventos-Por-Parámetro (EPV) para modelos híbridos y redes profundas.
    """
    n_total = len(df)
    present_features = [c for c in FEATURE_COLUMNS if c in df.columns]
    missing_values_count = int(df[present_features].isna().sum().sum()) if present_features else 0

    y = df[target_col].astype(int).values if target_col in df.columns else np.zeros(n_total, dtype=int)
    n_pos = int(np.sum(y == 1))
    n_neg = int(np.sum(y == 0))
    pos_rate = round(float(n_pos / max(1, n_total)), 4)

    # 1. Auditoría de solapamiento físico llanura-ladera (detección de efecto techo)
    ceiling_bias_detected = False
    overlap_notes: List[str] = []
    if n_pos > 0 and n_neg > 0:
        for col_check in ("slope_deg", "dist_river_m"):
            if col_check in df.columns:
                v_pos = df.loc[y == 1, col_check].astype(float)
                v_neg = df.loc[y == 0, col_check].astype(float)
                overlap_low = max(float(v_pos.min()), float(v_neg.min()))
                overlap_high = min(float(v_pos.max()), float(v_neg.max()))
                if overlap_high < overlap_low:
                    ceiling_bias_detected = True
                    overlap_notes.append(
                        f"Separación univariada disjunta en `{col_check}`: "
                        f"Y=1 [{v_pos.min():.2f}, {v_pos.max():.2f}] vs Y=0 [{v_neg.min():.2f}, {v_neg.max():.2f}]."
                    )

    # 2. Multicolinealidad (VIF y correlaciones extremas)
    max_vif = 1.0
    collinear_pairs: List[Dict[str, Any]] = []
    if len(present_features) >= 2 and n_total > len(present_features):
        X_mat = df[present_features].astype(float).fillna(df[present_features].median()).values
        std = X_mat.std(axis=0)
        valid_mask = std > 1e-12
        if np.sum(valid_mask) >= 2:
            X_norm = (X_mat[:, valid_mask] - X_mat[:, valid_mask].mean(axis=0)) / std[valid_mask]
            corr = np.corrcoef(X_norm, rowvar=False)
            vifs = np.diag(np.linalg.pinv(corr))
            max_vif = round(float(np.max(vifs)), 2)
            valid_names = [present_features[i] for i in np.where(valid_mask)[0]]
            for i in range(len(valid_names)):
                for j in range(i + 1, len(valid_names)):
                    r_ij = float(corr[i, j])
                    if abs(r_ij) > 0.98:
                        collinear_pairs.append(
                            {"var_a": valid_names[i], "var_b": valid_names[j], "pearson_r": round(r_ij, 6)}
                        )

    # 3. Verificación de series diarias reales y contigüidad de grilla para CNN+LSTM
    has_native_15d_series = bool(
        "precip_series_15d" in df.columns
        and n_total > 0
        and isinstance(df.iloc[0]["precip_series_15d"], list)
        and len(df.iloc[0]["precip_series_15d"]) == 15
    )

    # 4. Viabilidad muestral bajo partición 70% entrenamiento
    n_train_est = int(round(train_ratio * n_total))
    e_min_est = int(round(train_ratio * min(n_pos, n_neg)))
    epv_meta_stack = round(e_min_est / 12.0, 2)  # Nivel 2 HYBRID_RF_XGB (12 parámetros)
    ratio_cnn_compact = round(n_train_est / 5210.0, 4)  # Perfil Compacto (5,210 parámetros)
    ratio_cnn_paper = round(n_train_est / 11850.0, 4)  # Perfil Original (11,850 parámetros)

    warnings_list: List[str] = list(overlap_notes)
    if ceiling_bias_detected:
        warnings_list.append(
            "ALERTA METODOLÓGICA (Efecto Techo): El dataset presenta separación lineal trivial entre positivos y "
            "negativos contrafactuales. Úsese como auditoría de sesgo de muestreo y no como prueba primaria no lineal."
        )
    if collinear_pairs:
        warnings_list.append(
            f"Colinealidad cuasi-singular detectada ({len(collinear_pairs)} par(es) con |r| > 0.98; VIF máx = {max_vif})."
        )
    if not has_native_15d_series:
        warnings_list.append(
            "El dataset no incluye lista nativa `precip_series_15d`; `HYBRID_CNN_LSTM` operará en modo de "
            "reconstrucción hidrológica determinista a partir de lluvia acumulada y máxima 24 h."
        )

    return {
        "total_samples": n_total,
        "features_found": len(present_features),
        "missing_values": missing_values_count,
        "positive_samples": n_pos,
        "negative_samples": n_neg,
        "positive_prevalence": pos_rate,
        "basins_count": int(df["basin_code"].nunique()) if "basin_code" in df.columns else 1,
        "spatial_blocks_count": int(df["spatial_block"].nunique()) if "spatial_block" in df.columns else 1,
        "temporal_span": (
            f"{df['obs_date'].min()} -> {df['obs_date'].max()}" if "obs_date" in df.columns else "No especificado"
        ),
        "unique_dates_count": int(df["obs_date"].nunique()) if "obs_date" in df.columns else 0,
        "ceiling_bias_detected": ceiling_bias_detected,
        "max_vif": max_vif,
        "near_singular_collinear_pairs": collinear_pairs,
        "has_native_15d_precip_series": has_native_15d_series,
        "sample_viability": {
            "estimated_train_samples_70pct": n_train_est,
            "estimated_minority_events_train": e_min_est,
            "hybrid_rf_xgb_meta_epv": epv_meta_stack,
            "hybrid_rf_xgb_viable": bool(epv_meta_stack >= 8.0),
            "cnn_lstm_compact_samples_per_param": ratio_cnn_compact,
            "cnn_lstm_paper_samples_per_param": ratio_cnn_paper,
            "recommended_cnn_profile": "COMPACT_REGULARIZED" if n_train_est < 2500 else "PAPER_ORIGINAL",
        },
        "methodological_warnings": warnings_list,
    }


class ExperimentArtifactManager:
    """
    Gestiona el almacenamiento versionado e idempotente de experimentos científicos:
    - Deduplicación por firma SHA-256 de configuración + datos.
    - Checkpoints de modelos en `backend/artifacts/checkpoints/{experiment_id}/`.
    - Predicciones fuera de muestra (`val` y `test`) y manifiestos JSON en `backend/artifacts/experiments/{experiment_id}/`.
    """

    @staticmethod
    def load_index() -> List[Dict[str, Any]]:
        if EXPERIMENTS_INDEX_PATH.exists():
            try:
                with open(EXPERIMENTS_INDEX_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return data if isinstance(data, list) else []
            except Exception:
                return []
        return []

    @classmethod
    def find_cached_experiment(cls, config_signature: str) -> Optional[Dict[str, Any]]:
        """Busca si ya existe una ejecución idéntica completada para evitar entrenamientos duplicados."""
        for entry in reversed(cls.load_index()):
            if entry.get("config_signature") == config_signature:
                manifest_path = Path(entry.get("manifest_path", ""))
                if manifest_path.exists():
                    try:
                        with open(manifest_path, "r", encoding="utf-8") as f:
                            return json.load(f)
                    except Exception:
                        continue
        return None

    @classmethod
    def save_experiment_bundle(
        cls,
        experiment_id: str,
        config_signature: str,
        manifest_payload: Dict[str, Any],
        models_dict: Dict[str, Any],
        preprocessor: Any,
        calibrators_dict: Dict[str, Any],
        df_val_preds: pd.DataFrame,
        df_test_preds: pd.DataFrame,
    ) -> Dict[str, str]:
        """Persiste checkpoints, predicciones CSV y manifiesto completo con hashes SHA-256."""
        exp_dir = EXPERIMENTS_DIR / experiment_id
        ckpt_dir = CHECKPOINTS_DIR / experiment_id
        exp_dir.mkdir(parents=True, exist_ok=True)
        ckpt_dir.mkdir(parents=True, exist_ok=True)

        checkpoint_hashes: Dict[str, Dict[str, str]] = {}
        for m_key, m_obj in models_dict.items():
            if m_key == "HYBRID_CNN_LSTM" and getattr(m_obj, "model_", None) is not None:
                pt_path = ckpt_dir / f"{m_key}_best_weights.pt"
                torch.save(
                    {
                        "state_dict": m_obj.model_.state_dict(),
                        "arch_profile": getattr(m_obj, "arch_profile", "COMPACT_REGULARIZED"),
                        "best_epoch": getattr(m_obj, "best_epoch_", None),
                        "hyperparameters": {
                            "epochs": m_obj.epochs,
                            "batch_size": m_obj.batch_size,
                            "learning_rate": m_obj.learning_rate,
                            "weight_decay": m_obj.weight_decay,
                            "dropout": m_obj.dropout,
                        },
                    },
                    pt_path,
                )
                checkpoint_hashes[m_key] = {
                    "path": str(pt_path),
                    "sha256": compute_file_sha256(pt_path),
                    "format": "pytorch_state_dict",
                }
            else:
                jb_path = ckpt_dir / f"{m_key}_checkpoint.joblib"
                joblib.dump(m_obj, jb_path)
                checkpoint_hashes[m_key] = {
                    "path": str(jb_path),
                    "sha256": compute_file_sha256(jb_path),
                    "format": "joblib",
                }

        bundle_path = ckpt_dir / "protocol_full_bundle.joblib"
        joblib.dump(
            {
                "experiment_id": experiment_id,
                "preprocessor": preprocessor,
                "models": models_dict,
                "calibrators": calibrators_dict,
            },
            bundle_path,
        )

        val_csv_path = exp_dir / "predictions_validation_15pct.csv"
        test_csv_path = exp_dir / "predictions_test_15pct.csv"
        df_val_preds.to_csv(val_csv_path, index=False)
        df_test_preds.to_csv(test_csv_path, index=False)

        manifest_payload["artifacts"] = {
            "experiment_dir": str(exp_dir),
            "checkpoints_dir": str(ckpt_dir),
            "full_bundle_joblib": str(bundle_path),
            "full_bundle_sha256": compute_file_sha256(bundle_path),
            "val_predictions_csv": str(val_csv_path),
            "test_predictions_csv": str(test_csv_path),
            "model_checkpoints": checkpoint_hashes,
            "optuna_sqlite_db": str(OPTUNA_SQLITE_PATH),
        }

        manifest_path = exp_dir / "manifest.json"
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest_payload, f, ensure_ascii=False, indent=2)

        idx_list = cls.load_index()
        idx_list.append(
            {
                "experiment_id": experiment_id,
                "config_signature": config_signature,
                "created_at_utc": manifest_payload.get("created_at_utc"),
                "split_mode": manifest_payload.get("split_summary", {}).get("mode"),
                "champion_model_key": manifest_payload.get("champion_selection", {}).get("champion_key"),
                "test_roc_auc_champion": manifest_payload.get("champion_test_headline", {}).get("roc_auc"),
                "test_brier_champion": manifest_payload.get("champion_test_headline", {}).get("brier_score"),
                "manifest_path": str(manifest_path),
                "bundle_path": str(bundle_path),
            }
        )
        with open(EXPERIMENTS_INDEX_PATH, "w", encoding="utf-8") as f:
            json.dump(idx_list[-100:], f, ensure_ascii=False, indent=2)

        return {
            "manifest_path": str(manifest_path),
            "bundle_path": str(bundle_path),
            "val_predictions_csv": str(val_csv_path),
            "test_predictions_csv": str(test_csv_path),
        }
