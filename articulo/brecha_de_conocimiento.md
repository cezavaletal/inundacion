# Brecha de conocimiento — Artículo SIPGI-IA

**Artículo:** *Modelos híbridos de aprendizaje automático explicable para predicción geoespacial de susceptibilidad y exposición a inundaciones en cuencas peruanas*
**Fecha de la revisión:** 2026-12-05

## Idea central

La brecha **no** está en demostrar que el aprendizaje automático supera a AHP, porque eso ya está ampliamente publicado. Está en **cómo se valida esa comparación en el Perú**.

## 1. Qué ya está cubierto en la literatura (no es brecha)

- **ML frente a AHP:** numerosos estudios muestran que Random Forest y XGBoost superan a AHP. Incluso existen híbridos AHP-GBM con AUC = 0,996 ([Natural Hazards, 2025](https://ideas.repec.org/a/spr/nathaz/v121y2025i11d10.1007_s11069-025-07335-8.html)).
- **ML en el Perú, a escala local:**
  - Trujillo, con El Niño 2017, 2023 y 2025 y Sentinel-1; Random Forest obtuvo AUC = 0,917 ([Research Square](https://www.researchsquare.com/article/rs-11156341/v1)).
  - Piura, con Sentinel-1 y El Niño Costero 2017 (Feizbahr et al., 2025, citado en el trabajo de Trujillo).
  - Cuenca amazónica, con Random Forest, XGBoost y XAI ([Hydrological Sciences Journal, 2026](https://www.tandfonline.com/doi/full/10.1080/02626667.2026.2744585)).
- **CNN-LSTM o ConvLSTM con lluvia antecedente:** ya existe ([ISPRS Annals, 2026](https://isprs-annals.copernicus.org/articles/XI-M-1-2026/1/2026/)).
- **Validación por bloques espaciales:** su uso es cada vez más frecuente ([Volta](https://www.mdpi.com/2306-5338/13/10/268); [Nepal, NeurIPS](https://neurips.cc/virtual/2026/179435); [deslizamientos en los Andes peruanos](https://egusphere.copernicus.org/preprints/2026/egusphere-2026-1318/egusphere-2026-1318.pdf)).

## 2. Qué falta (la brecha)

1. **Escala multicuenca.** Los estudios peruanos trabajan con una sola cuenca o ciudad. Ninguno compara modelos en cuencas de las tres vertientes (Pacífico, Amazonas y Titicaca) con un mismo protocolo.
2. **Validación espacial y temporal combinadas.** No se encontraron estudios que combinen bloques espaciales con buffer y una prueba *Out-of-Time* sobre un año extremo (2023, Ciclón Yaku). Una revisión señala que casi no se estudia la generalización de los modelos profundos de susceptibilidad ([arXiv 2502.09045](https://arxiv.org/pdf/2502.09045)). La prueba temporal más cercana que se encontró usa una red neuronal de grafos, no stacking ni CNN-LSTM ([arXiv 2603.15681](https://arxiv.org/pdf/2603.15681)).
3. **Comparación estadística y calibración.** Casi todos los trabajos reportan solo AUC o exactitud. No se encontró ninguno que compare AHP frente a ML con pruebas pareadas (DeLong y McNemar), puntaje de Brier e I de Moran sobre los residuos.
4. **Efecto techo por muestreo negativo.** La literatura muestra que la forma de elegir los puntos "no inundados" cambia el AUC o la exactitud entre 8 y 24 % ([Remote Sensing, 2025](https://doaj.org/article/028b6d674ec042039b8d9c92a6d26cb1); [Guangdong, factor de certeza](https://scholars.cityu.edu.hk/en/publications/enhancing-flood-susceptibility-predictions-by-using-certainty-fac/)). Nadie lo ha medido en el Perú, donde muchos estudios reportan AUC cercanos a 1.

## 3. Redacción propuesta

Este párrafo reemplaza el de la brecha en la Introducción.

> Aunque los modelos de aprendizaje automático superan consistentemente a los índices multicriterio AHP en la cartografía de susceptibilidad a inundaciones, la evidencia disponible para el Perú se restringe a estudios de cuenca o ciudad única (Piura, Trujillo, Amazonía) validados mediante particiones aleatorias y evaluados casi exclusivamente con AUC. Se desconoce si dicha superioridad se mantiene cuando la evaluación controla simultáneamente la autocorrelación espacial (bloques con zona de exclusión), el desplazamiento temporal hacia eventos extremos no observados (Ciclón Yaku 2023) y el sesgo de muestreo negativo, y cuando se contrasta mediante pruebas pareadas (DeLong, McNemar) y métricas de calibración (Brier). Esta brecha importa porque el SINAGERD requiere probabilidades calibradas y transferibles entre vertientes, no solo rankings de discriminación.

## 4. Advertencia antes de enviar el artículo

La brecha propuesta se apoya en "evidencia multicuenca del Perú", pero la matriz principal de 800 celdas es **SEED_SYNTHETIC** (calibrada y sintética), como reconoce la limitación 1 del artículo. Un revisor podría argumentar que los resultados prueban el protocolo, no el comportamiento real en el Perú. Hay dos opciones:

- **Plantear la brecha como metodológica (recomendada):** "se desconoce qué protocolo de validación hace falta para no inflar las métricas". El hallazgo del efecto techo (AUC = 1,0 con negativos triviales) la respalda muy bien, y es donde el artículo realmente aporta.
- **Mantener la brecha empírica:** en ese caso conviene validar con los datos reales disponibles (por ejemplo, las huellas de UNOSAT) como verdad de terreno.

## Fuentes

- [Trujillo, Perú (Research Square)](https://www.researchsquare.com/article/rs-11156341/v1)
- [Amazonía, XAI (Taylor & Francis)](https://www.tandfonline.com/doi/full/10.1080/02626667.2026.2744585)
- [Volta, validación espacial (MDPI)](https://www.mdpi.com/2306-5338/13/10/268)
- [Rapti, ML/DL (Springer)](https://link.springer.com/article/10.1007/s12665-026-12912-6)
- [Himachal Pradesh, GNN (arXiv)](https://arxiv.org/pdf/2603.15681)
- [Deslizamientos en los Andes peruanos (EGUsphere)](https://egusphere.copernicus.org/preprints/2026/egusphere-2026-1318/egusphere-2026-1318.pdf)
- [Nepal, CV anidada por bloques (NeurIPS)](https://neurips.cc/virtual/2026/179435)
- [Muestreo de no inundados (Remote Sensing, 2025)](https://doaj.org/article/028b6d674ec042039b8d9c92a6d26cb1)
- [Factor de certeza, Guangdong](https://scholars.cityu.edu.hk/en/publications/enhancing-flood-susceptibility-predictions-by-using-certainty-fac/)
- [CNN-ConvLSTM (ISPRS Annals)](https://isprs-annals.copernicus.org/articles/XI-M-1-2026/1/2026/)
- [Revisión de deep learning en susceptibilidad (arXiv)](https://arxiv.org/pdf/2502.09045)
- [AHP-ML, Dwarakeswar (Natural Hazards)](https://ideas.repec.org/a/spr/nathaz/v121y2025i11d10.1007_s11069-025-07335-8.html)
- [North Bengal, Brier/DeLong (Geocarto)](https://doaj.org/article/cab07169f5e24aab9634aaaaa5ec0a15)
