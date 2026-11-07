# FASE 2 (CRISP-DM): COMPRENSIÓN DE LOS DATOS, FUENTES PÚBLICAS Y ADAPTADORES

## 1. Catálogo de Fuentes Públicas Oficiales Integradas
El sistema estructura sus adaptadores para consumir información de las siguientes entidades técnicas nacionales e internacionales:
1. **SENAMHI:** Precipitaciones diarias y mensuales (producto grillado PISCO v2.1 y estaciones meteorológicas), intensidad pluvial y anomalías climáticas.
2. **CENEPRED (SIGRID):** Escenarios de susceptibilidad a inundaciones e inventario referencial de elementos expuestos.
3. **INDECI (SINPAD):** Registros históricos georreferenciados de emergencias por inundaciones para la definición y validación de la variable objetivo ($Y$).
4. **INGEMMET (GEOCATMIN):** Cartografía geomorfológica (llanuras aluviales, terrazas inundables, abanicos fluviales y vertientes).
5. **ANA (SNIRH):** Delimitación de Unidades Hidrográficas Pfafstetter, red hidrográfica nacional, orden de corrientes de Strahler y cuerpos de agua.
6. **NASA SRTM (30m):** Modelo Digital de Elevación (DEM) para derivar pendiente, orientación, curvatura, acumulación de flujo e Índice Topográfico de Humedad ($\text{TWI}$).
7. **Copernicus (DEM GLO-30 y WorldCover 10m):** Cobertura y uso del suelo, fracción urbana impermeable y cuerpos de agua satelitales.
8. **Google Earth Engine / Google Earth:** GEE como plataforma de extracción de colecciones satelitales y Google Earth únicamente como referencia visual y cartográfica.

## 2. Separación Estricta entre Datos Semilla (`SEED_SYNTHETIC`) y Datos Reales (`REAL_PUBLIC`)
- Todo dataset semilla se genera mediante `seed_generator.py` con el atributo inmutable `data_origin = "SEED_SYNTHETIC"` y nota aclaratoria explícita.
- El módulo `file_ingestor.py` permite importar archivos en formatos **CSV, GeoJSON, Shapefile (`.zip`), GeoTIFF y NetCDF**, validando su cabecera, estructura, coordenadas dentro del Perú, porcentaje de valores faltantes y hash `SHA-256`.

