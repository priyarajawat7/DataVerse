"""Builds downloadable Excel and PDF reports."""
import io
from xml.sax.saxutils import escape
import pandas as pd
from modules.preprocessing import profile

LIMITATIONS = [
    "Correlation does not imply causation.",
    "Results describe this dataset only and may not generalise.",
    "Simulated (What-If) values are hypothetical, not observed.",
    "Sample datasets are synthetic and meant for practice only.",
]


def _plain(text):
    return text.replace("**", "")


def build_excel(df, name, insights, cleaning_note):
    p = profile(df)
    summary = pd.DataFrame({
        "Item": ["Dataset", "Rows", "Columns", "Missing values", "Duplicate rows", "Cleaning note"],
        "Value": [name, p["rows"], p["cols"], p["missing_total"], p["duplicates"], cleaning_note],
    })
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="Summary", index=False)
        df.describe(include="all").T.to_excel(writer, sheet_name="Statistics")
        pd.DataFrame({"Key findings": [_plain(i) for i in insights]}).to_excel(
            writer, sheet_name="Insights", index=False)
        pd.DataFrame({"Limitations": LIMITATIONS}).to_excel(writer, sheet_name="Limitations", index=False)
        df.head(10000).to_excel(writer, sheet_name="Data", index=False)
    return buf.getvalue()


def build_pdf(df, name, insights, cleaning_note):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    styles = getSampleStyleSheet()
    p = profile(df)
    story = [
        Paragraph("DataVerse Analysis Report", styles["Title"]),
        Paragraph(f"Dataset: {escape(name)}", styles["Normal"]),
        Spacer(1, 12),
        Paragraph("Dataset summary", styles["Heading2"]),
        Paragraph(f"Rows: {p['rows']:,} | Columns: {p['cols']} | Missing values: "
                  f"{p['missing_total']} | Duplicate rows: {p['duplicates']}", styles["Normal"]),
        Paragraph("Data cleaning", styles["Heading2"]),
        Paragraph(escape(cleaning_note), styles["Normal"]),
        Paragraph("Key findings", styles["Heading2"]),
    ]
    story += [Paragraph("- " + escape(_plain(i)), styles["Normal"]) for i in insights]
    story.append(Paragraph("Limitations", styles["Heading2"]))
    story += [Paragraph("- " + escape(item), styles["Normal"]) for item in LIMITATIONS]
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4).build(story)
    return buf.getvalue()
