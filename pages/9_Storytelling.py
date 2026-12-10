import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
st.set_page_config(page_title="Data Story", page_icon="🎬", layout="wide")

from modules.state import require_data, source_badge
from modules.preprocessing import column_types
from modules.insight_engine import generate_insights

df = require_data()
source_badge()
num_cols, cat_cols, _ = column_types(df)
st.title("🎬 Data Story")
st.caption("Work through the chapters. Every number comes from your data.")

st.header("Chapter 1: The numbers at a glance")
if num_cols:
    for col_, c in zip(st.columns(min(4, len(num_cols))), num_cols[:4]):
        col_.metric(f"Average {c}", f"{df[c].mean():,.2f}")

st.header("Chapter 2: Which group leads?")
cat = next((c for c in cat_cols if df[c].nunique() <= 30), None)
if cat and num_cols:
    agg_df = df.groupby(cat)[num_cols[0]].sum().sort_values(ascending=False).reset_index()
    agg_df.columns = [cat, "value"]
    # One frame per step; bars appear largest-first as the animation plays
    frames = pd.concat([
        agg_df.assign(step=k, value=np.where(np.arange(len(agg_df)) < k, agg_df["value"], 0))
        for k in range(1, len(agg_df) + 1)
    ], ignore_index=True)
    fig = px.bar(frames, x=cat, y="value", animation_frame="step",
                 category_orders={cat: agg_df[cat].tolist()}, template="dataverse",
                 title=f"Total {num_cols[0]} by {cat} (press play to reveal)")
    st.plotly_chart(fig, use_container_width=True)
    st.write(f"Top group: **{agg_df[cat].iloc[0]}** with a total {num_cols[0]} of "
             f"{agg_df['value'].iloc[0]:,.2f}.")
else:
    st.info("This story needs a category column and a numeric column.")

st.header("Chapter 3: Key findings")
for line in generate_insights(df)[:4]:
    st.markdown(f"- {line}")

st.header("Conclusion")
st.write("These findings describe this dataset only. Correlation is not causation, and "
         "What-If results are hypothetical.")
