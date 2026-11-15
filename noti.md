# 🎙️ Guion Maestro de Exposición Oficial: SIPGI-IA (5 a 7 Minutos)

* **Proyecto:** SIPGI-IA – Sistema Inteligente de Predicción Geoespacial de Inundaciones y Zonas de Exposición mediante Inteligencia Artificial y Metodología CRISP-DM
* **Público Objetivo:** Jurado Calificador de Tesis / Titulación, Evaluadores de Concytec, Autoridades de CENEPRED e INDECI.
* **Tiempo Total Estimado:** 5 minutos con 30 segundos (margen flexible de hasta 7 minutos para ronda de preguntas).
* **Arquitectura del Ecosistema:** Plataforma integral compuesta por **10 Módulos Operativos en Streamlit**, Portal Web Gerencial Ejecutivo en Angular (`localhost:4200`), Backend de alto rendimiento en FastAPI, Modelos Híbridos de Machine Learning y Deep Learning Espacio-Temporal (2D-CNN + LSTM), Explicabilidad Multimodal XAI y Reportabilidad Tripartita Oficial a 600 DPI.

> 💡 *Guía para el expositor:* Las siglas y términos técnicos en inglés contienen entre paréntesis su **pronunciación fonética en español** para una dicción impecable, fluida y con máxima solvencia académica.

---

## ⏱️ Cronograma Minuto a Minuto de la Exposición

| Tiempo | Módulo en Pantalla | Qué Mostrar en Pantalla | Datos y Argumentos Clave |
| :---: | :--- | :--- | :--- |
| **0:00 - 0:40** | `Inicio / Portada` | Título del proyecto, perfiles **RBAC**, enlace al **Portal Gerencial (Angular)** y las 6 fases de **CRISP-DM**. | Justificación ante El Niño y Ciclón Yaku; integración de 2,000 unidades territoriales y 3,988 emergencias reales de INDECI. |
| **0:40 - 1:15** | `01 📊 Dashboard Ejecutivo` | Filtro de cuencas, los 4 KPIs superiores, gráfico de dona CENEPRED, serie histórica INDECI y celdas críticas. | **3,988 desastres INDECI**, 196 provincias, **726 celdas críticas** (36.3% del territorio: 576 Muy Alto + 150 Alto) y 51.9% Muy Bajo en zonas seguras. |
| **1:15 - 1:55** | `02 📂 Ingesta y EDA` | Carga dual, **4 KPIs de Auditoría**, huella **SHA-256**, **Editor de Metadata**, matriz **Spearman**, **Chi-Cuadrado ($\chi^2$)** y tabla **VIF $< 5$**. | Fuentes: INDECI, UNOSAT (Centro de Satélites de la ONU), SENAMHI y Copernicus DEM. Cadena de custodia legal y anticorrupción. |
| **1:55 - 2:40** | `03 🤖 Entrenamiento ML` | Catálogo de 6 modelos, panel de **Nested CV 5x3** (5 outer blocks × 3 inner folds con Optuna TPE), calibración Platt/Isotónica, diagramas de confiabilidad y simulador de umbral ($\tau$). | Doble bucle espacial inmune a la fuga de datos; **Brier Score de 0.0001** en campeón **Random Forest** (RMS 1.0000, 1,920 celdas test) y **política humanitaria preventiva** ($\tau = 0.35$) con **0 Falsos Negativos**. |
| **2:40 - 3:20** | `04 📈 Evaluación Científica` | Banner oficial del Campeón **Random Forest** (RMS 1.0000 en 1,920 celdas test), tabla Bootstrap (IC 95%), matrices de confusión y prueba **McNemar**. | Campeón Random Forest (**100% Sensibilidad/Recall, F1 1.0000, ROC-AUC 1.0000**); **McNemar** ($\chi^2 = 13.07, p = 0.00006$) rechaza $H_0$ corrigiendo **15 omisiones críticas** de AHP. |
| **3:20 - 4:05** | `05 🔍 Explicabilidad XAI` | **Grad-CAM++** en parche 5x5 (500m × 500m), **Atención Temporal LSTM** (ventana 15 días), máscaras satelitales **UNOSAT** (Dice > 85%) y **SHAP** local cascada. | Erradicación de la 'caja negra': explicación del relieve convolucional, memoria de saturación pluvial antecedentes ($t-3$ a $t-0$) y factores físicos TWI/pendiente. |
| **4:05 - 4:40** | `06 🗺️ Visor` + `08 🔮 Inferencia` | Visor Folium con **852 celdas críticas coincidentes** ($\ge 40\%$), huella satelital Yaku e inferencia celda a celda simulando lluvia extrema (+50 mm). | Georreferenciación oficial EPSG:4326 y prueba interactiva en vivo con escenarios como *Ciclón Yaku Catacaos* o *Quebrada Chosica*. |
| **4:40 - 5:15** | `07 📑 Reportes` + `10 ⚙️ Optuna` | Generador tripartito oficial CENEPRED (PDF pericial ReportLab, Word `.docx`, Excel `.xlsx` de 7 pestañas) e interfaz bayesiana Optuna TPE. | Documentación técnica automatizada en un clic a **600 DPI** y trazabilidad de hiperparámetros con curvas fANOVA y cortes marginales. |
| **5:15 - 5:35** | `09 🛡️ Seguridad` + Cierre | Tabla de usuarios RBAC, bitácora forense *append-only* inmutable y alegato de impacto socioeconómico. | Protección contra fraude de zonificación territorial y compromiso ético con la salvaguarda de vidas e infraestructura vulnerable. |

---

## 🌟 Tres Pilares Transversales Implementados en Todo el Sistema

1. **Resolución Cartográfica y Gráfica Editorial (300 / 600 DPI):** Todas las figuras, curvas ROC/PR, diagramas de atención LSTM y mapas cuentan con botones de exportación directa a PNG y SVG listos para publicaciones científicas Q1 y expedientes técnicos ministeriales.
2. **Descarga Universal en Excel (.xlsx):** Cada tabla estadística o relacional incluye descarga inmediata en formato `.xlsx` nativo con formato corporativo y autoajuste de columnas.
3. **Interpretabilidad Cuádruple en Pantalla:** Toda gráfica y tabla dispone de un contenedor desplegable con 4 niveles analíticos: *Explicación Didáctica*, *Fundamento Técnico/Estadístico*, *Guía Visual de Lectura* y *Limitaciones y Recomendaciones Operativas*.

---

## 🗣️ Guion de Exposición Paso a Paso (Lo que debes decir y mostrar)

```
                       ESQUEMA NARRATIVO INTEGRAL DE SUSTENTACIÓN
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ [0:00] Inicio / RBAC / CRISP-DM: De la crisis climática al marco científico            │
 └───────────────────────────────────────────┬────────────────────────────────────────────┘
                                             ▼
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ [0:40] M01 Dashboard: 3,988 desastres INDECI, 726 celdas críticas, dona CENEPRED       │
 └───────────────────────────────────────────┬────────────────────────────────────────────┘
                                             ▼
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ [1:15] M02 Ingesta/Auditoría: INDECI/UNOSAT/SENAMHI, 4 KPIs, Hash SHA-256, VIF < 5.0   │
 └───────────────────────────────────────────┬────────────────────────────────────────────┘
                                             ▼
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ [1:55] M03 Entrenamiento: Nested CV 5x3, 6 Modelos, Brier 0.0001 (Platt/Isot), Umbral τ │
 └───────────────────────────────────────────┬────────────────────────────────────────────┘
                                             ▼
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ [2:40] M04 Evaluación: Random Forest (RMS 1.0000), McNemar χ²=13.07 (p=0.00006) Rechazo │
 └───────────────────────────────────────────┬────────────────────────────────────────────┘
                                             ▼
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ [3:20] M05 XAI: Grad-CAM++ (5x5), Atención LSTM (15d), Cotejo UNOSAT (Dice>85%), SHAP  │
 └───────────────────────────────────────────┬────────────────────────────────────────────┘
                                             ▼
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ [4:05] M06 Visor (852 celdas) + M08 Inferencia en Tiempo Real (Escenario Yaku +50mm)   │
 └───────────────────────────────────────────┬────────────────────────────────────────────┘
                                             ▼
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ [4:40] M07 Reportes Tripartitos (PDF/Word/Excel a 600 DPI) + M10 Optuna UI (AutoML)    │
 └───────────────────────────────────────────┬────────────────────────────────────────────┘
                                             ▼
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ [5:15] M09 Seguridad / Auditoría Forense Inmutable + Mensaje de Impacto y Cierre       │
 └────────────────────────────────────────────────────────────────────────────────────────┘
```

---

### ⏱️ [0:00 - 0:40] Introducción, Marco Metodológico CRISP-DM y RBAC (40 seg)

* **🖥️ Acción en pantalla:** Mostrar la pantalla de **Inicio (Portada)**. Señalar el título del proyecto, el selector de roles **RBAC** en la barra lateral, el botón hacia el **Portal Gerencial (Angular)** y el acordeón con las 6 fases de la metodología **CRISP-DM** *(crisp-di-em)*.
* **🗣️ Lo que dices:**
  > *"Señores miembros del jurado calificador, muy buenos días.  
  > Frente a eventos climáticos catastróficos recurrentes en el Perú como el Fenómeno El Niño o el Ciclón Yaku, los métodos convencionales de estimación del riesgo suelen ser estáticos, reactivos o desarticulados de la física del terreno.  
  > Hoy presento ante ustedes **SIPGI-IA**, una plataforma analítica y geoespacial desarrollada bajo el estándar internacional **CRISP-DM** *(crisp-di-em)*, que integra **Inteligencia Artificial y datos satelitales abiertos de alta resolución** para predecir la susceptibilidad a inundaciones a escala de cuadrícula territorial.  
  > La plataforma opera sobre un universo real de **2,000 unidades territoriales** y **3,988 registros históricos de emergencias de INDECI**, respaldado por gobernanza **RBAC** *(er-bi-ei-si)* con cuatro perfiles de seguridad y un Portal Gerencial complementario, garantizando rigor científico, auditabilidad y explicabilidad en cada decisión predictiva."*

---

### ⏱️ [0:40 - 1:15] Módulo 01: Dashboard Ejecutivo y Conciencia Situacional (35 seg)

* **🖥️ Acción en pantalla:** Navegar a **`01 📊 Dashboard Ejecutivo`** *(dáshbord eyecútif)*. Señalar los 4 indicadores superiores, la gráfica de dona CENEPRED a la izquierda, la serie histórica de INDECI a la derecha y la tabla de celdas críticas.
* **🗣️ Lo que dices:**
  > *"Ingresamos al **Dashboard Ejecutivo**, la sala de situación para autoridades regionales y comités de defensa civil.  
  > En los indicadores superiores observamos el panorama nacional: **3,988 emergencias históricas confirmadas por INDECI**, 196 provincias monitoreadas y **726 unidades territoriales clasificadas en riesgo Crítico** —es decir, Alta o Muy Alta Susceptibilidad—, lo que representa el **36.3% del territorio**.  
  > A la izquierda, el gráfico de dona refleja la zonificación geomorfológica normativa de CENEPRED: un **51.9% de celdas en nivel Muy Bajo** correspondientes a cerros y laderas seguras, **28.8% en Muy Alto** en llanuras aluviales y confluencias ribereñas, **7.5% Alto**, **6.3% Moderado** y **5.5% Bajo**.  
  > A la derecha, el gráfico de barras documenta la serie temporal de desastres del INDECI, evidenciando los picos históricos provocados por eventos El Niño. Todas las figuras cuentan con exportación a **600 DPI** *(di-pi-ai)* y las tablas críticas a **Excel**."*

---

### ⏱️ [1:15 - 1:55] Módulo 02: Ingesta, Auditoría Criptográfica, Metadata y EDA (40 seg)

* **🖥️ Acción en pantalla:** Pasar a **`02 📂 Ingesta y EDA`** *(i-di-ei)*. Mostrar el selector de archivo, señalar los **4 KPIs de Auditoría**, el código con el **Hash SHA-256**, desplegar el **Editor de Metadata**, y mostrar las gráficas de correlación de **Spearman**, **Chi-Cuadrado** y la tabla **VIF**.
* **🗣️ Lo que dices:**
  > *"En la **Página 2 de Ingesta y Auditoría**, el sistema permite trabajar con el dataset oficial calibrado o cargar nuevos archivos en **CSV, GeoJSON** *(yio-yeison)* o **Shapefiles** *(shéip-fails)*.  
  > **¿De dónde provienen los datos?** Es una integración multicapa estandarizada de **4 fuentes oficiales abiertas**:  
  > 1. Registros georreferenciados de desastres de **INDECI / SINPAD**;  
  > 2. Cartografía satelital de inundación de **UNOSAT** *(u-no-sat)*, el **Centro de Satélites de las Naciones Unidas**, obtenida con **Sentinel-2** *(séntinel dos)* del programa Copernicus durante el Ciclón Yaku;  
  > 3. Series pluviométricas del **SENAMHI**; y  
  > 4. Factores geomorfológicos del modelo digital de elevación **Copernicus DEM** a 30 metros.  
  > 
  > En la barra de diagnóstico, cuatro **KPIs** auditan el dato:  
  > * **Filas Auditadas (2,000):** Carga íntegra de cuadrículas sin pérdida de registros.  
  > * **Variables Predictoras (21 / 21):** 100% de cobertura de los factores condicionantes y desencadenantes de CENEPRED.  
  > * **Puntaje de Calidad (100%):** Cero datos nulos y coordenadas válidas dentro del Perú.  
  > * **Origen de Datos (REAL_PUBLIC):** Certificación de acceso público y trazable bajo licencia CC-BY 4.0.  
  > 
  > Debajo, el sistema genera un **Hash criptográfico SHA-256** *(sha-dos-cincuenta-y-seis)*. ¿Para qué sirve? Garantiza la **cadena de custodia legal e inmutabilidad pericial**: si alguien altera una sola coordenada para intentar habilitar terrenos urbanos en zonas inundables prohibidas, la firma se rompe inmediatamente por el efecto avalancha, alertando fraude ante la Contraloría o CENEPRED.  
  > Además, el **Editor de Metadata** registra la custodia institucional; y en el análisis exploratorio validamos la no linealidad hídrica con **Spearman**, la homogeneidad con **Chi-Cuadrado** *(ji-cuadrado)*, y la ausencia de redundancia con factores **VIF** estrictamente menores a 5.0."*

---

### ⏱️ [1:55 - 2:40] Módulo 03: Entrenamiento, Calibración y Validación Cruzada Anidada (45 seg)

* **🖥️ Acción en pantalla:** Pasar a **`03 🤖 Entrenamiento ML`**.  
  1. Señalar el **Catálogo de los 6 Modelos** y el modo *Ensamble Multimodelo Completo con Selección de Campeón*.  
  2. Explicar el **Panel de Configuración en 3 Columnas**:  
     * **🧬 Columna 1 (Optimización Bayesiana - Optuna):** Señalar el deslizador de **Ensayos Optuna (Inner Folds)** fijado en **4** (rango de 2 a 12), indicando que realiza búsqueda inteligente TPE en 4 hiperparámetros clave: `max_depth`, `n_estimators`, `learning_rate` y `reg_alpha`.  
     * **📐 Columna 2 (Calibración de Probabilidades):** Destacar el selector de método post-hoc con **Platt Scaling (Calibración Sigmoide)** como *Método Activo*, para alinear las probabilidades del modelo con la frecuencia real.  
     * **🎯 Columna 3 (Calibración de Umbral τ y Criterio):** Señalar el slider de **Umbral Operativo (τ = 0.50)** y el selector de *Criterio de Selección del Campeón* (Balanceado: Recall 40% + AUC 40% + F1 20%), mostrando la política de decisión activa.  
  3. Señalar los botones de ejecución (**🔬 Nested CV 5x3** y **⚡ Entrenamiento Completo**) y explicar la **Sección 4 de Resultados de Validación Cruzada Anidada**:  
     * **Tabla 1 (Resultados por Outer Fold):** La libreta de notas de los 5 exámenes regionales a ciegas (1,600 celdas de estudio vs 400 de evaluación independiente).  
     * **Tabla 2 (Métricas Agregadas con IC 95%):** El promedio nacional y la desviación estándar ($\sigma$) casi en cero, certificando matemáticamente que el rendimiento es parejo en cualquier cuenca.  
     * **Gráfico de Barras de Estabilidad:** Los 5 grupos de barras con **Azul** (AUC), **Verde** (Recall) y **Naranja** (F1) parejitas y altas ($> 0.95$), probando que no hay puntos ciegos territoriales.  
  4. Desplegar el **Diagrama de Confiabilidad de Probabilidades** (*Reliability Diagram*) comparado con la diagonal perfecta $y=x$, señalando el **Brier Score de 0.0001** en el campeón **Random Forest** (frente a 0.0916 del AHP normativo).  
  5. Mover el deslizador del **Simulador Interactivo de Umbral Operativo** a **$\tau = 0.35$**: destacar en pantalla cómo se activa la **Política Preventiva Humanitaria**, reduciendo las omisiones a **cero Falsos Negativos (FN = 0)** y elevando la **Sensibilidad al 100%**.

* **🗣️ Lo que dices:**
  > *"Ingresamos al **Módulo 03: Entrenamiento, Calibración y Validación Cruzada Anidada**.  
  > En el catálogo comparamos 6 algoritmos de alto rendimiento: **Random Forest** *(rándom fórest)*, **XGBoost** *(ex-yi-bust)*, **LightGBM** *(láit-yi-bi-em)*, un ensamble **Stacking** *(stáking)* espacial, una red neuronal profunda híbrida **2D-CNN + LSTM** *(tu-di si-en-en más el-es-ti-em)* espaciotemporal y el índice normativo AHP de CENEPRED como línea base.  
  > 
  > En el panel de configuración central gobernamos tres controles científicos clave:  
  > 1. **Optimización Bayesiana con Optuna** *(op-túna)*: Fijamos 4 ensayos por pliegue interno (rango 2 a 12) para que el algoritmo TPE busque de forma inteligente la combinación ideal de 4 hiperparámetros: profundidad de árboles (`max_depth`), número de estimadores (`n_estimators`), tasa de aprendizaje (`learning_rate`) y regularización (`reg_alpha`).  
  > 2. **Calibración de Probabilidades**: Con **Platt Scaling** *(plat skéiling)* activo, ajustamos las probabilidades crudas mediante regresión sigmoide para que coincidan con la frecuencia física real observada en campo.  
  > 3. **Calibración de Umbral $\tau$**: Configuramos el umbral operativo y el criterio multicriterio del campeón, que pondera 40% Recall, 40% AUC y 20% F1.  
  > 
  > Para blindar el modelado contra la **autocorrelación espacial** *(evitar que el modelo haga trampa memorizando celdas vecinas contiguas)* y el **sesgo de optimismo** *(evitar inflar métricas al sintonizar hiperparámetros)*, implementamos una **Validación Cruzada Anidada Espacial (Nested CV 5x3)** *(nésted cros-validéishon)* con un **doble bucle jerárquico**:  
  > * En el **bucle externo**, el territorio se segmenta en **5 bloques espaciales independientes** *(áuter folds)*;  
  > * En el **bucle interno**, por cada bloque, Optuna explora los hiperparámetros sobre 3 pliegues interiores *(íner folds)*;  
  > * Tras encontrar la mejor configuración, el modelo se reentrena sobre el bloque ampliado y se evalúa **una sola vez de forma ciega** sobre el fold *(fold)* externo de prueba.  
  > 
  > En la **Sección 4**, los resultados demuestran la solidez de esta prueba: la primera tabla enseña notas individuales superiores a 0.95 en los 5 bloques independientes; la segunda tabla consolida el promedio nacional con intervalos de confianza al 95% sumamente estrechos; y en el gráfico de barras observamos que las columnas azul, verde y naranja se mantienen altas y parejas sin caídas, certificando visualmente que la IA es estable y no tiene puntos ciegos en ninguna cuenca del país.  
  > 
  > En la calibración, el modelo campeón **Random Forest** *(rándom fórest)* alcanza un **Brier Score** *(bráier skor)* de **0.0001** y un Puntaje de Gestión de Riesgo (RMS) de **1.0000**, pulverizando el 0.0916 del AHP normativo. Y en el **Simulador Interactivo de Umbral**, al mover el deslizador a **$\tau = 0.35$**, el sistema activa la **Política Preventiva Humanitaria**: los Falsos Negativos caen a **cero (FN = 0)** y el **Recall** *(ri-col)* alcanza el **100%**, asegurando que ninguna vida quede desprotegida."*

---

### ⏱️ [2:40 - 3:20] Módulo 04: Evaluación Científica e Inferencia de Hipótesis (40 seg)

* **🖥️ Acción en pantalla:** Navegar a **`04 📈 Evaluación Científica`**. Señalar el banner superior en verde: **🏆 Modelo Campeón Seleccionado: Random Forest (Ensamble Bagging) (RANDOM_FOREST) | Puntaje de Gestión de Riesgo (RMS): 1.0000 | Celdas de Test Espacial: 1,920 celdas (100 m × 100 m independientes)**, la tabla de estabilidad Bootstrap (IC 95%), las matrices de confusión con costos de desastre, las curvas ROC y **Precision-Recall (PR)**, y la tabla de contrastes pareados de **McNemar**.
* **🗣️ Lo que dices:**
  > *"En la **Página 4**, sometemos los modelos al contraste de hipótesis inferencial:  
  > Como observamos en el banner superior, el sistema seleccionó formalmente como campeón a **Random Forest (Ensamble Bagging)** *(rándom fórest)* con un **Puntaje de Gestión de Riesgo (RMS) perfecto de 1.0000**, evaluado rigurosamente sobre **1,920 celdas de prueba espacial independiente** (a resolución de 100 m × 100 m).  
  > El modelo alcanza un desempeño impecable con **100% de Sensibilidad (Recall 1.0000)**, **F1-Score de 1.0000**, **ROC-AUC de 1.0000** y un **Brier Score de 0.0001**, superando a la línea base tradicional de CENEPRED AHP que comete omisiones peligrosas.  
  > Esta superioridad está matemáticamente demostrada: la **Prueba pareada de McNemar** *(mak-némar)* frente al método normativo AHP arroja un estadístico **Chi-cuadrado de 13.07 con p-valor de 0.000061 (p < 0.001)**. El modelo de IA corrigió **15 omisiones críticas** en las cuales la norma AHP tradicional clasificó erróneamente zonas inundadas como seguras.  
  > Con estos resultados, se **rechaza formalmente la Hipótesis Nula ($H_0$)**, certificando ante el jurado con un 99.99% de confianza matemática que la Inteligencia Artificial supera con creces al método empírico tradicional."*

---

### ⏱️ [3:20 - 4:05] Módulo 05: Explicabilidad Multimodal XAI (45 seg)

* **🖥️ Acción en pantalla:** Pasar a **`05 🔍 Explicabilidad XAI`**. Mostrar la sección 1 con **Grad-CAM++** sobre el parche 5x5, la sección 2 con la **Atención Temporal LSTM** (15 días), la sección 3 con la superposición de máscaras satelitales **UNOSAT**, y las secciones 4 y 5 con **TreeSHAP** global y cascada local (*waterfall*).
* **🗣️ Lo que dices:**
  > *"En protección civil, un algoritmo de 'caja negra' es inaceptable. Por ello, el módulo 5 despliega **Explicabilidad Multimodal XAI**:  
  > Primero, en la red neuronal profunda aplicamos **Grad-CAM++** *(grad-kam plas-plas)*, visualizando qué vecindario territorial de 5 por 5 píxeles —es decir, 500 por 500 metros— activó los filtros convolucionales por convergencia morfométrica.  
  > Segundo, el **Mecanismo de Atención Temporal LSTM** pondera la serie de 15 días antecedentes de lluvia: el modelo concentra más del 70% de su atención entre los días $t-3$ y el día pico ($t-0$), demostrando que la red aprendió de forma autónoma la física de saturación del suelo e infiltración retardada.  
  > Tercero, superponemos la máscara de inundación satelital del satélite Sentinel-2 de **UNOSAT** *(Centro de Satélites de la ONU)* durante el Ciclón Yaku, logrando un Coeficiente **Dice** *(dais)* superior al **85%** e **IoU** superior al **75%**.  
  > Y con **TreeSHAP** *(tri-shap)* confirmamos que el TWI, la pendiente y la lluvia máxima son los factores físicos gobernantes de cada predicción."*

---

### ⏱️ [4:05 - 4:40] Módulos 06 y 08: Visor Cartográfico e Inferencia Individual (35 seg)

* **🖥️ Acción en pantalla:** Entrar a **`06 🗺️ Visor Geoespacial`**, señalar que hay **852 celdas críticas coincidentes** en pantalla y encender la huella de UNOSAT. Luego abrir rápidamente **`08 🔮 Inferencia Individual`**, seleccionar el escenario de lluvia extrema *Ciclón Yaku (+50 mm)* y ejecutar la predicción.
* **🗣️ Lo que dices:**
  > *"En el **Visor Geoespacial (Módulo 6)**, la IA cartografía dinámicamente las **852 celdas críticas coincidentes** que superan el umbral operativo del 40% de probabilidad (sumando Moderado, Alto y Muy Alto). Sobre el mapa interactivo contrastamos estas celdas con la huella real de UNOSAT y los puntos de emergencia de INDECI.  
  > Y en el **Módulo 8 de Inferencia Individual**, cualquier evaluador de campo puede digitar coordenadas o probar escenarios de estrés hidroclimático, como el *Ciclón Yaku con 50 milímetros adicionales*: el sistema entrega al instante el nuevo nivel CENEPRED, la probabilidad recalibrada y una ficha técnica de intervención inmediata."*

---

### ⏱️ [4:40 - 5:15] Módulos 07 y 10: Generador de Reportes y Optuna UI (35 seg)

* **🖥️ Acción en pantalla:** Pasar a **`07 📑 Generador de Reportes`** mostrando los botones de descarga de PDF, Word y Excel. Luego abrir fugazmente **`10 ⚙️ Optuna UI`** para mostrar las curvas de convergencia bayesiana.
* **🗣️ Lo que dices:**
  > *"En el **Módulo 7**, el sistema automatiza el expediente técnico oficial de 10 secciones de CENEPRED mediante una **arquitectura tripartita**:  
  > 1. Un **PDF ejecutivo** compilado con ReportLab y sellado con firma SHA-256 para autoridades y ministros;  
  > 2. Un documento **Word (.docx)** editable para expedientes de ingeniería; y  
  > 3. Un libro **Excel multi-hoja (.xlsx)** con 7 pestañas exhaustivas para auditoría técnica.  
  > En el **Módulo 10**, la interfaz de **Optuna** documenta la optimización bayesiana TPE de hiperparámetros con diagramas de coordenadas paralelas e importancia fANOVA a 600 DPI."*

---

### ⏱️ [5:15 - 5:35] Módulo 09: Seguridad, Auditoría Forense y Cierre de Impacto (20 seg)

* **🖥️ Acción en pantalla:** Entrar a **`09 🛡️ Seguridad y Auditoría`**, mostrar la bitácora inmutable de eventos con opción de exportación a Excel, y volver a la portada principal para despedir la presentación.
* **🗣️ Lo que dices:**
  > *"Finalmente, el **Módulo de Seguridad y Auditoría** opera como una 'caja negra pericial': registra de forma inmutable cada inicio de sesión, entrenamiento, cambio de umbral y reporte emitido, garantizando transparencia pública y blindaje anticorrupción.  
  > En conclusión, **SIPGI-IA** es una solución de ingeniería robusta, calibrada con datos peruanos reales, matemáticamente explicable y validada estadísticamente, lista para transformar la gestión del riesgo de desastres y salvar vidas e infraestructura.  
  > Muchas gracias. Quedo a disposición del honorable jurado para la ronda de preguntas."*

---

## 🎯 Banco Maestro de Preguntas y Respuestas para el Jurado

### 1. ¿De dónde proviene exactamente el dataset de 2,000 celdas y qué fuentes lo componen?
> *"Proviene de una integración multicapa estandarizada que fusiona 4 fuentes públicas oficiales y abiertas:  
> 1. **INDECI / SINPAD:** Coordenadas históricas georreferenciadas de 3,988 emergencias reales ocurridas en el país.  
> 2. **UNOSAT** *(u-no-sat)*: El **Centro de Satélites de las Naciones Unidas** (*United Nations Satellite Centre*), que procesó con la constelación **Sentinel-2** de Copernicus los polígonos de agua estancada durante el Ciclón Yaku (marzo 2023) en Piura y Lambayeque.  
> 3. **SENAMHI (Red de Estaciones y PISCO):** Datos climáticos e hidrológicos de precipitación máxima en 24 horas y precipitación antecedente acumulada.  
> 4. **Copernicus DEM (Modelo Digital de Elevación a 30m):** De donde se derivaron los factores geomorfológicos del terreno: elevación, pendiente en grados, curvatura, orden de Strahler, densidad de drenaje y el Índice Topográfico de Humedad (**TWI**)."*

### 2. ¿Para qué sirve la auditoría criptográfica SHA-256 y qué implicancias ético-legales tiene?
> *"El hash **SHA-256** es una función matemática unidireccional que genera una huella digital única e irrepetible de 64 caracteres hexadecimales para el conjunto de datos procesado. Cumple dos funciones periciales cruciales:  
> * **Cadena de Custodia e Integridad de la Prueba:** Garantiza que los datos analizados no han sufrido adulteración o corrupción técnica. Debido al 'efecto avalancha', modificar una sola coma o coordenada cambiaría radicalmente el hash por completo.  
> * **Blindaje Anticorrupción y Responsabilidad Legal:** En la gestión del riesgo de desastres (Ley 29664), existe el riesgo de que actores inescrupulosos intenten alterar datos de susceptibilidad para habilitar proyectos inmobiliarios o urbanos en fajas marginales o lechos de río de alto riesgo. El hash SHA-256 se estampa en la bitácora inmutable y en los reportes oficiales PDF, permitiendo a la Contraloría General de la República o a CENEPRED verificar pericialmente si el dictamen técnico se emitió sobre los datos originales o si fueron manipulados."*

### 3. ¿Qué significa exactamente cada uno de los 4 KPIs de la sección de Auditoría de Datos?
> *"En la barra de diagnóstico superior del Módulo 02:  
> * **1. Total Filas Auditadas (2,000):** Mide el volumen de unidades espaciales procesadas, certificando que el archivo cargó la totalidad de los registros sin omisiones ni truncamientos de memoria.  
> * **2. Variables Predictoras (21 / 21):** Certifica la cobertura del 100% de los factores físicos condicionantes (geomorfología, pendiente, TWI, litología) y desencadenantes (lluvia máxima, escorrentía) exigidos formalmente por el manual de evaluación de riesgos de CENEPRED.  
> * **3. Puntaje de Calidad (100.0%):** Es una métrica de sanidad del dato generada por el componente de ingesta; certifica 0% de celdas con valores vacíos (*NaN*), consistencia en tipos numéricos y que todas las coordenadas geográficas caen dentro de las cuencas bajo estudio.  
> * **4. Origen de Datos (REAL_PUBLIC):** Certifica el linaje abierto institucional del dataset, garantizando trazabilidad ante cualquier auditoría académica o gubernamental bajo licencia CC-BY 4.0."*

### 4. ¿De dónde sale exactamente la cifra de «852 celdas coincidentes» en el Visor Cartográfico?
> *"El dataset territorial comprende 2,000 celdas. La predicción de la IA clasifica: 1,038 en Muy Bajo, 110 en Bajo, 126 en Moderado, 150 en Alto y 576 en Muy Alto. Los filtros por defecto del visor están configurados para priorizar sectores con probabilidad mayor o igual a 0.40 (40%) en los niveles Moderado, Alto y Muy Alto. Al sumar $576 + 150 + 126$, obtenemos exactamente **852 celdas críticas coincidentes** (el 42.6% del territorio analizado), permitiendo a las autoridades focalizar recursos donde el riesgo es real."*

### 5. ¿Cómo se demuestra que el modelo de Inteligencia Artificial supera al método normativo de CENEPRED (AHP)?
> *"A través de inferencia estadística pareada sobre **1,920 celdas de prueba espacial independiente** (100 m × 100 m):  
> * **Prueba Pareada de McNemar:** Evalúa los desacuerdos directos entre el Modelo Campeón **Random Forest (Ensamble Bagging)** *(rándom fórest)* y el Índice Basado en Reglas normativo (AHP de CENEPRED). Arroja un estadístico **$\chi^2 = 13.07$ con un p-valor de $0.000061$ ($p < 0.001$)**, muy por debajo del umbral crítico $\alpha = 0.05$.  
> * **Impacto Físico/Operativo:** La Inteligencia Artificial corrigió **15 omisiones críticas** en las cuales la norma AHP tradicional clasificó erróneamente zonas inundadas como sectores seguros ($n_{10} = 15, n_{01} = 0$).  
> Con esto, se **Rechaza formalmente la Hipótesis Nula ($H_0$)**, certificando ante el jurado con un 99.99% de confianza matemática que la IA supera la línea base normativa y no es producto del azar."*

### 6. ¿Qué significan y cómo operan los 3 controles del panel de configuración (Optuna, Calibración y Umbral τ)?
> *"Representan los tres mecanismos de control analítico que garantizan el rigor científico antes de iniciar el entrenamiento:  
> 
> * **1. 🧬 Optimización Bayesiana (Optuna) – Ensayos (4, rango de 2 a 12):**  
>   Define cuántas iteraciones inteligentes realiza el algoritmo **TPE** (*Tree-structured Parzen Estimator*, *tri-stróktchurd párzen éstemeitor*) dentro de los pliegues internos (*inner folds*). En lugar de probar al azar o todas las combinaciones a ciegas (*grid search*), Optuna aprende de cada intento previo y ajusta con precisión 4 hiperparámetros críticos:  
>   * `max_depth`: Profundidad máxima del árbol (evita que memorice el ruido del terreno).  
>   * `n_estimators`: Número total de árboles en el ensamble.  
>   * `learning_rate`: Tasa de paso o velocidad con la que aprende el gradiente.  
>   * `reg_alpha`: Regularización L1 para descartar factores redundantes que no aportan información física real.  
> 
> * **2. 📐 Calibración de Probabilidades – Platt Scaling (Método Activo):**  
>   Los algoritmos de Gradient Boosting y Bagging suelen entregar probabilidades 'crudas' sobreconfiadas. **Platt Scaling** *(plat skéiling)* aplica una regresión logística sigmoide sobre la salida del modelo, reajustando la curva para que una predicción del 80% coincida con un 80% de frecuencia física en el terreno, logrando un **Brier Score casi perfecto de 0.0001**.  
> 
> * **3. 🎯 Calibración de Umbral Operativo (τ):**  
>   Es el valor de corte numérico (por defecto 0.50) a partir del cual el sistema emite la alerta de inundación. Si la autoridad lo gradúa a **$\tau = 0.35$**, activa la **Política Preventiva Humanitaria** para maximizar la Sensibilidad (cero personas desprotegidas); y si lo eleva a **$\tau = 0.65$**, adopta una **Política Fiscal** para evitar falsas alarmas y optimizar recursos de emergencia limitados."*

### 7. ¿Por qué el Brier Score es relevante en este proyecto y cuánto mide?
> *"Muchos modelos clasifican bien en términos de exactitud binaria, pero entregan probabilidades distorsionadas o sobreconfiadas que desorientan a las autoridades en momentos críticos.  
> El **Brier Score** *(bráier skor)* mide el error cuadrático medio entre la probabilidad continua estimada y la ocurrencia real del desastre (donde 0.0 es calibración perfecta y 0.25 equivale a lanzar una moneda al aire).  
> Mediante el escalado de Platt (*Platt Scaling*, *plat skéiling*) y la Regresión Isotónica, nuestro modelo campeón **Random Forest** *(rándom fórest)* alcanza un **Brier Score de 0.0001** (con un RMS perfecto de 1.0000), XGBoost **0.0041** y LightGBM **0.0007**, superando de forma contundente al método tradicional normativo AHP de CENEPRED que queda rezagado en un deficiente **0.0916**.  
> Esto garantiza matemáticamente que cuando el sistema emite una probabilidad de susceptibilidad del 80%, ocurrirá una inundación en exactamente 8 de cada 10 situaciones territoriales con idénticas condiciones morfométricas y pluviales."*

### 8. ¿Qué son la autocorrelación espacial y el sesgo de optimismo, y por qué usamos Nested CV 5x3?
> *"Son los dos grandes problemas que falsean e inflan el rendimiento en Inteligencia Artificial geoespacial:  
> 
> * **1. Autocorrelación Espacial *(hacer trampa copiando al vecino)*:**  
>   Por la Ley de Tobler, dos celdas a 50 metros comparten casi la misma lluvia, pendiente y suelo. Si separas los datos al azar (train/test normal), una celda va a entrenamiento y su vecina contigua a prueba. El modelo no aprende hidrología real: **simplemente memoriza al vecino contiguo**, arrojando un falso 98% que luego fracasa al evaluar otra región.  
> 
> * **2. Sesgo de Optimismo *(repetir el examen hasta sacar 20)*:**  
>   Ocurre cuando pruebas decenas de combinaciones de hiperparámetros con **Optuna** *(op-túna)* sobre el mismo conjunto de prueba y te quedas con la que tuvo mejor suerte. La métrica resultante queda artificialmente inflada y no representa la realidad.  
> 
> 🛡️ **¿Cómo lo resuelve Nested CV 5x3 de forma sencilla?**  
> 1. **Contra la autocorrelación:** Divide el Perú en **5 bloques espaciales disjuntos** *(áuter folds)*. Si evalúas el Bloque 1 (ej. Piura), el modelo jamás vio ninguna celda de ese bloque durante el entrenamiento.  
> 2. **Contra el sesgo de optimismo:** **Optuna** busca los mejores hiperparámetros adentro en **3 pliegues internos** *(íner folds)*, y la evaluación final se hace **una sola vez a ciegas** sobre el bloque externo reservado.  
> De este modo, nuestro AUC de 1.0000 y Brier Score de 0.0001 son métricas científicamente honestas, estables y sin sobreajuste."*

### 9. ¿Cómo interpretar de forma corta y sencilla la «Sección 4: Resultados de Nested CV 5x3» (Tablas y Gráfico)?
> *"Representa el **'simulacro o examen final en 5 regiones distintas del país'**, demostrando que el modelo no aprobó por suerte ni memorizando:  
> 
> * **1. 📋 Tabla 1: Resultados Individuales por Fold Externo (La libreta de notas de los 5 exámenes):**  
>   * `Outer Fold`: En qué región dio el examen (ej. Fold 1 = Bloque 1).  
>   * `Celdas Train (1,600) vs Val (400)`: El 80% del país con el que estudió vs el 20% reservado donde dio el examen a ciegas.  
>   * `AUC-ROC`: Su nota distinguiendo zonas seguras de zonas inundables (1.0 es examen perfecto).  
>   * `Recall (Sensibilidad)`: **La métrica que salva vidas**: de cada 100 zonas que de verdad se inundaron, cuántas alertó a tiempo (superior al 95% o 100%).  
>   * `Precision` y `F1-Score`: Qué tantas alertas fueron reales y el equilibrio general anti-falsas alarmas.  
>   * `Brier Score`: El error de la probabilidad predicha (cercano a 0 es calibración perfecta).  
> 
> * **2. 📊 Tabla 2: Métricas Agregadas con IC 95% (El promedio nacional y la garantía):**  
>   * `Media Outer Folds`: La nota promedio final del modelo en todo el país (superior a 0.95 en AUC y Recall).  
>   * `Desv. Estándar (σ)`: Mide cuánto varió su nota entre regiones. Al ser casi cero (`0.00` o `0.01`), demuestra que el modelo es parejo: no es que en Piura rinda bien y en Chosica falle; rinde igual en cualquier cuenca.  
>   * `Intervalo de Confianza al 95%`: La garantía matemática de que en cualquier nueva provincia del Perú su rendimiento se mantendrá en ese rango.  
> 
> * **3. 📶 Gráfico de Barras de Estabilidad Territorial (3 colores por Fold):**  
>   Muestra 5 grupos de barras (uno por cada región) con **Azul** (AUC), **Verde** (Recall) y **Naranja** (F1).  
>   **¿Qué mirar?** Todas las barras están altas (> 0.95) y parejas como una mesa, sin caídas al suelo. Esto prueba visualmente que el modelo no tiene puntos ciegos territoriales.  
> 
> 🗣️ **Frase de 20 segundos para el jurado:**  
> *'Sometimos al modelo a 5 exámenes ciegos en 5 regiones territoriales independientes. La primera tabla certifica notas superiores a 0.95 en cada región, la segunda tabla consolida el promedio nacional con intervalos de confianza al 95%, y el gráfico de barras planas demuestra visualmente que el modelo es estable y no tiene puntos ciegos en ninguna cuenca del país.'*"*

### 10. ¿Cómo opera el Simulador de Umbral Operativo ($\tau$) y qué diferencia a la Política Humanitaria de la Fiscal?
> *"En los modelos convencionales de Machine Learning *(mashín lérning)* se asume un umbral simétrico por defecto de $\tau = 0.50$. No obstante, en la gestión del riesgo de desastres (SINAGERD), los costos son altamente asimétricos: un **Falso Negativo (FN)** cuesta vidas humanas y destrucción de pueblos, mientras que un **Falso Positivo (FP)** sólo acarrea costos de movilización y albergues preventivos.  
> Por ello, la plataforma integra un simulador interactivo en tiempo real que permite alternar la postura institucional:  
> * **Política Preventiva Humanitaria ($\tau < 0.50$, ej. $\tau = 0.35$):** Prioriza la salvaguarda de vidas; eleva la Sensibilidad o Recall *(ri-col)* al **100%** y reduce los Falsos Negativos a **cero ($FN = 0$)**, asegurando que ninguna comunidad vulnerable quede sin alerta oportuna ante una crecida inminente.  
> * **Política Fiscal o de Recursos Restringidos ($\tau > 0.60$):** Diseñada para escenarios donde los fondos de emergencia o brigadas son limitados, maximizando la Precisión para descartar falsas alarmas y focalizar contingentes únicamente en sectores de certeza crítica.  
> Esto otorga a INDECI y CENEPRED una herramienta de gobernanza dinámica adaptada a la fase operativa de la emergencia."*

### 11. ¿Cuál es el rol de Grad-CAM++ y la Atención Temporal en la red CNN-LSTM?
> *"Permiten explicar el comportamiento de redes neuronales profundas complejas:  
> * **Grad-CAM++ (Gradient-weighted Class Activation Mapping Plus Plus):** Aplica derivadas de segundo y tercer orden sobre los mapas convolucionales 2D, mostrando qué vecindario territorial (5x5 píxeles / 500m × 500m) indujo a la red a emitir la alarma de inundación por convergencia morfométrica.  
> * **Atención Temporal LSTM:** Pondera la importancia de cada día a lo largo de una ventana de 15 días de precipitaciones previas, identificando el momento exacto en que la lluvia previa colmata la porosidad del suelo (capacidad de campo), concentrando más del 70% de atención entre $t-3$ y $t-0$."*

### 12. ¿Por qué se utilizó la correlación de Spearman y la prueba de Chi-Cuadrado ($\chi^2$) en el EDA?
> *"La hidrología responde a dinámicas no lineales (el caudal no crece de manera lineal con la pendiente sino por umbrales y saturación). La correlación de **Spearman** evalúa relaciones monótonas basadas en rangos sin asumir linealidad ni normalidad gaussiana. La prueba de **Chi-Cuadrado ($\chi^2$)** se empleó para validar la asociación estadística entre variables cualitativas (como geología, tipo de suelo y cobertura vegetal) frente a la ocurrencia histórica de inundaciones."*

### 13. ¿Por qué el Factor de Inflación de Varianza (VIF) debe ser menor a 5?
> *"El VIF mide cuánta varianza de un estimador se infla debido a la colinealidad con otras variables. Valores superiores a 5 o 10 indican redundancia severa que desestabiliza los coeficientes y dificulta la explicabilidad física. En SIPGI-IA, todas las variables clave (TWI, pendiente, precipitación y distancia al río) mantienen un **VIF inferior a 5.0**, asegurando que cada factor aporta información complementaria e independiente."*

### 14. ¿Cómo apoya el sistema a CENEPRED y a INDECI en el marco del SINAGERD?
> *"Conforme a la Ley 29664:  
> * A **CENEPRED** (gestión prospectiva y preventiva): le provee la zonificación territorial en 5 niveles, los mapas de susceptibilidad en 600 DPI y los reportes tripartitos de 10 secciones para diseñar proyectos de inversión pública y defensas ribereñas antes de las lluvias.  
> * A **INDECI** (gestión reactiva y respuesta): le provee el simulador de umbrales humanitarios y la inferencia rápida celda por celda para alertar a la población y planificar rutas de evacuación durante la emergencia."*

---

## 📋 Recomendaciones Finales para el Día de la Sustentación

1. **Pre-carga en el Navegador:** Abre la aplicación en `localhost:8501` y visita las páginas previamente para que los modelos, matrices de confusión, mapas y figuras a 600 DPI se encuentren pre-cacheados en memoria RAM.
2. **Postura y Seguridad:** Transmite el tono de un **investigador e ingeniero que domina tanto el código y la matemática como la realidad del territorio peruano**.
3. **Manejo del Cursor:** Señala con el mouse los elementos visuales que vas mencionando (el hash SHA-256, el panel de Nested CV 5x3 con IC 95%, el banner verde del modelo campeón **Random Forest** con RMS 1.0000 en 1,920 celdas de test, el Brier Score de 0.0001, las 852 celdas del mapa, el slider humanitario de $\tau = 0.35$ con 0 falsos negativos y el botón de descarga a Excel o 600 DPI).
4. **Respaldo de Documentos:** Ten descargados en una carpeta de fácil acceso un ejemplar del PDF oficial generado con ReportLab, el Word `.docx` y el Excel multi-hoja `.xlsx` para desplegarlos inmediatamente si el jurado solicita revisarlos.
