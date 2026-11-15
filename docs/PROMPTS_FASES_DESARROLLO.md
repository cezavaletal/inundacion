# 📚 Compendio Maestro de Prompts por Fases de Desarrollo (SIPGI-IA)
> **Basado en los lineamientos de `Promptuario.docx` para desarrollo asistido con DeepSeek harness**  
> **Proyecto:** Sistema Inteligente de Predicción Geoespacial de Inundaciones y Zonas de Exposición mediante Inteligencia Artificial (SIPGI-IA)  
> **Framework:** CRISP-DM + Streamlit + Python 3.12 + PyTorch / Scikit-Learn

---

## 📑 Índice de Fases
1. [Fase 0: Preparación y Entorno](#fase-0-preparación)
2. [Fase 1: MVP - Módulo de Datos y Auditoría](#fase-1-mvp---módulo-de-datos)
3. [Fase 2: Módulo de Entrenamiento y Validación Cruzada Anidada](#fase-2-módulo-de-entrenamiento)
4. [Fase 3: Módulo de Evaluación Científica y Curvas ROC/PR](#fase-3-módulo-de-evaluación)
5. [Fase 4: Módulo de Explicabilidad (Grad-CAM++, Atención y Máscaras)](#fase-4-módulo-de-explicabilidad)
6. [Fase 5: Módulo de Reportes Tripartitos y Exportación 600 DPI](#fase-5-módulo-de-reportes-tripartitos-y-exportación-600-dpi)
7. [Fase 6: Módulo de Inferencia Individual y Severidad](#fase-6-módulo-de-inferencia-individual-y-severidad)
8. [Fase 7: Optimización Optuna UI y Visualización Científica de Trials](#fase-7-optimización-optuna-ui-y-visualización-científica-de-trials)
9. [Fase 8: Portal Web Ejecutivo Gerencial en Angular (Front-Gerencia)](#fase-8-portal-web-ejecutivo-gerencial-en-angular-front-gerencia)

---

## Fase 0: Preparación
```markdown
Actúa como un Arquitecto de Software y Especialista DevOps.
Tu tarea es estructurar y configurar el entorno base para el desarrollo de la aplicación SIPGI-IA usando Streamlit y Python en Windows.

Especificaciones Requeridas:
1. Estructura del Proyecto:
   - Directorio raíz con separación limpia entre backend (`backend/app/`), interfaz gráfica (`streamlit_app/`), datos oficiales (`data/`), artefactos (`backend/artifacts/`) y documentación (`docs/`).
   - Modularización de páginas en `streamlit_app/pages/` con ordenamiento numérico estandarizado.
2. Dependencias:
   - Configuración del entorno virtual `.venv` con Python 3.12.
   - Instalación de librerías base: `streamlit`, `pandas`, `numpy`, `scipy`, `scikit-learn`, `matplotlib`, `seaborn`, `geopandas`, `shap`, `optuna`, `torch`, `folium`, `streamlit-folium`, `reportlab`, `python-docx`, `openpyxl`.
3. Configuración de DeepSeek harness:
   - Protocolo de ejecución sin fuga de datos (*No Data Leakage*).
   - Verificación de arranque de Streamlit mediante scripts ejecutores `.bat` y `.ps1`.
```

---

## Fase 1: MVP - Módulo de Datos
```markdown
Actúa como un Ingeniero de Datos Geoespaciales y Especialista en EDA.
Tu tarea es implementar el Módulo de Ingesta, Auditoría y Exploración de Datos en `streamlit_app/pages/02_📂_Ingesta_y_EDA.py`.

Especificaciones Requeridas:
1. Carga de Imágenes y Vectores (Dataset Público):
   - Soporte para huella satelital Sentinel-2 / UNOSAT de inundaciones del Ciclón Yaku (Shapefiles `.shp` georreferenciados en EPSG:4326).
   - Componente de subida de imágenes satelitales adicionales (PNG, JPG, GeoTIFF, GeoJSON).
2. Editor de Metadata:
   - Formulario interactivo para visualizar y editar: Título del dataset, Institución emisora (INDECI/SENAMHI/ANA), Tipo de licencia, Especialista responsable y Notas técnicas.
   - Botón de guardado persistente en sesión y registro en la bitácora inmutable de auditoría.
3. Visualización del Dataset:
   - Explorador granular con filtros cruzados por Departamento y Condición de Terreno (Inundado Y=1 vs No Inundado Y=0).
   - Selector dinámico de registros a inspeccionar y tabla interactiva.
4. Validación de Grupos:
   - Tabla de balance territorial por departamento/cuenca con cálculo de tasa de positivos.
   - Prueba inferencial de Independencia de Grupos (Chi-Cuadrado χ²) con estadístico, p-valor y grados de libertad para descartar sesgo territorial.
5. Estadística Descriptiva con Tablas y Gráficos Explicables:
   - Tabla de estadísticos descriptivos completos (Media, Desv. Estándar, Mínimo, Mediana Q2, Máximo, Asimetría / Skewness, Curtosis) de las 21 variables.
   - Matriz de Correlación no paramétrica de Spearman.
   - Diagnóstico de Multicolinealidad mediante Factores de Inflación de la Varianza (VIF).
   - Diagramas de cajas (boxplots) de variables físicas contrastadas (Y=1 vs Y=0).
   - Botón de exportación de figuras en 600 DPI con tarjeta explicativa hidro-geomorfológica al pie.
```

---

## Fase 2: Módulo de Entrenamiento
```markdown
Actúa como un Científico de Datos de Machine Learning y Especialista en Modelos Híbridos.
Tu tarea es implementar el Módulo de Entrenamiento y Calibración en `streamlit_app/pages/03_🤖_Entrenamiento_ML.py`.

Especificaciones Requeridas:
1. Selector de Modelo:
   - Catálogo interactivo con los 6 modelos: Random Forest, XGBoost, LightGBM, Híbrido 1 (Stacking Espacial RF+XGB), Híbrido 2 (2D-CNN + LSTM Temporal) y Línea Base Normativa (AHP CENEPRED).
2. Configuración de Hiperparámetros y Validación Cruzada Anidada (Nested CV 5x3):
   - Definir estructura formal de CV: 5 folds externos (Outer Folds) + 3 inner folds por fold.
   - Dentro de CADA fold externo:
     a. Ejecutar búsqueda bayesiana de hiperparámetros con Optuna sobre los 3 inner folds.
     b. Reentrenar con los mejores hiperparámetros sobre outer_train completo.
     c. Evaluar UNA SOLA VEZ sobre outer_val (independiente).
   - Agregar los 5 resultados con una observación por fold externo, calculando Media, Desviación Estándar e Intervalo de Confianza del 95% (IC 95%).
3. Ejecución y Monitoreo en Tiempo Real:
   - Barra de progreso dinámica `st.progress()` y contenedor `st.empty()` mostrando el fold activo, celda analizada y tiempo transcurrido.
4. Calibración de Probabilidades y Umbral:
   - Selector de método: Platt Scaling (Sigmoide) vs Regresión Isotónica vs Ensamble Directo.
   - Simulador de Umbral Operativo (τ) para alternar entre Política Preventiva Humanitaria (τ < 0.50) y Política Fiscal (τ > 0.60).
5. Tablas y Gráficos Explicables:
   - Tabla detallada por fold externo y tabla agregada con IC 95%.
   - Diagrama de Confiabilidad (Curva de Calibración con Brier Score).
   - Descarga en 600 DPI y justificación científica al pie.
```

---

## Fase 3: Módulo de Evaluación
```markdown
Actúa como un Investigador Estadístico, Científico de Datos y Evaluador de Algoritmos de Inteligencia Artificial.
Tu tarea es implementar el Módulo de Evaluación Científica Robusta y Pruebas Inferenciales en `streamlit_app/pages/04_📈_Evaluacion_Cientifica.py`, cumpliendo estrictamente con la Fase 5 de CRISP-DM.

---

### OBJETIVO DEL MÓDULO
Diseñar un entorno analítico interactivo que permita contrastar empírica y estadísticamente el rendimiento de los 6 modelos evaluados sobre el conjunto de prueba espacial independiente, verificando la superioridad de la IA frente a la línea base normativa y erradicando la subjetividad mediante pruebas de significancia (p < 0.05).

---

### ESPECIFICACIONES TÉCNICAS REQUERIDAS:

1. Métricas Exhaustivas por Modelo y Bootstrap IC 95%:
   - Tabla multidimensional que reporte: AUC-ROC, Precision-Recall AUC (PR-AUC), Sensitivity/Recall (TPR), Specificity (TNR), Precision (PPV), F1-Score, Brier Score (calibración cuadrática) y Risk Management Score.
   - Intervalos de confianza Bootstrap al 95% (B=400 remuestreos espaciales) para cada métrica, certificando la estabilidad matemática de cada modelo.

2. Matrices de Confusión Interactivas con Impacto Operativo:
   - Selector interactivo para inspeccionar la matriz de cualquier modelo (Random Forest, XGBoost, LightGBM, Híbrido Stacking, CNN-LSTM, AHP Normativo).
   - Interruptor dinámico para alternar entre:
     a. Frecuencia Absoluta (número exacto de celdas territoriales: TN, FP, FN, TP).
     b. Matriz Normalizada (porcentajes de acierto y error sobre el total de casos reales).
   - Panel de Interpretación de Costos de Desastre:
     - Verdaderos Positivos (TP): Población e infraestructura alertada oportunamente.
     - Falsos Negativos (FN): Omisiones críticas que representarían riesgo inminente de pérdidas de vidas humanas.
     - Falsos Positivos (FP): Falsas alarmas que acarrean costos innecesarios de evacuación y logística.
     - Verdaderos Negativos (TN): Sectores seguros correctamente identificados.

3. Curvas Comparativas Superpuestas (ROC y Precision-Recall):
   - Curvas ROC (Receiver Operating Characteristic):
     - Graficar en un panel las curvas de los 6 modelos usando sus trayectorias reales de FPR y TPR extraídas del registro.
     - Incluir diagonal de azar (AUC = 0.50) y leyenda con AUC-ROC exacto a 4 decimales.
   - Curvas PR (Precision-Recall):
     - Graficar simultáneamente la curva Precisión vs. Recall para todos los modelos.
     - Incluir línea base horizontal de prevalencia natural (P = 0.50 en benchmark balanceado) y valor de PR-AUC.
     - Marcar el punto óptimo de compromiso F1-Score máximo.

4. Pruebas Estadísticas Inferenciales de Hipótesis Pareadas:
   - Formulación formal de hipótesis:
     - Hipótesis Nula (H₀): No existe diferencia estadísticamente significativa entre el modelo de IA y el índice normativo tradicional.
     - Hipótesis Alternativa (H₁): El modelo híbrido de IA discrimina con superioridad estadísticamente significativa frente a la línea base.
   - Test de DeLong: Prueba no paramétrica para contrastar la diferencia entre áreas bajo la curva ROC (Δ AUC, error estándar y p-valor bilateral).
   - Test Pareado de McNemar: Evaluación de la discordancia en la matriz de contingencia 2x2 de predicciones con corrección por continuidad de Yates (estadístico χ² y p-valor < 0.05).
   - Dictamen formal automatizado: Conclusión explícita indicando si se "Rechaza H₀ (p < 0.05)" con significancia estadística al 95% de confianza.

5. Interpretabilidad Científica y Exportación a 600 DPI:
   - Cada figura debe contar con botón de descarga en resolución de publicación científica (PNG 600 DPI) y PNG 300 DPI.
   - Cada tabla debe incluir exportación directa a Excel (.xlsx).
   - Recuadros explicativos obligatorios al pie de cada elemento con fundamentación hidro-geomorfológica para el jurado calificador.
```

---

## Fase 4: Módulo de Explicabilidad
```markdown
Actúa como un Investigador en Inteligencia Artificial Explicable (XAI), Físico Teórico y Científico Geoespacial.
Tu tarea es implementar el Módulo Multimodal de Explicabilidad Científica e Interpretabilidad Hidro-geomorfológica en `streamlit_app/pages/05_🔍_Explicabilidad_XAI.py`, cumpliendo estrictamente con la Fase 5 de CRISP-DM y las directrices del Promptuario.

---

### OBJETIVO DEL MÓDULO
Erradicar el paradigma de "caja negra" en el aprendizaje profundo y ensembles espaciales mediante una arquitectura de explicabilidad multimodal que descomponga las decisiones del modelo en cuatro dimensiones complementarias:
1. Dimensión Espacial Convolucional (Grad-CAM++).
2. Dimensión Temporal Recurrente (Mecanismos de Atención LSTM).
3. Dimensión Cartográfica Satelital (Superposición de Máscaras y Métricas IoU/Dice).
4. Dimensión Marginal de Teoría de Juegos (Valores de Shapley SHAP global y local).

---

### ESPECIFICACIONES TÉCNICAS REQUERIDAS:

1. Grad-CAM++ (Gradient-weighted Class Activation Mapping Plus Plus):
   - Formulación matemática:
     $$L_{\text{Grad-CAM++}}^c(i, j) = \text{ReLU}\left( \sum_k w_k^c \cdot A^k(i, j) \right)$$
     donde los pesos de ponderación de gradientes de orden superior se calculan como:
     $$w_k^c = \sum_{a}\sum_{b} \alpha_{ab}^{kc} \cdot \text{ReLU}\left(\frac{\partial Y^c}{\partial A^k(a, b)}\right)$$
   - Proyección de activación sobre el parche territorial del vecindario (tensor espacial 5x5 o vecindad topográfica local).
   - Selector interactivo de canal morfométrico de contraste: Elevación MDE, Pendiente (°), Índice Topográfico de Humedad (TWI) y Distancia al Río (m).
   - Mapa de calor en escala Jet/Inferno con mapa base de curvas de nivel, mostrando con exactitud qué celdas aledañas canalizan el flujo hacia la celda evaluada.

2. Mapas de Atención Temporal LSTM (Secuencia Pluvial Antecedente):
   - Formulación matemática del mecanismo de atención tipo Bahdanau:
     $$e_t = v_a^\top \tanh(W_a h_t + b_a), \quad \alpha_t = \frac{\exp(e_t)}{\sum_{\tau=1}^{15} \exp(e_\tau)}, \quad c = \sum_{t=1}^{15} \alpha_t h_t$$
   - Visualización de la serie temporal de 15 días previos al evento hidroclimático (precipitación diaria en mm/día e Índice de Precipitación Antecedente API-15).
   - Gráfico de barras temporales con pesos de atención normalizados $\alpha_t \in [0, 1]$ ($\sum \alpha_t = 1.0$), destacando la "ventana de saturación de memoria" (días $t-3$ a $t-1$ previos al desborde durante el Ciclón Yaku).
   - Interpretación de la física del suelo: capacidad de campo, retención hídrica y punto de escorrentía superficial crítica.

3. Visualización y Superposición de Máscaras Territoriales:
   - Panel comparativo de 3 capas geoespaciales sincronizadas:
     a. Máscara Satelital Observada: Celdas anegadas registradas por el sensor Sentinel-2 (UNOSAT / Copernicus EMS).
     b. Máscara de Predicción IA: Clasificación binaria y probabilística según umbrales CENEPRED a $\tau = 0.50$.
     c. Máscara de Discordancia Espacial (Aciertos y Errores):
        - Verde: Verdaderos Positivos (Acuerdo pleno: Inundación detectada).
        - Azul celeste: Verdaderos Negativos (Acuerdo pleno: Territorio seco seguro).
        - Rojo: Falsos Negativos (Omisión crítica del modelo).
        - Ámbar: Falsos Positivos (Falsa alarma / zona de amortiguamiento).
   - Cálculo de métricas de concordancia espacial:
     - Coeficiente de Similitud de Dice: $\text{DSC} = \frac{2 |A \cap B|}{|A| + |B|}$
     - Intersección sobre Unión (Jaccard Index): $\text{IoU} = \frac{|A \cap B|}{|A \cup B|}$
   - Filtro territorial interactivo por Departamento (Piura, Lambayeque, La Libertad, Tumbes, Áncash).

4. Valores SHAP (SHapley Additive exPlanations):
   - SHAP Global: Gráfico de barras horizontales con el ranking de los 15 factores condicionantes y desencadenantes prioritarios extraídos del registro oficial auditado (`mean_abs_shap`, porcentaje de importancia relativa y dirección del efecto).
   - SHAP Local (Gráfico de Cascada / Waterfall): Descomposición individual para cualquier celda territorial seleccionada, cuantificando cómo cada factor empuja la probabilidad por encima o por debajo del valor base $E[f(X)]$.

5. Interpretabilidad Científica, Tablas y Gráficos a 600 DPI:
   - Exportación obligatoria en doble resolución: PNG 300 DPI y PNG 600 DPI (Calidad Editorial / Publicación Científica) con metadatos WGS 84.
   - Tablas interactivas con botón de descarga a Excel (.xlsx).
   - Recuadros explicativos obligatorios al pie de cada visualización con fundamentación hidro-geomorfológica.
```

---

## Fase 5: Módulo de Reportes Tripartitos y Exportación 600 DPI
```markdown
Actúa como un Especialista en Generación Automatizada de Documentos Técnicos, Arquitecto de Software Científico y Auditor en Gestión del Riesgo de Desastres (CENEPRED / INDECI / SINAGERD).
Tu tarea es implementar el Módulo Integral de Reportes Tripartitos Oficiales y Exportación Científica a 600 DPI en `streamlit_app/pages/07_📑_Generador_Reportes.py` (con soporte backend en `app/services/report_service.py`), cumpliendo estrictamente con la Fase 6 de CRISP-DM (Despliegue / Deployment), las 10 secciones de la Sección 4.7 de `PLAN.md` y los estándares de publicación científica Q1.

---

### OBJETIVO DEL MÓDULO
Diseñar, compilar y certificar un motor integral de generación y exportación documental tripartita (PDF Ejecutivo, Word Técnico editable y Excel Analítico multi-hoja) junto con una galería de artefactos visuales científicos en ultra-alta resolución (600 DPI) y tablas analíticas con interpretabilidad hidro-geomorfológica integrada, incorporando firmas criptográficas SHA-256, trazabilidad inmutable y rigor conceptual (diferenciando Susceptibilidad, Amenaza, Exposición y Riesgo) para la toma de decisiones en los tres niveles de gobierno.

---

### ESPECIFICACIONES TÉCNICAS REQUERIDAS:

1. Generación Tripartita Oficial Automatizada (10 Secciones Estructuradas - Sección 4.7):
   - Formato PDF Ejecutivo (`ReportLab`):
     - Documento formal de alta fidelidad visual orientado a ministros, gobernadores regionales y directores de defensa civil.
     - Paleta institucional (#0F172A, #1E3A8A, #7F1D1D) con márgenes normalizados de 1.6 cm, encabezados y pies de página formales.
     - Sello de integridad criptográfica al pie con código único (`REP-SIPGI-YYYYMMDD_HHMMSS`), marca temporal UTC y hash SHA-256 del artefacto.
     - Contenido exhaustivo según las 10 secciones obligatorias:
       1. Resumen Ejecutivo con KPIs espaciales (celdas evaluadas, superficie total km², área en Muy Alta y Alta susceptibilidad, población aproximada, viviendas e infraestructura crítica).
       2. Descripción Metodológica y Marco Conceptual (CRISP-DM y diferenciación rigurosa: Susceptibilidad vs Amenaza vs Exposición vs Riesgo).
       3. Variables Predictoras Integradas (21 variables en 4 dimensiones físicas y fuentes oficiales SENAMHI / ANA / INGEMMET / SRTM).
       4. Resultados del Análisis Exploratorio de Datos (EDA, VIF e Índice I de Moran).
       5. Métricas de los Modelos e Intervalos de Confianza Bootstrap al 95%.
       6. Comparación Estadística de Algoritmos (Pruebas de hipótesis inferenciales DeLong y McNemar frente a línea base normativa).
       7. Mapa Cartográfico de Susceptibilidad y Predicción Geoespacial (orientación norte, barra de escala métrica, CRS EPSG:4326 y leyenda de 5 niveles CENEPRED).
       8. Análisis de Exposición Territorial (tabla multidimensional de población y servicios esenciales expuestos).
       9. Interpretación de Resultados y Explicabilidad Global SHAP.
       10. Limitaciones Metodológicas y Recomendaciones Operativas para la Gestión Prospectiva y Correctiva.
   - Formato Word (.docx) Técnico (`python-docx`):
     - Documento editable formateado para sustentos de ingeniería, expedientes técnicos de inversión pública (Invierte.pe / SNIP), peritajes judiciales y anexos de tesis científicas.
     - Estilos jerárquicos tipografiados (Heading 1-3), tablas con cabeceras estilizadas en azul institucional (#1E3A8A), bordes nítidos, texto justificado, figuras vectoriales/rasterizadas integradas y recuadros de advertencia metodológica.
   - Formato Excel (.xlsx) Analítico Multi-Hoja (`openpyxl`):
     - Libro de cálculo avanzado compuesto por 7 hojas estructuradas con filtros, cabeceras en azul marino, tipografía calibri/arial y anchos de columna adaptativos:
       * `1_Resumen_Ejecutivo`: Metadatos del informe, notas normativas CENEPRED y distribución de celdas por nivel de susceptibilidad.
       * `2_Modelos_IA_Estadistica`: Métricas completas de los 6 modelos (Accuracy, Precision, Recall, Specificity, F1, ROC-AUC, PR-AUC, IC 95% Bootstrap, McNemar χ², DeLong Z y p-valores bilaterales).
       * `3_EDA_y_VIF`: Estadísticos descriptivos de las 21 variables predictoras (Media, Mediana, Desv. Estándar, Mín, Máx, IQR, Asimetría y Factores de Inflación de la Varianza VIF).
       * `4_Exposicion_Territorial`: Desglose multidimensional de elementos expuestos por nivel de severidad (superficie km², población aproximada, viviendas, colegios, postas médicas/hospitales, red vial km, puentes y áreas agrícolas ha).
       * `5_Explicabilidad_SHAP`: Importancia global de factores predictores (`mean_abs_shap`, porcentaje de importancia relativa y dirección del efecto).
       * `6_Predicciones_Celdas`: Padrón geoespacial granular de celdas territoriales evaluadas con coordenadas geográficas (WGS 84), probabilidad calculada, nivel de susceptibilidad y principal variable detonante.
       * `7_Auditoria_e_Integridad`: Bitácora técnica inmutable con código de reporte, usuario responsable, rol RBAC, timestamp ISO 8601 UTC, CRS oficial y resúmenes hash SHA-256 de los 3 documentos generados.

2. Generación y Exportación de Figuras Científicas a 600 DPI (Calidad Editorial) y 300 DPI:
   - Motor de renderizado en Matplotlib con opción dual de resolución: 300 DPI (Web y distribución digital) y 600 DPI (Estándar de Revistas Q1 / Impresión Cartográfica Oficial de Gran Formato).
   - Catálogo de Figuras Científicas Disponibles para Descarga Independiente:
     a. *Mapa Cartográfico de Susceptibilidad y Amenaza*: Grilla de coordenadas geográficas en CRS EPSG:4326 (WGS 84), rosa de los vientos (orientación norte), barra de escala gráfica métrica calibrada, leyenda cromática oficial CENEPRED de 5 niveles (Muy Bajo a Muy Alto) y metadatos de fuentes oficiales (SENAMHI, ANA, INGEMMET, NASA SRTM).
     b. *Panel Comparativo ROC y Precision-Recall*: Curvas superpuestas de los 6 modelos evaluados sobre el conjunto de prueba espacial independiente, con diagonal de azar y línea base de prevalencia natural.
     c. *Diagrama de Confiabilidad y Calibración*: Calibración de probabilidades empíricas vs predichas con cálculo del Brier Score cuadrático frente a la diagonal de calibración perfecta.
     d. *Gráfico de Importancia Global SHAP*: Barras horizontales del Top 15 de variables con gradiente de dirección de efecto hidro-geomorfológico (factores detonantes vs factores atenuantes).
     e. *Matriz de Confusión Operativa*: Mapa de calor 2x2 contrastando frecuencias absolutas y porcentajes normalizados, con desglose explícito de costos humanitarios (FN) vs costos fiscales de evacuación (FP).
   - Cada figura debe contar con botones de descarga independientes en PNG (300 DPI y 600 DPI) y recuadro obligatorio al pie (*Interpretación Científica y Explicabilidad Hidro-geomorfológica*).

3. Tablas Científicas con Interpretabilidad y Explicabilidad:
   - Renderizado interactivo de las tablas analíticas en Streamlit con visualización limpia y filtros rápidos.
   - Botón individual de exportación a Excel (.xlsx) por cada tabla científica generada.
   - Tarjetas obligatorias de interpretabilidad técnica al pie de cada tabla, sustentando los hallazgos para jurados académicos y evaluadores de riesgo de desastres.

4. Seguridad, Integridad Criptográfica y Auditoría Inmutable:
   - Cálculo automático de checksums SHA-256 para cada uno de los tres artefactos generados (PDF, Word, Excel).
   - Registro inmutable en base de datos SQLite y tabla `audit_logs` con usuario, rol, IP, timestamp ISO 8601 y hash SHA-256 del reporte.
   - Verificación estricta de control de acceso basado en roles (RBAC) con permiso `reports:generate`.

5. Interfaz de Usuario Avanzada en Streamlit (`07_📑_Generador_Reportes.py`):
   - Selectores reactivos de Ámbito Hidrográfico (Cuencas), Ámbito Departamental y Modelo Predictor (con preselección automática del Modelo Campeón).
   - Previsualización ejecutiva interactiva en vivo (Live Preview) con KPIs de impacto antes de la generación.
   - Botón principal de generación con spinner y barra de progreso dinámica.
   - Pestañas organizadas:
     * Pestaña 1: 📥 Descargas Tripartitas Oficiales (PDF, Word, Excel) con tamaños de archivo, checksums SHA-256 visibles y resumen situacional.
     * Pestaña 2: 🔬 Galería de Figuras a 600 DPI (Calidad Editorial) con visualización y descargas independientes (300 DPI / 600 DPI).
     * Pestaña 3: 📊 Tablas Científicas con Interpretabilidad (Métricas, Exposición, SHAP, EDA/VIF, Celdas Críticas) y descargas a Excel.
     * Pestaña 4: 🛡️ Certificado de Integridad Criptográfica, Trazabilidad y Auditoría Inmutable.
```

---

## Fase 6: Módulo de Inferencia Individual y Severidad
```markdown
Actúa como un Especialista en Sistemas de Soporte a la Decisión en Tiempo Real (DSS), Científico de Datos de Machine Learning y Evaluador del Riesgo de Desastres (CENEPRED / INDECI / SINAGERD).
Tu tarea es implementar el Módulo de Inferencia Individual, Cálculo de Severidad y Explicabilidad SHAP en Tiempo Real en `streamlit_app/pages/08_🔮_Inferencia_Individual.py` (con soporte backend en `app/services/inference_service.py` y endpoint REST `/api/v1/predictions/single-cell`), cumpliendo estrictamente con la Fase 6 de CRISP-DM (Despliegue / Deployment), la Sección 4.3 de `PLAN.md` y las especificaciones de `Promptuario.docx` (P45-P49).

---

### OBJETIVO DEL MÓDULO
Diseñar e implementar un entorno analítico interactivo de inferencia puntual en tiempo real que permita a los especialistas simular o ingresar los 21 factores físicos, climáticos e hidrológicos de cualquier celda territorial (grilla de 1 ha / 100 m × 100 m), cuantificar la probabilidad de susceptibilidad con intervalos de confianza Bootstrap al 95% (pruebas estadísticas robustas), clasificar la severidad bajo la escala oficial de 5 niveles CENEPRED, descomponer aditivamente la decisión mediante explicabilidad local SHAP (diferenciando factores desencadenantes vs. atenuantes) y emitir recomendaciones operativas de campo para brigadas de INDECI y SINAGERD.

---

### ESPECIFICACIONES TÉCNICAS REQUERIDAS:

1. Predicción Individual Puntual e Interactiva:
   - Formulario reactivo y sliders para ingresar o simular las 21 variables predictoras organizadas en 4 dimensiones físicas:
     * Dimensión Topográfica (6 variables): Elevación MDE (msnm), Pendiente del terreno (°), Orientación/Aspecto (°), Índice Topográfico de Humedad (TWI), Curvatura (1/100m) y Acumulación de flujo (ln celdas).
     * Dimensión Hidrometeorológica (5 variables): Precipitación máxima en 24h (mm/día), Precipitación acumulada 72h (mm), Intensidad pluvial máxima (mm/h), Precipitación antecedente a 15 días (API-15 en mm) e Índice de estacionalidad climática [0-1].
     * Dimensión Hidrológica (5 variables): Distancia al río principal (m), Distancia a cuerpos de agua (m), Densidad de drenaje (km/km²), Orden de corriente de Strahler (1-7) y Compacidad de cuenca (Gravelius Kc).
     * Dimensión Territorio y Cobertura (5 variables): Coeficiente de escorrentía LULC (C ∈ [0.05, 0.95]), Densidad poblacional (hab/km²), Fracción urbana impermeable [0-1], Densidad vial (km/km²) y Grado de susceptibilidad geomorfológica [1-5].
   - Catálogo de Escenarios Emblemáticos Preconfigurados del Perú:
     * Ciclón Yaku — Llanura Aluvial Baja (Catacaos, Piura): Pendiente plana (0.8°), TWI saturado (14.8), lluvia torrencial extrema (185 mm/día) y cota baja (22 msnm). Severidad Crítica / Nivel 5.
     * Quebrada Torrencial Interandina (Chosica, Río Rímac): Pendiente pronunciada (28.5°), lluvia convectiva concentrada (68 mm/día), cauce estrecho y material aluviónico. Riesgo Alto / Nivel 4.
     * Terraza Alta Resguardada (Sector Seguro): Cota elevada (280 msnm), pendiente moderada (9.5°), lejanía a cauces (1,600 m) y suelo permeable. Severidad Muy Baja / Nivel 1.
     * Llanura Meándrica Amazónica (Bajo Marañón / Ucayali): Valle meándrico plano con restingas inundables por lluvias antecedentes prolongadas. Severidad Muy Alta / Nivel 5.
   - Selector de Celdas Reales del Benchmark: Carga automática de los 21 parámetros físicos auditados de cualquier celda territorial registrada filtrando por Cuenca o ID de celda.

2. Cálculo de Severidad y Pruebas Estadísticas Robustas (Bootstrap IC 95%):
   - Inferencia instantánea utilizando el Modelo Campeón activo o cualquiera de los modelos del ensamble (Random Forest, XGBoost, LightGBM, Híbrido RF+XGB Stacking, Híbrido CNN-LSTM, Línea Base AHP).
   - Estimación de la probabilidad de susceptibilidad continua: $P(Y=1 \mid \mathbf{x}) \in [0.00, 1.00]$ y porcentaje ($0\% - 100\%$).
   - Cuantificación de incertidumbre predictiva mediante Intervalos de Confianza Bootstrap al 95%:
     $$[\text{IC}_{\text{inf}}, \text{IC}_{\text{sup}}] = \left[ Q_{0.025}(\{p_b\}), Q_{0.975}(\{p_b\}) \right]$$
     estimado a partir de la dispersión de predicciones de los estimadores del ensamble o remuestreo no paramétrico, con reporte del error estándar ($\sigma$).
   - Clasificación cromática en los 5 niveles normativos oficiales de CENEPRED:
     * Nivel 1: Muy Bajo ($P < 0.15$) — Verde `#16a34a` (Condición Segura).
     * Nivel 2: Bajo ($0.15 \le P < 0.35$) — Verde Claro `#84cc16` (Vigilancia).
     * Nivel 3: Moderado ($0.35 \le P < 0.50$) — Amarillo `#eab308` (Precaución).
     * Nivel 4: Alto ($0.50 \le P < 0.75$) — Naranja `#ea580c` (Alerta Naranja / Severo).
     * Nivel 5: Muy Alto ($P \ge 0.75$) — Rojo `#dc2626` (Alerta Roja / Crítico).
   - Cálculo del Índice de Severidad Territorial Compuesto (0 a 100) ponderando probabilidad intrínseca y factores de exposición.
   - Simulador de Umbral Operativo ($\tau \in [0.10, 0.90]$) para alternar entre Política Preventiva Humanitaria ($\tau \le 0.40$) y Política Fiscal ($\tau \ge 0.60$).

3. Desglose Explicativo Local Instantáneo (SHAP) y Protocolo INDECI:
   - Descomposición aditiva exacta de Shapley ($f(\mathbf{x}) = \phi_0 + \sum_{j=1}^{21} \phi_j$):
     * Gráfico de Cascada / Barras Horizontales (*SHAP Waterfall Plot*) con valor base esperado $E[f(X)]$ y contribución marginal $\phi_j$ de cada variable.
     * Exportación de la figura en doble resolución: **PNG 300 DPI** y **PNG 600 DPI (Calidad Editorial)**.
     * Desglose en dos paneles analíticos:
       - **Factores Desencadenantes ($\phi_j > 0$):** Variables que incrementan el riesgo en la celda evaluada.
       - **Factores Atenuantes ($\phi_j < 0$):** Variables de resguardo natural que reducen el riesgo.
   - Protocolo y Directivas Operativas de Campo para INDECI / SINAGERD:
     * Nivel de Alerta oficial (Verde, Amarilla, Naranja, Roja).
     * Directiva operativa de evacuación comunitaria con indicación de la **cota mínima de seguridad sugerida (msnm)**.
     * Medidas de ingeniería y protección civil inmediata (despliegue de motobombas, barreras de contención, apertura de compuertas).
     * Diagnóstico técnico de campo contextualizado según los factores detonantes activos.
   - Exportación de la Ficha Técnica de Inferencia:
     * Descarga inmediata en Libro Excel (`.xlsx`) y JSON estructurado con sello temporal UTC y trazabilidad de auditoría.
```

---

## Fase 7: Optimización Optuna UI y Visualización Científica de Trials
```markdown
Actúa como un Especialista en Optimización Bayesiana de Hiperparámetros, Arquitecto AutoML e Investigador en Machine Learning Geoespacial (CRISP-DM / CENEPRED / INDECI / SINAGERD).
Tu tarea es diseñar e implementar el Módulo Avanzado de Optimización Bayesiana de Hiperparámetros, Monitoreo de Ensayos y Visualización Científica de Trials (Optuna UI) en `streamlit_app/pages/10_⚙️_Optuna_UI.py` (con motor de backend en `app/services/optuna_service.py` y puente reactivo en `streamlit_app/modules/optuna_bridge.py`), cumpliendo con la Fase 4 y 5 de CRISP-DM (Modelado y Evaluación), las directivas P50–P54 de `Promptuario.docx` y estándares de publicación Q1 para experimentación y reproducibilidad científica.

---

### OBJETIVO DEL MÓDULO
Proveer un laboratorio analítico interactivo de AutoML que permita a investigadores y evaluadores de riesgo configurar espacios de búsqueda de hiperparámetros, ejecutar optimización bayesiana guiada por Tree-structured Parzen Estimator (TPE) bajo validación cruzada espacial (Spatial Block CV) sin fuga de datos, monitorear la convergencia trial a trial en tiempo real, desentrañar la sensibilidad del modelo mediante descomposición fANOVA (Importancia de Hiperparámetros) y coordenadas paralelas, exportar la evidencia gráfica en calidad editorial (300 DPI y 600 DPI) y aplicar directamente los hiperparámetros óptimos al registro de producción del modelo campeón.

---

### ESPECIFICACIONES TÉCNICAS REQUERIDAS:

1. Configuración Reactiva del Espacio de Búsqueda y Validación Espacial:
   - Selector dinámico de Algoritmo Predictor:
     * `RANDOM_FOREST`: Ensamble bagging con pesos balanceados por submuestra.
     * `XGBOOST`: Gradient boosting con regularización L1/L2 y compensación de desbalance (`scale_pos_weight`).
     * `LIGHTGBM`: Gradient boosting basado en histogramas con crecimiento leaf-wise.
     * `HYBRID_RF_XGB`: Meta-clasificador de apilamiento espacial (Spatial OOF Stacking) con modulación hidro-topográfica.
   - Selector de Métrica Objetivo a Maximizar:
     * `PR-AUC` (Área bajo la curva Precision-Recall): Métrica primaria recomendada debido al desbalance natural de inundaciones territoriales.
     * `ROC-AUC`: Capacidad general de discriminación entre celdas inundables y seguras.
     * `Recall` (Sensibilidad): Prioridad humanitaria de protección civil para minimizar falsos negativos (FN).
     * `F1-Score`: Media armónica balanceada entre precisión y exhaustividad.
     * `Cost-Sensitive Score` (RMS Score): Función de pérdida asimétrica penalizando 5x las omisiones de inundación frente a falsas alarmas.
   - Parámetros de Ejecución del Estudio:
     * Número de Trials ($N \in [5, 100]$): Por defecto 15 trials para exploración interactiva y hasta 100 para convergencia profunda.
     * Algoritmo de Muestreo: Tree-structured Parzen Estimator (`TPESampler`) con semilla reproducible (`seed=42`).
     * Protocolo de Validación: Validación cruzada espacial estratificada por bloques geográficos (*Spatial Block CV* con 3 o 5 pliegues) garantizando que la evaluación interna no sufra de autocorrelación espacial ni data leakage.
   - Sliders de Rangos de Hiperparámetros según el Algoritmo Seleccionado:
     * Random Forest: `n_estimators` [50, 300], `max_depth` [3, 16], `min_samples_split` [2, 20], `min_samples_leaf` [1, 10], `max_features` (`sqrt`, `log2`, ratio float).
     * XGBoost: `n_estimators` [50, 300], `max_depth` [2, 10], `learning_rate` [0.01, 0.30 log], `subsample` [0.50, 1.00], `colsample_bytree` [0.50, 1.00], `reg_alpha` [0.001, 10.0 log], `reg_lambda` [0.1, 10.0 log].
     * LightGBM: `n_estimators` [50, 300], `num_leaves` [15, 63], `max_depth` [2, 10], `learning_rate` [0.01, 0.30 log], `min_child_samples` [5, 40], `subsample` [0.50, 1.00], `colsample_bytree` [0.50, 1.00], `reg_alpha` [0.001, 10.0 log], `reg_lambda` [0.1, 10.0 log].
     * Híbrido RF+XGB Stacking: Regularización $C$ de regresión logística meta-learner [0.01, 10.0 log], penalización (`l1`, `l2`), ponderación de interacción TWI-Slope [0.1, 2.0].

2. Monitoreo de Convergencia y Gestión de Trials en Tiempo Real:
   - Panel de KPIs en Vivo:
     * Mejor Score Obtenido ($\max \text{Score}$).
     * Trial Óptimo (# ID ganador).
     * Mejora Porcentual ($\Delta\%$) respecto al modelo base no optimizado.
     * Total de Trials Completados / Podados (*Pruned*).
     * Tiempo Total de Sintonización y Duración Promedio por Ensayo.
   - Gráfico de Historial de Optimización (*Optimization History Plot*):
     * Visualización simultánea de la métrica de cada trial individual (puntos de dispersión) y la curva envolvente del mejor valor histórico alcanzado (*Best Value Step Function*).
   - Tabla Dinámica Completa de Ensayos (Trials Registry):
     * Columnas: `Número`, `Score Objetivo`, `Mejor Hasta Ahora`, `Estado` (`COMPLETE`, `PRUNED`, `FAIL`), `Duración (s)` e Hiperparámetros específicos evaluados.
     * Filtros rápidos por desempeño (Top 5, Top 10, Todos).
     * Botón de descarga directa de la tabla completa de trials en formato Excel (`.xlsx`).

3. Visualización Científica Avanzada de Hiperparámetros (300 DPI y 600 DPI):
   - Gráfico de Importancia de Hiperparámetros (*Hyperparameter Importances*):
     * Descomposición por fANOVA (Functional Analysis of Variance) o importancia por permutación que cuantifica qué fracción de la varianza en el score objetivo es atribuible a cada hiperparámetro.
     * Gráfico de barras horizontales con ranking porcentual.
   - Gráfico de Coordenadas Paralelas (*Parallel Coordinate Plot*):
     * Ejes verticales para cada hiperparámetro y eje final para el score objetivo.
     * Mapeo de trayectorias con gradiente cromático (azul a rojo/dorado) que evidencia las zonas hiperdimensionales donde se concentran los mejores desempeños.
   - Gráfico de Cortes Marginales (*Slice Plot*):
     * Proyección 2D del score frente a cada parámetro individual para diagnosticar zonas de convexidad, mesetas de estabilidad y sobreajuste.
   - Soporte Dual de Exportación Científica:
     * Renderizado interactivo con Plotly para exploración en pantalla.
     * Renderizado estático con Matplotlib con doble botón de exportación: **PNG 300 DPI (Web)** y **PNG 600 DPI (Calidad Editorial Q1)**.
     * Tarjeta obligatoria al pie: *Interpretación Científica y Sensibilidad Estadística*.

4. Ficha Técnica de Hiperparámetros Óptimos, Exportación y Actualización en Producción:
   - Resumen estructurado del trial ganador con los valores exactos encontrados y su justificación metodológica frente al riesgo de sobreajuste.
   - Botón de descarga de la Ficha Técnica de Sintonización en formato JSON (`optuna_best_hyperparameters_<model>_<timestamp>.json`) con metadatos completos (algoritmo, métrica, trials, timestamp, semilla, versión de Optuna).
   - Botón "🚀 Aplicar Hiperparámetros Óptimos al Modelo":
     * Persiste los nuevos hiperparámetros en el registro activo del modelo (`models_evaluation_registry.json`).
     * Registra el evento en la bitácora inmutable de auditoría (`audit_logs`) con tipo `HYPERPARAMETER_TUNING_APPLIED`.
     * Muestra alerta de confirmación con el nuevo puntaje esperado.

5. Estructura de la Interfaz Streamlit (`streamlit_app/pages/10_⚙️_Optuna_UI.py`):
   - Sidebar: Selección de Algoritmo, Métrica Objetivo, Número de Trials, Sliders de Rangos y Botón Principal de Ejecución.
   - Pestaña 1: 📈 Historial de Convergencia y Tabla de Trials (Gráfico de evolución + Tabla de ensayos completa + Descarga Excel).
   - Pestaña 2: 🔬 Importancia de Hiperparámetros (fANOVA a 300/600 DPI + Coordenadas Paralelas interactivas).
   - Pestaña 3: 🔍 Análisis Marginal y Cortes (Slice Plots para inspección individual de hiperparámetros).
   - Pestaña 4: 💾 Ficha Técnica de Mejores Hiperparámetros, Exportación JSON y Aplicación al Modelo.
```

---

## Fase 8: Portal Web Ejecutivo Gerencial en Angular (Front-Gerencia)
```markdown
Actúa como un Arquitecto de Software Frontend Especialista en Angular 20, Diseñador de Sistemas de Soporte a la Decisión Ejecutiva (Executive DSS / BI Geoespacial) y Especialista en Comunicación del Riesgo de Desastres (CENEPRED / INDECI / SINAGERD).
Tu tarea es estructurar, conectar y consolidar el Portal Web Ejecutivo Gerencial en `front-gerencia/` (Angular 20), integrándolo con la API REST de FastAPI (`http://localhost:8000/api/v1/`) como el entorno de visualización y gobernanza post-entrenamiento para autoridades y usuarios gerenciales, cumpliendo estrictamente con la Fase 6 de CRISP-DM (Despliegue / Deployment) y las directivas de interoperabilidad de `Promptuario.docx`.

---

### OBJETIVO DEL MÓDULO
Transformar la aplicación en Angular de `front-gerencia` —actualmente basada en datos mock locales— en un **Portal Ejecutivo de Monitoreo y Toma de Decisiones Post-Entrenamiento (Modo Consulta y Gobernanza)**. Una vez que los modelos de Machine Learning y ensambles híbridos son entrenados, validados y optimizados en el laboratorio técnico (Streamlit / Backend), el portal en Angular permite a ministros, gobernadores regionales, directores de defensa civil y evaluadores del riesgo acceder a una experiencia visual de alto nivel, limpia, intuitiva y 100% orientada a resultados: visualización de KPIs consolidados, cartografía de susceptibilidad CENEPRED, análisis de infraestructura crítica expuesta, alertas tempranas INDECI y descarga inmediata de informes ejecutivos certificados, sin necesidad de interactuar con código, hiperparámetros o consolas técnicas.

---

### PRINCIPIOS DE ARQUITECTURA Y SEPARACIÓN DE ROLES

1. **Separación de Responsabilidades por Perfil de Usuario:**
   - **Streamlit (`streamlit_app/`):** *Laboratorio de Ingeniería de IA, I+D y Experimentación Científica.* Orientado a Científicos de Datos, Ingenieros de ML e Investigadores. Permite entrenar modelos, ejecutar validación cruzada anidada, sintonizar con Optuna, analizar curvas ROC/PR, calcular valores SHAP y simular inferencia celular interactiva.
   - **Angular (`front-gerencia/`):** *Portal de Decisión Ejecutiva, Gobernanza y Difusión Institucional.* Orientado a Alcaldes, Gobernadores, Ministros, Directores de COEN / INDECI y Jefes de Operaciones. Modo **solo lectura (Read-Only Post-Entrenamiento)** con visualizaciones directas de la situación territorial actual y el modelo campeón activo.

2. **Flujo de Operación Post-Entrenamiento:**
   $$\text{Entrenamiento en Lab (Streamlit/API)} \longrightarrow \text{Publicación del Modelo Campeón} \longrightarrow \text{Consumo Automático en Front Gerencial (Angular)}$$
   El front gerencial no entrena ni ajusta hiperparámetros: lee en tiempo real el estado del sistema desde los endpoints REST de FastAPI y presenta la información digerida para la toma de decisiones estratégicas.

---

### ESPECIFICACIONES TÉCNICAS REQUERIDAS:

1. Arquitectura de Servicios Angular y Desacoplamiento de Mocks:
   - Reemplazar progresivamente los datos estáticos de `renderVals()` en las páginas clave por Servicios HTTP Angular (`HttpClient` / RxJS) inyectables con tipado estricto (`TypeScript`):
     * `DashboardService`: Conecta con `GET /api/v1/dashboard/summary` para abastecer el tablero ejecutivo con datos reales:
       - 6 KPIs ejecutivos: Total de zonas analizadas, superficie en riesgo Alto/Muy Alto (km²), elementos expuestos, eventos históricos registrados, estado del modelo activo y fecha de actualización.
       - Desglose de superficie por los 5 niveles CENEPRED (Muy Bajo, Bajo, Moderado, Alto, Muy Alto).
       - Evolución temporal de eventos y distribución de riesgo por cuencas piloto (Piura, Rímac, Amazonas).
     * `GeoExplorerService`: Conecta con `GET /api/v1/geo/explorer` y `POST /api/v1/exposure/analyze`:
       - Alimenta el visor cartográfico nacional (`/explorador/mapa-nacional`) con las celdas territoriales, sus probabilidades predichas y categorización oficial.
       - Permite filtrar dinámicamente por Ámbito Hidrográfico (UH-PIURA, UH-RIMAC, UH-AMAZONAS o Nacional) y Departamento.
       - Presenta el balance de infraestructura expuesta (hospitales, colegios, vías terrestres, viviendas y hectáreas agrícolas).
     * `ModelsService`: Conecta con `GET /api/v1/models`:
       - Muestra la Ficha Ejecutiva del Modelo Campeón Activo (`champion_model_key`), destacando métricas directivas (ROC-AUC, PR-AUC, Recall) y la justificación de selección frente al índice normativo AHP.
       - Presenta las principales variables detonantes (Top SHAP Global) explicadas en lenguaje hidro-geomorfológico comprensible para no expertos en IA.
     * `ReportsService`: Conecta con `GET /api/v1/reports` y `GET /api/v1/reports/{report_code}/download/{fmt}`:
       - Provee acceso directo a la descarga de informes oficiales tripartitos ya generados (PDF Ejecutivo, Word Técnico y Excel Analítico multi-hoja) con visualización de firmas hash SHA-256.

2. Adaptación de Pantallas Ejecutivas de Alto Impacto:
   - **02 Dashboard Ejecutivo (`/dashboard`):**
     * Indicadores clave en tarjetas de alto contraste con gradientes institucionales y cifras consolidadas.
     * Gráfico de distribución de susceptibilidad territorial bajo la paleta oficial CENEPRED (#16a34a, #84cc16, #eab308, #ea580c, #dc2626).
     * Histograma de eventos históricos por año o por departamento con switch reactivo.
     * Panel situacional del modelo IA activo con insignia de certificación.
   - **04–05 Visor Cartográfico y Análisis de Zona (`/explorador/mapa-nacional`, `/explorador/analisis-zona`):**
     * Visualizador geoespacial optimizado para sala de crisis (*War Room*).
     * Selector rápido de cuenca/departamento que actualiza al instante las celdas en peligro.
     * Panel lateral desplegable con el inventario de elementos expuestos y la cota mínima de seguridad sugerida para evacuación.
   - **03 Centro de Alertas y Notificaciones (`/notificaciones`):**
     * Alertas situacionales generadas por el sistema (alertas rojas por eventos de lluvia extrema, avisos de activación de quebradas o desbordes).
     * Recomendaciones directivas de campo para INDECI y SINAGERD (despliegue de maquinaria, preparación de albergues temporales).
   - **08–10 Centro de Información y Reportes:**
     * Centro de descarga rápida de los reportes tripartitos oficiales generados por el motor de reportes de la plataforma.

3. Interceptor de Autenticación, Seguridad y RBAC:
   - `AuthInterceptor` en Angular para adjuntar automáticamente el token JWT (`Authorization: Bearer <token>`) en cada petición al backend.
   - Servicio de autenticación conectado a `POST /api/v1/auth/login` con almacenamiento seguro de sesión.
   - Manejo de roles enfocado en directivos (`Usuario consultor` para lectura general y `Analista / Administrador` para descarga de reportes ejecutivos e inspección detallada).

4. Resiliencia, Fallback y Experiencia de Usuario (UX/UI):
   - Soporte de **Modo Desconectado / Fallback Híbrido**: Si el backend no está disponible o el usuario abre la aplicación sin conexión al servidor, el frontend recurre con gracia a los datos de demostración preconfigurados (`renderVals()`), indicando claramente el estado mediante un banner de conexión (*🟢 En Vivo con API FastAPI* vs *🟡 Modo Demostración Local*).
   - Animaciones suaves de transición, indicadores de carga (skeletons) y diseño completamente adaptativo para proyectores de sala de crisis y tablets de autoridades en terreno.
```


