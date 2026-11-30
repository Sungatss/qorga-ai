"""Same-type equipment comparison using frozen view norms and causal sensor evidence."""
from dataclasses import asdict, dataclass
from numbers import Integral

import numpy as np
import pandas as pd

from .decision_inputs import count, dated, day, identifiers, number, require, score_day
from .explain import signal_evidence
from .inputs import NON_NEGATIVE, NUMERIC_COLS
from .schema import ASSET_TYPES, DAY0
from .texts import SIGNALS


@dataclass(frozen=True)
class ComparisonPolicy:
    window_days: int = 14
    load_tolerance_pp: float = 10.0
    ambient_tolerance_c: float = 5.0
    min_condition_days: int = 3

    def __post_init__(self):
        for key in ("window_days", "min_condition_days"):
            value = count(getattr(self, key), key)
            if value < 1:
                raise ValueError(f"{key} must be positive")
            object.__setattr__(self, key, value)
        if self.min_condition_days > self.window_days:
            raise ValueError("min_condition_days exceeds window_days")
        for key in ("load_tolerance_pp", "ambient_tolerance_c"):
            v = getattr(self, key)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not np.isfinite(v) or v < 0:
                raise ValueError(f"{key} must be finite and nonnegative")


def compare_equipment(scored, assets, history, asset_id, as_of, *, norm, references,
                      history_start=None, limit=5, policy=None) -> dict:
    """Return frontend-ready peers without running ML inference.

    assets: assets.csv with asset_id column (or named index). history: prepared,
    label-free pm.data.history frame. norm/references: saved objects from this view's
    training rows, never refit here. history_start: manifest asset -> first visible day.
    """
    limit = count(limit, "limit")
    policy = policy or ComparisonPolicy()
    selected = score_day(scored, as_of).set_index("asset_id")
    if asset_id not in selected.index:
        raise ValueError("target asset has no prediction for selected date")
    a = assets.reset_index() if assets.index.name == "asset_id" else assets.copy()
    ratings = ["nominal_power_kw", "nominal_rpm", "nominal_current_a"]
    require(a, ["asset_id", "asset_type", *ratings])
    identifiers(a, "asset_id")
    if a.asset_id.duplicated().any():
        raise ValueError("duplicate asset metadata")
    a = a.set_index("asset_id")
    if not set(selected.index) <= set(a.index):
        raise ValueError("missing asset metadata")
    if not a.asset_type.isin(ASSET_TYPES).all():
        raise ValueError("unknown asset_type")
    for c in ratings:
        if (not pd.api.types.is_numeric_dtype(a[c]) or pd.api.types.is_bool_dtype(a[c])
                or np.isinf(a[c].dropna()).any() or (a[c].dropna() <= 0).any()):
            raise ValueError(f"invalid rating: {c}")
    if "asset_type" in selected and not selected.asset_type.eq(a.loc[selected.index, "asset_type"]).all():
        raise ValueError("scored/metadata asset_type mismatch")

    # Strip labels; restrict history BEFORE computing means, references, or evidence.
    require(history, ["asset_id", "row_id", "date", "load_pct", "ambient_temp_c"])
    h = dated(history).drop(columns=["fault_7d", "actual_fault", "days_to_failure"], errors="ignore")
    h = h[(h.date <= day(as_of)) & h.asset_id.isin(selected.index)].copy()
    starts = history_start or {}
    if any(isinstance(v, bool) or not isinstance(v, Integral) for v in starts.values()):
        raise ValueError("history_start values must be integer days")
    first = h.asset_id.map(starts).fillna(-1)
    h = h[(h.date - DAY0).dt.days >= first].copy()
    if h.duplicated(["asset_id", "date"]).any() or h.row_id.duplicated().any():
        raise ValueError("duplicate history observations")
    # Preparation metadata must agree with the catalog, including structural NaNs.
    for c in ("asset_type", *ratings):
        require(h, [c])
        expected = h.asset_id.map(a[c])
        if not (h[c].eq(expected) | (h[c].isna() & expected.isna())).all():
            raise ValueError(f"history/metadata mismatch: {c}")
    h["day"] = (h.date - DAY0).dt.days
    gaps = h.sort_values(["asset_id", "date"]).groupby("asset_id").day.diff().dropna()
    if (gaps != 1).any():
        raise ValueError("history must have consecutive calendar days")
    recent = h[h.date > day(as_of) - pd.Timedelta(days=policy.window_days)]
    for c in NUMERIC_COLS:
        require(h, [c])
        if (not pd.api.types.is_numeric_dtype(h[c]) or pd.api.types.is_bool_dtype(h[c])
                or np.isinf(h[c].dropna()).any()):
            raise ValueError(f"invalid sensor: {c}")
        if c in NON_NEGATIVE and (h[c].dropna() < 0).any():
            raise ValueError(f"negative sensor: {c}")
    if (h.operating_hours.dropna() > 24).any():
        raise ValueError("operating_hours exceeds 24")
    means = recent.groupby("asset_id")[["load_pct", "ambient_temp_c"]].mean()
    counts = recent.groupby("asset_id")[["load_pct", "ambient_temp_c"]].count()
    visible = h.groupby("asset_id").size()
    today = h[h.date == day(as_of)].set_index("asset_id")
    for aid, r in selected.iterrows():
        if aid not in today.index or today.loc[aid, "row_id"] != r.row_id:
            raise ValueError("predictions need matching current-day history")
        if "hist_days" in selected and r.hist_days != visible.get(aid, 0):
            raise ValueError("hist_days disagrees with visible history; supply view history_start")

    def snapshot(aid):
        return {"asset_id": aid, "row_id": selected.loc[aid, "row_id"],
                "asset_type": str(a.loc[aid, "asset_type"]),
                "risk_7d": float(selected.loc[aid, "risk_7d"]),
                "hist_days": int(visible.get(aid, 0)),
                "short_history": bool(visible.get(aid, 0) < 30),
                "ratings": {c: number(a.loc[aid, c]) for c in ratings},
                "conditions": {c: {"mean": number(means.loc[aid, c]),
                                    "n_days": int(counts.loc[aid, c])}
                               for c in ("load_pct", "ambient_temp_c")}}

    target = snapshot(asset_id)
    candidates, exclusions = [], {}
    for aid in sorted(set(selected.index) - {asset_id}):
        reason = None
        if a.loc[aid, "asset_type"] != a.loc[asset_id, "asset_type"]:
            reason = "different_type"
        else:
            for c in ratings:
                x, y = a.loc[asset_id, c], a.loc[aid, c]
                # Gearboxes structurally have no nominal current; both absent is applicable.
                if c == "nominal_current_a" and a.loc[aid, "asset_type"] == "gearbox" and pd.isna(x) and pd.isna(y):
                    continue
                if pd.isna(x) or pd.isna(y):
                    reason = "missing_rating"
                    break
                if x != y:
                    reason = "different_rating"
                    break
            if reason is None:
                pair_counts = counts.loc[[asset_id, aid]]
                if (pair_counts < policy.min_condition_days).any().any():
                    reason = "insufficient_conditions"
        if reason is None:
            dl = float(means.loc[aid, "load_pct"] - means.loc[asset_id, "load_pct"])
            da = float(means.loc[aid, "ambient_temp_c"] - means.loc[asset_id, "ambient_temp_c"])
            if abs(dl) > policy.load_tolerance_pp or abs(da) > policy.ambient_tolerance_c:
                reason = "different_conditions"
            else:
                candidates.append((abs(dl), abs(da), aid, dl, da))
        if reason:
            exclusions[reason] = exclusions.get(reason, 0) + 1
    # Closest observed operating conditions first; no selection by known outcomes.
    candidates.sort()
    chosen = candidates[:limit]
    aids = [asset_id] + [c[2] for c in chosen]
    sig = signal_evidence(h[h.asset_id.isin(aids)], references, norm).set_index("row_id")

    def reading(aid, signal):
        r = sig.loc[selected.loc[aid, "row_id"]]
        return {key: (str(r[f"{signal}__{key}"]) if key == "ref_source" else number(r[f"{signal}__{key}"]))
                for key in ("value", "reference", "ref_source", "change_pct", "delta_7d", "age_days")}

    peers = []
    for _, _, aid, dl, da in chosen:
        sensors = []
        for s, (_, unit, _, _) in SIGNALS.items():
            x, y = reading(asset_id, s), reading(aid, s)
            sensors.append({"signal": s, "unit": unit, "target": x, "peer": y,
                            "difference": None if x["value"] is None or y["value"] is None else y["value"] - x["value"],
                            "deviation_difference_pp": None if x["change_pct"] is None or y["change_pct"] is None
                            else y["change_pct"] - x["change_pct"]})
        peers.append({**snapshot(aid), "risk_difference": float(selected.loc[aid, "risk_7d"]) - target["risk_7d"],
                      "reasons": ["same_type", "same_applicable_ratings", "similar_observed_conditions"],
                      "load_difference_pp": dl, "ambient_difference_c": da, "sensors": sensors})
    return {"schema_version": "1.0", "date": day(as_of).date().isoformat(), "policy": asdict(policy),
            "target": target, "eligible_peer_count": len(candidates), "peers": peers,
            "excluded_counts": exclusions,
            "limitations": ["descriptive_comparison_not_causal_explanation", "no_peers_does_not_mean_healthy",
                            "short_histories_use_partial_windows", "norms_must_come_from_the_selected_view"]}
