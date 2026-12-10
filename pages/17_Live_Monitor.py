import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
st.set_page_config(page_title="Live Monitor", page_icon="📡", layout="wide")

from modules.state import require_data, source_badge, get_active
from modules.case_builder import roles
from modules.ui import style_fig, esc

WINDOW, VISIBLE, Z_ALERT = 20, 90, 2.5

df = require_data()
source_badge()
_, name, _ = get_active()
measures, _, dates = roles(df)

st.markdown("""<style>
/* no grey-out flicker while the live panel refreshes every tick */
[data-stale="true"], [data-stale="true"] * { opacity: 1 !important; transition: none !important; }
.lm-live { display: inline-flex; align-items: center; gap: 8px; padding: 4px 14px; border-radius: 999px;
  font-weight: 800; font-size: .8rem; letter-spacing: .08em; }
.lm-live.on { background: #FEE2E2; color: #DC2626; }
.lm-live.off { background: #EDE9FE; color: #6D28D9; }
.lm-dot { width: 9px; height: 9px; border-radius: 50%; background: currentColor; }
.lm-live.on .lm-dot { animation: lmPulse 1s ease-in-out infinite; }
@keyframes lmPulse { 0%, 100% { box-shadow: 0 0 0 0 rgba(220,38,38,.6); } 50% { box-shadow: 0 0 0 7px rgba(220,38,38,0); } }
.lm-alert { display: flex; gap: 10px; align-items: center; padding: 10px 14px; margin: 6px 0; border-radius: 12px;
  background: #fff; border: 1px solid #FECACA; border-left: 4px solid #DC2626; animation: dvFadeUp .4s ease both;
  color: #3B3663; font-size: .9rem; box-shadow: 0 6px 18px rgba(220,38,38,.08); }
</style>""", unsafe_allow_html=True)

st.title("📡 Live Monitor")
st.caption("Your data replayed as a live feed, one reading at a time, like a real monitoring dashboard. "
           "Readings far outside the recent normal range raise an alert instantly.")
if not measures:
    st.warning("Live monitoring needs at least one numeric column.")
    st.stop()

c1, c2, c3 = st.columns([2, 1, 1])
measure = c1.selectbox("Signal to monitor", measures)
speed = c2.select_slider("Speed", ["slow", "normal", "fast"], value="normal")
combine = c3.toggle("One reading per date", value=bool(dates) and df[dates[0]].nunique() >= 60
                    and df[dates[0]].duplicated().mean() > 0.5,
                    disabled=not dates, help="Add up all rows that share the same date.")

# Build the stream in time order
if dates:
    d = dates[0]
    t = df[[d, measure]].dropna().sort_values(d)
    if combine:
        t = t.groupby(d, as_index=False)[measure].sum()
    labels, values = t[d].dt.strftime("%d %b %Y").tolist(), t[measure].to_numpy(float)
else:
    t = df[measure].dropna()
    labels, values = [f"#{i}" for i in t.index], t.to_numpy(float)
n = len(values)
START = min(WINDOW, max(5, n // 6))  # readings shown before the stream starts
if n < 15:
    st.warning("At least 15 readings are needed for a live stream.")
    st.stop()

config = (name, measure, combine)
if st.session_state.get("lm_config") != config:
    st.session_state.update(lm_config=config, lm_pos=START, lm_running=False, lm_alerts=[])

b1, b2, b3, b4 = st.columns([1, 1, 1, 3])
if b1.button("▶ Go live", type="primary", use_container_width=True):
    if st.session_state["lm_pos"] >= n:  # finished: replay from the start
        st.session_state.update(lm_pos=START, lm_alerts=[])
    st.session_state["lm_running"] = True
if b2.button("⏸ Pause", use_container_width=True):
    st.session_state["lm_running"] = False
if b3.button("↺ Restart", use_container_width=True):
    st.session_state.update(lm_pos=START, lm_running=False, lm_alerts=[])
running = st.session_state["lm_running"]
b4.markdown(f'<div style="padding-top:6px"><span class="lm-live {"on" if running else "off"}"><span class="lm-dot"></span>'
            f'{"LIVE" if running else "PAUSED"}</span></div>', unsafe_allow_html=True)

interval = {"slow": 1.5, "normal": 0.8, "fast": 0.35}[speed]


@st.fragment(run_every=interval if running else None)
def live_panel():
    pos = st.session_state["lm_pos"]
    if st.session_state["lm_running"] and pos < n:
        pos += 1
        st.session_state["lm_pos"] = pos
        hist = values[max(0, pos - 1 - WINDOW):pos - 1]
        mu, sd = hist.mean(), hist.std(ddof=0)
        x = values[pos - 1]
        if sd > 0 and abs(x - mu) / sd > Z_ALERT:
            z = (x - mu) / sd
            st.session_state["lm_alerts"].insert(0, (labels[pos - 1], x, z))
            st.toast(f"🚨 {measure} = {x:,.2f} at {labels[pos - 1]} ({z:+.1f}σ from normal)", icon="🚨")
    if pos >= n and st.session_state["lm_running"]:
        st.session_state["lm_running"] = False
        st.rerun(scope="app")  # refresh the LIVE badge and stop the timer

    if pos >= n:
        st.success(f"✅ Stream finished: {n:,} readings replayed, {len(st.session_state['lm_alerts'])} alert(s). "
                   "Press ▶ Go live to replay.")
    seen = values[:pos]
    prev = seen[-2] if pos > 1 else seen[-1]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(f"Current {measure}", f"{seen[-1]:,.2f}", delta=f"{seen[-1] - prev:+,.2f}")
    k2.metric("Rolling average (20)", f"{seen[-WINDOW:].mean():,.2f}")
    k3.metric("Readings streamed", f"{pos:,} / {n:,}")
    k4.metric("🚨 Alerts", len(st.session_state["lm_alerts"]))

    lo = max(0, pos - VISIBLE)
    xs = list(range(lo, pos))
    roll = pd.Series(values[:pos]).rolling(WINDOW, min_periods=5)
    mean, std = roll.mean().shift(1).to_numpy()[lo:pos], roll.std(ddof=0).shift(1).to_numpy()[lo:pos]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs + xs[::-1], y=list(mean + Z_ALERT * std) + list((mean - Z_ALERT * std)[::-1]),
                             fill="toself", fillcolor="rgba(167,139,250,.18)", line=dict(width=0),
                             name="normal range", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=xs, y=mean, name="rolling average", line=dict(color="#A78BFA", dash="dot")))
    fig.add_trace(go.Scatter(x=xs, y=values[lo:pos], name=measure, mode="lines+markers",
                             line=dict(color="#6D28D9", width=3), marker=dict(size=5),
                             text=labels[lo:pos], hovertemplate="%{text}<br>%{y:,.2f}<extra></extra>"))
    alert_x = [i for i in xs if i >= WINDOW and std[i - lo] > 0 and abs(values[i] - mean[i - lo]) > Z_ALERT * std[i - lo]]
    if alert_x:
        fig.add_trace(go.Scatter(x=alert_x, y=values[alert_x], mode="markers", name="alert",
                                 marker=dict(size=15, color="#DC2626", symbol="star", line=dict(color="white", width=1))))
    if pos >= 15:  # short projection from the recent trend
        recent = np.arange(pos - 15, pos)
        a, b = np.polyfit(recent, values[pos - 15:pos], 1)
        ahead = np.arange(pos - 1, pos + 6)
        fig.add_trace(go.Scatter(x=ahead, y=a * ahead + b, name="next 6 (projection)",
                                 line=dict(color="#F472B6", dash="dash", width=2)))
    fig.add_vline(x=pos - 1, line_color="#DC2626" if st.session_state["lm_running"] else "#C4B5FD", line_width=1)
    fig.update_layout(title=f"{measure} · live feed", xaxis_title="reading", yaxis_title=measure,
                      legend=dict(orientation="h", y=-0.2), uirevision="live")
    st.plotly_chart(style_fig(fig, 430), use_container_width=True, key="lm_chart")

    alerts = st.session_state["lm_alerts"]
    st.markdown("#### 🚨 Alert feed")
    if not alerts:
        st.caption(f"No alerts yet. An alert fires when a reading is more than {Z_ALERT}σ away from the last "
                   f"{WINDOW} readings.")
    for when, val, z in alerts[:5]:
        st.markdown(f'<div class="lm-alert">🚨 <b>{esc(when)}</b> · {esc(measure)} = {val:,.2f} '
                    f'<span style="color:#DC2626;font-weight:700">{z:+.1f}σ</span> '
                    f'{"spike" if z > 0 else "drop"} versus the recent normal range</div>', unsafe_allow_html=True)


live_panel()

with st.expander("How the live alerts work"):
    st.markdown(
        f"- Readings are replayed in time order (or row order when there is no date).\n"
        f"- For each new reading, the monitor looks at the previous **{WINDOW}** readings and computes their "
        f"mean and standard deviation (σ).\n"
        f"- If the new reading is more than **{Z_ALERT}σ** away from that mean, an alert fires. This is a "
        "**rolling z-score**, the same idea used in real monitoring and fraud systems.\n"
        "- The pink dashed line projects the next 6 readings from a straight-line fit of the last 15.")
