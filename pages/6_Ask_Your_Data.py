import streamlit as st
st.set_page_config(page_title="Ask Your Data", page_icon="💬", layout="wide")

from modules.state import require_data, source_badge
from modules.question_engine import answer_question

df = require_data()
source_badge()
st.title("💬 Ask Your Data")
st.write("Type a question using your column names. Answers come from fixed, safe pandas operations.")
st.caption("Try: 'Which category has the highest amount?', 'What is the average sales?', "
           "'Which month has the highest revenue?', 'Are sales and ads correlated?'")

q = st.text_input("Your question")
if q:
    st.success(answer_question(df, q))
