"""Loading and joining the organizer CSVs. No feature engineering here."""
import pandas as pd

from . import paths
from .inputs import validate_inputs
from .schema import DAY0, TARGET


def load_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(paths.DATA_RAW / f"{name}.csv")


def prepare(df: pd.DataFrame, assets: pd.DataFrame) -> pd.DataFrame:
    """Join asset metadata, parse dates, add integer `day`, sort by asset/date."""
    a = assets.drop(columns=["asset_type"])
    out = df.merge(a, on="asset_id", how="left", validate="many_to_one")
    if out["workshop"].isna().any():
        raise ValueError("rows with asset_id missing from assets.csv")
    out["date"] = pd.to_datetime(out["date"])
    out["commissioning_date"] = pd.to_datetime(out["commissioning_date"])
    out["day"] = (out["date"] - DAY0).dt.days
    return out.sort_values(["asset_id", "date"], kind="stable").reset_index(drop=True)


def load_all() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return (train, test, assets); train/test are prepared, assets is raw.
    The raw files are checked against the input contract first (pm.inputs): malformed data
    raises InputError instead of being silently repaired or mis-scored."""
    train, test, assets = load_csv("train"), load_csv("test"), load_csv("assets")
    validate_inputs(train, test, assets)
    return prepare(train, assets), prepare(test, assets), assets


def history(train: pd.DataFrame, test: pd.DataFrame) -> pd.DataFrame:
    """Label-free train+test frame for causal feature computation at test time."""
    h = pd.concat([train.drop(columns=[TARGET]), test], ignore_index=True)
    return h.sort_values(["asset_id", "date"], kind="stable").reset_index(drop=True)
