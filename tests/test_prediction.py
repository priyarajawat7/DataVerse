"""Tests for the Prediction Lab engine. Run with: python -m pytest -q"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from modules.prediction import detect_task, feature_candidates, train_and_compare, feature_importance, baseline


def frame(n=300):
    rng = np.random.default_rng(0)
    x1, x2 = rng.normal(size=n), rng.normal(size=n)
    noise = rng.normal(size=n)
    return pd.DataFrame({
        "id": range(n),
        "x1": x1,
        "x2": x2,
        "noise": noise,
        "colour": rng.choice(["red", "blue"], size=n),
        "price": 10 + 5 * x1 + 2 * x2 + rng.normal(scale=0.3, size=n),
        "label": np.where(x1 + x2 > 0, "high", "low"),
    })


def test_detect_task():
    df = frame()
    assert detect_task(df["price"]) == "regression"
    assert detect_task(df["label"]) == "classification"


def test_id_column_is_not_a_feature():
    assert "id" not in feature_candidates(frame(), "price")


def test_regression_learns_and_beats_baseline():
    df = frame()
    res = train_and_compare(df, "price", ["x1", "x2", "noise", "colour"], "regression")
    best = res["leaderboard"].iloc[0]
    assert best["Test R²"] > 0.9
    assert best["Test R²"] > baseline(res["y_test"], df["price"], "regression")["Test R²"]


def test_classification_and_importance_finds_real_signal():
    df = frame()
    res = train_and_compare(df, "label", ["x1", "x2", "noise", "colour"], "classification")
    assert len(res["leaderboard"]) == 5
    assert res["leaderboard"].iloc[0]["Test accuracy"] > 0.85
    pipe = res["pipelines"]["Logistic Regression"]
    imp = feature_importance(pipe, res["X_test"], res["y_test"], "classification")
    assert set(imp["feature"].head(2)) == {"x1", "x2"}
