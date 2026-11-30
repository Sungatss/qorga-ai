"""Offline inspection-policy proxies on saved OOS predictions and TRAIN labels only.

No labels enter the queue or peer engine. Never interpret coverage as prevented failures.
Right-censored label runs have unknown failure dates and are excluded from episode/lead
denominators. Daily false-inspection burden still uses every available labelled row.
"""
import numpy as np
import pandas as pd

from .decision_inputs import count, dated, day, identifiers, number, require
from .planning import plan_inspections
from .reliability import global_episodes
from .schema import CODES, DAY0, HEALTHY, TARGET


def evaluate_inspections(scored, labelled_history, as_of, *, capacity=5, baseline=None) -> dict:
    """Evaluate the unchanged daily top-K policy; baseline must cover identical row IDs.

    labelled_history is the complete known TRAIN series (including pre-window rows).
    scored is ONE saved out-of-sample window, not overlapping folds concatenated together.
    """
    capacity = count(capacity, "capacity")
    s = dated(scored)
    s = s[s.date <= day(as_of)].copy()
    if s.empty:
        raise ValueError("no evaluation rows")
    # Reuse exactly the queue policy instead of implementing a different evaluation rank.
    days = sorted(s.date.unique())
    if len(days) != (s.date.max() - s.date.min()).days + 1:
        raise ValueError("evaluation dates must be contiguous")
    queues = [plan_inspections(s, date, capacity) for date in days]
    fleet = set(s.loc[s.date == days[0], "asset_id"])
    if any(set(s.loc[s.date == date, "asset_id"]) != fleet for date in days):
        raise ValueError("evaluation requires the same fleet each day")
    if s.row_id.duplicated().any():
        raise ValueError("duplicate evaluation row_id")
    require(labelled_history, ["row_id", "asset_id", "asset_type", "date", TARGET])
    t = dated(labelled_history)
    for c in ["row_id", "asset_id"]:
        identifiers(t, c)
    if t.row_id.duplicated().any() or t.duplicated(["asset_id", "date"]).any():
        raise ValueError("duplicate label observations")
    if not t[TARGET].isin(CODES).all():
        raise ValueError("unknown labels")
    t["day"] = (t.date - DAY0).dt.days
    gap = t.sort_values(["asset_id", "date"]).groupby("asset_id").day.diff().dropna()
    if (gap != 1).any():
        raise ValueError("label history must be consecutive")
    lab = t.set_index("row_id")
    if not set(s.row_id) <= set(lab.index):
        raise ValueError("evaluation needs known training labels for every scored row")
    aligned = lab.loc[s.row_id]
    if not (aligned.asset_id.to_numpy() == s.asset_id.to_numpy()).all() or not (aligned.date.to_numpy() == s.date.to_numpy()).all():
        raise ValueError("label row_id/context mismatch")
    s["pos"] = aligned[TARGET].to_numpy() != HEALTHY
    s["day"] = (s.date - DAY0).dt.days
    selected_ids = {r["row_id"] for q in queues for r in q["items"]}
    chosen = s[s.row_id.isin(selected_ids)]
    ep = global_episodes(t)
    # A final observed positive run is not proof of a failure on the next day.
    last = t.groupby("asset_id").day.max()
    ep["right_censored"] = ep.end.eq(ep.asset_id.map(last))
    start, end = int(s.day.min()), int(s.day.max())
    touches = ep.asset_id.isin(fleet) & (ep.start <= end) & (ep.end >= start)
    closed = ep[touches & ~ep.right_censored & (ep.end <= end)]
    hits, complete_hits, leads, complete_leads = [], [], [], []
    complete_n = 0
    for e in closed.itertuples():
        hit = chosen[(chosen.asset_id == e.asset_id) & chosen.day.between(max(start, e.start), e.end)]
        detected = not hit.empty
        hits.append(detected)
        complete = e.n == 7 and e.start >= start
        if complete:
            complete_n += 1
            complete_hits.append(detected)
        if detected:
            lead = int(e.failure_day - hit.day.min())
            leads.append(lead)
            if complete:
                complete_leads.append(lead)
    n_false = int((~chosen.pos).sum())
    result = {"schema_version": "1.0", "date_start": s.date.min().date().isoformat(),
              "date_end": s.date.max().date().isoformat(), "capacity": capacity,
              "n_days": len(days), "fleet_size": len(fleet), "n_scored_rows": len(s),
              "n_inspections": len(chosen), "inspections_per_day": len(chosen) / len(days),
              "false_inspections": n_false, "false_inspections_per_day": n_false / len(days),
              "false_inspection_fraction": n_false / len(chosen) if len(chosen) else None,
              "positive_row_coverage": float(chosen.pos.sum() / s.pos.sum()) if s.pos.any() else None,
              "closed_episodes": len(closed), "detected_episodes": int(sum(hits)),
              "episode_coverage": float(np.mean(hits)) if hits else None,
              "complete_episodes": complete_n, "detected_complete_episodes": int(sum(complete_hits)),
              "complete_episode_coverage": float(np.mean(complete_hits)) if complete_hits else None,
              "median_lead_days_detected": number(np.median(leads)) if leads else None,
              "median_lead_days_detected_complete": number(np.median(complete_leads)) if complete_leads else None,
              "right_censored_episodes_excluded": int((touches & ep.right_censored).sum()),
              "episodes_ending_after_window_excluded": int((touches & ~ep.right_censored & (ep.end > end)).sum()),
              "limitations": ["operational_proxy_not_prevented_failures", "repeat_inspections_count_each_day",
                              "false_means_no_labelled_failure_in_next_7_days", "lead_inferred_from_closed_label_run",
                              "episode_assigned_to_window_containing_last_label_day"]}
    if baseline is not None:
        b = dated(baseline)
        b = b[b.date.between(s.date.min(), s.date.max())]
        if b.row_id.duplicated().any() or set(b.row_id) != set(s.row_id):
            raise ValueError("baseline must cover identical scored rows")
        result["baseline"] = evaluate_inspections(b, t, as_of, capacity=capacity)
    return result
