"""Tests for the Talk to DataVerse question interpreter. Run with: python -m pytest -q
(Speech recognition itself needs a microphone and internet, so it is not tested here.)"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from modules.voice_assistant import find_columns, interpret


def sales():
    rng = np.random.default_rng(0)
    n = 120
    region = rng.choice(["North", "South", "East"], n)
    return pd.DataFrame({
        "date": pd.date_range("2023-01-01", periods=n, freq="W"),
        "region": region,
        "unit_price": rng.uniform(10, 50, n),
        "units_sold": rng.integers(50, 150, n) + np.where(region == "South", 100, 0),
    })


def test_spoken_column_names_are_matched():
    cols = ["SepalLengthCm", "SepalWidthCm", "PetalLengthCm", "PetalWidthCm", "study_hours_week", "pm25"]
    assert find_columns("is sepal length related to petal width", cols) == ["SepalLengthCm", "PetalWidthCm"]
    assert find_columns("is study hours related to math", cols) == ["study_hours_week"]
    assert find_columns("forecast pm 25", cols) == ["pm25"]


def test_ranking_question():
    a = interpret(sales(), "Which region has the highest units sold?")
    assert "**South**" in a["text"] and a["fig"] is not None


def test_navigation_and_greeting_do_not_clash():
    assert interpret(sales(), "open the galaxy")["page"] == "pages/15_Data_Galaxy.py"
    assert interpret(sales(), "which region has the highest unit price")["page"] is None  # "hi" inside "highest"


def test_trend_forecast_and_fallback():
    df = sales()
    assert "went from" in interpret(df, "show the trend of units sold")["text"]
    assert "I expect" in interpret(df, "forecast units sold")["text"]
    assert "didn't quite get that" in interpret(df, "blah blah")["text"]
