"""Tests for the forecasting and clustering modules. Run with: python -m pytest -q"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from modules.forecasting import MODELS, build_series, backtest, forecast, date_candidates, suggest_frequency
from modules.clustering import prepare, k_scan, suggest_k, fit, quality, profile, describe, compare_algorithms


def seasonal_frame(periods=48):
    t = np.arange(periods)
    y = 100 + 2 * t + 10 * np.sin(2 * np.pi * t / 12)
    return pd.DataFrame({"date": pd.date_range("2020-01-01", periods=periods, freq="MS"), "sales": y})


def blobs():
    rng = np.random.default_rng(0)
    a = rng.normal([0, 0], 0.3, size=(40, 2))
    b = rng.normal([5, 5], 0.3, size=(40, 2))
    c = rng.normal([0, 5], 0.3, size=(40, 2))
    return pd.DataFrame(np.vstack([a, b, c]), columns=["x", "y"])


def test_build_series_monthly():
    s = build_series(seasonal_frame(), "date", "sales", "ME", "sum")
    assert len(s) == 48 and not s.isna().any()


def test_year_column_is_detected():
    df = pd.DataFrame({"year": range(1990, 2010), "pop": range(20)})
    assert "year" in date_candidates(df)
    assert len(build_series(df, "year", "pop", "YE")) == 20


def test_suggest_frequency_monthly():
    assert suggest_frequency(seasonal_frame()["date"]) == "ME"


def test_every_model_returns_horizon():
    y = build_series(seasonal_frame(), "date", "sales", "ME").values
    for fn in MODELS.values():
        assert len(fn(y, 6, 12)) == 6


def test_smart_model_beats_naive_on_trend_plus_season():
    s = build_series(seasonal_frame(), "date", "sales", "ME")
    board, _ = backtest(s, 12, 12, folds=2)
    rmse = board.set_index("Model")["RMSE"]
    assert min(rmse["Holt-Winters"], rmse["Linear Trend + Seasonality"]) < rmse["Naive"]


def test_forecast_band_widens():
    s = build_series(seasonal_frame(), "date", "sales", "ME")
    fc = forecast(s, "Holt-Winters", 12, 12, rmse=5.0, test_size=6)
    width = fc["upper"] - fc["lower"]
    assert len(fc) == 12 and width.iloc[-1] > width.iloc[0]


def test_clustering_finds_three_blobs():
    data, X = prepare(blobs(), ["x", "y"])
    assert suggest_k(k_scan(X)) == 3
    labels = fit(X, 3, "K-Means")
    assert quality(X, labels)["Silhouette"] > 0.7


def test_all_algorithms_and_description():
    data, X = prepare(blobs(), ["x", "y"])
    assert len(compare_algorithms(X, 3)) == 3
    sizes, _, z = profile(data, fit(X, 3, "Gaussian Mixture"))
    assert sizes.sum() == 120 and len(describe(z, sizes)) == 3
