"""Tests for file loading and the data health score. Run with: python -m pytest -q"""
import io
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pandas as pd
from modules.preprocessing import load_file, column_types
from modules.quality import health_score


def upload(text, name="data.csv", encoding="utf-8"):
    f = io.BytesIO(text.encode(encoding))
    f.name = name
    return f


def test_semicolon_separator():
    df = load_file(upload("city;sales\nA;10\nB;20\n"))
    assert list(df.columns) == ["city", "sales"] and df["sales"].sum() == 30


def test_latin1_encoding():
    df = load_file(upload("name,score\nJosé,5\nRené,7\n", encoding="cp1252"))
    assert df["name"].iloc[0] == "José"


def test_numbers_stored_as_text():
    df = load_file(upload('item,price\nA,"$1,200"\nB,"$950"\nC,"$3,000"\n'))
    assert pd.api.types.is_numeric_dtype(df["price"]) and df["price"].max() == 3000


def test_dates_detected_without_date_in_name():
    df = load_file(upload("when,value\n2024-01-05,1\n2024-02-05,2\n2024-03-05,3\n"))
    assert "when" in column_types(df)[2]


def test_leftover_index_and_empty_column_removed():
    df = load_file(upload(",a,b,empty\n0,1,x,\n1,2,y,\n2,3,z,\n"))
    assert list(df.columns) == ["a", "b"]


def test_excel_round_trip():
    buf = io.BytesIO()
    pd.DataFrame({"x": [1, 2, 3]}).to_excel(buf, index=False)
    buf.seek(0)
    buf.name = "book.xlsx"
    assert load_file(buf)["x"].tolist() == [1, 2, 3]


def test_health_score_perfect_and_messy():
    clean = pd.DataFrame({"a": range(50), "b": [i % 5 for i in range(50)]})
    messy = pd.concat([clean.astype(float).mask(clean.index.to_series() % 3 == 0)] * 2)
    assert health_score(clean)[0] == 100
    assert health_score(messy)[0] < 85
