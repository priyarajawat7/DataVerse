"""DataVerse - Explore Data, Discover Stories. Entry point: builds the grouped sidebar navigation."""
import streamlit as st
st.set_page_config(page_title="DataVerse", page_icon="🌌", layout="wide")

from modules.ui import sidebar_brand


def page(path, title, icon, **kw):
    return st.Page(path, title=title, icon=f":material/{icon}:", **kw)


nav = st.navigation(expanded=True, pages={
    "Start": [
        page("home.py", "Home", "home", default=True),
        page("pages/18_Voice_Assistant.py", "Talk to DataVerse", "mic"),
        page("pages/16_Auto_Analyst.py", "Auto-Analyst", "psychology"),
        page("pages/13_Data_Tour.py", "Data Tour", "slideshow"),
        page("pages/15_Data_Galaxy.py", "Data Galaxy", "auto_awesome"),
    ],
    "Understand": [
        page("pages/1_Dataset_Explorer.py", "Dataset Explorer", "table_view"),
        page("pages/3_Data_Cleaning.py", "Data Cleaning", "cleaning_services"),
        page("pages/2_Case_Studies.py", "Case Studies", "menu_book"),
    ],
    "Visualise & explain": [
        page("pages/4_Visualization_Studio.py", "Visualization Studio", "bar_chart"),
        page("pages/5_Insights.py", "Insights", "lightbulb"),
        page("pages/6_Ask_Your_Data.py", "Ask Your Data", "chat"),
        page("pages/9_Storytelling.py", "Data Story", "auto_stories"),
    ],
    "Advanced analytics": [
        page("pages/14_Prediction_Lab.py", "Prediction Lab", "model_training"),
        page("pages/11_Forecasting.py", "Forecasting Lab", "trending_up"),
        page("pages/17_Live_Monitor.py", "Live Monitor", "sensors"),
        page("pages/12_Clustering.py", "Clustering Lab", "hub"),
        page("pages/7_Pattern_Detector.py", "Pattern Detector", "troubleshoot"),
        page("pages/8_What_If.py", "What-If Simulator", "tune"),
    ],
    "Share": [
        page("pages/10_Reports.py", "Reports", "description"),
    ],
})
sidebar_brand()
nav.run()
