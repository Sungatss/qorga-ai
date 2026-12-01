"""Read-only data access for the dashboard. Never trains, never writes artifacts.

Sources: outputs/dashboard/* (test-period predictions) and outputs/dashboard/backtest/*
(out-of-sample retrospective with known outcomes), raw sensor history (label-free) and
the view's own model (for norms and, outside the stored top-20, live evidence/drivers).
Live evidence uses exactly the functions that built the stored records (pm.explain), so the
numbers are identical (tests/test_frontend.py).

Bundle mode (public deployment): with QORGA_BUNDLE_DIR set (or bundle/ shipped at the package root), the same loaders read a precomputed bundle
built by src/export_space_bundle.py instead of data/raw and the full models: label-free sensor history,
asset nameplates, each view's normalisation coefficients (no ML weights) and evidence/drivers precomputed
for every row. Nothing is trained or inferred at runtime; parity is tested in tests/test_bundle.py."""
import json
import os
import pickle
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import streamlit as st

from pm import paths
from pm.explain import chart_series, evidence_long, load_references
from pm.schema import DAY0, FAULT_CODES


def _bundle_dir() -> Path | None:
    """QORGA_BUNDLE_DIR, or bundle/ at the package root of a deployment package (Streamlit Community Cloud
    sets no environment variables, so the packaged repo selects bundle mode by shipping bundle/). The
    development tree has no bundle/ at its root (the export lives in deploy/bundle), so it stays local."""
    if os.environ.get("QORGA_BUNDLE_DIR"):
        return Path(os.environ["QORGA_BUNDLE_DIR"])
    packaged = paths.ROOT / "bundle"
    return packaged if (packaged / "bundle_manifest.json").exists() else None


BUNDLE = _bundle_dir()
_DASH = BUNDLE / "dashboard" if BUNDLE else None
SOURCES = {
    "test": {"title": "Прогноз", "tag": "ПРОГНОЗ · исход неизвестен", "dir": _DASH / "test" if BUNDLE else paths.DASHBOARD},
    "backtest": {"title": "Ретроспектива", "tag": "РЕТРОСПЕКТИВА · исход известен",
                 "dir": _DASH / "backtest" if BUNDLE else paths.DASHBOARD / "backtest"},
}


@st.cache_data(show_spinner=False)
def load_source(key: str):
    d = SOURCES[key]["dir"]
    if not (d / "scored.parquet").exists():
        return None
    rel = d / "reliability.json"
    scored = pd.read_parquet(d / "scored.parquet")
    scored["day"] = (scored.date - DAY0).dt.days
    return {"scored": scored, "evidence": pd.read_parquet(d / "evidence.parquet"),
            "drivers": pd.read_parquet(d / "drivers.parquet"),
            "manifest": json.loads((d / "manifest.json").read_text()),
            "refs": load_references(d / "references.json"),
            "rel": json.loads(rel.read_text()) if rel.exists() else None}


@st.cache_resource(show_spinner=False)
def load_history() -> pd.DataFrame:
    if BUNDLE:
        return pd.read_parquet(BUNDLE / "history.parquet")
    from pm.data import load_all
    train, test, _ = load_all()
    return pd.concat([train.drop(columns=["fault_7d"]), test], ignore_index=True)


@st.cache_data(show_spinner=False)
def load_assets() -> pd.DataFrame:
    if BUNDLE:
        return pd.read_parquet(BUNDLE / "assets.parquet")
    from pm.data import load_csv
    return load_csv("assets").set_index("asset_id")


@st.cache_resource(show_spinner=False)
def load_model(model_dir: str):
    """The view's model. In bundle mode only its normalisation part (NormModel coefficients) exists."""
    if BUNDLE:
        if "/" in model_dir or "\\" in model_dir or model_dir in (".", ".."):
            raise ValueError("invalid model directory")
        with open(BUNDLE / "models" / model_dir / "norm.pkl", "rb") as f:
            return SimpleNamespace(norm=pickle.load(f), bundle=True)
    from pm.models import PMModel
    return PMModel.load(paths.MODELS / model_dir / "model.joblib")


@st.cache_data(show_spinner=False)
def _bundle_live(src_dir: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    d = Path(src_dir)
    return pd.read_parquet(d / "live_evidence.parquet"), pd.read_parquet(d / "live_drivers.parquet")


@st.cache_resource(show_spinner=False)
def _bundle_live_index(src_dir: str):
    """VE-04: the bundle's precomputed live evidence indexed by row_id once (was: a copy of the whole table per
    lookup via cache_data, then two full scans)."""
    ev, dr = _bundle_live(src_dir)
    ev, dr = ev.sort_values(["row_id", "rank"]), dr.sort_values(["row_id", "rank"])
    return ({k: g.to_dict("records") for k, g in ev.groupby("row_id", sort=False)},
            {k: g.family.tolist() for k, g in dr.groupby("row_id", sort=False)})


def available_sources() -> list[str]:
    return [k for k in SOURCES if load_source(k) is not None]


@dataclass
class Ctx:
    src: str
    data: dict
    day: date
    lang: str

    @property
    def scored(self) -> pd.DataFrame:
        return self.data["scored"]

    @property
    def rel(self) -> dict | None:
        return self.data["rel"]

    @property
    def bands(self) -> dict:
        return (self.rel or {}).get("bands", {})

    @property
    def dates(self) -> list[date]:
        return sorted(self.scored.date.dt.date.unique())

    def day_frame(self) -> pd.DataFrame:
        """All assets on the selected day, highest risk first."""
        d = self.scored[self.scored.date.dt.date == self.day]
        return d.sort_values("risk_7d", ascending=False).reset_index(drop=True)

    def upto(self) -> pd.DataFrame:
        """Rows up to and including the selected day (never later)."""
        return self.scored[self.scored.date.dt.date <= self.day]

    def history_start(self, asset: str) -> int:
        return int(self.data["manifest"].get("history_start", {}).get(asset, -1))


def asset_window(ctx: Ctx, asset: str, last_day: int):
    """Raw rows and causal per-signal references for one asset up to last_day (view's own model).
    Cached per (source, model, build, asset, day): the card, its live evidence and the comparison reuse it."""
    m = ctx.data["manifest"]
    return _window(ctx, ctx.src, m["model"], str(m.get("built_at", "")), asset, int(last_day))


@st.cache_data(show_spinner=False, max_entries=512)
def _window(_ctx: Ctx, src: str, model_dir: str, built_at: str, asset: str, last_day: int):
    model = load_model(model_dir)
    return chart_series(load_history(), asset, last_day, _ctx.data["refs"], model.norm, _ctx.history_start(asset))


def evidence_for(ctx: Ctx, row: pd.Series) -> tuple[list[dict], list[str], bool]:
    """(evidence records, driver families, stored?) for one scored row. Stored records exist for the
    daily top-20; otherwise they are computed live with the same pm.explain functions."""
    m = ctx.data["manifest"]
    ev, dr = _stored_index(ctx, ctx.src, m["model"], str(m.get("built_at", "")))
    rid = row.row_id
    if rid in ev:  # VE-04: indexed once per source build (was: a set of every stored row + two scans per call)
        return [dict(r) for r in ev[rid]], list(dr.get(rid, [])), True
    return (*live_evidence(ctx, row), False)


@st.cache_resource(show_spinner=False, max_entries=8)
def _stored_index(_ctx: Ctx, src: str, model_dir: str, built_at: str):
    """row_id -> stored evidence records (rank order) and driver families, for one source build. Read-only:
    callers get copies (evidence_for), so the shared index is never mutated."""
    ev = _ctx.data["evidence"].sort_values(["row_id", "rank"])
    dr = _ctx.data["drivers"].sort_values(["row_id", "rank"])
    return ({k: g.to_dict("records") for k, g in ev.groupby("row_id", sort=False)},
            {k: g.family.tolist() for k, g in dr.groupby("row_id", sort=False)})


def live_evidence(ctx: Ctx, row: pd.Series) -> tuple[list[dict], list[str]]:
    m = ctx.data["manifest"]
    return _live(ctx, row, ctx.src, m["model"], str(m.get("built_at", "")), str(row.row_id))


@st.cache_data(show_spinner=False, max_entries=1024)
def _live(_ctx: Ctx, _row: pd.Series, src: str, model_dir: str, built_at: str, row_id: str) -> tuple[list[dict], list[str]]:
    """Cached per (source, model, build, row): computing one row's drivers rebuilds its feature window (~0.5 s)."""
    return _live_uncached(_ctx, _row)


def _live_uncached(ctx: Ctx, row: pd.Series) -> tuple[list[dict], list[str]]:
    if BUNDLE:  # precomputed with this same function for every row (src/export_space_bundle.py)
        ev, dr = _bundle_live_index(str(SOURCES[ctx.src]["dir"]))
        return [dict(r) for r in ev.get(row.row_id, [])], list(dr.get(row.row_id, []))
    from pm.explain import model_drivers
    from pm.features import build_features
    h, sig = asset_window(ctx, row.asset_id, int(row.day))
    one = sig.reset_index().loc[lambda s: s.row_id == row.row_id]
    ev = evidence_long(one, pd.Series({row.row_id: row.fault_type}))
    model = load_model(ctx.data["manifest"]["model"])
    feats = build_features(h, model.norm)
    drv = model_drivers(model, feats[feats.row_id == row.row_id])
    recs = ev.to_dict("records") if len(ev) else []
    return recs, drv.sort_values("rank").family.tolist() if len(drv) else []


def fault_ranking(row: pd.Series) -> list[tuple[str, float]]:
    return sorted(((c, float(row[f"p_{c}"])) for c in FAULT_CODES), key=lambda x: -x[1])


def fmt_score(x: float) -> str:
    """Uncalibrated class score without false certainty: never prints 1 or 0."""
    if x >= 0.995:
        return ">0.99"
    if x < 0.001:
        return "<0.001"
    return f"{x:.2f}" if x >= 0.01 else f"{x:.3f}"


def risk_matrix(scored: pd.DataFrame) -> pd.DataFrame:
    """asset x date risk (for trend sparklines)."""
    return scored.pivot(index="asset_id", columns="date", values="risk_7d")


def failure_cases(bt: pd.DataFrame, lookback: int = 21, min_days: int = 14, n_controls: int = 12, seed: int = 7):
    """Retrospective replay cases from out-of-sample backtest rows.
    Episodes: (asset, failure date) from rows with a known failure in the next 7 days.
    Controls: assets without any failure label in the whole backtest window.
    Returned shuffled with a fixed seed so the list itself does not reveal which is which."""
    first, last = bt.date.min(), bt.date.max()
    pos = bt[bt.actual_fault != "healthy"].dropna(subset=["days_to_failure"])
    fail = pos.assign(fdate=pos.date + pd.to_timedelta(pos.days_to_failure, unit="D"))
    episodes = fail.groupby(["asset_id", "fdate"]).agg(fault=("actual_fault", "first")).reset_index()
    cases = []
    for e in episodes.itertuples():
        start = max(first, e.fdate - pd.Timedelta(days=lookback))
        end = min(last, e.fdate - pd.Timedelta(days=1))
        if (end - start).days + 1 >= min_days:
            cases.append({"asset_id": e.asset_id, "start": start, "end": end, "outcome": "failure",
                          "fault": e.fault, "fdate": e.fdate})
    clean = sorted(set(bt.asset_id) - set(pos.asset_id))
    rng = np.random.default_rng(seed)
    for a in rng.choice(clean, size=min(n_controls, len(clean)), replace=False):
        end = last - pd.Timedelta(days=int(rng.integers(0, 20)))
        cases.append({"asset_id": str(a), "start": end - pd.Timedelta(days=lookback - 1), "end": end,
                      "outcome": "none", "fault": None, "fdate": None})
    order = rng.permutation(len(cases))
    return [cases[i] | {"case": n + 1} for n, i in enumerate(order)]
