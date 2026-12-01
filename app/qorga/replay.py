"""Resolve Replay's one authoritative snapshot before rendering global controls.

Only stored retrospective rows are selected. No scoring or outcome disclosure occurs here.
Case/step are URL-safe; reveal flags deliberately remain session-only.
"""
from dataclasses import dataclass

import pandas as pd

from .data import failure_cases


def _index(value, size: int) -> int:
    try:
        return min(max(int(value), 0), size - 1)
    except (TypeError, ValueError, OverflowError):
        return 0


@dataclass
class ReplaySnapshot:
    cases: list[dict]
    case_index: int
    rows: pd.DataFrame
    step: int

    @property
    def row(self):
        return self.rows.iloc[self.step]

    @property
    def params(self):
        return {"replay_case": str(self.case_index), "replay_step": str(self.step)}


def resolve_snapshot(scored: pd.DataFrame, state) -> ReplaySnapshot | None:
    """Bind case, step, source, asset and date atomically, before widgets exist.

    Invalid URL indices normalize to a bounded case/step. A newly loaded URL cannot
    reveal outcomes; _qp_replay only carries indices, never reveal state.
    """
    cases = failure_cases(scored)
    if not cases:
        return None
    query = state.pop("_qp_replay", {})
    saved = state.get("_replay_position", {})  # survives Streamlit's widget cleanup on other pages
    c = _index(query.get("replay_case", state.get("tm_case", saved.get("replay_case", 0))), len(cases))
    case = cases[c]
    rows = scored[(scored.asset_id == case["asset_id"]) & (scored.date >= case["start"])
                  & (scored.date <= case["end"])].sort_values("date")
    key = f"tm_i_{c}"
    resume_step = saved.get("replay_step", 0) if str(c) == saved.get("replay_case") else 0
    i = _index(query.get("replay_step", state.get(key, resume_step)), len(rows))
    state["tm_case"], state[key] = c, i
    state.setdefault(f"tm_reveal_{c}", False)
    state["src"] = "backtest"
    state["sel_asset"] = str(rows.iloc[i].asset_id)
    state["_sel_auto"] = None
    state["day_backtest"] = rows.iloc[i].date.date()
    result = ReplaySnapshot(cases, c, rows, i)
    state["_replay_position"] = result.params
    return result
