# Catálogo de Datasets Reales del Proyecto SIPGI (CYDS-MIS)

Este directorio consolida los conjuntos de datos reales (`REAL_PUBLIC`) integrados para el entrenamiento, calibración y validación espacial del **Sistema Inteligente de Predicción Geoespacial de Inundaciones**.

---

## Estructura de Directorios

```text
data/
├── 01_eventos_historicos_indeci_hdx/
│   ├── peru_hdx_idmc_flood_events_real.csv      # 5,703 eventos reales totales georreferenciados
│   ├── peru_inundaciones_historicas_filtrado.csv # 3,988 eventos exclusivos de inundación
│   └── README.md                                 # Documentación y metadatos del dataset
│
├── 02_huella_satelital_unosat_piura_lambayeque/
│   ├── peru_unosat_piura_lambayeque_floods_2023.zip # Archivo comprimido oficial (33.1 MB)
│   ├── shapefiles/                               # Capas vectoriales Shapefile descomprimidas
│   │   └── FL0230321PER_SHP/                    # Polígonos Sentinel-2 (marzo-abril 2023)
│   └── README.md                                 # Documentación y metadatos del dataset
│
└── 03_exposicion_provincial_heigit_hdx/
    ├── peru_heigit_flood_exposure_provinces_real.csv # 196 provincias con exposición RP10-RP500
    └── README.md                                     # Documentación y metadatos del dataset
```

---

## Resumen de los Datasets

| Carpeta | Dataset | Formato | Fuente | Tamaño / Registros |
| :--- | :--- | :--- | :--- | :--- |
| **`01_eventos_historicos_indeci_hdx`** | Eventos históricos de inundaciones y emergencias | CSV | IDMC / HDX / INDECI | 4.4 MB (5,703 filas, 3,988 inundaciones) |
| **`02_huella_satelital_unosat_piura_lambayeque`** | Huella satelital observada por Sentinel-2 (Yaku 2023) | SHP / ZIP | UNOSAT / UNITAR / ESA | 33.1 MB (Polígonos vectoriales WGS84) |
| **`03_exposicion_provincial_heigit_hdx`** | Matriz de elementos expuestos y vulnerabilidad | CSV | HeiGIT / HDX / UN OCHA | 47 KB (196 provincias, 69 variables) |

---

## Trazabilidad y Validación de Calidad
Todos los datasets de esta carpeta han sido auditados mediante el módulo [`file_ingestor.py`](file:///d:/CYDS-MIS/backend/app/adapters/file_ingestor.py) de la plataforma, garantizando:
1. Etiquetado inmutable como `data_origin = "REAL_PUBLIC"`.
2. Verificación de envolvente geográfica dentro del territorio continental del Perú (`[-18.5°, 0°] Lat`, `[-81.5°, -68.5°] Lon`).
3. Cálculo y almacenamiento de hash de integridad **SHA-256**.

