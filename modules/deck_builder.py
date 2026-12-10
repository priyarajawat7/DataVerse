"""Builds a branded PowerPoint deck from Auto-Analyst results. Charts are native (editable) PowerPoint charts."""
import io
from datetime import date

from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

NAVY = RGBColor(0x15, 0x12, 0x3D)
INK = RGBColor(0x1E, 0x1B, 0x4B)
MUTED = RGBColor(0x6B, 0x68, 0x94)
PURPLE = RGBColor(0x6D, 0x28, 0xD9)
LILAC = RGBColor(0xED, 0xE9, 0xFE)
LAVENDER_BG = RGBColor(0xF4, 0xF2, 0xFF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PINK = RGBColor(0xF4, 0x72, 0xB6)
SERIES = [RGBColor(0x6D, 0x28, 0xD9), RGBColor(0x38, 0xBD, 0xF8), RGBColor(0x34, 0xD3, 0x99),
          RGBColor(0xFB, 0xBF, 0x24), RGBColor(0xA7, 0x8B, 0xFA), RGBColor(0xFB, 0x92, 0x3C)]
FONT = "Segoe UI"


def _bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _box(slide, x, y, w, h, color, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=None):
    s = slide.shapes.add_shape(shape, x, y, w, h)
    s.fill.solid()
    s.fill.fore_color.rgb = color
    if line:
        s.line.color.rgb = line
        s.line.width = Pt(0.75)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    return s


def _text(slide, x, y, w, h, text, size=14, color=INK, bold=False, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    lines = text if isinstance(text, list) else [text]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(6)
        r = p.add_run()
        r.text = line
        r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(size), bold, color, FONT
    return tb


def _frame(prs, title, subtitle=None, number=None):
    """Standard content slide: lavender background, purple accent bar, title, footer."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(slide, LAVENDER_BG)
    _box(slide, 0, 0, Inches(0.18), prs.slide_height, PURPLE, MSO_SHAPE.RECTANGLE)
    _text(slide, Inches(0.6), Inches(0.35), Inches(11.5), Inches(0.7), title, 28, INK, True)
    if subtitle:
        _text(slide, Inches(0.6), Inches(0.98), Inches(11.5), Inches(0.4), subtitle, 13, MUTED)
    _text(slide, Inches(0.6), Inches(7.0), Inches(6), Inches(0.3), "DataVerse · Auto-Analyst", 10, MUTED)
    if number:
        _text(slide, Inches(11.9), Inches(7.0), Inches(1), Inches(0.3), str(number), 10, MUTED, align=PP_ALIGN.RIGHT)
    return slide


def _style_chart(chart, legend=False):
    chart.font.size = Pt(11)
    chart.font.name = FONT
    chart.font.color.rgb = MUTED
    chart.has_legend = legend
    try:  # light gridlines and axes instead of PowerPoint's default black
        chart.value_axis.major_gridlines.format.line.color.rgb = RGBColor(0xEC, 0xE9, 0xFB)
        chart.value_axis.format.line.fill.background()
        chart.category_axis.format.line.color.rgb = RGBColor(0xDD, 0xD6, 0xFE)
    except (AttributeError, ValueError):
        pass
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False


def add_chart(slide, spec, x, y, w, h):
    """Draw a neutral chart description (see modules.auto_analyst) as a native PowerPoint chart."""
    t = spec["type"]
    if t in ("bar", "hbar"):
        data = CategoryChartData()
        data.categories = [str(c)[:28] for c in spec["categories"]]
        data.add_series(spec.get("y_label") or spec.get("x_label") or "value", [float(v) for v in spec["values"]])
        kind = XL_CHART_TYPE.BAR_CLUSTERED if t == "hbar" else XL_CHART_TYPE.COLUMN_CLUSTERED
        chart = slide.shapes.add_chart(kind, x, y, w, h, data).chart
        _style_chart(chart)
        plot = chart.plots[0]
        plot.gap_width = 60
        for pt_idx in range(len(spec["values"])):
            point = plot.series[0].points[pt_idx]
            point.format.fill.solid()
            point.format.fill.fore_color.rgb = PURPLE
    elif t == "line":
        cats = spec["categories"]
        step = max(1, len(cats) // 60)
        data = CategoryChartData()
        data.categories = cats[::step]
        for name, vals in spec["series"].items():
            data.add_series(name, [float(v) for v in vals[::step]])
        chart = slide.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, x, y, w, h, data).chart
        _style_chart(chart, legend=True)
        for i, s in enumerate(chart.plots[0].series):
            s.format.line.color.rgb = PINK if s.name == "trend" else PURPLE
            s.format.line.width = Pt(2.25)
            s.smooth = False
            s.marker.format.fill.solid()
            s.marker.format.fill.fore_color.rgb = PINK if s.name == "trend" else PURPLE
            if s.name == "trend":
                s.marker.style = XL_MARKER_STYLE.NONE
                s.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    else:  # scatter
        data = XyChartData()
        for name, (xs, ys) in spec["series"].items():
            ser = data.add_series(name)
            for a, b in list(zip(xs, ys))[:400]:
                ser.add_data_point(float(a), float(b))
        chart = slide.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, x, y, w, h, data).chart
        _style_chart(chart, legend=len(spec["series"]) > 1)
        for i, s in enumerate(chart.plots[0].series):
            color = PINK if s.name == "unusual" else SERIES[i % len(SERIES)]
            s.format.line.fill.background()
            s.marker.format.fill.solid()
            s.marker.format.fill.fore_color.rgb = color
            s.marker.format.line.fill.background()
            s.marker.size = 9 if s.name == "unusual" else 6
    chart.has_title = False
    return chart


def build_deck(name, df, ctx, ranked, summary, recs, presenter=""):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    # 1. Title
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(s, NAVY)
    for (cx, cy, d, c) in [(10.4, -1.2, 4.6, RGBColor(0x4C, 0x1D, 0x95)), (11.6, 4.6, 3.2, RGBColor(0x6D, 0x28, 0xD9)),
                           (8.9, 5.6, 1.4, RGBColor(0xA7, 0x8B, 0xFA))]:
        _box(s, Inches(cx), Inches(cy), Inches(d), Inches(d), c, MSO_SHAPE.OVAL)
    _text(s, Inches(0.8), Inches(1.0), Inches(6), Inches(0.5), "DATAVERSE · AUTO-ANALYST REPORT", 13, RGBColor(0xC4, 0xB5, 0xFD), True)
    _text(s, Inches(0.8), Inches(2.0), Inches(9), Inches(1.6), "What the data says", 54, WHITE, True)
    _text(s, Inches(0.8), Inches(3.4), Inches(9), Inches(0.8), name, 26, RGBColor(0xE4, 0xE1, 0xFF))
    _text(s, Inches(0.8), Inches(5.9), Inches(8), Inches(0.5),
          f"{presenter + ' · ' if presenter else ''}{date.today():%d %B %Y}", 14, RGBColor(0xA9, 0xA4, 0xE0))

    # 2. Executive summary with KPI tiles
    s = _frame(prs, "Executive summary", "The most important things, in one slide", 2)
    kpis = [(f"{len(df):,}", "rows"), (str(df.shape[1]), "columns"), (f"{ctx['health']}/100", "data health"),
            (str(len(ranked)), "discoveries")]
    for i, (v, l) in enumerate(kpis):
        x = Inches(0.6 + i * 3.1)
        _box(s, x, Inches(1.6), Inches(2.85), Inches(1.25), WHITE, line=RGBColor(0xEC, 0xE9, 0xFB))
        _text(s, x + Inches(0.25), Inches(1.7), Inches(2.5), Inches(0.6), v, 30, PURPLE, True)
        _text(s, x + Inches(0.25), Inches(2.3), Inches(2.5), Inches(0.4), l, 13, MUTED)
    _box(s, Inches(0.6), Inches(3.15), Inches(12.15), Inches(3.6), WHITE, line=RGBColor(0xEC, 0xE9, 0xFB))
    _text(s, Inches(0.95), Inches(3.35), Inches(11.5), Inches(3.3), [f"•  {l}" for l in summary], 17, INK)

    # 3+. One slide per discovery
    for i, f in enumerate(ranked[:6]):
        s = _frame(prs, f"{i + 1}. {f['title']}", None, i + 3)
        _box(s, Inches(0.6), Inches(1.35), Inches(4.6), Inches(5.4), WHITE, line=RGBColor(0xEC, 0xE9, 0xFB))
        pill = _box(s, Inches(0.9), Inches(1.65), Inches(3.9), Inches(0.42), LILAC)
        pill.text_frame.text = f["badge"]
        run = pill.text_frame.paragraphs[0].runs[0]
        run.font.size, run.font.bold, run.font.color.rgb, run.font.name = Pt(12), True, PURPLE, FONT
        _text(s, Inches(0.9), Inches(2.3), Inches(4.0), Inches(3.6), f["text"], 15, INK)
        bar_w = Inches(3.9 * f["score"])
        _text(s, Inches(0.9), Inches(5.85), Inches(4), Inches(0.3), "Strength of evidence", 10, MUTED)
        _box(s, Inches(0.9), Inches(6.2), Inches(3.9), Inches(0.14), LILAC)
        if bar_w > 0:
            _box(s, Inches(0.9), Inches(6.2), Emu(int(bar_w)), Inches(0.14), PURPLE)
        _box(s, Inches(5.45), Inches(1.35), Inches(7.3), Inches(5.4), WHITE, line=RGBColor(0xEC, 0xE9, 0xFB))
        if f.get("chart"):
            _text(s, Inches(5.75), Inches(1.5), Inches(6.8), Inches(0.4), f["chart"]["title"], 13, INK, True)
            add_chart(s, f["chart"], Inches(5.65), Inches(1.95), Inches(6.9), Inches(4.65))

    # Recommendations + method
    n = len(prs.slides) + 1
    s = _frame(prs, "Recommendations", "What to do next", n)
    for i, r in enumerate(recs or ["Collect more data and repeat the analysis."]):
        y = Inches(1.6 + i * 1.25)
        _box(s, Inches(0.6), y, Inches(12.15), Inches(1.05), WHITE, line=RGBColor(0xEC, 0xE9, 0xFB))
        circle = _box(s, Inches(0.85), y + Inches(0.22), Inches(0.6), Inches(0.6), PURPLE, MSO_SHAPE.OVAL)
        circle.text_frame.text = str(i + 1)
        p = circle.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.runs[0].font.size, p.runs[0].font.bold, p.runs[0].font.color.rgb = Pt(16), True, WHITE
        _text(s, Inches(1.7), y + Inches(0.27), Inches(10.8), Inches(0.6), r, 17, INK)

    s = _frame(prs, "How this was analysed", "Methods behind every number", n + 1)
    methods = ["Data health: completeness, duplicates, outliers (IQR) and constant columns, weighted into 0-100.",
               "Relationships: Pearson correlation with significance test (p < 0.05).",
               "Group differences: one-way ANOVA; effect size η² = share of variation explained by the group.",
               "Trends: linear regression on values aggregated per period.",
               "Anomalies: Isolation Forest (multivariate) or 3×IQR rule (single column).",
               "Segments: standardised columns, K-Means with k chosen by silhouette score, PCA for the 2D map.",
               "Drivers: Random Forest with 3-fold cross-validation; importance = share of impurity reduction.",
               "Correlation and importance show associations, not proof of cause and effect."]
    _box(s, Inches(0.6), Inches(1.6), Inches(12.15), Inches(5.15), WHITE, line=RGBColor(0xEC, 0xE9, 0xFB))
    _text(s, Inches(0.95), Inches(1.85), Inches(11.5), Inches(4.8), [f"•  {m}" for m in methods], 15, INK)

    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()
