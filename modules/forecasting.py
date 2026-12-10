"""Time-series forecasting: build a regular series, compare models with backtesting, forecast ahead.

Every model is a function f(train, h, m) -> array of h predictions, where m is the season length.
Only numpy, pandas and scikit-learn are used.
"""
import numpy as np
import pandas as pd

# Resampling rule -> (label, season length)
FREQUENCIES = {
    "D": ("Daily", 7),
    "W": ("Weekly", 52),
    "ME": ("Monthly", 12),
    "QE": ("Quarterly", 4),
    "YE": ("Yearly", 1),
}


def to_datetime(s):
    """Turn a date-like column (datetime, text, or a year number like 2021) into datetimes."""
    if pd.api.types.is_datetime64_any_dtype(s):
        return s
    if pd.api.types.is_numeric_dtype(s):
        return pd.to_datetime(s.astype("Int64").astype(str), format="%Y", errors="coerce")
    return pd.to_datetime(s, errors="coerce")


def date_candidates(df):
    """Columns that can act as a time axis: datetimes, plus whole-number columns that look like years."""
    out = df.select_dtypes(include=["datetime", "datetimetz"]).columns.tolist()
    for col in df.select_dtypes(include="number").columns:
        s = df[col].dropna()
        if len(s) and (s % 1 == 0).all() and s.between(1800, 2200).all() and s.nunique() >= 3:
            out.append(col)
    return out


def suggest_frequency(dates):
    """Guess a resampling rule from the typical gap between distinct dates."""
    d = pd.Series(pd.to_datetime(dates).dropna().unique()).sort_values()
    if len(d) < 2:
        return "ME"
    gap = d.diff().dt.days.median()
    if gap <= 1.5:
        return "D"
    if gap <= 8:
        return "W"
    if gap <= 32:
        return "ME"
    if gap <= 95:
        return "QE"
    return "YE"


def build_series(df, date_col, value_col, freq="ME", agg="sum"):
    """Aggregate a column into one value per period. Empty periods are filled by interpolation."""
    data = pd.DataFrame({"t": to_datetime(df[date_col]), "y": pd.to_numeric(df[value_col], errors="coerce")})
    data = data.dropna()
    if data.empty:
        return pd.Series(dtype=float)
    grouped = data.set_index("t")["y"].resample(freq)
    s = grouped.sum(min_count=1) if agg == "sum" else grouped.mean()
    return s.interpolate(limit_direction="both").astype(float)


# ---------- models ----------

def naive(train, h, m):
    """Every future value equals the last observed value."""
    return np.repeat(train[-1], h)


def seasonal_naive(train, h, m):
    """Every future value equals the value one season earlier."""
    if m <= 1 or len(train) < m:
        return naive(train, h, m)
    return np.array([train[-m + (i % m)] for i in range(h)])


def drift(train, h, m):
    """Straight line from the first to the last observation, extended forward."""
    if len(train) < 2:
        return naive(train, h, m)
    slope = (train[-1] - train[0]) / (len(train) - 1)
    return train[-1] + slope * np.arange(1, h + 1)


def _trend_season_features(t, m):
    cols = [t]
    if m > 1:
        for k in range(1, min(3, m // 2) + 1):
            cols += [np.sin(2 * np.pi * k * t / m), np.cos(2 * np.pi * k * t / m)]
    return np.column_stack(cols)


def linear_seasonal(train, h, m):
    """Ridge regression on a time index plus Fourier (sine/cosine) seasonal terms."""
    from sklearn.linear_model import Ridge
    n = len(train)
    t = np.arange(n + h, dtype=float)
    X = _trend_season_features(t, m if n >= 2 * m else 1)
    model = Ridge(alpha=1.0).fit(X[:n], train)
    return model.predict(X[n:])


def _holt_winters_run(y, m, a, b, g, h):
    """Additive Holt-Winters. Returns (sum of squared one-step errors, h-step forecast)."""
    n = len(y)
    seasonal = m > 1 and n >= 2 * m
    if seasonal:
        level = y[:m].mean()
        trend = (y[m:2 * m].mean() - y[:m].mean()) / m
        season = list(y[:m] - level)
        start = m
    else:
        level, trend, season, start = y[0], y[1] - y[0], None, 1
    sse = 0.0
    for t in range(start, n):
        s = season[t - m] if seasonal else 0.0
        sse += (y[t] - (level + trend + s)) ** 2
        new_level = a * (y[t] - s) + (1 - a) * (level + trend)
        trend = b * (new_level - level) + (1 - b) * trend
        if seasonal:
            season.append(g * (y[t] - new_level) + (1 - g) * s)
        level = new_level
    steps = np.arange(1, h + 1)
    fc = level + steps * trend
    if seasonal:
        fc = fc + np.array([season[n - m + (i % m)] for i in range(h)])
    return sse, fc


def holt_winters(train, h, m):
    """Exponential smoothing (level + trend + season). Smoothing weights are picked by grid search."""
    if len(train) < 3:
        return naive(train, h, m)
    seasonal = m > 1 and len(train) >= 2 * m
    best = None
    for a in (0.1, 0.3, 0.5, 0.7, 0.9):
        for b in (0.01, 0.1, 0.3):
            for g in ((0.05, 0.2, 0.5) if seasonal else (0.0,)):
                sse, fc = _holt_winters_run(train, m, a, b, g, h)
                if best is None or sse < best[0]:
                    best = (sse, fc)
    return best[1]


def random_forest_lags(train, h, m):
    """Random forest that predicts the next change from recent changes, applied step by step."""
    from sklearn.ensemble import RandomForestRegressor
    diffs = np.diff(train)
    p = min(max(m, 3), len(diffs) // 3)
    if p < 1 or len(diffs) - p < 8:
        return drift(train, h, m)
    X = np.array([diffs[i - p:i] for i in range(p, len(diffs))])
    model = RandomForestRegressor(n_estimators=200, random_state=42).fit(X, diffs[p:])
    history, level, out = list(diffs), train[-1], []
    for _ in range(h):
        step = model.predict(np.array(history[-p:]).reshape(1, -1))[0]
        history.append(step)
        level += step
        out.append(level)
    return np.array(out)


MODELS = {
    "Naive": naive,
    "Seasonal Naive": seasonal_naive,
    "Drift": drift,
    "Linear Trend + Seasonality": linear_seasonal,
    "Holt-Winters": holt_winters,
    "Random Forest (lags)": random_forest_lags,
}


# ---------- evaluation ----------

def metrics(actual, pred):
    actual, pred = np.asarray(actual, float), np.asarray(pred, float)
    err = actual - pred
    nonzero = actual != 0
    mape = np.mean(np.abs(err[nonzero] / actual[nonzero])) * 100 if nonzero.any() else np.nan
    return {"MAE": np.mean(np.abs(err)), "RMSE": np.sqrt(np.mean(err ** 2)), "MAPE %": mape}


def backtest(series, test_size, m, folds=1):
    """Rolling-origin evaluation: train on the past, predict the next `test_size` periods, repeat.

    Returns (leaderboard DataFrame sorted by RMSE, predictions of each model on the latest fold).
    """
    y = np.asarray(series, float)
    n = len(y)
    rows, last_preds = [], {}
    for name, fn in MODELS.items():
        fold_scores = []
        for k in range(folds):
            cut = n - test_size * (folds - k)
            if cut < 4:
                continue
            train, test = y[:cut], y[cut:cut + test_size]
            try:
                pred = fn(train, len(test), m)
            except Exception:
                continue
            fold_scores.append(metrics(test, pred))
            if k == folds - 1:
                last_preds[name] = pred
        if fold_scores:
            avg = pd.DataFrame(fold_scores).mean().to_dict()
            rows.append({"Model": name, **avg, "Folds": len(fold_scores)})
    board = pd.DataFrame(rows)
    if not board.empty:
        board = board.sort_values("RMSE").reset_index(drop=True)
    return board, last_preds


def forecast(series, model_name, horizon, m, rmse, test_size, z=1.96):
    """Fit the chosen model on the full series and forecast `horizon` periods.

    The band is approximate: holdout RMSE scaled by sqrt(steps ahead / average holdout step).
    """
    y = np.asarray(series, float)
    point = MODELS[model_name](y, horizon, m)
    steps = np.arange(1, horizon + 1)
    width = z * rmse * np.sqrt(steps / ((test_size + 1) / 2))
    index = pd.date_range(series.index[-1], periods=horizon + 1, freq=series.index.freq)[1:]
    return pd.DataFrame({"forecast": point, "lower": point - width, "upper": point + width}, index=index)
