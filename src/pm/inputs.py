"""Input contract for the organizer CSVs (raw frames, before pm.data.prepare).

Malformed input is rejected with an InputError that names the column and example rows.
Nothing is repaired or imputed here: a reading that is impossible (negative vibration,
>24 operating hours, inf, text in a numeric column) is never replaced by a plausible value.

Valid edge cases pass unchanged and are handled by the model:
missing readings (NaN; LightGBM/CatBoost use missing-value branches, ExtraTrees/MLP impute
with medians learned on training rows), assets without training history (new Workshop_5
assets), short histories, and unusual but physically possible values (e.g. -35 °C ambient,
vibration far above the training range, idle days with zero load).

The real train/test/assets files satisfy every rule (tests/test_inputs.py)."""
import pandas as pd

from .schema import ASSET_COLS, ASSET_TYPES, CODES, ID_COLS, OPERATING_COLS, SENSOR_COLS, TARGET

INPUT_COLS = ID_COLS + SENSOR_COLS + OPERATING_COLS
ASSET_REQUIRED = ["asset_id", "asset_type"] + ASSET_COLS
NUMERIC_COLS = SENSOR_COLS + OPERATING_COLS
NUMERIC_ASSET_COLS = ["nominal_power_kw", "nominal_current_a", "nominal_rpm"]
# Physical quantities that cannot be negative. Temperatures are deliberately unbounded.
NON_NEGATIVE = ["vibration_mean_mm_s", "vibration_max_mm_s", "vibration_1x_mm_s", "vibration_2x_mm_s",
                "vibration_high_mm_s", "current_a", "load_pct", "rpm", "pressure_bar", "flow_m3_h",
                "starts", "operating_hours", "days_since_repair"]
MAX_DAILY_HOURS = 24.0
DATE_FORMAT = "%Y-%m-%d"


class InputError(ValueError):
    """The organizer input violates the data contract; fix the file, do not work around it."""


def _fail(name: str, msg: str, rows: pd.DataFrame | None = None):
    ex = ""
    if rows is not None and len(rows):
        cols = [c for c in ("row_id", "asset_id", "date") if c in rows.columns]
        ex = f" ({len(rows)} rows, e.g. {rows[cols].head(3).to_dict('records')})"
    raise InputError(f"{name}: {msg}{ex}")


def _dates(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, format=DATE_FORMAT, errors="coerce")


def check_assets(assets: pd.DataFrame) -> None:
    missing = [c for c in ASSET_REQUIRED if c not in assets.columns]
    if missing:
        _fail("assets", f"missing required columns {missing}")
    if assets["asset_id"].isna().any() or assets["asset_id"].duplicated().any():
        _fail("assets", "asset_id must be present and unique",
              assets[assets["asset_id"].isna() | assets["asset_id"].duplicated(keep=False)])
    bad = assets[~assets["asset_type"].isin(ASSET_TYPES)]
    if len(bad):
        _fail("assets", f"unknown asset_type {sorted(bad['asset_type'].astype(str).unique())}; "
                        f"the model knows only {ASSET_TYPES}", bad)
    for c in NUMERIC_ASSET_COLS:
        v = pd.to_numeric(assets[c], errors="coerce")
        bad = assets[~(v > 0) | v.isin([float("inf")])]
        if len(bad):
            _fail("assets", f"{c} must be a finite number > 0", bad)
    bad = assets[_dates(assets["commissioning_date"]).isna()]
    if len(bad):
        _fail("assets", f"commissioning_date must be {DATE_FORMAT}", bad)


def check_rows(df: pd.DataFrame, name: str, assets: pd.DataFrame, labelled: bool) -> None:
    need = INPUT_COLS + ([TARGET] if labelled else [])
    missing = [c for c in need if c not in df.columns]
    if missing:
        _fail(name, f"missing required columns {missing}")
    for c in ID_COLS:
        if df[c].isna().any():
            _fail(name, f"empty {c}", df[df[c].isna()])
    if df["row_id"].duplicated().any():
        _fail(name, "duplicate row_id", df[df["row_id"].duplicated(keep=False)])
    d = _dates(df["date"])
    if d.isna().any():
        _fail(name, f"date must be {DATE_FORMAT}", df[d.isna()])
    key = pd.DataFrame({"asset_id": df["asset_id"], "d": d})
    if key.duplicated().any():
        _fail(name, "more than one row for the same asset_id and date", df[key.duplicated(keep=False).to_numpy()])
    unknown = df[~df["asset_id"].isin(assets["asset_id"])]
    if len(unknown):
        _fail(name, "asset_id not listed in assets.csv", unknown)
    atype = df["asset_id"].map(assets.set_index("asset_id")["asset_type"])
    bad = df[df["asset_type"] != atype]
    if len(bad):
        _fail(name, "asset_type differs from assets.csv for the same asset_id", bad)
    for c in NUMERIC_COLS:
        if not pd.api.types.is_numeric_dtype(df[c]):
            v = pd.to_numeric(df[c], errors="coerce")
            _fail(name, f"non-numeric values in {c}", df[v.isna() & df[c].notna()])
        v = df[c].astype(float)
        if v.isin([float("inf"), float("-inf")]).any():
            _fail(name, f"infinite values in {c}", df[v.abs() == float("inf")])
        if c in NON_NEGATIVE and (v < 0).any():
            _fail(name, f"negative values in {c} (physically impossible)", df[v < 0])
    over = df[df["operating_hours"].astype(float) > MAX_DAILY_HOURS]
    if len(over):
        _fail(name, f"operating_hours > {MAX_DAILY_HOURS:g} in one day", over)
    if labelled:
        bad = df[~df[TARGET].isin(CODES)]
        if len(bad):
            _fail(name, f"{TARGET} must be one of {CODES}", bad)


def check_split(train: pd.DataFrame, test: pd.DataFrame) -> None:
    """Test rows must be new rows that come after the asset's training history."""
    shared = test[test["row_id"].isin(train["row_id"])]
    if len(shared):
        _fail("test", "row_id also present in train", shared)
    last_train = _dates(train["date"]).groupby(train["asset_id"]).max()
    prev = test["asset_id"].map(last_train)
    bad = test[_dates(test["date"]) <= prev]
    if len(bad):
        _fail("test", "date is not after the asset's last training date", bad)
    # rolling windows count rows as days, so every asset needs one row per calendar day
    both = pd.concat([train[["row_id", "asset_id", "date"]], test[["row_id", "asset_id", "date"]]])
    both = both.assign(d=_dates(both["date"])).sort_values(["asset_id", "d"])
    gap = both.groupby("asset_id")["d"].diff().dt.days
    bad = both[gap.notna() & (gap != 1)]
    if len(bad):
        _fail("train+test", "missing calendar day(s) inside an asset's history (row shown = first day after the gap)", bad)


def validate_inputs(train: pd.DataFrame, test: pd.DataFrame, assets: pd.DataFrame) -> None:
    """Raise InputError on the first contract violation. Read-only: the frames are not modified."""
    check_assets(assets)
    check_rows(train, "train", assets, labelled=True)
    check_rows(test, "test", assets, labelled=False)
    check_split(train, test)
