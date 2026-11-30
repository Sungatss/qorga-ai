"""Evidence for the engineer dashboard: real sensor values, references and
changes (causal, same rules as features), plus model drivers (LightGBM SHAP
contributions aggregated by sensor family). Output follows docs/ML_DESIGN.md §6."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .features import base_signals, build_features
from .schema import FAULT_CODES, TARGET
from .texts import FAULT_SIGNALS, SIGNALS, driver_family, status

REF_WINDOW, REF_LAG, REF_MIN = 60, 7, 7
TOP_PER_DATE = 20


def type_references(train: pd.DataFrame) -> dict:
    """Median raw value per (asset_type, signal) over training rows (fallback reference)."""
    ref = {}
    for t, g in train.groupby("asset_type"):
        for s, (col, *_rest) in SIGNALS.items():
            v = g[col].median()
            if pd.notna(v):
                ref[(t, s)] = float(v)
    return ref


# signals whose reference is load/ambient-adjusted via the NormModel residual
LOAD_ADJUSTED = {"bearing_temp": "bearing_temp_mean_c", "winding_temp": "winding_temp_mean_c",
                 "coupling_temp": "coupling_temp_c", "current": "current_ratio"}


def _at_reading_day(v: pd.Series, reading: pd.Series, key: pd.Series) -> pd.Series:
    """v on the day of the last available `reading` (today or up to 2 days back, matching the
    forward-fill of displayed values); NaN if v was missing on that day or no reading is that recent."""
    tmp = v.where(reading.notna()).mask(reading.notna() & v.isna(), np.inf)
    return tmp.groupby(key, sort=False).ffill(limit=2).replace(np.inf, np.nan)


def signal_evidence(hist: pd.DataFrame, type_ref: dict, norm=None) -> pd.DataFrame:
    """Per row of `hist` (any order), causal per-signal value / reference / change.
    With `norm`, temperatures and current are compared with the norm for today's
    load/ambient/rpm (+ the asset's own lagged offset), not with a raw median."""
    h = hist.sort_values(["asset_id", "day"], kind="stable")
    key = h["asset_id"]
    res = norm.add_residuals(base_signals(h)).loc[h.index] if norm is not None else None
    out = pd.DataFrame({"row_id": h["row_id"].to_numpy()}, index=h.index)
    out["hist_days"] = h.groupby(key, sort=False).cumcount() + 1
    for s, (col, *_rest) in SIGNALS.items():
        x = h[col].astype(float)
        g = x.groupby(key, sort=False)
        value = g.ffill(limit=2)
        last_obs = h["day"].where(x.notna()).groupby(key, sort=False).ffill()
        age = (h["day"] - last_obs).where(value.notna())
        mean3 = g.rolling(3, min_periods=1).mean().reset_index(level=0, drop=True)
        own = (g.shift(REF_LAG).groupby(key, sort=False).rolling(REF_WINDOW, min_periods=REF_MIN).median()
               .reset_index(level=0, drop=True))
        if res is not None and s in LOAD_ADJUSTED:
            tgt = LOAD_ADJUSTED[s]
            r = res[f"{tgt}_res"]
            # type norm at the operating point of the day the shown reading was taken (today, or the
            # last reading <= 2 days back), computed from load/ambient/rpm, not from the reading itself
            cond = pd.Series(norm.expected(res, tgt), index=h.index)
            expected = _at_reading_day(cond, x, key)
            out[f"{s}__ctx_load"] = _at_reading_day(h["load_pct"].astype(float), x, key)
            out[f"{s}__ctx_amb"] = _at_reading_day(h["ambient_temp_c"].astype(float), x, key)
            off = (r.groupby(key, sort=False).shift(REF_LAG).groupby(key, sort=False)
                   .rolling(REF_WINDOW, min_periods=REF_MIN).median().reset_index(level=0, drop=True))
            ref_ratio = expected + off.fillna(0)
            ref = ref_ratio * h["nominal_current_a"] if s == "current" else ref_ratio
            src = np.where(off.notna(), "own_load", "type_load")
            src = np.where(ref.isna(), "none", src)
        else:
            tref = h["asset_type"].astype(str).map({t: type_ref.get((t, s), np.nan) for t in h["asset_type"].unique()})
            ref = own.fillna(tref.astype(float))
            src = np.where(own.notna(), "own", np.where(tref.notna(), "type", "none"))
        out[f"{s}__value"] = value
        out[f"{s}__reference"] = ref
        out[f"{s}__ref_source"] = src
        out[f"{s}__change_pct"] = (value - ref) / ref.abs().replace(0, np.nan) * 100
        out[f"{s}__delta_7d"] = mean3 - mean3.groupby(key, sort=False).shift(7)
        out[f"{s}__age_days"] = age
    return out


def evidence_long(sig: pd.DataFrame, fault_by_row: pd.Series, top_n: int = 3) -> pd.DataFrame:
    """Fault-relevant signals per row, ranked by |change vs reference|; absent sensors skipped."""
    recs = []
    s = sig.set_index("row_id")
    for rid, fault in fault_by_row.items():
        r = s.loc[rid]
        cands = []
        for sg in FAULT_SIGNALS[fault]:
            v = r[f"{sg}__value"]
            if pd.isna(v):
                continue
            cands.append({"row_id": rid, "signal": sg, "value": float(v), "reference": float(r[f"{sg}__reference"]),
                          "ref_source": r[f"{sg}__ref_source"], "change_pct": float(r[f"{sg}__change_pct"]),
                          "delta_7d": float(r[f"{sg}__delta_7d"]), "unit": SIGNALS[sg][1],
                          "age_days": float(r[f"{sg}__age_days"]),
                          "load_pct": float(r.get(f"{sg}__ctx_load", np.nan)),
                          "ambient_temp_c": float(r.get(f"{sg}__ctx_amb", np.nan))})
        cands.sort(key=lambda e: -abs(e["change_pct"]) if e["change_pct"] == e["change_pct"] else 0)
        for i, e in enumerate(cands[:top_n], 1):
            recs.append({**e, "rank": i})
    return pd.DataFrame(recs)


def model_drivers(model, feats: pd.DataFrame, top_n: int = 3) -> pd.DataFrame:
    """Top sensor families pushing the LightGBM risk score up, per row (SHAP sums)."""
    if model.risk is None:
        return pd.DataFrame(columns=["row_id", "rank", "family", "contribution"])
    contrib = model.risk.predict(feats[model.features], pred_contrib=True)[:, :-1]
    fam = pd.Series([driver_family(f) for f in model.features])
    agg = pd.DataFrame(contrib, columns=model.features).T.groupby(fam.values).sum().T
    recs = []
    for rid, row in zip(feats["row_id"].to_numpy(), agg.to_numpy()):
        order = np.argsort(-row)
        for rank, j in enumerate([j for j in order if row[j] > 0][:top_n], 1):
            recs.append({"row_id": rid, "rank": rank, "family": agg.columns[j], "contribution": float(row[j])})
    return pd.DataFrame(recs)


def build_dashboard_data(model, hist: pd.DataFrame, pred: pd.DataFrame, meta: pd.DataFrame, type_ref: dict,
                         known_assets: set, top_per_date: int = TOP_PER_DATE):
    """pred: model output (row_id, risk_7d, p_*). meta: rows with row_id, asset_id, asset_type, workshop, date.
    Returns (scored, evidence, drivers)."""
    p = pred.set_index("row_id")
    m = meta.set_index("row_id").loc[p.index]
    probs = p[[f"p_{c}" for c in FAULT_CODES]].to_numpy()
    sig = signal_evidence(hist, type_ref, model.norm)
    hd = sig.set_index("row_id").loc[p.index, "hist_days"]
    scored = pd.DataFrame({
        "row_id": p.index, "asset_id": m.asset_id.values, "asset_type": m.asset_type.values,
        "workshop": m.workshop.values, "date": pd.to_datetime(m.date.values), "risk_7d": p.risk_7d.values,
        "fault_type": np.asarray(FAULT_CODES, dtype=object)[probs.argmax(axis=1)],
        **{f"p_{c}": p[f"p_{c}"].values for c in FAULT_CODES},
        "is_new_asset": ~m.asset_id.isin(known_assets).values, "hist_days": hd.values,
    })
    scored["status"] = [status(r) for r in scored.risk_7d]
    scored["rank_in_date"] = scored.groupby("date").risk_7d.rank(ascending=False, method="first").astype(int)
    top = scored[scored.rank_in_date <= top_per_date]
    evidence = evidence_long(sig[sig.row_id.isin(set(top.row_id))], top.set_index("row_id").fault_type)
    feats = build_features(hist, model.norm)
    drivers = model_drivers(model, feats[feats.row_id.isin(set(top.row_id))])
    return scored, evidence, drivers


# ---- persisted reference statistics (audit M2: each view uses its own model's training-only refs)

def save_references(type_ref: dict, path: Path) -> None:
    Path(path).write_text(json.dumps({f"{t}|{s}": v for (t, s), v in type_ref.items()}, indent=1))


def load_references(path: Path) -> dict:
    return {tuple(k.split("|")): v for k, v in json.loads(Path(path).read_text()).items()}


def chart_series(hist: pd.DataFrame, asset_id: str, last_day: int, type_ref: dict, norm,
                 history_start: int = -1) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rows of one asset with history_start <= day <= last_day and their causal references.
    `type_ref` and `norm` must belong to the model of the view being shown."""
    h = hist[(hist.asset_id == asset_id) & (hist.day <= last_day) & (hist.day >= history_start)].sort_values("day")
    sig = signal_evidence(h, type_ref, norm).set_index("row_id").loc[h.row_id]
    return h, sig


# ---- validation reliability for dashboard wording (out-of-fold predictions only)

def reliability_summary(val_pred: pd.DataFrame, train: pd.DataFrame, folds, use_folds=None) -> dict:
    """Observed 7-day failure rate per priority band and in the cold-start subgroup (first 14 days
    of held-out assets), from out-of-fold CV predictions. use_folds: restrict to these fold names."""
    from .texts import HIGH, MEDIUM
    from .validation import scopes
    lab = train.set_index("row_id")
    vp = val_pred if use_folds is None else val_pred[val_pred.fold.isin(use_folds)]
    y = (lab.loc[vp.row_id, TARGET] != "healthy").to_numpy()
    r = vp.risk_7d.to_numpy()
    bands = {}
    for name, lo, hi in [("low", 0, MEDIUM), ("medium", MEDIUM, HIGH), ("high", HIGH, 1.01)]:
        m = (r >= lo) & (r < hi)
        bands[name] = {"n": int(m.sum()), "observed_rate": float(y[m].mean()) if m.any() else None}
    cold_ids = set()
    for f in folds:
        if use_folds is None or f.name in use_folds:
            cold_ids |= set(train.row_id[scopes(train, f)["unseen_cold14"]])
    cm = vp.row_id.isin(cold_ids).to_numpy()
    return {"bands": bands, "share_of_failures_below_medium": float((r[y] < MEDIUM).mean()),
            "cold14": {"n": int(cm.sum()), "n_pos": int(y[cm].sum()), "mean_risk": float(r[cm].mean()),
                       "pos_rate": float(y[cm].mean())},
            "folds": sorted(set(vp.fold))}
