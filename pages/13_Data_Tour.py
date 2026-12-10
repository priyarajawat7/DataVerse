import time

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
st.set_page_config(page_title="Data Tour", page_icon="🎞️", layout="wide")

from modules.state import require_data, source_badge, get_active
from modules.preprocessing import column_types
from modules.quality import health_score
from modules.insight_engine import generate_insights
from modules.ui import (stat_cards, info_cards, progress_bars, insights, dots, style_fig, PALETTE,
                        svg_block, tour_illustration)

df = require_data()
source_badge()
_, name, _ = get_active()
numeric, categorical, dates = column_types(df)


def is_id(col):
    s = df[col]
    low = col.lower()
    return low == "id" or low.endswith(("_id", " id")) or (
        pd.api.types.is_integer_dtype(s) and s.is_unique and s.is_monotonic_increasing)


measures = [c for c in numeric if not is_id(c) and df[c].nunique() > 1]
groups = [c for c in categorical if 2 <= df[c].nunique() <= 30]


def speed(fig, ms=350):
    """Smooth, slightly faster Plotly animations."""
    if fig.layout.updatemenus:
        fig.layout.updatemenus[0].buttons[0].args[1]["frame"]["duration"] = ms
        fig.layout.updatemenus[0].buttons[0].args[1]["transition"]["duration"] = ms * 0.8
    return fig


# ---------------- slides ----------------

def slide_meet():
    st.markdown(f"## 👋 Meet the data: {name}")
    stat_cards([("🧾", "Rows", len(df), ""), ("🧱", "Columns", df.shape[1], ""),
                ("🔢", "Measures (numbers)", len(measures), ""), ("🏷️", "Categories", len(groups), ""),
                ("📅", "Date columns", len(dates), "")])
    left, right = st.columns([1, 2], gap="large")
    with left:
        role = pd.DataFrame({"type": ["Number"] * len(numeric) + ["Text / category"] * len(categorical)
                             + ["Date / time"] * len(dates)})
        fig = px.pie(role, names="type", hole=0.6, title="What kind of columns?")
        st.plotly_chart(style_fig(fig, 300), use_container_width=True)
    with right:
        st.markdown("**A first look at the rows**")
        st.dataframe(df.head(8), use_container_width=True, height=300)


def slide_health():
    score, grade, checks, issues = health_score(df)
    st.markdown("## 🩺 How healthy is the data?")
    left, right = st.columns([1, 1.3], gap="large")
    with left:
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=score, number={"suffix": "/100", "font": {"size": 46}},
            title={"text": f"Data health · grade {grade}"},
            gauge={"axis": {"range": [0, 100]}, "bar": {"color": "#A855F7"},
                   "steps": [{"range": [0, 60], "color": "rgba(251,113,133,.25)"},
                             {"range": [60, 85], "color": "rgba(251,191,36,.2)"},
                             {"range": [85, 100], "color": "rgba(52,211,153,.2)"}]}))
        st.plotly_chart(style_fig(fig, 320), use_container_width=True)
    with right:
        progress_bars(checks)
        insights(issues)
    missing = df.isna().mean().mul(100).round(1)
    missing = missing[missing > 0].sort_values(ascending=False).head(15)
    if len(missing):
        fig = px.bar(x=missing.index, y=missing.values, labels={"x": "", "y": "% empty"},
                     title="Where are the gaps?", color=missing.values, color_continuous_scale="Purples")
        st.plotly_chart(style_fig(fig, 300), use_container_width=True)


def slide_shape():
    col = max(measures, key=lambda c: df[c].std() / (abs(df[c].mean()) + 1e-9))
    col = st.selectbox("Measure", measures, index=measures.index(col))
    s = df[col].dropna()
    st.markdown(f"## 📊 What does a typical **{col}** look like?")
    # Reveal the distribution in 10 growing waves of data
    order = s.sample(frac=1, random_state=1).reset_index(drop=True)
    waves = pd.concat([pd.DataFrame({col: order.iloc[: max(1, int(len(order) * k / 10))], "step": f"{k * 10}%"})
                       for k in range(1, 11)])
    edges = np.histogram_bin_edges(s, bins=30)
    fig = px.histogram(waves, x=col, animation_frame="step", range_x=[edges[0], edges[-1]],
                       title=f"Distribution of {col} (press ▶ to watch it build)",
                       color_discrete_sequence=["#A855F7"])
    counts, _ = np.histogram(s, bins=edges)
    fig.update_traces(xbins=dict(start=edges[0], end=edges[-1], size=edges[1] - edges[0]))
    fig.update_yaxes(range=[0, counts.max() * 1.15])
    fig.add_vline(x=s.mean(), line_dash="dash", line_color="#22D3EE", annotation_text="mean")
    fig.add_vline(x=s.median(), line_dash="dot", line_color="#FBBF24", annotation_text="median")
    st.plotly_chart(speed(style_fig(fig, 420)), use_container_width=True)
    skew = s.skew()
    shape = ("most values are low, with a few very high ones (right-skewed)" if skew > 1 else
             "most values are high, with a few very low ones (left-skewed)" if skew < -1 else
             "values are spread fairly evenly around the middle")
    info_cards([("🎯", "Typical value", f"Median **{s.median():,.2f}**, mean **{s.mean():,.2f}**"),
                ("↔️", "Range", f"From **{s.min():,.2f}** to **{s.max():,.2f}**"),
                ("🧭", "Shape", shape[0].upper() + shape[1:] + ".")])


def slide_leaders():
    g1, g2 = st.columns(2)
    group = g1.selectbox("Group by", groups)
    value = g2.selectbox("Measure", measures)
    st.markdown(f"## 🏆 Which **{group}** leads on **{value}**?")
    totals = df.groupby(group)[value].sum().sort_values(ascending=False)
    top = totals.head(12)
    if dates:
        # Bar-chart race: running total per period
        d = dates[0]
        t = df[[d, group, value]].dropna()
        t = t[t[group].isin(top.index)]
        span_days = (t[d].max() - t[d].min()).days
        freq = "M" if span_days > 60 else "D"
        t["period"] = t[d].dt.to_period("Y" if span_days > 3650 else freq).astype(str)
        grid = t.pivot_table(index="period", columns=group, values=value, aggfunc="sum").fillna(0).cumsum()
        race = grid.reset_index().melt(id_vars="period", var_name=group, value_name="running total")
        fig = px.bar(race, y=group, x="running total", color=group, orientation="h", animation_frame="period",
                     range_x=[0, grid.values.max() * 1.1], title=f"Race: running total of {value} (press ▶)",
                     color_discrete_sequence=PALETTE)
        fig.update_layout(showlegend=False, yaxis={"categoryorder": "total ascending"})
    else:
        # Bars grow from zero to their final value
        frames = pd.concat([pd.DataFrame({group: top.index, value: top.values * k / 10, "step": k})
                            for k in range(1, 11)])
        fig = px.bar(frames, x=group, y=value, color=group, animation_frame="step",
                     range_y=[min(0, top.min()) * 1.1, top.max() * 1.1],
                     category_orders={group: top.index.tolist()},
                     title=f"Total {value} by {group} (press ▶)", color_discrete_sequence=PALETTE)
        fig.update_layout(showlegend=False)
    st.plotly_chart(speed(style_fig(fig, 460)), use_container_width=True)
    share = totals.iloc[0] / totals.sum() * 100 if totals.sum() else 0
    info_cards([("🥇", "Leader", f"**{totals.index[0]}** with {totals.iloc[0]:,.2f} ({share:.0f}% of the total)"),
                ("🥈", "Runner-up", f"**{totals.index[1]}** with {totals.iloc[1]:,.2f}" if len(totals) > 1 else "—"),
                ("📉", "Last place", f"**{totals.index[-1]}** with {totals.iloc[-1]:,.2f}")])


def slide_relations():
    corr = df[measures].corr()
    pairs = [(abs(corr.loc[a, b]), a, b) for i, a in enumerate(measures) for b in measures[i + 1:]
             if pd.notna(corr.loc[a, b])]
    if not pairs:
        st.info("No pair of measures varies together enough to compare.")
        return
    _, a, b = max(pairs)
    r = corr.loc[a, b]
    st.markdown("## 🔗 What moves together?")
    left, right = st.columns([1, 1.2], gap="large")
    with left:
        fig = px.imshow(corr.round(2), text_auto=True, color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                        title="Correlation between every pair", aspect="auto")
        st.plotly_chart(style_fig(fig, 420), use_container_width=True)
    with right:
        pts = df[[a, b]].dropna()
        pts = pts.sample(min(len(pts), 3000), random_state=0)
        fig = px.scatter(pts, x=a, y=b, opacity=0.6, title=f"Strongest pair: {a} vs {b} (r = {r:.2f})",
                         color_discrete_sequence=["#818CF8"])
        if len(pts) > 2 and pts[a].std() > 0:
            slope, intercept = np.polyfit(pts[a], pts[b], 1)
            xs = np.linspace(pts[a].min(), pts[a].max(), 50)
            fig.add_trace(go.Scatter(x=xs, y=slope * xs + intercept, mode="lines", name="trend",
                                     line=dict(color="#F472B6", width=3)))
        st.plotly_chart(style_fig(fig, 420), use_container_width=True)
    strength = "strong" if abs(r) >= 0.7 else "moderate" if abs(r) >= 0.4 else "weak"
    direction = "rise together" if r > 0 else "move in opposite directions"
    insights([f"**{a}** and **{b}** {direction}: a {strength} relationship (r = {r:.2f}).",
              f"About **{r * r:.0%}** of the variation in {b} lines up with {a} (r²).",
              "Correlation shows a link, not proof that one causes the other."])


def slide_trend():
    c1, c2 = st.columns(2)
    d = c1.selectbox("Time column", dates)
    value = c2.selectbox("Measure", measures)
    t = df[[d, value]].dropna()
    span_days = (t[d].max() - t[d].min()).days
    rule = "YE" if span_days > 3650 * 2 else "ME" if span_days > 90 else "D"
    series = t.set_index(d)[value].resample(rule).sum(min_count=1).dropna()
    if len(series) < 3:
        st.info("Not enough time periods to show a trend.")
        return
    st.markdown(f"## 📈 How is **{value}** changing over time?")
    frames = pd.concat([pd.DataFrame({"date": series.index[:k], value: series.values[:k], "step": k})
                        for k in range(2, len(series) + 1, max(1, len(series) // 40))]
                       + [pd.DataFrame({"date": series.index, value: series.values, "step": len(series)})])
    fig = px.line(frames, x="date", y=value, animation_frame="step", markers=True,
                  range_x=[series.index.min(), series.index.max()],
                  range_y=[series.min() * 0.95 if series.min() > 0 else series.min() * 1.05, series.max() * 1.05],
                  title=f"{value} over time (press ▶ to draw it)", color_discrete_sequence=["#A855F7"])
    st.plotly_chart(speed(style_fig(fig, 440), 120), use_container_width=True)
    first, last = series.iloc[0], series.iloc[-1]
    change = (last - first) / abs(first) * 100 if first else 0
    fmt = "%Y" if rule == "YE" else "%b %Y" if rule == "ME" else "%d %b %Y"
    info_cards([("🚀" if change >= 0 else "📉", "Overall change",
                 f"**{change:+.1f}%** from {series.index[0]:{fmt}} to {series.index[-1]:{fmt}}"),
                ("⛰️", "Best period", f"**{series.idxmax():{fmt}}** ({series.max():,.2f})"),
                ("🕳️", "Weakest period", f"**{series.idxmin():{fmt}}** ({series.min():,.2f})")])


def slide_takeaways():
    st.markdown("## 🎯 Key takeaways")
    score, grade, _, _ = health_score(df)
    lines = [f"Data health is **{score}/100 (grade {grade})**."] + generate_insights(df)[1:8]
    insights(lines, delay=0.25)
    st.caption("Every statement is calculated from this dataset. Patterns are not proof of cause and effect.")
    st.page_link("pages/10_Reports.py", label="Download the full report (PDF / Excel)", icon=":material/download:")


slides = [("Meet the data", slide_meet), ("Health check", slide_health)]
if measures:
    slides.append(("Distribution", slide_shape))
if measures and groups:
    slides.append(("Leaders", slide_leaders))
if len(measures) >= 2:
    slides.append(("Relationships", slide_relations))
if measures and dates:
    slides.append(("Trend", slide_trend))
slides.append(("Takeaways", slide_takeaways))

titles = [t for t, _ in slides]
step = min(st.session_state.get("tour_step", 0), len(slides) - 1)

head, art = st.columns([3, 1], vertical_alignment="center")
with head:
    st.title("🎞️ Data Tour")
    st.caption("Welcome to your guided tour! An animated walk through your dataset. "
               "Use Next / Back, jump to any chapter, or switch on Auto-play.")
with art:
    svg_block(tour_illustration(), cls="dv-tour-art")
jump = st.segmented_control("Chapter", titles, default=titles[step], label_visibility="collapsed",
                            key=f"tour_jump_{step}")
if jump and titles.index(jump) != step:
    st.session_state["tour_step"] = titles.index(jump)
    st.rerun()
st.progress((step + 1) / len(slides), text=f"Chapter {step + 1} of {len(slides)}: {titles[step]}")

# Presentation mode: chapters advance on their own and loop back to the start
a1, a2, _ = st.columns([1.2, 1.5, 3])
auto = a1.toggle("▶ Auto-play", key="tour_auto", help="Presentation mode: moves to the next chapter by itself.")
secs = a2.select_slider("Seconds per chapter", [5, 8, 10, 15, 20, 30], value=10, key="tour_secs",
                        disabled=not auto, label_visibility="collapsed")
if auto:
    st.session_state.setdefault("tour_last_move", time.time())

    @st.fragment(run_every=1)
    def _autoplay():
        left = secs - (time.time() - st.session_state["tour_last_move"])
        if left <= 0:
            st.session_state["tour_step"] = (step + 1) % len(slides)
            st.session_state["tour_last_move"] = time.time()
            st.rerun(scope="app")
        st.caption(f"⏱️ Next chapter in {max(0, int(left + 0.99))} s")

    _autoplay()
else:
    st.session_state.pop("tour_last_move", None)

with st.container(border=True, key="card_tour"):
    slides[step][1]()

dots(len(slides), step)
b1, _, b2 = st.columns([1, 4, 1])
if b1.button("← Back", use_container_width=True, disabled=step == 0):
    st.session_state["tour_step"] = step - 1
    st.session_state["tour_last_move"] = time.time()
    st.rerun()
if b2.button("Next →", type="primary", use_container_width=True, disabled=step == len(slides) - 1):
    st.session_state["tour_step"] = step + 1
    st.session_state["tour_last_move"] = time.time()
    st.rerun()
