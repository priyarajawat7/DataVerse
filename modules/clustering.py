"""Clustering / segmentation: choose k, fit models, score them, and describe each cluster."""
import numpy as np
import pandas as pd

ALGORITHMS = ["K-Means", "Agglomerative (Ward)", "Gaussian Mixture"]


def prepare(df, cols):
    """Keep rows with no missing values in `cols` and standardise them (mean 0, std 1)."""
    from sklearn.preprocessing import StandardScaler
    data = df[cols].apply(pd.to_numeric, errors="coerce").dropna()
    X = StandardScaler().fit_transform(data) if len(data) else np.empty((0, len(cols)))
    return data, X


def _silhouette(X, labels):
    from sklearn.metrics import silhouette_score
    if len(set(labels)) < 2:
        return np.nan
    size = min(len(X), 3000)
    return silhouette_score(X, labels, sample_size=size, random_state=42)


def k_scan(X, k_max=10):
    """Inertia (for the elbow chart) and silhouette score for k = 2..k_max using K-Means."""
    from sklearn.cluster import KMeans
    rows = []
    for k in range(2, min(k_max, len(X) - 1) + 1):
        km = KMeans(n_clusters=k, n_init=10, random_state=42).fit(X)
        rows.append({"k": k, "inertia": km.inertia_, "silhouette": _silhouette(X, km.labels_)})
    return pd.DataFrame(rows)


def suggest_k(scan):
    """The k with the highest silhouette score."""
    if scan.empty:
        return 2
    return int(scan.loc[scan["silhouette"].idxmax(), "k"])


def fit(X, k, algorithm="K-Means"):
    """Return cluster labels (0..k-1)."""
    if algorithm == "K-Means":
        from sklearn.cluster import KMeans
        return KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(X)
    if algorithm == "Agglomerative (Ward)":
        from sklearn.cluster import AgglomerativeClustering
        return AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X)
    if algorithm == "Gaussian Mixture":
        from sklearn.mixture import GaussianMixture
        return GaussianMixture(n_components=k, random_state=42).fit(X).predict(X)
    raise ValueError(f"Unknown algorithm: {algorithm}")


def quality(X, labels):
    """Silhouette (higher is better), Davies-Bouldin (lower is better), Calinski-Harabasz (higher is better)."""
    from sklearn.metrics import calinski_harabasz_score, davies_bouldin_score
    if len(set(labels)) < 2:
        return {"Silhouette": np.nan, "Davies-Bouldin": np.nan, "Calinski-Harabasz": np.nan}
    return {"Silhouette": _silhouette(X, labels),
            "Davies-Bouldin": davies_bouldin_score(X, labels),
            "Calinski-Harabasz": calinski_harabasz_score(X, labels)}


def compare_algorithms(X, k):
    """Quality scores of every algorithm at the same k."""
    rows = [{"Algorithm": a, **quality(X, fit(X, k, a))} for a in ALGORITHMS]
    return pd.DataFrame(rows).sort_values("Silhouette", ascending=False).reset_index(drop=True)


def pca_2d(X):
    """Project to two principal components. Returns (DataFrame with PC1/PC2, explained variance ratios)."""
    from sklearn.decomposition import PCA
    n_comp = min(2, X.shape[1])
    pca = PCA(n_components=n_comp, random_state=42).fit(X)
    pts = pca.transform(X)
    if n_comp == 1:
        pts = np.column_stack([pts, np.zeros(len(pts))])
    ratios = list(pca.explained_variance_ratio_) + [0.0] * (2 - n_comp)
    return pd.DataFrame(pts, columns=["PC1", "PC2"]), ratios


def profile(data, labels):
    """Per-cluster size, means, and z-scores of the means against the whole dataset."""
    d = data.copy()
    d["cluster"] = labels
    means = d.groupby("cluster").mean()
    std = data.std(ddof=0).replace(0, 1)
    z = (means - data.mean()) / std
    sizes = d["cluster"].value_counts().sort_index()
    return sizes, means, z


def describe(z, sizes, threshold=0.5):
    """One plain-English line per cluster from its strongest z-scores."""
    total = sizes.sum()
    lines = []
    for c in z.index:
        row = z.loc[c].sort_values(key=np.abs, ascending=False)
        traits = [f"{'high' if v > 0 else 'low'} {col} ({v:+.1f} SD)"
                  for col, v in row.items() if abs(v) >= threshold][:3]
        text = ", ".join(traits) if traits else "close to average on every chosen column"
        lines.append(f"**Cluster {c}** - {sizes[c]:,} rows ({sizes[c] / total:.0%}): {text}.")
    return lines
