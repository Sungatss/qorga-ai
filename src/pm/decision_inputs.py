"""Small input contract shared by read-only engineering decision helpers."""
from numbers import Integral

import numpy as np
import pandas as pd


def day(value) -> pd.Timestamp:
    try:
        result = pd.Timestamp(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("date must be a calendar date") from exc
    if pd.isna(result) or result.tzinfo is not None or result != result.normalize():
        raise ValueError("date must be a timezone-free calendar date")
    return result


def count(value, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return int(value)


def require(frame, columns):
    missing = set(columns) - set(frame.columns)
    if missing:
        raise ValueError(f"missing columns: {sorted(missing)}")


def dated(frame):
    require(frame, ["date"])
    result = frame.copy()
    result["date"] = pd.to_datetime(result.date, errors="raise")
    if (result.date.isna().any() or result.date.dt.tz is not None
            or not result.date.eq(result.date.dt.normalize()).all()):
        raise ValueError("dates must be timezone-free calendar dates")
    return result


def identifiers(frame, column):
    if not frame[column].map(lambda x: isinstance(x, str) and bool(x.strip())).all():
        raise ValueError(f"{column} must contain nonempty strings")


def score_day(scored: pd.DataFrame, as_of) -> pd.DataFrame:
    """Validate only the requested snapshot; never use stored rank or outcomes."""
    require(scored, ["row_id", "asset_id", "date", "risk_7d"])
    date = day(as_of)
    d = dated(scored)
    d = d[d.date == date].copy()
    if d.empty:
        raise ValueError("no predictions for selected date")
    for col in ("row_id", "asset_id"):
        identifiers(d, col)
        if d[col].duplicated().any():
            raise ValueError(f"duplicate {col} on selected date")
    if not pd.api.types.is_numeric_dtype(d.risk_7d) or pd.api.types.is_bool_dtype(d.risk_7d):
        raise ValueError("risk_7d must be numeric")
    if d.risk_7d.isna().any() or not np.isfinite(d.risk_7d).all() or not d.risk_7d.between(0, 1).all():
        raise ValueError("risk_7d must be finite and in [0, 1]")
    if "hist_days" in d:
        v = d.hist_days
        if (not pd.api.types.is_numeric_dtype(v) or pd.api.types.is_bool_dtype(v)
                or v.isna().any() or not np.isfinite(v).all() or (v < 1).any() or (v % 1 != 0).any()):
            raise ValueError("hist_days must contain positive integers")
    return d.sort_values(["risk_7d", "asset_id", "row_id"], ascending=[False, True, True])


def number(value):
    """Strict JSON missing-value representation; no NaN or infinity escapes."""
    if pd.isna(value):
        return None
    if not np.isfinite(value):
        raise ValueError("nonfinite measurement")
    return float(value)
