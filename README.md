# DataVerse – Explore Data, Discover Stories

DataVerse is a Python and Streamlit app for data visualisation and interpretation.
You can upload your own CSV or Excel file, or try one of six synthetic sample datasets,
then clean the data, make charts, read automatic insights, and export a report.

## Setup

1. Install Python 3.10 or newer.
2. Open a terminal in the DataVerse folder.
3. Create and activate a virtual environment (optional but recommended):
   - Windows: `python -m venv venv` then `venv\Scripts\activate`
   - Mac/Linux: `python3 -m venv venv` then `source venv/bin/activate`
4. Install the libraries: `pip install -r requirements.txt`

## Run the app

    streamlit run app.py

The app opens in your browser (usually at http://localhost:8501).

## Run the tests

    python -m pytest -q

## Sample datasets

The `datasets/` folder already contains six CSV files. They are SYNTHETIC (made-up numbers
for practice) and are labelled as such in the app. To recreate them, run:

    python generate_samples.py

## Project structure

- `app.py` – Home page (upload, sample loading, navigation cards)
- `pages/` – one file per module (Streamlit multipage app)
- `modules/` – reusable logic: preprocessing, anomaly detection, insights, charts, questions, reports
- `datasets/` – synthetic sample data for six domains
- `tests/` – basic tests for the core engine
- `.streamlit/config.toml` – dark navy and purple theme

## Modules

1. Home page – upload, sample loading, navigation
2. Dataset Explorer – preview, row/column counts, types, missing values, duplicates, statistics, CSV download
3. Case Study Library – six case studies with questions, a chart and findings
4. Data Cleaning Studio – duplicates, missing values, type conversion, column selection, outliers, filters, before/after comparison
5. Visualization Studio – bar, line, area, pie, donut, scatter, histogram, box and heatmap charts, plus recommendations
6. Insights – calculated statistics, category comparisons, change over time, correlations
7. Ask Your Data – plain-language questions answered with fixed pandas operations (no code from users is run)
8. Hidden Pattern Detector – IQR, Z-score and Isolation Forest, plus sudden monthly jumps
9. What-If Simulator – percentage change applied to a column, with actual and hypothetical results side by side
10. Data Story – metric counters, an animated Plotly reveal, key findings and a conclusion
11. Report Generator – Excel and PDF downloads

## Limitations

- Charts use the Plotly library. Geographic maps are not included because the samples have no location coordinates.
- Data lives in the browser session. Closing the app clears uploads. SQLite storage is not included.
- Ask Your Data uses keyword matching, not an AI model, so it handles simple questions only.
- Insights describe patterns and correlations. They do not prove cause and effect.
- Matplotlib, Seaborn and SciPy are not used in this version.
