"""Shared session state: the active dataset every page works on, plus every dataset loaded this session."""
from pathlib import Path
import pandas as pd
import streamlit as st
from modules.preprocessing import try_parse_dates
from modules.ui import apply_theme, banner

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASETS_DIR = PROJECT_ROOT / "datasets"

# Sample name -> (folder, file). All samples are SYNTHETIC.
SAMPLE_FILES = {
    "Environment - Air Quality": ("environment", "air_quality_synthetic.csv"),
    "Sports - T20 Matches": ("sports", "t20_matches_synthetic.csv"),
    "Business - Product Sales": ("business", "product_sales_synthetic.csv"),
    "Education - Student Performance": ("education", "student_performance_synthetic.csv"),
    "Population - Regional Growth": ("population", "regional_population_synthetic.csv"),
    "Finance - Personal Expenses": ("finance", "personal_expenses_synthetic.csv"),
}


def set_active(df, name, is_sample):
    st.session_state["active_df"] = df
    st.session_state["active_name"] = name
    st.session_state["is_sample"] = is_sample
    st.session_state.setdefault("datasets", {})[name] = (df, is_sample)


def read_sample(key):
    """Read a sample WITHOUT making it the active dataset."""
    folder, filename = SAMPLE_FILES[key]
    return try_parse_dates(pd.read_csv(DATASETS_DIR / folder / filename))


def load_sample(key):
    df = read_sample(key)
    set_active(df, key, True)
    return df


def get_active():
    return (st.session_state.get("active_df"),
            st.session_state.get("active_name"),
            st.session_state.get("is_sample", False))


def require_data():
    apply_theme()
    df, _, _ = get_active()
    if df is None:
        st.markdown("## No dataset yet")
        st.info("Upload your own file (CSV, Excel or JSON) or pick a sample on the Home page first.")
        try:
            st.page_link("home.py", label="Go to Home to load data", icon=":material/upload:")
        except Exception:  # page registry not ready (e.g. first load straight onto a sub-page)
            pass
        st.stop()
    return df


def _switch_dataset():
    choice = st.session_state.get("dv_switch")
    lib = st.session_state.get("datasets", {})
    if choice in lib:
        df, is_sample = lib[choice]
        set_active(df, choice, is_sample)


def source_badge():
    """Theme + 'Now analysing' banner on the page + dataset switcher in the sidebar."""
    apply_theme()
    df, name, is_sample = get_active()
    if not name:
        return
    banner(name, len(df), df.shape[1], is_sample)
    lib = st.session_state.get("datasets", {})
    names = list(lib)
    if name in names:
        st.session_state["dv_switch"] = name
        st.sidebar.selectbox("Active dataset", names, key="dv_switch", on_change=_switch_dataset,
                             help="Every dataset you loaded this session. Switch any time.")
    st.sidebar.caption("SYNTHETIC SAMPLE" if is_sample else "YOUR UPLOAD")
