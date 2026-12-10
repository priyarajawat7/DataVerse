import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
st.set_page_config(page_title="Prediction Lab", page_icon="🤖", layout="wide")

from modules.state import require_data, source_badge, get_active
from modules.prediction import (detect_task, feature_candidates, train_and_compare, feature_importance,
                                baseline, prepare)
from modules.ui import info_cards, insights, style_fig, PALETTE

df = require_data()
source_badge()
_, name, _ = get_active()
st.title("🤖 Prediction Lab")
st.caption("Machine learning on your data. Pick a column, and five models compete to predict it.")

with st.expander("How this works"):
    st.markdown(
        "1. **Target**: the column to predict. Numbers with many values make a **regression** task "
        "(predict a quantity). Labels or a few values make a **classification** task (predict a group).\n"
        "2. **Preparation**: missing values are filled (median or most common value), numbers are "
        "standardised, and categories are one-hot encoded. All of this happens inside a scikit-learn "
        "**Pipeline**, so there is no data leakage.\n"
        "3. **Fair test**: 20% of rows are hidden as a **test set**. On the other 80%, each model is "
        "**cross-validated** (trained and checked on rotating folds), then retrained and scored on the hidden 20%.\n"
        "4. **Scores**:\n"
        "   - R² (share of variation explained, 1 = perfect)\n"
        "   - MAE / RMSE (typical error)\n"
        "   - Accuracy\n"
        "   - F1 (balances precision and recall across classes)\n"
        "5. **Baseline**: a 'dumb' model that always guesses the average or the most common class. "
        "A real model must beat it.\n"
        "6. **Feature importance** (permutation): shuffle one column and see how much the score drops. "
        "A big drop means the model relies on that column.")


def target_options():
    out = []
    for c in df.columns:
        s = df[c]
        if pd.api.types.is_datetime64_any_dtype(s) or s.nunique() < 2:
            continue
        if not pd.api.types.is_numeric_dtype(s) and s.nunique() > 50:
            continue
        if c.lower() == "id" or c.lower().endswith(("_id", " id")):
            continue
        out.append(c)
    return out


targets = target_options()
if not targets:
    st.warning("No column here can be predicted (each needs at least two different values).")
    st.stop()

c1, c2 = st.columns([2, 1])
target = c1.selectbox("🎯 What do you want to predict?", targets, index=len(targets) - 1)
detected = detect_task(df[target])
tasks = ["classification", "regression"] if pd.api.types.is_numeric_dtype(df[target]) else ["classification"]
task = c2.radio("Task", tasks, index=tasks.index(detected), horizontal=True,
                format_func=lambda t: {"classification": "🏷️ Classification", "regression": "📏 Regression"}[t])
if task == "classification" and df[target].nunique() > 30:
    st.warning(f"{target} has {df[target].nunique()} different values. That is a lot of classes; "
               "regression may suit it better.")

candidates = feature_candidates(df, target)
if not candidates:
    st.warning("There are no usable input columns besides the target.")
    st.stop()
features = st.multiselect("Input columns (features)", candidates, default=candidates[:25])
if not features:
    st.info("Pick at least one input column.")
    st.stop()


@st.cache_data(show_spinner=False, max_entries=6)
def run(data, target, features, task):
    return train_and_compare(data, target, list(features), task)


@st.cache_data(show_spinner=False, max_entries=12)
def importance(data, target, features, task, model_name):
    res = run(data, target, features, task)
    return feature_importance(res["pipelines"][model_name], res["X_test"], res["y_test"], task)


config = (name, target, tuple(features), task)
if st.button("🚀 Train 5 models", type="primary"):
    st.session_state["pl_config"] = config
if st.session_state.get("pl_config") != config:
    st.info("Choose the target and inputs, then press **Train 5 models**.")
    st.stop()

with st.spinner("Training, cross-validating and testing 5 models..."):
    res = run(df, target, tuple(features), task)
board = res["leaderboard"]
if board.empty:
    st.error("No model could be trained on this selection. Try different columns.")
    st.stop()

main_metric = "Test R²" if task == "regression" else "Test F1 (macro)"
best = board.loc[0, "Model"]
_, y_all = prepare(df, target, features)
base = baseline(res["y_test"], y_all.astype(str) if task == "classification" else y_all, task)

# ---------- Winner ----------
st.markdown("## 🏆 Results")
if task == "regression":
    headline = (f"**{best}** explains **{board.loc[0, 'Test R²']:.0%}** of the variation in {target} "
                f"on rows it never saw. Typical error: ±{board.loc[0, 'Test MAE']:,.2f}.")
    vs_base = f"The baseline (always guess the average) scores R² = {base['Test R²']:.2f}."
else:
    headline = (f"**{best}** labels **{board.loc[0, 'Test accuracy']:.0%}** of unseen rows correctly "
                f"(F1 = {board.loc[0, 'Test F1 (macro)']:.2f}).")
    vs_base = (f"The baseline (always guess the most common class) gets {base['Test accuracy']:.0%} right, "
               f"F1 = {base['Test F1 (macro)']:.2f}.")
info_cards([("🥇", "Best model", headline),
            ("📏", "Compared with guessing", vs_base),
            ("🧪", "Fair test", f"Trained on **{res['n_train']:,}** rows, tested on **{res['n_test']:,}** hidden rows, "
                               f"with 3-fold cross-validation.")])

left, right = st.columns([1.2, 1], gap="large")
with left:
    fmt = {c: "{:.3f}" for c in board.columns if c != "Model"}
    st.dataframe(board.style.format(fmt).highlight_max(subset=[main_metric], color="#EDE9FE"),
                 use_container_width=True, hide_index=True)
with right:
    fig = px.bar(board.sort_values(main_metric), x=main_metric, y="Model", orientation="h",
                 color="Model", color_discrete_sequence=PALETTE, title=f"Model comparison ({main_metric})")
    fig.update_layout(showlegend=False)
    st.plotly_chart(style_fig(fig, 300), use_container_width=True)

model_name = st.selectbox("Inspect a model", board["Model"].tolist())
pipe = res["pipelines"][model_name]
y_test, X_test = res["y_test"], res["X_test"]
pred = pipe.predict(X_test)

# ---------- Diagnostics ----------
d1, d2 = st.columns(2, gap="large")
with d1:
    if task == "regression":
        lo, hi = float(min(y_test.min(), pred.min())), float(max(y_test.max(), pred.max()))
        fig = px.scatter(x=y_test, y=pred, opacity=0.65, labels={"x": f"Actual {target}", "y": "Predicted"},
                         title="Actual vs predicted (dots on the line = perfect)",
                         color_discrete_sequence=["#818CF8"])
        fig.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", name="perfect",
                                 line=dict(color="#F472B6", dash="dash")))
    else:
        labels = res["classes"]
        cm = pd.crosstab(pd.Categorical(y_test, labels), pd.Categorical(pred, labels), dropna=False)
        fig = px.imshow(cm.values, x=[str(l) for l in labels], y=[str(l) for l in labels], text_auto=True,
                        color_continuous_scale="Purples", labels=dict(x="Predicted", y="Actual", color="Rows"),
                        title="Confusion matrix (diagonal = correct)")
    st.plotly_chart(style_fig(fig, 400), use_container_width=True)
with d2:
    with st.spinner("Measuring which columns matter..."):
        imp = importance(df, target, tuple(features), task, model_name)
    top = imp.head(12).iloc[::-1]
    fig = px.bar(top, x="importance", y="feature", orientation="h", error_x="spread",
                 title="What drives the prediction? (permutation importance)",
                 color="importance", color_continuous_scale="Purples")
    fig.update_layout(coloraxis_showscale=False)
    st.plotly_chart(style_fig(fig, 400), use_container_width=True)
strong = imp[imp["importance"] > 0.01]
if len(strong):
    names = ", ".join(f"**{f}**" for f in strong["feature"].head(3))
    insights([f"The model relies most on {names}. Shuffling these hurts the score the most.",
              "Importance shows what the model uses, not what causes the outcome in real life."])

# ---------- Live prediction ----------
st.markdown("## 🔮 Try it live")
st.caption("Move the sliders. The prediction updates instantly. Columns not shown keep their typical value.")
X_full, _ = prepare(df, target, features)
row = {}
for c in features:
    s = X_full[c].dropna()
    row[c] = float(s.median()) if pd.api.types.is_numeric_dtype(X_full[c]) else (s.mode().iloc[0] if len(s) else np.nan)
typical = dict(row)  # baseline for the explanation below
shown = imp["feature"].head(8).tolist()
cols = st.columns(4)
for i, c in enumerate(shown):
    s = X_full[c].dropna()
    box = cols[i % 4]
    if pd.api.types.is_numeric_dtype(X_full[c]):
        lo, hi = float(s.min()), float(s.max())
        if lo == hi:
            continue
        is_int = (s % 1 == 0).all() and hi - lo <= 1000
        if is_int:
            row[c] = box.slider(c, int(lo), int(hi), int(round(row[c])), key=f"pl_{c}")
        else:
            row[c] = box.slider(c, lo, hi, float(row[c]), (hi - lo) / 100, key=f"pl_{c}")
    else:
        opts = sorted(s.unique().tolist())
        row[c] = box.selectbox(c, opts, index=opts.index(row[c]) if row[c] in opts else 0, key=f"pl_{c}")

one = pd.DataFrame([row])[features]
p1, p2 = st.columns([1, 2], gap="large")
with p1:
    value = pipe.predict(one)[0]
    shown_value = f"{value:,.2f}" if task == "regression" else str(value)
    st.metric(f"🔮 Predicted {target}", shown_value)
    st.caption(f"Model: {model_name}")
with p2:
    if task == "classification" and hasattr(pipe, "predict_proba"):
        proba = pd.Series(pipe.predict_proba(one)[0], index=pipe.classes_).sort_values()
        fig = px.bar(x=proba.values, y=[str(i) for i in proba.index], orientation="h", range_x=[0, 1],
                     labels={"x": "Probability", "y": ""}, title="How sure is the model?",
                     color=proba.values, color_continuous_scale="Purples")
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(style_fig(fig, 260), use_container_width=True)
    elif task == "regression":
        fig = px.histogram(y_all, nbins=40, title=f"Where the prediction sits among real {target} values",
                           color_discrete_sequence=["#818CF8"])
        fig.add_vline(x=value, line_color="#F472B6", line_width=3, annotation_text="prediction")
        fig.update_layout(showlegend=False)
        st.plotly_chart(style_fig(fig, 260), use_container_width=True)

# ---------- Explain this prediction ----------
st.markdown("## 🧩 Why this prediction?")
st.caption("Starts from the prediction for a completely typical row, then adds your changes one column at a time. "
           "Each bar shows how much that column pushed the prediction up or down (an explanation in the spirit of SHAP).")


def score_of(r):
    frame = pd.DataFrame([r])[features]
    if task == "regression":
        return float(pipe.predict(frame)[0])
    return float(pipe.predict_proba(frame)[0][list(pipe.classes_).index(value)])


current = dict(typical)
steps = [("Typical row", score_of(current))]
for c in shown:
    if row[c] != typical[c]:
        current[c] = row[c]
        steps.append((f"{c} = {row[c]:,.4g}" if isinstance(row[c], (int, float)) else f"{c} = {row[c]}",
                      score_of(current)))
if len(steps) == 1:
    st.info("Move a slider above. The chart will show how each change moves the prediction.")
else:
    labels = [s[0] for s in steps] + ["Your prediction"]
    deltas = [steps[0][1]] + [steps[i][1] - steps[i - 1][1] for i in range(1, len(steps))] + [steps[-1][1]]
    unit = "" if task == "regression" else f" (probability of '{value}')"
    fig = go.Figure(go.Waterfall(
        x=labels, y=deltas, measure=["absolute"] + ["relative"] * (len(steps) - 1) + ["total"],
        text=[f"{d:+.3g}" if 0 < i < len(deltas) - 1 else f"{d:.3g}" for i, d in enumerate(deltas)],
        textposition="outside", connector=dict(line=dict(color="#C4B5FD")),
        increasing=dict(marker=dict(color="#34D399")), decreasing=dict(marker=dict(color="#F472B6")),
        totals=dict(marker=dict(color="#6D28D9"))))
    fig.update_layout(title=f"How each change moved the predicted {target}{unit}", showlegend=False)
    st.plotly_chart(style_fig(fig, 380), use_container_width=True)
    biggest = max(range(1, len(steps)), key=lambda i: abs(steps[i][1] - steps[i - 1][1]))
    move = steps[biggest][1] - steps[biggest - 1][1]
    insights([f"The biggest push came from **{labels[biggest]}**: it moved the prediction by **{move:+.3g}**."])
