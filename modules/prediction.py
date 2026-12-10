"""Prediction Lab: train and compare several scikit-learn models on any target column."""
import numpy as np
import pandas as pd

MAX_TRAIN_ROWS = 20_000


def detect_task(y):
    """'regression' for a numeric column with many distinct values, otherwise 'classification'."""
    y = y.dropna()
    if pd.api.types.is_numeric_dtype(y) and y.nunique() > min(15, max(2, len(y) // 10)):
        return "regression"
    return "classification"


def feature_candidates(df, target):
    """Numeric columns and low-cardinality text columns, excluding the target and ID-like columns."""
    out = []
    for c in df.columns:
        if c == target:
            continue
        s = df[c]
        low = c.lower()
        if low == "id" or low.endswith(("_id", " id")):
            continue
        if pd.api.types.is_numeric_dtype(s):
            if s.nunique() > 1 and not (s.is_unique and s.is_monotonic_increasing):
                out.append(c)
        elif not pd.api.types.is_datetime64_any_dtype(s) and 2 <= s.nunique() <= 50:
            out.append(c)
    return out


def _models(task):
    from sklearn.ensemble import (HistGradientBoostingClassifier, HistGradientBoostingRegressor,
                                  RandomForestClassifier, RandomForestRegressor)
    from sklearn.linear_model import LogisticRegression, Ridge
    from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
    from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
    if task == "regression":
        return {
            "Linear Regression (Ridge)": Ridge(alpha=1.0),
            "Decision Tree": DecisionTreeRegressor(max_depth=8, random_state=42),
            "Random Forest": RandomForestRegressor(n_estimators=150, random_state=42, n_jobs=-1),
            "Gradient Boosting": HistGradientBoostingRegressor(random_state=42),
            "K-Nearest Neighbours": KNeighborsRegressor(n_neighbors=7),
        }
    return {
        "Logistic Regression": LogisticRegression(max_iter=2000),
        "Decision Tree": DecisionTreeClassifier(max_depth=8, random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=150, random_state=42, n_jobs=-1),
        "Gradient Boosting": HistGradientBoostingClassifier(random_state=42),
        "K-Nearest Neighbours": KNeighborsClassifier(n_neighbors=7),
    }


def _pipeline(model, X):
    """Impute + scale numbers, impute + one-hot encode categories, then the model."""
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    num = [c for c in X.columns if pd.api.types.is_numeric_dtype(X[c])]
    cat = [c for c in X.columns if c not in num]
    pre = ColumnTransformer([
        ("num", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), num),
        ("cat", Pipeline([("impute", SimpleImputer(strategy="most_frequent")),
                          ("onehot", OneHotEncoder(handle_unknown="ignore"))]), cat),
    ])
    return Pipeline([("prep", pre), ("model", model)])


def prepare(df, target, features):
    """Rows with a known target, sampled to MAX_TRAIN_ROWS. Categorical inputs become plain strings."""
    data = df[features + [target]].dropna(subset=[target])
    if len(data) > MAX_TRAIN_ROWS:
        data = data.sample(MAX_TRAIN_ROWS, random_state=42)
    X = data[features].copy()
    for c in X.columns:
        if not pd.api.types.is_numeric_dtype(X[c]):
            X[c] = X[c].map(lambda v: np.nan if pd.isna(v) else str(v)).astype(object)
    y = data[target]
    return X, y


def train_and_compare(df, target, features, task, cv_folds=3):
    """Hold out 20% for testing, cross-validate every model on the rest, refit, score on the test set.

    Returns dict: leaderboard (DataFrame), pipelines (name -> fitted), X_test, y_test, classes, task.
    """
    from sklearn.model_selection import KFold, StratifiedKFold, cross_val_score, train_test_split
    X, y = prepare(df, target, features)
    if task == "classification":
        y = y.astype(str)
    stratify = y if task == "classification" and y.value_counts().min() >= 2 else None
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=stratify)

    if task == "classification":
        min_class = y_tr.value_counts().min()
        splitter = (StratifiedKFold(n_splits=min(cv_folds, min_class), shuffle=True, random_state=42)
                    if min_class >= 2 else KFold(n_splits=cv_folds, shuffle=True, random_state=42))
        scoring = "f1_macro"
    else:
        splitter = KFold(n_splits=cv_folds, shuffle=True, random_state=42)
        scoring = "r2"

    rows, fitted = [], {}
    for name, model in _models(task).items():
        pipe = _pipeline(model, X_tr)
        try:
            cv = cross_val_score(pipe, X_tr, y_tr, cv=splitter, scoring=scoring)
            pipe.fit(X_tr, y_tr)
        except Exception:
            continue
        pred = pipe.predict(X_te)
        fitted[name] = pipe
        rows.append({"Model": name, f"CV {scoring}": cv.mean(), "CV spread (±)": cv.std(),
                     **test_metrics(y_te, pred, task)})
    board = pd.DataFrame(rows)
    sort_col = "Test R²" if task == "regression" else "Test F1 (macro)"
    if not board.empty:
        board = board.sort_values(sort_col, ascending=False).reset_index(drop=True)
    classes = sorted(y.unique().tolist()) if task == "classification" else None
    return {"leaderboard": board, "pipelines": fitted, "X_test": X_te, "y_test": y_te,
            "classes": classes, "task": task, "n_train": len(X_tr), "n_test": len(X_te)}


def test_metrics(y_true, y_pred, task):
    from sklearn.metrics import (accuracy_score, f1_score, mean_absolute_error, mean_squared_error,
                                 r2_score)
    if task == "regression":
        return {"Test R²": r2_score(y_true, y_pred), "Test MAE": mean_absolute_error(y_true, y_pred),
                "Test RMSE": float(np.sqrt(mean_squared_error(y_true, y_pred)))}
    return {"Test accuracy": accuracy_score(y_true, y_pred),
            "Test F1 (macro)": f1_score(y_true, y_pred, average="macro")}


def feature_importance(pipe, X_test, y_test, task, repeats=5):
    """Permutation importance: how much the test score drops when one column is shuffled."""
    from sklearn.inspection import permutation_importance
    scoring = "r2" if task == "regression" else "f1_macro"
    sample = X_test if len(X_test) <= 2000 else X_test.sample(2000, random_state=42)
    yt = y_test.loc[sample.index]
    res = permutation_importance(pipe, sample, yt, n_repeats=repeats, random_state=42, scoring=scoring)
    return (pd.DataFrame({"feature": sample.columns, "importance": res.importances_mean,
                          "spread": res.importances_std})
            .sort_values("importance", ascending=False).reset_index(drop=True))


def baseline(y_test, y_train_like, task):
    """Score of a 'dumb' model: always the most common class / always the average."""
    if task == "regression":
        pred = np.full(len(y_test), float(np.mean(y_train_like)))
    else:
        pred = np.full(len(y_test), pd.Series(y_train_like).mode().iloc[0])
    return test_metrics(y_test, pred, task)
