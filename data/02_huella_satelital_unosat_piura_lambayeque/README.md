# Dataset 02: Huella Satelital Oficial de Inundación en Piura y Lambayeque (Sentinel-2 / UNOSAT)

## 1. Identificación, Fuentes y Enlaces Oficiales
* **Fuente Oficial:** UNOSAT (United Nations Satellite Centre - UNITAR) / Programa Copernicus (ESA) en colaboración con HDX (UN OCHA).
* **Misión / Sensor:** Satélite multiespectral Copernicus Sentinel-2 (resolución espacial 10 m).
* **Licencia:** Datos Abiertos de las Naciones Unidas (Open Data / Humanitarian Use).
* **Origen de Datos:** `REAL_PUBLIC`
* **Evento Histórico:** Inundaciones asociadas al **Ciclón Yaku y Fenómeno El Niño Costero** (Marzo - Abril 2023).
* **Sistema de Referencia:** Coordenadas Geográficas WGS84 (`EPSG:4326`).

### Enlaces Oficiales de Consulta y Descarga
* **Portal del Dataset en HDX:**  
  [https://data.humdata.org/dataset/satellite-detected-water-extents-over-lambayeque-and-piura-province-provinces-peru-as-of-1-april-2023](https://data.humdata.org/dataset/satellite-detected-water-extents-over-lambayeque-and-piura-province-provinces-peru-as-of-1-april-2023)
* **Enlace de Descarga Directa del Shapefile Oficial (33.1 MB ZIP):**  
  [https://unosat.org/static/unosat_filesystem/3555/FL0230321PER_SHP.zip](https://unosat.org/static/unosat_filesystem/3555/FL0230321PER_SHP.zip)
* **Portal Principal de UNOSAT (UNITAR):**  
  [https://unosat.org/](https://unosat.org/)

---

## 2. Contenido de la Carpeta
1. **`peru_unosat_piura_lambayeque_floods_2023.zip`** (33.1 MB):
   * Paquete comprimido original oficial descargado del repositorio de UNOSAT.
2. **`shapefiles/FL0230321PER_SHP/`**:
   * Capas vectoriales en formato ESRI Shapefile (`.shp`, `.dbf`, `.shx`, `.prj`) listas para importar en QGIS, ArcGIS o GeoPandas:
     * **`S2_20230321_FloodExtent_Lambayeque_Piura.shp`**: Polígonos de agua de inundación detectada al 21 de marzo de 2023.
     * **`S2_20230401_FloodExtent_Lambayeque_Piura.shp`**: Polígonos de agua de inundación detectada al 01 de abril de 2023 (pico máximo de desborde del Río Piura).
     * **`S2_20230421_WaterExtent_Lambayeque_Piura.shp`**: Extensión total de cuerpos de agua y lámina remanente.
     * **`AnalysisExtent` / `CloudObstruction`**: Límites del área analizada y máscara de interferencia por nubosidad.

---

## 3. Cobertura en la Cuenca Piloto del Proyecto
Este dataset cubre directamente la cuenca piloto del proyecto:
* **Código de Cuenca:** `UH-PIURA` (Unidad Hidrográfica del Río Piura).
* **Sectores Críticos Incluidos:** Piura, Castilla, Catacaos, Cura Mori, Tambogrande y fajas marginales bajas de Lambayeque.

---

## 4. Aplicación en el Proyecto (CRISP-DM)
* **Verdad de Campo Satelital:** Proporciona los polígonos reales de desborde fluvial y anegamiento superficial para contrastar directamente con el **Mapa de Susceptibilidad** generado por los algoritmos de IA.
* **Cálculo de Métricas Espaciales:** Permite evaluar métricas de concordancia espacial como el índice de Jaccard (IoU), precisión por celda y detección de falsos positivos en zonas de llanura aluvial.
