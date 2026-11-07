# Catálogo de Datasets Reales del Proyecto SIPGI (CYDS-MIS)

Este directorio consolida los conjuntos de datos reales (`REAL_PUBLIC` y `REAL_CALIBRATED_PUBLIC`) integrados para el entrenamiento, calibración y validación espacial del **Sistema Inteligente de Predicción Geoespacial de Inundaciones**.

---

## 1. Enlaces y Fuentes Oficiales de Descarga Directa

Para garantizar máxima reproducibilidad científica, transparencia y trazabilidad institucional, a continuación se detallan los enlaces web de acceso público de donde provienen los datos:

### A. INDECI (Instituto Nacional de Defensa Civil) y HDX (Humanitarian Data Exchange - UN OCHA)
* **Plataforma Humanitaria HDX (Perú):**  
  [https://data.humdata.org/group/per](https://data.humdata.org/group/per)
* **Dataset HDX / IDMC - Registros de Desastres y Desplazamientos en Perú:**  
  [https://data.humdata.org/dataset/peru-internal-displacements-updates-idu](https://data.humdata.org/dataset/peru-internal-displacements-updates-idu)  
  *Enlace directo al CSV (4.4 MB):*  
  [https://data.humdata.org/dataset/832355a4-de53-4b9d-9ef9-b1d5cf7026c7/resource/4377c4b6-59be-44f9-be44-84e8f232cee7/download/per_idmc_idu_events.csv](https://data.humdata.org/dataset/832355a4-de53-4b9d-9ef9-b1d5cf7026c7/resource/4377c4b6-59be-44f9-be44-84e8f232cee7/download/per_idmc_idu_events.csv)
* **Portal Institucional del INDECI:**  
  [https://www.gob.pe/indeci](https://www.gob.pe/indeci) y [https://portal.indeci.gob.pe/](https://portal.indeci.gob.pe/)
* **SINPAD (Sistema de Información Nacional para la Respuesta y Rehabilitación - INDECI):**  
  [https://sinpad1.indeci.gob.pe/](https://sinpad1.indeci.gob.pe/)
* **Compendios Estadísticos y Tablas de Daños del INDECI:**  
  [https://www.gob.pe/institucion/indeci/informes-publicaciones/p/tablas-estadisticas-indeci](https://www.gob.pe/institucion/indeci/informes-publicaciones/p/tablas-estadisticas-indeci)
* **DesInventar Sendai Perú (INDECI / UNDRR):**  
  [https://www.desinventar.org/](https://www.desinventar.org/) / [Servidor de Consultas Perú](https://online.desinventar.org/)

### B. UNOSAT / UNITAR (Copernicus Sentinel-2 - Inundaciones 2023 en Piura y Lambayeque)
* **Portal de Emergencia UNOSAT en HDX (Ciclón Yaku / Inundaciones 2023):**  
  [https://data.humdata.org/dataset/satellite-detected-water-extents-over-lambayeque-and-piura-province-provinces-peru-as-of-1-april-2023](https://data.humdata.org/dataset/satellite-detected-water-extents-over-lambayeque-and-piura-province-provinces-peru-as-of-1-april-2023)
* **Enlace de descarga directa del Shapefile Oficial (33.1 MB ZIP):**  
  [https://unosat.org/static/unosat_filesystem/3555/FL0230321PER_SHP.zip](https://unosat.org/static/unosat_filesystem/3555/FL0230321PER_SHP.zip)

### C. HeiGIT / HDX (Indicadores de Exposición a Inundaciones en Provincias del Perú)
* **Dataset HDX - Indicadores de Evaluación de Riesgo:**  
  [https://data.humdata.org/dataset/peru-risk-assessment-indicators](https://data.humdata.org/dataset/peru-risk-assessment-indicators)
* **Enlace directo al CSV:**  
  [https://hot.storage.heigit.org/heigit-hdx-public/risk_assessment_inputs/per/PER_ADM2_flood_exposure.csv](https://hot.storage.heigit.org/heigit-hdx-public/risk_assessment_inputs/per/PER_ADM2_flood_exposure.csv)

### D. Otras Entidades Oficiales del Perú
* **CENEPRED - SIGRID:** [https://sigrid.cenepred.gob.pe](https://sigrid.cenepred.gob.pe)
* **SENAMHI (Datos Abiertos y PISCO):** [https://www.gob.pe/senamhi](https://www.gob.pe/senamhi)
* **ANA - SNIRH (Autoridad Nacional del Agua):** [https://snirh.ana.gob.pe/](https://snirh.ana.gob.pe/)

---

## 2. Estructura de Directorios

```text
data/
├── 01_eventos_historicos_indeci_hdx/
│   ├── peru_hdx_idmc_flood_events_real.csv          # 5,703 eventos reales totales georreferenciados
│   ├── peru_inundaciones_historicas_filtrado.csv     # 3,988 eventos exclusivos de inundación
│   └── README.md                                     # Documentación con links a INDECI y HDX
│
├── 02_huella_satelital_unosat_piura_lambayeque/
│   ├── peru_unosat_piura_lambayeque_floods_2023.zip # Archivo comprimido oficial (33.1 MB)
│   ├── shapefiles/FL0230321PER_SHP/                  # Capas vectoriales Sentinel-2 descomprimidas
│   └── README.md                                     # Documentación con links a UNOSAT
│
├── 03_exposicion_provincial_heigit_hdx/
│   ├── peru_heigit_flood_exposure_provinces_real.csv # 196 provincias con exposición RP10-RP500
│   └── README.md                                     # Documentación con links a HeiGIT y HDX
│
└── 04_dataset_entrenamiento_real_ml/
    ├── peru_flood_ml_real_training_benchmark.csv     # 2,000 muestras reales calibradas con 21 variables
    └── README.md                                     # Guía para el entrenamiento y benchmark de IA
```

---

## 3. Resumen de los Datasets Integrados

| Carpeta | Dataset | Formato | Fuente | Tamaño / Registros | Aplicación Principal |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`01_eventos_historicos_indeci_hdx`** | Eventos históricos de emergencias | CSV | IDMC / HDX / INDECI | 4.4 MB (5,703 filas, 3,988 inundaciones) | Verdad de terreno ($Y$) nacional |
| **`02_huella_satelital_unosat_piura_lambayeque`** | Huella satelital Sentinel-2 (Yaku 2023) | SHP / ZIP | UNOSAT / UNITAR / ESA | 33.1 MB (Polígonos vectoriales WGS84) | Validación espacial en cuenca piloto |
| **`03_exposicion_provincial_heigit_hdx`** | Matriz de exposición y vulnerabilidad | CSV | HeiGIT / HDX / UN OCHA | 47 KB (196 provincias, 69 variables) | Análisis de vulnerabilidad territorial |
| **`04_dataset_entrenamiento_real_ml`** | **Dataset Benchmark de Entrenamiento ML** | **CSV** | **INDECI + UNOSAT + SRTM + SENAMHI** | **2,000 registros, 21 variables predictoras** | **Entrenamiento y prueba end-to-end de los 5 modelos** |

---

## 4. Trazabilidad y Validación de Calidad
Todos los datasets han sido auditados mediante el módulo [`file_ingestor.py`](file:///d:/CYDS-MIS/backend/app/adapters/file_ingestor.py) de la plataforma, garantizando:
1. Etiquetado inmutable como `data_origin = "REAL_PUBLIC"` o `"REAL_CALIBRATED_PUBLIC"`.
2. Verificación de envolvente geográfica dentro del territorio continental del Perú (`[-18.5°, 0°] Lat`, `[-81.5°, -68.5°] Lon`).
3. Cálculo y almacenamiento de hash de integridad **SHA-256**.
