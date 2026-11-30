"""Leakage-safe validation design (see docs/ML_DESIGN.md).

Each fold mirrors the hidden test: a 50-day window after the training period,
with ~20% of assets never seen in training and observed only from the start of
the window (cold start, like the Workshop_5 assets in test.csv).

* Temporal: train rows satisfy day < val_start - purge_days. Labels look 7 days
  ahead, so the purge stops training labels from encoding validation failures.
* Unseen assets: one stratified asset group per fold is excluded from training
  entirely, and its feature history is restricted to the validation window.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .schema import HORIZON_DAYS

# (val_start_day, val_end_day) half-open; train covers days 0..249.
DEFAULT_VAL_WINDOWS = ((150, 200), (200, 250))


@dataclass(frozen=True)
class Fold:
    name: str
    train_end_day: int  # exclusive
    val_start_day: int  # inclusive
    val_end_day: int    # exclusive
    unseen_assets: frozenset


def assign_asset_groups(assets: pd.DataFrame, n_groups: int = 5, seed: int = 42) -> pd.Series:
    """Deterministic asset -> group id, stratified by asset_type."""
    rng = np.random.default_rng(seed)
    groups = {}
    for _, ids in assets.sort_values("asset_id").groupby("asset_type")["asset_id"]:
        ids = ids.to_numpy().copy()
        rng.shuffle(ids)
        for i, a in enumerate(ids):
            groups[a] = i % n_groups
    return pd.Series(groups, name="group")


def make_folds(train: pd.DataFrame, val_windows=DEFAULT_VAL_WINDOWS, purge_days: int = HORIZON_DAYS,
               n_groups: int = 5, seed: int = 42, group_offset: int = 0) -> list[Fold]:
    assets = train[["asset_id", "asset_type"]].drop_duplicates()
    groups = assign_asset_groups(assets, n_groups, seed)
    folds = []
    for i, (start, end) in enumerate(val_windows):
        g = (i + group_offset) % n_groups
        unseen = frozenset(groups.index[groups == g])
        name = f"val{start}-{end}" + (f"-g{g}" if group_offset else "")
        folds.append(Fold(name, start - purge_days, start, end, unseen))
    return folds


def train_mask(df: pd.DataFrame, fold: Fold) -> pd.Series:
    return (df["day"] < fold.train_end_day) & ~df["asset_id"].isin(fold.unseen_assets)


def val_mask(df: pd.DataFrame, fold: Fold) -> pd.Series:
    return (df["day"] >= fold.val_start_day) & (df["day"] < fold.val_end_day)


def history_mask(df: pd.DataFrame, fold: Fold) -> pd.Series:
    """Rows usable as feature history when predicting the validation window.
    Features must still be causal (row t only uses rows <= t)."""
    unseen = df["asset_id"].isin(fold.unseen_assets)
    seen_ok = ~unseen & (df["day"] < fold.val_end_day)
    unseen_ok = unseen & (df["day"] >= fold.val_start_day) & (df["day"] < fold.val_end_day)
    return seen_ok | unseen_ok


def scopes(df: pd.DataFrame, fold: Fold) -> dict[str, pd.Series]:
    """Evaluation subsets inside the validation window."""
    v = val_mask(df, fold)
    unseen = df["asset_id"].isin(fold.unseen_assets)
    cold = (df["day"] < fold.val_start_day + 14)
    return {"all": v, "seen": v & ~unseen, "unseen": v & unseen, "unseen_cold14": v & unseen & cold}
