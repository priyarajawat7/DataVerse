import hashlib

import streamlit as st
st.set_page_config(page_title="Talk to DataVerse", page_icon="🎙️", layout="wide")

from modules.state import require_data, source_badge, get_active
from modules.case_builder import roles
from modules.voice_assistant import interpret, speak, transcribe
from modules.ui import esc

df = require_data()
source_badge()
_, name, _ = get_active()
measures, groups, dates = roles(df)

st.markdown("""<style>
.va-hero { display: flex; align-items: center; gap: 30px; padding: 26px 32px; border-radius: 24px; margin-bottom: 14px;
  background: radial-gradient(500px 200px at 15% 50%, #EDE9FE, transparent 70%), #fff;
  border: 1px solid #ECE9FB; box-shadow: 0 6px 24px rgba(76,29,149,.07); }
.va-orb { width: 118px; height: 118px; flex-shrink: 0; border-radius: 50%; position: relative;
  background: conic-gradient(from 0deg, #6D28D9, #38BDF8, #F472B6, #A78BFA, #6D28D9);
  animation: vaSpin 6s linear infinite, vaGlow 2.6s ease-in-out infinite; }
.va-orb::after { content: ""; position: absolute; inset: 13px; border-radius: 50%;
  background: radial-gradient(circle at 35% 30%, #FFFFFF, #EDE9FE 30%, #C4B5FD 62%, #8B5CF6); }
@keyframes vaSpin { to { transform: rotate(360deg); } }
@keyframes vaGlow { 0%, 100% { box-shadow: 0 0 30px rgba(139,92,246,.45); }
                    50% { box-shadow: 0 0 70px rgba(244,114,182,.6), 0 0 20px rgba(56,189,248,.5); } }
.va-hero h2 { margin: 0 0 4px; color: #1E1B4B !important; font-size: 1.9rem; }
.va-hero p { margin: 0; color: #514D7A; font-size: 1.02rem; max-width: 720px; }
.va-wave { display: inline-flex; gap: 4px; align-items: flex-end; height: 22px; margin-left: 10px; vertical-align: middle; }
.va-wave span { width: 4px; border-radius: 4px; background: linear-gradient(#8B5CF6, #F472B6);
  animation: vaBar 1s ease-in-out infinite; }
.va-wave span:nth-child(2) { animation-delay: -.8s; } .va-wave span:nth-child(3) { animation-delay: -.6s; }
.va-wave span:nth-child(4) { animation-delay: -.4s; } .va-wave span:nth-child(5) { animation-delay: -.2s; }
@keyframes vaBar { 0%, 100% { height: 5px; } 50% { height: 22px; } }
[data-testid="stAudioInput"] { background: #fff; border-radius: 16px; padding: 8px 12px;
  border: 2px dashed #C4B5FD; box-shadow: 0 6px 24px rgba(76,29,149,.07); }
[data-testid="stChatMessage"] { background: #fff; border: 1px solid #ECE9FB; border-radius: 16px;
  box-shadow: 0 4px 16px rgba(76,29,149,.05); animation: dvFadeUp .4s ease both; }
</style>""", unsafe_allow_html=True)

st.markdown(f"""<div class="va-hero"><div class="va-orb"></div><div>
<h2>Talk to DataVerse <span class="va-wave"><span></span><span></span><span></span><span></span><span></span></span></h2>
<p>Hi, I'm your data assistant 👋. I'm looking at <b>{esc(name)}</b>. Tap the mic and <b>ask out loud</b>, or type.
I'll answer with numbers, draw the chart, and say the answer back to you. Try <i>"open the galaxy"</i> too.</p>
</div></div>""", unsafe_allow_html=True)

history = st.session_state.setdefault("va_history", [])
if st.session_state.get("va_dataset") != name:  # new dataset: start a fresh conversation
    history.clear()
    st.session_state["va_dataset"] = name


def spoken(col):
    return col.replace("_", " ")


def suggestions():
    out = []
    if groups and measures:
        out.append(f"Which {spoken(groups[0])} has the highest {spoken(measures[0])}?")
    if dates and measures:
        out += [f"Show the trend of {spoken(measures[0])}", f"Forecast {spoken(measures[0])}"]
    if len(measures) >= 2:
        out.append(f"Is {spoken(measures[0])} related to {spoken(measures[1])}?")
    out += ["Find unusual rows", "Summarise this dataset", "Open the galaxy"]
    return out[:6]


def handle(question, by_voice=False):
    with st.spinner("🧠 Thinking..."):
        ans = interpret(df, question, name)
    if ans["page"]:
        st.switch_page(ans["page"])
    history.append({"role": "user", "text": question, "voice": by_voice})
    audio = None
    if st.session_state.get("va_speak", True):
        with st.spinner("🔊 Preparing my voice..."):
            audio = speak(ans["speech"])
    history.append({"role": "assistant", "text": ans["text"], "fig": ans["fig"], "audio": audio})
    del history[:-16]  # keep the last 8 exchanges
    st.session_state["va_autoplay"] = len(history) - 1


# ---------- inputs ----------
typed = st.chat_input("...or type a question about your data")
mic_col, opt_col = st.columns([2, 1], gap="large")
with mic_col:
    rec = st.audio_input("🎙️ Tap the mic, ask your question, then tap again to stop", key="va_mic")
with opt_col:
    st.toggle("🔊 Speak answers aloud", value=True, key="va_speak")
    lang = st.selectbox("Accent", ["en-IN", "en-US", "en-GB"], key="va_lang",
                        format_func=lambda c: {"en-IN": "English (India)", "en-US": "English (US)",
                                               "en-GB": "English (UK)"}[c])

st.caption("Try one of these:")
chips = suggestions()
chip_cols = st.columns(3)
for i, q in enumerate(chips):
    if chip_cols[i % 3].button(q, key=f"va_chip_{i}", use_container_width=True):
        handle(q)

if rec is not None:
    audio_bytes = rec.getvalue()
    digest = hashlib.md5(audio_bytes).hexdigest()
    if digest != st.session_state.get("va_last_rec"):  # process each recording once
        st.session_state["va_last_rec"] = digest
        with st.spinner("👂 Listening to what you said..."):
            text, err = transcribe(audio_bytes, lang)
        if err:
            st.warning(err)
        else:
            handle(text, by_voice=True)
if typed:
    handle(typed)

st.caption("Your voice recording is turned into text by Google's free speech service (needs internet). "
           "All answers are calculated on this computer, and no user text is ever run as code.")

# ---------- conversation ----------
if not history:
    st.info("No questions yet. Tap the mic or a suggestion above to start the conversation.")
autoplay = st.session_state.pop("va_autoplay", None)
order = [j for start in range(len(history) - 2, -1, -2) for j in (start, start + 1)]  # newest exchange first
for i in order:
    msg = history[i]
    if msg["role"] == "user":
        with st.chat_message("user", avatar="🧑"):
            st.markdown(("🎙️ " if msg["voice"] else "") + f"*{msg['text']}*")
    else:
        with st.chat_message("assistant", avatar="🌌"):
            st.markdown(msg["text"])
            if msg.get("fig") is not None:
                st.plotly_chart(msg["fig"], use_container_width=True, key=f"va_fig_{i}")
            if msg.get("audio"):
                st.audio(msg["audio"], format="audio/wav", autoplay=(i == autoplay))
