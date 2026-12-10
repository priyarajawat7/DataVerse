"""Builds plain-English insights from real calculations on the dataset."""
import pandas as pd
from modules.preprocessing import column_types
from modules.anomaly_detection import iqr_outliers


def generate_insights(df):
    numeric, categorical, datetime = column_types(df)
    out = [f"The dataset has {len(df):,} rows and {df.shape[1]} columns."]

    # Basic statistics and outliers for numeric columns
    for c in numeric[:6]:
        s = df[c].dropna()
        if s.empty:
            continue
        out.append(f"**{c}**: mean {s.mean():,.2f}, median {s.median():,.2f}, "
                   f"highest {s.max():,.2f}, lowest {s.min():,.2f}.")
        n_out = int(iqr_outliers(s).sum())
        if n_out:
            out.append(f"{c} has {n_out} value(s) outside the usual IQR range "
                       f"({n_out / len(s):.1%} of values). Worth checking.")

    # Category comparisons
    for cat in categorical[:2]:
        if not 2 <= df[cat].nunique() <= 25:
            continue
        for num in numeric[:3]:
            g = df.groupby(cat)[num].mean().sort_values(ascending=False)
            msg = (f"Average **{num}** is highest for **{g.index[0]}** ({g.iloc[0]:,.2f}) "
                   f"and lowest for **{g.index[-1]}** ({g.iloc[-1]:,.2f})")
            if g.iloc[-1] != 0:
                gap = (g.iloc[0] - g.iloc[-1]) / abs(g.iloc[-1]) * 100
                msg += f", a gap of {gap:.1f}%"
            out.append(msg + ".")

    # Change over time (first month vs last month)
    if datetime and numeric:
        dt, num = datetime[0], numeric[0]
        ts = df[[dt, num]].dropna().copy()
        ts[dt] = pd.to_datetime(ts[dt], errors="coerce")
        ts = ts.dropna()
        if not ts.empty:
            monthly = ts.groupby(ts[dt].dt.to_period("M"))[num].sum().sort_index()
            if len(monthly) >= 2 and monthly.iloc[0] != 0:
                change = (monthly.iloc[-1] - monthly.iloc[0]) / abs(monthly.iloc[0]) * 100
                out.append(f"From {monthly.index[0]} to {monthly.index[-1]}, the monthly total of "
                           f"**{num}** changed {change:+.1f}%. This is a simple first-vs-last comparison, not a trend model.")

    # Correlations
    if len(numeric) >= 2:
        corr = df[numeric].corr()
        pairs = []
        for i, a in enumerate(numeric):
            for b in numeric[i + 1:]:
                r = corr.loc[a, b]
                if pd.notna(r):
                    pairs.append((abs(r), a, b, r))
        for _, a, b, r in sorted(pairs, reverse=True)[:3]:
            strength = "strong" if abs(r) >= 0.7 else "moderate" if abs(r) >= 0.4 else "weak"
            direction = "positive" if r > 0 else "negative"
            out.append(f"**{a}** and **{b}** have a {strength} {direction} correlation (r = {r:.2f}). "
                       "Correlation does not prove that one causes the other.")
    return out
