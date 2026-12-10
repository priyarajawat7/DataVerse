import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
st.set_page_config(page_title="Data Galaxy", page_icon="🌌", layout="wide")

from modules.state import require_data, source_badge
from modules.case_builder import roles
from modules.anomaly_detection import isolation_forest_outliers
from modules.ui import info_cards, PALETTE

MAX_STARS = 3000
STAR_COLORS = ["#A78BFA", "#38BDF8", "#34D399", "#FBBF24", "#818CF8", "#FB923C", "#22D3EE", "#E879F9"]

df = require_data()
source_badge()
st.title("🌌 Data Galaxy")
st.caption("Your dataset as a universe. Every star is one row. Stars that sit close together are similar rows.")

measures, groups, _ = roles(df)
if len(measures) < 3:
    st.warning("The galaxy needs at least three numeric columns to build a 3D space.")
    st.stop()

with st.expander("How this works"):
    st.markdown(
        "- Each row is described by many numbers. That is a point in a space with many dimensions.\n"
        "- **PCA** (principal component analysis) finds the 3 directions where rows differ the most "
        "and flattens the space down to 3D, keeping as much of the spread as possible.\n"
        "- Colours show **clusters** (K-Means), a category, or the value of a measure.\n"
        "- **Pink diamonds** are rows that **Isolation Forest** marks as unusual (the 'supernovas').\n"
        "- Press **▶ Orbit** to fly around the galaxy. You can also drag to rotate and scroll to zoom.")

c1, c2, c3 = st.columns([2, 1, 1])
cols = c1.multiselect("Dimensions (numeric columns)", measures, default=measures[:10])
modes = ["Clusters"] + (["Category"] if groups else []) + ["Measure"]
mode = c2.radio("Colour stars by", modes, horizontal=True)
if len(cols) < 3:
    st.info("Pick at least three columns.")
    st.stop()

data = df[cols].dropna()
if len(data) > MAX_STARS:
    data = data.sample(MAX_STARS, random_state=42)
if len(data) < 10:
    st.warning("Not enough complete rows.")
    st.stop()


@st.cache_data(show_spinner=False)
def embed(values):
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler
    X = StandardScaler().fit_transform(values)
    pca = PCA(n_components=3, random_state=42).fit(X)
    return X, pca.transform(X), pca.explained_variance_ratio_, pca.components_


X, pts, ratio, loadings = embed(data.values)

if mode == "Clusters":
    k = c3.slider("Clusters", 2, 8, 4)
    from sklearn.cluster import KMeans
    labels = KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(X)
    color_values = pd.Series([f"Cluster {i}" for i in labels], index=data.index)
elif mode == "Category":
    g = c3.selectbox("Category", groups)
    color_values = df.loc[data.index, g].astype(str)
else:
    m = c3.selectbox("Measure", cols)
    color_values = data[m]

unusual = isolation_forest_outliers(data, cols, contamination=0.03).reindex(data.index, fill_value=False)

# ---------- Build the galaxy ----------
radius = float(np.abs(pts).max()) or 1.0
rng = np.random.default_rng(7)
bg = rng.normal(size=(500, 3))
bg = bg / np.linalg.norm(bg, axis=1, keepdims=True) * radius * rng.uniform(1.15, 1.6, size=(500, 1))

hover_cols = cols[:4]
hover = data[hover_cols].round(2).astype(str).apply(
    lambda r: "<br>".join(f"{c}: {v}" for c, v in r.items()), axis=1)

fig = go.Figure()
fig.add_trace(go.Scatter3d(x=bg[:, 0], y=bg[:, 1], z=bg[:, 2], mode="markers", hoverinfo="skip",
                           marker=dict(size=1.6, color="white", opacity=0.35), showlegend=False))
normal = ~unusual.values
if mode == "Measure":
    fig.add_trace(go.Scatter3d(
        x=pts[normal, 0], y=pts[normal, 1], z=pts[normal, 2], mode="markers", name="rows",
        text=hover[normal], hovertemplate="%{text}<extra></extra>",
        marker=dict(size=3.6, color=color_values[normal], colorscale="Plasma", opacity=0.9,
                    colorbar=dict(title=str(color_values.name), thickness=12))))
else:
    for i, key in enumerate(sorted(color_values.unique())):
        mask = normal & (color_values.values == key)
        fig.add_trace(go.Scatter3d(
            x=pts[mask, 0], y=pts[mask, 1], z=pts[mask, 2], mode="markers", name=str(key),
            text=hover[mask], hovertemplate="%{text}<extra>" + str(key) + "</extra>",
            marker=dict(size=4.2, color=STAR_COLORS[i % len(STAR_COLORS)], opacity=0.95)))
        # soft halo behind each cluster makes the stars glow
        fig.add_trace(go.Scatter3d(
            x=pts[mask, 0], y=pts[mask, 1], z=pts[mask, 2], mode="markers", hoverinfo="skip",
            showlegend=False, marker=dict(size=13, color=STAR_COLORS[i % len(STAR_COLORS)], opacity=0.1)))
if unusual.any():
    u = unusual.values
    fig.add_trace(go.Scatter3d(x=pts[u, 0], y=pts[u, 1], z=pts[u, 2], mode="markers", name="✨ unusual",
                               text=hover[u], hovertemplate="UNUSUAL ROW<br>%{text}<extra></extra>",
                               marker=dict(size=7, color="#F472B6", symbol="diamond", opacity=1,
                                           line=dict(color="white", width=1))))

# Orbit animation: the camera circles the galaxy twice
frames = []
for i, t in enumerate(np.linspace(0, 4 * np.pi, 144)):
    eye = dict(x=1.35 * np.cos(t), y=1.35 * np.sin(t), z=0.45 + 0.2 * np.sin(t / 2))
    frames.append(go.Frame(layout=dict(scene_camera=dict(eye=eye)), name=str(i)))
fig.frames = frames
axis = dict(visible=False, showbackground=False)
fig.update_layout(
    height=680, paper_bgcolor="#05071A", font=dict(color="#E8E6FF", family="Inter, sans-serif"),
    margin=dict(l=0, r=0, t=10, b=0),
    scene=dict(xaxis=axis, yaxis=axis, zaxis=axis, bgcolor="#05071A",
               camera=dict(eye=dict(x=1.35, y=0, z=0.45))),
    legend=dict(bgcolor="rgba(21,27,69,.75)", bordercolor="rgba(168,85,247,.45)", borderwidth=1,
                x=0.01, y=0.98, itemsizing="constant", font=dict(color="#E4E1FF", size=13)),
    hoverlabel=dict(bgcolor="#15123D", font=dict(color="#FFFFFF")),
    updatemenus=[dict(type="buttons", direction="left", x=0.99, y=0.98, xanchor="right", yanchor="top",
                      showactive=False, pad=dict(r=6, t=6),
                      bgcolor="#7C3AED", font=dict(color="white"),
                      buttons=[dict(label="▶ Orbit", method="animate",
                                    args=[None, dict(frame=dict(duration=45, redraw=True),
                                                     transition=dict(duration=0), fromcurrent=True)]),
                               dict(label="⏸", method="animate",
                                    args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")])])])
st.plotly_chart(fig, use_container_width=True, key="galaxy")


def axis_story(i):
    w = pd.Series(loadings[i], index=cols)
    top = w.abs().sort_values(ascending=False).index[:2]
    return " and ".join(f"**{c}**" for c in top)


info_cards([
    ("⭐", "Stars", f"**{len(data):,}** rows shown" + (f" (a sample of {len(df):,})" if len(df) > len(data) else "")),
    ("🧭", "The 3 axes", f"Keep **{ratio.sum():.0%}** of the information. Axis 1 is driven by {axis_story(0)}, "
                         f"axis 2 by {axis_story(1)}."),
    ("💎", "Supernovas", f"**{int(unusual.sum())}** unusual rows glow pink. Hover over them to see why they stand out."),
])
