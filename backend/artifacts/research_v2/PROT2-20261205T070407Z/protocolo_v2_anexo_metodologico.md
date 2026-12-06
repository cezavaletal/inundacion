# Anexo metodológico — Protocolo SIPGI-IA v2 (PROT2-20261205T070407Z)

Generado automáticamente por `research_protocol_v2` 2.0.0 el 2026-12-05 07:04:07 UTC. Tiempo de cómputo: 345.3 s.

> **Advertencia de origen de datos.** El conjunto evaluado está etiquetado como `SEED_SYNTHETIC` (calibrado sintético). Los resultados validan el protocolo y el comportamiento relativo de los modelos; no deben presentarse como desempeño observado sobre inventarios reales del Perú.

## 1. Redacción sugerida para Materiales y Métodos

Se evaluaron seis enfoques (AHP (referencia), Random Forest, XGBoost, LightGBM, Híbrido RF+XGB, Híbrido 2D-CNN+LSTM) sobre n = 800 unidades espaciales de 10 cuencas (579 positivas; prevalencia 72,38 %), descritas por 21 predictores. La validación espacial empleó una validación cruzada anidada por bloques: en el bucle externo cada uno de los 5 bloques espaciales actuó una vez como conjunto de prueba y se excluyeron del entrenamiento las celdas situadas a menos de 0,015° (≈ 1,67 km) del bloque de prueba. En el bucle interno, los hiperparámetros de Random Forest, XGBoost y LightGBM se optimizaron con Optuna (muestreador TPE, semilla 42, 15 ensayos por modelo y pliegue) maximizando la AUC-PR media de una validación leave-one-block-out con el mismo buffer, aplicada exclusivamente sobre los bloques de entrenamiento externo. La imputación por mediana, el recorte winsorizado (percentiles 0,5–99,5) y la estandarización Z se ajustaron solo con los datos de entrenamiento de cada partición. El híbrido RF+XGB reutilizó los hiperparámetros óptimos del pliegue y generó sus meta-características fuera de pliegue por bloques; la red 2D-CNN+LSTM se entrenó con hiperparámetros fijos (42 épocas, lote 48, AdamW con tasa 0.0045, decaimiento 0.001, dropout 0.22). Las predicciones fuera de pliegue de todas las celdas se evaluaron con un umbral de 0,50 para los modelos de IA y 0,52 para AHP, intervalos de confianza al 95 % por Bootstrap estratificado (B = 1000), calibración (puntaje de Brier y su descomposición de Murphy, ECE con 10 intervalos, pendiente e intercepto de calibración), pruebas pareadas de DeLong y McNemar con corrección de Holm (α = 0.05) e índice I de Moran sobre los residuos.

La generalización temporal se evaluó con una partición Out-of-Time estricta: el preprocesamiento, la optimización de hiperparámetros y el entrenamiento usaron solo los años 2017, 2019, 2021 (n = 410) y la evaluación se realizó sobre 2023, 2024, 2025 (n = 390).

La transferibilidad multicuenca se evaluó dejando fuera, alternativamente, una vertiente hidrográfica completa y una cuenca completa, con los hiperparámetros congelados en la mediana (numéricos) o moda (categóricos) de los óptimos por pliegue de la validación espacial.

Para cuantificar el efecto techo por muestreo negativo se repitió la validación espacial manteniendo todos los positivos y la mitad de los negativos seleccionados de tres formas: los más fáciles (mayor distancia al río, mayor pendiente y menor TWI), una muestra aleatoria y los más difíciles (franja de transición llanura-ladera).


## 2. Protocolo y parámetros de entrenamiento

| Parámetro | Valor |
|---|---|
| Conjunto de datos | SIPGI-SEED-PERU-10BASINS-V1 |
| Origen de los datos | SEED_SYNTHETIC |
| SHA-256 | d387230d514cfea263aebe302c4c19d72f737ab0bf05df205d65d882e5c4bb51 |
| Unidades espaciales (n) | 800 |
| Positivos / negativos | 579 / 221 (prevalencia 72.38%) |
| Predictores | 21 |
| Cuencas | 10 |
| Bloques espaciales | 5 |
| Vertientes | AMAZONAS, PACIFICO, TITICACA |
| Años | 2017, 2019, 2021, 2023, 2024, 2025 |
| Bucle externo | Leave-one-block-out (5 bloques) |
| Zona de exclusión (buffer) | 0.015° ≈ 1.67 km |
| Bucle interno | Leave-one-block-out sobre los bloques de entrenamiento externo, con el mismo buffer |
| Optimización | Optuna TPE, 15 ensayos por modelo y pliegue, maximizando AUC-PR |
| Hiperparámetros congelados (E3, E4) | Mediana (numéricos) / moda (categóricos) de los óptimos por pliegue del E1 |
| Out-of-Time | Entrenamiento ≤ 2021; prueba ≥ 2023 |
| Umbral de decisión | 0.5 (modelos de IA); 0.52 (AHP) |
| Bootstrap | Estratificado por clase, B = 1000, percentiles 2,5–97,5 |
| Calibración | Brier + descomposición de Murphy, ECE/MCE (10 bins), pendiente/intercepto logit |
| Pruebas pareadas | DeLong (AUC) y McNemar (errores), corrección de Holm, α = 0.05 |
| Autocorrelación residual | I de Moran global, k = 8 vecinos IDW, 199 permutaciones |
| Semilla | 42 |
| Tiempo de ejecución (s) | 345.3 |
| Motor | research_protocol_v2 2.0.0 · PROT2-20261205T070407Z |


## 3. Espacios de búsqueda de hiperparámetros

| Modelo | Hiperparámetro | Tipo | Rango de búsqueda |
|---|---|---|---|
| Random Forest | n_estimators | int | [120, 320] paso 20 |
| Random Forest | max_depth | int | [4, 14] paso 1 |
| Random Forest | min_samples_split | int | [2, 14] paso 1 |
| Random Forest | min_samples_leaf | int | [1, 8] paso 1 |
| Random Forest | max_features | cat | {sqrt, log2, 0.6} |
| XGBoost | n_estimators | int | [100, 320] paso 20 |
| XGBoost | max_depth | int | [3, 7] paso 1 |
| XGBoost | learning_rate | float | [0.02, 0.2] log |
| XGBoost | subsample | float | [0.6, 0.95] |
| XGBoost | colsample_bytree | float | [0.6, 0.95] |
| XGBoost | min_child_weight | int | [1, 8] paso 1 |
| XGBoost | reg_alpha | float | [0.001, 2.0] log |
| XGBoost | reg_lambda | float | [0.5, 5.0] log |
| LightGBM | n_estimators | int | [90, 330] paso 30 |
| LightGBM | num_leaves | int | [8, 48] paso 1 |
| LightGBM | max_depth | int | [3, 8] paso 1 |
| LightGBM | learning_rate | float | [0.02, 0.2] log |
| LightGBM | min_child_samples | int | [5, 30] paso 1 |
| LightGBM | subsample | float | [0.6, 0.95] |
| LightGBM | colsample_bytree | float | [0.6, 0.95] |
| LightGBM | reg_alpha | float | [0.001, 2.0] log |
| LightGBM | reg_lambda | float | [0.2, 4.0] log |


## 4. Parámetros fijos

| Modelo | Parámetro fijo | Valor |
|---|---|---|
| Random Forest | class_weight | balanced_subsample |
| Random Forest | criterion | gini |
| Random Forest | bootstrap | True |
| XGBoost | objective | binary:logistic |
| XGBoost | eval_metric | logloss |
| XGBoost | tree_method | hist |
| XGBoost | scale_pos_weight | n_neg / n_pos (calculado en cada partición de entrenamiento) |
| LightGBM | objective | binary |
| LightGBM | class_weight | balanced |
| LightGBM | subsample_freq | 1 |
| LightGBM | boosting_type | gbdt |
| Híbrido RF+XGB | level_1 | RF + XGBoost con los hiperparámetros optimizados del mismo pliegue |
| Híbrido RF+XGB | level_1_oof | leave-one-block-out interno sobre los bloques de entrenamiento |
| Híbrido RF+XGB | meta_learner | Regresión logística L2 |
| Híbrido RF+XGB | meta_C | 1.2 |
| Híbrido RF+XGB | meta_class_weight | balanced |
| Híbrido RF+XGB | meta_features | 11 |
| Híbrido 2D-CNN+LSTM | cnn_input | parches 5x5x5 (elevación, pendiente, TWI, dist. río, LULC) |
| Híbrido 2D-CNN+LSTM | cnn | 2 x [Conv2d 3x3 + BatchNorm2d + GELU] + AdaptiveAvgPool2d |
| Híbrido 2D-CNN+LSTM | lstm_input | 15 días x 3 (lluvia diaria, acumulada, API k=0,85) |
| Híbrido 2D-CNN+LSTM | lstm_hidden | 24 |
| Híbrido 2D-CNN+LSTM | attention | softmax temporal aditiva |
| Híbrido 2D-CNN+LSTM | fusion_mlp | 48-20-1, BatchNorm1d, Dropout |
| Híbrido 2D-CNN+LSTM | loss | BCEWithLogitsLoss ponderada (pos_weight = n_neg / n_pos) |
| Híbrido 2D-CNN+LSTM | optimizer | AdamW |
| Híbrido 2D-CNN+LSTM | scheduler | CosineAnnealingLR |
| AHP (referencia) | method | AHP (Saaty) |
| AHP (referencia) | weights | {"slope_deg": 0.2, "dist_river_m": 0.2, "precip_max_24h_mm": 0.2, "twi": 0.18, "geomorph_suscept_index": 0.12, "lulc_runoff_coeff": 0.1} |
| AHP (referencia) | consistency_ratio | 0.034 |
| AHP (referencia) | trained | False |
| Híbrido 2D-CNN+LSTM | epochs | 42 |
| Híbrido 2D-CNN+LSTM | batch_size | 48 |
| Híbrido 2D-CNN+LSTM | learning_rate | 0.0045 |
| Híbrido 2D-CNN+LSTM | weight_decay | 0.001 |
| Híbrido 2D-CNN+LSTM | dropout | 0.22 |


## 5. Hiperparámetros óptimos por pliegue (bucle interno)

| Pliegue | Bloque | Modelo | AUC-PR interna | n_estimators | max_depth | min_samples_split | min_samples_leaf | max_features | learning_rate | subsample | colsample_bytree | min_child_weight | reg_alpha | reg_lambda | num_leaves | min_child_samples |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | Random Forest | 0.9962 | 180 | 7 | 9.0 | 2.0 | 0.6 |  |  |  |  |  |  |  |  |
| 1 | 1 | XGBoost | 0.9961 | 200 | 6 |  |  |  | 0.03167 | 0.78 | 0.8073 | 1.0 | 0.1013 | 0.7404 |  |  |
| 1 | 1 | LightGBM | 0.9972 | 210 | 3 |  |  |  | 0.03127 | 0.7067 | 0.7173 |  | 0.002458 | 1.071 | 33.0 | 8.0 |
| 2 | 2 | Random Forest | 0.9974 | 240 | 12 | 9.0 | 5.0 | 0.6 |  |  |  |  |  |  |  |  |
| 2 | 2 | XGBoost | 0.9976 | 100 | 7 |  |  |  | 0.1848 | 0.8829 | 0.7066 | 1.0 | 0.1814 | 1.378 |  |  |
| 2 | 2 | LightGBM | 0.9979 | 210 | 3 |  |  |  | 0.03045 | 0.8839 | 0.8539 |  | 0.3473 | 1.033 | 20.0 | 13.0 |
| 3 | 3 | Random Forest | 0.9968 | 140 | 7 | 6.0 | 4.0 | sqrt |  |  |  |  |  |  |  |  |
| 3 | 3 | XGBoost | 0.9966 | 200 | 6 |  |  |  | 0.03885 | 0.719 | 0.8198 | 1.0 | 1.369 | 0.5245 |  |  |
| 3 | 3 | LightGBM | 0.997 | 240 | 4 |  |  |  | 0.02698 | 0.6635 | 0.7687 |  | 0.004644 | 3.224 | 41.0 | 10.0 |
| 4 | 4 | Random Forest | 0.9969 | 120 | 6 | 2.0 | 3.0 | 0.6 |  |  |  |  |  |  |  |  |
| 4 | 4 | XGBoost | 0.9968 | 240 | 7 |  |  |  | 0.02581 | 0.762 | 0.7342 | 1.0 | 0.8764 | 0.7242 |  |  |
| 4 | 4 | LightGBM | 0.9968 | 150 | 7 |  |  |  | 0.04217 | 0.8191 | 0.6167 |  | 0.2363 | 0.9261 | 26.0 | 8.0 |
| 5 | 5 | Random Forest | 0.9972 | 140 | 7 | 6.0 | 4.0 | sqrt |  |  |  |  |  |  |  |  |
| 5 | 5 | XGBoost | 0.9971 | 240 | 6 |  |  |  | 0.02097 | 0.9395 | 0.8914 | 2.0 | 0.003983 | 0.7627 |  |  |
| 5 | 5 | LightGBM | 0.9975 | 180 | 6 |  |  |  | 0.05744 | 0.7238 | 0.6407 |  | 0.1947 | 2.128 | 46.0 | 8.0 |


## 6. Hiperparámetros consolidados (reportables en el artículo)

| Modelo | Hiperparámetro | Valor consolidado |
|---|---|---|
| Random Forest | n_estimators | 140 |
| Random Forest | max_depth | 7 |
| Random Forest | min_samples_split | 6 |
| Random Forest | min_samples_leaf | 4 |
| Random Forest | max_features | 0.6 |
| XGBoost | n_estimators | 200 |
| XGBoost | max_depth | 6 |
| XGBoost | learning_rate | 0.03167 |
| XGBoost | subsample | 0.78 |
| XGBoost | colsample_bytree | 0.8074 |
| XGBoost | min_child_weight | 1 |
| XGBoost | reg_alpha | 0.1814 |
| XGBoost | reg_lambda | 0.7405 |
| LightGBM | n_estimators | 210 |
| LightGBM | num_leaves | 33 |
| LightGBM | max_depth | 4 |
| LightGBM | learning_rate | 0.03127 |
| LightGBM | min_child_samples | 8 |
| LightGBM | subsample | 0.7238 |
| LightGBM | colsample_bytree | 0.7173 |
| LightGBM | reg_alpha | 0.1948 |
| LightGBM | reg_lambda | 1.071 |


## 7. Composición de los pliegues espaciales

| Pliegue | Bloque | Cuencas | n entrenamiento | Excluidas por buffer | n prueba | Prevalencia prueba | Pliegues internos | F1 AHP (referencia) | F1 Random Forest | F1 XGBoost | F1 LightGBM | F1 Híbrido RF+XGB | F1 Híbrido 2D-CNN+LSTM |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | Cuenca del Río Piura; Cuenca del Río Tumbes | 640 | 0 | 160 | 0.675 | 4 | 0.7543 | 0.9533 | 0.9717 | 0.9619 | 0.9615 | 0.9577 |
| 2 | 2 | Cuenca Chancay-Lambayeque y La Leche; Cuenca del Río Moche y Quebrada San Ildefonso | 640 | 0 | 160 | 0.6875 | 4 | 0.7241 | 0.9541 | 0.9633 | 0.9585 | 0.9537 | 0.968 |
| 3 | 3 | Cuenca del Río Rímac y Lurín | 720 | 0 | 80 | 0.7 | 4 | 0.7126 | 0.9541 | 0.963 | 0.963 | 0.9434 | 0.963 |
| 4 | 4 | Confluencia Marañón - Ucayali - Amazonas; Cuenca del Bajo y Medio Río Huallaga | 640 | 0 | 160 | 0.8187 | 4 | 0.7157 | 0.9887 | 0.9887 | 0.9848 | 0.981 | 0.9697 |
| 5 | 5 | Cuenca Quilca-Chili; Cuenca del Río Ramis e Ilave (Hoya del Titicaca); Cuenca del Río Vilcanota-Urubamba | 560 | 0 | 240 | 0.725 | 4 | 0.7832 | 0.9801 | 0.9625 | 0.9769 | 0.9679 | 0.9577 |


> **Nota.** El buffer no excluyó ninguna celda: los bloques espaciales están formados por cuencas completas separadas más de 1,67 km entre sí. La independencia espacial proviene de la separación por cuenca, no del buffer; redáctese así en el artículo.


## 8. E1 — Desempeño en validación cruzada espacial anidada (OOF)

| Modelo | Exactitud | Precisión | Recall | Especificidad | F1 [IC95] | AUC-ROC [IC95] | AUC-PR | Brier [IC95] | ECE | Pend. calib. | FN | FP | I Moran res. (p) | CV F1 entre bloques (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AHP (referencia) | 0.705 | 0.9942 | 0.5959 | 0.991 | 0.7451 [0.714–0.776] | 0.9436 [0.928–0.958] | 0.9773 | 0.1785 [0.171–0.185] | 0.2792 | 5.3397 | 234 | 2 | -0.011 (0.537) | 4.09 |
| Random Forest | 0.9563 | 0.9706 | 0.9689 | 0.9231 | 0.9697 [0.960–0.979] | 0.9921 [0.988–0.996] | 0.997 | 0.0387 [0.033–0.045] | 0.0583 | 2.4004 | 18 | 17 | -0.024 (0.186) | 1.76 |
| XGBoost | 0.9575 | 0.9772 | 0.9637 | 0.9412 | 0.9704 [0.960–0.979] | 0.9906 [0.986–0.995] | 0.9965 | 0.0335 [0.026–0.042] | 0.0264 | 1.2856 | 21 | 13 | -0.038 (0.039) | 1.16 |
| LightGBM | 0.9587 | 0.9823 | 0.9603 | 0.9548 | 0.9712 [0.961–0.980] | 0.9931 [0.989–0.996] | 0.9974 | 0.0311 [0.023–0.039] | 0.0238 | 1.3079 | 23 | 10 | -0.028 (0.131) | 1.16 |
| Híbrido RF+XGB | 0.95 | 0.9838 | 0.9465 | 0.9593 | 0.9648 [0.954–0.975] | 0.9925 [0.988–0.996] | 0.9972 | 0.0356 [0.027–0.045] | 0.033 | 1.0736 | 31 | 9 | -0.031 (0.087) | 1.48 |
| Híbrido 2D-CNN+LSTM | 0.9463 | 0.9621 | 0.9637 | 0.9005 | 0.9629 [0.951–0.972] | 0.9862 [0.980–0.991] | 0.9947 | 0.0429 [0.033–0.055] | 0.0319 | 0.6656 | 21 | 22 | -0.026 (0.113) | 0.58 |


### Pruebas pareadas frente a AHP (Holm sobre 5 comparaciones)

| Modelo A | Modelo B | ΔAUC (A−B) | Z DeLong | p DeLong | p DeLong (Holm) | n10/n01 | χ² McNemar | p McNemar | p McNemar (Holm) |
|---|---|---|---|---|---|---|---|---|---|
| Random Forest | AHP (referencia) | 0.0485 | 6.622 | 1e-06 | 5e-06 | 217/16 | 171.6738 | 1e-06 | 5e-06 |
| XGBoost | AHP (referencia) | 0.047 | 6.302 | 1e-06 | 5e-06 | 216/14 | 175.6565 | 1e-06 | 5e-06 |
| LightGBM | AHP (referencia) | 0.0495 | 6.667 | 1e-06 | 5e-06 | 214/11 | 181.3511 | 1e-06 | 5e-06 |
| Híbrido RF+XGB | AHP (referencia) | 0.0489 | 6.56 | 1e-06 | 5e-06 | 206/10 | 176.0417 | 1e-06 | 5e-06 |
| Híbrido 2D-CNN+LSTM | AHP (referencia) | 0.0426 | 5.809 | 1e-06 | 5e-06 | 215/22 | 155.5443 | 1e-06 | 5e-06 |


### Pruebas pareadas entre modelos de IA (Holm sobre la familia)

| Modelo A | Modelo B | ΔAUC (A−B) | Z DeLong | p DeLong | p DeLong (Holm) | n10/n01 | χ² McNemar | p McNemar | p McNemar (Holm) |
|---|---|---|---|---|---|---|---|---|---|
| Random Forest | XGBoost | 0.0015 | 1.177 | 0.238988 | 0.90052 | 12/13 | 0.0 | 1.0 | 1.0 |
| Random Forest | LightGBM | -0.001 | -1.213 | 0.22513 | 0.90052 | 9/11 | 0.05 | 0.823803 | 1.0 |
| Random Forest | Híbrido RF+XGB | -0.0004 | -0.473 | 0.636343 | 0.90052 | 15/10 | 0.64 | 0.423711 | 1.0 |
| Random Forest | Híbrido 2D-CNN+LSTM | 0.0059 | 2.574 | 0.010055 | 0.08044 | 23/15 | 1.2895 | 0.256145 | 1.0 |
| XGBoost | LightGBM | -0.0025 | -2.323 | 0.020178 | 0.141246 | 4/5 | 0.0 | 1.0 | 1.0 |
| XGBoost | Híbrido RF+XGB | -0.0019 | -2.303 | 0.021302 | 0.141246 | 10/4 | 1.7857 | 0.179565 | 1.0 |
| XGBoost | Híbrido 2D-CNN+LSTM | 0.0044 | 1.752 | 0.079737 | 0.398685 | 25/16 | 1.561 | 0.211522 | 1.0 |
| LightGBM | Híbrido RF+XGB | 0.0006 | 0.944 | 0.345315 | 0.90052 | 8/1 | 4.0 | 0.039062 | 0.39062 |
| LightGBM | Híbrido 2D-CNN+LSTM | 0.0069 | 2.967 | 0.003006 | 0.03006 | 26/16 | 1.9286 | 0.164915 | 1.0 |
| Híbrido RF+XGB | Híbrido 2D-CNN+LSTM | 0.0063 | 2.688 | 0.007199 | 0.064791 | 26/23 | 0.0816 | 0.775097 | 1.0 |


### Calibración

| Modelo | brier_score | brier_reliability | brier_resolution | brier_uncertainty | ece | mce | calibration_slope | calibration_intercept |
|---|---|---|---|---|---|---|---|---|
| AHP (referencia) | 0.1785 | 0.0917 | 0.111 | 0.1999 | 0.2792 | 0.4198 | 5.3397 | 2.7126 |
| Random Forest | 0.0387 | 0.0069 | 0.1682 | 0.1999 | 0.0583 | 0.2086 | 2.4004 | 0.2193 |
| XGBoost | 0.0335 | 0.003 | 0.1691 | 0.1999 | 0.0264 | 0.3513 | 1.2856 | 0.5094 |
| LightGBM | 0.0311 | 0.0031 | 0.1721 | 0.1999 | 0.0238 | 0.3422 | 1.3079 | 0.5294 |
| Híbrido RF+XGB | 0.0356 | 0.0071 | 0.1714 | 0.1999 | 0.033 | 0.6479 | 1.0736 | 1.0569 |
| Híbrido 2D-CNN+LSTM | 0.0429 | 0.0036 | 0.1591 | 0.1999 | 0.0319 | 0.3441 | 0.6656 | 0.2433 |


Atención temporal media de la 2D-CNN+LSTM (t−14 … t0): [0.0278, 0.0313, 0.036, 0.0422, 0.0482, 0.0543, 0.0593, 0.0641, 0.0675, 0.0721, 0.0763, 0.0809, 0.101, 0.1136, 0.1255]. Últimas 72 h: 34,01 %.


## 9. E2 — Validación temporal Out-of-Time

| Modelo | Exactitud | Precisión | Recall | Especificidad | F1 [IC95] | AUC-ROC [IC95] | AUC-PR | Brier [IC95] | ECE | Pend. calib. | FN | FP | I Moran res. (p) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AHP (referencia) | 0.6795 | 1.0 | 0.5928 | 1.0 | 0.7444 [0.699–0.787] | 0.9380 [0.912–0.960] | 0.9821 | 0.1863 [0.175–0.197] | 0.3141 | 5.3653 | 125 | 0 | -0.061 (0.019) |
| Random Forest | 0.9641 | 0.9711 | 0.9837 | 0.8916 | 0.9773 [0.966–0.989] | 0.9901 [0.980–0.997] | 0.9972 | 0.0393 [0.031–0.048] | 0.0708 | 2.5742 | 5 | 9 | -0.024 (0.384) |
| XGBoost | 0.9641 | 0.9741 | 0.9805 | 0.9036 | 0.9773 [0.964–0.989] | 0.9914 [0.983–0.997] | 0.9976 | 0.0279 [0.018–0.040] | 0.0223 | 1.1898 | 6 | 8 | -0.015 (0.613) |
| LightGBM | 0.9564 | 0.9739 | 0.9707 | 0.9036 | 0.9723 [0.959–0.984] | 0.9908 [0.982–0.997] | 0.9975 | 0.0292 [0.017–0.042] | 0.0248 | 0.821 | 9 | 8 | -0.006 (0.892) |
| Híbrido RF+XGB | 0.9641 | 0.9867 | 0.9674 | 0.9518 | 0.9770 [0.964–0.989] | 0.9929 [0.986–0.997] | 0.9981 | 0.0285 [0.017–0.041] | 0.0246 | 1.1474 | 10 | 4 | 0.015 (0.526) |
| Híbrido 2D-CNN+LSTM | 0.9385 | 0.9579 | 0.9642 | 0.8434 | 0.9610 [0.947–0.975] | 0.9858 [0.977–0.993] | 0.9962 | 0.0412 [0.027–0.057] | 0.0402 | 0.5793 | 11 | 13 | -0.005 (0.948) |


### Pruebas frente a AHP

| Modelo A | Modelo B | ΔAUC (A−B) | Z DeLong | p DeLong | p DeLong (Holm) | n10/n01 | χ² McNemar | p McNemar | p McNemar (Holm) |
|---|---|---|---|---|---|---|---|---|---|
| Random Forest | AHP (referencia) | 0.0521 | 4.672 | 3e-06 | 1.5e-05 | 120/9 | 93.7984 | 1e-06 | 5e-06 |
| XGBoost | AHP (referencia) | 0.0534 | 4.579 | 5e-06 | 1.5e-05 | 119/8 | 95.2756 | 1e-06 | 5e-06 |
| LightGBM | AHP (referencia) | 0.0527 | 4.514 | 6e-06 | 1.5e-05 | 116/8 | 92.3306 | 1e-06 | 5e-06 |
| Híbrido RF+XGB | AHP (referencia) | 0.0548 | 4.679 | 3e-06 | 1.5e-05 | 115/4 | 101.6807 | 1e-06 | 5e-06 |
| Híbrido 2D-CNN+LSTM | AHP (referencia) | 0.0478 | 3.981 | 6.9e-05 | 6.9e-05 | 114/13 | 78.7402 | 1e-06 | 5e-06 |


### Hiperparámetros óptimos del modelo Out-of-Time

| Modelo | n_estimators | max_depth | min_samples_split | min_samples_leaf | max_features | learning_rate | subsample | colsample_bytree | min_child_weight | reg_alpha | reg_lambda | num_leaves | min_child_samples |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Random Forest | 140 | 7 | 6.0 | 4.0 | sqrt |  |  |  |  |  |  |  |  |
| XGBoost | 120 | 6 |  |  |  | 0.1522 | 0.8247 | 0.8084 | 2.0 | 0.004028 | 0.865 |  |  |
| LightGBM | 150 | 7 |  |  |  | 0.1854 | 0.8254 | 0.6727 |  | 0.1644 | 0.562 | 32.0 | 5.0 |


## 10. E3 — Transferencia: dejar fuera una vertiente

| Fuera (vertiente) | n entrenamiento | n prueba | Prevalencia | AUC AHP (referencia) | F1 AHP (referencia) | AUC Random Forest | F1 Random Forest | AUC XGBoost | F1 XGBoost | AUC LightGBM | F1 LightGBM | AUC Híbrido RF+XGB | F1 Híbrido RF+XGB | AUC Híbrido 2D-CNN+LSTM | F1 Híbrido 2D-CNN+LSTM |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PACIFICO | 320 | 480 | 0.6792 | 0.9439 | 0.7481 | 0.9806 | 0.9544 | 0.9839 | 0.9479 | 0.9866 | 0.9518 | 0.9855 | 0.9399 | 0.9771 | 0.9401 |
| AMAZONAS | 560 | 240 | 0.825 | 0.957 | 0.7226 | 0.9894 | 0.97 | 0.9889 | 0.9751 | 0.991 | 0.975 | 0.991 | 0.9698 | 0.9912 | 0.9773 |
| TITICACA | 720 | 80 | 0.6875 | 0.9411 | 0.8043 | 0.9949 | 0.9643 | 0.9942 | 0.973 | 0.9942 | 0.973 | 0.9949 | 0.963 | 0.992 | 0.973 |


Desempeño agregado sobre todas las predicciones fuera de grupo:


| Modelo | Exactitud | Precisión | Recall | Especificidad | F1 [IC95] | AUC-ROC [IC95] | AUC-PR | Brier [IC95] | ECE | Pend. calib. | FN | FP |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AHP (referencia) | 0.705 | 0.9942 | 0.5959 | 0.991 | 0.7451 [0.714–0.776] | 0.9436 [0.928–0.958] | 0.9773 | 0.1785 [0.171–0.185] | 0.2792 | 5.3397 | 234 | 2 |
| Random Forest | 0.9425 | 0.9509 | 0.9706 | 0.8688 | 0.9607 [0.949–0.972] | 0.9854 [0.979–0.991] | 0.9945 | 0.0489 [0.042–0.056] | 0.0556 | 2.2203 | 17 | 29 |
| XGBoost | 0.9413 | 0.9539 | 0.9655 | 0.8778 | 0.9597 [0.949–0.971] | 0.9859 [0.980–0.991] | 0.9946 | 0.0436 [0.035–0.053] | 0.035 | 1.3397 | 20 | 27 |
| LightGBM | 0.945 | 0.9652 | 0.9585 | 0.9095 | 0.9619 [0.950–0.972] | 0.9885 [0.983–0.993] | 0.9956 | 0.0399 [0.031–0.049] | 0.0342 | 1.2022 | 24 | 20 |
| Híbrido RF+XGB | 0.9325 | 0.9696 | 0.9361 | 0.9231 | 0.9525 [0.941–0.965] | 0.9875 [0.982–0.992] | 0.9953 | 0.0444 [0.035–0.054] | 0.0405 | 1.1111 | 37 | 17 |
| Híbrido 2D-CNN+LSTM | 0.9363 | 0.9552 | 0.9568 | 0.8824 | 0.9560 [0.944–0.967] | 0.9825 [0.974–0.989] | 0.993 | 0.0483 [0.037–0.061] | 0.0354 | 0.5471 | 25 | 26 |


## 10. E3 — Transferencia: dejar fuera una cuenca

| Fuera (cuenca) | n entrenamiento | n prueba | Prevalencia | AUC AHP (referencia) | F1 AHP (referencia) | AUC Random Forest | F1 Random Forest | AUC XGBoost | F1 XGBoost | AUC LightGBM | F1 LightGBM | AUC Híbrido RF+XGB | F1 Híbrido RF+XGB | AUC Híbrido 2D-CNN+LSTM | F1 Híbrido 2D-CNN+LSTM |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cuenca del Río Piura | 720 | 80 | 0.6625 | 0.9448 | 0.7229 | 0.993 | 0.9515 | 0.9951 | 0.9615 | 0.9958 | 0.9608 | 0.9965 | 0.9412 | 0.9874 | 0.92 |
| Cuenca del Río Tumbes | 720 | 80 | 0.6875 | 0.9629 | 0.7826 | 0.9905 | 0.9455 | 0.9971 | 0.973 | 0.9971 | 0.9818 | 0.9971 | 0.972 | 0.9869 | 0.9533 |
| Cuenca Chancay-Lambayeque y La Leche | 720 | 80 | 0.675 | 0.9152 | 0.6667 | 0.9786 | 0.9346 | 0.9765 | 0.9346 | 0.9786 | 0.9346 | 0.9772 | 0.9346 | 0.985 | 0.932 |
| Cuenca del Río Moche y Quebrada San Ildefonso | 720 | 80 | 0.7 | 0.9464 | 0.7742 | 0.9955 | 0.973 | 0.9993 | 0.9818 | 0.9993 | 0.991 | 0.9963 | 0.9818 | 0.9881 | 0.9558 |
| Cuenca del Río Rímac y Lurín | 720 | 80 | 0.7 | 0.9382 | 0.7126 | 0.9948 | 0.9725 | 0.9963 | 0.9725 | 0.9993 | 0.9725 | 0.9978 | 0.963 | 0.9896 | 0.963 |
| Cuenca del Bajo y Medio Río Huallaga | 720 | 80 | 0.7875 | 0.9589 | 0.7525 | 0.9953 | 0.9841 | 0.9963 | 0.9921 | 0.9972 | 0.9841 | 0.9963 | 0.9841 | 0.9935 | 0.9683 |
| Confluencia Marañón - Ucayali - Amazonas | 720 | 80 | 0.85 | 0.9669 | 0.6796 | 0.9902 | 0.9855 | 0.9939 | 0.9784 | 0.9939 | 0.9855 | 0.9902 | 0.9855 | 0.9828 | 0.9385 |
| Cuenca Quilca-Chili | 720 | 80 | 0.65 | 0.9533 | 0.8182 | 0.9986 | 0.972 | 1.0 | 1.0 | 1.0 | 0.9903 | 1.0 | 0.9903 | 0.9966 | 0.9709 |
| Cuenca del Río Vilcanota-Urubamba | 720 | 80 | 0.8375 | 0.9483 | 0.7358 | 0.9977 | 0.9853 | 0.9954 | 0.9853 | 0.9943 | 0.9778 | 0.9954 | 0.9778 | 0.9862 | 0.9774 |
| Cuenca del Río Ramis e Ilave (Hoya del Titicaca) | 720 | 80 | 0.6875 | 0.9411 | 0.8043 | 0.9949 | 0.9643 | 0.9942 | 0.973 | 0.9942 | 0.973 | 0.9949 | 0.963 | 0.992 | 0.973 |


Desempeño agregado sobre todas las predicciones fuera de grupo:


| Modelo | Exactitud | Precisión | Recall | Especificidad | F1 [IC95] | AUC-ROC [IC95] | AUC-PR | Brier [IC95] | ECE | Pend. calib. | FN | FP |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AHP (referencia) | 0.705 | 0.9942 | 0.5959 | 0.991 | 0.7451 [0.714–0.776] | 0.9436 [0.928–0.958] | 0.9773 | 0.1785 [0.171–0.185] | 0.2792 | 5.3397 | 234 | 2 |
| Random Forest | 0.9537 | 0.9672 | 0.9689 | 0.914 | 0.9681 [0.958–0.978] | 0.9931 [0.990–0.996] | 0.9974 | 0.0349 [0.029–0.041] | 0.045 | 2.2393 | 18 | 19 |
| XGBoost | 0.965 | 0.9758 | 0.9758 | 0.9367 | 0.9758 [0.967–0.984] | 0.9941 [0.991–0.997] | 0.9978 | 0.0273 [0.021–0.035] | 0.0283 | 1.4069 | 14 | 14 |
| LightGBM | 0.965 | 0.9808 | 0.9706 | 0.9502 | 0.9757 [0.966–0.984] | 0.9944 [0.991–0.997] | 0.9979 | 0.0273 [0.020–0.035] | 0.0255 | 1.3524 | 17 | 11 |
| Híbrido RF+XGB | 0.9575 | 0.9823 | 0.9585 | 0.9548 | 0.9703 [0.960–0.980] | 0.9940 [0.991–0.997] | 0.9977 | 0.0306 [0.022–0.039] | 0.0261 | 1.1265 | 24 | 10 |
| Híbrido 2D-CNN+LSTM | 0.9375 | 0.9766 | 0.9361 | 0.9412 | 0.9559 [0.943–0.968] | 0.9890 [0.984–0.994] | 0.9958 | 0.0454 [0.035–0.057] | 0.0412 | 0.686 | 37 | 13 |


## 11. E4 — Sensibilidad al muestreo negativo (efecto techo)

| Escenario | n | Negativos | Pendiente negativos (°) | Dist. río negativos (m) | AUC AHP (referencia) | F1 AHP (referencia) | AUC Random Forest | F1 Random Forest | AUC XGBoost | F1 XGBoost | AUC LightGBM | F1 LightGBM | ΔAUC XGB−AHP | p DeLong (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FACIL (laderas lejanas) | 689 | 110 | 17.51–35.2 (media 25.53) | 2511.8 | 0.9959 | 0.7468 | 0.9962 | 0.981 | 0.9982 | 0.9869 | 0.9989 | 0.9878 | 0.0024 | 0.243794 |
| ALEATORIO | 689 | 110 | 5.41–35.2 (media 19.84) | 2011.7 | 0.9455 | 0.7468 | 0.9892 | 0.9741 | 0.9919 | 0.9765 | 0.9912 | 0.9767 | 0.0463 | 3e-06 |
| DIFICIL (transicion llanura-ladera) | 689 | 110 | 4.27–23.82 (media 13.56) | 1462.1 | 0.891 | 0.7451 | 0.9816 | 0.967 | 0.9872 | 0.9703 | 0.9886 | 0.9722 | 0.0962 | 3e-06 |


## 12. Entorno de software

| Paquete | Versión |
|---|---|
| python | 3.13.17 |
| numpy | 2.5.5 |
| pandas | 3.1.2 |
| scikit-learn | 1.9.1 |
| xgboost | 3.4.1 |
| lightgbm | 4.7.0 |
| torch | 2.15.0+cpu |
| optuna | 5.1.0 |
| scipy | 1.18.1 |
| shap | 0.54.1 |
| platform | Windows-10-10.0.19045-SP0 |
