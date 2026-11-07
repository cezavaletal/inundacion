# FASE 4 Y 5 (CRISP-DM): MODELADO HÍBRIDO, VALIDACIÓN ESPACIAL/TEMPORAL Y PRUEBAS ESTADÍSTICAS

## 1. Arquitectura de los 5 Modelos de Inteligencia Artificial y el Índice Basado en Reglas
1. **`RULE_BASELINE` (Índice Multicriterio Basado en Reglas / AHP):** Combinación lineal ponderada de pendiente ($0.20$), $\text{TWI}$ ($0.18$), distancia al río ($0.20$), precipitación máxima en 24h ($0.20$), geomorfología ($0.12$) y coeficiente de escorrentía LULC ($0.10$), con razón de consistencia de Saaty $\text{CR} = 0.034 < 0.10$.
2. **`RANDOM_FOREST`:** Ensamble paralelo (*bagging*) con pesos balanceados por submuestra y optimización bayesiana con **Optuna** sobre pliegues de bloques espaciales.
3. **`XGBOOST`:** *Gradient Boosting* regularizado ($L_1$ y $L_2$) con compensación de clase positiva `scale_pos_weight` y optimización **Optuna**.
4. **`LIGHTGBM`:** Árboles de gradiente basados en histogramas con crecimiento por hojas (*leaf-wise*) y optimización **Optuna**.
5. **`HYBRID_RF_XGB` (Híbrido 1 — Spatial Out-of-Fold Stacked Generalization con Modulación Hidro-Topográfica):**
   - **Nivel 1:** Genera probabilidades fuera de muestra sobre los 5 bloques espaciales ($\hat{p}_{\text{RF}}^{(\text{OOF})}$, $\hat{p}_{\text{XGB}}^{(\text{OOF})}$) más la desviación estándar inter-árbol de Random Forest ($\sigma_{\text{RF}}^{(\text{OOF})}$, incertidumbre epistémica) y el margen logit de XGBoost.
   - **Nivel 2:** Un Meta-Learner regularizado acopla las predicciones de Nivel 1 con productos de interacción bilineal con las variables de régimen topográfico ($\text{TWI}$, pendiente, distancia al río y $\text{API}_{15}$).
6. **`HYBRID_CNN_LSTM` (Híbrido 2 — Red Profunda Bimodal 2D-CNN + LSTM con Atención Temporal en PyTorch):**
   - **Rama Espacial (`2D-CNN`):** Dos bloques convolucionales con `BatchNorm2d` y `GELU` sobre parches locales $5 \times 5 \times 5$ canales que capturan la morfología de vecindad.
   - **Rama Temporal (`LSTM` + Atención):** Procesa la serie de 15 días previos de lluvia diaria, acumulada y $\text{API}$ ponderando los días críticos mediante atención temporal *softmax*.
   - **Cabeza de Fusión:** Concatena $[\mathbf{h}_{\text{spatial}} \parallel \mathbf{h}_{\text{temporal}} \parallel \mathbf{x}_{\text{tabular}}]$ hacia un clasificador denso.

## 2. Evaluación Estadística y Explicabilidad SHAP
- **Intervalos de Confianza al 95%:** Calculados con Bootstrap Estratificado.
- **Prueba de McNemar:** Contrasta errores discordantes pareados sobre las mismas celdas de evaluación.
- **Prueba de DeLong:** Contrasta estadísticamente la diferencia entre áreas bajo la curva ROC ($\Delta \text{AUC}$).
- **Explicabilidad SHAP:** Valores de Shapley globales y locales por celda para interpretar cada predicción.

