"""Capacity-aware inspection queue from saved predictions; never trains or scores."""
import pandas as pd

from .decision_inputs import count, day, number, score_day
from .schema import CODES


def plan_inspections(scored: pd.DataFrame, as_of, capacity: int = 5) -> dict:
    """Select min(capacity, fleet size) assets by unchanged risk, with stable ties.

    Each date is a separate queue. No cooldown, assumed repairs, costs, or forecasts
    for later dates. Additional columns (including retrospective labels) are ignored.
    """
    capacity = count(capacity, "capacity")
    d = score_day(scored, as_of)
    items = []
    for rank, r in enumerate(d.head(capacity).to_dict("records"), 1):
        fault = r.get("fault_type")
        if fault is not None and fault not in CODES:
            raise ValueError("invalid fault_type")
        items.append({"rank": rank, "row_id": r["row_id"], "asset_id": r["asset_id"],
                      "risk_7d": float(r["risk_7d"]), "fault_type_if_failure": fault,
                      "reason": {"code": "highest_available_risk", "rank": rank,
                                 "fleet_size": len(d), "capacity": capacity},
                      "hist_days": number(r.get("hist_days")),
                      "short_history": bool(r["hist_days"] < 30) if pd.notna(r.get("hist_days")) else None})
    return {"schema_version": "1.0", "date": day(as_of).date().isoformat(),
            "policy": "risk_desc_asset_id_asc_row_id_asc", "capacity": capacity,
            "fleet_size": len(d), "selected_count": len(items),
            "unused_capacity": max(0, capacity - len(items)), "items": items,
            "limitations": ["inspection_priority_only", "no_assumed_prevented_failures",
                            "repeated_daily_inspections_possible", "low_risk_is_not_an_all_clear"]}
