"""Basic tests for the core engine. Run with: python -m pytest -q"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pandas as pd
from modules.preprocessing import clean
from modules.anomaly_detection import iqr_outliers
from modules.question_engine import answer_question
from modules.insight_engine import generate_insights
from modules.chart_recommender import recommend
from modules.visualization_engine import aggregate, make_chart


def sample():
    return pd.DataFrame({"city": ["A", "A", "B", "B", "C"],
                         "sales": [10, 10, 20, 30, 500],
                         "ads": [1, 2, 3, 4, 5]})


def test_clean_removes_duplicates():
    df = pd.concat([sample(), sample().iloc[[0]]], ignore_index=True)
    assert len(clean(df)) == 5


def test_iqr_flags_big_value():
    assert iqr_outliers(sample()["sales"]).iloc[-1]


def test_question_highest_category():
    assert "**C**" in answer_question(sample(), "Which city has the highest sales?")


def test_insights_run():
    assert len(generate_insights(sample())) > 0


def test_chart_builds():
    fig = make_chart(aggregate(sample(), "city", "sales", None, "sum"), "Bar", "city", "sales")
    assert fig is not None


def test_recommendations_exist():
    assert recommend(sample())
