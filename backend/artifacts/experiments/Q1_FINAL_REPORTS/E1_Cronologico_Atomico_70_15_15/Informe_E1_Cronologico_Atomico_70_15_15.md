# Informe Científico Reproducible — `EXP-PROT701515-20261206-070452-a1ca9f`

- **Protocolo:** `SIPGI-IA Scientific Protocol v2.0 (70/15/15 Leakage-Free)`
- **Fecha UTC:** `2026-12-06T07:04:52.088195+00:00`
- **Dataset:** `SEED_SYNTHETIC` (`SHA-256: b21f5eb09877f6bc...`)
- **Semilla determinista:** `42` | **Hardware:** `Windows-10-10.0.19045-SP0` (12 hilos CPU, RAM 15.91 GB)

## 1. Partición 70 / 15 / 15 Libre de Fuga Espaciotemporal
- **Modo:** `CHRONOLOGICAL_ATOMIC` — Partición cronológica atómica por campaña sin partir eventos: brecha Train->Val = 344 días, brecha Val->Test = 384 días (>= 15 d).
- **Entrenamiento (D_train):** `540` celdas (67.5%) | Fechas: `2017-03-25 .. 2023-03-15`
- **Validación Externa (D_val):** `130` celdas (16.25%) | Fechas: `2024-02-22 .. 2024-02-22`
- **Prueba Final Sellada (D_test):** `130` celdas (16.25%) | Fechas: `2025-03-12 .. 2025-03-12`

## 2. Modelo Campeón Seleccionado en D_val y Resultado en Bóveda D_test
- **Campeón:** **Híbrido 1: Random Forest + XGBoost (Spatial OOF Stacking)** (`HYBRID_RF_XGB`, umbral operativo $\tau^* = 0.44$)
- **Métricas en D_test (15%):** `AUC-ROC = 0.9975`, `AUC-PR = 0.9998`, `F1 = 0.9917`, `Recall = 0.9917`, `Brier = 0.0112`, `ECE = 0.0163`
- **Prueba Ómnibus de Friedman / Iman-Davenport:** `F_ID = 52.1321`, `p = 1e-06`

## 3. Tabla Comparativa de Rendimiento y Calibración
| Modelo | Clave | Umbral τ* (D_val) | Calibración | Val AUC-PR | Val Brier | Test AUC-ROC | Test AUC-PR | Test F1 (τ*) | Test Recall (τ*) | Test F1 (0.50) | Test Brier | Test ECE | BSS (Skill R²) | Tjur R² | Cobertura IC 90% | I Moran Res. (p) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Índice Basado en Reglas (AHP Referencia) | RULE_BASELINE | 0.52 | raw | 0.965 | 0.1523 | 0.99 | 0.9992 | 0.7368 | 0.5833 | 0.7565 | 0.1985 | 0.3788 | -1.7959 | 0.2778 | 0.1 | -0.058 (0.259) |
| Random Forest (Ensamble Bagging) | RANDOM_FOREST | 0.41 | platt_sigmoid | 0.9815 | 0.055 | 0.9958 | 0.9997 | 0.9876 | 0.9917 | 0.9917 | 0.0146 | 0.0268 | 0.7949 | 0.7878 | 0.5 | -0.005 (0.896) |
| XGBoost (Extreme Gradient Boosting) | XGBOOST | 0.5 | raw | 0.9778 | 0.0586 | 0.9992 | 0.9999 | 0.9958 | 0.9917 | 0.9958 | 0.0085 | 0.0291 | 0.8809 | 0.8502 | 0.9 | 0.003 (0.818) |
| LightGBM (Histogram Leaf-Wise GBDT) | LIGHTGBM | 0.42 | raw | 0.9838 | 0.0514 | 0.9975 | 0.9998 | 0.9917 | 0.9917 | 0.9958 | 0.0094 | 0.027 | 0.8672 | 0.8546 | 0.9 | -0.003 (0.886) |
| 🏆 Híbrido 1: Random Forest + XGBoost (Spatial OOF Stacking) | HYBRID_RF_XGB | 0.44 | platt_sigmoid | 0.9819 | 0.0548 | 0.9975 | 0.9998 | 0.9917 | 0.9917 | 0.9917 | 0.0112 | 0.0163 | 0.8417 | 0.8662 | 0.2 | -0.002 (0.890) |
| Híbrido 2: Red Profunda 2D-CNN + LSTM (Espaciotemporal) | HYBRID_CNN_LSTM | 0.445 | raw | 0.9843 | 0.0512 | 0.9925 | 0.9994 | 0.9959 | 1.0 | 0.9917 | 0.0186 | 0.0428 | 0.7385 | 0.7806 | 1.0 | -0.009 (0.935) |

## 4. Pruebas Estadísticas Pareadas Frente a Línea Base AHP (Ajuste Holm-Bonferroni)
| Modelo IA | Δ AUC-ROC vs AHP | DeLong Z | DeLong p (crudo) | DeLong p (Holm-Bonferroni) | DeLong p (FDR B-H) | McNemar χ² | McNemar p | Diebold-Mariano HLN (Brier) | DM p (Holm) | Rechaza H0 (α=0.05 Holm) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Random Forest (Ensamble Bagging) | 0.0058 | 0.7569 | 0.449098 | 1.0 | 0.561373 | 41.4902 | 1e-06 | -13.4861 | 5e-06 | No |
| XGBoost (Extreme Gradient Boosting) | 0.0092 | 1.2017 | 0.229487 | 1.0 | 0.561373 | 47.0204 | 1e-06 | -15.806 | 5e-06 | No |
| LightGBM (Histogram Leaf-Wise GBDT) | 0.0075 | 0.9585 | 0.337801 | 1.0 | 0.561373 | 44.18 | 1e-06 | -14.8291 | 5e-06 | No |
| Híbrido 1: Random Forest + XGBoost (Spatial OOF Stacking) | 0.0075 | 1.0212 | 0.307147 | 1.0 | 0.561373 | 44.18 | 1e-06 | -14.2394 | 5e-06 | No |
| Híbrido 2: Red Profunda 2D-CNN + LSTM (Espaciotemporal) | 0.0025 | 0.2535 | 0.799858 | 1.0 | 0.799858 | 45.1765 | 1e-06 | -13.7415 | 5e-06 | No |

## 5. Trazabilidad de Hiperparámetros (Iniciales vs. Optimizados vs. Anexo A)
| Modelo | Modo Sintonización | Trials (Compl./Podados) | Mejor J_Optuna (D_train) | Iteración/Época Parada | Early Stopping Activo | Tiempo Fit (s) | Valores Iniciales Propuestos | Parámetros Seleccionados | Referencia Anexo A Artículo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Índice Basado en Reglas (AHP Referencia) | INITIAL_SEED_PROPOSED | 0 / 0 | nan | 1 | No | 0.0009 | {"threshold": 0.52, "consistency_ratio_cr": 0.034} | {"threshold": 0.52, "consistency_ratio_cr": 0.034} | {"threshold": 0.52, "consistency_ratio_cr": 0.034} |
| Random Forest (Ensamble Bagging) | Optuna TPE | 9 / 6 | 0.9836 | 120 | No | 0.2637 | {"n_estimators": 200, "criterion": "gini", "max_depth": 10, "min_samples_split": 10, "min_samples_leaf": 5, "max_features": "sqrt"} | {"n_estimators": 120, "criterion": "gini", "max_depth": 8, "min_samples_split": 6, "min_samples_leaf": 3, "max_features": "log2"} | {"n_estimators": 160, "max_depth": 12, "min_samples_split": 12, "min_samples_leaf": 6, "max_features": "sqrt"} |
| XGBoost (Extreme Gradient Boosting) | Optuna TPE | 14 / 1 | 0.986 | 392 | Sí | 0.1394 | {"learning_rate": 0.05, "max_depth": 4, "min_child_weight": 4.0, "gamma": 0.1, "subsample": 0.8, "colsample_bytree": 0.8, "reg_lambda": 1.5} | {"learning_rate": 0.03769735252869062, "max_depth": 5, "min_child_weight": 2.6005285794091586, "gamma": 0.08711465331590007, "subsample": 0.8714484374620963, "colsample_bytree": 0.8778873525035161, "reg_lambda": 4.836449669014375} | {"n_estimators": 100, "max_depth": 4, "learning_rate": 0.0527, "subsample": 0.814, "colsample_bytree": 0.886, "reg_alpha": 0.029, "reg_lambda": 1.634} |
| LightGBM (Histogram Leaf-Wise GBDT) | Optuna TPE | 9 / 6 | 0.9885 | 142 | Sí | 0.0339 | {"learning_rate": 0.05, "max_depth": 6, "num_leaves": 21, "min_child_samples": 15, "subsample": 0.8, "colsample_bytree": 0.75, "reg_lambda": 2.0} | {"max_depth": 5, "learning_rate": 0.06520947234269313, "num_leaves": 12, "min_child_samples": 13, "subsample": 0.6561627777710386, "colsample_bytree": 0.6614583126907622, "reg_lambda": 2.704155606565007} | {"n_estimators": 180, "num_leaves": 21, "max_depth": 6, "learning_rate": 0.1318, "min_child_samples": 12, "subsample": 0.734, "colsample_bytree": 0.75, "reg_lambda": 2.84} |
| Híbrido 1: Random Forest + XGBoost (Spatial OOF Stacking) | Optuna TPE | 13 / 0 | 0.9862 | 22 | No | 1.6037 | {"meta_c": 1.0, "meta_penalty": "l2", "logit_scale": 5.0} | {"meta_penalty": "l2", "meta_c": 3.768930964897608, "logit_scale": 4.232892515241336} | {"meta_c": 1.2, "meta_penalty": "l2", "logit_scale": 5.0} |
| Híbrido 2: Red Profunda 2D-CNN + LSTM (Espaciotemporal) | Optuna TPE | 8 / 7 | 0.9907 | 18 | Sí | 2.5507 | {"arch_profile": "COMPACT_REGULARIZED", "learning_rate": 0.0025, "weight_decay": 0.002, "dropout": 0.28, "batch_size": 32, "pos_weight_mult": 1.0} | {"arch_profile": "COMPACT_REGULARIZED", "learning_rate": 0.0033080351019971893, "weight_decay": 0.012167411164438056, "dropout": 0.2970271976192938, "batch_size": 32, "pos_weight_mult": 1.0600267892262631} | {"arch_profile": "PAPER_ORIGINAL", "epochs": 42, "batch_size": 48, "learning_rate": 0.0045, "weight_decay": 0.001, "dropout": 0.22} |