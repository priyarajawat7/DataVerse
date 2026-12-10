"""Talk to DataVerse: speech-to-text, a rule-based question interpreter, and text-to-speech.

No user text is ever executed as code: every question is matched to a fixed, safe analysis.
"""
import difflib
import io
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px

from modules.case_builder import roles
from modules.ui import style_fig

PAGES = {  # spoken keyword -> (page path, friendly name)
    "galaxy": ("pages/15_Data_Galaxy.py", "the Data Galaxy"),
    "tour": ("pages/13_Data_Tour.py", "the Data Tour"),
    "analyst": ("pages/16_Auto_Analyst.py", "the Auto-Analyst"),
    "live": ("pages/17_Live_Monitor.py", "the Live Monitor"),
    "monitor": ("pages/17_Live_Monitor.py", "the Live Monitor"),
    "prediction": ("pages/14_Prediction_Lab.py", "the Prediction Lab"),
    "forecasting": ("pages/11_Forecasting.py", "the Forecasting Lab"),
    "cluster": ("pages/12_Clustering.py", "the Clustering Lab"),
    "clustering": ("pages/12_Clustering.py", "the Clustering Lab"),
    "report": ("pages/10_Reports.py", "Reports"),
    "cleaning": ("pages/3_Data_Cleaning.py", "Data Cleaning"),
    "explorer": ("pages/1_Dataset_Explorer.py", "the Dataset Explorer"),
    "home": ("home.py", "Home"),
}
NAV_WORDS = ("open", "go to", "take me", "navigate", "launch", "switch to")

_TTS_SCRIPT = r'''
import sys, pyttsx3
e = pyttsx3.init()
for v in e.getProperty("voices"):
    if any(k in v.name for k in ("Heera", "Zira", "Female")):
        e.setProperty("voice", v.id)
        break
e.setProperty("rate", 172)
e.save_to_file(sys.argv[1], sys.argv[2])
e.runAndWait()
'''


# ---------------- speech ----------------

def transcribe(wav_bytes, language="en-IN"):
    """Speech to text with Google's free web speech service. Returns (text, error message)."""
    import speech_recognition as sr
    r = sr.Recognizer()
    try:
        with sr.AudioFile(io.BytesIO(wav_bytes)) as src:
            audio = r.record(src)
        return r.recognize_google(audio, language=language), None
    except sr.UnknownValueError:
        return None, "I couldn't make out any words. Try again a little closer to the mic."
    except sr.RequestError:
        return None, "Speech recognition needs an internet connection. You can type your question instead."
    except Exception as e:
        return None, f"Could not read the recording ({e})."


def speak(text):
    """Text to speech with the computer's built-in voice (offline). Returns WAV bytes, or None."""
    text = re.sub(r"[*_`#]", "", text)[:600]
    try:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reply.wav"
            # a separate process keeps the speech engine from hanging Streamlit on repeated use
            subprocess.run([sys.executable, "-c", _TTS_SCRIPT, text, str(out)], timeout=30, check=True,
                           capture_output=True)
            return out.read_bytes() if out.exists() and out.stat().st_size > 1000 else None
    except Exception:
        return None


# ---------------- understanding ----------------

ADDITIVE = ("revenue", "sales", "sold", "amount", "units", "count", "total", "quantity", "qty", "profit", "cost",
            "spend", "expense", "population", "runs", "orders", "volume")


def _norm(s):
    s = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", str(s))  # PetalLengthCm -> Petal Length Cm
    return re.sub(r"[^a-z0-9 ]+", " ", s.lower().replace("_", " ").replace("-", " ")).strip()


def find_columns(text, columns):
    """Columns mentioned in the text, in the order they are mentioned. Tolerates plurals and small mishearings."""
    t = f" {_norm(text)} "
    words = t.split()
    candidates = []  # (match length, start, end, column)
    for col in columns:
        name = _norm(col)
        if not name:
            continue
        parts = name.split()
        variants = {name, name + "s", name.rstrip("s"), name.replace(" ", "")}
        # people say the start of long names: "study hours" for study_hours_week, "attendance" for attendance_pct
        variants |= {" ".join(parts[:k]) for k in range(2, len(parts))}
        if len(parts) >= 2 and len(parts[0]) >= 5:
            variants.add(parts[0])
        found = [(len(v), t.find(f" {v} ")) for v in variants if f" {v} " in t]
        if not found:  # spacing differences: "pm 25" for pm25, "no 2" for no2
            compact = name.replace(" ", "")
            for n in (2, 3):
                for i in range(len(words) - n + 1):
                    if "".join(words[i:i + n]) == compact:
                        chunk = " ".join(words[i:i + n])
                        found = [(len(chunk), t.find(f" {chunk} "))]
                        break
                if found:
                    break
        if not found:  # fuzzy: compare against word windows of the same length
            n = len(parts)
            for i in range(len(words) - n + 1):
                chunk = " ".join(words[i:i + n])
                if len(chunk) > 3 and difflib.SequenceMatcher(None, chunk, name).ratio() >= 0.84:
                    found = [(len(chunk) - 1, t.find(f" {chunk} "))]  # slightly below an exact match
                    break
        if found:
            length, start = max(found)
            candidates.append((length, start, start + length + 1, col))
    # Longest phrases win; a column cannot claim words already used by a longer match
    taken, hits = [], []
    for length, start, end, col in sorted(candidates, key=lambda c: -c[0]):
        if all(end <= s or start >= e for s, e in taken):
            taken.append((start, end))
            hits.append((start, col))
    return [c for _, c in sorted(hits)]


def _has(t, *words):
    return any(re.search(rf"\b{w}", t) for w in words)


def _answer(text, speech=None, fig=None, page=None):
    return {"text": text, "speech": speech or re.sub(r"\*\*", "", text), "fig": fig, "page": page}


def _fmt(v):
    return f"{v:,.2f}" if isinstance(v, (int, float, np.floating, np.integer)) else str(v)


def interpret(df, question, name="this dataset"):
    """Turn a spoken or typed question into an answer, an optional chart and an optional page to open."""
    t = _norm(question)
    measures, groups, dates = roles(df)
    m_hits = find_columns(question, measures)
    g_hits = find_columns(question, groups)
    m = m_hits[0] if m_hits else (measures[0] if measures else None)

    # 1. Navigation: "open the galaxy"
    if _has(t, *NAV_WORDS) or t.startswith("show me the "):
        for key, (path, label) in PAGES.items():
            if re.search(rf"\b{key}", t):
                return _answer(f"Opening {label}.", page=path)

    # 2. Greeting / help
    if any(re.search(rf"\b{w}\b", t) for w in ("hello", "hi", "hey", "help", "what can you do", "who are you")) \
            and len(t.split()) <= 6 and not m_hits and not g_hits:
        ex_g = groups[0] if groups else "category"
        ex_m = measures[0] if measures else "value"
        return _answer(f"Hi! I'm DataVerse. I'm looking at **{name}**. Ask me things like: "
                       f"*Which {ex_g} has the highest {ex_m}?*, *Show the trend of {ex_m}*, "
                       f"*Find unusual rows*, or *Open the galaxy*.",
                       speech=f"Hi! I'm DataVerse. I'm looking at {name}. Ask me which {ex_g} has the highest "
                              f"{ex_m}, ask for a trend, or say open the galaxy.")

    # 3. Summary
    if _has(t, "summar", "describe", "overview", "tell me about", "what is this data", "explain the data"):
        from modules.quality import health_score
        from modules.insight_engine import generate_insights
        score, grade, _, _ = health_score(df)
        facts = generate_insights(df)[1:4]
        text = (f"**{name}** has **{len(df):,} rows** and **{df.shape[1]} columns**, with a data health score of "
                f"**{score}/100** (grade {grade}).\n\n" + "\n".join(f"- {f}" for f in facts))
        speech = (f"This dataset has {len(df):,} rows and {df.shape[1]} columns. Its health score is {score} out of 100. "
                  + " ".join(re.sub(r"\*\*", "", f) for f in facts[:2]))
        return _answer(text, speech)

    # 4. Size
    if _has(t, "how many rows", "how many records", "how many entries", "how big", "size of"):
        return _answer(f"There are **{len(df):,} rows** and **{df.shape[1]} columns**.")

    # 5. Anomalies
    if _has(t, "unusual", "anomal", "outlier", "strange", "weird", "odd ", "suspicious"):
        if not measures:
            return _answer("There are no numeric columns to check for unusual values.")
        from modules.anomaly_detection import isolation_forest_outliers, iqr_outliers
        cols = m_hits or measures[:6]
        data = df[cols].dropna()
        flags = (isolation_forest_outliers(data, cols, contamination=0.03) if len(cols) >= 2
                 else iqr_outliers(data[cols[0]])).reindex(data.index, fill_value=False)
        n = int(flags.sum())
        x, y = (cols[0], cols[1]) if len(cols) >= 2 else (None, cols[0])
        plot = data.assign(kind=np.where(flags, "unusual", "typical"), row=data.index)
        fig = px.scatter(plot, x=x or "row", y=y, color="kind", title=f"Unusual rows ({n})",
                         color_discrete_map={"unusual": "#F472B6", "typical": "#A78BFA"})
        return _answer(f"I found **{n} unusual rows** out of {len(data):,} ({n / max(len(data), 1):.1%}). "
                       "They are highlighted in pink.", fig=style_fig(fig, 380))

    # 6. Correlation / relationship
    if _has(t, "correlat", "related", "relationship", "connected", "affect", "depend"):
        if len(measures) < 2:
            return _answer("I need at least two numeric columns to check a relationship.")
        if len(m_hits) >= 2:
            a, b = m_hits[:2]
        else:
            corr = df[measures].corr().abs()
            corr = corr.where(~np.eye(len(corr), dtype=bool), 0)  # ignore each column's link with itself
            a = m_hits[0] if m_hits else corr.max().idxmax()
            b = corr[a].idxmax()
        r = df[a].corr(df[b])
        level = "strong" if abs(r) >= 0.7 else "moderate" if abs(r) >= 0.4 else "weak"
        fig = px.scatter(df.sample(min(len(df), 2000), random_state=0), x=a, y=b, opacity=0.7,
                         title=f"{a} vs {b} (r = {r:.2f})", color_discrete_sequence=["#6D28D9"])
        return _answer(f"**{a}** and **{b}** have a **{level} {'positive' if r > 0 else 'negative'}** correlation "
                       f"(r = {r:.2f}). That shows a link, not proof that one causes the other.",
                       fig=style_fig(fig, 380))

    # 7. Forecast
    if _has(t, "forecast", "predict", "future", "next month", "next year", "will be", "expect") and dates and m:
        from modules.forecasting import FREQUENCIES, backtest, build_series, forecast, suggest_frequency
        freq = suggest_frequency(df[dates[0]])
        s = build_series(df, dates[0], m, freq, "sum")
        if len(s) >= 8:
            season, test = FREQUENCIES[freq][1], max(2, min(len(s) // 4, 6))
            board, _ = backtest(s, test, season)
            best, rmse = board.loc[0, "Model"], float(board.loc[0, "RMSE"])
            fc = forecast(s, best, 6, season, rmse, test)
            fig = px.line(x=list(s.index) + list(fc.index), y=list(s.values) + list(fc["forecast"]),
                          color=["actual"] * len(s) + ["forecast"] * len(fc), markers=True,
                          title=f"{m}: next 6 periods ({best})", labels={"x": "", "y": m},
                          color_discrete_map={"actual": "#6D28D9", "forecast": "#F472B6"})
            end = fc["forecast"].iloc[-1]
            change = (end / s.iloc[-1] - 1) * 100 if s.iloc[-1] else 0
            return _answer(f"Using **{best}** (the best of six models in a backtest), I expect **{m}** to be about "
                           f"**{_fmt(end)}** by {fc.index[-1]:%B %Y}, which is {change:+.1f}% from the latest value.",
                           fig=style_fig(fig, 380))

    # 8. Trend over time
    if _has(t, "trend", "over time", "growth", "growing", "change", "timeline", "history") and dates and m:
        d = dates[0]
        span = (df[d].max() - df[d].min()).days
        rule = "YE" if span > 365 * 6 else "ME" if span > 90 else "D"
        s = df[[d, m]].dropna().set_index(d)[m].resample(rule).sum(min_count=1).dropna()
        if len(s) >= 2:
            change = (s.iloc[-1] / s.iloc[0] - 1) * 100 if s.iloc[0] else 0
            fig = px.area(x=s.index, y=s.values, title=f"{m} over time", labels={"x": "", "y": m},
                          color_discrete_sequence=["#6D28D9"])
            return _answer(f"**{m}** went from {_fmt(s.iloc[0])} to {_fmt(s.iloc[-1])} (**{change:+.1f}%**). "
                           f"The peak was {s.idxmax():%B %Y} at {_fmt(s.max())}.", fig=style_fig(fig, 380))

    # 9. Group ranking: "which region has the highest sales", "top 3 products by revenue"
    if groups and m and (g_hits or _has(t, "which", "top", "best", "worst", "highest", "lowest", "most",
                                        "least", "compare", "by ", "per ", "each")):
        g = g_hits[0] if g_hits else groups[0]
        additive = any(k in m.lower() for k in ADDITIVE)
        how = ("mean" if _has(t, "average", "mean", "typical") else "sum" if _has(t, "total", "overall", "sum")
               else "sum" if additive else "mean")
        agg = df.groupby(g)[m].agg(how).sort_values(ascending=False)
        low = _has(t, "lowest", "least", "smallest", "minimum", "fewest", "bottom")
        top_n = re.search(r"\btop (\d+)|\b(\d+) (best|top)", t)
        k = int(next(x for x in top_n.groups() if x and x.isdigit())) if top_n else None
        shown = agg.tail(k or 15) if low else agg.head(k or 15)
        fig = px.bar(x=[str(i) for i in shown.index], y=shown.values, title=f"{'Average' if how == 'mean' else 'Total'} {m} by {g}",
                     labels={"x": g, "y": m}, color=shown.values, color_continuous_scale=["#C4B5FD", "#6D28D9"])
        fig.update_layout(coloraxis_showscale=False)
        pick = agg.index[-1] if low else agg.index[0]
        word = "lowest" if low else "highest"
        return _answer(f"**{pick}** has the {word} {'average' if how == 'mean' else 'total'} {m}: "
                       f"**{_fmt(agg[pick])}**. " + (f"Next is {agg.index[1]} with {_fmt(agg.iloc[1])}."
                                                    if not low and len(agg) > 1 else ""),
                       fig=style_fig(fig, 380))

    # 10. Distribution
    if _has(t, "distribution", "spread", "histogram", "range", "vary") and m:
        s = df[m].dropna()
        fig = px.histogram(s, nbins=30, title=f"Distribution of {m}", color_discrete_sequence=["#8B5CF6"])
        fig.update_layout(showlegend=False)
        return _answer(f"**{m}** ranges from {_fmt(s.min())} to {_fmt(s.max())}. Half the values sit between "
                       f"{_fmt(s.quantile(.25))} and {_fmt(s.quantile(.75))}, around a median of {_fmt(s.median())}.",
                       fig=style_fig(fig, 380))

    # 11. Single statistics: average / total / max / min / median
    stats = [("average", "mean"), ("mean", "mean"), ("total", "sum"), ("sum", "sum"), ("maximum", "max"),
             ("highest", "max"), ("max", "max"), ("minimum", "min"), ("lowest", "min"), ("min", "min"),
             ("median", "median")]
    for word, how in stats:
        if _has(t, word) and m_hits:
            v = df[m_hits[0]].agg(how)
            label = {"mean": "average", "sum": "total"}.get(how, how)
            return _answer(f"The {label} {m_hits[0]} is **{_fmt(v)}**.")

    # 12. Fall back to the existing keyword engine, then to a helpful hint
    from modules.question_engine import answer_question
    ans = answer_question(df, question)
    if "couldn't find" not in ans and "Please type" not in ans:
        return _answer(ans)
    cols = ", ".join((measures + groups)[:8])
    return _answer(f"I didn't quite get that. Try naming a column. I know about: {cols}.",
                   speech="Sorry, I didn't quite get that. Try mentioning one of the column names.")
