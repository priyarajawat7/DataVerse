"""Suggests chart types from column types, with a reason for each."""
from modules.preprocessing import column_types


def recommend(df):
    numeric, categorical, datetime = column_types(df)
    recs = []
    if datetime and numeric:
        recs.append(("Line", datetime[0], numeric[0],
                     f"You have a date column ({datetime[0]}) and a number ({numeric[0]}). "
                     "A line chart shows how the number changes over time."))
    small_cats = [c for c in categorical if df[c].nunique() <= 20]
    if small_cats and numeric:
        recs.append(("Bar", small_cats[0], numeric[0],
                     f"'{small_cats[0]}' is a category with few groups. "
                     f"A bar chart compares {numeric[0]} across those groups."))
    if len(numeric) >= 2:
        recs.append(("Scatter", numeric[0], numeric[1],
                     "Two numeric columns. A scatter plot shows whether they move together."))
    if numeric:
        recs.append(("Histogram", numeric[0], None,
                     f"A single numeric column. A histogram shows how {numeric[0]} is spread out."))
    if len(numeric) >= 3:
        recs.append(("Heatmap", None, None,
                     "Several numeric columns. A correlation heatmap shows every pair at once."))
    return recs
