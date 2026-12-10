import streamlit as st
st.set_page_config(page_title="Insights", page_icon="💡", layout="wide")

from modules.state import require_data, source_badge
from modules.insight_engine import generate_insights
from modules.preprocessing import column_types

df = require_data()
source_badge()
st.title("💡 Insight Engine")
st.caption("Every statement below is calculated from the active dataset.")

for line in generate_insights(df):
    st.markdown(f"- {line}")

numeric, _, _ = column_types(df)
if len(numeric) >= 2:
    st.subheader("Correlation matrix")
    st.dataframe(df[numeric].corr().round(3), use_container_width=True)
