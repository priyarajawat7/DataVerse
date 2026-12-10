import streamlit as st
st.set_page_config(page_title="Report Generator", page_icon="📄", layout="wide")

from modules.state import require_data, get_active, source_badge
from modules.insight_engine import generate_insights
from modules.report_generator import build_excel, build_pdf

df = require_data()
source_badge()
_, name, _ = get_active()
st.title("📄 Report Generator")
st.write("Reports include the dataset summary, cleaning notes, statistics, key findings and limitations.")

note = st.session_state.get("cleaning_note", "No cleaning applied in this session.")
st.caption(f"Cleaning note: {note}")

insights = generate_insights(df)
c1, c2 = st.columns(2)
c1.download_button("Download Excel report", build_excel(df, name, insights, note),
                   file_name="dataverse_report.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
c2.download_button("Download PDF report", build_pdf(df, name, insights, note),
                   file_name="dataverse_report.pdf", mime="application/pdf")
