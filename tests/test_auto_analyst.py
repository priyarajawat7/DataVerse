"""Tests for the Auto-Analyst pipeline and the PowerPoint deck. Run with: python -m pytest -q"""
import io
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from pptx import Presentation
from modules.auto_analyst import STEPS, summarise, to_plotly
from modules.deck_builder import build_deck


def frame(n=240):
    rng = np.random.default_rng(1)
    ads = rng.uniform(0, 100, n)
    region = rng.choice(["North", "South", "East"], n)
    sales = 50 + 3 * ads + np.where(region == "North", 80, 0) + rng.normal(0, 10, n)
    sales[5] = 5000  # one obvious anomaly
    return pd.DataFrame({"date": pd.date_range("2022-01-01", periods=n, freq="W"),
                         "region": region, "ads": ads, "sales": sales + np.arange(n)})


def run(df):
    ctx, found = {}, []
    for _, _, fn in STEPS:
        found += fn(df, ctx)
    return ctx, found


def test_pipeline_finds_planted_patterns():
    ctx, found = run(frame())
    kinds = {f["kind"] for f in found}
    assert {"relationship", "groups", "trend", "anomaly", "drivers"} <= kinds
    assert all(0 <= f["score"] <= 1 for f in found)
    for f in found:
        if f.get("chart"):
            assert to_plotly(f["chart"]) is not None


def test_summary_and_deck():
    df = frame()
    ctx, found = run(df)
    ranked, summary, recs = summarise(df, ctx, found)
    assert ranked[0]["score"] >= ranked[-1]["score"] and recs
    deck = build_deck("test.csv", df, ctx, ranked, summary, recs, "Tester")
    prs = Presentation(io.BytesIO(deck))
    assert len(prs.slides) == 2 + min(6, len(ranked)) + 2
    assert any(sh.has_chart for sh in prs.slides[2].shapes)
