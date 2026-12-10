"""Loading, profiling and cleaning helpers."""
import io
import re
import warnings

import pandas as pd

SUPPORTED_TYPES = ["csv", "tsv", "txt", "xlsx", "xlsm", "xls", "json"]
ENCODINGS = ["utf-8", "utf-8-sig", "cp1252", "latin-1"]


def excel_sheets(uploaded):
    """Sheet names of an uploaded Excel file (empty list for other file types)."""
    if not uploaded.name.lower().endswith((".xlsx", ".xlsm", ".xls")):
        return []
    uploaded.seek(0)
    sheets = pd.ExcelFile(uploaded).sheet_names
    uploaded.seek(0)
    return sheets


def _read_text_table(raw):
    """Read CSV/TSV bytes, trying common encodings and detecting the separator (, ; tab |)."""
    last_error = None
    for enc in ENCODINGS:
        try:
            text = raw.decode(enc)
        except UnicodeDecodeError as e:
            last_error = e
            continue
        first = text[:5000].splitlines()[0] if text.strip() else ""
        sep = max([",", ";", "\t", "|"], key=first.count) if first else ","
        try:
            return pd.read_csv(io.StringIO(text), sep=sep, low_memory=False)
        except Exception as e:
            last_error = e
    raise ValueError(f"Could not read the text file: {last_error}")


def load_file(uploaded, sheet=None):
    """Read an uploaded CSV, TSV, Excel or JSON file into a tidy DataFrame."""
    name = uploaded.name.lower()
    uploaded.seek(0)
    if name.endswith((".csv", ".tsv", ".txt")):
        df = _read_text_table(uploaded.read())
    elif name.endswith((".xlsx", ".xlsm")):
        df = pd.read_excel(uploaded, sheet_name=sheet or 0)
    elif name.endswith(".xls"):
        try:
            df = pd.read_excel(uploaded, sheet_name=sheet or 0)
        except ImportError:
            raise ValueError("Old .xls files need an extra library. In Excel, use "
                             "File > Save As > .xlsx and upload that instead.")
    elif name.endswith(".json"):
        try:
            df = pd.read_json(uploaded)
        except ValueError:
            uploaded.seek(0)
            df = pd.read_json(uploaded, lines=True)
    else:
        raise ValueError("Unsupported file type. Please upload CSV, TSV, Excel or JSON.")
    df = tidy(df)
    if df.empty:
        raise ValueError("The file has no rows of data.")
    return try_parse_dates(df)


def tidy(df):
    """Fix the usual problems in downloaded files: blank headers, empty rows/columns,
    leftover index columns, and numbers stored as text like '1,234' or '$5.00'."""
    out = df.copy()
    out.columns = [str(c).strip() or f"column_{i + 1}" for i, c in enumerate(out.columns)]
    if out.columns.duplicated().any():
        seen = {}
        cols = []
        for c in out.columns:
            seen[c] = seen.get(c, 0) + 1
            cols.append(c if seen[c] == 1 else f"{c}_{seen[c]}")
        out.columns = cols
    out = out.dropna(how="all").dropna(axis=1, how="all")
    for c in [c for c in out.columns if c.lower().startswith("unnamed")]:
        if pd.api.types.is_numeric_dtype(out[c]) and out[c].is_monotonic_increasing and out[c].is_unique:
            out = out.drop(columns=c)
    for c in out.columns:
        if _is_text(out[c]):
            out[c] = _maybe_numeric(out[c])
    return out.reset_index(drop=True)


def _is_text(s):
    return pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s)


def _maybe_numeric(s):
    """Turn text like '1,234', '$5', '12%' or ' 7 ' into numbers when nearly all values convert."""
    values = s.dropna().astype(str).str.strip()
    if values.empty:
        return s
    cleaned = values.str.replace(r"[,\s$€£₹%]", "", regex=True)
    nums = pd.to_numeric(cleaned, errors="coerce")
    if nums.notna().mean() >= 0.95:
        full = pd.to_numeric(s.astype(str).str.strip().str.replace(r"[,\s$€£₹%]", "", regex=True),
                             errors="coerce")
        return full.where(s.notna())
    return s


_DATE_HINT = re.compile(r"\d{1,4}[-/.]\d{1,2}(?:[-/.]\d{1,4})?|[A-Za-z]{3,9}\s+\d{1,2}|\d{1,2}\s+[A-Za-z]{3,9}")


def try_parse_dates(df):
    """Convert text columns that hold dates into real datetimes.

    A column is converted when its name suggests a date (date, month, time, day...)
    or when at least 90% of a sample of its values look like and parse as dates."""
    out = df.copy()
    for col in out.columns:
        if not _is_text(out[col]):
            continue
        values = out[col].dropna().astype(str)
        if values.empty:
            continue
        sample = values.sample(min(len(values), 300), random_state=0)
        named = any(k in col.lower() for k in ["date", "month", "time", "day", "period", "timestamp"])
        looks = sample.str.contains(_DATE_HINT).mean() >= 0.9
        if not (named or looks):
            continue
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            parsed = pd.to_datetime(out[col], errors="coerce", format="mixed")
        if parsed.notna().sum() >= 0.9 * len(values):
            out[col] = parsed
    return out


def column_types(df):
    """Return (numeric, categorical, datetime) column name lists."""
    numeric = df.select_dtypes(include="number").columns.tolist()
    datetime = df.select_dtypes(include=["datetime", "datetimetz"]).columns.tolist()
    categorical = [c for c in df.columns if c not in numeric and c not in datetime]
    return numeric, categorical, datetime


def profile(df):
    """Quick summary used by several pages."""
    missing = df.isna().sum()
    return {
        "rows": len(df),
        "cols": df.shape[1],
        "missing_total": int(missing.sum()),
        "missing_by_col": missing[missing > 0],
        "duplicates": int(df.duplicated().sum()),
    }


def clean(df, drop_dupes=True, fill_numeric="median", drop_missing_rows=False):
    """Remove duplicates and handle missing values. Returns a new DataFrame."""
    out = df.copy()
    if drop_dupes:
        out = out.drop_duplicates()
    if drop_missing_rows:
        out = out.dropna()
    else:
        for col in out.columns:
            if out[col].isna().any():
                if pd.api.types.is_numeric_dtype(out[col]):
                    value = out[col].median() if fill_numeric == "median" else out[col].mean()
                    out[col] = out[col].fillna(value)
                else:
                    mode = out[col].mode()
                    out[col] = out[col].fillna(mode.iloc[0] if len(mode) else "Unknown")
    return out.reset_index(drop=True)
