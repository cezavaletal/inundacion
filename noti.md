# 🎙️ Guion de Exposición: SIPGI-IA (Máximo 5 Minutos)

* **Proyecto:** SIPGI-IA – Sistema Inteligente de Predicción Geoespacial de Inundaciones y Zonas de Exposición mediante Inteligencia Artificial
* **Público Objetivo:** Jurado Calificador, Evaluadores Técnicos, Autoridades de Defensa Civil (CENEPRED / INDECI).
* **Tiempo Total Estimado:** 4 minutos con 30 segundos (margen libre de 30 segundos para preguntas).

> 💡 *Nota de apoyo al expositor:* Todas las palabras y siglas en inglés incluyen entre paréntesis su **pronunciación fonética en español** para una lectura fluida, segura y natural.

---

## ⏱️ Estructura y Cronograma de Presentación

| Minuto | Módulo / Pantalla | Objetivo de la Sección |
| :---: | :--- | :--- |
| **0:00 - 0:40** | Portada / Inicio (Login & RBAC) | Justificación del problema, valor de la IA y metodología estándar CRISP-DM |
| **0:40 - 1:20** | `01 📊 Dashboard Ejecutivo` | Visión situacional, dona CENEPRED, frecuencia histórica INDECI y celdas críticas |
| **1:20 - 2:05** | `02 📂 Ingesta y EDA` | Ingesta dual (benchmark y upload), hash SHA-256, correlación no lineal de Spearman y VIF |
| **2:05 - 2:55** | `03 🤖 Entrenamiento y Calibración` | 6 modelos, optimización Optuna, calibración de probabilidades, Brier Score y simulador de umbral |
| **2:55 - 3:35** | `04 📈 Evaluación` + `05 🔍 SHAP` | Pruebas de hipótesis (DeLong/McNemar $p < 0.05$) y explicabilidad física celda por celda |
| **3:35 - 4:10** | `06 🗺️ Visor` + `07 📑 Reportes` | Cartografía multicapa (huella satelital UNOSAT/INDECI) y reportabilidad tripartita (PDF/Word/Excel) |
| **4:10 - 4:30** | `08 🛡️ Seguridad` + Cierre | Trazabilidad inmutable de auditoría y mensaje final de impacto |

---

## 🗣️ Guion Paso a Paso (Lo que debes decir y mostrar)

### ⏱️ [0:00 - 0:40] Introducción y Justificación del Problema (40 seg)

* **🖥️ Acción en pantalla:** Mostrar la pantalla de **Inicio (Login / Portada)** con el título del proyecto y el flujo metodológico CRISP-DM *(crisp-di-em)*.
* **🗣️ Lo que dices:**
  > *"Buenos días con todos los miembros del jurado.  
  > Ante eventos climáticos extremos como el Fenómeno El Niño o el Ciclón Yaku, los métodos tradicionales de evaluación de riesgo suelen ser reactivos o basados en fórmulas estáticas.  
  > Hoy presento **SIPGI-IA**, una plataforma analítica y geoespacial construida bajo la metodología estándar **CRISP-DM** *(crisp-di-em)*, que integra **Inteligencia Artificial y datos satelitales abiertos reales** (de INDECI, HDX y UNOSAT Sentinel-2 *(séntinel dos)*) para predecir la susceptibilidad a inundaciones a escala de cuadrícula territorial en el Perú.  
  > La plataforma opera con autenticación segura por roles **RBAC** *(er-bi-ei-si)* y garantiza trazabilidad científica en cada una de sus fases."*

---

### ⏱️ [0:40 - 1:20] Dashboard Ejecutivo y Visión Situacional (40 seg)

* **🖥️ Acción en pantalla:** Navegar a la página **`01 📊 Dashboard Ejecutivo`** *(dáshbord eyecútif)*. Mostrar los KPIs superiores, señalar el gráfico de dona a la izquierda, luego el gráfico de barras de **Frecuencia Anual de Inundaciones** a la derecha, y finalmente la tabla de celdas críticas abajo.
* **🗣️ Lo que dices:**
  > *"Iniciamos en el **Dashboard** *(dáshbord)* Ejecutivo, diseñado para la toma de decisiones inmediata de autoridades y comités de emergencia.  
  > Aquí visualizamos los indicadores clave de la cuenca: total de celdas analizadas, población expuesta y la distribución oficial del riesgo según la normativa de CENEPRED: Muy Alto, Alto, Moderado y Bajo.  
  > A la izquierda, en el gráfico de dona, observamos la proporción territorial de susceptibilidad: en este momento se muestra balanceada al 50% Muy Alto y 50% Muy Bajo debido a que estamos evaluando el **dataset** *(deitasét)* **benchmark** *(bénchmark)* bajo protocolo **Case-Control** *(keis-contról)* 1 a 1, con 1,000 eventos reales de INDECI/UNOSAT frente a 1,000 controles negativos. Esto es un requisito deliberado en **Machine Learning** *(mashín lérnin)* para evitar el sesgo de clase mayoritaria. En una malla continua de toda la cuenca, la distribución adopta su forma piramidal natural.  3
  5
  > A la derecha, en el gráfico de **Frecuencia Anual de Inundaciones Reportadas**, visualizamos la serie histórica de emergencias registradas por el INDECI, donde se aprecian con claridad los picos provocados por el Fenómeno El Niño y el Ciclón Yaku, demostrando la recurrencia e impacto de estos eventos en el país.  
  > Asimismo, la tabla inferior prioriza en tiempo real las 15 unidades territoriales más vulnerables con su índice compuesto, permitiendo a los comités de defensa civil focalizar recursos y obras preventivas donde el riesgo es inminente."*

> [!NOTE]
> **Punto clave para la defensa:** Si el jurado observa el 50%/50%, explicas que es el estándar de oro en entrenamiento supervisado para evitar que el modelo caiga en el **Accuracy Trap** *(ákiurasi trap / trampa de la exactitud)* prediciendo siempre "no se inunda". En un territorio continuo, el riesgo adopta su pirámide real (10-15% Muy Alto en valles bajos y 50% Bajo en laderas).

---

### ⏱️ [1:20 - 2:05] Ingesta, Auditoría Criptográfica y EDA (45 seg)

* **🖥️ Acción en pantalla:** Pasar a **`02 📂 Ingesta y EDA`** *(i-di-ei)*. Mostrar la opción de subir archivos (**Upload** *(ápload)*), la huella SHA-256 *(sha-dos-cincuenta-y-seis)*, la matriz de calor de Spearman y la tabla VIF *(vi-ai-ef)*.
* **🗣️ Lo que dices:**
  > *"En la fase de **Ingesta y Auditoría (Página 2)**, el sistema ofrece una modalidad dual: permite trabajar con el **benchmark** *(bénchmark)* oficial o que el usuario suba sus propios datos en **CSV**, **GeoJSON** *(yio-yeison)* o **Shapefiles** *(shéip-fails)*.  
  > Cada archivo ingresado recibe una certificación criptográfica mediante un hash **SHA-256** *(jash sha-dos-cincuenta-y-seis)*, garantizando cadena de custodia e inmutabilidad legal.  
  > Evaluamos automáticamente 21 variables hidro-geomorfológicas usando la **Matriz de Correlación No Paramétrica de Spearman**, idónea para relaciones no lineales de la naturaleza; y descartamos redundancia entre variables verificando que el Factor de Inflación de Varianza, o **VIF** *(vi-ai-ef)*, se mantenga en rangos óptimos menores a 5."*

---

### ⏱️ [2:05 - 2:55] Entrenamiento, Calibración de Modelos y Simulador (50 seg)

* **🖥️ Acción en pantalla:** Pasar a **`03 🤖 Entrenamiento ML`** *(em-el)*. Mostrar el catálogo de los 6 algoritmos, señalar las 3 perillas del panel de calibración, mostrar la curva de confiabilidad y mover el slider del simulador en vivo.
* **🗣️ Lo que dices:**
  > *"En la **Página 3 de Entrenamiento y Calibración**, comparamos **3 modelos clásicos** (**Random Forest** *(rándom fórest)*, **XGBoost** *(ex-yi-búst)*, **LightGBM** *(láit-yi-bi-em)*), **2 modelos híbridos** (**Stacking** *(stákin)* y Redes CNN-LSTM) frente al método normativo de CENEPRED, aplicando validación espacial para evitar que el modelo haga trampa con datos cercanos.  
  > Como gran valor diferencial, incorporamos un **Panel de Calibración** que funciona como el afinador de un instrumento:  
  > Primero, con **Optuna** *(optúna)* el sistema afina automáticamente la precisión de los modelos.  
  > Segundo, calibramos las probabilidades para que los porcentajes no mientan: si el modelo predice 80% de riesgo, garantizamos que en la realidad ocurra exactamente eso, respaldado por un **Brier Score** *(bráier skor)* casi perfecto cercano a cero.  
  > Y tercero, con el **Simulador de Umbral**, la autoridad puede graduar la alarma: si bajamos el umbral a 0.40, activamos una **Política Humanitaria** que prioriza salvar vidas, detectando el 100% de las zonas inundables con cero omisiones críticas."*

---

### ⏱️ [2:55 - 3:35] Rigor Científico y Explicabilidad SHAP (40 seg)

* **🖥️ Acción en pantalla:** Abrir **`04 📈 Evaluación Científica`** (mostrar curvas ROC *(rok)* y tests de hipótesis) y saltar a **`05 🔍 Explicabilidad SHAP`** *(shap)* (mostrar el gráfico global de barras y el **waterfall** *(uóterfol)* local).
* **🗣️ Lo que dices:**
  > *"La validez del sistema se sustenta en pruebas estadísticas rigurosas en la **Página 4**: los modelos híbridos superan significativamente a los métodos normativos tradicionales, respaldado por pruebas de hipótesis emparejadas de **DeLong** *(de-lóng)* y **McNemar** *(mak-némar)* con **p-value** *(pi-váliu)* menor a 0.05.  
  > Y en la **Página 5 de Explicabilidad SHAP** *(shap)*, erradicamos el concepto de 'caja negra': el gráfico global revela qué variables gobernaron el modelo —como el índice topográfico de humedad TWI, la pendiente y la lluvia acumulada—; y a nivel local, el gráfico cascada o **waterfall** *(uóterfol)* explica exactamente *por qué* una celda específica fue catalogada en Riesgo Muy Alto."*

---

### ⏱️ [3:35 - 4:10] Visor Cartográfico Geoespacial y Reportes Tripartitos (35 seg)

* **🖥️ Acción en pantalla:** Entrar a **`06 🗺️ Visor Geoespacial`**. Mover el mapa interactivo mostrando las capas (huella satelital UNOSAT Sentinel-2 *(séntinel dos)* y puntos INDECI). Luego pasar brevemente a **`07 📑 Generador de Reportes`**.
* **🗣️ Lo que dices:**
  > *"Para los equipos técnicos y de campo, el **Visor Geoespacial Interactivo (Página 6)** proyecta sobre cartografía satelital la huella de inundación real del satélite **Sentinel-2** *(séntinel dos)* de UNOSAT durante el Ciclón Yaku y el historial georreferenciado de emergencias del **INDECI**.  
  > Finalmente, en la **Página 7**, el sistema genera en un clic el expediente completo en **formato tripartito**: PDF ejecutivo para ministros y gobernadores, Word editable para sustentos técnicos de ingeniería y Excel detallado para auditoría analítica."*

---

### ⏱️ [4:10 - 4:30] Seguridad, Trazabilidad y Cierre (20 seg)

* **🖥️ Acción en pantalla:** Mostrar fugazmente **`08 🛡️ Seguridad y Auditoría`** con la bitácora de logs y regresar a la pantalla de **Inicio** para cerrar la presentación.
* **🗣️ Lo que dices:**
  > *"Por último, el módulo de **Seguridad y Auditoría** registra de forma inmutable cada inicio de sesión, entrenamiento y exportación realizada, garantizando transparencia institucional y cumplimiento normativo.  
  > En conclusión, **SIPGI-IA** es una herramienta integral, auditable y validada con datos reales del Perú, lista para transformar la gestión del riesgo de desastres y salvar vidas e infraestructura.  
  > Quedo a su disposición para las preguntas del jurado. Muchas gracias."*

---

## 🎯 Banco de Preguntas Típicas del Jurado (Respuestas Clave)

### 1. ¿Qué es CRISP-DM *(crisp-di-em)* y por qué lo eligieron?
> *"Es el estándar metodológico internacional para proyectos de ciencia de datos (**Cross-Industry Standard Process for Data Mining** *(cros-índastri stándard próses for déita máinin)*). Lo elegimos porque estructura el proyecto en 6 fases iterativas (desde la comprensión del negocio hasta el despliegue), asegurando que la IA responda a la normativa peruana de CENEPRED y no sea un desarrollo empírico."*

### 2. ¿Por qué usaron la correlación de Spearman y no la de Pearson en la Página 02?
> *"Pearson asume relaciones lineales y datos gaussianos. Los fenómenos climáticos y topográficos son no lineales (la lluvia inunda en curva exponencial al saturarse el suelo). Spearman evalúa relaciones monótonas mediante rangos, siendo matemáticamente fiel a la física del territorio."*

### 3. ¿Qué significa calibrar un modelo y cómo lo demuestran?
> *"Significa asegurarnos de que el modelo sea 'sincero' con sus números: si la IA dice 80% de riesgo de inundación, en la realidad deben inundarse exactamente 8 de cada 10 lugares similares. Esto se logra ajustando la curva de probabilidades para que no sea ni exagerada ni confiada, y lo demostramos con el **Reliability Diagram** *(rilaiabíliti dáiagram)* y el **Brier Score** *(bráier skor)*, donde un valor cercano a cero certifica una calibración casi perfecta."*

### 4. ¿Cuál es la diferencia entre CENEPRED e INDECI?
> *"CENEPRED se encarga de la gestión prospectiva y correctiva (prevención, estimación y reducción ANTES del desastre). INDECI se encarga de la gestión reactiva (preparación, rescate y ayuda humanitaria DURANTE y DESPUÉS de la emergencia). SIPGI-IA apoya a ambas fases."*

### 5. ¿Por qué el gráfico de dona del Dashboard *(dáshbord)* muestra 50% Muy Alto y 50% Muy Bajo? ¿Es normal?
> *"Sí, en **Machine Learning** *(mashín lérnin)* es completamente normal y deliberado. El **dataset benchmark** *(deitasét bénchmark)* fue diseñado bajo muestreo **Case-Control** *(keis-contról)* 1 a 1 (1,000 eventos históricos de INDECI/UNOSAT y 1,000 controles negativos en cerros). Si usáramos datos desbalanceados naturales (ej. 95% cerros y 5% inundaciones), los modelos sufrirían el sesgo de la clase mayoritaria conocido como **Accuracy Trap** *(ákiurasi trap)* o **Accuracy Paradox** *(ákiurasi páradox)*, aprendiendo a predecir siempre 'no se inunda'. Al conectar el modelo a una malla geográfica continua de toda la cuenca, la proporción adopta su forma piramidal natural (10% a 15% de áreas críticas en valles aluviales y 50% en zonas altas seguras)."*

---

## 💡 Consejos Finales para la Exposición
1. **Pre-carga:** Mantén la aplicación Streamlit abierta y con el entrenamiento ya ejecutado para que las curvas y gráficos carguen al instante.
2. **Ritmo de voz:** Habla con calma y seguridad; el guion está cronometrado con suficiente holgura para no apresurarse.
3. **Mover el cursor:** Señala con el mouse las zonas que vas mencionando (el hash SHA-256, el slider de umbral, la huella satelital en el mapa) para guiar la vista del jurado.
