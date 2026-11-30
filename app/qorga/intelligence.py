"""Unused-by-default frontend adapters: no rendering, session state, fitting or inference.

Reuse qorga.data's existing cached loaders. Results are deliberately not cached here:
do not hide ctx behind an underscore argument in a Streamlit cache wrapper.
"""
import hashlib
import json

import pandas as pd

from pm import paths
from pm.comparison import compare_equipment
from pm.decision_inputs import count, dated, day, score_day
from pm.planning import plan_inspections
from pm.texts import HIGH, MEDIUM, status
from qorga.data import Ctx, load_assets, load_history, load_model


def _source(ctx):
    if ctx.src not in ("test", "backtest"):
        raise ValueError("unknown dashboard source")
    manifest = ctx.data.get("manifest", {})
    if not isinstance(manifest, dict):
        raise ValueError("source manifest must be a dictionary")
    for key in ("model", "built_at"):
        if not isinstance(manifest.get(key), str) or not manifest[key].strip():
            raise ValueError(f"source manifest needs {key}")
    if "/" in manifest["model"] or "\\" in manifest["model"] or manifest["model"] in (".", ".."):
        raise ValueError("invalid model directory")
    if ctx.src == "test" and manifest.get("source") != "test.csv":
        raise ValueError("test view needs its test.csv manifest")
    if ctx.src == "backtest":
        if not isinstance(manifest.get("history_start"), dict):
            raise ValueError("retrospective manifest needs history_start")
        if not all(isinstance(manifest.get(k), str) and manifest[k] for k in ("fold", "variant")):
            raise ValueError("retrospective manifest needs fold and variant")
    # Token identifies the LOADED manifest, not a claim that caches match files on disk.
    try:
        token = hashlib.sha256(json.dumps(manifest, sort_keys=True, allow_nan=False).encode()).hexdigest()
    except (TypeError, ValueError) as exc:
        raise ValueError("source manifest must be finite JSON") from exc
    return {"key": ctx.src, "model": manifest["model"], "built_at": manifest["built_at"],
            "manifest_token": token}


def _date(ctx, as_of=None):
    selected = day(ctx.day)
    requested = selected if as_of is None else day(as_of)
    if requested > selected:
        raise ValueError("requested date is after selected dashboard date")
    return requested


def inspection_queue(ctx: Ctx, capacity=5, *, as_of=None) -> dict:
    """Label-free queue; capacity=10 retains the overview's official demo top-10.

    Optional as_of supports a calendar drilldown, bounded by ctx.day. Enrichment
    follows item order and whitelists fields; retrospective labels never escape.
    """
    source, selected = _source(ctx), _date(ctx, as_of)
    result = plan_inspections(ctx.scored, selected, capacity)
    rows = score_day(ctx.scored, selected).set_index("row_id")
    for item in result["items"]:
        row = rows.loc[item["row_id"]]
        for key in ("asset_type", "workshop"):
            if key not in row or not isinstance(row[key], str):
                raise ValueError(f"dashboard predictions need {key}")
            item[key] = row[key]
        item["status"] = status(item["risk_7d"])
    return {**result, "source": source}


def equipment_comparison(ctx: Ctx, asset_id: str, *, limit=None, policy=None) -> dict:
    """Bind the view's saved norms/history bounds. None returns all eligible peers.

    Only loads the model's norm; never calls PMModel.predict or driver attribution.
    Missing stored top-20 evidence is handled by the backend's causal sensor helper.
    """
    source, selected = _source(ctx), _date(ctx)
    n = len(score_day(ctx.scored, selected))
    limit = max(0, n - 1) if limit is None else count(limit, "limit")
    if not isinstance(ctx.data.get("refs"), dict):
        raise ValueError("source needs its saved references")
    result = compare_equipment(ctx.scored, load_assets(), load_history(), asset_id, selected,
                               norm=load_model(source["model"]).norm, references=ctx.data["refs"],
                               history_start=ctx.data["manifest"].get("history_start", {}),
                               limit=limit, policy=policy)
    return {**result, "source": source}


def inspection_calendar(ctx: Ctx, capacity=5) -> dict:
    """Counts only through ctx.day; attention bands and selected work stay distinct."""
    source, selected = _source(ctx), _date(ctx)
    capacity = count(capacity, "capacity")
    s = dated(ctx.scored)
    s = s[s.date <= selected]
    score_day(s, selected)  # absent selected date is an error, not an empty calendar
    days = []
    for date in sorted(s.date.unique()):
        frame = score_day(s, date)
        plan = plan_inspections(frame, date, capacity)
        high = int((frame.risk_7d >= HIGH).sum())
        medium = int(((frame.risk_7d >= MEDIUM) & (frame.risk_7d < HIGH)).sum())
        days.append({"date": day(date).date().isoformat(), "fleet_size": len(frame),
                     "high_count": high, "medium_count": medium,
                     "attention_count": high + medium,
                     "planned_inspection_count": plan["selected_count"],
                     "unused_capacity": plan["unused_capacity"]})
    return {"schema_version": "1.0", "source": source, "through_date": selected.date().isoformat(),
            "capacity": capacity, "days": days,
            "limitations": ["attention_is_not_planned_inspections", "no_future_schedule",
                            "repeated_daily_inspections_possible"]}


def historical_evaluation(ctx: Ctx, *, capacity=5, reveal=False) -> dict:
    """Read existing aggregate proxies only after explicit reveal at the full window end.

    Does not recompute outcomes or evaluate partial windows. Verify report provenance
    against both disk and the loaded snapshot before releasing its metrics.
    """
    source, selected = _source(ctx), _date(ctx)
    capacity = count(capacity, "capacity")
    score_day(ctx.scored, selected)
    if not isinstance(reveal, bool):
        raise ValueError("reveal must be bool")
    result = {"schema_version": "1.0", "source": source, "date": selected.date().isoformat(),
              "capacity": capacity, "status": "unavailable", "reason": None, "metrics": None}
    if not reveal:
        return {**result, "status": "hidden", "reason": "explicit_reveal_required"}
    if ctx.src != "backtest":
        return {**result, "reason": "test_outcomes_unknown"}
    report_path = paths.EXPERIMENTS / "maintenance_report.json"
    if not report_path.exists():
        return {**result, "reason": "report_missing"}
    try:
        report = json.loads(report_path.read_text())
        # Reject nonstandard NaN/Inf JSON before passing anything to a renderer.
        json.dumps(report, allow_nan=False)
        if report["schema_version"] != "1.0":
            raise ValueError("unsupported schema")
        provenance = report["source"]
        if any(provenance[k] != ctx.data["manifest"].get(k) for k in ("model", "variant", "fold", "built_at")):
            return {**result, "reason": "report_source_mismatch"}
        metrics = report["policies"].get(str(capacity))
        if metrics is None:
            return {**result, "reason": "capacity_not_evaluated"}
        if selected < day(metrics["date_end"]):
            return {**result, "reason": "complete_window_required"}
        artifact = paths.DASHBOARD / "backtest" / "scored.parquet"
        expected = report["input_sha256"]["outputs/dashboard/backtest/scored.parquet"]
        if not artifact.exists() or hashlib.sha256(artifact.read_bytes()).hexdigest() != expected:
            return {**result, "reason": "report_artifact_mismatch"}
        disk = pd.read_parquet(artifact)
        # Loaded frames add day; compare all original artifact columns, no ordering assumptions.
        pd.testing.assert_frame_equal(ctx.scored[disk.columns].set_index("row_id").sort_index(),
                                      disk.set_index("row_id").sort_index(), check_exact=True)
    except (KeyError, TypeError, ValueError, AssertionError) as exc:
        raise ValueError("invalid or stale maintenance report/snapshot") from exc
    return {**result, "status": "ready", "reason": None, "metrics": metrics}
