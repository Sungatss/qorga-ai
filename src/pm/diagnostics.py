"""Validation diagnostics beyond the two official metrics: probability reliability,
episode-level detection and asset-clustered bootstrap uncertainty for AP.
All functions take out-of-fold predictions and known validation labels only."""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from .schema import HEALTHY

RELIABILITY_BINS = (0.0, 0.05, 0.2, 0.5, 1.0000001)


def reliability(y_pos: np.ndarray, risk: np.ndarray, bins=RELIABILITY_BINS) -> dict:
    """Observed failure rate per predicted-risk band, Brier score and expected calibration error."""
    y_pos, risk = np.asarray(y_pos, float), np.asarray(risk, float)
    idx = np.digitize(risk, bins[1:-1])
    table, ece = [], 0.0
    for b in range(len(bins) - 1):
        m = idx == b
        if m.sum() == 0:
            table.append({"band": f"[{bins[b]:.2f},{min(bins[b + 1], 1):.2f})", "n": 0})
            continue
        mr, pr = float(risk[m].mean()), float(y_pos[m].mean())
        ece += m.mean() * abs(mr - pr)
        table.append({"band": f"[{bins[b]:.2f},{min(bins[b + 1], 1):.2f})", "n": int(m.sum()),
                      "n_pos": int(y_pos[m].sum()), "mean_risk": round(mr, 4), "observed_rate": round(pr, 4)})
    return {"bands": table, "brier": round(float(np.mean((risk - y_pos) ** 2)), 5), "ece": round(float(ece), 4),
            "recall_at_0.5": round(float((risk[y_pos == 1] >= 0.5).mean()), 4) if y_pos.sum() else None,
            "mean_risk": round(float(risk.mean()), 4), "pos_rate": round(float(y_pos.mean()), 4)}


def episodes(rows: pd.DataFrame) -> pd.DataFrame:
    """Contiguous runs of the same fault label per asset (rows: asset_id, day, fault_7d)."""
    r = rows.sort_values(["asset_id", "day"])
    lab = r["fault_7d"].to_numpy()
    new = np.r_[True, (lab[1:] != lab[:-1]) | (r.asset_id.to_numpy()[1:] != r.asset_id.to_numpy()[:-1])
                | (np.diff(r.day.to_numpy()) != 1)]
    r = r.assign(ep=np.cumsum(new))
    r = r[r.fault_7d != HEALTHY]
    return r.groupby("ep").agg(asset_id=("asset_id", "first"), fault=("fault_7d", "first"),
                               start=("day", "min"), end=("day", "max"), n=("day", "size")).reset_index(drop=True)


def episode_detection(rows: pd.DataFrame, risk: pd.Series, threshold: float = 0.5, top_k: int = 10) -> dict:
    """rows: asset_id, day, fault_7d, row_id for the evaluated window; risk indexed by row_id.
    An episode is detected if any of its rows has risk >= threshold (resp. is in its day's top-k).
    Lead = days from first detection to the failure day (episode end + 1)."""
    r = rows.assign(risk=risk.loc[rows.row_id].to_numpy())
    r["rank"] = r.groupby("day").risk.rank(ascending=False, method="first")
    eps = episodes(r)
    det_t, det_k, leads = [], [], []
    for e in eps.itertuples():
        x = r[(r.asset_id == e.asset_id) & (r.day >= e.start) & (r.day <= e.end)]
        hit = x[x.risk >= threshold]
        det_t.append(len(hit) > 0)
        det_k.append(bool((x["rank"] <= top_k).any()))
        if len(hit):
            leads.append(int(e.end + 1 - hit.day.min()))
    return {"n_episodes": len(eps), f"detected_at_{threshold}": round(float(np.mean(det_t)), 4) if len(eps) else None,
            f"detected_in_top{top_k}": round(float(np.mean(det_k)), 4) if len(eps) else None,
            "median_lead_days": float(np.median(leads)) if leads else None}


def bootstrap_ap(y_pos, risk_model, risk_base, groups, n: int = 500, seed: int = 0) -> dict:
    """Paired bootstrap resampling whole assets (clusters). Returns 95% intervals for model AP,
    baseline AP and their difference. Ignores model-selection optimism and future shift."""
    y_pos, rm, rb, g = (np.asarray(a) for a in (y_pos, risk_model, risk_base, groups))
    uniq = np.unique(g)
    idx_by = {a: np.flatnonzero(g == a) for a in uniq}
    rng = np.random.default_rng(seed)
    am, ab, ad = [], [], []
    for _ in range(n):
        idx = np.concatenate([idx_by[a] for a in rng.choice(uniq, len(uniq), replace=True)])
        if y_pos[idx].sum() == 0:
            continue
        m, b = average_precision_score(y_pos[idx], rm[idx]), average_precision_score(y_pos[idx], rb[idx])
        am.append(m), ab.append(b), ad.append(m - b)
    q = lambda v: [round(float(np.percentile(v, 2.5)), 4), round(float(np.percentile(v, 97.5)), 4)]  # noqa: E731
    return {"n_boot": len(am), "ap_model_ci95": q(am), "ap_baseline_ci95": q(ab), "ap_diff_ci95": q(ad)}
