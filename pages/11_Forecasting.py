import pandas as pd
import plotly.graph_objects as go
import streamlit as st
st.set_page_config(page_title="Forecasting Lab", page_icon="📈", layout="wide")

from modules.state import require_data, source_badge
from modules.preprocessing import column_types
from modules.forecasting import (FREQUENCIES, MODELS, date_candidates, suggest_frequency,
                                 to_datetime, build_series, backtest, forecast)

df = require_data()
source_badge()
num_cols, cat_cols, _ = column_types(df)
st.title("📈 Forecasting Lab")
st.caption("Forecasts are ESTIMATES based on past patterns. They are not guaranteed future values.")

dates = date_candidates(df)
if not dates:
    st.warning("This dataset has no date or year column, so it cannot be forecast.")
    st.stop()
values = [c for c in num_cols if c not in dates]
if not values:
    st.warning("This dataset has no numeric column to forecast.")
    st.stop()

with st.expander("How this works"):
    st.markdown(
        "1. The data is turned into **one value per period** (for example, total revenue per month).\n"
        "2. The last few periods are hidden and every model tries to predict them. This is a "
        "**backtest**. With more than one fold, the test repeats on earlier windows "
        "(**rolling-origin cross-validation**), and the scores are averaged.\n"
        "3. Models are ranked by **RMSE** (typical error size, with big misses punished more). "
        "**MAE** is the average miss and **MAPE** is the average miss as a percentage.\n"
        "4. The chosen model is retrained on all the data and projects forward. The shaded band is an "
        "approximate 95% range built from the backtest error, and it widens further ahead.\n\n"
        "**Models:** Naive (repeat the last value), Seasonal Naive (repeat last season), Drift (straight line), "
        "Linear Trend + Seasonality (ridge regression with sine/cosine terms), Holt-Winters (exponential "
        "smoothing of level, trend and season), and Random Forest on recent changes.\n\n"
        "The simple models are **baselines**. A complex model is only useful if it beats them.")

c1, c2, c3, c4 = st.columns(4)
date_col = c1.selectbox("Time column", dates)
value_col = c2.selectbox("Value to forecast", values)
default_freq = suggest_frequency(to_datetime(df[date_col]))
freq = c3.selectbox("Period", list(FREQUENCIES), index=list(FREQUENCIES).index(default_freq),
                    format_func=lambda f: FREQUENCIES[f][0])
agg = c4.selectbox("Combine values in a period by", ["sum", "mean"])

subset = df
group_cols = [c for c in cat_cols if 1 < df[c].nunique() <= 50]
if group_cols:
    g1, g2 = st.columns(2)
    group_col = g1.selectbox("Optional: forecast one group only", ["(all rows)"] + group_cols)
    if group_col != "(all rows)":
        group_val = g2.selectbox(f"{group_col} value", sorted(df[group_col].dropna().astype(str).unique()))
        subset = df[df[group_col].astype(str) == group_val]

series = build_series(subset, date_col, value_col, freq, agg)
m = FREQUENCIES[freq][1]
n = len(series)
if n < 8:
    st.warning(f"Only {n} periods after grouping. At least 8 are needed. Try a shorter period.")
    st.stop()

s1, s2, s3 = st.columns(3)
max_test = max(2, min(n // 3, 24))
test_size = s1.slider("Periods held out for testing", 2, max_test, min(max(2, m if m > 1 else 3), max_test))
max_folds = max(1, min(5, (n - 6) // test_size))
folds = s2.slider("Cross-validation folds", 1, max_folds, min(3, max_folds))
horizon = s3.slider("Periods to forecast ahead", 1, 36, min(max(m, 6), 36))

with st.spinner("Training and testing models..."):
    board, preds = backtest(series, test_size, m, folds)
if board.empty:
    st.error("No model could be evaluated on this series.")
    st.stop()

st.subheader("Model leaderboard")
best = board.loc[0, "Model"]
naive_rmse = board.loc[board["Model"] == "Naive", "RMSE"]
st.dataframe(board.style.format({"MAE": "{:,.2f}", "RMSE": "{:,.2f}", "MAPE %": "{:.1f}"})
             .highlight_min(subset=["RMSE"], color="#EDE9FE"), use_container_width=True)
if len(naive_rmse) and naive_rmse.iloc[0] > 0:
    gain = (1 - board.loc[0, "RMSE"] / naive_rmse.iloc[0]) * 100
    st.success(f"Best model: **{best}**. Its RMSE is {gain:.0f}% lower than the Naive baseline.")
model_name = st.selectbox("Model to use for the forecast", board["Model"].tolist(), index=0)

# Backtest chart: actual vs each model on the latest fold
test_index = series.index[-test_size:]
fig_bt = go.Figure()
fig_bt.add_trace(go.Scatter(x=series.index, y=series.values, name="Actual", line=dict(color="#1E1B4B")))
for name in board["Model"].head(3):
    if name in preds:
        fig_bt.add_trace(go.Scatter(x=test_index, y=preds[name], name=name, line=dict(dash="dot")))
fig_bt.add_vrect(x0=test_index[0], x1=test_index[-1], fillcolor="#A855F7", opacity=0.08, line_width=0)
fig_bt.update_layout(template="dataverse", title="Backtest: top 3 models on the held-out periods",
                     height=380, margin=dict(t=50, b=10))
st.plotly_chart(fig_bt, use_container_width=True)

# Final forecast
rmse = float(board.loc[board["Model"] == model_name, "RMSE"].iloc[0])
fc = forecast(series, model_name, horizon, m, rmse, test_size)
fig = go.Figure()
fig.add_trace(go.Scatter(x=series.index, y=series.values, name="Actual", line=dict(color="#818CF8")))
fig.add_trace(go.Scatter(x=list(fc.index) + list(fc.index[::-1]),
                         y=list(fc["upper"]) + list(fc["lower"][::-1]),
                         fill="toself", fillcolor="rgba(168,85,247,0.2)", line=dict(width=0),
                         name="Approx. 95% range", hoverinfo="skip"))
fig.add_trace(go.Scatter(x=fc.index, y=fc["forecast"], name=f"Forecast ({model_name})",
                         line=dict(color="#A855F7", width=3)))
fig.update_layout(template="dataverse", title=f"{value_col}: {horizon}-period forecast",
                  height=450, margin=dict(t=50, b=10))
st.plotly_chart(fig, use_container_width=True)

last, end = series.iloc[-1], fc["forecast"].iloc[-1]
change = (end / last - 1) * 100 if last else float("nan")
k1, k2, k3 = st.columns(3)
k1.metric("Last actual value", f"{last:,.2f}")
k2.metric(f"Forecast at {fc.index[-1]:%b %Y}", f"{end:,.2f}", delta=f"{change:+.1f}%")
k3.metric("Typical error (backtest RMSE)", f"{rmse:,.2f}")

table = fc.copy()
table.index = table.index.strftime("%Y-%m-%d")
st.dataframe(table.style.format("{:,.2f}"), use_container_width=True)
st.download_button("Download forecast (CSV)", table.to_csv().encode(), "forecast.csv", "text/csv")
