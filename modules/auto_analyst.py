"""Auto-Analyst: runs a pipeline of statistical and machine-learning checks and ranks what it finds.

Every step is a function step(df, ctx) -> list of findings. A finding is a dict:
    title, text, score (0..1, how strong/important), badge (short evidence), icon, kind, chart
`chart` is a neutral description that both Plotly (web page) and python-pptx (slides) can draw:
    {"type": "bar" | "hbar" | "line" | "scatter", "title", "x_label", "y_label", ...}
"""
import numpy as np
import pandas as pd

from modules.case_builder import roles
from modules.quality import health_score

TARGET_HINTS = ("target", "label", "class", "outcome", "result", "won", "win", "churn", "price", "revenue",
                "sales", "profit", "score", "grade", "amount", "species", "status")


def _p_text(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def _sample(df, n, seed=0):
    return df if len(df) <= n else df.sample(n, random_state=seed)


def _period_rule(dates):
    span = (dates.max() - dates.min()).days
    return "YE" if span > 365 * 6 else "ME" if span > 90 else "D"


# ---------------- steps ----------------

def step_profile(df, ctx):
    measures, groups, dates = roles(df)
    ctx.update(measures=measures, groups=groups, dates=dates)
    score, grade, checks, issues = health_score(df)
    ctx.update(health=score, grade=grade, checks=checks, issues=issues)
    return []


def step_quality(df, ctx):
    if ctx["health"] >= 92:
        return []
    missing = df.isna().mean().mul(100).round(1)
    missing = missing[missing > 0].sort_values(ascending=False).head(10)
    chart = None
    if len(missing):
        chart = {"type": "hbar", "title": "Share of empty cells per column", "categories": missing.index.tolist(),
                 "values": missing.values.tolist(), "x_label": "% empty"}
    return [{"kind": "quality", "icon": "🩺", "title": f"Data health is {ctx['health']}/100 (grade {ctx['grade']})",
             "text": " ".join(ctx["issues"][:2]) + " Cleaning these first will make every result more reliable.",
             "score": min(1.0, (100 - ctx["health"]) / 40 + 0.2), "badge": f"grade {ctx['grade']}", "chart": chart}]


def step_relationships(df, ctx):
    from scipy.stats import pearsonr, spearmanr
    m = ctx["measures"][:15]
    if len(m) < 2:
        return []
    # Pearson measures straight-line links; Spearman (ranks) is not thrown off by a few extreme values.
    pear, spear = df[m].corr(), df[m].corr(method="spearman")
    pairs = sorted(((max(abs(pear.loc[a, b]), abs(spear.loc[a, b])), a, b) for i, a in enumerate(m) for b in m[i + 1:]
                    if pd.notna(pear.loc[a, b]) and pd.notna(spear.loc[a, b])), reverse=True)
    out = []
    for strength, a, b in pairs[:2]:
        if strength < 0.3:
            break
        pts = df[[a, b]].dropna()
        r, p = pearsonr(pts[a], pts[b])
        rho, p_rho = spearmanr(pts[a], pts[b])
        robust = abs(rho) > abs(r) + 0.1  # outliers are hiding the link from Pearson
        if robust:
            r, p = rho, p_rho
        if p >= 0.05:
            continue
        s = _sample(pts, 400)
        slope, intercept = np.polyfit(pts[a], pts[b], 1)
        level = "strong" if abs(r) >= 0.7 else "moderate"
        symbol = "ρ" if robust else "r"
        extra = (" A few extreme values hide this from ordinary (Pearson) correlation, so the robust rank-based "
                 "Spearman correlation is reported." if robust else
                 f" About {r * r:.0%} of the variation in {b} lines up with {a}.")
        out.append({
            "kind": "relationship", "icon": "🔗",
            "title": f"{a} and {b} {'rise together' if r > 0 else 'move in opposite directions'}",
            "text": f"A {level} {'positive' if r > 0 else 'negative'} correlation ({symbol} = {r:.2f}).{extra} "
                    "This is a link, not proof of cause.",
            "score": float(abs(r)), "badge": f"{symbol} = {r:.2f} · {_p_text(p)}",
            "chart": {"type": "scatter", "title": f"{a} vs {b}", "x_label": a, "y_label": b,
                      "series": {"rows": (s[a].tolist(), s[b].tolist())},
                      "trend": [float(slope), float(intercept)]}})
    return out


def step_groups(df, ctx):
    from scipy.stats import f_oneway
    results = []
    for g in ctx["groups"][:3]:
        for m in ctx["measures"][:6]:
            data = df[[g, m]].dropna()
            parts = [v[m].values for _, v in data.groupby(g) if len(v) >= 2]
            if len(parts) < 2:
                continue
            try:
                f, p = f_oneway(*parts)
            except Exception:
                continue
            if not np.isfinite(p) or p >= 0.05:
                continue
            grand = data[m].mean()
            ss_between = sum(len(x) * (x.mean() - grand) ** 2 for x in parts)
            ss_total = ((data[m] - grand) ** 2).sum()
            eta = ss_between / ss_total if ss_total else 0
            results.append((eta, p, g, m))
    out = []
    used = set()
    for eta, p, g, m in sorted(results, reverse=True):
        if m in used or len(out) == 2:
            continue
        used.add(m)
        means = df.groupby(g)[m].mean().sort_values(ascending=False)
        top, low = means.index[0], means.index[-1]
        if eta > 0.99:  # each group has one fixed value: a lookup, not a discovery
            out.append({"kind": "groups", "icon": "📌", "title": f"Each {g} has its own fixed {m}",
                        "text": f"{m} is set by {g} ({means.index[0]}: {means.iloc[0]:,.2f}, "
                                f"{means.index[-1]}: {means.iloc[-1]:,.2f}). It is a property of the {g}, "
                                "so it is listed for context rather than as a finding.",
                        "score": 0.15, "badge": "fixed per group",
                        "chart": {"type": "bar", "title": f"{m} by {g}", "categories": [str(c) for c in means.index[:15]],
                                  "values": means.values[:15].tolist(), "y_label": m}})
            continue
        gap = (means.iloc[0] - means.iloc[-1]) / abs(means.iloc[-1]) * 100 if means.iloc[-1] else 0
        out.append({
            "kind": "groups", "icon": "🏆", "title": f"{g} makes a real difference to {m}",
            "text": f"Average {m} is {means.iloc[0]:,.2f} for {top} but only {means.iloc[-1]:,.2f} for {low} "
                    f"(a {gap:.0f}% gap). {g} explains {eta:.0%} of the variation in {m}, and an ANOVA test "
                    f"says this is very unlikely to be chance.",
            "score": float(min(1.0, 0.35 + eta * 1.5)), "badge": f"η² = {eta:.2f} · {_p_text(p)}",
            "chart": {"type": "bar", "title": f"Average {m} by {g}", "categories": [str(c) for c in means.index[:15]],
                      "values": means.values[:15].tolist(), "y_label": f"average {m}"}})
    return out


def step_trends(df, ctx):
    from scipy.stats import linregress
    if not ctx["dates"] or not ctx["measures"]:
        return []
    d = ctx["dates"][0]
    out = []
    for m in ctx["measures"][:2]:
        t = df[[d, m]].dropna()
        if t.empty:
            continue
        rule = _period_rule(t[d])
        s = t.set_index(d)[m].resample(rule).sum(min_count=1).dropna()
        if len(s) < 6:
            continue
        x = np.arange(len(s))
        lr = linregress(x, s.values)
        fmt = "%Y" if rule == "YE" else "%b %Y" if rule == "ME" else "%d %b"
        unit = {"YE": "year", "ME": "month", "D": "day"}[rule]
        pct = lr.slope / abs(s.mean()) * 100 if s.mean() else 0
        trend = [float(lr.intercept + lr.slope * i) for i in x]
        significant = lr.pvalue < 0.05
        direction = "growing" if lr.slope > 0 else "shrinking"
        out.append({
            "kind": "trend", "icon": "📈" if lr.slope > 0 else "📉",
            "title": f"{m} is {direction} over time" if significant else f"{m} has no clear trend",
            "text": (f"The trend line moves about {pct:+.1f}% of the average per {unit} "
                     f"({lr.slope:+,.2f} per {unit}). The peak was {s.idxmax():{fmt}} ({s.max():,.2f}) and the low "
                     f"point was {s.idxmin():{fmt}} ({s.min():,.2f}).")
                    + ("" if significant else " The ups and downs look more like noise than a steady direction."),
            "score": float(min(1.0, abs(lr.rvalue))) if significant else 0.2,
            "badge": f"R² = {lr.rvalue ** 2:.2f} · {_p_text(lr.pvalue)}",
            "chart": {"type": "line", "title": f"{m} per {unit}", "categories": [f"{i:{fmt}}" for i in s.index],
                      "series": {m: s.values.tolist(), "trend": trend}, "y_label": m}})
    return out


def step_anomalies(df, ctx):
    m = ctx["measures"][:10]
    if not m:
        return []
    data = df[m].dropna()
    if len(data) < 20:
        return []
    if len(m) >= 2:
        from sklearn.ensemble import IsolationForest
        model = IsolationForest(contamination=0.02, random_state=42).fit(data)
        flags = model.predict(data) == -1
        worst = data.index[np.argmin(model.decision_function(data))]
    else:
        s = data[m[0]]
        q1, q3 = s.quantile([0.25, 0.75])
        flags = ((s < q1 - 3 * (q3 - q1)) | (s > q3 + 3 * (q3 - q1))).values
        worst = (s - s.median()).abs().idxmax()
    n = int(flags.sum())
    if n == 0:
        return []
    z = ((data.loc[worst] - data.mean()) / data.std(ddof=0).replace(0, 1)).sort_values(key=np.abs, ascending=False)
    why = ", ".join(f"{c} {'very high' if v > 0 else 'very low'} ({v:+.1f} SD)" for c, v in z.head(2).items())
    a, b = (m[0], m[1]) if len(m) >= 2 else (m[0], m[0])
    s = data.assign(_flag=flags)
    normal, odd = _sample(s[~s["_flag"]], 400), s[s["_flag"]]
    return [{"kind": "anomaly", "icon": "🚨", "title": f"{n} unusual rows stand out",
             "text": f"{n} rows ({n / len(data):.1%}) do not fit the pattern of the rest. The most extreme one "
                     f"(row {worst}) has {why}. Check them: they may be errors, or the most interesting cases.",
             "score": 0.45, "badge": "Isolation Forest" if len(m) >= 2 else "3×IQR rule",
             "chart": {"type": "scatter", "title": f"Unusual rows on {a} vs {b}", "x_label": a, "y_label": b,
                       "series": {"typical": (normal[a].tolist(), normal[b].tolist()),
                                  "unusual": (odd[a].tolist(), odd[b].tolist())}}}]


def step_segments(df, ctx):
    m = ctx["measures"][:8]
    if len(m) < 2:
        return []
    from modules.clustering import prepare, k_scan, suggest_k, fit, quality, profile, describe, pca_2d
    data, X = prepare(_sample(df, 3000), m)
    if len(data) < 30:
        return []
    scan = k_scan(X, k_max=6)
    k = suggest_k(scan)
    labels = fit(X, k, "K-Means")
    sil = quality(X, labels)["Silhouette"]
    sizes, _, z = profile(data, labels)
    lines = [l.replace("**", "") for l in describe(z, sizes)]
    pts, _ = pca_2d(X)
    series = {}
    for c in range(k):
        sel = pts[labels == c].head(250)
        series[f"Segment {c}"] = (sel["PC1"].round(3).tolist(), sel["PC2"].round(3).tolist())
    return [{"kind": "segments", "icon": "🧩", "title": f"The rows fall into {k} natural segments",
             "text": " ".join(lines[:3]),
             "score": float(max(0.25, min(1.0, sil * 1.6))), "badge": f"silhouette = {sil:.2f}",
             "chart": {"type": "scatter", "title": "Segments (2D map of all columns)", "x_label": "PC1",
                       "y_label": "PC2", "series": series}}]


def pick_target(df, ctx):
    cands = ctx["measures"] + ctx["groups"]
    if not cands:
        return None
    for c in reversed(df.columns):
        if c in cands and any(h in c.lower() for h in TARGET_HINTS):
            return c
    return [c for c in df.columns if c in cands][-1]


def step_drivers(df, ctx):
    from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
    from sklearn.model_selection import cross_val_score
    target = pick_target(df, ctx)
    if target is None:
        return []
    feats = [c for c in ctx["measures"] + ctx["groups"] if c != target][:20]
    if not feats:
        return []
    data = _sample(df[feats + [target]].dropna(subset=[target]), 5000)
    X = pd.get_dummies(data[feats].fillna(data[feats].median(numeric_only=True)), dummy_na=False).fillna(0)
    y = data[target]
    is_reg = target in ctx["measures"] and y.nunique() > 10
    model = (RandomForestRegressor if is_reg else RandomForestClassifier)(n_estimators=120, random_state=42, n_jobs=-1)
    if not is_reg:
        y = y.astype(str)
        if y.value_counts().min() < 3:
            return []
    score = cross_val_score(model, X, y, cv=3, scoring="r2" if is_reg else "accuracy").mean()
    model.fit(X, y)
    imp = pd.Series(model.feature_importances_, index=X.columns)
    by_col = pd.Series({f: imp[[c for c in X.columns if c == f or c.startswith(f + "_")]].sum() for f in feats})
    by_col = (by_col / by_col.sum()).sort_values(ascending=False).head(8)
    metric = f"R² = {score:.2f}" if is_reg else f"accuracy = {score:.0%}"
    quality_word = ("well" if score >= 0.7 else "partly" if score >= 0.4 else "only weakly" if score >= 0.1
                    else "not reliably (extreme values or missing information make it hard)")
    top = by_col.index[0]
    return [{"kind": "drivers", "icon": "🎯", "title": f"{top} is the strongest driver of {target}",
             "text": f"A random forest predicts {target} {quality_word} from the other columns ({metric}, "
                     f"3-fold cross-validated). {top} carries {by_col.iloc[0]:.0%} of the model's attention, "
                     f"followed by {', '.join(by_col.index[1:3])}.",
             "score": float(max(0.3, min(1.0, score))), "badge": metric,
             "chart": {"type": "hbar", "title": f"What drives {target}", "categories": by_col.index.tolist()[::-1],
                       "values": by_col.values.round(3).tolist()[::-1], "x_label": "share of importance"}}]


STEPS = [
    ("Profiling the dataset", "🔍", step_profile),
    ("Checking data quality", "🩺", step_quality),
    ("Testing relationships (Pearson correlation)", "🔗", step_relationships),
    ("Comparing groups (ANOVA)", "🏆", step_groups),
    ("Detecting trends over time (linear regression)", "📈", step_trends),
    ("Hunting for anomalies (Isolation Forest)", "🚨", step_anomalies),
    ("Discovering segments (K-Means + PCA)", "🧩", step_segments),
    ("Finding key drivers (Random Forest)", "🎯", step_drivers),
]


def summarise(df, ctx, findings):
    """Executive summary lines and recommendations from the ranked findings."""
    ranked = sorted(findings, key=lambda f: f["score"], reverse=True)
    summary = [f"{len(df):,} rows and {df.shape[1]} columns analysed; data health {ctx['health']}/100."]
    summary += [f["title"] + "." for f in ranked[:5]]
    kinds = {f["kind"] for f in ranked}
    recs = []
    if "quality" in kinds:
        recs.append("Clean the data first (Data Cleaning page): fill or remove gaps and duplicates.")
    if "drivers" in kinds:
        d = next(f for f in ranked if f["kind"] == "drivers")
        recs.append(f"Focus on the main driver: {d['title'].split(' is ')[0]}. Test changes there first.")
    if "trend" in kinds:
        recs.append("Use the Forecasting Lab to project the trend forward and plan for it.")
    if "segments" in kinds:
        recs.append("Treat each segment differently: they behave differently on the key measures.")
    if "anomaly" in kinds:
        recs.append("Review the unusual rows: fix errors, and study genuine outliers.")
    if "groups" in kinds:
        recs.append("Learn from the best-performing group and apply it to the weakest.")
    return ranked, summary, recs[:4]


def to_plotly(chart):
    """Draw a neutral chart description with Plotly."""
    import plotly.graph_objects as go
    from modules.ui import PALETTE, style_fig
    fig = go.Figure()
    t = chart["type"]
    if t in ("bar", "hbar"):
        horiz = t == "hbar"
        fig.add_trace(go.Bar(x=chart["values"] if horiz else chart["categories"],
                             y=chart["categories"] if horiz else chart["values"],
                             orientation="h" if horiz else "v",
                             marker=dict(color=chart["values"], colorscale=[[0, "#C4B5FD"], [1, "#6D28D9"]])))
    elif t == "line":
        for i, (name, vals) in enumerate(chart["series"].items()):
            trend = name == "trend"
            fig.add_trace(go.Scatter(x=chart["categories"], y=vals, name=name, mode="lines" if trend else "lines+markers",
                                     line=dict(color="#F472B6" if trend else PALETTE[0], width=2 if trend else 3,
                                               dash="dash" if trend else "solid")))
    elif t == "scatter":
        for i, (name, (xs, ys)) in enumerate(chart["series"].items()):
            odd = name == "unusual"
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="markers", name=name,
                                     marker=dict(size=11 if odd else 7, opacity=1 if odd else 0.65,
                                                 color="#F472B6" if odd else PALETTE[i % len(PALETTE)],
                                                 symbol="diamond" if odd else "circle")))
        if chart.get("trend") and chart["series"]:
            xs = next(iter(chart["series"].values()))[0]
            lo, hi = min(xs), max(xs)
            a, b = chart["trend"]
            fig.add_trace(go.Scatter(x=[lo, hi], y=[a * lo + b, a * hi + b], mode="lines", name="trend",
                                     line=dict(color="#F472B6", width=3)))
    fig.update_layout(title=chart["title"], xaxis_title=chart.get("x_label"), yaxis_title=chart.get("y_label"),
                      showlegend=t in ("line", "scatter") and len(fig.data) > 1)
    return style_fig(fig, 360)
