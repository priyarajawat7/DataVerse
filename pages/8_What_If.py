import pandas as pd
import plotly.express as px
import streamlit as st
st.set_page_config(page_title="What-If Simulator", page_icon="🔮", layout="wide")

from modules.state import require_data, source_badge
from modules.preprocessing import column_types

df = require_data()
source_badge()
num_cols, _, _ = column_types(df)
st.title("🔮 What-If Simulator")
st.caption("Simulated results are HYPOTHETICAL. They are not observed data.")

if not num_cols:
    st.warning("This dataset has no numeric columns.")
    st.stop()

col = st.selectbox("Numeric column to change", num_cols)
pct = st.slider("Change by (%)", -50, 50, 15)

sim = df[col] * (1 + pct / 100)
orig_stats = {"Total": df[col].sum(), "Average": df[col].mean(),
              "Median": df[col].median(), "Max": df[col].max()}
sim_stats = {"Total": sim.sum(), "Average": sim.mean(),
             "Median": sim.median(), "Max": sim.max()}
table = pd.DataFrame({"Original (actual)": orig_stats, "Simulated (hypothetical)": sim_stats})

left, right = st.columns(2)
with left:
    st.dataframe(table.style.format("{:,.2f}"), use_container_width=True)
    st.metric(f"Total {col}: hypothetical", f"{sim.sum():,.2f}",
              delta=f"{sim.sum() - df[col].sum():,.2f} vs actual")
with right:
    melted = table.reset_index().rename(columns={"index": "Measure"}).melt(
        id_vars="Measure", var_name="Scenario", value_name="Value")
    fig = px.bar(melted, x="Measure", y="Value", color="Scenario", barmode="group",
                 template="dataverse", title=f"{col}: actual vs simulated ({pct:+d}%)")
    st.plotly_chart(fig, use_container_width=True)
