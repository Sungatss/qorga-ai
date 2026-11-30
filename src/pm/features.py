"""Causal feature engineering.

Every feature for (asset, day t) is computed from rows of the same asset with
day <= t. The only fitted component, `NormModel`, is fit on training rows of a
fold and then frozen, so it carries no information from validation/test rows.
Causality is verified in tests/test_features.py with pm.leakage.assert_causal.

Never used as features: fault_7d, asset_id, workshop, row_id, day, date.
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .schema import ASSET_TYPES

FEATURE_SET = "v1"

VIB = {"mean": "vibration_mean_mm_s", "max": "vibration_max_mm_s", "1x": "vibration_1x_mm_s",
       "2x": "vibration_2x_mm_s", "high": "vibration_high_mm_s"}
TEMPS = ["bearing_temp_mean_c", "bearing_temp_max_c", "winding_temp_mean_c", "winding_temp_max_c",
         "coupling_temp_c"]
NORM_TARGETS = TEMPS + ["current_ratio"]           # modelled as f(load, ambient, rpm) per asset type
NORM_INPUTS = ["load_pct", "ambient_temp_c", "rpm_ratio"]

# Signals that get rolling statistics, trends and deviation-from-baseline features.
ROLL_SIGNALS = ["bearing_temp_mean_c_res", "winding_temp_mean_c_res", "coupling_temp_c_res",
                "current_ratio_res", "lv_mean", "lv_1x", "lv_2x", "lv_high", "lv_crest",
                "pressure_bar", "flow_m3_h", "load_pct"]
WINDOWS = (3, 7, 14)
BASELINE_WINDOW, BASELINE_LAG, BASELINE_MIN = 60, 7, 7

FORBIDDEN = {"fault_7d", "asset_id", "workshop", "row_id", "day", "date", "commissioning_date"}
CATEGORICAL = ["asset_type"]


def base_signals(df: pd.DataFrame) -> pd.DataFrame:
    """Row-wise derived signals (no history). Input: prepared frame (pm.data.prepare)."""
    b = df.sort_values(["asset_id", "day"], kind="stable").copy()
    b["rpm_ratio"] = b["rpm"] / b["nominal_rpm"]
    b["current_ratio"] = b["current_a"] / b["nominal_current_a"]
    b["current_per_load"] = b["current_ratio"] / (b["load_pct"].clip(lower=5) / 100)
    for k, c in VIB.items():
        b[f"lv_{k}"] = np.log(b[c] + 0.05)          # log scale: differences = ratios
    b["lv_crest"] = b["lv_max"] - b["lv_mean"]
    for k in ("1x", "2x", "high"):
        b[f"lv_{k}_share"] = b[f"lv_{k}"] - b["lv_mean"]
    for t in ("bearing_temp_mean_c", "winding_temp_mean_c", "coupling_temp_c"):
        b[f"{t}_rise"] = b[t] - b["ambient_temp_c"]
    b["bearing_minus_coupling"] = b["bearing_temp_mean_c"] - b["coupling_temp_c"]
    b["age_days"] = (b["date"] - b["commissioning_date"]).dt.days
    b["asset_type"] = pd.Categorical(b["asset_type"], categories=ASSET_TYPES)
    return b


@dataclass
class NormModel:
    """Per asset type: expected sensor value for given load/ambient/rpm (OLS), and
    type-level medians of rolled signals (fallback reference for cold-start assets)."""
    coef: dict = field(default_factory=dict)          # (type, target) -> [b0, b_load, b_amb, b_rpm]
    type_median: dict = field(default_factory=dict)   # (type, signal) -> float

    @classmethod
    def fit(cls, base_train: pd.DataFrame) -> "NormModel":
        m = cls()
        for t, g in base_train.groupby("asset_type", observed=True):
            for y in NORM_TARGETS:
                d = g[NORM_INPUTS + [y]].dropna()
                if len(d) < 100:
                    continue
                X = np.column_stack([np.ones(len(d)), d[NORM_INPUTS].to_numpy()])
                m.coef[(t, y)] = np.linalg.lstsq(X, d[y].to_numpy(), rcond=None)[0].tolist()
        res = m.add_residuals(base_train)
        for t, g in res.groupby("asset_type", observed=True):
            for s in ROLL_SIGNALS:
                v = g[s].median()
                if pd.notna(v):
                    m.type_median[(t, s)] = float(v)
        return m

    def expected(self, b: pd.DataFrame, target: str) -> np.ndarray:
        """Type norm of `target` at each row's load/ambient/rpm (NaN if inputs or coefficients missing)."""
        X = np.column_stack([np.ones(len(b)), b[NORM_INPUTS].to_numpy(dtype=float)])
        types = b["asset_type"].astype(str).to_numpy()
        pred = np.full(len(b), np.nan)
        for t in ASSET_TYPES:
            if (t, target) in self.coef:
                sel = types == t
                pred[sel] = X[sel] @ np.asarray(self.coef[(t, target)])
        return pred

    def add_residuals(self, b: pd.DataFrame) -> pd.DataFrame:
        b = b.copy()
        for y in NORM_TARGETS:
            b[f"{y}_res"] = b[y].to_numpy(dtype=float) - self.expected(b, y)
        return b


def build_features(df: pd.DataFrame, norm: NormModel) -> pd.DataFrame:
    """Return a frame with `row_id` + feature columns, one row per input row
    (sorted by asset, day). Assumes consecutive days per asset (verified)."""
    b = norm.add_residuals(base_signals(df))
    gaps = b.groupby("asset_id", sort=False)["day"].diff().dropna()
    if (gaps != 1).any():
        raise ValueError("non-consecutive days within an asset")
    key = b["asset_id"]
    g = b.groupby(key, sort=False)
    out = {"row_id": b["row_id"], "asset_type": b["asset_type"]}

    def roll(s, k, stat, minp=1):
        return getattr(s.groupby(key, sort=False).rolling(k, min_periods=minp), stat)().reset_index(level=0, drop=True)

    passthrough = ["load_pct", "rpm_ratio", "ambient_temp_c", "starts", "operating_hours",
                   "days_since_repair", "current_ratio", "current_per_load", "nominal_power_kw",
                   "nominal_current_a", "nominal_rpm", "age_days", "lv_1x_share", "lv_2x_share",
                   "lv_high_share", "bearing_temp_mean_c_rise", "winding_temp_mean_c_rise",
                   "coupling_temp_c_rise", "bearing_minus_coupling"]
    passthrough += [f"{y}_res" for y in NORM_TARGETS]
    passthrough += [f"lv_{k}" for k in VIB] + ["lv_crest", "pressure_bar", "flow_m3_h"]
    for c in dict.fromkeys(passthrough):
        out[c] = b[c]

    out["hist_days"] = g.cumcount() + 1
    out["log_dsr"] = np.log1p(b["days_since_repair"])
    out["starts_7d"] = roll(b["starts"], 7, "sum")
    out["hours_7d"] = roll(b["operating_hours"], 7, "mean")
    types = b["asset_type"].astype(str)

    for s in ROLL_SIGNALS:
        x = b[s]
        means = {k: roll(x, k, "mean") for k in WINDOWS}
        for k in WINDOWS:
            out[f"{s}_mean{k}"] = means[k]
            # trend: mean of last k days minus mean of the k days before
            out[f"{s}_trend{k}"] = means[k] - means[k].groupby(key, sort=False).shift(k)
        for k in (7, 14):
            out[f"{s}_std{k}"] = roll(x, k, "std", minp=2)
        out[f"{s}_min7"] = roll(x, 7, "min")
        out[f"{s}_max7"] = roll(x, 7, "max")
        # own baseline: median/std over days t-66..t-7 (60 days; excludes the recent ramp)
        lagged = x.groupby(key, sort=False).shift(BASELINE_LAG)
        base_med = roll(lagged, BASELINE_WINDOW, "median", minp=BASELINE_MIN)
        base_std = roll(lagged, BASELINE_WINDOW, "std", minp=BASELINE_MIN)
        out[f"{s}_dev_own"] = means[3] - base_med
        out[f"{s}_z_own"] = (means[3] - base_med) / (base_std + 1e-3)
        out[f"{s}_std7_vs_own"] = out[f"{s}_std7"] / (base_std + 1e-3)
        ref = types.map({t: norm.type_median.get((t, s), np.nan) for t in ASSET_TYPES}).astype(float)
        out[f"{s}_dev_type"] = means[3] - ref.to_numpy()

    f = pd.DataFrame(out, index=b.index)
    bad = (FORBIDDEN - {"row_id"}) & set(f.columns)
    if bad:
        raise AssertionError(f"forbidden feature columns: {bad}")
    return f


def feature_columns(f: pd.DataFrame) -> list[str]:
    return [c for c in f.columns if c != "row_id"]


# ---- feature groups (for ablations) ----
_GROUP_SUFFIXES = [
    ("dev_own", ("_dev_own", "_z_own", "_std7_vs_own")),
    ("dev_type", ("_dev_type",)),
    ("trend", ("_trend3", "_trend7", "_trend14")),
    ("rolling", ("_mean3", "_mean7", "_mean14", "_std7", "_std14", "_min7", "_max7")),
]
_MAINT = {"days_since_repair", "log_dsr", "starts", "operating_hours", "starts_7d", "hours_7d"}
_STATIC = {"nominal_power_kw", "nominal_current_a", "nominal_rpm", "age_days", "hist_days", "asset_type"}
_SHAPE = {"lv_1x_share", "lv_2x_share", "lv_high_share", "lv_crest", "bearing_minus_coupling"}


def feature_group(col: str) -> str:
    for g, suffixes in _GROUP_SUFFIXES:
        if col.endswith(suffixes):
            return g
    if col in _MAINT:
        return "maintenance"
    if col in _STATIC:
        return "static"
    if col in _SHAPE:
        return "vib_shape"
    return "current_value"


def select_features(cols: list[str], drop: tuple = ()) -> list[str]:
    """drop: group names (see feature_group), 'sig:<substring>' to drop every feature
    derived from a signal (e.g. 'sig:_res' = all load-norm residuals), or 'col:<name>'."""
    keep = []
    for c in cols:
        if feature_group(c) in drop:
            continue
        if any(d.startswith("sig:") and d[4:] in c for d in drop):
            continue
        if f"col:{c}" in drop:
            continue
        keep.append(c)
    return keep
