"""Answers simple questions about the data using fixed, safe pandas operations.
No user text is ever executed as code."""
import pandas as pd
from modules.preprocessing import column_types

AGG_WORDS = {"average": "mean", "mean": "mean", "median": "median",
             "total": "sum", "sum": "sum",
             "maximum": "max", "highest": "max", "largest": "max", "most": "max",
             "minimum": "min", "lowest": "min", "smallest": "min", "least": "min"}


def _find(q, cols):
    return [c for c in cols if c.lower() in q]


def answer_question(df, question):
    q = question.lower().strip()
    if not q:
        return "Please type a question."
    numeric, categorical, datetime = column_types(df)
    nums, cats, dts = _find(q, numeric), _find(q, categorical), _find(q, datetime)

    if "how many rows" in q or "number of rows" in q:
        return f"There are {len(df):,} rows."

    if "correlat" in q:
        if len(nums) >= 2:
            r = df[nums[0]].corr(df[nums[1]])
            return f"The correlation between {nums[0]} and {nums[1]} is r = {r:.3f}."
        return "Name two numeric columns to check their correlation."

    if not nums:
        return ("I couldn't find a numeric column name in your question. "
                f"Use the exact column name. Numeric columns here: {', '.join(numeric) or 'none'}.")
    target = nums[0]
    asks_extreme = any(w in q for w in ["which", "highest", "lowest", "most", "least", "largest", "smallest"])

    if cats and asks_extreme:
        how = "mean" if ("average" in q or "mean" in q) else "sum"
        g = df.groupby(cats[0])[target].agg(how)
        want_low = any(w in q for w in ["lowest", "least", "smallest", "minimum"])
        key = g.idxmin() if want_low else g.idxmax()
        val = g.min() if want_low else g.max()
        word = "lowest" if want_low else "highest"
        return f"**{key}** has the {word} {how} of {target}: {val:,.2f}."

    if dts and asks_extreme and any(w in q for w in ["month", "year", "when", "date"]):
        freq = "Y" if "year" in q else "M"
        g = df.groupby(pd.to_datetime(df[dts[0]]).dt.to_period(freq))[target].sum()
        want_low = any(w in q for w in ["lowest", "least", "smallest"])
        key = g.idxmin() if want_low else g.idxmax()
        val = g.min() if want_low else g.max()
        word = "lowest" if want_low else "highest"
        return f"{key} has the {word} total {target}: {val:,.2f}."

    if "count" in q or "how many" in q:
        return f"{target} has {df[target].count():,} non-missing values."

    agg = next((v for k, v in AGG_WORDS.items() if k in q), "mean")
    value = df[target].agg(agg)
    return f"The {agg} of {target} is {value:,.2f}."
