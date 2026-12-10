import streamlit as st
st.set_page_config(page_title="Case Studies", page_icon="📚", layout="wide")

from modules.state import read_sample, load_sample, source_badge
from modules.insight_engine import generate_insights
from modules.visualization_engine import aggregate, make_chart
from modules.case_builder import build_case
from modules.ui import case_thumbnail, svg_block, esc

# Each case: description, questions, and one chart definition
CASES = {
    "Environment - Air Quality": {
        "description": "Monthly PM2.5, PM10 and NO2 readings for five fictional cities, 2023-2024. "
                       "Synthetic data for practice, not real measurements.",
        "questions": ["Which city has the highest average PM2.5?",
                      "Does pollution peak in winter months?",
                      "How strongly are PM2.5 and NO2 related?"],
        "chart": {"type": "Line", "x": "date", "y": "pm25", "color": "city", "agg": "mean"},
    },
    "Sports - T20 Matches": {
        "description": "Match-level scores for a fictional T20 league with made-up team names. "
                       "Synthetic data for practice.",
        "questions": ["Which team has the highest win rate?",
                      "Do higher run totals lead to wins?",
                      "Does the venue change scoring?"],
        "chart": {"type": "Bar", "x": "team", "y": "won", "color": None, "agg": "mean"},
    },
    "Business - Product Sales": {
        "description": "Monthly unit sales and revenue for five products across four regions. Synthetic data.",
        "questions": ["Which product earns the most revenue?",
                      "How do regions compare?",
                      "Is revenue growing over time?"],
        "chart": {"type": "Bar", "x": "product", "y": "revenue", "color": None, "agg": "sum"},
    },
    "Education - Student Performance": {
        "description": "Scores, attendance and weekly study hours for 300 fictional students. "
                       "Contains a few missing values and duplicates on purpose. Synthetic.",
        "questions": ["Are study hours related to maths scores?",
                      "Does attendance relate to English scores?",
                      "How much data is missing?"],
        "chart": {"type": "Scatter", "x": "study_hours_week", "y": "math", "color": None, "agg": None},
    },
    "Population - Regional Growth": {
        "description": "Yearly population for four fictional regions, 1990-2024. Synthetic.",
        "questions": ["Which region grows fastest?",
                      "How did populations change over the period?",
                      "Which region is the largest in 2024?"],
        "chart": {"type": "Line", "x": "year", "y": "population_millions", "color": "region", "agg": "sum"},
    },
    "Finance - Personal Expenses": {
        "description": "Expense transactions for one fictional person across 2024. Synthetic.",
        "questions": ["Which category takes the biggest share of spending?",
                      "What is the average transaction size?",
                      "Which month is most expensive?"],
        "chart": {"type": "Donut", "x": "category", "y": "amount", "color": None, "agg": "sum"},
    },
}

st.title("📚 Case Study Library")
st.caption("Your own uploaded data gets an automatic case study. The ready-made ones use SYNTHETIC "
           "samples, which are not real-world statistics.")

# Uploaded datasets first, then the ready-made sample cases
library = st.session_state.get("datasets", {})
own = [n for n, (_, smp) in library.items() if not smp]
OWN_PREFIX = "📂 Your data: "
options = [OWN_PREFIX + n for n in own] + list(CASES)
active_name = st.session_state.get("active_name")
if st.session_state.get("case_choice") not in options:
    st.session_state["case_choice"] = OWN_PREFIX + active_name if active_name in own else options[0]
source_badge()

THUMBS = {"Environment - Air Quality": "environment", "Sports - T20 Matches": "sports",
          "Business - Product Sales": "business", "Education - Student Performance": "education",
          "Population - Regional Growth": "population", "Finance - Personal Expenses": "finance"}


def _pick(option):
    st.session_state["case_choice"] = option


# Gallery: one illustrated card per case study, four per row
for start in range(0, len(options), 4):
    for col, opt in zip(st.columns(4, gap="small"), options[start:start + 4]):
        mine = opt.startswith(OWN_PREFIX)
        title = opt[len(OWN_PREFIX):] if mine else opt.split(" - ")[1]
        sub = "Your data · automatic case study" if mine else opt.split(" - ")[0] + " · synthetic"
        with col.container(border=True, key=f"card_case_{start}_{len(title)}_{abs(hash(opt))}"):
            svg_block(case_thumbnail("own" if mine else THUMBS[opt]))
            st.markdown(f'<div class="dv-case-title">{esc(title)}</div><div class="dv-case-sub">{esc(sub)}</div>',
                        unsafe_allow_html=True)
            selected = st.session_state["case_choice"] == opt
            st.button("✓ Selected" if selected else "Explore →", key=f"case_{start}_{opt}",
                      type="primary" if selected else "secondary", use_container_width=True,
                      on_click=_pick, args=(opt,))

choice = st.selectbox("Pick a case study", options, key="case_choice")

if choice.startswith(OWN_PREFIX):
    own_name = choice[len(OWN_PREFIX):]
    df = library[own_name][0]
    case = build_case(df, own_name)
    st.subheader(own_name)
    st.markdown(case["description"])
    st.markdown("**Analytical questions, answered from your data**")
    for q, a in case["qa"]:
        with st.container(border=True, key=f"card_qa_{abs(hash(q))}"):
            st.markdown(f"**❓ {q}**")
            st.markdown(a)
    if case["fig"] is not None:
        st.plotly_chart(case["fig"], use_container_width=True)
    st.subheader("Interpretation and key findings")
    for line in generate_insights(df)[:6]:
        st.markdown(f"- {line}")
    st.stop()

if not own:
    st.info("Upload your own file on the Home page and it will appear here as its own case study.")
case = CASES[choice]
df = read_sample(choice)  # read only: never replaces the user's active dataset
if st.button(f"Analyse '{choice}' in every module", icon=":material/play_arrow:"):
    load_sample(choice)
    st.rerun()

st.subheader(choice)
st.write(case["description"])
st.markdown("**Analytical questions**")
for q in case["questions"]:
    st.markdown(f"- {q}")

ch = case["chart"]
data = df.dropna(subset=[ch["y"]])
plot_df = aggregate(data, ch["x"], ch["y"], ch["color"], ch["agg"]) if ch["agg"] else data
fig = make_chart(plot_df, ch["type"], ch["x"], ch["y"], ch["color"], title=choice)
st.plotly_chart(fig, use_container_width=True)

st.subheader("Interpretation and key findings")
for line in generate_insights(df)[:6]:
    st.markdown(f"- {line}")
