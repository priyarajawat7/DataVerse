"""Shared look and feel: light lavender theme, dark sidebar, white cards, chart template and SVG illustrations."""
import html

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

PALETTE = ["#6D28D9", "#A78BFA", "#6366F1", "#38BDF8", "#F472B6", "#34D399", "#FBBF24", "#C084FC"]
INK = "#1E1B4B"
MUTED = "#6B6894"
TILE_BG = ["#EDE9FE", "#E0E7FF", "#FCE7F3", "#DCFCE7", "#FEF3C7", "#E0F2FE"]

# Who appears in the sidebar profile card
PRESENTER = "Priya Rajawat"


def _register_template():
    """A light Plotly template used by every chart in the app."""
    if "dataverse" in pio.templates:
        return
    t = go.layout.Template(pio.templates["plotly_white"])
    grid = dict(gridcolor="#EEEBFB", linecolor="#E4E0F7", zerolinecolor="#E4E0F7")
    t.layout.update(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", colorway=PALETTE,
        font=dict(family="Inter, Segoe UI, sans-serif", color="#3B3663"),
        title=dict(font=dict(size=16, color=INK)), xaxis=grid, yaxis=grid,
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="white", bordercolor="#C4B5FD", font=dict(color=INK)))
    pio.templates["dataverse"] = t
    pio.templates.default = "dataverse"


_register_template()

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root { --dv-shadow: 0 6px 24px rgba(76, 29, 149, 0.07); --dv-line: #ECE9FB; }
html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select {
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
.block-container { padding-top: 1.8rem; max-width: 1280px; }
.stAppDeployButton, footer, #MainMenu { display: none !important; }
[data-testid="stHeader"] { background: transparent; }

[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] > div { animation: dvFadeUp .5s ease both; }
@keyframes dvFadeUp { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }

h1 { color: #1E1B4B !important; font-weight: 800 !important; font-size: 1.85rem !important;
     letter-spacing: -0.02em; padding-bottom: .1rem !important; }
h2, h3 { color: #1E1B4B !important; font-weight: 700 !important; letter-spacing: -0.01em; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: #6B6894 !important; }

/* White cards for metrics, charts, tables, expanders and bordered containers */
[data-testid="stMetric"], [data-testid="stPlotlyChart"], [data-testid="stDataFrame"],
[data-testid="stExpander"] details, [data-testid="stVerticalBlockBorderWrapper"] {
  background: #FFFFFF; border: 1px solid var(--dv-line) !important; border-radius: 16px !important;
  box-shadow: var(--dv-shadow);
}
[class*="st-key-card"] { background: #FFFFFF; border: 1px solid var(--dv-line) !important;
  border-radius: 18px !important; box-shadow: var(--dv-shadow); transition: transform .2s ease, box-shadow .2s ease; }
[class*="st-key-card_sample"]:hover, [class*="st-key-card_case"]:hover {
  transform: translateY(-4px); box-shadow: 0 14px 34px rgba(109, 40, 217, 0.14); }
.st-key-galaxy [data-testid="stPlotlyChart"], [data-testid="stPlotlyChart"].st-key-galaxy {
  background: #05071A; border-color: #2C2770 !important; padding: 0; }
[data-testid="stMetric"] { padding: 16px 18px; transition: transform .2s ease; }
[data-testid="stMetric"]:hover { transform: translateY(-3px); }
[data-testid="stMetricValue"] { font-weight: 800; color: #1E1B4B; }
[data-testid="stPlotlyChart"] { padding: 8px 6px 2px; overflow: hidden; }
[data-testid="stVerticalBlockBorderWrapper"] { transition: transform .2s ease, box-shadow .2s ease; }
[data-testid="stVerticalBlockBorderWrapper"]:hover { transform: translateY(-3px);
  box-shadow: 0 14px 34px rgba(109, 40, 217, 0.13); }

/* Buttons */
.stButton > button, .stDownloadButton > button {
  border-radius: 10px !important; font-weight: 600 !important; transition: all .2s ease;
}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
  background: linear-gradient(90deg, #6D28D9, #8B5CF6) !important; border: 0 !important;
  box-shadow: 0 6px 16px rgba(109, 40, 217, .25);
}
.stButton > button:hover, .stDownloadButton > button:hover { transform: translateY(-1px); }
[data-testid="stPageLink"] a { background: #FFFFFF; border: 1px solid var(--dv-line); border-radius: 12px;
  box-shadow: var(--dv-shadow); padding: 8px 12px; }
[data-testid="stPageLink"] a:hover { border-color: #A78BFA; }

[data-testid="stFileUploaderDropzone"] {
  border: 2px dashed #C4B5FD !important; border-radius: 16px !important; background: #FAF9FF !important;
  padding: 26px !important;
}

/* Sidebar navigation */
[data-testid="stSidebar"] { box-shadow: 4px 0 24px rgba(21, 18, 61, .18); }
[data-testid="stSidebarNavLink"] { border-radius: 10px !important; margin: 1px 4px; }
[data-testid="stSidebarNavLink"][aria-current="page"] {
  background: linear-gradient(90deg, #6D28D9, #7C3AED) !important; }
[data-testid="stSidebarNavLink"][aria-current="page"] span { color: #FFFFFF !important; }
[data-testid="stNavSectionHeader"], [data-testid="stNavSectionHeader"] * {
  color: #8C86C9 !important; text-transform: uppercase; font-size: .68rem !important; letter-spacing: .09em; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: #A9A4E0 !important; }

/* ---- custom blocks ---- */
.dv-card { background: #FFFFFF; border: 1px solid var(--dv-line); border-radius: 18px; padding: 18px 20px;
  box-shadow: var(--dv-shadow); animation: dvFadeUp .55s ease both; transition: transform .2s ease, box-shadow .2s ease; }
.dv-card:hover { transform: translateY(-4px); box-shadow: 0 14px 34px rgba(109, 40, 217, .13); }
.dv-card .icon { font-size: 1.4rem; }
.dv-card .title { font-weight: 700; font-size: 1.02rem; color: #1E1B4B; margin-top: 6px; }
.dv-card .text { color: #514D7A; font-size: .94rem; margin-top: 6px; line-height: 1.5; }
.dv-grid { display: grid; gap: 14px; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); margin: 6px 0 14px; }

.dv-stat { display: flex; align-items: center; gap: 14px; }
.dv-ico { width: 48px; height: 48px; border-radius: 14px; display: flex; align-items: center;
  justify-content: center; font-size: 1.35rem; flex-shrink: 0; }
.dv-stat .value { font-size: 1.65rem; font-weight: 800; color: #1E1B4B; line-height: 1.1; }
.dv-stat .label { color: #6B6894; font-size: .85rem; font-weight: 500; }

.dv-hero { display: grid; grid-template-columns: 1.1fr 1fr; align-items: center; gap: 10px;
  padding: 26px 34px; border-radius: 24px; margin-bottom: 18px; overflow: hidden;
  background: radial-gradient(600px 260px at 85% 40%, #EDE9FE, transparent 70%), #FFFFFF;
  border: 1px solid var(--dv-line); box-shadow: var(--dv-shadow); }
.dv-hero .hello { font-size: 2rem; font-weight: 800; color: #1E1B4B; line-height: 1.1; }
.dv-hero .brand { font-size: 3.1rem; font-weight: 800; line-height: 1.05; letter-spacing: -0.03em;
  background: linear-gradient(90deg, #6D28D9, #8B5CF6, #6366F1); -webkit-background-clip: text;
  background-clip: text; color: transparent; }
.dv-hero .tag { font-weight: 600; color: #3B3663; margin: 10px 0 4px; font-size: 1.05rem; }
.dv-hero .sub { color: #6B6894; max-width: 460px; line-height: 1.5; }
.dv-hero .btns { display: flex; gap: 10px; margin-top: 18px; flex-wrap: wrap; }
.dv-btn { padding: 9px 18px; border-radius: 10px; font-weight: 600; font-size: .92rem; text-decoration: none !important; }
.dv-btn.solid { background: linear-gradient(90deg, #6D28D9, #8B5CF6); color: #fff !important;
  box-shadow: 0 6px 16px rgba(109, 40, 217, .25); }
.dv-btn.ghost { background: #fff; color: #6D28D9 !important; border: 1px solid #C4B5FD; }
.dv-hero svg { width: 100%; height: auto; max-height: 300px; }
@media (max-width: 900px) { .dv-hero { grid-template-columns: 1fr; } }

.dv-float { animation: dvFloat 5s ease-in-out infinite; }
.dv-float.d2 { animation-delay: -2.5s; }
.dv-float.d3 { animation-delay: -1.2s; }
@keyframes dvFloat { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-8px); } }
.dv-pulse { animation: dvPulse 2.4s ease-in-out infinite; }
@keyframes dvPulse { 0%, 100% { opacity: .35; } 50% { opacity: 1; } }

.dv-banner { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; padding: 9px 16px; margin-bottom: 8px;
  border-radius: 12px; background: #FFFFFF; border: 1px solid var(--dv-line); box-shadow: var(--dv-shadow);
  font-size: .9rem; color: #3B3663; }
.dv-pill { padding: 2px 10px; border-radius: 999px; font-size: .7rem; font-weight: 700; letter-spacing: .04em; }
.dv-pill.user { background: #DCFCE7; color: #15803D; }
.dv-pill.sample { background: #FEF3C7; color: #B45309; }

/* Counting-up numbers: pure CSS, animates an integer custom property */
@property --dvn { syntax: '<integer>'; initial-value: 0; inherits: false; }
.dv-count { animation: dvCount 1.8s cubic-bezier(.2,.8,.2,1) forwards; counter-reset: dvn var(--dvn); }
.dv-count::before { content: counter(dvn); }
@keyframes dvCount { from { --dvn: 0; } to { --dvn: var(--dv-target); } }

.dv-bar { height: 9px; border-radius: 999px; background: #EEEBFB; overflow: hidden; margin-top: 7px; }
.dv-bar > span { display: block; height: 100%; border-radius: 999px; width: var(--w);
  background: linear-gradient(90deg, #6D28D9, #A78BFA); animation: dvGrow 1.4s cubic-bezier(.2,.8,.2,1) both; }
@keyframes dvGrow { from { width: 0; } }
.dv-insight { padding: 11px 16px; margin: 8px 0; border-radius: 12px; border-left: 4px solid #8B5CF6;
  background: #FFFFFF; box-shadow: var(--dv-shadow); color: #3B3663; animation: dvFadeUp .55s ease both; }
.dv-dots { display: flex; gap: 8px; justify-content: center; margin: 6px 0 2px; }
.dv-dots span { width: 10px; height: 10px; border-radius: 50%; background: #DDD6FE; transition: all .3s; }
.dv-dots span.on { width: 28px; border-radius: 999px; background: #6D28D9; }

.dv-thumb { border-radius: 14px; overflow: hidden; line-height: 0; }
.dv-thumb svg { width: 100%; height: auto; display: block; }
.dv-tour-art svg { width: 100%; max-height: 150px; }
.dv-case-title { font-weight: 700; color: #1E1B4B; margin-top: 8px; }
.dv-case-sub { color: #6B6894; font-size: .82rem; }

.dv-profile { display: flex; align-items: center; gap: 10px; padding: 10px 12px; margin-top: 10px;
  border-radius: 12px; background: #221E55; }
.dv-avatar { width: 34px; height: 34px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #8B5CF6, #F472B6); color: #fff; font-weight: 800; font-size: .8rem; }
.dv-profile .n { color: #fff; font-weight: 600; font-size: .9rem; }
.dv-profile .r { color: #A9A4E0; font-size: .75rem; }
</style>
"""


def apply_theme():
    st.markdown(_CSS, unsafe_allow_html=True)


def esc(text):
    return html.escape(str(text))


def md_bold(text):
    """Escape text, then turn **bold** markdown into <b> so insight strings render inside HTML."""
    out = esc(text)
    parts = out.split("**")
    return "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(parts))


# ---------------- SVG graphics ----------------

LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="190" height="40" viewBox="0 0 190 40">
<defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8B5CF6"/>
<stop offset="1" stop-color="#6D28D9"/></linearGradient></defs>
<rect x="1" y="3" width="34" height="34" rx="10" fill="url(#lg)"/>
<path d="M18 10 L28 15 L18 20 L8 15 Z" fill="#fff"/>
<path d="M8 19 L18 24 L28 19" fill="none" stroke="#fff" stroke-width="2.2" stroke-linejoin="round" opacity=".85"/>
<path d="M8 24 L18 29 L28 24" fill="none" stroke="#fff" stroke-width="2.2" stroke-linejoin="round" opacity=".6"/>
<text x="45" y="27" font-family="Inter, Segoe UI, sans-serif" font-size="20" font-weight="800" fill="#FFFFFF">DataVerse</text>
</svg>"""

LOGO_ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="36" height="40" viewBox="0 0 36 40">
<rect x="1" y="3" width="34" height="34" rx="10" fill="#7C3AED"/>
<path d="M18 10 L28 15 L18 20 L8 15 Z" fill="#fff"/>
<path d="M8 19 L18 24 L28 19" fill="none" stroke="#fff" stroke-width="2.2" stroke-linejoin="round"/>
<path d="M8 24 L18 29 L28 24" fill="none" stroke="#fff" stroke-width="2.2" stroke-linejoin="round" opacity=".7"/>
</svg>"""


def _iso_layer(cx, cy, w, t, glow_dots=True):
    """One isometric slab: top face plus two side faces."""
    h = w / 2
    top = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
    left = f"{cx - w / 2},{cy} {cx},{cy + h / 2} {cx},{cy + h / 2 + t} {cx - w / 2},{cy + t}"
    right = f"{cx},{cy + h / 2} {cx + w / 2},{cy} {cx + w / 2},{cy + t} {cx},{cy + h / 2 + t}"
    inner_w = w * 0.62
    ih = inner_w / 2
    inner = f"{cx},{cy - ih / 2} {cx + inner_w / 2},{cy} {cx},{cy + ih / 2} {cx - inner_w / 2},{cy}"
    dots = ""
    if glow_dots:
        for i, f in enumerate((0.18, 0.3, 0.42)):
            x = cx + f * w / 2
            y = cy + h / 2 - f * h / 2 + t / 2
            dots += f'<circle class="dv-pulse" style="animation-delay:{i * 0.4}s" cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#E9D5FF"/>'
    return (f'<polygon points="{left}" fill="url(#isoL)"/><polygon points="{right}" fill="url(#isoR)"/>'
            f'<polygon points="{top}" fill="url(#isoT)"/>'
            f'<polygon points="{inner}" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="1.5"/>{dots}')


def iso_illustration():
    """Isometric 'data stack' with floating chart cards, used on the home page."""
    cx = 215
    layers = "".join(_iso_layer(cx, 196 - i * 40, 170, 24) for i in range(3))
    bars = "".join(f'<rect x="{18 + i * 14}" y="{48 - hgt}" width="9" height="{hgt}" rx="2" fill="{c}"/>'
                   for i, (hgt, c) in enumerate([(14, "#C4B5FD"), (24, "#A78BFA"), (19, "#8B5CF6"), (32, "#6D28D9")]))
    return f"""<svg viewBox="0 0 430 310" xmlns="http://www.w3.org/2000/svg">
<defs>
 <linearGradient id="isoT" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C4B5FD"/><stop offset="1" stop-color="#8B5CF6"/></linearGradient>
 <linearGradient id="isoL" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6D28D9"/><stop offset="1" stop-color="#4C1D95"/></linearGradient>
 <linearGradient id="isoR" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7C3AED"/><stop offset="1" stop-color="#5B21B6"/></linearGradient>
 <radialGradient id="glow"><stop offset="0" stop-color="#A78BFA" stop-opacity=".55"/><stop offset="1" stop-color="#A78BFA" stop-opacity="0"/></radialGradient>
 <filter id="sh" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="6" stdDeviation="7" flood-color="#6D28D9" flood-opacity=".18"/></filter>
</defs>
<ellipse cx="{cx}" cy="262" rx="175" ry="42" fill="url(#glow)"/>
<polygon points="{cx},208 {cx + 135},250 {cx},292 {cx - 135},250" fill="#EDE9FE" stroke="#DDD6FE"/>
<polygon points="{cx - 135},250 {cx},292 {cx},300 {cx - 135},258" fill="#DDD6FE"/>
<polygon points="{cx},292 {cx + 135},250 {cx + 135},258 {cx},300" fill="#C4B5FD"/>
<g class="dv-float">{layers}</g>
<g class="dv-float d2" filter="url(#sh)"><g transform="translate(22 40) skewY(8)">
 <rect width="92" height="62" rx="10" fill="#fff"/>{bars}</g></g>
<g class="dv-float d3" filter="url(#sh)"><g transform="translate(318 26) skewY(-8)">
 <rect width="96" height="60" rx="10" fill="#fff"/>
 <polyline points="12,44 28,32 42,38 58,20 74,26 86,12" fill="none" stroke="#6D28D9" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
 <circle cx="86" cy="12" r="4" fill="#F472B6"/></g></g>
<g class="dv-float" filter="url(#sh)"><g transform="translate(336 150) skewY(-8)">
 <rect width="70" height="62" rx="10" fill="#fff"/>
 <circle cx="35" cy="31" r="17" fill="none" stroke="#EDE9FE" stroke-width="8"/>
 <circle cx="35" cy="31" r="17" fill="none" stroke="#8B5CF6" stroke-width="8" stroke-dasharray="70 107" transform="rotate(-90 35 31)"/></g></g>
<g class="dv-float d2" filter="url(#sh)"><g transform="translate(34 160) skewY(8)">
 <rect width="70" height="50" rx="10" fill="#fff"/>
 <circle cx="20" cy="18" r="4" fill="#A78BFA"/><circle cx="36" cy="30" r="4" fill="#6366F1"/>
 <circle cx="50" cy="16" r="4" fill="#F472B6"/><circle cx="28" cy="36" r="3" fill="#C4B5FD"/></g></g>
</svg>"""


def _thumb(sky, body):
    return (f'<svg viewBox="0 0 240 140" xmlns="http://www.w3.org/2000/svg"><defs>'
            f'<linearGradient id="sky{sky[0][1:]}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky[0]}"/>'
            f'<stop offset="1" stop-color="{sky[1]}"/></linearGradient></defs>'
            f'<rect width="240" height="140" fill="url(#sky{sky[0][1:]})"/>{body}</svg>')


def case_thumbnail(kind):
    """Small illustrated cover for each case-study domain."""
    if kind == "business":
        bars = "".join(f'<rect x="{40 + i * 30}" y="{110 - h}" width="20" height="{h}" rx="3" fill="{c}"/>'
                       for i, (h, c) in enumerate([(30, "#A78BFA"), (45, "#8B5CF6"), (60, "#7C3AED"),
                                                   (72, "#6D28D9"), (88, "#5B21B6")]))
        return _thumb(("#E0E7FF", "#C7D2FE"), bars + '<polyline points="38,92 80,70 110,78 150,48 196,24" fill="none" '
                      'stroke="#F472B6" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
                      '<polygon points="196,24 184,24 194,34" fill="#F472B6"/>'
                      '<rect y="110" width="240" height="30" fill="#A5B4FC"/>')
    if kind == "environment":
        return _thumb(("#DBEAFE", "#E0F2FE"),
                      '<circle cx="195" cy="32" r="16" fill="#FDE68A"/>'
                      '<ellipse cx="70" cy="36" rx="30" ry="12" fill="#fff" opacity=".9"/>'
                      '<ellipse cx="150" cy="50" rx="24" ry="10" fill="#fff" opacity=".8"/>'
                      '<rect x="40" y="70" width="70" height="44" fill="#64748B"/>'
                      '<rect x="52" y="42" width="12" height="30" fill="#475569"/>'
                      '<rect x="80" y="50" width="12" height="22" fill="#475569"/>'
                      '<circle cx="58" cy="34" r="8" fill="#CBD5E1" opacity=".9"/><circle cx="66" cy="24" r="10" fill="#E2E8F0" opacity=".8"/>'
                      '<rect x="125" y="84" width="10" height="30" fill="#92400E"/>'
                      '<circle cx="130" cy="78" r="18" fill="#34D399"/><circle cx="168" cy="88" r="14" fill="#10B981"/>'
                      '<rect x="166" y="96" width="6" height="18" fill="#92400E"/>'
                      '<rect y="112" width="240" height="28" fill="#86EFAC"/>')
    if kind == "sports":
        return _thumb(("#EDE9FE", "#DDD6FE"),
                      '<ellipse cx="120" cy="120" rx="120" ry="34" fill="#86EFAC"/>'
                      '<ellipse cx="120" cy="120" rx="60" ry="14" fill="#BBF7D0"/>'
                      '<path d="M98 30 h44 v18 a22 22 0 0 1 -44 0 z" fill="#FBBF24"/>'
                      '<path d="M98 36 h-12 a10 10 0 0 0 12 16 M142 36 h12 a10 10 0 0 1 -12 16" fill="none" stroke="#F59E0B" stroke-width="4"/>'
                      '<rect x="114" y="70" width="12" height="14" fill="#F59E0B"/><rect x="104" y="84" width="32" height="8" rx="2" fill="#B45309"/>'
                      '<circle cx="190" cy="60" r="10" fill="#EF4444"/><path d="M182 56 q8 4 16 0" stroke="#fff" fill="none" stroke-width="1.5"/>'
                      '<polygon points="50,40 53,48 61,48 55,53 57,61 50,56 43,61 45,53 39,48 47,48" fill="#A78BFA"/>')
    if kind == "education":
        return _thumb(("#FCE7F3", "#FBCFE8"),
                      '<rect x="62" y="96" width="116" height="14" rx="3" fill="#6366F1"/>'
                      '<rect x="70" y="82" width="104" height="14" rx="3" fill="#F472B6"/>'
                      '<rect x="66" y="68" width="110" height="14" rx="3" fill="#8B5CF6"/>'
                      '<polygon points="120,18 176,38 120,58 64,38" fill="#1E1B4B"/>'
                      '<path d="M88 46 v14 q32 16 64 0 v-14 l-32 12 z" fill="#312E81"/>'
                      '<line x1="170" y1="40" x2="170" y2="62" stroke="#FBBF24" stroke-width="3"/><circle cx="170" cy="64" r="4" fill="#FBBF24"/>'
                      '<rect y="110" width="240" height="30" fill="#F9A8D4"/>')
    if kind == "population":
        bld = [(20, 60, 26), (50, 40, 24), (78, 72, 30), (112, 50, 22), (138, 84, 28), (170, 56, 26), (200, 70, 24)]
        body = "".join(f'<rect x="{x}" y="{112 - h}" width="{w}" height="{h}" fill="{c}"/>'
                       for (x, h, w), c in zip(bld, ["#6366F1", "#818CF8", "#4F46E5", "#A5B4FC", "#4338CA", "#818CF8", "#6366F1"]))
        wins = "".join(f'<rect x="{x + 5 + (j % 2) * 10}" y="{116 - h + (j // 2) * 12}" width="5" height="6" fill="#FDE68A" opacity=".9"/>'
                       for (x, h, w) in bld for j in range(min(6, h // 12 * 2)))
        return _thumb(("#312E81", "#6D28D9"), '<circle cx="200" cy="26" r="12" fill="#FDE68A"/>' + body + wins
                      + '<rect y="112" width="240" height="28" fill="#1E1B4B"/>')
    if kind == "finance":
        coins = "".join(f'<ellipse cx="{x}" cy="{y}" rx="22" ry="7" fill="#F59E0B"/><ellipse cx="{x}" cy="{y - 3}" rx="22" ry="7" fill="#FBBF24"/>'
                        for x, base, n in [(70, 108, 6), (118, 108, 4)] for y in range(base, base - n * 8, -8))
        return _thumb(("#DCFCE7", "#BBF7D0"), '<rect y="108" width="240" height="32" fill="#86EFAC"/>' + coins
                      + '<rect x="150" y="54" width="70" height="46" rx="8" fill="#6D28D9"/>'
                        '<rect x="150" y="64" width="70" height="9" fill="#4C1D95"/>'
                        '<rect x="160" y="82" width="22" height="8" rx="2" fill="#FBBF24"/>'
                        '<text x="44" y="40" font-size="26" font-weight="800" fill="#15803D" font-family="Inter,sans-serif">₹</text>')
    # "own": the user's uploaded file
    return _thumb(("#EDE9FE", "#C4B5FD"),
                  '<path d="M60 40 h40 l10 10 h70 v66 h-120 z" fill="#7C3AED"/>'
                  '<rect x="76" y="30" width="88" height="70" rx="6" fill="#fff"/>'
                  + "".join(f'<rect x="86" y="{42 + i * 12}" width="{68 - (i % 2) * 20}" height="5" rx="2" fill="#C4B5FD"/>'
                            for i in range(5))
                  + '<path d="M56 56 h128 v62 h-128 z" fill="#8B5CF6" opacity=".95"/>'
                    '<path d="M110 92 l10 -12 l10 12 m-10 -12 v26" stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round"/>')


def tour_illustration():
    """Laptop with a play button and floating icons, for the Data Tour welcome."""
    return """<svg viewBox="0 0 360 200" xmlns="http://www.w3.org/2000/svg">
<ellipse cx="180" cy="186" rx="130" ry="10" fill="#DDD6FE"/>
<rect x="90" y="40" width="180" height="116" rx="10" fill="#4C1D95"/>
<rect x="98" y="48" width="164" height="100" rx="6" fill="#EDE9FE"/>
<polyline points="110,130 140,110 165,118 195,88 225,96 250,70" fill="none" stroke="#A78BFA" stroke-width="3"/>
<circle class="dv-pulse" cx="180" cy="98" r="26" fill="#6D28D9" opacity=".25"/>
<circle cx="180" cy="98" r="18" fill="#6D28D9"/><polygon points="174,88 174,108 190,98" fill="#fff"/>
<path d="M70 156 h220 l-14 16 h-192 z" fill="#6D28D9"/>
<g class="dv-float"><circle cx="58" cy="70" r="20" fill="#fff" stroke="#C4B5FD"/><path d="M48 76 l7 -8 l6 5 l9 -11" stroke="#6D28D9" stroke-width="3" fill="none"/></g>
<g class="dv-float d2"><circle cx="305" cy="58" r="20" fill="#fff" stroke="#C4B5FD"/><circle cx="305" cy="58" r="8" fill="none" stroke="#F472B6" stroke-width="4"/></g>
<g class="dv-float d3"><circle cx="300" cy="140" r="16" fill="#fff" stroke="#C4B5FD"/><rect x="293" y="134" width="4" height="12" fill="#8B5CF6"/><rect x="300" y="130" width="4" height="16" fill="#6D28D9"/></g>
</svg>"""


def svg_block(svg, cls="dv-thumb"):
    st.markdown(f'<div class="{cls}">{svg}</div>', unsafe_allow_html=True)


# ---------------- building blocks ----------------

def sidebar_brand():
    """Logo at the top of the sidebar and a presenter card underneath the navigation."""
    st.logo(LOGO_SVG, size="large", icon_image=LOGO_ICON_SVG)
    initials = "".join(p[0] for p in PRESENTER.split()[:2]).upper()
    st.sidebar.markdown(
        f'<div class="dv-profile"><div class="dv-avatar">{esc(initials)}</div>'
        f'<div><div class="n">{esc(PRESENTER)}</div><div class="r">DataVerse · Project demo</div></div></div>',
        unsafe_allow_html=True)


def welcome_hero():
    st.markdown(
        f"""<div class="dv-hero"><div>
        <div class="hello">Welcome to</div><div class="brand">DataVerse</div>
        <div class="tag">Explore. Analyse. Discover.</div>
        <div class="sub">Upload any dataset and get a health check, animated charts, forecasts,
        clusters, machine-learning predictions and plain-English insights in seconds.</div>
        <div class="btns"><a class="dv-btn solid" href="#bring-your-data" target="_self">Upload Dataset</a>
        <a class="dv-btn ghost" href="#try-with-sample-datasets" target="_self">Explore Samples</a></div>
        </div><div>{iso_illustration()}</div></div>""",
        unsafe_allow_html=True)


def hero(title, subtitle):
    """Simple banner (kept for compatibility)."""
    st.markdown(f'<div class="dv-card"><h2 style="margin:0">{esc(title)}</h2>'
                f'<div class="text">{esc(subtitle)}</div></div>', unsafe_allow_html=True)


def _number(value, suffix=""):
    """Animated counter for whole numbers; plain text otherwise."""
    if isinstance(value, int) or (isinstance(value, float) and value.is_integer() and abs(value) < 1e9):
        return f'<span class="dv-count" style="--dv-target:{int(value)}"></span>{esc(suffix)}'
    return f"{esc(value)}{esc(suffix)}"


def stat_cards(items):
    """items: list of (icon, label, value, suffix). Icon sits in a pastel tile; numbers count up."""
    cards = "".join(
        f'<div class="dv-card dv-stat" style="animation-delay:{i * 0.08:.2f}s">'
        f'<div class="dv-ico" style="background:{TILE_BG[i % len(TILE_BG)]}">{icon}</div>'
        f'<div><div class="value">{_number(value, suffix)}</div><div class="label">{esc(label)}</div></div></div>'
        for i, (icon, label, value, suffix) in enumerate(items))
    st.markdown(f'<div class="dv-grid">{cards}</div>', unsafe_allow_html=True)


def info_cards(items, min_width=230):
    """items: list of (icon, title, text). Text may contain **bold**."""
    cards = "".join(
        f'<div class="dv-card" style="animation-delay:{i * 0.08:.2f}s">'
        f'<div class="dv-ico" style="background:{TILE_BG[i % len(TILE_BG)]};width:40px;height:40px;font-size:1.15rem">{icon}</div>'
        f'<div class="title">{esc(title)}</div><div class="text">{md_bold(text)}</div></div>'
        for i, (icon, title, text) in enumerate(items))
    st.markdown(f'<div class="dv-grid" style="grid-template-columns:repeat(auto-fit,minmax({min_width}px,1fr))">'
                f'{cards}</div>', unsafe_allow_html=True)


def progress_bars(scores):
    """scores: dict label -> 0..100, drawn as animated bars."""
    rows = "".join(
        f'<div style="margin:10px 0;color:#3B3663"><div style="display:flex;justify-content:space-between;font-size:.9rem">'
        f'<span>{esc(k)}</span><b>{v}%</b></div><div class="dv-bar"><span style="--w:{v}%"></span></div></div>'
        for k, v in scores.items())
    st.markdown(f'<div class="dv-card">{rows}</div>', unsafe_allow_html=True)


def insights(lines, delay=0.15):
    """Insight strings fade in one after another."""
    st.markdown("".join(
        f'<div class="dv-insight" style="animation-delay:{i * delay:.2f}s">{md_bold(line)}</div>'
        for i, line in enumerate(lines)), unsafe_allow_html=True)


def dots(total, current):
    st.markdown('<div class="dv-dots">' + "".join(
        f'<span class="{"on" if i == current else ""}"></span>' for i in range(total)) + "</div>",
        unsafe_allow_html=True)


def banner(name, rows, cols, is_sample):
    kind = ('<span class="dv-pill sample">SYNTHETIC SAMPLE</span>' if is_sample
            else '<span class="dv-pill user">YOUR DATA</span>')
    st.markdown(f'<div class="dv-banner">📂 Now analysing <b>{esc(name)}</b> {kind}'
                f'<span style="color:#6B6894">{rows:,} rows × {cols} columns</span></div>',
                unsafe_allow_html=True)


def style_fig(fig, height=None):
    """Consistent Plotly look: light template, transparent background, brand colours."""
    fig.update_layout(template="dataverse", colorway=PALETTE, margin=dict(t=56, b=20, l=10, r=10))
    if height:
        fig.update_layout(height=height)
    return fig
