# Informe Científico Reproducible — `EXP-PROT701515-20261206-070714-da195a`

- **Protocolo:** `SIPGI-IA Scientific Protocol v2.0 (70/15/15 Leakage-Free)`
- **Fecha UTC:** `2026-12-06T07:07:14.776364+00:00`
- **Dataset:** `SEED_SYNTHETIC` (`SHA-256: b21f5eb09877f6bc...`)
- **Semilla determinista:** `42` | **Hardware:** `Windows-10-10.0.19045-SP0` (12 hilos CPU, RAM 15.91 GB)

## 1. Partición 70 / 15 / 15 Libre de Fuga Espaciotemporal
- **Modo:** `GEOGRAPHIC_WHOLE_BASIN` — Retención de cuencas completas disjuntas: Train=7 cuencas, Val=['UH-MOCHE'], Test=['UH-PIURA', 'UH-RAMIS'].
- **Entrenamiento (D_train):** `560` celdas (70.0%) | Fechas: `2017-03-25 .. 2025-03-12`
- **Validación Externa (D_val):** `80` celdas (10.0%) | Fechas: `2017-03-25 .. 2025-03-12`
- **Prueba Final Sellada (D_test):** `160` celdas (20.0%) | Fechas: `2017-03-25 .. 2025-03-12`

## 2. Modelo Campeón Seleccionado en D_val y Resultado en Bóveda D_test
- **Campeón:** **XGBoost (Extreme Gradient Boosting)** (`XGBOOST`, umbral operativo $\tau^* = 0.3$)
- **Métricas en D_test (15%):** `AUC-ROC = 0.9961`, `AUC-PR = 0.9982`, `F1 = 0.9680`, `Recall = 0.9815`, `Brier = 0.0273`, `ECE = 0.0340`
- **Prueba Ómnibus de Friedman / Iman-Davenport:** `F_ID = 0.0`, `p = 1.0`

## 3. Tabla Comparativa de Rendimiento y Calibración
| Modelo | Clave | Umbral τ* (D_val) | Calibración | Val AUC-PR | Val Brier | Test AUC-ROC | Test AUC-PR | Test F1 (τ*) | Test Recall (τ*) | Test F1 (0.50) | Test Brier | Test ECE | BSS (Skill R²) | Tjur R² | Cobertura IC 90% | I Moran Res. (p) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Índice Basado en Reglas (AHP Referencia) | RULE_BASELINE | 0.52 | raw | 0.9745 | 0.1746 | 0.9434 | 0.9726 | 0.7657 | 0.6204 | 0.8022 | 0.1705 | 0.2765 | 0.2229 | 0.2494 | 0.4 | -0.053 (0.277) |
| Random Forest (Ensamble Bagging) | RANDOM_FOREST | 0.52 | platt_sigmoid | 0.9988 | 0.0199 | 0.9959 | 0.998 | 0.9815 | 0.9815 | 0.9815 | 0.0227 | 0.0252 | 0.8963 | 0.8913 | 1.0 | -0.024 (0.714) |
| 🏆 XGBoost (Extreme Gradient Boosting) | XGBOOST | 0.3 | platt_sigmoid | 1.0 | 0.0032 | 0.9961 | 0.9982 | 0.968 | 0.9815 | 0.9815 | 0.0273 | 0.034 | 0.8756 | 0.9005 | 1.0 | 0.032 (0.260) |
| LightGBM (Histogram Leaf-Wise GBDT) | LIGHTGBM | 0.28 | platt_sigmoid | 1.0 | 0.0042 | 0.9948 | 0.9977 | 0.9633 | 0.9722 | 0.9765 | 0.0305 | 0.0305 | 0.861 | 0.9092 | 1.0 | -0.064 (0.131) |
| Híbrido 1: Random Forest + XGBoost (Spatial OOF Stacking) | HYBRID_RF_XGB | 0.25 | raw | 0.9988 | 0.027 | 0.9979 | 0.999 | 0.9862 | 0.9907 | 0.9515 | 0.0352 | 0.0609 | 0.8395 | 0.8592 | 1.0 | -0.044 (0.378) |
| Híbrido 2: Red Profunda 2D-CNN + LSTM (Espaciotemporal) | HYBRID_CNN_LSTM | 0.27 | raw | 0.9971 | 0.0297 | 0.9943 | 0.9974 | 0.9674 | 0.963 | 0.9615 | 0.0385 | 0.0545 | 0.8243 | 0.8281 | 0.9 | -0.066 (0.091) |

## 4. Pruebas Estadísticas Pareadas Frente a Línea Base AHP (Ajuste Holm-Bonferroni)
| Modelo IA | Δ AUC-ROC vs AHP | DeLong Z | DeLong p (crudo) | DeLong p (Holm-Bonferroni) | DeLong p (FDR B-H) | McNemar χ² | McNemar p | Diebold-Mariano HLN (Brier) | DM p (Holm) | Rechaza H0 (α=0.05 Holm) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Random Forest (Ensamble Bagging) | 0.0525 | 3.226 | 0.001255 | 0.004892 | 0.001878 | 31.6098 | 1e-06 | -14.1445 | 5e-06 | Sí |
| XGBoost (Extreme Gradient Boosting) | 0.0527 | 3.1742 | 0.001502 | 0.004892 | 0.001878 | 24.75 | 1e-06 | -10.2505 | 5e-06 | Sí |
| LightGBM (Histogram Leaf-Wise GBDT) | 0.0515 | 3.0951 | 0.001968 | 0.004892 | 0.001968 | 23.814 | 1e-06 | -10.0799 | 5e-06 | Sí |
| Híbrido 1: Random Forest + XGBoost (Spatial OOF Stacking) | 0.0545 | 3.3374 | 0.000846 | 0.00423 | 0.001878 | 32.5952 | 1e-06 | -13.5288 | 5e-06 | Sí |
| Híbrido 2: Red Profunda 2D-CNN + LSTM (Espaciotemporal) | 0.0509 | 3.2334 | 0.001223 | 0.004892 | 0.001878 | 25.9286 | 1e-06 | -12.7557 | 5e-06 | Sí |

## 5. Trazabilidad de Hiperparámetros (Iniciales vs. Optimizados vs. Anexo A)
| Modelo | Modo Sintonización | Trials (Compl./Podados) | Mejor J_Optuna (D_train) | Iteración/Época Parada | Early Stopping Activo | Tiempo Fit (s) | Valores Iniciales Propuestos | Parámetros Seleccionados | Referencia Anexo A Artículo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Índice Basado en Reglas (AHP Referencia) | INITIAL_SEED_PROPOSED | 0 / 0 | nan | 1 | No | 0.0009 | {"threshold": 0.52, "consistency_ratio_cr": 0.034} | {"threshold": 0.52, "consistency_ratio_cr": 0.034} | {"threshold": 0.52, "consistency_ratio_cr": 0.034} |
| Random Forest (Ensamble Bagging) | Optuna TPE | 15 / 0 | 0.9832 | 260 | No | 0.5471 | {"n_estimators": 200, "criterion": "gini", "max_depth": 10, "min_samples_split": 10, "min_samples_leaf": 5, "max_features": "sqrt"} | {"n_estimators": 260, "criterion": "gini", "max_depth": 5, "min_samples_split": 6, "min_samples_leaf": 3, "max_features": 0.5} | {"n_estimators": 160, "max_depth": 12, "min_samples_split": 12, "min_samples_leaf": 6, "max_features": "sqrt"} |
| XGBoost (Extreme Gradient Boosting) | Optuna TPE | 13 / 1 | 0.9814 | 269 | Sí | 0.0896 | {"learning_rate": 0.05, "max_depth": 4, "min_child_weight": 4.0, "gamma": 0.1, "subsample": 0.8, "colsample_bytree": 0.8, "reg_lambda": 1.5} | {"learning_rate": 0.05, "max_depth": 4, "min_child_weight": 4.0, "gamma": 0.1, "subsample": 0.8, "colsample_bytree": 0.8, "reg_lambda": 1.5} | {"n_estimators": 100, "max_depth": 4, "learning_rate": 0.0527, "subsample": 0.814, "colsample_bytree": 0.886, "reg_alpha": 0.029, "reg_lambda": 1.634} |
| LightGBM (Histogram Leaf-Wise GBDT) | Optuna TPE | 14 / 0 | 0.9875 | 202 | Sí | 0.0321 | {"learning_rate": 0.05, "max_depth": 6, "num_leaves": 21, "min_child_samples": 15, "subsample": 0.8, "colsample_bytree": 0.75, "reg_lambda": 2.0} | {"max_depth": 3, "learning_rate": 0.14548477323993506, "num_leaves": 7, "min_child_samples": 22, "subsample": 0.7689155888987089, "colsample_bytree": 0.6339390729118979, "reg_lambda": 1.0155246260878594} | {"n_estimators": 180, "num_leaves": 21, "max_depth": 6, "learning_rate": 0.1318, "min_child_samples": 12, "subsample": 0.734, "colsample_bytree": 0.75, "reg_lambda": 2.84} |
| Híbrido 1: Random Forest + XGBoost (Spatial OOF Stacking) | Optuna TPE | 13 / 0 | 0.9826 | 275 | No | 2.9349 | {"meta_c": 1.0, "meta_penalty": "l2", "logit_scale": 5.0} | {"meta_penalty": "elasticnet", "meta_l1_ratio": 0.5729048599868565, "meta_c": 4.305691137178162, "logit_scale": 7.861695190498791} | {"meta_c": 1.2, "meta_penalty": "l2", "logit_scale": 5.0} |
| Híbrido 2: Red Profunda 2D-CNN + LSTM (Espaciotemporal) | Optuna TPE | 7 / 8 | 0.9896 | 7 | Sí | 1.3932 | {"arch_profile": "COMPACT_REGULARIZED", "learning_rate": 0.0025, "weight_decay": 0.002, "dropout": 0.28, "batch_size": 32, "pos_weight_mult": 1.0} | {"arch_profile": "PAPER_ORIGINAL", "learning_rate": 0.003082649433960293, "weight_decay": 0.0023852347578447075, "dropout": 0.19680559213273097, "batch_size": 48, "pos_weight_mult": 1.1664580622368363} | {"arch_profile": "PAPER_ORIGINAL", "epochs": 42, "batch_size": 48, "learning_rate": 0.0045, "weight_decay": 0.001, "dropout": 0.22} |