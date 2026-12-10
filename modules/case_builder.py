"""Builds a case study for ANY dataset: description, questions answered from the data, and a chart."""
import pandas as pd
import plotly.express as px

import modules.ui  # noqa: F401  registers the "dataverse" Plotly template

from modules.preprocessing import column_types
from modules.anomaly_detection import iqr_outliers


def _is_id(df, col):
    low = col.lower()
    s = df[col]
    return low == "id" or low.endswith(("_id", " id")) or (
        pd.api.types.is_integer_dtype(s) and s.is_unique and s.is_monotonic_increasing)


def roles(df):
    """(measures, groups, dates): useful numbers, small categories, date columns."""
    numeric, categorical, dates = column_types(df)
    measures = [c for c in numeric if not _is_id(df, c) and df[c].nunique() > 1]
    groups = sorted([c for c in categorical if 2 <= df[c].nunique() <= 30], key=lambda c: df[c].nunique())
    return measures, groups, dates


def _time_series(df, d, m):
    t = df[[d, m]].dropna()
    span = (t[d].max() - t[d].min()).days
    rule = "YE" if span > 365 * 6 else "ME" if span > 90 else "D"
    return t.set_index(d)[m].resample(rule).sum(min_count=1).dropna(), rule


def build_case(df, name):
    """Return dict with description, qa (list of (question, answer)), and a Plotly figure."""
    measures, groups, dates = roles(df)
    rows, cols = df.shape
    listing = lambda xs: ", ".join(xs[:6]) + (" ..." if len(xs) > 6 else "") if xs else "none"
    description = (f"Your own dataset **{name}**: {rows:,} rows and {cols} columns. "
                   f"Measures: {listing(measures)}. Categories: {listing(groups)}. Dates: {listing(dates)}.")

    qa = []
    missing = df.isna().sum().sum() / max(df.size, 1)
    qa.append(("How big and how complete is the data?",
               f"{rows:,} rows × {cols} columns. {missing:.1%} of cells are empty and "
               f"{int(df.duplicated().sum()):,} rows are exact duplicates."))

    if groups and measures:
        g, m = groups[0], measures[0]
        means = df.groupby(g)[m].mean().dropna().sort_values(ascending=False)
        if len(means) >= 2:
            qa.append((f"Which {g} has the highest average {m}?",
                       f"**{means.index[0]}** ({means.iloc[0]:,.2f}). The lowest is "
                       f"**{means.index[-1]}** ({means.iloc[-1]:,.2f})."))
        totals = df.groupby(g)[m].sum().sort_values(ascending=False)
        if totals.sum():
            qa.append((f"Which {g} contributes the most {m} overall?",
                       f"**{totals.index[0]}** with {totals.iloc[0] / totals.sum():.0%} of the total."))
    elif groups:
        counts = df[groups[0]].value_counts()
        qa.append((f"What is the most common {groups[0]}?",
                   f"**{counts.index[0]}** ({counts.iloc[0]:,} rows, {counts.iloc[0] / counts.sum():.0%})."))

    if dates and measures:
        series, rule = _time_series(df, dates[0], measures[0])
        if len(series) >= 2:
            fmt = "%Y" if rule == "YE" else "%b %Y" if rule == "ME" else "%d %b %Y"
            first, last = series.iloc[0], series.iloc[-1]
            change = f"{(last - first) / abs(first) * 100:+.1f}%" if first else "n/a"
            qa.append((f"How does {measures[0]} change over time?",
                       f"From {series.index[0]:{fmt}} to {series.index[-1]:{fmt}} it changed {change}. "
                       f"The peak was **{series.idxmax():{fmt}}** ({series.max():,.2f})."))

    if len(measures) >= 2:
        corr = df[measures].corr()
        pairs = [(abs(corr.loc[a, b]), a, b) for i, a in enumerate(measures) for b in measures[i + 1:]
                 if pd.notna(corr.loc[a, b])]
        if pairs:
            _, a, b = max(pairs)
            r = corr.loc[a, b]
            strength = "strong" if abs(r) >= 0.7 else "moderate" if abs(r) >= 0.4 else "weak"
            qa.append(("Which two measures are most closely related?",
                       f"**{a}** and **{b}**: a {strength} {'positive' if r > 0 else 'negative'} "
                       f"correlation (r = {r:.2f}). This shows a link, not cause and effect."))

    if measures:
        m = measures[0]
        s = df[m].dropna()
        n_out = int(iqr_outliers(s).sum()) if len(s) else 0
        qa.append((f"Are there unusual values in {m}?",
                   f"{n_out:,} value(s) ({n_out / max(len(s), 1):.1%}) fall outside the usual IQR range. "
                   f"Typical values sit between {s.quantile(0.25):,.2f} and {s.quantile(0.75):,.2f}."
                   if n_out else f"No. All values fall inside the usual IQR range "
                                 f"({s.quantile(0.25):,.2f} to {s.quantile(0.75):,.2f} in the middle half)."))

    return {"description": description, "qa": qa, "fig": _chart(df, measures, groups, dates, name)}


def _chart(df, measures, groups, dates, name):
    if dates and measures:
        d, m = dates[0], measures[0]
        color = groups[0] if groups and df[groups[0]].nunique() <= 8 else None
        if color:
            parts = []
            for key, part in df.groupby(color):
                s, _ = _time_series(part, d, m)
                parts.append(pd.DataFrame({d: s.index, m: s.values, color: key}))
            data = pd.concat(parts) if parts else pd.DataFrame(columns=[d, m, color])
        else:
            s, _ = _time_series(df, d, m)
            data = pd.DataFrame({d: s.index, m: s.values})
        fig = px.line(data, x=d, y=m, color=color, markers=True, title=f"{m} over time")
    elif groups and measures:
        g, m = groups[0], measures[0]
        data = df.groupby(g, as_index=False)[m].mean().sort_values(m, ascending=False)
        fig = px.bar(data, x=g, y=m, color=g, title=f"Average {m} by {g}")
        fig.update_layout(showlegend=False)
    elif len(measures) >= 2:
        fig = px.scatter(df.sample(min(len(df), 3000), random_state=0), x=measures[0], y=measures[1],
                         color=groups[0] if groups else None, opacity=0.7,
                         title=f"{measures[0]} vs {measures[1]}")
    elif measures:
        fig = px.histogram(df, x=measures[0], nbins=30, title=f"Distribution of {measures[0]}")
    elif groups:
        data = df[groups[0]].value_counts().rename_axis(groups[0]).reset_index(name="rows")
        fig = px.bar(data, x=groups[0], y="rows", title=f"Rows per {groups[0]}")
    else:
        return None
    fig.update_layout(template="dataverse")
    return fig
