"""Reliability analysis of out-of-fold (OOF) predictions: calibration, failure episodes,
cold start. Supplementary to the official row-level metrics (AP, Macro-F1).

Episode definition: one failure = one maximal run of consecutive days of one asset with the
same non-healthy fault_7d label, computed once on the full training label series (so the
overlapping 7-day labels of one failure are never counted as several failures). The failure
day is the day after the run. An episode is assigned to the validation window containing the
last labelled day of its run; only rows inside that window are used for its detection.
"""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, log_loss

from .baseline import baseline_predict
from .schema import HEALTHY, TARGET
from .validation import DEFAULT_VAL_WINDOWS, make_folds

ROBUST_WINDOWS = ((100, 150), (150, 200), (200, 250))
ROBUST_OFFSET = 2
HIST_BUCKETS = [(1, 7), (8, 14), (15, 30), (31, 50), (51, 10_000)]
DSR_BUCKETS = [(0, 30), (30, 60), (60, 90), (90, 120), (120, 180), (180, 250), (250, 10_000)]


def all_folds(train):
    """Primary and robustness folds by name."""
    fs = make_folds(train) + make_folds(train, val_windows=ROBUST_WINDOWS, group_offset=ROBUST_OFFSET)
    return {f.name: f for f in fs}


def load_oof(val_pred: pd.DataFrame, train: pd.DataFrame, folds: dict) -> pd.DataFrame:
    """Attach labels and context to OOF predictions. hist_days reproduces the model's view:
    held-out assets are observed from the window start, seen assets from day 0."""
    t = train.set_index("row_id")
    v = val_pred.copy()
    ctx = t.loc[v.row_id, ["asset_id", "asset_type", "day", "days_since_repair", TARGET]]
    for c in ctx.columns:
        v[c] = ctx[c].to_numpy()
    v["pos"] = v[TARGET] != HEALTHY
    start = v.fold.map({n: f.val_start_day for n, f in folds.items()})
    v["unseen"] = [a in folds[f].unseen_assets for a, f in zip(v.asset_id, v.fold)]
    v["hist_days"] = np.where(v.unseen, v.day - start + 1, v.day + 1).astype(int)
    v["baseline_risk"] = baseline_predict(train).set_index("row_id").loc[v.row_id, "risk_7d"].to_numpy()
    return v


# ----------------------------------------------------------------------------- calibration metrics

def reliability_curve(pos, risk, n_bins: int = 10, strategy: str = "quantile") -> pd.DataFrame:
    risk, pos = np.asarray(risk, float), np.asarray(pos, float)
    if strategy == "quantile":
        edges = np.unique(np.quantile(risk, np.linspace(0, 1, n_bins + 1)))
    else:
        edges = np.linspace(0, 1, n_bins + 1)
    idx = np.clip(np.searchsorted(edges, risk, side="right") - 1, 0, len(edges) - 2)
    rows = []
    for b in range(len(edges) - 1):
        m = idx == b
        if m.any():
            rows.append({"lo": edges[b], "hi": edges[b + 1], "n": int(m.sum()), "n_pos": int(pos[m].sum()),
                         "mean_risk": float(risk[m].mean()), "observed_rate": float(pos[m].mean())})
    return pd.DataFrame(rows)


def calibration_metrics(pos, risk) -> dict:
    pos, risk = np.asarray(pos, int), np.asarray(risk, float)
    out = {"n": int(len(pos)), "n_pos": int(pos.sum()), "mean_risk": float(risk.mean()),
           "observed_rate": float(pos.mean()), "brier": float(np.mean((risk - pos) ** 2))}
    for strat in ("uniform", "quantile"):
        c = reliability_curve(pos, risk, 10, strat)
        out[f"ece_{strat}10"] = float((c.n * (c.mean_risk - c.observed_rate).abs()).sum() / c.n.sum())
    if 0 < pos.sum() < len(pos):
        out["log_loss"] = float(log_loss(pos, np.clip(risk, 1e-6, 1 - 1e-6), labels=[0, 1]))
        out["ap"] = float(average_precision_score(pos, risk))
    return out


def calibration_by_group(oof: pd.DataFrame, risk_col: str = "risk_7d") -> dict:
    groups = {"all": np.ones(len(oof), bool), "seen": ~oof.unseen.to_numpy(), "unseen": oof.unseen.to_numpy()}
    for lo, hi in HIST_BUCKETS:
        groups[f"unseen_hist_{lo}-{hi if hi < 10_000 else 'max'}"] = (oof.unseen & oof.hist_days.between(lo, hi)).to_numpy()
    return {g: calibration_metrics(oof.pos[m], oof[risk_col][m]) for g, m in groups.items() if m.any()}


# ----------------------------------------------------------------------------- failure episodes

def global_episodes(train: pd.DataFrame) -> pd.DataFrame:
    """All failure episodes in the training labels (see module docstring)."""
    t = train.sort_values(["asset_id", "day"])
    lab, aid, day = t[TARGET].to_numpy(), t.asset_id.to_numpy(), t.day.to_numpy()
    new = np.r_[True, (lab[1:] != lab[:-1]) | (aid[1:] != aid[:-1]) | (np.diff(day) != 1)]
    t = t.assign(_ep=np.cumsum(new))
    t = t[t[TARGET] != HEALTHY]
    ep = t.groupby("_ep").agg(asset_id=("asset_id", "first"), asset_type=("asset_type", "first"),
                              fault=(TARGET, "first"), start=("day", "min"), end=("day", "max"), n=("day", "size"))
    ep["failure_day"] = ep.end + 1
    return ep.reset_index(drop=True)


def evaluate_episodes(ep: pd.DataFrame, rows: pd.DataFrame, risk_col: str, start: int, end: int,
                      threshold: float = 0.5, ks=(5, 10)) -> pd.DataFrame:
    """Per-episode detection inside window [start, end). rows: all evaluated rows of the window
    (row_id, asset_id, day, pos, <risk_col>), one per asset and day."""
    r = rows[["asset_id", "day", "pos", risk_col]].copy()
    r["rank"] = r.groupby("day")[risk_col].rank(ascending=False, method="first")
    key = r.set_index(["asset_id", "day"])
    mine = ep[(ep.end >= start) & (ep.end < end)].copy()
    out = []
    for e in mine.itertuples():
        days = np.arange(max(e.start, start), e.end + 1)
        x = key.loc[[(e.asset_id, d) for d in days]]
        rec = {"asset_id": e.asset_id, "asset_type": e.asset_type, "fault": e.fault, "failure_day": e.failure_day,
               "rows_in_window": len(days), "complete": bool(e.n >= 7 and e.start >= start)}
        hit = days[(x[risk_col] >= threshold).to_numpy()]
        rec["detected"] = bool(len(hit))
        rec["lead_days"] = int(e.failure_day - hit.min()) if len(hit) else np.nan
        for k in ks:
            hk = days[(x["rank"] <= k).to_numpy()]
            rec[f"in_top{k}"] = bool(len(hk))
            rec[f"lead_top{k}"] = int(e.failure_day - hk.min()) if len(hk) else np.nan
        out.append(rec)
    return pd.DataFrame(out)


def daily_alert_metrics(rows: pd.DataFrame, risk_col: str, threshold: float = 0.5, ks=(5, 10)) -> dict:
    """Row-level operational metrics: recall@k (share of pre-failure rows in their day's top-k),
    precision@k, alerts and false alerts per day at a risk threshold."""
    r = rows[["day", "pos", risk_col]].copy()
    r["rank"] = r.groupby("day")[risk_col].rank(ascending=False, method="first")
    n_days, n_pos = r.day.nunique(), int(r.pos.sum())
    out = {"n_days": n_days, "n_pos_rows": n_pos}
    for k in ks:
        top = r[r["rank"] <= k]
        out[f"recall_at_{k}"] = float(top.pos.sum() / n_pos) if n_pos else None
        out[f"precision_at_{k}"] = float(top.pos.mean())
    a = r[r[risk_col] >= threshold]
    out[f"alerts_per_day@{threshold}"] = float(len(a) / n_days)
    out[f"false_alerts_per_day@{threshold}"] = float((~a.pos).sum() / n_days)
    out[f"alert_precision@{threshold}"] = float(a.pos.mean()) if len(a) else None
    return out


def summarize_episodes(e: pd.DataFrame, ks=(5, 10)) -> dict:
    if e.empty:
        return {"n_episodes": 0}
    comp = e[e.complete]
    s = {"n_episodes": int(len(e)), "n_complete": int(len(comp)), "detection_rate": float(e.detected.mean())}
    for k in ks:
        s[f"detection_rate_top{k}"] = float(e[f"in_top{k}"].mean())
    if len(comp):
        lead = comp.lead_days.dropna()
        s["complete_detection_rate"] = float(comp.detected.mean())
        s["median_lead_days_complete"] = float(lead.median()) if len(lead) else None
        s["share_complete_detected_3plus_days_early"] = float((comp.lead_days >= 3).mean())
    return s


# ----------------------------------------------------------------------------- cold start / maintenance age

def bucket(x, buckets, inclusive: bool = False):
    """Label each value with its bucket: [lo, hi] if inclusive else [lo, hi)."""
    x = np.asarray(x)
    out = np.full(len(x), None, dtype=object)
    for lo, hi in buckets:
        m = (x >= lo) & ((x <= hi) if inclusive else (x < hi))
        out[m] = f"{lo}-{hi if hi < 10_000 else 'max'}"
    return out


def dsr_hazard(train: pd.DataFrame) -> pd.DataFrame:
    """Observed share of pre-failure rows by days since repair (training labels only)."""
    b = bucket(train.days_since_repair.to_numpy(), DSR_BUCKETS)
    g = pd.DataFrame({"bucket": b, "pos": (train[TARGET] != HEALTHY).to_numpy()}).groupby("bucket", sort=False)
    out = g.pos.agg(n="size", rate="mean").reset_index()
    order = {f"{lo}-{hi if hi < 10_000 else 'max'}": i for i, (lo, hi) in enumerate(DSR_BUCKETS)}
    return out.sort_values("bucket", key=lambda s: s.map(order)).reset_index(drop=True)


def projected_cold_hazard(test_first_day: pd.DataFrame, hazard: pd.DataFrame, days: int = 14) -> float:
    """Label-free expectation of the pre-failure row rate for new assets over their first `days`
    days, projecting days_since_repair forward from the first observed day (no future rows used)
    and applying the training hazard by days-since-repair bucket."""
    rate = dict(zip(hazard.bucket, hazard.rate))
    proj = np.concatenate([test_first_day.days_since_repair.to_numpy() + d for d in range(days)])
    return float(np.mean([rate[b] for b in bucket(proj, DSR_BUCKETS)]))
