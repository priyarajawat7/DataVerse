import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
st.set_page_config(page_title="Hidden Pattern Detector", page_icon="🕵️", layout="wide")

from modules.state import require_data, source_badge
from modules.preprocessing import column_types
from modules.anomaly_detection import iqr_outliers, zscore_outliers, isolation_forest_outliers

df = require_data()
source_badge()
num_cols, _, dt_cols = column_types(df)
st.title("🕵️ Hidden Pattern Detector")

if not num_cols:
    st.warning("This dataset has no numeric columns to analyse.")
    st.stop()

method = st.radio("Method", ["IQR", "Z-score", "Isolation Forest"], horizontal=True)
with st.expander("How this works and its limits"):
    st.markdown(
        "- **IQR**: flags values more than 1.5 x IQR below Q1 or above Q3. Simple and robust, "
        "but it looks at one column at a time.\n"
        "- **Z-score**: flags values far from the mean in standard-deviation units. It assumes "
        "roughly bell-shaped data and is itself pulled by extreme values.\n"
        "- **Isolation Forest**: looks at several columns together and isolates unusual rows. "
        "It needs enough rows and gives a flag, not proof of an error.\n\n"
        "Flags show *unusual*, not *wrong*. Check each one before acting on it.")

if method == "Isolation Forest":
    cols = st.multiselect("Columns to use", num_cols, default=num_cols[:3])
    if len(cols) < 2:
        st.info("Pick at least two numeric columns.")
        st.stop()
    target = cols[0]
    flags = isolation_forest_outliers(df, cols).reindex(df.index, fill_value=False)
else:
    target = st.selectbox("Column", num_cols)
    if method == "IQR":
        flags = iqr_outliers(df[target])
    else:
        thr = st.slider("Z-score threshold", 2.0, 4.0, 3.0, 0.1)
        flags = zscore_outliers(df[target], thr)
    flags = flags.reindex(df.index, fill_value=False)

st.metric("Unusual observations flagged", int(flags.sum()))
plot_df = pd.DataFrame({"row": np.arange(len(df)), "value": df[target].values,
                        "flag": np.where(flags.values, "Unusual", "Typical")})
fig = px.scatter(plot_df, x="row", y="value", color="flag", title=f"{method} flags on {target}",
                 color_discrete_map={"Unusual": "#F472B6", "Typical": "#818CF8"}, template="dataverse")
st.plotly_chart(fig, use_container_width=True)
if flags.sum():
    st.dataframe(df[flags.values].head(200), use_container_width=True)

if dt_cols:
    st.subheader("Sudden increases and decreases")
    dcol = dt_cols[0]
    vcol = st.selectbox("Value to track", num_cols, key="jump_col")
    thr_pct = st.slider("Flag month-to-month change above (%)", 10, 200, 50)
    ts = df[[dcol, vcol]].dropna().copy()
    ts[dcol] = pd.to_datetime(ts[dcol], errors="coerce")
    ts = ts.dropna()
    if ts.empty:
        st.info("No usable dates found in this column.")
    else:
        monthly = ts.groupby(ts[dcol].dt.to_period("M"))[vcol].sum().sort_index()
        change = monthly.pct_change() * 100
        jumps = change[change.abs() > thr_pct].dropna()
        if jumps.empty:
            st.write("No month-to-month jump above the threshold.")
        else:
            st.dataframe(jumps.round(1).to_frame("Change %"), use_container_width=True)
