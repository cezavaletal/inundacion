# FASE 1 (CRISP-DM): COMPRENSIÓN DEL NEGOCIO Y DISEÑO DE ARQUITECTURA

## 1. Análisis del Problema de Inundaciones en el Perú
Las inundaciones constituyen el peligro de origen hidrometeorológico de mayor frecuencia e impacto socioeconómico en el Perú. Según los compendios estadísticos del **INDECI (SINPAD)** y los escenarios técnicos del **CENEPRED**, la ocurrencia de inundaciones responde a la interacción no lineal entre factores condicionantes del territorio (pendiente, elevación, geomorfología aluvial, proximidad a cauces y cobertura vegetal/urbana) y factores desencadenantes climáticos (precipitaciones intensas, anomalías del Fenómeno El Niño y saturación antecedente del suelo).

## 2. Objetivos Científicos y Tecnológicos
- **Objetivo General:** Desarrollar el **Sistema Inteligente de Predicción Geoespacial de Inundaciones (SIPGI-IA)** basado en algoritmos de inteligencia artificial que permita predecir y representar geoespacialmente zonas potencialmente afectadas por inundaciones, integrando información topográfica, climática, hidrológica y territorial.
- **Objetivos Específicos:**
  1. Integrar datasets geoespaciales multi-fuente (SENAMHI, CENEPRED, INDECI, INGEMMET, ANA, NASA SRTM, Copernicus) con trazabilidad de origen (`SEED_SYNTHETIC` vs `REAL_PUBLIC`).
  2. Caracterizar espacial y estadísticamente las 21 variables predictoras mediante un módulo de Análisis Exploratorio de Datos (EDA) con control de multicolinealidad ($\text{VIF}$) y autocorrelación espacial (Índice $I$ de Moran).
  3. Entrenar y comparar 3 modelos individuales (`Random Forest`, `XGBoost`, `LightGBM`), 2 modelos híbridos (`RF + XGBoost Spatial OOF Stacking` y `2D-CNN + LSTM`) y 1 modelo de referencia basado en reglas (`AHP Multicriterio`).
  4. Evaluar rigurosamente mediante Validación Cruzada por Bloques Espaciales, partición temporal *Out-of-Time*, intervalos de confianza Bootstrap al 95%, prueba de **McNemar** y prueba de **DeLong**.
  5. Explicar cada predicción global y localmente mediante valores **SHAP**.
  6. Desplegar los 9 módulos funcionales en una plataforma web interactiva con generación de reportes en PDF, Word (DOCX) y Excel (XLSX), control de acceso RBAC y bitácora de auditoría.

## 3. Criterios de Evaluación de Modelos e Indicadores de Éxito
1. **Sensibilidad (Recall) $\ge 0.85$:** Prioridad operativa para minimizar falsos negativos en sectores habitados.
2. **AUC-PR y AUC-ROC:** Capacidad discriminante global bajo desbalance de clases superior al índice basado en reglas con significancia estadística ($p < 0.05$).
3. **F1-Score y Especificidad:** Equilibrio entre detección efectiva de zonas inundables y control de falsas alarmas.
4. **Generalización Espacial y Temporal:** Desempeño consistente en bloques geográficos no vistos durante el entrenamiento y en periodos temporales posteriores.

