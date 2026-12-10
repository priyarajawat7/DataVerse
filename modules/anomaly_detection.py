"""Outlier detection: IQR, Z-score and Isolation Forest."""
import numpy as np
import pandas as pd


def iqr_outliers(s):
    """True where a value is outside 1.5 x IQR from the quartiles."""
    s = s.dropna()
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    return (s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)


def zscore_outliers(s, threshold=3.0):
    """True where |z-score| is above the threshold."""
    s = s.dropna()
    sd = s.std(ddof=0)
    if sd == 0 or np.isnan(sd):
        return pd.Series(False, index=s.index)
    return ((s - s.mean()) / sd).abs() > threshold


def isolation_forest_outliers(df, cols, contamination=0.02):
    """Multivariate outliers using scikit-learn's IsolationForest."""
    from sklearn.ensemble import IsolationForest
    X = df[cols].dropna()
    if len(X) < 10:
        return pd.Series(False, index=X.index)
    model = IsolationForest(contamination=contamination, random_state=42)
    return pd.Series(model.fit_predict(X) == -1, index=X.index)
