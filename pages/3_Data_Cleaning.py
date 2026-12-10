import streamlit as st
st.set_page_config(page_title="Data Cleaning Studio", page_icon="🧹", layout="wide")

import pandas as pd
from modules.state import require_data, source_badge, get_active, set_active
from modules.preprocessing import clean, profile, column_types
from modules.anomaly_detection import iqr_outliers

df_orig = require_data()
source_badge()
_, name, is_sample = get_active()

st.title("🧹 Data Cleaning Studio")
st.caption("The cleaned version updates as you change options. The original is never changed.")

all_cols = df_orig.columns.tolist()
num_cols, _, _ = column_types(df_orig)

st.subheader("1. Columns and types")
keep = st.multiselect("Columns to keep", all_cols, default=all_cols)
conv_col = st.selectbox("Convert a column's type (optional)", ["(none)"] + all_cols)
conv_to = st.selectbox("Convert to", ["numeric", "text", "datetime"])

st.subheader("2. Missing values and duplicates")
drop_dupes = st.checkbox("Remove duplicate rows", value=True)
drop_rows = st.checkbox("Drop rows with any missing value (instead of filling)", value=False)
fill_how = st.selectbox("Fill missing numbers with", ["median", "mean"])

st.subheader("3. Outliers and filtering")
remove_out = st.checkbox("Remove outliers in numeric columns (IQR rule)", value=False)
filter_col = st.selectbox("Filter by a numeric range (optional)", ["(none)"] + num_cols)
range_sel = None
if filter_col != "(none)":
    lo, hi = float(df_orig[filter_col].min()), float(df_orig[filter_col].max())
    if lo < hi:
        range_sel = st.slider(f"Keep {filter_col} between", lo, hi, (lo, hi))

# Build the cleaned version
work = df_orig.copy()
if conv_col != "(none)":
    try:
        if conv_to == "numeric":
            work[conv_col] = pd.to_numeric(work[conv_col], errors="coerce")
        elif conv_to == "text":
            work[conv_col] = work[conv_col].astype(str)
        else:
            work[conv_col] = pd.to_datetime(work[conv_col], errors="coerce")
    except Exception as e:
        st.error(f"Conversion failed: {e}")
if keep:
    work = work[keep]
else:
    st.warning("Select at least one column to keep.")

cleaned = clean(work, drop_dupes=drop_dupes, fill_numeric=fill_how, drop_missing_rows=drop_rows)
if remove_out:
    mask = pd.Series(False, index=cleaned.index)
    for c in [c for c in num_cols if c in cleaned.columns]:
        mask = mask | iqr_outliers(cleaned[c]).reindex(cleaned.index, fill_value=False)
    cleaned = cleaned[~mask]
if range_sel and filter_col in cleaned.columns:
    cleaned = cleaned[cleaned[filter_col].between(*range_sel)]
cleaned = cleaned.reset_index(drop=True)

st.subheader("4. Before vs after")
p0, p1 = profile(df_orig), profile(cleaned)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Rows", f"{p1['rows']:,}", delta=int(p1["rows"] - p0["rows"]))
c2.metric("Missing values", p1["missing_total"], delta=int(p1["missing_total"] - p0["missing_total"]), delta_color="inverse")
c3.metric("Duplicate rows", p1["duplicates"], delta=int(p1["duplicates"] - p0["duplicates"]), delta_color="inverse")
c4.metric("Columns", p1["cols"], delta=int(p1["cols"] - p0["cols"]))

st.subheader("5. Validation checks")
checks = [
    ("No duplicate rows", cleaned.duplicated().sum() == 0),
    ("No missing values", cleaned.isna().sum().sum() == 0),
    ("At least one row left", len(cleaned) > 0),
]
for label, ok in checks:
    (st.success if ok else st.warning)(f"{'✅' if ok else '⚠️'} {label}")

left, right = st.columns(2)
with left:
    st.markdown("**Original**")
    st.dataframe(df_orig.head(50), use_container_width=True)
with right:
    st.markdown("**Cleaned**")
    st.dataframe(cleaned.head(50), use_container_width=True)

st.download_button("Download cleaned dataset (CSV)", cleaned.to_csv(index=False),
                   file_name="cleaned_dataset.csv", mime="text/csv")
if st.button("Use cleaned data in the other modules"):
    set_active(cleaned, f"{name} (cleaned)", is_sample)
    st.session_state["cleaning_note"] = (f"Original rows: {len(df_orig):,}. Cleaned rows: {len(cleaned):,}. "
                                         f"Duplicates before cleaning: {p0['duplicates']}. "
                                         f"Missing values before cleaning: {p0['missing_total']}.")
    st.success("Done. The other modules now use the cleaned data.")
