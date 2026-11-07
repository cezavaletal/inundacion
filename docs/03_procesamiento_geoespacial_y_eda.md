# FASE 3 (CRISP-DM): PROCESAMIENTO GEOESPACIAL Y ANÁLISIS EXPLORATORIO DE DATOS (EDA)

## 1. Pipeline de Preparación de Datos Libre de *Data Leakage*
El módulo `backend/app/ml/preprocessing.py` implementa la clase `GeospatialPreprocessor`, la cual:
1. Homogeneiza coordenadas entre `EPSG:4326` y los husos métricos peruanos `EPSG:32717` (Zona 17S), `EPSG:32718` (Zona 18S) y `EPSG:32719` (Zona 19S).
2. Calcula e integra las 21 variables predictoras topográficas, climáticas, hidrológicas y territoriales.
3. Ajusta los umbrales de recorte intercuantílico ($0.5\%\text{–}99.5\%$), imputadores por mediana y escaladores `StandardScaler` **exclusivamente sobre el subconjunto de entrenamiento** (`df_train`), impidiendo cualquier fuga de información hacia validación o prueba.
4. Genera tensores espaciotemporales 3D/4D (`X_spatial_patches` de $5 \times 5 \times 5$ canales y `X_temporal_seq` de $15 \times 3$ pasos diarios) para alimentar el modelo híbrido profundo **2D-CNN + LSTM**.

## 2. Análisis Exploratorio de Datos (EDA) e Interpretación Científica
El módulo `backend/app/ml/eda.py` ejecuta automáticamente:
- Estadísticas descriptivas paramétricas y no paramétricas (media, mediana, DE, IQR, asimetría y curtosis).
- Detección de valores faltantes y atípicos por criterio de Tukey ($1.5 \times \text{IQR}$) y puntaje $Z > 3$.
- Matrices de correlación de Pearson y asociación ordenada respecto a la variable objetivo.
- Diagnóstico de multicolinealidad mediante el **Factor de Inflación de la Varianza ($\text{VIF}$)**.
- Perfiles hidromorfométricos por bandas de pendiente ($0^\circ\text{–}2^\circ$ a $>20^\circ$) y distancia a cauces ($0\text{–}300\text{ m}$ a $>3000\text{ m}$).
- Prueba de autocorrelación espacial mediante el **Índice Global $I$ de Moran** con contraste de significancia por permutación Monte Carlo.

