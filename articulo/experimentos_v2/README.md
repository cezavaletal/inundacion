# Experimentos de robustez y sensibilidad (artículo SIPGI-IA, v2)

40 corridas del protocolo `execute_scientific_protocol_70_15_15` sobre el mismo conjunto SEED_SYNTHETIC de 800 celdas (idéntico a `backend/artifacts/datasets/seed_geospatial_peru.csv`).

| Etiqueta | Partición | Semillas | Cambio |
|---|---|---|---|
| E1 | CHRONOLOGICAL_ATOMIC (2017–2023 / 2024 / 2025) | 42, 1–9 | AHP calibrado (CAL_AHP=1) |
| E2A | GEOGRAPHIC_WHOLE_BASIN (7 cuencas / Moche / Piura+Ramis) | 42, 1–9 | AHP calibrado |
| E1B | CHRONOLOGICAL_ATOMIC sobre 2017, 2019, 2021, 2024 (2017–2019 / 2021 / 2024) | 42, 1–9 | AHP calibrado |
| CTRL_E1, CTRL_E2A | E1 y E2-A con generador sin términos no lineales (NO_INTERACT=1) | 42, 1–4 | AHP calibrado |

Archivos:
- `cambios_codigo.patch`: dos opciones por variable de entorno (CAL_AHP, NO_INTERACT); sin ellas el código se comporta igual que antes.
- `batch.py`: lanza las corridas. Ej.: `CAL_AHP=1 python batch.py E1 CHRONOLOGICAL_ATOMIC all 42,1,2,3,4,5,6,7,8,9`
- `agg.py`: resume `resultados/*/seed*.json` (descomprimir `resultados.zip`) en `summary.json`.
- `fig6.py`: Figura 4 del artículo (`fig6_multisemilla.png`).
- `cuadro_tesis_v2.svg/png`: Figura 1 (cuadro tesis actualizado).

Entorno: Linux, Python 3.13.18, NumPy 2.5.3, pandas 3.0.5, scikit-learn 1.9.1, XGBoost 3.4.1, LightGBM 4.7.0, PyTorch 2.15.0, Optuna 5.1.0, SHAP 0.54.1; 15 ensayos de Optuna; ~2,5–3 min por corrida.
