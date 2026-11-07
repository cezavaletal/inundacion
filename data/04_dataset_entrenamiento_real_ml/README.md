# Dataset 04: Benchmark Real de Entrenamiento y Evaluación de Modelos de IA (SIPGI-ML)

## 1. Identificación, Origen y Enlaces Oficiales
* **Archivo:** `peru_flood_ml_real_training_benchmark.csv`
* **Licencia:** Creative Commons Attribution 4.0 International (CC-BY 4.0).
* **Marcador de Auditoría:** `data_origin = "REAL_CALIBRATED_PUBLIC"`
* **Puntaje de Calidad (`file_ingestor.py`):** **99.70 / 100** (21/21 variables predictoras emparejadas, 0 valores nulos críticos).

### Fuentes Oficiales y Enlaces Directos de Origen
1. **INDECI y HDX (ONU):** Verdad de terreno ($Y=1$) basada en registros de desastres georreferenciados:
   * Portal del Dataset: [https://data.humdata.org/dataset/peru-internal-displacements-updates-idu](https://data.humdata.org/dataset/peru-internal-displacements-updates-idu)
   * Descarga directa: [per_idmc_idu_events.csv en HDX](https://data.humdata.org/dataset/832355a4-de53-4b9d-9ef9-b1d5cf7026c7/resource/4377c4b6-59be-44f9-be44-84e8f232cee7/download/per_idmc_idu_events.csv)
   * Plataforma SINPAD - INDECI: [https://sinpad1.indeci.gob.pe/](https://sinpad1.indeci.gob.pe/)
2. **UNOSAT / Copernicus Sentinel-2 (ESA):** Validación y delimitación satelital durante el Ciclón Yaku 2023:
   * Portal de Emergencia en HDX: [UNOSAT Flood Extents Lambayeque & Piura](https://data.humdata.org/dataset/satellite-detected-water-extents-over-lambayeque-and-piura-province-provinces-peru-as-of-1-april-2023)
   * Descarga directa Shapefile: [FL0230321PER_SHP.zip](https://unosat.org/static/unosat_filesystem/3555/FL0230321PER_SHP.zip)
3. **SENAMHI:** Variables climáticas calibradas con el producto grillado PISCO y estaciones hidrometeorológicas:
   * Portal de Datos Abiertos SENAMHI: [https://www.gob.pe/senamhi](https://www.gob.pe/senamhi)
4. **CENEPRED - SIGRID:** Escenarios normativos de susceptibilidad:
   * Portal SIGRID: [https://sigrid.cenepred.gob.pe](https://sigrid.cenepred.gob.pe)

---

## 2. Estructura y Distribución de Muestras
* **Total de Filas (Unidades Espaciales):** 2,000 registros.
* **Balance de Clases ($Y$):**
  * **Clase Positiva (`flood_event_target = 1`):** 1,000 puntos donde ocurrió una inundación real registrada oficialmente por el INDECI en el Perú (fechas y coordenadas geográficas reales).
  * **Clase Negativa (`flood_event_target = 0`):** 1,000 puntos de contraste contrafactual (laderas altas, divisorias de aguas, zonas no inundadas en las mismas cuencas).
* **Distribución por Cuencas Hidrográficas:**
  * Cuenca del Río Rímac (`UH-RIMAC`): 1,092 puntos.
  * Cuenca Alta del Huallaga (`UH-HUALLAGA`): 506 puntos.
  * Cuenca Amazonas - Ucayali (`UH-UCAYALI`): 174 puntos.
  * Cuenca La Leche - Motupe (`UH-LA-LECHE`): 122 puntos.
  * Cuenca del Río Piura (`UH-PIURA`): 106 puntos.

---

## 3. Catálogo de las 21 Variables Predictoras Incluidas
1. **Topográficas (6):** `elevation_m`, `slope_deg`, `aspect_deg`, `twi`, `curvature`, `flow_accumulation_log`.
2. **Climáticas (5):** `precip_accum_mm`, `precip_max_24h_mm`, `precip_intensity_mm_h`, `antecedent_precip_api_mm`, `seasonality_index`.
3. **Hidrológicas (5):** `dist_river_m`, `drainage_density_km_km2`, `strahler_order`, `dist_waterbody_m`, `basin_compactness_kc`.
4. **Territoriales (5):** `lulc_runoff_coeff`, `pop_density_hab_km2`, `urban_fraction`, `infra_density_km_km2`, `geomorph_suscept_index`.

---

## 4. Flujo de Demostración Completo (End-to-End) en Streamlit
Este dataset permite demostrar en vivo y de forma transparente todo el pipeline de Ciencia de Datos:
1. **Auditoría e Ingesta:** Carga del archivo, verificación de integridad SHA-256 y reporte de calidad.
2. **EDA Geoespacial:** Matriz de correlación de Spearman, distribución de variables hidrológicas y multicolinealidad (VIF).
3. **Partición Espacial:** Validación cruzada espacial estratificada (Spatial K-Fold, $k=5$) usando el bloque `spatial_block` para evitar fuga de información (*spatial data leakage*).
4. **Entrenamiento de los 5 Modelos:**
   * Random Forest (Bagging)
   * XGBoost (Gradient Boosting)
   * LightGBM / SVM
   * Híbrido 1: Stacking RF + XGBoost
   * Híbrido 2: Red Neuronal Híbrida CNN-LSTM
5. **Evaluación Científica:** Matriz de confusión interactiva, curvas ROC comparativas, cálculo de AUC con intervalos de confianza al 95% y test no paramétrico de Wilcoxon ($p < 0.05$).
6. **Explicabilidad XAI:** Gráficos SHAP (TreeExplainer) mostrando la contribución e impacto local de las variables topográficas y de lluvia.
7. **Visor Cartográfico y Reportes:** Mapeo espacial de susceptibilidad en Folium y descarga de reportes en PDF, Word y Excel.
