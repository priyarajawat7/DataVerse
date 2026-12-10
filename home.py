"""DataVerse home page: load data, then get an instant animated overview."""
import plotly.express as px
import streamlit as st

from modules.state import set_active, load_sample, get_active, source_badge, SAMPLE_FILES
from modules.preprocessing import load_file, excel_sheets, column_types, SUPPORTED_TYPES
from modules.quality import health_score
from modules.insight_engine import generate_insights
from modules.ui import (welcome_hero, stat_cards, info_cards, progress_bars, insights, style_fig,
                        case_thumbnail, svg_block)

MAX_ROWS = 200_000  # bigger files are sampled so every page stays fast
SAMPLE_CARDS = {  # sample -> (thumbnail, short subtitle)
    "Business - Product Sales": ("business", "Retail analytics"),
    "Environment - Air Quality": ("environment", "Pollution trends"),
    "Sports - T20 Matches": ("sports", "Match performance"),
    "Education - Student Performance": ("education", "Scores & study habits"),
    "Population - Regional Growth": ("population", "Regional growth"),
    "Finance - Personal Expenses": ("finance", "Spending patterns"),
}

source_badge()
welcome_hero()
stat_cards([
    ("📂", "Datasets loaded", len(st.session_state.get("datasets", {})), ""),
    ("🗂️", "Sample datasets", len(SAMPLE_FILES), ""),
    ("🧩", "Analysis tools", 18, ""),
    ("🤖", "ML models compared", 5, ""),
])

# ---------- 1. Load data ----------
st.markdown("### Bring your data")
with st.container(border=True, key="card_upload"):
    uploaded = st.file_uploader("Upload a file from your laptop", type=SUPPORTED_TYPES,
                                help="CSV, TSV, TXT, Excel (.xlsx) or JSON. Separators and text "
                                     "encodings are detected automatically.")
    if uploaded is not None:
        sheet = None
        try:
            sheets = excel_sheets(uploaded)
        except Exception:
            sheets = []
        if len(sheets) > 1:
            sheet = st.selectbox("This workbook has several sheets. Pick one:", sheets)
        signature = (uploaded.file_id, sheet)
        if st.session_state.get("last_upload") != signature:
            try:
                with st.spinner(f"Reading {uploaded.name}..."):
                    df = load_file(uploaded, sheet)
                note = ""
                if len(df) > MAX_ROWS:
                    note = f" Large file: a random sample of {MAX_ROWS:,} of {len(df):,} rows is used for speed."
                    df = df.sample(MAX_ROWS, random_state=42).sort_index().reset_index(drop=True)
                label = uploaded.name + (f" [{sheet}]" if sheet else "")
                set_active(df, label, is_sample=False)
                st.session_state["last_upload"] = signature
                st.session_state["upload_msg"] = (f"Loaded **{label}**: {df.shape[0]:,} rows, "
                                                  f"{df.shape[1]} columns.{note}")
                st.rerun()
            except Exception as e:
                st.error(f"Could not read this file. {e}")
        else:
            label = uploaded.name + (f" [{sheet}]" if sheet else "")
            if st.session_state.get("active_name") != label and label in st.session_state.get("datasets", {}):
                if st.button(f"Switch back to {label}", icon=":material/swap_horiz:"):
                    df, _ = st.session_state["datasets"][label]
                    set_active(df, label, is_sample=False)
                    st.rerun()
    if st.session_state.get("upload_msg") and not st.session_state.get("is_sample", True):
        st.success(st.session_state["upload_msg"])


def show_samples():
    st.markdown("### Try with Sample Datasets")
    st.caption("Made-up practice data, labelled SYNTHETIC everywhere.")
    for row in (list(SAMPLE_CARDS)[:3], list(SAMPLE_CARDS)[3:]):
        for col, key in zip(st.columns(3, gap="medium"), row):
            kind, sub = SAMPLE_CARDS[key]
            with col.container(border=True, key=f"card_sample_{kind}"):
                svg_block(case_thumbnail(kind))
                st.markdown(f'<div class="dv-case-title">{key.split(" - ")[1]}</div>'
                            f'<div class="dv-case-sub">{key.split(" - ")[0]} · {sub}</div>',
                            unsafe_allow_html=True)
                if st.button("Load dataset →", key=f"load_{kind}", use_container_width=True):
                    load_sample(key)
                    st.rerun()

df, name, is_sample = get_active()

# ---------- 2. Instant overview ----------
if df is None:
    show_samples()
    st.markdown("### How it works")
    info_cards([
        ("📥", "1. Upload", "Any CSV, Excel or JSON file from your laptop, or a ready-made sample."),
        ("🩺", "2. Health check", "An instant **0-100 data health score** with the problems listed."),
        ("🎞️", "3. Data Tour", "A step-by-step animated story of your data, ready to present."),
        ("🧠", "4. Go deeper", "Forecasting, clustering, outlier detection, what-if, and reports."),
    ])
    st.stop()

numeric, categorical, dates = column_types(df)
score, grade, checks, issues = health_score(df)

st.markdown(f"### Instant overview · {name}")
stat_cards([
    ("🧾", "Rows", len(df), ""),
    ("🧱", "Columns", df.shape[1], ""),
    ("🔢", "Numeric columns", len(numeric), ""),
    ("🩺", f"Data health (grade {grade})", score, "/100"),
])

left, mid, right = st.columns([1.1, 1, 1.4], gap="large")
with left:
    progress_bars(checks)
with mid:
    types = {"Numeric": len(numeric), "Text / category": len(categorical), "Date / time": len(dates)}
    fig = px.pie(names=list(types), values=list(types.values()), hole=0.62, title="Column types")
    fig.update_traces(textinfo="value", sort=False)
    st.plotly_chart(style_fig(fig, 260), use_container_width=True)
with right:
    st.markdown("**What to know first**")
    insights(issues[:2] + generate_insights(df)[1:3])

# ---------- 3. Next steps ----------
st.markdown("### Explore")
a1, a2 = st.columns(2)
a1.page_link("pages/16_Auto_Analyst.py", label="✨ Let the Auto-Analyst analyse everything (+ PowerPoint)",
             icon=":material/psychology:")
a2.page_link("pages/17_Live_Monitor.py", label="📡 Watch it live with real-time alerts", icon=":material/sensors:")
st.page_link("pages/18_Voice_Assistant.py", label="🎙️ Talk to DataVerse: ask questions out loud and hear the answers",
             icon=":material/mic:")
c1, c2, c3, c4, c5 = st.columns(5)
c1.page_link("pages/13_Data_Tour.py", label="Start the Data Tour", icon=":material/slideshow:")
c2.page_link("pages/15_Data_Galaxy.py", label="Enter the Data Galaxy", icon=":material/auto_awesome:")
c5.page_link("pages/14_Prediction_Lab.py", label="Predict with ML", icon=":material/model_training:")
if dates:
    c3.page_link("pages/11_Forecasting.py", label="Forecast the future", icon=":material/trending_up:")
else:
    c3.page_link("pages/5_Insights.py", label="Read insights", icon=":material/lightbulb:")
if len(numeric) >= 2:
    c4.page_link("pages/12_Clustering.py", label="Find hidden groups", icon=":material/hub:")
else:
    c4.page_link("pages/1_Dataset_Explorer.py", label="Explore the table", icon=":material/table_view:")

with st.expander("Peek at the first rows"):
    st.dataframe(df.head(50), use_container_width=True)

show_samples()
