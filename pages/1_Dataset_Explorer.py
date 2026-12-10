import streamlit as st
st.set_page_config(page_title="Dataset Explorer", page_icon="🔎", layout="wide")

from modules.state import require_data, source_badge
from modules.preprocessing import column_types, profile

df = require_data()
source_badge()
st.title("🔎 Dataset Explorer")

p = profile(df)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Rows", f"{p['rows']:,}")
c2.metric("Columns", p["cols"])
c3.metric("Missing values", p["missing_total"])
c4.metric("Duplicate rows", p["duplicates"])

st.subheader("Preview")
st.dataframe(df.head(100), use_container_width=True)

numeric, categorical, datetime = column_types(df)
left, right = st.columns(2)
with left:
    st.markdown("**Column types**")
    st.write(f"Numeric: {', '.join(numeric) or 'none'}")
    st.write(f"Categorical: {', '.join(categorical) or 'none'}")
    st.write(f"Date/time: {', '.join(datetime) or 'none'}")
    st.markdown("**Data types**")
    st.dataframe(df.dtypes.astype(str).rename("dtype").to_frame(), use_container_width=True)
with right:
    st.markdown("**Missing values per column**")
    st.dataframe(df.isna().sum().rename("missing").to_frame(), use_container_width=True)

st.subheader("Descriptive statistics")
st.dataframe(df.describe(include="all").T, use_container_width=True)

st.download_button("Download this dataset (CSV)", df.to_csv(index=False),
                   file_name="dataset.csv", mime="text/csv")
