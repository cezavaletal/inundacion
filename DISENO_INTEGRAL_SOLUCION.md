# DISEÑO INTEGRAL DE LA SOLUCIÓN: SISTEMA INTELIGENTE DE PREDICCIÓN GEOESPACIAL DE INUNDACIONES Y ZONAS DE EXPOSICIÓN MEDIANTE INTELIGENCIA ARTIFICIAL (SIPGI-IA)

**Proyecto:** Plataforma Inteligente de Predicción Geoespacial de Inundaciones y Zonas de Exposición mediante Inteligencia Artificial  
**Metodología Rectora:** CRISP-DM (*Cross-Industry Standard Process for Data Mining*) adaptado a Ciencia de Datos Geoespaciales y Gestión del Riesgo de Desastres  
**Ámbito Territorial:** República del Perú (Arquitectura Nacional Multicuenca con Cuencas Piloto de Alta Resolución)  
**Estándares Técnicos:** CENEPRED (Manual para la Evaluación de Riesgos originados por Fenómenos Naturales), UNDRR, OGC (*Open Geospatial Consortium*), ISO 19115 (Metadatos Geográficos)

---

## ÍNDICE GENERAL

1. [Fase 1 CRISP-DM: Comprensión del Negocio y del Problema Científico](#1-fase-1-crisp-dm-comprensión-del-negocio-y-del-problema-científico)
2. [Diferenciación Conceptual Rigurosa: Susceptibilidad, Amenaza, Exposición y Riesgo](#2-diferenciación-conceptual-rigurosa-susceptibilidad-amenaza-exposición-y-riesgo)
3. [Arquitectura Tecnológica Integral y Justificación de Herramientas](#3-arquitectura-tecnológica-integral-y-justificación-de-herramientas)
4. [Modelo de Datos Relacional y Geoespacial (PostgreSQL + PostGIS)](#4-modelo-de-datos-relacional-y-geoespacial-postgresql--postgis)
5. [Fase 2 CRISP-DM: Catálogo de Datasets, Fuentes Oficiales y Arquitectura de Adaptadores](#5-fase-2-crisp-dm-catálogo-de-datasets-fuentes-oficiales-y-arquitectura-de-adaptadores)
6. [Fase 3 CRISP-DM: Ingeniería de Características, Variables Predictoras y Variable Objetivo](#6-fase-3-crisp-dm-ingeniería-de-características-variables-predictoras-y-variable-objetivo)
7. [Estrategia de Validación Espacial y Temporal (Prevención de Data Leakage)](#7-estrategia-de-validación-espacial-y-temporal-prevención-de-data-leakage)
8. [Fase 4 y 5 CRISP-DM: Diseño Matemático de los 5 Modelos de IA, Línea Base y Evaluación Estadística](#8-fase-4-y-5-crisp-dm-diseño-matemático-de-los-5-modelos-de-ia-línea-base-y-evaluación-estadística)
9. [Diseño de los 9 Módulos Funcionales y Estándares de Visualización Científica](#9-diseño-de-los-9-módulos-funcionales-y-estándares-de-visualización-científica)
10. [Plan de Desarrollo Incremental en 10 Fases (Especificación Completa)](#10-plan-de-desarrollo-incremental-en-10-fases-especificación-completa)

---

## 1. FASE 1 CRISP-DM: COMPRENSIÓN DEL NEGOCIO Y DEL PROBLEMA CIENTÍFICO

### 1.1. Análisis del Problema de las Inundaciones en el Perú
El Perú es uno de los países con mayor exposición a peligros hidrometeorológicos en América del Sur debido a la compleja interacción entre:
1. **Factor Orográfico:** La Cordillera de los Andes divide el territorio en tres grandes vertientes hidrográficas (Pacífico con 62 unidades hidrográficas de respuesta torrencial rápida, Atlántico/Amazónica con 84 unidades de llanuras meándricas extensas, y Titicaca con 13 unidades endorreicas).
2. **Factor Oceánico-Atmosférico:** La recurrencia del **Fenómeno El Niño (FEN)** y **El Niño Costero** (calentamiento anómalo de la temperatura superficial del mar en la región Niño 1+2), el fortalecimiento del Anticiclón del Atlántico Sur y sistemas depresionarios atípicos (como el Ciclón Yaku de marzo de 2023) generan anomalías de precipitación que superan en más de $400\%$ los promedios históricos en cortos periodos.
3. **Factor Antrópico y Territorial:** El crecimiento urbano no planificado sobre llanuras aluviales, terrazas bajas inundables y fajas marginales de ríos y quebradas incrementa severamente la cantidad de población, viviendas e infraestructura crítica expuesta.

Los enfoques tradicionales empleados en el sector público suelen apoyarse en **índices ponderados basados en reglas fijas** (como el Proceso Analítico Jerárquico - AHP). Si bien son valiosos cuando no existen datos históricos, presentan tres limitaciones científicas fundamentales:
- **Subjetividad en la asignación de pesos:** Dependen del juicio de expertos para construir matrices de comparación por pares.
- **Linealidad y umbrales rígidos:** Asumen aditividad lineal entre factores y no capturan interacciones no lineales de orden superior (por ejemplo, el efecto conjunto de alta humedad antecedente $\text{API}_{15}$ en una terraza baja con cobertura impermeable frente a la misma lluvia en ladera permeable).
- **Falta de adaptabilidad espaciotemporal:** No ajustan dinámicamente sus parámetros ante nuevas series hidrometeorológicas ni cuantifican la incertidumbre probabilística calibrada por celda.

### 1.2. Pregunta de Investigación e Hipótesis Científica
- **Pregunta de investigación:** *¿Un modelo de inteligencia artificial que integra variables topográficas, climáticas e información territorial discrimina mejor las zonas afectadas por inundaciones que un índice de susceptibilidad basado en reglas?*
- **Hipótesis Nula ($H_0$):** No existe diferencia estadísticamente significativa en la capacidad de discriminación espacial y espaciotemporal ($\text{AUC-ROC}$, $\text{AUC-PR}$ y tasa de aciertos en prueba pareada de McNemar) entre los modelos de Inteligencia Artificial y el índice multicriterio basado en reglas ($\alpha = 0.05$).
- **Hipótesis Alternativa ($H_1$):** Al menos uno de los modelos de Inteligencia Artificial (algoritmos individuales de ensamble o arquitecturas híbridas `RF+XGBoost` / `CNN+LSTM`) supera de forma estadísticamente significativa ($p < 0.05$ en las pruebas de DeLong y McNemar) al índice basado en reglas en la detección de zonas afectadas por inundaciones bajo validación espacial y temporal estricta.

### 1.3. Alcance Geográfico Inicial y Escalabilidad Nacional
El sistema se diseña con cobertura cartográfica nacional (24 departamentos + Provincia Constitucional del Callao, 196 provincias y 1,891 distritos identificados por código `UBIGEO`) y una **grilla geoespacial multicuenca** enfocada inicialmente en diez ámbitos hidrográficos representativos de las tres regiones naturales del Perú:

| Código | Cuenca / Ámbito Hidrográfico | Departamento(s) | Vertiente | Tipología Predominante de Inundación |
| :--- | :--- | :--- | :--- | :--- |
| `UH-PIURA` | Cuenca del Río Piura | Piura | Pacífico | Desborde fluvial en llanura aluvial baja y anegamiento pluvial extremo (FEN). |
| `UH-RIMAC` | Cuenca del Río Rímac y Lurín | Lima / Callao | Pacífico | Crecidas rápidas, desborde en conos de deyección y activación de quebradas. |
| `UH-HUALLAGA` | Cuenca del Río Huallaga | Huánuco / San Martín | Amazónica | Inundación fluvial estacional en terrazas bajas y valles longitudinales. |
| `UH-TUMBES` | Cuenca del Río Tumbes | Tumbes | Pacífico | Desborde de llanura deltaica y esteros con influencia mareal/pluvial. |
| `UH-CHANCAY` | Cuenca Chancay-Lambayeque / La Leche | Lambayeque | Pacífico | Desborde en planicies costeras agrícolas y centros poblados bajos. |
| `UH-MOCHE` | Cuenca del Río Moche / Chicama | La Libertad | Pacífico | Desborde fluvial y flujos asociados a quebradas costeras. |
| `UH-CHILI` | Cuenca Quilca-Chili | Arequipa | Pacífico | Torrenteras urbanas e inundación pluvial focalizada. |
| `UH-RAMIS` | Cuenca del Río Ramis / Coata | Puno | Titicaca | Inundación de llanura lacustre de muy baja pendiente por ascenso de nivel. |
| `UH-VILCANOTA` | Cuenca del Río Vilcanota-Urubamba | Cusco | Amazónica | Crecidas fluviales en fondos de valle interandino estrecho. |
| `UH-AMAZONAS` | Bajo Marañón / Ucayali - Amazonas | Loreto / Ucayali | Amazónica | Inundación estacional de restingas y tahuampas en llanura meándrica. |

### 1.4. Actores y Usuarios del Sistema (Roles RBAC)
1. **Administrador del Sistema:** Gestiona usuarios, roles, permisos, configuración global, respaldos y auditoría de seguridad.
2. **Investigador Científico (Data Scientist / Hidrólogo):** Diseña experimentos, entrena y optimiza los 5 modelos de IA, ejecuta pruebas estadísticas (McNemar, DeLong, Bootstrap), analiza valores SHAP y selecciona el modelo activo en producción.
3. **Analista de Gestión del Riesgo (Especialista SIG / CENEPRED / INDECI / GORE):** Administra y valida datasets geoespaciales, ejecuta predicciones por escenario climático, realiza análisis de exposición de población e infraestructura y genera reportes operacionales.
4. **Usuario Consultor (Tomador de Decisiones / Autoridad Local):** Visualiza el dashboard ejecutivo, explora mapas de susceptibilidad y exposición y descarga reportes oficiales aprobados.

### 1.5. Indicadores de Éxito del Sistema
- **Indicadores Científicos:**
  - **Sensibilidad (Recall) en clase positiva (Inundación):** $\ge 0.85$ (priorizando la reducción de Falsos Negativos en zonas habitadas).
  - **AUC-ROC y AUC-PR:** Ganancia estadísticamente significativa ($\Delta \text{AUC} > 0$, $p < 0.05$) respecto al modelo de referencia basado en reglas en bloques espaciales independientes.
  - **Estabilidad Espacial:** Coeficiente de variación del $\text{F1-Score}$ entre bloques geográficos $\le 10\%$.
- **Indicadores Tecnológicos y Operacionales:**
  - **Tiempo de Inferencia:** $< 3\text{ segundos}$ para predicción y cálculo de SHAP en una cuenca seleccionada.
  - **Trazabilidad:** $100\%$ de las operaciones críticas registradas en bitácora de auditoría inmutable con usuario, rol, IP, fecha/hora y metadatos del recurso.
  - **Reproducibilidad:** Semillas pseudoaleatorias fijadas (`SEED = 42`), versionamiento de datasets y artefactos de modelos con hash SHA-256.

### 1.6. Limitaciones y Riesgos del Proyecto
1. **Resolución Espacial Heterogénea:** Los productos satelitales de precipitación (como PISCO de SENAMHI a $\sim 5\text{–}10\text{ km}$) tienen menor resolución espacial que los modelos digitales de elevación (SRTM/Copernicus a $30\text{ m}$), lo que requiere remuestreo e interpolación documentada.
2. **Subregistro en Eventos Históricos:** Los inventarios de emergencias (SINPAD-INDECI) tienden a reportar con mayor frecuencia inundaciones en zonas pobladas que en áreas despobladas, generando posibles sesgos espaciales de reporte (*reporting bias*) que deben mitigarse mediante muestreo espacial estratificado.
3. **Aproximación de Exposición Poblacional:** Las estimaciones basadas en densidad poblacional rasterizada constituyen aproximaciones espaciales y **no reemplazan un empadronamiento censal predio por predio**.
4. **Obras Hidráulicas Locales No Cartografiadas:** Defensas ribereñas temporales, muros de contención o colmatación reciente de drenajes urbanos a escala submétrica pueden alterar localmente el comportamiento del flujo respecto al DEM base.

---

## 2. DIFERENCIACIÓN CONCEPTUAL RIGUROSA: SUSCEPTIBILIDAD, AMENAZA, EXPOSICIÓN Y RIESGO

En estricto cumplimiento de la Fase 5 del plan y los lineamientos del CENEPRED y la UNDRR, la plataforma separa matemática, semántica y visualmente cuatro conceptos fundamentales:

```mermaid
flowchart LR
    subgraph Condicionantes["Factores Condicionantes (Terreno)"]
        T["Topografía + Hidrología + Geomorfología + Cobertura"]
    end
    subgraph Desencadenantes["Factor Desencadenante (Clima)"]
        C["Precipitación Acumulada + Máxima 24h + Intensidad + API"]
    end
    subgraph Elementos["Activos en el Territorio"]
        E["Población + Viviendas + Salud + Educación + Vías + Agro"]
    end
    subgraph Fragilidad["Vulnerabilidad (Fuera de alcance de susceptibilidad)"]
        V["Fragilidad Física + Resiliencia Social/Económica"]
    end

    T -->|"Predisposición intrínseca"| SUSC["1. SUSCEPTIBILIDAD TERRITORIAL\nP_susc(s)"]
    SUSC -->|"Conjunción con evento en ventana t"| AMEN["2. AMENAZA / PELIGRO DE OCURRENCIA\nP_evento(s, t)"]
    C --> AMEN
    AMEN -->|"Intersección espacial (ST_Intersects)"| EXPO["3. EXPOSICIÓN TERRITORIAL\nElementos ubicados en zonas Altas/Muy Altas"]
    E --> EXPO
    EXPO -.->|"Requiere inventario de fragilidad"| RIESGO["4. RIESGO DE DESASTRES\nR = f(Amenaza, Exposición, Vulnerabilidad)"]
    V -.-> RIESGO
```

1. **Susceptibilidad ($S(s)$):** Mide la propensión espacial intrínseca de una unidad territorial $s$ a inundarse debido a su configuración morfométrica, hidrográfica y de cobertura del suelo. Responde a la pregunta: *¿Dónde es propenso a acumularse o desbordarse el agua?*
2. **Amenaza o Peligro de Ocurrencia ($H(s, t)$):** Mide la probabilidad de que el fenómeno ocurra en la ubicación $s$ durante un periodo específico $t$ bajo condiciones meteorológicas determinadas (lluvia extrema, anomalía estacional, saturación antecedente). Responde a la pregunta: *¿Cuál es la probabilidad de inundación bajo este escenario o pronóstico de lluvias?*
3. **Exposición ($E(s)$):** Cuantifica las personas, viviendas, instituciones educativas, establecimientos de salud, carreteras, puentes, infraestructura crítica y superficie agrícola situados dentro de las zonas clasificadas con susceptibilidad o amenaza de inundación. Responde a la pregunta: *¿Qué y cuántos elementos están ubicados en el área potencialmente afectada?*
4. **Riesgo ($R(s, t)$):** Es la combinación de la amenaza, la exposición y la **vulnerabilidad** (fragilidad estructural de las edificaciones, capacidad de respuesta y resiliencia socioeconómica). **Regla explícita del sistema:** La plataforma incluye notas metodológicas automáticas en todos los mapas y reportes aclarando que un mapa de susceptibilidad o de exposición constituye un insumo esencial para la gestión prospectiva y correctiva, pero no reemplaza una evaluación de riesgo definitiva sin el estudio de vulnerabilidad local.

---

## 3. ARQUITECTURA TECNOLÓGICA INTEGRAL Y JUSTIFICACIÓN DE HERRAMIENTAS

### 3.1. Vista Arquitectónica en Capas

```mermaid
flowchart TB
    subgraph Frontend["1. CAPA DE PRESENTACIÓN (Frontend SPA - Puerto 5173 / 80)"]
        direction TB
        F_Core["React 18 + TypeScript 5 + Vite + TailwindCSS"]
        F_Map["Motor Cartográfico: MapLibre GL JS (Capas Vectoriales, Grillas, Controles SIG)"]
        F_Charts["Motor de Gráficos Científicos: Apache ECharts (ROC, PR, SHAP, Matrices, Export SVG/PNG)"]
        F_Modules["9 Módulos Funcionales + Gestor de Estado y RBAC"]
    end

    subgraph Backend["2. CAPA DE APLICACIÓN Y SERVICIOS REST (FastAPI - Puerto 8000)"]
        direction TB
        B_API["Routers RESTful + Documentación OpenAPI 3.1 / Swagger"]
        B_Sec["Seguridad JWT (OAuth2PasswordBearer) + RBAC (4 Roles) + Bcrypt"]
        B_Audit["Middleware e Interceptor de Auditoría y Bitácora"]
        B_Adapters["Adaptadores de Datos (Seed Synthetic Generator + Ingestores CSV/GeoJSON/SHP/GeoTIFF/NetCDF)"]
        B_Rep["Generador de Reportes Científicos (ReportLab PDF + python-docx DOCX + openpyxl XLSX)"]
    end

    subgraph ScienceEngine["3. MOTOR DE CIENCIA DE DATOS GEOESPACIAL E IA (Python 3.11+)"]
        direction TB
        S_Geo["Geoprocesamiento: GeoPandas + Shapely + Rasterio + PyProj + PySAL (Moran's I)"]
        S_EDA["Módulo EDA: Pandas + NumPy + SciPy + Statsmodels (VIF, Correlaciones, Distribuciones)"]
        S_CV["Validación: Spatial Block CV + Buffer Espacial + Out-of-Time Split"]
        S_Models["Modelos: Baseline AHP | Random Forest | XGBoost | LightGBM | Híbrido RF+XGB | Híbrido CNN+LSTM (PyTorch)"]
        S_Stats["Inferencia Estadística: Bootstrap (B=1000) + Test de McNemar + Test de DeLong + Explicabilidad SHAP"]
    end

    subgraph Persistence["4. CAPA DE DATOS Y PERSISTENCIA (Puerto 5432)"]
        direction TB
        DB_PG[("PostgreSQL 16 + PostGIS 3.4\n(Con adaptador SQLAlchemy multi-motor para ejecución local directa)")]
        FS_Models[("Almacén Versionado de Modelos y Experimentos\n(/backend/artifacts/models)")]
        FS_Data[("Repositorio Versionado de Datasets y Capas\n(/backend/artifacts/datasets)")]
    end

    Frontend <-->|"HTTPS / JSON / GeoJSON / Binary Blobs"| Backend
    Backend <--> ScienceEngine
    Backend <--> Persistence
    ScienceEngine <--> Persistence
```

### 3.2. Justificación Técnica de Cada Tecnología Seleccionada

1. **Frontend — React 18 + TypeScript + TailwindCSS:**
   - **Por qué se elige:** Permite construir interfaces modulares basadas en componentes reutilizables (tarjetas científicas, contenedores de figuras con metadatos obligatorios, tablas exportables) con tipado estático riguroso en TypeScript para evitar errores en estructuras complejas como colecciones `FeatureCollection` GeoJSON y resultados de pruebas estadísticas.
2. **Cartografía Web — MapLibre GL JS:**
   - **Por qué se elige:** A diferencia de librerías basadas exclusivamente en nodos SVG/DOM tradicionales, MapLibre GL utiliza aceleración por hardware mediante WebGL, permitiendo renderizar simultáneamente miles de polígonos de grilla de susceptibilidad, redes fluviales jerarquizadas por orden de Strahler, puntos de eventos históricos e infraestructura expuesta manteniendo 60 FPS y permitiendo exportación de lienzo (*canvas*) a PNG/PDF con leyenda, norte, escala y sistema de coordenadas.
3. **Visualizaciones Científicas — Apache ECharts:**
   - **Por qué se elige:** Ofrece renderizado dual (`canvas` y `svg`), lo que habilita cumplir de manera nativa el requerimiento de la Sección 5: **descargar gráficos en PNG de alta resolución (escala $\ge 3\times$) y exportar en formato vectorial SVG** para inclusión directa en artículos científicos o informes técnicos.
4. **Backend — Python 3.11+ con FastAPI:**
   - **Por qué se elige:** El ecosistema líder de inteligencia artificial y análisis geoespacial reside en Python. FastAPI provee validación automática de esquemas mediante Pydantic v2, alto rendimiento asíncrono, inyección de dependencias limpia para el control de acceso por roles (RBAC) y generación automática de especificación OpenAPI/Swagger.
5. **Ciencia de Datos y Geoprocesamiento — Scikit-learn, XGBoost, LightGBM, PyTorch, Optuna, SHAP, GeoPandas, Rasterio, Shapely, PySAL:**
   - **Por qué se elige:** Constituyen las bibliotecas científicas de referencia internacional revisadas por pares. `PyTorch` se selecciona para el modelo híbrido **CNN + LSTM** por su flexibilidad al definir arquitecturas multimodales de múltiples entradas (tensores espaciales 2D + secuencias temporales 1D). `SHAP` garantiza explicabilidad local aditiva ($\phi_j$) basada en teoría de juegos cooperativos de Shapley. `PySAL` permite calcular rigurosamente la autocorrelación espacial (Índice $I$ de Moran).
6. **Base de Datos — PostgreSQL 16 + PostGIS 3.4 (con Capa de Abstracción Resiliente):**
   - **Por qué se elige:** PostGIS provee tipos nativos `GEOMETRY`/`GEOGRAPHY`, índices espaciales R-Tree sobre GiST y funciones topológicas estándar OGC. Adicionalmente, la capa de persistencia en SQLAlchemy se diseña para soportar tanto el clúster PostGIS en Docker como un motor local autocontenido, garantizando que el sistema pueda ejecutarse y probarse de inmediato en cualquier entorno de desarrollo o producción.
7. **Infraestructura — Docker y Docker Compose:**
   - **Por qué se elige:** Asegura el aislamiento de dependencias del sistema operativo (especialmente librerías C/C++ como GDAL, GEOS y PROJ), persistencia mediante volúmenes nombrados, configuración por variables de entorno (`.env`) y despliegue reproducible en un solo comando.

---

## 4. MODELO DE DATOS RELACIONAL Y GEOESPACIAL (POSTGRESQL + POSTGIS)

### 4.1. Descripción de Entidades Principales

El esquema de base de datos se organiza en **5 dominios lógicos**:

#### A. Dominio de Seguridad, Usuarios, Roles y Perfiles (`auth`)
- `roles`: Catálogo de los 4 roles oficiales (`ADMIN`, `RESEARCHER`, `ANALYST`, `CONSULTANT`) con matriz de permisos granulares en formato JSONB (`can_train_models`, `can_upload_datasets`, `can_run_predictions`, `can_export_reports`, `can_manage_users`, `can_view_audit`).
- `users`: Registro de usuarios con `id` (UUID), `username`, `email`, `full_name`, `institution`, `password_hash` (bcrypt), `role_id`, `is_active`, `reset_token`, `last_login_at`, `created_at`.

#### B. Dominio de Auditoría y Bitácora (`audit`)
- `audit_logs`: Tabla de registro inmutable (*append-only*) que almacena cada operación del sistema:
  - `id` (BigSerial PK)
  - `timestamp` (TIMESTAMPTZ con índice B-Tree descendente)
  - `user_id` (UUID FK nullable para intentos fallidos de login)
  - `username` (VARCHAR)
  - `role_name` (VARCHAR)
  - `ip_address` (VARCHAR)
  - `module` (`AUTH`, `DASHBOARD`, `GEO_EXPLORER`, `PREDICTION`, `EXPOSURE`, `DATASETS`, `MODELS`, `REPORTS`, `USERS`)
  - `action` (`LOGIN`, `LOGOUT`, `DATASET_IMPORT`, `DATASET_VALIDATE`, `MODEL_TRAIN`, `MODEL_SELECT`, `PREDICTION_RUN`, `EXPOSURE_ANALYSIS`, `REPORT_GENERATE`, `REPORT_DOWNLOAD`, `USER_CREATE`, `USER_UPDATE`, `PASSWORD_RESET`)
  - `resource_type` y `resource_id` (identificador del dataset, modelo, predicción o reporte)
  - `status` (`SUCCESS`, `WARNING`, `ERROR`)
  - `details` (JSONB con parámetros utilizados, tiempos de ejecución y resumen de cambios)

#### C. Dominio de Gestión de Datasets y Unidades Geoespaciales (`geo_data`)
- `datasets`: Registro maestro de fuentes de datos (`code`, `name`, `source_institution`, `data_origin` $\in \{\text{`SEED\_SYNTHETIC`}, \text{`REAL\_PUBLIC`}\}$, `format`, `crs`, `spatial_resolution`, `temporal_coverage`, `license`, `quality_score`, `row_count`, `current_version`, `created_by`, `updated_at`).
- `dataset_versions`: Historial de versiones y procesamientos de cada dataset (`dataset_id`, `version_number`, `file_path`, `sha256_hash`, `validation_report` JSONB, `processing_log`, `created_at`).
- `spatial_units`: Unidades de análisis territorial (celdas de grilla de modelado con geometría poligonal en EPSG:4326 y área calculada en UTM):
  - `cell_id` (PK, ej. `PE-PIU-0014`)
  - `ubigeo` (código de 6 dígitos INEI)
  - `department`, `province`, `district`
  - `basin_code`, `basin_name`, `watershed_region` (`PACIFICO`, `AMAZONAS`, `TITICACA`)
  - `center_lat`, `center_lon`, `area_km2`
  - `geom` (`GEOMETRY(Polygon, 4326)` con índice espacial `GIST`)
  - `data_origin` (`SEED_SYNTHETIC` | `REAL_PUBLIC`)
- `spatial_features_static`: Las 16 variables predictoras topográficas, hidrológicas y territoriales asociadas a cada `cell_id` más la etiqueta histórica de susceptibilidad `historical_flood_target` ($Y_{\text{susc}} \in \{0, 1\}$).
- `climate_features_dynamic`: Registros espaciotemporales por `cell_id` y fecha/periodo (`obs_date`, `precip_accum_mm`, `precip_max_24h_mm`, `precip_intensity_mm_h`, `antecedent_api_mm`, `season_index`, `sequence_15d_json`, y ocurrencia del evento `flood_event_target` $Y_{\text{evento}} \in \{0, 1\}$).
- `historical_flood_events`: Inventario de eventos históricos georreferenciados (`event_code`, `event_date`, `cell_id`, `department`, `province`, `district`, `basin_name`, `source` ej. `INDECI-SINPAD` o `SEED_SYNTHETIC`, `severity`, `precip_event_mm`, `affected_population`, `damaged_dwellings`, `lat`, `lon`).
- `exposed_elements`: Inventario georreferenciado de elementos e infraestructura en el territorio (`element_id`, `cell_id`, `category` $\in \{\text{`POPULATION\_SECTOR`}, \text{`DWELLINGS`}, \text{`EDUCATION`}, \text{`HEALTH`}, \text{`ROADS`}, \text{`BRIDGES`}, \text{`CRITICAL\_INFRA`}, \text{`AGRICULTURE`}\}$, `name`, `quantity_or_area`, `unit`, `is_raster_approximation` BOOLEAN, `lat`, `lon`, `geom`).

#### D. Dominio de Modelos de Inteligencia Artificial y Experimentos (`ml_registry`)
- `ml_experiments`: Agrupador de corridas de entrenamiento bajo una misma configuración experimental y partición de validación cruzada espacial.
- `ml_models`: Registro de cada modelo entrenado:
  - `id` (UUID PK), `experiment_id` (FK)
  - `model_key` (`RULE_BASELINE`, `RANDOM_FOREST`, `XGBOOST`, `LIGHTGBM`, `HYBRID_RF_XGB`, `HYBRID_CNN_LSTM`)
  - `display_name`, `version`, `is_active_production` (BOOLEAN)
  - `target_type` (`SUSCEPTIBILITY` | `EVENT_OCCURRENCE`)
  - `data_origin` (`SEED_SYNTHETIC` | `REAL_PUBLIC`)
  - `hyperparameters` (JSONB)
  - `tuning_method` (`OPTUNA_TPE` | `GRID_SEARCH` | `RULE_AHP`)
  - `metrics_test` (JSONB: `accuracy`, `precision`, `recall`, `specificity`, `sensitivity`, `f1_score`, `roc_auc`, `pr_auc`, `brier_score`, `fn_cost_score`)
  - `confusion_matrix` (JSONB: `tn`, `fp`, `fn`, `tp`)
  - `bootstrap_ci_95` (JSONB con límite inferior, media y límite superior al 95% para cada métrica)
  - `spatial_cv_metrics` (JSONB con el rendimiento por bloque espacial, media, desviación estándar e Índice $I$ de Moran de residuos)
  - `temporal_cv_metrics` (JSONB con rendimiento en validación fuera de tiempo *Out-of-Time*)
  - `roc_curve_points` y `pr_curve_points` (JSONB con vectores de umbrales para graficación científica exacta)
  - `statistical_comparisons` (JSONB con resultados pareados de **McNemar** $\chi^2, p$ y **DeLong** $Z, p$ frente al Baseline y demás modelos)
  - `shap_global_importance` (JSONB con importancia media $|\phi_j|$ y distribución por variable)
  - `artifact_path` (Ruta al modelo serializado y su hash SHA-256)
  - `selection_justification` (Texto técnico de justificación)

#### E. Dominio de Predicciones, Exposición y Reportes (`operations`)
- `predictions`: Cabecera de ejecución de predicción (`id`, `model_id`, `user_id`, `prediction_mode`, `region_filter`, `basin_filter`, `period_start`, `period_end`, `climate_inputs` JSONB, `total_cells`, `area_by_level_km2` JSONB, `data_origin`, `created_at`).
- `prediction_cells`: Resultados detallados por celda (`prediction_id`, `cell_id`, `probability`, `susceptibility_level` $\in \{1,2,3,4,5\}$, `level_label`, `shap_top_features` JSONB).
- `exposure_assessments`: Resultado de la superposición espacial de una predicción con los activos territoriales (`id`, `prediction_id`, `summary_by_category` JSONB, `exposed_elements_detail` JSONB, `methodology_notes`, `created_at`).
- `reports`: Registro de reportes generados (`id`, `prediction_id`, `title`, `report_type`, `formats_generated`, `created_by`, `created_at`).

---

## 5. FASE 2 CRISP-DM: CATÁLOGO DE DATASETS, FUENTES OFICIALES Y ARQUITECTURA DE ADAPTADORES

### 5.1. Matriz de Fuentes Públicas Verificables

| Fuente Oficial | Entidad | Productos / Datasets Específicos | Formato Nativo | Cobertura Espacial / Resolución | Cobertura Temporal | Uso en el Pipeline SIPGI-IA |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **SENAMHI** | Servicio Nacional de Meteorología e Hidrología del Perú | Producto grillado **PISCO** (*Peruvian Interpolated data of the SENAMHI's Climatological and Hydrological Observations*) y registros de estaciones meteorológicas automáticas/convencionales. | NetCDF (`.nc`), GeoTIFF, CSV | Nacional ($\sim 0.05^\circ \approx 5\text{ km}$ a $0.1^\circ \approx 10\text{ km}$) | 1981 – Presente (diario / mensual) | Cálculo de precipitación acumulada, máxima 24h, intensidad, índice antecedente $\text{API}_{15}$ y estacionalidad. |
| **CENEPRED** | Centro Nacional de Estimación, Prevención y Reducción del Riesgo de Desastres | Sistema de Información para la Gestión del Riesgo de Desastres (**SIGRID**): Mapas de susceptibilidad a inundaciones y elementos expuestos. | Shapefile (`.shp`), GeoJSON, WMS | Nacional / Cuencas priorizadas (1:25,000 – 1:100,000) | 2015 – Presente | Contraste del modelo de referencia basado en reglas (AHP) e inventario base de elementos expuestos. |
| **INDECI** | Instituto Nacional de Defensa Civil | Sistema de Información Nacional para la Respuesta y Rehabilitación (**SINPAD**) y Compendios Estadísticos de Emergencias. | CSV, XLSX, GeoJSON | Nacional (Nivel distrital UBIGEO y coordenadas puntuales) | 2003 – Presente | Construcción de la variable objetivo ($Y$) de eventos históricos de inundación y validación temporal. |
| **INGEMMET** | Instituto Geológico, Minero y Metalúrgico | **GEOCATMIN**: Mapas geomorfológicos (llanuras de inundación, terrazas aluviales, abanicos fluviales) y geológicos. | Shapefile (`.shp`), GeoJSON | Nacional (1:100,000 / 1:50,000) | Cartografía temática vigente | Codificación de la variable predictora de susceptibilidad geomorfológica (`geomorph_suscept`). |
| **ANA** | Autoridad Nacional del Agua | Observatorio del Agua (**SNIRH**): Delimitación de Unidades Hidrográficas (Pfafstetter) y Red Hidrográfica Nacional. | Shapefile (`.shp`), GeoJSON | Nacional (1:100,000) | Cartografía hidrográfica oficial | Cálculo de distancia a ríos, orden de corriente de Strahler, densidad de drenaje y compacidad de cuenca. |
| **NASA SRTM** | NASA / USGS | *Shuttle Radar Topography Mission* (SRTM GL1 v3). | GeoTIFF (`.tif`) | Global / Nacional ($1\text{ arc-second} \approx 30\text{ m}$) | Misión base global | Extracción de elevación, pendiente, orientación, curvatura, acumulación de flujo e índice $\text{TWI}$. |
| **Copernicus** | Agencia Espacial Europea (ESA) | **Copernicus DEM GLO-30** y **ESA WorldCover 10m** (Cobertura terrestre global). | GeoTIFF (`.tif`) | Nacional ($30\text{ m}$ DEM / $10\text{ m}$ cobertura terrestre) | 2020 – Presente | Clasificación de uso/cobertura del suelo (LULC), fracción impermeable urbana y cuerpos de agua. |
| **Google Earth Engine** | Google Cloud / Catálogo Público | Colecciones `UCSB-CHG/CHIRPS/DAILY`, `COPERNICUS/S1_GRD` (SAR para manchas de agua) y `MODIS`. | Scripts de exportación GeoTIFF / CSV / GeoJSON | Nacional ($10\text{ m}$ – $5\text{ km}$) | 1981 – Presente | Extracción masiva de índices espectrales/ambientales para alimentar los adaptadores de ingesta. |
| **Google Earth** | Google | Mosaicos satelitales ópticos de alta resolución y modelo de terreno 3D. | Referencia visual (KML/KMZ de apoyo) | Nacional | Multitemporal | *Utilizado exclusivamente como referencia visual y verificación cartográfica, sin asumir descarga directa de datos crudos.* |

### 5.2. Arquitectura de Adaptadores de Datos (`DataSourceAdapter`) y Separación Semilla vs. Real

Para cumplir estrictamente con la Sección 7 y las Reglas 4, 5 y 6 de `PLAN.md`:
1. **Generador de Datos Semilla Calibrados (`SeedDatasetAdapter`):**
   - Al inicializar el sistema por primera vez, construye una grilla geoespacial estructurada sobre las 10 cuencas piloto del Perú con **coordenadas geográficas reales**, códigos `UBIGEO` reales y relaciones hidro-topográficas físicamente coherentes (por ejemplo, celdas cercanas al eje fluvial del bajo Piura o bajo Huallaga tienen menor elevación relativa, menor pendiente, mayor $\text{TWI}$ y mayor respuesta ante precipitaciones extremas).
   - Todos los registros generados por este adaptador llevan el metadato obligatorio `data_origin = "SEED_SYNTHETIC"` y un sello visual permanente en la interfaz (`[MODO DEMOSTRATIVO: DATOS SEMILLA SINTÉTICOS]`).
2. **Adaptadores de Datasets Reales (`RealDatasetAdapter`):**
   - Permite importar archivos reales en formatos **CSV, GeoJSON, Shapefile (`.zip`), GeoTIFF (`.tif`) y NetCDF (`.nc`)**.
   - Ejecuta un pipeline de validación de estructura, CRS, rango de variables, porcentaje de nulos y geometrías válidas (`shapely.validation.make_valid`).
   - Cuando el usuario activa un dataset real validado (`data_origin = "REAL_PUBLIC"`), el sistema permite reentrenar todos los modelos exclusivamente sobre los datos reales sin mezclar registros sintéticos con reales.

---

## 6. FASE 3 CRISP-DM: INGENIERÍA DE CARACTERÍSTICAS, VARIABLES PREDICTORAS Y VARIABLE OBJETIVO

### 6.1. Pipeline de Homogeneización Geoespacial
1. **Homogeneización de Sistemas de Referencia de Coordenadas (CRS):**
   - **Almacenamiento y Visualización Web:** `EPSG:4326` (WGS 84 geográfico latitud/longitud).
   - **Cálculos Métricos (Distancias en metros, Áreas en $\text{km}^2$, Pendientes y Densidades):** Reproyección dinámica a **WGS 84 / UTM Zona 17S (`EPSG:32717`)** para la costa/sierra norte, **UTM Zona 18S (`EPSG:32718`)** para la zona central y **UTM Zona 19S (`EPSG:32719`)** para el suroriente peruano (o proyección equivalente de igual área para agregaciones nacionales).
2. **Remuestreo Espacial:**
   - Rasters continuos (DEM, precipitación): Interpolación **bilineal** hacia la grilla maestra de análisis.
   - Rasters categóricos (Uso del suelo LULC, unidades geomorfológicas): Remuestreo por **vecino más cercano / moda zonal** (*majority zonal statistics*).

### 6.2. Fórmulas Matemáticas de Variables Derivadas Clave

1. **Índice Topográfico de Humedad ($\text{TWI}$):**
   $$\text{TWI} = \ln\left(\frac{a}{\tan(\beta) + \varepsilon}\right)$$
   donde $a$ es el área de captación específica por unidad de longitud de contorno ($\text{m}^2/\text{m}$) derivada de la acumulación de flujo, $\beta$ es el ángulo de pendiente local en radianes y $\varepsilon = 0.001$ evita indeterminaciones en llanuras horizontales ($\beta \to 0$).

2. **Índice de Precipitación Antecedente ($\text{API}_k$):**
   $$\text{API}_k(t) = \sum_{d=1}^{k} \gamma^d \cdot P(t - d)$$
   donde $P(t-d)$ es la precipitación diaria ($\text{mm}$) ocurrida $d$ días antes del evento, $k = 15$ días es la ventana de memoria hidrológica y $\gamma \in [0.80, 0.90]$ (por defecto $\gamma = 0.85$) es el factor de decaimiento por evapotranspiración y drenaje subsuperficial.

3. **Densidad de Drenaje ($D_d$) y Compacidad de Cuenca ($K_c$ de Gravelius):**
   $$D_d = \frac{\sum L_{\text{ríos}}}{A_{\text{cuenca}}} \quad [\text{km/km}^2], \qquad K_c = \frac{P_{\text{cuenca}}}{2\sqrt{\pi \cdot A_{\text{cuenca}}}} \approx 0.282 \frac{P_{\text{cuenca}}}{\sqrt{A_{\text{cuenca}}}}$$

4. **Control de Multicolinealidad mediante Factor de Inflación de la Varianza ($\text{VIF}$):**
   Para cada variable predictora $X_j$, se calcula su regresión lineal auxiliar contra las demás predictoras y se obtiene:
   $$\text{VIF}_j = \frac{1}{1 - R_j^2}$$
   Se documentan y controlan las variables con $\text{VIF}_j > 10$, aplicando regularización o selección supervisada para garantizar la estabilidad de las importancias SHAP.

---

## 7. ESTRATEGIA DE VALIDACIÓN ESPACIAL Y TEMPORAL (PREVENCIÓN DE DATA LEAKAGE)

```mermaid
flowchart TB
    subgraph SpatialSplit["1. Validación Cruzada por Bloques Espaciales (Spatial Block CV)"]
        B1["Bloque Espacial 1 (Norte: Tumbes/Piura)"]
        B2["Bloque Espacial 2 (Costa Norte-Centro: Lambayeque/La Libertad)"]
        B3["Bloque Espacial 3 (Centro: Lima/Rímac)"]
        B4["Bloque Espacial 4 (Amazonía: Huallaga/Loreto)"]
        B5["Bloque Espacial 5 (Sur/Altiplano: Arequipa/Cusco/Puno)"]
        Buffer["Zona de Amortiguamiento (Buffer Espacial de Exclusión d_min)\nEvita contaminación por contigüidad geográfica"]
    end

    subgraph TemporalSplit["2. Validación Fuera de Tiempo (Out-of-Time Temporal Split)"]
        T_Train["Periodo de Entrenamiento y Validación Interna\n(Eventos t ≤ T_corte: ej. 2010 - 2022)"]
        T_Test["Periodo de Prueba Futura Estricta\n(Eventos t > T_corte: ej. 2023 - 2025, Ciclón Yaku / FEN)"]
        T_Train -->|"Ajuste exclusivo de Scalers, Imputers y Optuna"| T_Test
    end
```

### 7.1. Reglas Estrictas Contra Fuga de Información (*Data Leakage*)
1. **Aislamiento de Transformadores:** Ningún estadístico de preprocesamiento (media $\mu$, desviación estándar $\sigma$, cuantiles de normalización o codificación *target*) se calcula sobre el dataset completo. Se encapsulan en objetos `Pipeline` ajustados únicamente sobre `X_train` en cada pliegue de validación.
2. **Exclusión de Variables Post-Evento:** Se prohíbe incluir como predictoras variables registradas como consecuencia del desastre (ej. número de damnificados o monto de daños reportados en SINPAD), las cuales pertenecen exclusivamente al módulo retrospectivo o de validación de impacto.
3. **Evaluación de Autocorrelación Espacial con Índice $I$ de Moran:**
   $$I = \frac{N}{\sum_{i}\sum_{j} w_{ij}} \cdot \frac{\sum_{i}\sum_{j} w_{ij}(e_i - \bar{e})(e_j - \bar{e})}{\sum_{i} (e_i - \bar{e})^2}$$
   donde $e_i = y_i - \hat{p}_i$ es el residuo del modelo en la celda $i$ y $w_{ij}$ es la matriz de pesos espaciales inversa a la distancia. Un modelo bien especificado reduce la autocorrelación espacial de los residuos respecto al modelo nulo.

---

## 8. FASE 4 Y 5 CRISP-DM: DISEÑO MATEMÁTICO DE LOS 5 MODELOS DE IA, LÍNEA BASE Y EVALUACIÓN ESTADÍSTICA

### 8.1. Resumen Comparativo de las 6 Alternativas de Modelado Implementadas

| # | Clave del Modelo | Tipo de Modelo | Arquitectura / Mecanismo Matemático Principal | Optimización de Hiperparámetros |
| :--- | :--- | :--- | :--- | :--- |
| **0** | `RULE_BASELINE` | Índice Basado en Reglas (Referencia) | Combinación lineal ponderada mediante Proceso Analítico Jerárquico (AHP): Pendiente ($0.22$), $\text{TWI}$ ($0.18$), Distancia a río ($0.22$), Precipitación máx. ($0.20$), Geomorfología ($0.10$), LULC ($0.08$). | Calibración por umbrales normativos y verificación $\text{CR} < 0.10$. |
| **1** | `RANDOM_FOREST` | ML Individual (Bagging) | Ensamble paralelo de árboles CART con muestreo bootstrap y selección aleatoria de características en cada nodo, ponderado por desbalance de clase. | Optuna (`n_estimators`, `max_depth`, `min_samples_leaf`, `max_features`). |
| **2** | `XGBOOST` | ML Individual (Gradient Boosting) | Adición secuencial de árboles de regresión minimizando pérdida logística con aproximación de Taylor de 2.º orden y penalización $L_1/L_2$. | Optuna (`learning_rate`, `max_depth`, `subsample`, `colsample_bytree`, `reg_alpha`, `reg_lambda`, `scale_pos_weight`). |
| **3** | `LIGHTGBM` | ML Individual (Histogram GBDT) | Crecimiento de árboles *leaf-wise* (por hoja de mayor ganancia) con discretización en histogramas y soporte nativo para categorías territoriales. | Optuna (`num_leaves`, `learning_rate`, `min_child_samples`, `feature_fraction`, `bagging_fraction`). |
| **4** | `HYBRID_RF_XGB` | **Modelo Híbrido 1** (ML + ML) | **Generalización Apilada Espacialmente Consciente (*Spatial OOF Stacking con Modulación Topográfica*):** Nivel 1 genera probabilidades fuera de muestra $\hat{p}_{\text{RF}}$, varianza inter-árbol $\sigma_{\text{RF}}^2$ y margen logit $\hat{z}_{\text{XGB}}$ sobre bloques espaciales; Nivel 2 acopla estos vectores con variables de régimen ($\text{TWI}$, pendiente, distancia al río) mediante un meta-clasificador regularizado y calibración isotónica/sigmoide. | Optuna en Nivel 1 + Optimización de penalización $C$ y pesos contextuales en Nivel 2. |
| **5** | `HYBRID_CNN_LSTM` | **Modelo Híbrido 2** (Deep Learning Espaciotemporal) | **Red Neuronal Profunda Bimodal 2D-CNN + LSTM con Atención Temporal (PyTorch):** La rama **2D-CNN** procesa parches espaciales $K \times K$ alrededor de la celda para capturar morfología local de convergencia; la rama **LSTM** procesa la serie secuencial de $T=15$ días previos de lluvia e intensidad; un módulo de fusión concatena los *embeddings* $\mathbf{h}_{\text{spatial}} \parallel \mathbf{h}_{\text{temporal}} \parallel \mathbf{x}_{\text{cell}}$ hacia un clasificador denso entrenado con pérdida ponderada y *Early Stopping*. | Búsqueda sobre tasa de aprendizaje (`lr`), dimensión latente, `dropout`, decaimiento de pesos (`weight_decay`). |

### 8.2. Formulación de las Métricas y Pruebas Estadísticas

Para cada modelo evaluado sobre las mismas observaciones del conjunto de prueba ($N_{\text{test}}$):

1. **Métricas de Clasificación y Discriminación:**
   $$\text{Accuracy} = \frac{TP + TN}{TP + TN + FP + FN}, \qquad \text{Precision} = \frac{TP}{TP + FP}$$
   $$\text{Recall (Sensibilidad)} = \frac{TP}{TP + FN}, \qquad \text{Especificidad} = \frac{TN}{TN + FP}$$
   $$\text{F1-Score} = \frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}, \qquad \text{AUC-ROC} = \int_{0}^{1} \text{TPR}(\text{FPR}^{-1}(u))\,du, \qquad \text{AUC-PR} = \int_{0}^{1} \text{Precision}(r)\,dr$$

2. **Bootstrap No Paramétrico Estratificado ($B = 1000$):**
   Para cualquier métrica $\theta \in \{\text{Accuracy}, \text{Precision}, \text{Recall}, \text{F1}, \text{AUC-ROC}, \text{AUC-PR}\}$, se extraen $B$ muestras con reemplazo preservando la proporción de clases y se determinan los percentiles $2.5\%$ y $97.5\%$:
   $$\text{IC}_{95\%}(\theta) = \left[\hat{\theta}_{(0.025)}^{*}, \; \hat{\theta}_{(0.975)}^{*}\right]$$

3. **Prueba de McNemar para Comparación de Errores Pareados:**
   Dadas las predicciones binarias de dos modelos $M_1$ y $M_2$ sobre las mismas celdas de evaluación, con $b = \#\{y_i = \hat{y}_{i,1} \land y_i \neq \hat{y}_{i,2}\}$ y $c = \#\{y_i \neq \hat{y}_{i,1} \land y_i = \hat{y}_{i,2}\}$:
   $$\chi^2_{\text{McNemar}} = \frac{(|b - c| - 1)^2}{b + c} \sim \chi^2_1 \quad (\text{o prueba binomial exacta si } b+c < 25)$$

4. **Prueba No Paramétrica de DeLong para Curvas ROC Correlacionadas:**
   Calcula los componentes estructurales de placement $V_{10}$ y $V_{01}$ de Mann-Whitney para estimar la matriz de covarianza $\mathbf{S}$ entre $\widehat{\text{AUC}}_1$ y $\widehat{\text{AUC}}_2$:
   $$Z_{\text{DeLong}} = \frac{\widehat{\text{AUC}}_1 - \widehat{\text{AUC}}_2}{\sqrt{S_{11} + S_{22} - 2S_{12}}} \sim \mathcal{N}(0, 1)$$

---

## 9. DISEÑO DE LOS 9 MÓDULOS FUNCIONALES Y ESTÁNDARES DE VISUALIZACIÓN CIENTÍFICA

### 9.1. Mapeo de los 9 Módulos Funcionales

| Módulo | Ruta Frontend | Endpoints Backend Principales | Funcionalidades Clave |
| :--- | :--- | :--- | :--- |
| **4.1 Dashboard Ejecutivo** | `/dashboard` | `GET /api/v1/dashboard/summary` | KPIs generales, total de eventos históricos, celdas analizadas, superficie ($\text{km}^2$) por los 5 niveles de susceptibilidad, distribución de exposición, evolución temporal, fecha de actualización, badge de origen (`SEED_SYNTHETIC` vs `REAL_PUBLIC`) y modelo activo. |
| **4.2 Explorador Geoespacial y EDA** | `/explorer` | `GET /api/v1/geo/layers`, `GET /api/v1/geo/eda` | Visor interactivo MapLibre GL (departamentos, provincias, distritos, cuencas, DEM/elevación, red hidrográfica, precipitación, eventos históricos, susceptibilidad 5 niveles, exposición) + Panel completo de **EDA científico** (estadísticas descriptivas, matriz de correlación, VIF, distribuciones e interpretación técnica). |
| **4.3 Módulo de Predicción** | `/prediction` | `POST /api/v1/predictions/run`, `GET /api/v1/predictions/{id}` | Selector de región/cuenca, periodo de análisis, modo (`Susceptibilidad Territorial` vs `Ocurrencia bajo Escenario Meteorológico`), ajuste/carga de variables climáticas, ejecución real del modelo, mapa de resultados y explicabilidad **SHAP local** por celda seleccionada. |
| **4.4 Análisis de Exposición** | `/exposure` | `POST /api/v1/exposure/analyze`, `GET /api/v1/exposure/{pred_id}` | Superposición espacial automática sobre polígonos de susceptibilidad Alta y Muy Alta para cuantificar: población aproximada, viviendas, colegios, centros de salud, carreteras ($\text{km}$), puentes, infraestructura crítica y hectáreas agrícolas, con advertencia censal normativa. |
| **4.5 Gestión de Datasets** | `/datasets` | `GET /api/v1/datasets`, `POST /api/v1/datasets/upload`, `POST /api/v1/datasets/{id}/activate` | Registro de fuentes, importación real de archivos CSV/GeoJSON/SHP/GeoTIFF, validador automático de calidad y CRS, visor de metadatos, historial de procesamiento y control de versiones. |
| **4.6 Modelos de IA y Explicabilidad** | `/models` | `GET /api/v1/models`, `POST /api/v1/models/train`, `POST /api/v1/models/{id}/select` | Tabla comparativa de los 5 modelos + Baseline AHP, reentrenamiento bajo demanda, matrices de confusión, curvas ROC y PR superpuestas, intervalos Bootstrap 95%, matriz de pruebas de McNemar y DeLong, gráficos globales SHAP y justificación del modelo campeón. |
| **4.7 Módulo de Reportes** | `/reports` | `POST /api/v1/reports/generate`, `GET /api/v1/reports/{id}/download/{fmt}` | Generación y descarga real de reportes integrales en **PDF, Word (`.docx`) y Excel (`.xlsx`)** con las 10 secciones requeridas (resumen ejecutivo, metodología, variables, EDA, métricas, comparación de algoritmos, mapas de susceptibilidad/exposición, interpretación y recomendaciones). |
| **4.8 Usuarios, Roles y Perfiles** | `/users` | `GET /api/v1/users`, `POST /api/v1/users`, `PATCH /api/v1/users/{id}`, `POST /api/v1/auth/reset-password` | Autenticación JWT, control de acceso por 4 roles (`Administrador`, `Investigador`, `Analista`, `Consultor`), gestión de perfiles, matriz de permisos y flujo funcional de recuperación de contraseña. |
| **4.9 Auditoría y Bitácora** | `/audit` | `GET /api/v1/audit/logs`, `GET /api/v1/audit/export` | Registro automático y consulta con filtros avanzados (usuario, rol, módulo, acción, rango de fechas, dirección IP) y exportación de auditoría en Excel/CSV. |

### 9.2. Estándar de Componente de Visualización Científica (`ScientificFigureCard`)
Para garantizar el cumplimiento del apartado 5 de `PLAN.md`, todo gráfico, mapa o tabla de la plataforma se renderiza dentro de un componente estandarizado que incluye obligatoriamente:
1. **Encabezado Numerado y Título Descriptivo:** Ej. *Figura 4.2: Curvas Precision-Recall Comparativas de los 5 Modelos de IA frente al Índice Basado en Reglas (Validación Espacial)*.
2. **Subtítulo con Unidades de Medida, Alcance y Origen de Datos:** Indica explícitamente las unidades ($\text{mm}$, $\text{m s.n.m.}$, $\text{km}^2$, probabilidad adimensional $[0,1]$) y si los datos subyacentes son `Semilla Demostrativos` o `Públicos Reales`.
3. **Barra de Exportación Directa:**
   - Botón `PNG (300 DPI)`
   - Botón `SVG Vectorial`
   - Botón `Excel (.xlsx) / CSV (Datos Subyacentes)`
4. **Elementos Cartográficos Obligatorios (en mapas):** Rosa de los vientos (Norte), barra de escala métrica dinámica, indicador de CRS (`EPSG:4326 / WGS 84`), coordenadas del cursor, leyenda normativa de 5 niveles y fuente cartográfica.
5. **Panel Desplegable / Inferior de Interpretación Técnica:**
   - **Explicación de resultados:** Calculada dinámicamente a partir de los datos actuales (medias, correlaciones, valores $p$, ganancias de AUC).
   - **Limitaciones metodológicas:** Nota técnica contextualizada según el gráfico o mapa visualizado.

---

## 10. PLAN DE DESARROLLO INCREMENTAL EN 10 FASES (ESPECIFICACIÓN COMPLETA)

A continuación se detalla la planificación técnica de las **10 fases de desarrollo**, especificando para cada una: Objetivo, Actividades, Entregables, Tecnologías, Estructura de carpetas, Componentes y módulos, Código necesario, Criterios de aceptación y Pruebas de validación.

---

### FASE 1: Análisis del Problema y Diseño de Arquitectura
- **Objetivo:** Establecer los cimientos científicos, conceptuales y arquitectónicos del proyecto bajo la metodología CRISP-DM (Fase 1) e inicializar la estructura de directorios y configuración base del repositorio.
- **Actividades:**
  1. Documentar la comprensión del problema de inundaciones en el Perú, diferenciación Susceptibilidad/Amenaza/Exposición/Riesgo, actores y métricas de éxito.
  2. Definir la arquitectura cliente-servidor, contratos de datos y modelo entidad-relación geoespacial.
  3. Crear la estructura base de carpetas (`backend/`, `frontend/`, `docs/`) y archivos de configuración (`.env.example`, `requirements.txt`, `package.json`).
- **Entregables:**
  - `DISENO_INTEGRAL_SOLUCION.md` y documentación modular en `docs/`.
  - Estructura completa del proyecto e inicialización de configuración en `backend/app/config.py`.
- **Tecnologías:** Markdown, Mermaid, Python 3.11+, TypeScript, Pydantic Settings.
- **Estructura de carpetas:** `d:\CYDS-MIS\docs\`, `d:\CYDS-MIS\backend\app\`, `d:\CYDS-MIS\frontend\src\`.
- **Componentes y módulos:** Módulo de configuración central (`config.py`) y catálogos de constantes científicas (umbrales de los 5 niveles de susceptibilidad, definiciones de las 21 variables y metadatos de cuencas).
- **Código necesario:** Definición de constantes geoespaciales, enumeraciones de roles, tipos de datos y configuración de entorno.
- **Criterios de aceptación:** Documentación completa alineada al 100% con `PLAN.md`; configuración importable sin errores desde Python.
- **Pruebas de validación:** Script de verificación de estructura de directorios y carga de configuración (`pytest backend/tests/test_phase1_config.py`).

---

### FASE 2: Identificación, Obtención y Adaptadores de Datasets
- **Objetivo:** Implementar el catálogo de fuentes públicas (SENAMHI, CENEPRED, INDECI, INGEMMET, ANA, NASA SRTM, Copernicus) y los adaptadores de datos que provean tanto el **dataset semilla hidro-topográficamente coherente** (`SEED_SYNTHETIC`) como la **ingesta y validación de archivos reales** (`REAL_PUBLIC`).
- **Actividades:**
  1. Implementar la clase abstracta `BaseDataSourceAdapter` y los adaptadores concretos para CSV, GeoJSON, Shapefile (`.zip`), GeoTIFF y NetCDF.
  2. Implementar el generador determinista de datos semilla (`seed_generator.py`) para las 10 cuencas piloto del Perú con grillas poligonales GeoJSON, las 21 variables predictoras, series temporales de 15 días de lluvia, eventos históricos e inventario de elementos expuestos (población, viviendas, colegios, hospitales, vías, puentes, infraestructura crítica y agro).
  3. Implementar el validador de calidad, estructura, CRS y licencias de datasets.
- **Entregables:**
  - `backend/app/adapters/seed_generator.py`
  - `backend/app/adapters/file_ingestor.py`
  - Datasets semilla generados y versionados en `backend/artifacts/datasets/`.
- **Tecnologías:** Python, Pandas, NumPy, GeoPandas / Shapely, Rasterio.
- **Estructura de carpetas:** `backend/app/adapters/`, `backend/artifacts/datasets/`.
- **Componentes y módulos:** `DatasetRegistry`, `SeedGenerator`, `GeospatialValidator`.
- **Código necesario:** Generación de geometrías poligonales válidas en EPSG:4326, simulación hidrológica consistente con topografía y etiquetado estricto `SEED_SYNTHETIC`.
- **Criterios de aceptación:** El generador produce $\ge 600$ unidades espaciales distribuidas en las 10 cuencas peruanas con sus 21 variables completas, series temporales y elementos expuestos; el validador detecta y reporta columnas faltantes o CRS inválidos en archivos cargados.
- **Pruebas de validación:** Pruebas automatizadas (`test_phase2_datasets.py`) que verifican integridad geométrica, ausencia de mezcla entre datos semilla y reales, y validación de formatos de entrada.

---

### FASE 3: Procesamiento Geoespacial y Análisis Exploratorio de Datos (EDA)
- **Objetivo:** Implementar el pipeline reproducible de preparación de datos (CRISP-DM Fase 3) y el motor de Análisis Exploratorio de Datos (CRISP-DM Fase 2) con interpretación técnica automatizada.
- **Actividades:**
  1. Implementar conversión y homogeneización de CRS (`EPSG:4326` $\leftrightarrow$ `EPSG:32717/32718/32719`), cálculo de variables derivadas ($\text{TWI}$, $\text{API}_{15}$, densidad de drenaje, compacidad $K_c$), tratamiento de valores faltantes/atípicos, codificación y estandarización aislada por partición.
  2. Implementar el motor de EDA (`backend/app/ml/eda.py`) que calcule: estadísticas descriptivas completas (media, mediana, DE, IQR, asimetría, curtosis), análisis de valores faltantes y outliers (criterio IQR / Z-score), matriz de correlación de Pearson y Spearman, análisis de multicolinealidad ($\text{VIF}$), distribución de elevación/pendientes/distancia a ríos, precipitación acumulada, distribución temporal/espacial de eventos e Índice $I$ de Moran.
  3. Asociar a cada análisis una plantilla dinámica de interpretación científica basada en los valores calculados.
- **Entregables:**
  - `backend/app/ml/preprocessing.py`
  - `backend/app/ml/eda.py`
  - Reporte JSON/Markdown de resultados del EDA y tubería de preprocesamiento serializable.
- **Tecnologías:** Pandas, NumPy, SciPy, Scikit-learn, Statsmodels, PySAL / cálculo matricial de pesos espaciales.
- **Estructura de carpetas:** `backend/app/ml/`.
- **Componentes y módulos:** `GeospatialPreprocessor`, `ExploratoryDataAnalyzer`.
- **Código necesario:** Transformadores compatibles con `scikit-learn`, cálculo de matriz de pesos espaciales $W$ y estadístico $I$ de Moran con $p\text{-valor}$ por permutación.
- **Criterios de aceptación:** Todas las 21 variables procesadas sin `NaN` ni fugas de información entre train y test; cada métrica de EDA incluye su interpretación técnica en español científico.
- **Pruebas de validación:** Pruebas unitarias (`test_phase3_eda_prep.py`) verificando que el escalador ajustado en train no utilice estadísticas de test y que el reporte EDA contenga todas las secciones requeridas en la Fase 2 de `PLAN.md`.

---

### FASE 4: Desarrollo, Entrenamiento y Evaluación Estadística de los 5 Modelos de IA + Baseline
- **Objetivo:** Implementar, optimizar, entrenar y comparar rigurosamente los 3 modelos individuales (`Random Forest`, `XGBoost`, `LightGBM`), los 2 modelos híbridos (`RF + XGBoost Spatial OOF Stacking` y `CNN + LSTM` en PyTorch) y el modelo de referencia basado en reglas (`Baseline AHP`), junto con explicabilidad `SHAP` y pruebas estadísticas (`Bootstrap`, `McNemar`, `DeLong`).
- **Actividades:**
  1. Implementar `spatial_cv.py` para particionamiento por bloques espaciales con buffer y partición temporal *Out-of-Time*.
  2. Implementar `baseline_rules.py` con el índice multicriterio ponderado AHP.
  3. Implementar `models_ml.py` para Random Forest, XGBoost y LightGBM con optimización de hiperparámetros mediante **Optuna**.
  4. Implementar `hybrid_rf_xgb.py` (Nivel 1 OOF espacial + Nivel 2 Meta-Learner con modulación topográfica y calibración de probabilidades).
  5. Implementar `hybrid_cnn_lstm.py` en PyTorch (Rama 2D-CNN sobre parches espaciales $5 \times 5$ + Rama LSTM sobre secuencias de 15 días de precipitación + cabeza densa de fusión).
  6. Implementar `statistical_tests.py` (Bootstrap $B=1000$ para $\text{IC}_{95\%}$, prueba exacta/asintótica de McNemar y prueba de DeLong para curvas ROC) y `explainability.py` (valores SHAP globales y locales por celda).
  7. Implementar el selector multicriterio del modelo campeón priorizando Recall, AUC-PR, F1-Score, estabilidad espacial y significancia estadística frente al baseline.
- **Entregables:**
  - Módulos completos en `backend/app/ml/` y artefactos reales entrenados en `backend/artifacts/models/`.
- **Tecnologías:** Scikit-learn, XGBoost, LightGBM, PyTorch, Optuna, SHAP, SciPy, Joblib.
- **Estructura de carpetas:** `backend/app/ml/`, `backend/artifacts/models/`.
- **Componentes y módulos:** `SpatialBlockCrossValidator`, `AHPBaselineModel`, `HybridRFXGBClassifier`, `SpatioTemporalCNNLSTM`, `StatisticalEvaluator`, `SHAPExplainerService`, `ModelOrchestrator`.
- **Código necesario:** Entrenamiento real de los 6 modelos, generación de curvas ROC/PR reales, matrices de confusión y persistencia versionada.
- **Criterios de aceptación:** Ninguna métrica es simulada o *hardcodeada*; todas provienen de la evaluación real sobre el conjunto de prueba espacial/temporal; las pruebas de McNemar y DeLong entregan estadísticos y $p\text{-valores}$ verificables.
- **Pruebas de validación:** Suite `test_phase4_models.py` que verifica el entrenamiento, serialización, predicción, suma de probabilidades, cálculo de SHAP y validez matemática de McNemar y DeLong.

---

### FASE 5: Diseño de Base de Datos y Servicios Backend (FastAPI)
- **Objetivo:** Construir la capa de persistencia relacional/geoespacial y los servicios RESTful seguros en FastAPI con autenticación JWT, autorización por 4 roles (RBAC) y registro automático en la bitácora de auditoría.
- **Actividades:**
  1. Implementar los modelos ORM en SQLAlchemy (`backend/app/models/`) y la inicialización automática de tablas, usuarios semilla para los 4 roles (`admin`, `investigador`, `analista`, `consultor`) y carga inicial del catálogo semilla.
  2. Implementar autenticación JWT (`backend/app/core/security.py`), verificación de permisos por rol y recuperación de contraseña.
  3. Implementar el servicio de auditoría (`backend/app/services/audit_service.py`) que registra inicio/cierre de sesión, IP, módulo y cada acción ejecutada.
  4. Implementar los routers REST para Dashboard, Explorador Geoespacial, Predicción, Exposición, Datasets, Modelos, Reportes, Usuarios y Auditoría.
- **Entregables:**
  - API FastAPI completa y ejecutable en `backend/app/main.py` con documentación Swagger/OpenAPI en `/docs`.
- **Tecnologías:** FastAPI, SQLAlchemy 2.0, Pydantic v2, PyJWT, Passlib/Bcrypt.
- **Estructura de carpetas:** `backend/app/models/`, `backend/app/schemas/`, `backend/app/core/`, `backend/app/routers/`, `backend/app/services/`.
- **Componentes y módulos:** `AuthRouter`, `DashboardRouter`, `GeoRouter`, `PredictionRouter`, `ExposureRouter`, `DatasetsRouter`, `ModelsRouter`, `ReportsRouter`, `UsersRouter`, `AuditRouter`.
- **Código necesario:** Endpoints REST completos con manejo de excepciones HTTP, paginación, filtros y registro en bitácora.
- **Criterios de aceptación:** Todos los endpoints responden correctamente con códigos HTTP estándar, validan payloads y restringen acciones según el rol del usuario autenticado.
- **Pruebas de validación:** Pruebas de integración con `TestClient` de FastAPI (`test_phase5_api.py`).

---

### FASE 6: Desarrollo del Frontend, Dashboard Ejecutivo y Visor Geoespacial
- **Objetivo:** Construir la aplicación web en React + TypeScript con diseño científico profesional, integrando el **Dashboard Ejecutivo (4.1)** y el **Explorador Geoespacial Interactivo + EDA (4.2)**.
- **Actividades:**
  1. Configurar el proyecto React + TypeScript + Vite + TailwindCSS + Lucide Icons + Apache ECharts + MapLibre GL JS.
  2. Implementar el contenedor `ScientificFigureCard` con numeración de figuras, metadatos, interpretación técnica y exportación directa de gráficos en **PNG de alta resolución**, **SVG vectorial** y datos en **Excel (`.xlsx`)**.
  3. Desarrollar el **Dashboard Ejecutivo** con tarjetas KPI, distribución de superficie por los 5 niveles de susceptibilidad, evolución temporal, estado del modelo activo e identificación clara de datos semilla vs. reales.
  4. Desarrollar el **Explorador Geoespacial** con navegación por departamento/provincia/distrito/cuenca, conmutador de capas (elevación, red hídrica, precipitación, eventos históricos, susceptibilidad con leyenda de 5 niveles, exposición), rosa de los vientos, barra de escala, indicador de CRS (`EPSG:4326`), descarga de mapa en PNG/PDF y pestaña completa de visualizaciones del EDA.
- **Entregables:**
  - Aplicación frontend en `frontend/src/` con los módulos 4.1 y 4.2 100% operativos.
- **Tecnologías:** React 18, TypeScript, TailwindCSS, MapLibre GL JS, Apache ECharts, SheetJS (`xlsx`), `jspdf` / captura de canvas de alta resolución.
- **Estructura de carpetas:** `frontend/src/components/`, `frontend/src/pages/`.
- **Componentes y módulos:** `AppLayout`, `ScientificFigureCard`, `InteractiveFloodMap`, `DashboardPage`, `GeoExplorerPage`.
- **Código necesario:** Componentes React tipados conectados a la API real del backend sin botones decorativos.
- **Criterios de aceptación:** Compilación TypeScript sin errores (`tsc --noEmit`); mapas con leyenda de 5 niveles, escala, norte y CRS; exportación funcional de figuras y tablas.
- **Pruebas de validación:** Construcción de producción (`npm run build`) y verificación de integración con el backend.

---

### FASE 7: Integración de Módulos de Predicción, Exposición, Datasets y Modelos de IA
- **Objetivo:** Desarrollar e integrar en el frontend los módulos de **Predicción Interactiva (4.3)**, **Análisis de Exposición (4.4)**, **Gestión de Datasets (4.5)** y **Evaluación de Modelos de IA + SHAP (4.6)**.
- **Actividades:**
  1. Desarrollar `PredictionPage.tsx`: selección de cuenca/región, periodo temporal, distinción explícita entre *Susceptibilidad Territorial* y *Ocurrencia Meteorológica*, sliders/carga de variables climáticas, ejecución en vivo del modelo seleccionado, mapa resultante e inspección de contribuciones SHAP por celda.
  2. Desarrollar `ExposurePage.tsx`: cálculo geoespacial real de población aproximada, viviendas, instituciones educativas, establecimientos de salud, carreteras ($\text{km}$), puentes, infraestructura crítica y áreas agrícolas ($\text{ha}$) expuestas por nivel de susceptibilidad, incluyendo la nota metodológica obligatoria sobre estimaciones poblacionales.
  3. Desarrollar `DatasetsPage.tsx`: subida real de archivos CSV/GeoJSON/SHP/GeoTIFF, validación estructural, consulta de metadatos, historial de versiones y conmutación entre datos semilla y reales.
  4. Desarrollar `ModelsEvaluationPage.tsx`: comparativa de los 5 modelos de IA + Baseline AHP, botón de reentrenamiento real, visualización de matrices de confusión, curvas ROC y PR, intervalos Bootstrap 95%, tabla de pruebas de McNemar y DeLong, importancia global SHAP y selección justificada del modelo activo.
- **Entregables:**
  - Módulos 4.3, 4.4, 4.5 y 4.6 completamente funcionales e integrados con el backend.
- **Tecnologías:** React, TypeScript, ECharts, MapLibre GL, FastAPI Multipart Upload.
- **Estructura de carpetas:** `frontend/src/pages/`.
- **Componentes y módulos:** `PredictionPage`, `ExposurePage`, `DatasetsPage`, `ModelsEvaluationPage`.
- **Código necesario:** Formularios reactivos con estados de carga, manejo de errores y visualización científica interactiva.
- **Criterios de aceptación:** Cada acción ejecuta peticiones reales al backend, actualiza la base de datos y registra la operación en la bitácora de auditoría.
- **Pruebas de validación:** Pruebas de flujo completo de predicción, cálculo de exposición, subida de dataset y cambio de modelo activo.

---

### FASE 8: Módulo de Reportes (PDF, DOCX, XLSX), Usuarios/Roles y Auditoría
- **Objetivo:** Implementar el generador de reportes científicos y operacionales descargables en **PDF, Word (`.docx`) y Excel (`.xlsx`)** (4.7), el módulo de **Administración de Usuarios, Roles y Perfiles** (4.8) y el visor de **Auditoría y Bitácora** (4.9).
- **Actividades:**
  1. Implementar `report_service.py` en el backend utilizando `ReportLab`/`Matplotlib` para PDF, `python-docx` para Word y `openpyxl` para Excel, incluyendo todas las secciones requeridas (resumen ejecutivo, descripción metodológica, variables, EDA, métricas de los 6 modelos, pruebas estadísticas McNemar/DeLong, mapas de susceptibilidad y exposición con leyenda/norte/escala/CRS, interpretación de resultados, limitaciones y recomendaciones).
  2. Desarrollar `ReportsPage.tsx` con previsualización ejecutiva y descarga directa de los tres formatos más exportación individual de tablas y figuras.
  3. Desarrollar `UsersRolesPage.tsx` para crear/editar usuarios, asignar los 4 roles, consultar matriz de permisos y restablecer contraseñas.
  4. Desarrollar `AuditLogPage.tsx` con filtros por usuario, módulo, acción, fecha e IP, más exportación de registros de auditoría.
- **Entregables:**
  - Servicio backend de generación documental multiformato y páginas `ReportsPage.tsx`, `UsersRolesPage.tsx` y `AuditLogPage.tsx`.
- **Tecnologías:** `reportlab`, `python-docx`, `openpyxl`, `matplotlib`, React, TypeScript.
- **Estructura de carpetas:** `backend/app/services/report_service.py`, `frontend/src/pages/`.
- **Componentes y módulos:** `ReportGeneratorService`, `ReportsPage`, `UsersRolesPage`, `AuditLogPage`.
- **Código necesario:** Generación binaria real de archivos `.pdf`, `.docx` y `.xlsx` con estilos profesionales y tablas/figuras integradas.
- **Criterios de aceptación:** Los archivos PDF, DOCX y XLSX descargados son documentos válidos, se abren sin errores en sus respectivas aplicaciones y contienen las 10 secciones exigidas en la sección 4.7 de `PLAN.md`.
- **Pruebas de validación:** Test automatizado (`test_phase8_reports_audit.py`) que invoca los endpoints de generación de PDF, DOCX y XLSX, verifica las cabeceras mágicas binarias (`%PDF`, `PK\x03\x04` para DOCX/XLSX) y comprueba el registro en `audit_logs`.

---

### FASE 9: Pruebas Integrales y Validación Científica
- **Objetivo:** Ejecutar una batería exhaustiva de pruebas unitarias, de integración, funcionales y de validación científica para certificar la calidad, seguridad y reproducibilidad de toda la plataforma.
- **Actividades:**
  1. Verificar la cobertura de pruebas unitarias y de integración en el backend con `pytest`.
  2. Ejecutar pruebas de validación científica: ausencia de *data leakage*, coherencia de intervalos de confianza Bootstrap ($\text{IC}_{\text{inf}} \le \hat{\theta} \le \text{IC}_{\text{sup}}$), simetría/consistencia de McNemar y DeLong, y no presentación de datos semilla como eventos oficiales.
  3. Verificar la compilación y empaquetado de producción del frontend y probar el flujo E2E de los 9 módulos.
- **Entregables:**
  - Suite completa de pruebas en `backend/tests/` y reporte de verificación de calidad.
- **Tecnologías:** `pytest`, `httpx`, TypeScript Compiler, Vite Build.
- **Estructura de carpetas:** `backend/tests/`.
- **Componentes y módulos:** Suite integral de pruebas automatizadas.
- **Código necesario:** Tests de regresión, seguridad RBAC y consistencia matemática.
- **Criterios de aceptación:** $100\%$ de las pruebas automatizadas en estado `PASSED` y cero errores de compilación en el frontend.
- **Pruebas de validación:** Ejecución completa de `pytest -v` y `npm run build`.

---

### FASE 10: Despliegue, Dockerización y Documentación Técnica Final
- **Objetivo:** Empaquetar la solución para despliegue reproducible mediante Docker y Docker Compose, proveer scripts de ejecución local inmediata y entregar la documentación técnica y científica final.
- **Actividades:**
  1. Crear `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf` y `docker-compose.yml` integrando PostgreSQL/PostGIS (`postgis/postgis:16-3.4`), Backend FastAPI y Frontend React, con volúmenes persistentes y variables de entorno.
  2. Crear scripts de arranque rápido para Windows (`start_platform.ps1`) que permitan levantar y probar toda la plataforma tanto con Docker como directamente en el entorno local.
  3. Redactar `README.md` y manuales técnicos en `docs/` detallando la arquitectura, endpoints OpenAPI, guía de uso de los 9 módulos y proceso de actualización/reentrenamiento de modelos.
- **Entregables:**
  - `docker-compose.yml`, `Dockerfile`s, `start_platform.ps1`, `README.md` y carpeta `docs/` completa.
- **Tecnologías:** Docker, Docker Compose, Nginx, PowerShell, Markdown.
- **Estructura de carpetas:** Raíz `d:\CYDS-MIS\`.
- **Componentes y módulos:** Orquestación de contenedores y scripts de operación.
- **Código necesario:** Manifiestos de contenedores, healthchecks y scripts de inicialización.
- **Criterios de aceptación:** Servicios backend y frontend operativos, respondiendo peticiones reales y con documentación integral verificada.
- **Pruebas de validación:** Verificación en vivo de los servicios levantados y respuesta HTTP 200 en los endpoints de salud, API y aplicación web.

