# Dataset 01: Eventos Históricos Reales de Emergencias e Inundaciones en el Perú

## 1. Identificación, Fuentes y Enlaces Oficiales
* **Entidades Oficiales:** 
  * **INDECI:** Instituto Nacional de Defensa Civil del Perú.
  * **HDX:** Humanitarian Data Exchange (Oficina de las Naciones Unidas para la Coordinación de Asuntos Humanitarios - UN OCHA).
  * **IDMC:** Internal Displacement Monitoring Centre.
* **Licencia:** Creative Commons Attribution 4.0 International (CC-BY 4.0).
* **Origen de Datos:** `REAL_PUBLIC`
* **Ámbito Geográfico:** Cobertura nacional (Perú) — Latitud: `[-18.10°, -2.30°]`, Longitud: `[-81.21°, -69.04°]`.

### Enlaces Oficiales de Consulta y Descarga
* **Portal del Dataset en HDX:**  
  [https://data.humdata.org/dataset/peru-internal-displacements-updates-idu](https://data.humdata.org/dataset/peru-internal-displacements-updates-idu)
* **Enlace de Descarga Directa del CSV Original (4.4 MB):**  
  [https://data.humdata.org/dataset/832355a4-de53-4b9d-9ef9-b1d5cf7026c7/resource/4377c4b6-59be-44f9-be44-84e8f232cee7/download/per_idmc_idu_events.csv](https://data.humdata.org/dataset/832355a4-de53-4b9d-9ef9-b1d5cf7026c7/resource/4377c4b6-59be-44f9-be44-84e8f232cee7/download/per_idmc_idu_events.csv)
* **Portal Institucional de INDECI:**  
  [https://www.gob.pe/indeci](https://www.gob.pe/indeci)
* **Plataforma SINPAD (Sistema de Información Nacional para la Respuesta y Rehabilitación del INDECI):**  
  [https://sinpad1.indeci.gob.pe/](https://sinpad1.indeci.gob.pe/)
* **Compendios y Tablas Estadísticas de Daños del INDECI:**  
  [https://www.gob.pe/institucion/indeci/informes-publicaciones/p/tablas-estadisticas-indeci](https://www.gob.pe/institucion/indeci/informes-publicaciones/p/tablas-estadisticas-indeci)
* **DesInventar Sendai (Base de Datos Histórica INDECI / UNDRR):**  
  [https://www.desinventar.org/](https://www.desinventar.org/) / [Módulo de Consultas Perú](https://online.desinventar.org/)

---

## 2. Contenido de los Archivos
En esta carpeta se encuentran dos versiones del conjunto de datos:

1. **`peru_hdx_idmc_flood_events_real.csv`** (4.4 MB):
   * Contiene **5,703 registros históricos** de eventos de desastres y desplazamientos georreferenciados en el territorio peruano (inundaciones, lluvias torrenciales, movimientos en masa, erosión y tormentas).
2. **`peru_inundaciones_historicas_filtrado.csv`** (3.1 MB):
   * Subconjunto filtrado exclusivamente con **3,988 eventos de inundación real** (`type == 'Flood'`).

---

## 3. Diccionario de Variables Clave
| Columna | Tipo | Descripción |
| :--- | :--- | :--- |
| `latitude` | Numérico (float) | Latitud georreferenciada del evento en EPSG:4326. |
| `longitude` | Numérico (float) | Longitud georreferenciada del evento en EPSG:4326. |
| `year` | Entero | Año del evento de emergencia. |
| `displacement_date` | Fecha (YYYY-MM-DD) | Fecha de registro del evento de impacto. |
| `event_name` | Texto | Nombre descriptivo del evento meteorológico / desastre. |
| `type` | Texto | Tipo de fenómeno (ej. `Flood`, `Storm`, `Mass Movement`). |
| `figure` | Numérico (int) | Personas damnificadas o desplazadas reportadas oficialmente. |
| `locations_name` | Texto | Toponimia administrativa: Distrito, Provincia, Departamento. |

---

## 4. Aplicación en el Proyecto (CRISP-DM)
* **Variable Objetivo ($Y$):** Provee la verdad de terreno (Ground Truth) para etiquetar celdas con eventos confirmados de anegamiento.
* **Validación Espacial:** Permite calcular métricas de discriminación espacial, sensibilidad y matriz de confusión contra las predicciones de los modelos de Machine Learning (Random Forest, XGBoost y Red Híbrida).
