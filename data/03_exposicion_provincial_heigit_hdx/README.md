# Dataset 03: Indicadores de Exposición Territorial y Vulnerabilidad ante Inundaciones a Nivel Provincial

## 1. Identificación, Fuentes y Enlaces Oficiales
* **Fuentes Oficiales:** HeiGIT (Heidelberg Institute for Geoinformation Technology) / HDX (Humanitarian Data Exchange - UN OCHA).
* **Licencia:** Creative Commons Attribution 4.0 International (CC-BY 4.0).
* **Origen de Datos:** `REAL_PUBLIC`
* **Nivel Territorial:** Nivel provincial (196 provincias del Perú / Código PCODE ADM2).

### Enlaces Oficiales de Consulta y Descarga
* **Portal del Dataset en HDX:**  
  [https://data.humdata.org/dataset/peru-risk-assessment-indicators](https://data.humdata.org/dataset/peru-risk-assessment-indicators)
* **Enlace de Descarga Directa del CSV:**  
  [https://hot.storage.heigit.org/heigit-hdx-public/risk_assessment_inputs/per/PER_ADM2_flood_exposure.csv](https://hot.storage.heigit.org/heigit-hdx-public/risk_assessment_inputs/per/PER_ADM2_flood_exposure.csv)
* **Portal Institucional de HeiGIT:**  
  [https://heigit.org/](https://heigit.org/)

---

## 2. Contenido del Archivo
* **`peru_heigit_flood_exposure_provinces_real.csv`** (47 KB):
  * Matriz tabular con **196 filas** (una por provincia del Perú) y **69 variables** cuantitativas de elementos expuestos ante escenarios de inundación de 30 cm de lámina de agua.

---

## 3. Diccionario de Variables Principales
Las variables están estructuradas para 4 periodos de retorno hidrológico:
* **`RP10_`**: Escenario de inundación con periodo de retorno de **10 años** (alta frecuencia).
* **`RP50_`**: Escenario con periodo de retorno de **50 años** (frecuencia media).
* **`RP100_`**: Escenario con periodo de retorno de **100 años** (evento extraordinario).
* **`RP500_`**: Escenario con periodo de retorno de **500 años** (evento catastrófico extremo).

### Métricas evaluadas por provincia:
| Prefijo / Sufijo | Descripción del Elemento Expuesto |
| :--- | :--- |
| `*_crops_30cm_km2` | Superficie de áreas agrícolas y cultivos inundables ($km^2$). |
| `*_crops_30cm_areapct` | Porcentaje del territorio agrícola provincial comprometido. |
| `*_female_pop_30cm` | Población femenina en zonas inundables. |
| `*_children_u5_30cm` | Población infantil menor a 5 años en zona de riesgo crítico. |
| `*_elderly_30cm` | Población de adultos mayores (vulnerabilidad etaria). |
| `*_dependency_ratio_30cm` | Índice de dependencia demográfica en el área afectada. |
| `*_hospitals_30cm_count` | Cantidad de hospitales de segundo y tercer nivel en riesgo. |
| `*_primary_healthcare_30cm_count` | Establecimientos de salud de primer nivel comprometidos. |
| `*_education_30cm_count` | Infraestructura educativa (colegios y escuelas) expuesta. |

---

## 4. Aplicación en el Proyecto (CRISP-DM)
* **Fase 6: Exposición Territorial:** Al cruzar la probabilidad de inundación generada por el modelo de IA con este inventario de elementos expuestos, se cuantifica el **Riesgo Territorial** (Riesgo = Susceptibilidad $\times$ Exposición $\times$ Vulnerabilidad).
* **Generación de Reportes Automatizados:** Alimenta los reportes técnicos en PDF, Word y Excel del sistema con cifras auditadas de infraestructura y población vulnerable.
