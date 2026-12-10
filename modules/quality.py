"""Data health score: one 0-100 number built from four simple checks."""
from modules.preprocessing import column_types
from modules.anomaly_detection import iqr_outliers


def health_score(df):
    """Return (score 0-100, grade, dict of check -> score 0-100, list of plain-English issues)."""
    numeric, categorical, _ = column_types(df)
    cells = max(df.size, 1)
    missing_share = df.isna().sum().sum() / cells
    dup_share = df.duplicated().mean() if len(df) else 0.0

    outlier_shares = []
    for c in numeric:
        s = df[c].dropna()
        if len(s) >= 10:
            outlier_shares.append(iqr_outliers(s).mean())
    outlier_share = sum(outlier_shares) / len(outlier_shares) if outlier_shares else 0.0

    constant = [c for c in df.columns if df[c].nunique(dropna=True) <= 1]
    useful_share = 1 - len(constant) / max(df.shape[1], 1)

    checks = {
        "Completeness": 100 * (1 - missing_share),
        "Uniqueness": 100 * (1 - dup_share),
        "Consistency": 100 * max(0.0, 1 - 4 * outlier_share),
        "Usefulness": 100 * useful_share,
    }
    weights = {"Completeness": 0.4, "Uniqueness": 0.25, "Consistency": 0.2, "Usefulness": 0.15}
    score = round(sum(checks[k] * w for k, w in weights.items()))
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 60 else "D"

    issues = []
    if missing_share:
        worst = df.isna().mean().sort_values(ascending=False)
        issues.append(f"{missing_share:.1%} of cells are empty. Most missing: **{worst.index[0]}** "
                      f"({worst.iloc[0]:.0%} empty).")
    if dup_share:
        issues.append(f"{int(df.duplicated().sum()):,} duplicate rows ({dup_share:.1%}).")
    if outlier_share >= 0.02:
        issues.append(f"About {outlier_share:.1%} of numeric values are unusually far from the rest (IQR rule).")
    if constant:
        issues.append(f"{len(constant)} column(s) hold a single value and add no information: "
                      + ", ".join(f"**{c}**" for c in constant[:5]) + ".")
    if not issues:
        issues.append("No problems found: no gaps, no duplicates, few outliers.")
    return score, grade, {k: round(v) for k, v in checks.items()}, issues
