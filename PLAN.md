# PROYECTO: PLATAFORMA INTELIGENTE DE PREDICCIÓN GEOESPACIAL DE INUNDACIONES Y ZONAS DE EXPOSICIÓN MEDIANTE INTELIGENCIA ARTIFICIAL

## 1. ROL Y RESPONSABILIDAD

Actúa como un equipo multidisciplinario de expertos conformado por:

- Científico de datos especializado en Machine Learning y Deep Learning.
- Especialista en inteligencia artificial aplicada a la gestión de riesgos de desastres.
- Ingeniero geoespacial especializado en Sistemas de Información Geográfica (SIG).
- Especialista en teledetección, cartografía y análisis territorial.
- Arquitecto de software especializado en aplicaciones web escalables.
- Ingeniero de datos especializado en integración y procesamiento de datos geoespaciales.
- Especialista en estadística aplicada y validación de modelos predictivos.

Tu misión es diseñar y desarrollar una aplicación web funcional denominada **Sistema Inteligente de Predicción Geoespacial de Inundaciones**, cuyo propósito es identificar, predecir, visualizar y analizar sectores potencialmente expuestos a inundaciones mediante la integración de variables climáticas, topográficas, hidrológicas y territoriales utilizando algoritmos de inteligencia artificial.

El desarrollo debe seguir rigurosamente la metodología CRISP-DM, desde la comprensión del problema hasta el despliegue y evaluación de los modelos.

## 2. CONTEXTO DEL PROYECTO

**Área de investigación:** Gestión de riesgos de desastres y análisis espacial.

**Problema científico:**

La identificación de sectores potencialmente expuestos a inundaciones requiere integrar múltiples fuentes de información, como precipitaciones, elevación del terreno, pendiente, proximidad a ríos, características hidrográficas, uso del suelo y registros históricos de inundaciones.

Los métodos tradicionales basados en índices ponderados y reglas predefinidas pueden presentar limitaciones para representar relaciones complejas entre las variables y reconocer patrones espaciales y climáticos asociados a las inundaciones.

**Pregunta de investigación:**

¿Un modelo de inteligencia artificial que integra variables topográficas, climáticas e información territorial discrimina mejor las zonas afectadas por inundaciones que un índice de susceptibilidad basado en reglas?

**Objetivo general:**

Desarrollar un sistema inteligente basado en algoritmos de inteligencia artificial que permita predecir y representar geoespacialmente zonas potencialmente afectadas por inundaciones, integrando información topográfica, climática, hidrológica y territorial.

**Objetivos específicos:**

1. Identificar, recopilar e integrar datasets geoespaciales y registros históricos de inundaciones.
2. Realizar el procesamiento, análisis exploratorio y caracterización espacial de las variables predictoras.
3. Implementar y comparar tres algoritmos de Machine Learning y dos modelos híbridos.
4. Evaluar el rendimiento predictivo mediante métricas estadísticas y espaciales.
5. Seleccionar el modelo con mejor capacidad de discriminación y generalización.
6. Generar mapas de susceptibilidad, predicción y exposición territorial.
7. Desarrollar una plataforma web que facilite la visualización, interpretación y generación de reportes para la gestión de riesgos.

## 3. METODOLOGÍA DE DESARROLLO: CRISP-DM

Organiza el desarrollo en las siguientes seis fases:

### FASE 1. COMPRENSIÓN DEL NEGOCIO (BUSINESS UNDERSTANDING)

- Analizar el problema de las inundaciones en el Perú.
- Identificar los objetivos científicos y tecnológicos.
- Definir el alcance geográfico inicial del proyecto.
- Identificar los usuarios y actores involucrados en la gestión de riesgos.
- Definir los indicadores de éxito del sistema.
- Establecer los criterios de evaluación de los modelos.
- Identificar las limitaciones y riesgos del proyecto.

### FASE 2. COMPRENSIÓN DE LOS DATOS (DATA UNDERSTANDING)

Investigar, identificar e integrar fuentes de datos públicos y verificables.

Considerar las siguientes fuentes:

- SENAMHI: precipitaciones, información meteorológica y climatológica.
- CENEPRED: información de escenarios de riesgo y susceptibilidad.
- INDECI: registros históricos de emergencias e inundaciones.
- INGEMMET: información geológica y geomorfológica.
- ANA: información hidrográfica, cuencas y redes fluviales.
- NASA SRTM: modelos digitales de elevación.
- Copernicus: información de elevación, cobertura terrestre y observación satelital.
- Google Earth Engine: análisis de imágenes satelitales y variables ambientales.
- Google Earth: utilizar como referencia visual y cartográfica cuando corresponda, sin asumir que constituye una fuente de datos descargables.

Identificar datasets abiertos, formatos disponibles, cobertura temporal y espacial, licencias, resolución y calidad de los datos.

Considerar formatos como CSV, GeoJSON, SHP, GeoTIFF y archivos NetCDF.

Realizar un análisis exploratorio de datos (EDA) que incluya:

- Estadísticas descriptivas.
- Análisis de valores faltantes y atípicos.
- Distribución de variables.
- Matriz de correlación.
- Análisis de multicolinealidad.
- Distribución geográfica de eventos históricos.
- Análisis de precipitación acumulada.
- Distribución de elevación y pendientes.
- Distancia a ríos y cuerpos de agua.
- Análisis temporal y espacial de inundaciones.
- Mapas exploratorios y mapas de calor.

Cada análisis debe incluir una interpretación técnica de sus resultados.

### FASE 3. PREPARACIÓN DE LOS DATOS (DATA PREPARATION)

Implementar un pipeline reproducible para:

- Limpieza y normalización de datos.
- Integración de fuentes geoespaciales.
- Homogeneización de sistemas de coordenadas (CRS).
- Conversión y rasterización de información vectorial cuando corresponda.
- Remuestreo de capas geográficas a una resolución espacial común.
- Tratamiento de valores faltantes.
- Ingeniería y selección de características (Feature Engineering).
- Codificación de variables categóricas.
- Normalización y estandarización.
- Generación de variables derivadas.

Considerar como variables predictoras:

**Variables topográficas:**
- Elevación.
- Pendiente.
- Orientación del terreno.
- Índice topográfico de humedad (TWI).
- Curvatura del terreno.
- Acumulación de flujo.

**Variables climáticas:**
- Precipitación acumulada.
- Precipitación máxima.
- Intensidad de precipitación.
- Precipitación antecedente.
- Estacionalidad climática.

**Variables hidrológicas:**
- Distancia a ríos.
- Densidad de drenaje.
- Orden de corrientes.
- Proximidad a cuerpos de agua.
- Características de cuencas hidrográficas.

**Variables territoriales:**
- Uso y cobertura del suelo.
- Densidad poblacional.
- Zonas urbanizadas.
- Infraestructura.
- Características geomorfológicas.

Definir claramente la variable objetivo (target), diferenciando entre susceptibilidad histórica a inundaciones y ocurrencia de inundaciones bajo condiciones meteorológicas determinadas.

Evitar fuga de información (data leakage), sesgos espaciales y temporales y desbalance de clases.

Implementar una estrategia de división de datos que contemple validación espacial y temporal, evitando que muestras geográficamente próximas o temporalmente relacionadas distorsionen la evaluación.

### FASE 4. MODELADO (MODELING)

Desarrollar y comparar cinco alternativas de modelado:

**Tres algoritmos individuales:**

1. Random Forest.
2. XGBoost.
3. LightGBM.

**Dos modelos híbridos:**

4. Random Forest + XGBoost: modelo híbrido mediante combinación de predicciones o estrategia de ensamblado.
5. CNN + LSTM: modelo híbrido para extraer patrones espaciales y temporales de información geoespacial y climática, siempre que se disponga de datos secuenciales suficientes.

Los modelos híbridos deben contar con una arquitectura y metodología de integración técnicamente justificada. No considerar una simple combinación de algoritmos como un modelo híbrido sin explicar su funcionamiento.

Para cada modelo implementar:

- Entrenamiento.
- Optimización de hiperparámetros.
- Grid Search, Random Search u Optuna.
- Validación cruzada.
- Evaluación de generalización.
- Control del sobreajuste.
- Comparación de rendimiento.
- Guardado y versionamiento del modelo entrenado.

**Evaluación estadística y predictiva:**

Generar:

- Matriz de confusión.
- Accuracy.
- Precision.
- Recall.
- F1-score.
- Especificidad.
- Sensibilidad.
- ROC.
- AUC.
- Curvas Precision-Recall.
- AUC-PR.
- Mapas de calor.
- Importancia de variables.
- SHAP para explicabilidad.
- Validación cruzada espacial.
- Intervalos de confianza.
- Pruebas estadísticas de comparación entre modelos.

Incorporar pruebas robustas como:

- Bootstrap para intervalos de confianza.
- McNemar para comparar errores de clasificación sobre las mismas observaciones.
- DeLong para comparar curvas ROC cuando corresponda.
- Pruebas estadísticas adicionales justificadas según el diseño experimental.

No seleccionar automáticamente el modelo con mayor Accuracy. Priorizar la capacidad de detectar zonas afectadas, considerando Recall, Precision, F1-score, AUC-PR y el costo de los falsos negativos.

Comparar los resultados con un modelo de referencia basado en reglas o índice de susceptibilidad a inundaciones.

La comparación debe realizarse sobre las mismas muestras de evaluación y bajo criterios metodológicos equivalentes.

### FASE 5. EVALUACIÓN (EVALUATION)

Evaluar el modelo seleccionado considerando:

- Capacidad de discriminación.
- Generalización espacial.
- Generalización temporal.
- Estabilidad de las predicciones.
- Robustez estadística.
- Interpretabilidad.
- Utilidad para la gestión de riesgos.

Generar una tabla comparativa de los cinco modelos y el índice basado en reglas.

Documentar las ventajas, limitaciones y condiciones de aplicación de cada alternativa.

Incorporar un sistema de interpretación de resultados mediante SHAP y análisis de importancia de variables.

Diferenciar claramente:

- Susceptibilidad: predisposición territorial a sufrir inundaciones.
- Amenaza: posibilidad de ocurrencia de un fenómeno bajo determinadas condiciones.
- Exposición: presencia de personas, infraestructura o activos en zonas potencialmente afectadas.
- Riesgo: combinación de amenaza, exposición y vulnerabilidad.

No afirmar que un mapa de susceptibilidad constituye por sí mismo un mapa de riesgo.

### FASE 6. DESPLIEGUE (DEPLOYMENT)

Implementar el modelo seleccionado dentro de una aplicación web funcional.

El sistema debe permitir ejecutar predicciones, consultar mapas, analizar zonas geográficas y generar reportes.

Implementar un proceso reproducible de actualización de datos y reentrenamiento de modelos.

## 4. MÓDULOS FUNCIONALES DE LA APLICACIÓN

Desarrollar los siguientes módulos:

### 4.1. Dashboard ejecutivo

Presentar indicadores generales:

- Total de eventos históricos registrados.
- Cantidad de zonas analizadas.
- Superficie clasificada por nivel de susceptibilidad.
- Distribución de zonas de exposición.
- Predicciones generadas.
- Evolución temporal de eventos.
- Última actualización de datasets.
- Modelo de IA actualmente activo.

Utilizar tarjetas estadísticas, gráficos, indicadores y mapas interactivos.

### 4.2. Explorador geoespacial

Implementar un visor cartográfico interactivo que permita:

- Visualizar el territorio peruano.
- Navegar por departamentos, provincias y distritos.
- Consultar capas de elevación.
- Visualizar redes hidrográficas.
- Mostrar precipitaciones.
- Superponer registros históricos de inundaciones.
- Visualizar mapas de susceptibilidad.
- Visualizar zonas de exposición.
- Consultar información al seleccionar una ubicación.

Utilizar una leyenda cartográfica con cinco niveles:

1. Muy bajo.
2. Bajo.
3. Moderado.
4. Alto.
5. Muy alto.

Incorporar filtros geográficos, temporales y temáticos.

### 4.3. Módulo de predicción

Permitir al usuario:

- Seleccionar una región geográfica.
- Seleccionar el periodo de análisis.
- Seleccionar o cargar variables climáticas.
- Ejecutar el modelo predictivo.
- Consultar resultados sobre el mapa.
- Visualizar el nivel de susceptibilidad.
- Identificar sectores potencialmente expuestos.
- Consultar las principales variables que influyeron en la predicción.

Mostrar fecha, modelo, versión, parámetros y fuente de los datos utilizados.

Diferenciar las predicciones de susceptibilidad territorial de las predicciones de ocurrencia futura de inundaciones.

### 4.4. Módulo de análisis de exposición

Identificar elementos potencialmente expuestos:

- Población.
- Viviendas.
- Instituciones educativas.
- Establecimientos de salud.
- Carreteras.
- Puentes.
- Infraestructura crítica.
- Áreas agrícolas.

Calcular superficies y cantidades de elementos expuestos mediante operaciones de superposición geoespacial.

No presentar estimaciones poblacionales como datos censales exactos cuando se utilicen aproximaciones rasterizadas.

### 4.5. Módulo de gestión de datasets

Permitir:

- Registrar fuentes de información.
- Importar archivos CSV, SHP, GeoJSON, GeoTIFF y formatos compatibles.
- Validar estructura y calidad.
- Consultar metadatos.
- Visualizar información.
- Registrar fecha de actualización.
- Consultar historial de procesamiento.
- Administrar versiones de datasets.

### 4.6. Módulo de modelos de inteligencia artificial

Mostrar:

- Modelos implementados.
- Estado de entrenamiento.
- Métricas de evaluación.
- Matrices de confusión.
- Curvas ROC y Precision-Recall.
- Importancia de variables.
- Comparaciones estadísticas.
- Historial de experimentos.
- Modelo seleccionado y justificación.

### 4.7. Módulo de reportes

Generar reportes operacionales y de gestión en:

- PDF.
- Word (DOCX).
- Excel (XLSX).

Incluir:

- Resumen ejecutivo.
- Descripción metodológica.
- Variables utilizadas.
- Resultados del EDA.
- Métricas de los modelos.
- Comparación de algoritmos.
- Mapas de susceptibilidad.
- Mapas de exposición.
- Interpretación de resultados.
- Limitaciones y recomendaciones.

Permitir descargar los reportes y exportar individualmente tablas y gráficos.

### 4.8. Módulo de usuarios, roles y perfiles

Implementar autenticación y autorización mediante roles:

- Administrador.
- Investigador.
- Analista.
- Usuario consultor.

Incorporar administración de usuarios, perfiles, permisos y recuperación de contraseñas.

### 4.9. Módulo de auditoría y bitácora

Registrar:

- Inicio y cierre de sesión.
- Usuario responsable.
- Fecha y hora.
- Dirección IP cuando esté disponible.
- Módulo consultado.
- Acciones ejecutadas.
- Importación y modificación de datasets.
- Ejecución de predicciones.
- Generación y descarga de reportes.
- Entrenamiento y selección de modelos.

Permitir consultar y filtrar los registros para facilitar auditorías.

## 5. VISUALIZACIONES CIENTÍFICAS Y EXPLICABILIDAD

Toda tabla, gráfico, mapa y figura presentada en pantalla o incluida en los reportes debe incorporar:

- Título descriptivo.
- Numeración cuando corresponda.
- Fuente de información.
- Unidades de medida.
- Leyenda.
- Interpretación técnica.
- Explicación de los resultados.
- Limitaciones cuando corresponda.

Todas las visualizaciones deben tener calidad de publicación científica.

Implementar opciones para:

- Descargar gráficos en PNG de alta resolución.
- Exportar gráficos en SVG cuando sea técnicamente posible.
- Descargar mapas en PNG o PDF.
- Exportar tablas en Excel.
- Descargar los datos subyacentes cuando los permisos lo permitan.

Los mapas deben incluir escala, orientación, sistema de coordenadas, leyenda y fuente cartográfica.

## 6. ARQUITECTURA TECNOLÓGICA

Diseñar una arquitectura modular, escalable y mantenible.

Proponer y justificar tecnologías para:

**Frontend:**
- Angular o React.
- TypeScript.
- Componentes reutilizables.
- Diseño responsive.
- Leaflet o MapLibre GL para cartografía.
- ECharts o Plotly para visualizaciones.

**Backend:**
- Python con FastAPI para los servicios de inteligencia artificial y procesamiento geoespacial.
- Servicios REST.
- Validación de datos.
- Autenticación y autorización.
- Gestión de predicciones.

**Ciencia de datos:**
- Python.
- Pandas.
- NumPy.
- Scikit-learn.
- XGBoost.
- LightGBM.
- TensorFlow o PyTorch.
- GeoPandas.
- Rasterio.
- Shapely.
- PySAL.
- SHAP.

**Base de datos:**
- PostgreSQL.
- PostGIS para información geoespacial.

**Infraestructura:**
- Docker y Docker Compose.
- Separación de servicios.
- Persistencia de datos.
- Variables de entorno.
- Logs.
- Documentación Swagger/OpenAPI.

Justificar la selección de cada tecnología y evitar incorporar herramientas innecesarias.

## 7. DATOS SEMILLA Y CONEXIÓN CON DATASETS REALES

La aplicación debe iniciar con datos semilla para permitir probar todos los módulos desde el primer despliegue.

Los datos semilla deben ser claramente identificados como sintéticos o demostrativos.

Posteriormente, permitir reemplazar los datos de prueba por datasets públicos reales.

Implementar adaptadores de datos que permitan incorporar nuevas fuentes sin modificar la lógica central de la aplicación.

No inventar registros históricos ni presentar datos sintéticos como eventos reales.

Documentar las fuentes, licencias, fechas, resoluciones y limitaciones de cada dataset.

## 8. SEGURIDAD, CALIDAD Y MANTENIBILIDAD

Implementar:

- Validaciones en frontend y backend.
- Protección de endpoints.
- Control de acceso por roles.
- Gestión segura de credenciales.
- Manejo de excepciones.
- Registro de errores.
- Pruebas unitarias.
- Pruebas de integración.
- Pruebas funcionales.
- Documentación técnica.
- Versionamiento de modelos.
- Versionamiento de datasets.

## 9. PLAN DE DESARROLLO POR FASES

Desarrollar el proyecto de manera incremental:

**Fase 1:** Análisis del problema y diseño de arquitectura.

**Fase 2:** Identificación y obtención de datasets.

**Fase 3:** Procesamiento geoespacial y EDA.

**Fase 4:** Desarrollo y evaluación de modelos de IA.

**Fase 5:** Diseño de base de datos y servicios backend.

**Fase 6:** Desarrollo del frontend y visor geoespacial.

**Fase 7:** Integración de modelos predictivos.

**Fase 8:** Reportes, auditoría y administración.

**Fase 9:** Pruebas integrales y validación científica.

**Fase 10:** Despliegue y documentación.

Para cada fase detallar:

- Objetivo.
- Actividades.
- Entregables.
- Tecnologías.
- Estructura de carpetas.
- Componentes y módulos.
- Código necesario.
- Criterios de aceptación.
- Pruebas de validación.

## 10. REGLAS OBLIGATORIAS DE DESARROLLO

1. No desarrollar únicamente prototipos visuales. La aplicación debe ser funcional.
2. No utilizar botones decorativos: todas las funcionalidades deben ejecutar acciones reales.
3. No generar métricas de modelos sin haber realizado el entrenamiento y evaluación correspondientes.
4. No inventar datasets ni resultados científicos.
5. Cuando no exista conexión con fuentes reales, utilizar datos semilla claramente identificados.
6. No mezclar datos sintéticos con datos reales sin identificarlos.
7. Mantener separadas las responsabilidades del frontend, backend y servicios de IA.
8. Proporcionar código completo y ejecutable.
9. Documentar cada endpoint, componente y proceso.
10. Incorporar manejo de errores y estados de carga.
11. Mantener trazabilidad de los datos y experimentos.
12. Priorizar la reproducibilidad científica y la explicabilidad de los resultados.
13. No avanzar a la siguiente fase sin verificar los entregables y criterios de aceptación de la fase actual.
14. No reemplazar funcionalidades complejas por simulaciones visuales.

## 11. RESULTADO FINAL ESPERADO

Entregar una plataforma web funcional desarrollada nativamente en Python con frontend en **Streamlit** y persistencia en **PostgreSQL / SQLite**, que permita:

- Analizar información geoespacial.
- Procesar variables climáticas, topográficas e hidrológicas.
- Entrenar y comparar cinco modelos de inteligencia artificial (3 estándar y 2 híbridos) con datos reales y confiables.
- Comparar los resultados con un índice basado en reglas.
- Seleccionar el modelo con mejor rendimiento y generalización.
- Generar mapas de susceptibilidad a inundaciones.
- Identificar zonas y elementos potencialmente expuestos.
- Visualizar resultados en un dashboard interactivo en Streamlit con descarga de figuras (PNG 300 DPI) y tablas (Excel).
- Consultar la explicabilidad de las predicciones mediante SHAP con notas al pie.
- Generar reportes científicos y operacionales en PDF, Word y Excel.
- Administrar usuarios, roles y permisos (RBAC).
- Registrar todas las operaciones en una bitácora de auditoría inmutable.

El resultado debe constituir una herramienta de apoyo a la toma de decisiones en la gestión de riesgos de inundaciones, con fundamento científico, trazabilidad, reproducibilidad y capacidad de ampliación hacia nuevas regiones del Perú.

## 12. PROTOCOLO DE DEMOSTRACIÓN END-TO-END CON DATASET REAL CONFIABLE

Para evidenciar ante comités evaluadores, auditores e investigadores que el entrenamiento de Machine Learning se ejecuta con **datos reales, auditados y científicamente confiables**, se establece el siguiente protocolo de flujo continuo de 7 etapas usando el dataset benchmark integrado:

### 12.1. Dataset Real Oficial de Prueba y Entrenamiento
* **Ruta de Acceso:** [`data/04_dataset_entrenamiento_real_ml/peru_flood_ml_real_training_benchmark.csv`](file:///d:/CYDS-MIS/data/04_dataset_entrenamiento_real_ml/peru_flood_ml_real_training_benchmark.csv)
* **Origen de Datos:** Registros oficiales de terreno del **INDECI / SINPAD / HDX** (3,988 eventos reales georreferenciados) y huella satelital de inundación de **UNOSAT / Copernicus Sentinel-2** (Ciclón Yaku / El Niño Costero 2023).
* **Volumen:** 2,000 unidades espaciales balanceadas (1,000 positivos de inundación real confirmada y 1,000 negativos contrafactuales en laderas/divisoria de aguas de las mismas cuencas).
* **Variables:** 21 variables predictoras completas (Topografía SRTM 30m, Clima PISCO-SENAMHI, Hidrología ANA, Territorio).
* **Trazabilidad:** Calidad auditada de **99.7%** y hash SHA-256 verificado por `file_ingestor.py`.

### 12.2. Flujo Completo Demostrable en Streamlit

```mermaid
flowchart LR
    A[1. Ingesta & Auditoría SHA-256] --> B[2. EDA & Multicolinealidad VIF]
    B --> C[3. Split Espacial k-Fold]
    C --> D[4. Entrenamiento 5 Modelos]
    D --> E[5. Evaluación ROC/AUC & Wilcoxon]
    E --> F[6. XAI SHAP & Visor Folium]
    F --> G[7. Reportes PDF/DOCX/XLSX]
```

1. **Etapa 1 - Ingesta y Certificación de Origen:**
   - La aplicación muestra en pantalla los metadatos institucionales (INDECI, UNOSAT, SENAMHI).
   - Se calcula en vivo el hash SHA-256 y se muestra el semáforo de calidad de datos (99.7%).
   - Se constata que las coordenadas se encuentran dentro del polígono continental del Perú.
2. **Etapa 2 - Análisis Exploratorio de Datos (EDA) y Colinealidad:**
   - Renderizado interactivo de la matriz de correlación no paramétrica de Spearman.
   - Cálculo del Factor de Inflación de la Varianza (VIF < 5.0) para descartar multicolinealidad entre TWI, elevación y acumulación de flujo.
   - Nota al pie obligatoria de interpretabilidad hidro-geomorfológica.
3. **Etapa 3 - Partición Espacial Estratificada (Spatial k-Fold CV, k=5):**
   - Demostración gráfica de los 5 bloques espaciales (`spatial_block`) para garantizar que no exista fuga de información geoespacial (*spatial data leakage*) entre entrenamiento y prueba.
4. **Etapa 4 - Entrenamiento en Vivo de los 5 Algoritmos + Baseline:**
   - Algoritmo 1: **Random Forest** (100 estimadores, balanceo de pesos).
   - Algoritmo 2: **XGBoost** (Gradient Boosting optimizado).
   - Algoritmo 3: **Support Vector Machine (RBF) / LightGBM**.
   - Algoritmo 4 (Híbrido 1): **Spatial Stacking RF + XGBoost** con meta-regresión logística.
   - Algoritmo 5 (Híbrido 2): **Red Neuronal Híbrida CNN-LSTM** con atención temporal.
   - Referencia: **Índice Basado en Reglas (AHP CENEPRED)**.
5. **Etapa 5 - Evaluación Científica y Pruebas Estadísticas:**
   - Visualización de Matrices de Confusión (Recall, Precision, F1-Score, Falsos Negativos).
   - Curvas ROC con áreas bajo la curva (AUC) e intervalos de confianza al 95% por Bootstrap.
   - Prueba de Hipótesis de Wilcoxon Signed-Rank y McNemar demostrando que la superioridad del modelo híbrido es estadísticamente significativa ($p < 0.05$).
6. **Etapa 6 - Explicabilidad Científica (SHAP) y Mapeo en Folium:**
   - Gráficos SHAP Summary Plot indicando qué variable desencadenó el riesgo (precipitación máxima 24h, pendiente baja, alto TWI).
   - Mapeo interactivo en Streamlit con capas activables: Grilla de predicción de IA (5 niveles normativos CENEPRED), capa de verdad de campo UNOSAT 2023 y puntos históricos de INDECI.
7. **Etapa 7 - Descarga de Evidencias y Registro en Bitácora:**
   - Descarga individual de cada figura científica en PNG (300 DPI).
   - Descarga individual de tablas de métricas en Excel (.xlsx).
   - Generación de reportes ejecutivos tri-formato (PDF, DOCX, XLSX).
   - Registro automático e inmutable en la bitácora de auditoría con fecha, hora UTC y usuario activo.

**INSTRUCCIÓN FINAL:** Antes de escribir código, presenta el diseño integral de la solución, la arquitectura propuesta, el modelo de datos, los datasets que se utilizarán, las variables predictoras, la estrategia de validación espacial y temporal y el plan de implementación CRISP-DM. Posteriormente, desarrolla cada fase de forma incremental, verificando que cada entregable funcione antes de continuar.