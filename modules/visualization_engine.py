"""Builds Plotly charts from a DataFrame."""
import plotly.express as px

import modules.ui  # noqa: F401  registers the "dataverse" Plotly template


def aggregate(df, x, y, color=None, agg="sum"):
    """Group by x (and color) and aggregate y."""
    keys = [k for k in (x, color) if k]
    return df.groupby(keys, as_index=False)[y].agg(agg)


def make_chart(df, chart_type, x=None, y=None, color=None, title=None):
    if chart_type == "Bar":
        fig = px.bar(df, x=x, y=y, color=color, title=title)
    elif chart_type == "Line":
        fig = px.line(df.sort_values(x) if x else df, x=x, y=y, color=color, title=title, markers=True)
    elif chart_type == "Area":
        fig = px.area(df.sort_values(x) if x else df, x=x, y=y, color=color, title=title)
    elif chart_type == "Pie":
        fig = px.pie(df, names=x, values=y, title=title)
    elif chart_type == "Donut":
        fig = px.pie(df, names=x, values=y, title=title, hole=0.45)
    elif chart_type == "Scatter":
        fig = px.scatter(df, x=x, y=y, color=color, title=title)
    elif chart_type == "Histogram":
        fig = px.histogram(df, x=x, color=color, title=title, nbins=30)
    elif chart_type == "Box":
        fig = px.box(df, x=x, y=y, color=color, title=title)
    elif chart_type == "Heatmap":
        corr = df.select_dtypes("number").corr()
        fig = px.imshow(corr, text_auto=".2f", title=title or "Correlation heatmap",
                        color_continuous_scale="Purples")
    else:
        raise ValueError(f"Unknown chart type: {chart_type}")
    fig.update_layout(template="dataverse", legend_title_text=color or "")
    return fig
