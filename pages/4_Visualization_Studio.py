import streamlit as st
st.set_page_config(page_title="Visualization Studio", page_icon="📊", layout="wide")

from modules.state import require_data, source_badge
from modules.preprocessing import column_types
from modules.visualization_engine import aggregate, make_chart
from modules.chart_recommender import recommend

df = require_data()
source_badge()
numeric, categorical, datetime = column_types(df)
all_cols = df.columns.tolist()

st.title("📊 Visualization Studio")

st.subheader("Build your chart")
c1, c2, c3 = st.columns(3)
chart_type = c1.selectbox("Chart type", ["Bar", "Line", "Area", "Pie", "Donut", "Scatter", "Histogram", "Box", "Heatmap"])
x = c2.selectbox("X axis / category", ["(none)"] + all_cols)
y = c3.selectbox("Y axis / value", ["(none)"] + numeric)
c4, c5, c6 = st.columns(3)
color = c4.selectbox("Colour / group", ["(none)"] + categorical)
agg = c5.selectbox("Aggregation", ["sum", "mean", "median", "count", "max", "min"])
fcol = c6.selectbox("Filter a category", ["(none)"] + categorical)

data = df
if fcol != "(none)":
    options = sorted(df[fcol].dropna().astype(str).unique())
    keep_vals = st.multiselect(f"Keep these {fcol} values", options, default=options)
    data = data[data[fcol].astype(str).isin(keep_vals)]

X = None if x == "(none)" else x
Y = None if y == "(none)" else y
C = None if color == "(none)" else color
try:
    needs_agg = chart_type in ["Bar", "Line", "Area", "Pie", "Donut"] and X and Y
    plot_df = aggregate(data.dropna(subset=[Y]), X, Y, C, agg) if needs_agg else data
    fig = make_chart(plot_df, chart_type, X, Y, C, title=f"{chart_type}: {Y or ''} by {X or ''}".strip())
    st.plotly_chart(fig, use_container_width=True)
except Exception as e:
    st.error(f"This chart can't be drawn with these choices. Details: {e}")

st.subheader("Smart recommendations")
st.caption("Suggested from the column types in your data.")
for ctype, rx, ry, reason in recommend(df)[:4]:
    st.markdown(f"**{ctype}**: {reason}")
    try:
        base = aggregate(df.dropna(subset=[ry]), rx, ry, None, "mean") if ctype in ("Line", "Bar") else df
        st.plotly_chart(make_chart(base, ctype, rx, ry), use_container_width=True)
    except Exception:
        st.caption("This recommendation could not be drawn for this dataset.")
