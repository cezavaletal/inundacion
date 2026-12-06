"""
Pruebas del Protocolo Científico v2 (research_protocol_v2).

Verifica:
1. El buffer espacial excluye del entrenamiento las celdas cercanas al bloque de prueba.
2. La corrección de Holm es monótona y nunca reduce un p-valor.
3. E1 produce predicciones fuera de pliegue para TODAS las celdas y registra hiperparámetros por pliegue.
4. E2 entrena solo con años <= corte (sin fuga temporal).
5. E4 mantiene los mismos positivos en los tres escenarios y los negativos fáciles son más empinados.
6. La exportación genera JSON, Excel y el anexo metodológico.
"""
import numpy as np
import pandas as pd
import pytest

from app.ml.research_protocol_v2 import (
    ProtocolConfig,
    build_negative_scenarios,
    buffered_group_splits,
    export_results,
    holm_correction,
    load_named_dataset,
    prepare_dataframe,
    run_research_protocol,
)


@pytest.fixture(scope="module")
def seed_df():
    df, origin, _ = load_named_dataset("seed")
    assert origin == "SEED_SYNTHETIC"
    return df


def test_buffer_removes_neighbours():
    coords = np.array([[0.0, 0.0], [0.0, 0.01], [0.0, 0.05], [0.0, 1.0]])
    groups = np.array(["A", "B", "B", "B"])
    split = [s for s in buffered_group_splits(groups, coords, buffer_deg=0.015) if s["group"] == "A"][0]
    assert split["removed_by_buffer"] == 1
    assert set(split["train_idx"].tolist()) == {2, 3}


def test_holm_correction_monotone():
    raw = [0.01, 0.04, 0.03, 0.20]
    adj = holm_correction(raw)
    assert all(a >= r for a, r in zip(adj, raw))
    assert adj[0] == pytest.approx(0.04)
    assert max(adj) <= 1.0


def test_negative_scenarios_share_positives(seed_df):
    df = prepare_dataframe(seed_df)
    sc = build_negative_scenarios(df, seed=42)
    pos = set(np.where(df["flood_event_target"].values == 1)[0].tolist())
    for idx in sc.values():
        assert pos.issubset(set(idx.tolist()))
    y = df["flood_event_target"].values
    easy = [i for i in sc["FACIL (laderas lejanas)"] if y[i] == 0]
    hard = [i for i in sc["DIFICIL (transicion llanura-ladera)"] if y[i] == 0]
    assert df.iloc[easy]["slope_deg"].mean() > df.iloc[hard]["slope_deg"].mean()


def test_protocol_end_to_end(seed_df, tmp_path):
    cfg = ProtocolConfig(n_optuna_trials=2, n_bootstraps=20, include_cnn_lstm=False,
                         run_transfer=False, run_negative_sampling=False)
    res = run_research_protocol(seed_df, cfg, data_origin="SEED_SYNTHETIC", dataset_name="seed")

    e1 = res["experiments"]["spatial_cv"]
    assert e1["n_outer_folds"] == 5
    for m, preds in e1["oof_predictions"].items():
        arr = np.asarray(preds, dtype=float)
        assert len(arr) == 800 and not np.isnan(arr).any(), m
        assert ((arr >= 0) & (arr <= 1)).all()
    assert all("RANDOM_FOREST" in f["best_params"] for f in e1["folds"])
    assert set(e1["consolidated_hyperparameters"]) == {"RANDOM_FOREST", "XGBOOST", "LIGHTGBM"}
    vs_ahp = [r for r in e1["evaluation"]["pairwise"] if r["vs_baseline"]]
    assert len(vs_ahp) == 4 and all("delong_p_holm" in r for r in vs_ahp)

    e2 = res["experiments"]["out_of_time"]
    assert max(e2["train_years"]) <= 2021 and min(e2["test_years"]) >= 2023
    assert e2["n_train"] + e2["n_test"] <= 800

    paths = export_results(res, tmp_path)
    assert all(p.exists() for p in paths.values())
    md = paths["md"].read_text(encoding="utf-8")
    assert "Hiperparámetros consolidados" in md and "SEED_SYNTHETIC" in md
    sheets = pd.ExcelFile(paths["xlsx"]).sheet_names
    assert "05_Hiperparametros_consolidados" in sheets and "11_Metricas_E2_OOT" in sheets
