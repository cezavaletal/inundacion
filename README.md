# SIPGI-IA: Sistema Inteligente de Predicción Geoespacial de Inundaciones y Zonas de Exposición mediante Inteligencia Artificial

Plataforma científica y operacional desarrollada bajo la metodología **CRISP-DM** para identificar, predecir, visualizar, explicar y reportar zonas potencialmente expuestas a inundaciones en el territorio peruano, integrando **21 variables predictoras** (topográficas, climáticas, hidrológicas y territoriales) y comparando **5 modelos de Inteligencia Artificial** frente a un **índice multicriterio basado en reglas (AHP)**.

---

## 1. Documentación Integral del Proyecto

- **[DISENO_INTEGRAL_SOLUCION.md](file:///d:/CYDS-MIS/DISENO_INTEGRAL_SOLUCION.md):** Documento maestro de arquitectura, modelo de datos PostGIS, catálogo de datasets, variables predictoras, diseño matemático de modelos híbridos, estrategia de validación espacial/temporal y plan de 10 fases.
- **[docs/01_comprension_negocio.md](file:///d:/CYDS-MIS/docs/01_comprension_negocio.md):** Fase 1 CRISP-DM (Comprensión del negocio, diferenciación Susceptibilidad / Amenaza / Exposición / Riesgo e indicadores de éxito).
- **[docs/02_comprension_datos_fuentes.md](file:///d:/CYDS-MIS/docs/02_comprension_datos_fuentes.md):** Fase 2 CRISP-DM (Fuentes oficiales SENAMHI, CENEPRED, INDECI, INGEMMET, ANA, NASA SRTM, Copernicus y arquitectura de adaptadores).
- **[docs/03_procesamiento_geoespacial_y_eda.md](file:///d:/CYDS-MIS/docs/03_procesamiento_geoespacial_y_eda.md):** Fase 3 CRISP-DM (Preprocesamiento libre de *data leakage*, homogeneización CRS y motor de EDA con $\text{VIF}$ e Índice $I$ de Moran).
- **[docs/04_modelado_hibridos_y_evaluacion.md](file:///d:/CYDS-MIS/docs/04_modelado_hibridos_y_evaluacion.md):** Fases 4 y 5 CRISP-DM (Random Forest, XGBoost, LightGBM, Híbrido `RF+XGBoost Spatial OOF Stacking`, Híbrido `2D-CNN+LSTM` en PyTorch, Bootstrap 95%, pruebas de McNemar y DeLong y explicabilidad SHAP).

---

## 2. Módulos Funcionales Implementados

1. **4.1 Dashboard Ejecutivo:** KPIs generales, superficie clasificada en los 5 niveles de susceptibilidad, evolución temporal, exposición agregada y estado del modelo campeón activo.
2. **4.2 Explorador Geoespacial y EDA:** Visor cartográfico interactivo **MapLibre GL JS** con leyenda de 5 niveles, rosa de los vientos (Norte), escala, CRS (`EPSG:4326`), capas temáticas, inspección local SHAP y panel completo de Análisis Exploratorio de Datos.
3. **4.3 Módulo de Predicción:** Simulación de escenarios climáticos por región/cuenca diferenciando entre *Susceptibilidad Territorial Intrínseca* y *Ocurrencia bajo Condiciones Meteorológicas*.
4. **4.4 Módulo de Análisis de Exposición:** Superposición geoespacial para cuantificar población aproximada (con nota metodológica censal), viviendas, instituciones educativas, establecimientos de salud, carreteras, puentes, infraestructura crítica y áreas agrícolas.
5. **4.5 Módulo de Gestión de Datasets:** Importación y validación real de archivos `CSV`, `GeoJSON`, `Shapefile (.zip)`, `GeoTIFF` y `NetCDF` con control de versiones SHA-256 y separación estricta entre `SEED_SYNTHETIC` y `REAL_PUBLIC`.
6. **4.6 Módulo de Modelos de IA y Explicabilidad:** Comparación estadística de los 5 modelos de IA + Baseline AHP, curvas ROC y Precision-Recall, matrices de confusión, intervalos Bootstrap 95%, pruebas de McNemar y DeLong, importancia global SHAP y reentrenamiento bajo demanda.
7. **4.7 Módulo de Reportes:** Generación y descarga real de reportes científicos en **PDF**, **Word (`.docx`)** y **Excel (`.xlsx`)** con las 10 secciones requeridas.
8. **4.8 Módulo de Usuarios, Roles y Perfiles:** Autenticación JWT y control de acceso por 4 roles (`Administrador`, `Investigador`, `Analista`, `Usuario consultor`) más recuperación de contraseña.
9. **4.9 Módulo de Auditoría y Bitácora:** Registro inmutable y consulta filtrable de todas las acciones ejecutadas en la plataforma.
10. **Protocolo Científico v2 (Streamlit, página 11 `🧪 Protocolo Artículo v2`):** motor `backend/app/ml/research_protocol_v2.py` con CV espacial anidada leave-one-block-out con buffer (Optuna en el bucle interno), Out-of-Time estricto, transferencia multicuenca (vertiente/cuenca), sensibilidad al muestreo negativo, calibración (Murphy, ECE) y DeLong/McNemar con Holm. Exporta Excel (17 tablas), JSON y un anexo metodológico en Markdown con los parámetros de entrenamiento, validación e hiperparámetros. También por consola: `cd backend; ..\.venv\Scripts\python.exe -m app.ml.research_protocol_v2 --dataset seed --trials 15 --bootstraps 1000` (salida en `backend/artifacts/research_v2/`).

---

## 3. Instrucciones de Ejecución y Pruebas

### Ejecución de la Suite de Validación Científica y Pruebas Automatizadas (Fases 1 a 9)
```powershell
$env:PYTHONPATH="d:\CYDS-MIS\backend"
d:\CYDS-MIS\.venv\Scripts\pytest.exe d:\CYDS-MIS\backend\tests -v
```

### Ejecución Local Directa (Windows PowerShell)
```powershell
.\start_platform.ps1
```
- **Aplicación Web (Frontend React):** http://localhost:5173
- **API Backend (FastAPI):** http://127.0.0.1:8000
- **Documentación Interactiva OpenAPI / Swagger:** http://127.0.0.1:8000/docs

### Despliegue con Docker y Docker Compose (PostgreSQL/PostGIS + Backend + Frontend)
```powershell
docker compose up --build -d
```

### Credenciales Semilla para Prueba de Roles RBAC
| Rol | Usuario | Contraseña |
| :--- | :--- | :--- |
| **Administrador** | `admin` | `Admin2026!` |
| **Investigador** | `investigador` | `Invest2026!` |
| **Analista** | `analista` | `Analista2026!` |
| **Usuario consultor** | `consultor` | `Consultor2026!` |

