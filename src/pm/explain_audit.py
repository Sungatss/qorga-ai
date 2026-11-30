"""Independent audit of dashboard explanations.

Recomputes every displayed number from raw sensor rows with day <= t by a simple per-asset loop
(deliberately a different code path from the vectorised pm.explain), checks that SHAP drivers are
attributed to the LightGBM component, and scans rendered RU/KZ text for certainty language.
Equality with the stored evidence shows that values, references and trends use only data available
at prediction time and only reference statistics of the view's own model."""
import numpy as np
import pandas as pd

from .explain import LOAD_ADJUSTED, REF_LAG, REF_MIN, REF_WINDOW
from .features import NORM_INPUTS

assert NORM_INPUTS == ["load_pct", "ambient_temp_c", "rpm_ratio"]  # column order used in _expected
from .texts import FAULT_SIGNALS, SIGNALS, driver_family, render_explanation

# Phrases that would state certainty (or the pre-audit all-clear wording). Checked after removing
# the explicitly negated forms that the templates use on purpose.
FORBIDDEN = {
    "ru": ["не ожидается", "ожидаемая неисправность", "гарантирует", "гарантированно", "точно ", "обязательно",
           "неизбежн", "откажет"],
    "kk": ["күтілмейді", "күтілетін ақау", "кепілдік береді", "міндетті түрде", "сөзсіз"],
}
ALLOWED_NEGATIONS = {"ru": ["не гарантирует"], "kk": ["кепілдік бермейді"]}
CONDITIONAL = {"ru": "Если отказ произойдёт", "kk": "Істен шығу болса"}
STALE = {"ru": "дн. назад", "kk": "күн бұрын"}


def _expected(norm, asset_type, target, rows):
    coef = norm.coef.get((asset_type, target))
    if coef is None:
        return np.full(len(rows), np.nan)
    X = np.column_stack([np.ones(len(rows)), rows["load_pct"], rows["ambient_temp_c"],
                         rows["rpm"] / rows["nominal_rpm"]])
    return X @ np.asarray(coef)


def recompute(rec: dict, x: pd.DataFrame, type_ref: dict, norm) -> dict:
    """Brute-force value/reference/delta for one evidence record. x: the asset's rows visible to
    the view (day >= history start), sorted by day, ALL days; only rows <= t are read."""
    t = int(rec["day"])
    col = SIGNALS[rec["signal"]][0]
    past = x[x.day <= t]
    raw = past.set_index("day")[col]
    # value: today's reading, else the last reading within 2 days
    obs = raw.dropna()
    obs = obs[obs.index >= t - 2]
    value, age = (float(obs.iloc[-1]), int(t - obs.index[-1])) if len(obs) else (np.nan, np.nan)
    # 7-day change of the 3-row mean
    def mean3(d):
        w = raw[(raw.index >= d - 2) & (raw.index <= d)].dropna()
        return w.mean() if len(w) else np.nan
    delta = mean3(t) - mean3(t - 7) if (t - 7) in raw.index else np.nan
    # reference
    win = past[(past.day >= t - REF_LAG - REF_WINDOW + 1) & (past.day <= t - REF_LAG)]
    atype = str(x.asset_type.iloc[0])
    load = amb = np.nan
    if rec["signal"] in LOAD_ADJUSTED:
        tgt = LOAD_ADJUSTED[rec["signal"]]
        cur = past[past.day == (t - age if age == age else t)]   # operating point of the reading's day
        load, amb = float(cur["load_pct"].iloc[0]), float(cur["ambient_temp_c"].iloc[0])
        def target(rows):
            return (rows["current_a"] / rows["nominal_current_a"]).to_numpy() if tgt == "current_ratio" \
                else rows[tgt].to_numpy(dtype=float)
        exp_t = _expected(norm, atype, tgt, cur)[0]
        res = target(win) - _expected(norm, atype, tgt, win)
        res = res[~np.isnan(res)]
        off = float(np.median(res)) if len(res) >= REF_MIN else np.nan
        ref = (exp_t + (0.0 if np.isnan(off) else off)) if age == age else np.nan
        if tgt == "current_ratio":
            ref *= float(cur["nominal_current_a"].iloc[0])
        src = "none" if np.isnan(ref) else ("own_load" if not np.isnan(off) else "type_load")
    else:
        w = win[col].dropna()
        if len(w) >= REF_MIN:
            ref, src = float(w.median()), "own"
        else:
            ref = type_ref.get((atype, rec["signal"]), np.nan)
            src = "type" if ref == ref else "none"
    return {"value": value, "age_days": age, "delta_7d": delta, "reference": ref, "ref_source": src,
            "load_pct": load, "ambient_temp_c": amb}


def audit_evidence(evidence: pd.DataFrame, hist: pd.DataFrame, type_ref: dict, norm,
                   history_start: dict | None = None, tol: float = 1e-6) -> dict:
    history_start = history_start or {}
    meta = hist.set_index("row_id")[["asset_id", "day"]]
    by_asset = {a: g.sort_values("day") for a, g in hist.groupby("asset_id")}
    mism = {k: 0 for k in ("value", "age_days", "delta_7d", "reference", "ref_source", "change_pct",
                           "load_pct", "ambient_temp_c")}
    examples, n = [], 0
    for rec in evidence.to_dict("records"):
        a, t = meta.loc[rec["row_id"], "asset_id"], int(meta.loc[rec["row_id"], "day"])
        x = by_asset[a]
        x = x[x.day >= history_start.get(a, -1)]
        exp = recompute({**rec, "day": t}, x, type_ref, norm)
        n += 1
        for k in ("value", "age_days", "delta_7d", "reference") + (
                ("load_pct", "ambient_temp_c") if rec["signal"] in LOAD_ADJUSTED else ()):
            u, v = rec[k], exp[k]
            bad = (np.isnan(u) != np.isnan(v)) or (not np.isnan(u) and abs(u - v) > tol * max(1.0, abs(v)))
            if bad:
                mism[k] += 1
                if len(examples) < 5:
                    examples.append({"row_id": rec["row_id"], "signal": rec["signal"], "field": k, "stored": u, "recomputed": v})
        mism["ref_source"] += rec["ref_source"] != exp["ref_source"]
        cp = (exp["value"] - exp["reference"]) / abs(exp["reference"]) * 100 if exp["reference"] else np.nan
        mism["change_pct"] += bool(not np.isnan(cp) and abs(rec["change_pct"] - cp) > 1e-4 * max(1, abs(cp)))
    return {"n_records": n, "mismatches": mism, "examples": examples}


def audit_drivers(model, feats: pd.DataFrame, drivers: pd.DataFrame, tol: float = 1e-6) -> dict:
    """SHAP rows must sum to the LightGBM component's raw score (attribution to that component), and
    stored family contributions must equal independently grouped per-feature SHAP sums."""
    rows = feats[feats.row_id.isin(set(drivers.row_id))]
    X = rows[model.features]
    contrib = model.risk.predict(X, pred_contrib=True)
    raw = model.risk.predict(X, raw_score=True)
    sum_err = float(np.abs(contrib.sum(axis=1) - raw).max())
    fam = np.array([driver_family(f) for f in model.features])
    stored = drivers.set_index(["row_id", "family"]).contribution
    bad = 0
    for rid, c in zip(rows.row_id, contrib[:, :-1]):
        sums = pd.Series(c).groupby(fam).sum()
        for f, v in stored.loc[rid].items():
            bad += abs(sums[f] - v) > tol
    ens = model.risk_score(X, rows.get("hist_days"))
    return {"n_rows": len(rows), "shap_sum_vs_lgbm_raw_max_err": sum_err, "family_mismatches": int(bad),
            "max_abs_diff_ensemble_vs_lgbm_prob": float(np.abs(ens - model.risk.predict(X)).max())}


def audit_texts(scored: pd.DataFrame, evidence: pd.DataFrame, drivers: pd.DataFrame, rel: dict | None,
                top_k: int = 10) -> dict:
    """Render every top-k explanation in RU and KZ and check the wording rules."""
    ev = {k: g.sort_values("rank").to_dict("records") for k, g in evidence.groupby("row_id")}
    dr = {k: g.sort_values("rank").family.tolist() for k, g in drivers.groupby("row_id")}
    bands = (rel or {}).get("bands", {})
    cold = (rel or {}).get("cold14")
    issues = {"forbidden": 0, "missing_conditional": 0, "stale_not_disclosed": 0, "short_history_no_warning": 0,
              "missing_lightgbm_label": 0, "fault_signal_not_relevant": 0}
    examples, n = [], 0
    for row in scored[scored.rank_in_date <= top_k].to_dict("records"):
        e, d = ev.get(row["row_id"], []), dr.get(row["row_id"], [])
        for rec in e:
            issues["fault_signal_not_relevant"] += rec["signal"] not in FAULT_SIGNALS[row["fault_type"]]
        for lang in ("ru", "kk"):
            n += 1
            lines = render_explanation(row, e, d, lang, bands.get(row["status"]), cold)
            text = " ".join(lines)
            low = text.lower()
            for neg in ALLOWED_NEGATIONS[lang]:
                low = low.replace(neg.lower(), "")
            hits = [p for p in FORBIDDEN[lang] if p.lower() in low]
            if hits:
                issues["forbidden"] += 1
                if len(examples) < 5:
                    examples.append({"row_id": row["row_id"], "lang": lang, "phrases": hits})
            issues["missing_conditional"] += CONDITIONAL[lang] not in text
            for rec, line in zip(e, [ln for ln in lines if ln.startswith("- ")]):
                if rec["age_days"] and rec["age_days"] == rec["age_days"] and STALE[lang] not in line:
                    issues["stale_not_disclosed"] += 1
            if row["hist_days"] < 30 and "⚠" not in lines[0]:
                issues["short_history_no_warning"] += 1
            if d and "LightGBM" not in text:
                issues["missing_lightgbm_label"] += 1
    return {"n_rendered": n, "issues": issues, "examples": examples,
            "n_stale_records": int((evidence.age_days.fillna(0) > 0).sum())}
