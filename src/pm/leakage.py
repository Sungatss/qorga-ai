"""Automated future-leakage check for feature builders.

A feature builder is causal iff the features of every row on day <= c are
identical whether or not rows after day c exist. The builder also never sees
the target column, so any use of labels fails loudly.
"""
import pandas as pd

from .schema import TARGET


def assert_causal(feature_fn, df: pd.DataFrame, cutoffs, atol: float = 1e-9) -> None:
    """feature_fn(df) -> DataFrame indexed like df's rows with a `row_id` column."""
    base = df.drop(columns=[TARGET], errors="ignore")
    full = feature_fn(base.copy())
    if TARGET in full.columns:
        raise AssertionError(f"feature builder output contains the target column {TARGET!r}")
    full = full.set_index("row_id")
    for c in cutoffs:
        part = feature_fn(base[base["day"] <= c].copy()).set_index("row_id")
        ref = full.loc[part.index, part.columns]
        try:
            pd.testing.assert_frame_equal(ref, part, check_exact=False, atol=atol, rtol=0,
                                          check_dtype=False)
        except AssertionError as e:
            raise AssertionError(f"future leakage: features change when rows after day {c} "
                                 f"are removed\n{e}") from None
