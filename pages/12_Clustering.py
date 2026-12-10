import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
st.set_page_config(page_title="Clustering Lab", page_icon="🧩", layout="wide")

from modules.state import require_data, source_badge, get_active, set_active
from modules.preprocessing import column_types
from modules.clustering import (ALGORITHMS, prepare, k_scan, suggest_k, fit, quality,
                                compare_algorithms, pca_2d, profile, describe)

df = require_data()
source_badge()
num_cols, _, _ = column_types(df)
st.title("🧩 Clustering Lab")
st.caption("Clusters are groups of similar rows that the algorithm finds. They describe patterns "
           "and are not official categories.")

candidates = [c for c in num_cols if df[c].nunique() > 1 and c != "cluster"]
if len(candidates) < 2:
    st.warning("Clustering needs at least two numeric columns that have more than one value.")
    st.stop()

with st.expander("How this works"):
    st.markdown(
        "1. The chosen columns are **standardised** so that a column with large numbers (like revenue) "
        "does not outweigh a column with small numbers (like a rating).\n"
        "2. **Choosing k** (the number of groups):\n"
        "   - The **elbow chart** shows where adding more clusters stops helping much.\n"
        "   - The **silhouette score** (-1 to 1) measures how well each row fits its own cluster compared with "
        "the nearest other cluster. The suggested k is the one with the highest score.\n"
        "3. Three algorithms are compared:\n"
        "   - **K-Means** finds round groups around centres.\n"
        "   - **Agglomerative (Ward)** merges similar rows from the bottom up.\n"
        "   - **Gaussian Mixture** fits overlapping bell-shaped groups.\n"
        "4. Quality scores:\n"
        "   - Silhouette: higher is better.\n"
        "   - Davies-Bouldin: lower is better.\n"
        "   - Calinski-Harabasz: higher is better.\n"
        "5. **PCA** squeezes all the columns into 2 dimensions so the clusters can be plotted.\n"
        "6. **Profiles** describe each cluster in standard deviations (SD) above or below the overall average.")

default_cols = [c for c in candidates if not c.lower().endswith(("_id", "id"))][:6] or candidates[:6]
cols = st.multiselect("Columns to cluster on", candidates, default=default_cols)
if len(cols) < 2:
    st.info("Pick at least two columns.")
    st.stop()

data, X = prepare(df, cols)
if len(data) < 10:
    st.warning("At least 10 complete rows are needed.")
    st.stop()
dropped = len(df) - len(data)
if dropped:
    st.caption(f"{dropped:,} rows with missing values in these columns were left out.")

# Step 1: choose k
with st.spinner("Scanning k = 2 to 10..."):
    scan = k_scan(X)
best_k = suggest_k(scan)
fig_k = make_subplots(specs=[[{"secondary_y": True}]])
fig_k.add_trace(go.Scatter(x=scan["k"], y=scan["inertia"], name="Inertia (elbow)",
                           line=dict(color="#818CF8")), secondary_y=False)
fig_k.add_trace(go.Scatter(x=scan["k"], y=scan["silhouette"], name="Silhouette",
                           line=dict(color="#F472B6")), secondary_y=True)
fig_k.add_vline(x=best_k, line_dash="dash", line_color="#A855F7")
fig_k.update_layout(template="dataverse", title=f"Choosing k (suggested: {best_k})",
                    height=340, margin=dict(t=50, b=10))
fig_k.update_xaxes(title="Number of clusters (k)", dtick=1)
fig_k.update_yaxes(title="Inertia", secondary_y=False)
fig_k.update_yaxes(title="Silhouette", secondary_y=True)
st.plotly_chart(fig_k, use_container_width=True)

c1, c2 = st.columns(2)
k = c1.slider("Number of clusters", 2, int(scan["k"].max()), best_k)
algorithm = c2.selectbox("Algorithm", ALGORITHMS)

# Step 2: compare algorithms
st.subheader("Algorithm comparison")
st.dataframe(compare_algorithms(X, k).style.format(
    {"Silhouette": "{:.3f}", "Davies-Bouldin": "{:.3f}", "Calinski-Harabasz": "{:,.1f}"}),
    use_container_width=True)

labels = fit(X, k, algorithm)
q = quality(X, labels)
m1, m2, m3 = st.columns(3)
m1.metric("Silhouette", f"{q['Silhouette']:.3f}")
m2.metric("Davies-Bouldin", f"{q['Davies-Bouldin']:.3f}")
m3.metric("Calinski-Harabasz", f"{q['Calinski-Harabasz']:,.1f}")
if q["Silhouette"] < 0.25:
    st.warning("Silhouette below 0.25: the groups overlap a lot, so treat them as rough segments.")

# Step 3: visualise
pts, ratio = pca_2d(X)
pts["cluster"] = labels.astype(str)
for c in cols[:4]:
    pts[c] = data[c].values
left, right = st.columns([3, 2])
with left:
    fig = px.scatter(pts, x="PC1", y="PC2", color="cluster", hover_data=cols[:4],
                     template="dataverse", category_orders={"cluster": [str(i) for i in range(k)]},
                     title=f"Clusters on 2 PCA components ({sum(ratio):.0%} of variance shown)")
    fig.update_layout(height=450, margin=dict(t=50, b=10))
    st.plotly_chart(fig, use_container_width=True)
sizes, means, z = profile(data, labels)
with right:
    fig_z = px.imshow(z.round(2), text_auto=True, color_continuous_scale="RdBu_r", zmin=-2, zmax=2,
                      aspect="auto", template="dataverse",
                      labels=dict(x="Column", y="Cluster", color="SD vs average"),
                      title="Cluster profile (SD above/below average)")
    fig_z.update_layout(height=450, margin=dict(t=50, b=10))
    st.plotly_chart(fig_z, use_container_width=True)

# Step 4: interpret
st.subheader("What each cluster looks like")
for line in describe(z, sizes):
    st.markdown("- " + line)
with st.expander("Cluster averages (original units)"):
    st.dataframe(means.style.format("{:,.2f}"), use_container_width=True)

out = df.loc[data.index].copy()
out["cluster"] = labels
b1, b2 = st.columns(2)
b1.download_button("Download data with cluster labels (CSV)", out.to_csv(index=False).encode(),
                   "clustered_data.csv", "text/csv")
if b2.button("Add 'cluster' column to the active dataset"):
    full = df.copy()
    full["cluster"] = None
    full.loc[data.index, "cluster"] = [f"Cluster {i}" for i in labels]
    _, name, is_sample = get_active()
    set_active(full, name, is_sample)
    st.success("Added. Other pages (Visualization Studio, Insights...) can now group by 'cluster'.")
