import time

import streamlit as st
st.set_page_config(page_title="Auto-Analyst", page_icon="🧠", layout="wide")

from modules.state import require_data, source_badge, get_active
from modules.auto_analyst import STEPS, summarise, to_plotly
from modules.deck_builder import build_deck
from modules.ui import PRESENTER, esc, md_bold, stat_cards

df = require_data()
source_badge()
_, name, _ = get_active()

st.markdown("""<style>
.aa-hero { border-radius: 24px; padding: 30px 34px; color: #fff; margin-bottom: 16px; position: relative; overflow: hidden;
  background: radial-gradient(500px 200px at 90% 0%, rgba(244,114,182,.45), transparent 70%),
              radial-gradient(500px 240px at 0% 100%, rgba(56,189,248,.35), transparent 70%),
              linear-gradient(120deg, #4C1D95, #6D28D9 55%, #7C3AED); box-shadow: 0 18px 40px rgba(109,40,217,.28); }
.aa-hero h2 { color: #fff !important; margin: 0 0 6px; font-size: 2rem; }
.aa-hero p { color: #EDE9FE; margin: 0; max-width: 760px; font-size: 1.02rem; }
.aa-brain { position: absolute; right: 34px; top: 22px; font-size: 4.2rem; animation: dvFloat 4s ease-in-out infinite;
  filter: drop-shadow(0 10px 20px rgba(0,0,0,.25)); }
.aa-summary { background: #fff; border-radius: 20px; padding: 22px 26px; border: 1px solid #ECE9FB;
  box-shadow: 0 6px 24px rgba(76,29,149,.07); border-top: 5px solid #6D28D9; }
.aa-summary li { margin: 6px 0; color: #1E1B4B; }
.aa-rank { display: inline-flex; width: 34px; height: 34px; border-radius: 10px; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #6D28D9, #A78BFA); color: #fff; font-weight: 800; margin-right: 10px; }
.aa-title { font-size: 1.15rem; font-weight: 800; color: #1E1B4B; display: flex; align-items: center; }
.aa-badge { display: inline-block; margin: 10px 0 6px; padding: 3px 12px; border-radius: 999px; font-size: .78rem;
  font-weight: 700; background: #EDE9FE; color: #6D28D9; }
.aa-text { color: #3B3663; line-height: 1.55; }
.aa-meter { height: 8px; border-radius: 999px; background: #EEEBFB; margin-top: 12px; overflow: hidden; }
.aa-meter span { display: block; height: 100%; width: var(--w); border-radius: 999px;
  background: linear-gradient(90deg, #6D28D9, #F472B6); animation: dvGrow 1.4s cubic-bezier(.2,.8,.2,1) both; }
.aa-rec { display: flex; gap: 12px; align-items: flex-start; background: #fff; border: 1px solid #ECE9FB; border-radius: 14px;
  padding: 12px 16px; margin: 8px 0; box-shadow: 0 6px 24px rgba(76,29,149,.06); animation: dvFadeUp .5s ease both; }
.aa-rec b { color: #6D28D9; }
</style>""", unsafe_allow_html=True)

st.markdown(f"""<div class="aa-hero"><div class="aa-brain">🧠</div>
<h2>Auto-Analyst</h2>
<p>One click runs eight analyses on <b>{esc(name)}</b>: data quality, statistical tests, trends, anomalies,
segments and key drivers. It ranks what it finds, writes the summary, and builds a ready-to-present
PowerPoint deck.</p></div>""", unsafe_allow_html=True)

key = ("aa", name, df.shape)
if st.button("✨ Analyse my data", type="primary", use_container_width=True):
    ctx, findings = {}, []
    with st.status("🧠 The analyst is working...", expanded=True) as status:
        for label, icon, fn in STEPS:
            st.write(f"{icon} {label}...")
            t0 = time.time()
            try:
                new = fn(df, ctx)
            except Exception as e:  # one failed check must not stop the rest
                new = []
                st.caption(f"Skipped: {e}")
            findings += new
            time.sleep(max(0.0, 0.45 - (time.time() - t0)))  # keep the progress readable
            if new:
                st.caption(f"   ↳ found: {new[0]['title']}")
        ranked, summary, recs = summarise(df, ctx, findings)
        st.write("✍️ Writing the executive summary and building the deck...")
        deck = build_deck(name, df, ctx, ranked, summary, recs, PRESENTER)
        status.update(label=f"✅ Analysis complete: {len(ranked)} discoveries", state="complete", expanded=False)
    st.session_state["aa_result"] = (key, ctx, ranked, summary, recs, deck)
    st.balloons()

result = st.session_state.get("aa_result")
if not result or result[0] != key:
    st.info("Press **✨ Analyse my data**. It takes a few seconds and works on any dataset, including your own uploads.")
    st.stop()
_, ctx, ranked, summary, recs, deck = result

stat_cards([("🧾", "Rows analysed", len(df), ""), ("🩺", "Data health", ctx["health"], "/100"),
            ("🔬", "Analyses run", len(STEPS), ""), ("💡", "Discoveries", len(ranked), "")])

left, right = st.columns([1.6, 1], gap="large")
with left:
    st.markdown('<div class="aa-summary"><h3 style="margin-top:0">📋 Executive summary</h3><ul>'
                + "".join(f"<li>{md_bold(s)}</li>" for s in summary) + "</ul></div>", unsafe_allow_html=True)
with right:
    st.markdown("#### 🎯 Recommendations")
    st.markdown("".join(f'<div class="aa-rec" style="animation-delay:{i * .15}s"><b>{i + 1}</b><span>{esc(r)}</span></div>'
                        for i, r in enumerate(recs)), unsafe_allow_html=True)

d1, d2 = st.columns(2)
d1.download_button("📊 Download the presentation (PowerPoint)", deck, f"DataVerse_{name.split('.')[0][:40]}.pptx",
                   "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                   type="primary", use_container_width=True)
d2.caption(f"{len(ranked[:6]) + 4} slides: title, executive summary, one slide per discovery with an editable "
           "chart, recommendations and methods.")

st.markdown("## 🔎 Top discoveries")
st.caption("Ranked by strength of evidence. Every claim comes with the statistic behind it.")
for i, f in enumerate(ranked):
    with st.container(border=True, key=f"card_aa_{i}"):
        text_col, chart_col = st.columns([1, 1.4], gap="large")
        with text_col:
            st.markdown(f'<div class="aa-title"><span class="aa-rank">{i + 1}</span>{f["icon"]}&nbsp;{esc(f["title"])}</div>'
                        f'<div class="aa-badge">{esc(f["badge"])}</div><div class="aa-text">{esc(f["text"])}</div>'
                        f'<div style="margin-top:14px;font-size:.78rem;color:#6B6894">Strength of evidence</div>'
                        f'<div class="aa-meter"><span style="--w:{f["score"] * 100:.0f}%"></span></div>',
                        unsafe_allow_html=True)
        with chart_col:
            if f.get("chart"):
                st.plotly_chart(to_plotly(f["chart"]), use_container_width=True, key=f"aa_chart_{i}")
