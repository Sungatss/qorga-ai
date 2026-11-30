"""Risk (binary) and fault-type (7-class) models.

Early stopping ("probe") uses an inner time split carved from the outer
*training* rows only: inner-fit = days < end-INNER_VAL_DAYS-7, inner-ES = the
last INNER_VAL_DAYS days. The final model is refit on all outer-training rows
with the probed number of rounds (x1.1, capped at the configured maximum).
Validation/test rows are never used for fitting or early stopping.

Default (fixed) path: during the probe, the NormModel, the features and the
fault class weights are fit on inner-fit rows only; the final refit rebuilds
them on all outer-training rows.
Legacy path (`legacy_es=True`, used by every variant logged before audit fix M1):
probe on features/weights fit on all outer-training rows, rounds x1.1 uncapped.
Kept verbatim so the promoted champion `ens_e` stays exactly reproducible.

Risk learner: LightGBM, CatBoost, or their probability average ("ensemble").
Probability averaging is row-wise, so causality is preserved (a rank average
would make a row's score depend on other, possibly future, rows).
"""
import time
from dataclasses import asdict, dataclass, field

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd

from .features import FEATURE_SET, NormModel, base_signals, build_features, feature_columns, select_features
from .schema import FAULT_CODES, HEALTHY, HORIZON_DAYS, TARGET

RISK_PARAMS = dict(objective="binary", metric="average_precision", learning_rate=0.03, num_leaves=31,
                   min_child_samples=40, feature_fraction=0.7, bagging_fraction=0.8, bagging_freq=1,
                   lambda_l2=1.0, verbose=-1, seed=42, num_threads=8, deterministic=True,
                   force_col_wise=True)
FAULT_PARAMS = dict(objective="multiclass", num_class=len(FAULT_CODES), metric="multi_logloss",
                    learning_rate=0.05, num_leaves=15, min_child_samples=10, feature_fraction=0.7,
                    bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0, verbose=-1, seed=42,
                    num_threads=8, deterministic=True, force_col_wise=True)
CATBOOST_PARAMS = dict(iterations=3000, learning_rate=0.05, depth=6, l2_leaf_reg=3.0, eval_metric="PRAUC",
                       random_seed=42, thread_count=8, verbose=False, allow_writing_files=False)
ET_PARAMS = dict(n_estimators=200, max_depth=16, min_samples_leaf=10, n_jobs=1, random_state=42)
MLP_PARAMS = dict(hidden_layer_sizes=(64, 32), alpha=1.0, max_iter=40, early_stopping=False, random_state=42)
MAX_ROUNDS, ES_ROUNDS, INNER_VAL_DAYS, MIN_ROUNDS = 3000, 150, 40, 50


@dataclass(frozen=True)
class ModelConfig:
    name: str = "lgbm_v1"
    risk_model: str = "lgbm"              # lgbm | catboost | ensemble
    risk_es_metric: str = "average_precision"
    risk_max_rounds: int | None = None    # cap on probe AND final rounds (None => MAX_ROUNDS); legacy: probe only
    fault_max_rounds: int | None = None   # same semantics for the fault model
    drop: tuple = ()                      # feature groups / 'sig:<substr>' / 'col:<name>' to exclude
    ens_weight_lgbm: float = 0.5
    cold_start_every: int = 0             # >0: cold-start augmentation (copies whose history starts later)
    cold_start_window: int = 35
    legacy_es: bool = False               # True = pre-audit probe behaviour (see module docstring)
    aug_weight: float = 1.0               # sample weight of augmented rows in the risk model
    aug_for_fault: bool = True            # also train the fault model on augmented positives
    cold_model: bool = False              # separate LightGBM risk model for rows with hist_days <= cold_hist_days
    cold_hist_days: int = 30
    drop_warmup_days: int = 0             # exclude outer-training rows with hist_days < N (not augmented rows)
    ens_weight_et: float = 0.0            # ExtraTrees auxiliary weight in risk_score (0 = disabled)
    ens_weight_mlp: float = 0.0           # MLP auxiliary weight in risk_score (0 = disabled)


def cold_start_augment(train_rows: pd.DataFrame, norm: NormModel, every: int, window: int,
                       starts=None) -> pd.DataFrame | None:
    """Training-time augmentation for assets without history (like Workshop_5 in test).
    For start days s (default every, 2*every, ...): rebuild features of all training assets as
    if observation began on day s, and keep their first `window` days. Features stay causal
    (computed from rows s..t only); labels are the real training labels of those rows."""
    base = train_rows.drop(columns=[TARGET])
    end = int(base["day"].max()) + 1
    parts = []
    for s in (starts if starts is not None else range(every, end - 14, every)):
        sub = base[base["day"] >= s]
        if sub.empty:
            continue
        f = build_features(sub, norm)
        parts.append(f[(sub.loc[f.index, "day"] < s + window).to_numpy()])
    return pd.concat(parts) if parts else None


# ----------------------------------------------------------------------------- legacy path (verbatim)

def _inner_split(day):
    end = int(day.max()) + 1
    es = (day >= end - INNER_VAL_DAYS).to_numpy()
    fit = (day < end - INNER_VAL_DAYS - HORIZON_DAYS).to_numpy()
    return fit, es


def _fit_es(params, X, y, day, w=None, max_rounds=None):
    max_rounds = max_rounds or MAX_ROUNDS
    fit, es = _inner_split(day)
    d_fit = lgb.Dataset(X[fit], y[fit], weight=None if w is None else w[fit])
    d_es = lgb.Dataset(X[es], y[es], weight=None if w is None else w[es], reference=d_fit)
    probe = lgb.train(params, d_fit, max_rounds, valid_sets=[d_es],
                      callbacks=[lgb.early_stopping(ES_ROUNDS, verbose=False)])
    rounds = max(int(probe.best_iteration * 1.1), 50)
    return lgb.train(params, lgb.Dataset(X, y, weight=w), rounds), rounds


def _cat_frame(X):
    Xc = X.copy()
    for c in Xc.columns:
        if isinstance(Xc[c].dtype, pd.CategoricalDtype):
            Xc[c] = Xc[c].astype(str)
    return Xc


def _cat_cols(X):
    return [c for c in X.columns if isinstance(X[c].dtype, pd.CategoricalDtype)]


def _fit_catboost(X, y, day):
    from catboost import CatBoostClassifier, Pool
    cat = _cat_cols(X)
    Xc = _cat_frame(X)
    fit, es = _inner_split(day)
    probe = CatBoostClassifier(**CATBOOST_PARAMS, od_type="Iter", od_wait=ES_ROUNDS)
    probe.fit(Pool(Xc[fit], y[fit], cat_features=cat), eval_set=Pool(Xc[es], y[es], cat_features=cat),
              use_best_model=True)
    rounds = max(int(probe.get_best_iteration() * 1.1), 50)
    params = {**CATBOOST_PARAMS, "iterations": rounds}
    model = CatBoostClassifier(**params)
    model.fit(Pool(Xc, y, cat_features=cat))
    return model, rounds


def _catboost_predict(model, X):
    return model.predict_proba(_cat_frame(X))[:, 1]


def balanced_weights(y: np.ndarray, reference: np.ndarray | None = None) -> np.ndarray:
    """Per-row class weights n/(k*count_c); counts come from `reference` labels (default: y)."""
    ref = y if reference is None else reference
    counts = np.bincount(ref, minlength=len(FAULT_CODES)).astype(float)
    return (len(ref) / (len(FAULT_CODES) * np.maximum(counts, 1)))[y]


# ----------------------------------------------------------------------------- fixed path helpers

def _final_rounds(best: int, cap: int) -> int:
    return int(min(max(int(best * 1.1), MIN_ROUNDS), cap))


def _probe_lgb(params, d_fit, d_es, cap):
    probe = lgb.train(params, d_fit, cap, valid_sets=[d_es], callbacks=[lgb.early_stopping(ES_ROUNDS, verbose=False)])
    return probe.best_iteration


def _probe_catboost(Xf, yf, wf, Xe, ye, cap):
    from catboost import CatBoostClassifier, Pool
    cat = _cat_cols(Xf)
    probe = CatBoostClassifier(**{**CATBOOST_PARAMS, "iterations": cap}, od_type="Iter", od_wait=ES_ROUNDS)
    probe.fit(Pool(_cat_frame(Xf), yf, weight=wf, cat_features=cat),
              eval_set=Pool(_cat_frame(Xe), ye, cat_features=cat), use_best_model=True)
    return probe.get_best_iteration()


def _fit_catboost_final(X, y, w, rounds):
    from catboost import CatBoostClassifier, Pool
    m = CatBoostClassifier(**{**CATBOOST_PARAMS, "iterations": rounds})
    m.fit(Pool(_cat_frame(X), y, weight=w, cat_features=_cat_cols(X)))
    return m


def _numeric_design(X: pd.DataFrame, cat_cols: list[str], columns: list[str] | None = None) -> pd.DataFrame:
    Xn = pd.get_dummies(X, columns=cat_cols, dtype=float)
    if columns is not None:
        Xn = Xn.reindex(columns=columns, fill_value=0.0)
    return Xn


def _fit_et(Xn: pd.DataFrame, y: np.ndarray, w: np.ndarray):
    from sklearn.ensemble import ExtraTreesClassifier
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline
    pipe = make_pipeline(SimpleImputer(strategy="median"), ExtraTreesClassifier(**ET_PARAMS))
    pipe.fit(Xn, y, extratreesclassifier__sample_weight=w)
    return pipe


def _fit_mlp(Xn: pd.DataFrame, y: np.ndarray):
    from sklearn.impute import SimpleImputer
    from sklearn.neural_network import MLPClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    pipe = make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                         StandardScaler(), MLPClassifier(**MLP_PARAMS))
    pipe.fit(Xn, y)
    return pipe


@dataclass
class _Design:
    """Labelled design rows. row_id may repeat (augmented copies)."""
    X: pd.DataFrame
    y: np.ndarray        # fault_7d strings
    day: np.ndarray
    hist: np.ndarray
    aug: np.ndarray      # bool

    def sel(self, m):
        return _Design(self.X[m].reset_index(drop=True), self.y[m], self.day[m], self.hist[m], self.aug[m])

    @property
    def y_risk(self):
        return (self.y != HEALTHY).astype(int)

    @property
    def y_fault(self):
        return pd.Series(self.y).map({c: i for i, c in enumerate(FAULT_CODES)}).to_numpy()


def _design(train_rows, feats, cols, aug_feats=None) -> _Design:
    lab = train_rows.set_index("row_id")
    parts = [feats.assign(_aug=False)] + ([aug_feats.assign(_aug=True)] if aug_feats is not None else [])
    f = pd.concat(parts, ignore_index=True)
    meta = lab.loc[f["row_id"], [TARGET, "day"]]
    return _Design(f[cols], meta[TARGET].to_numpy(), meta["day"].to_numpy(), f["hist_days"].to_numpy(),
                   f["_aug"].to_numpy())


def _main_mask(d: _Design, cfg: ModelConfig):
    use_aug = cfg.cold_start_every and not cfg.cold_model
    m = ~d.aug & (d.hist >= cfg.drop_warmup_days)
    return m | (d.aug & bool(use_aug))


def _risk_weights(d: _Design, cfg: ModelConfig):
    return np.where(d.aug, cfg.aug_weight, 1.0)


def _fault_mask(d: _Design, cfg: ModelConfig):
    use_aug = cfg.cold_start_every and not cfg.cold_model and cfg.aug_for_fault
    return (d.y != HEALTHY) & (~d.aug | bool(use_aug))


def _cold_mask(d: _Design, cfg: ModelConfig):
    return d.hist <= cfg.cold_hist_days


@dataclass
class PMModel:
    norm: NormModel
    risk: lgb.Booster | None
    fault: lgb.Booster
    features: list
    info: dict = field(default_factory=dict)
    # Added after v1; class-level defaults keep older pickles loadable (None => v1 behaviour).
    risk_cb: object = None
    config: ModelConfig | None = None
    fault_features: list | None = None
    risk_cold: object = None
    risk_et: object = None
    risk_mlp: object = None
    aux_cat_cols: list | None = None
    aux_num_cols: list | None = None

    @classmethod
    def fit(cls, train_rows: pd.DataFrame, feats: pd.DataFrame | None = None,
            norm: NormModel | None = None, config: ModelConfig | None = None) -> "PMModel":
        """train_rows: prepared rows with TARGET. feats: precomputed features for exactly
        these rows (computed causally on the allowed history); built here if None."""
        config = config or ModelConfig()
        if config.legacy_es:
            return cls._fit_legacy(train_rows, feats, norm, config)
        return cls._fit_fixed(train_rows, feats, norm, config)

    # ---- legacy (pre-audit) path: kept verbatim for reproducibility of logged variants / champion
    @classmethod
    def _fit_legacy(cls, train_rows, feats, norm, config):
        t0 = time.perf_counter()
        norm = norm or NormModel.fit(base_signals(train_rows))
        if feats is None:
            feats = build_features(train_rows, norm)
        n_orig = len(feats)
        if config.cold_start_every:
            aug = cold_start_augment(train_rows, norm, config.cold_start_every, config.cold_start_window)
            if aug is not None:
                feats = pd.concat([feats, aug], ignore_index=True)
        feats = feats.set_index("row_id")
        rows = train_rows.set_index("row_id").loc[feats.index]
        cols = select_features(feature_columns(feats.reset_index()), config.drop)
        X, day = feats[cols], rows["day"]
        y_risk = (rows[TARGET] != HEALTHY).astype(int).to_numpy()
        info = {"feature_set": FEATURE_SET, "config": asdict(config), "n_features": len(cols),
                "n_train_rows": len(X), "n_augmented_rows": len(X) - n_orig, "n_pos": int(y_risk.sum())}
        risk = risk_cb = None
        if config.risk_model in ("lgbm", "ensemble"):
            params = {**RISK_PARAMS, "metric": config.risk_es_metric}
            risk, info["risk_rounds"] = _fit_es(params, X, y_risk, day, max_rounds=config.risk_max_rounds)
        if config.risk_model in ("catboost", "ensemble"):
            risk_cb, info["catboost_rounds"] = _fit_catboost(X, y_risk, day)
        pos = y_risk == 1
        y_fault = rows.loc[pos, TARGET].map({c: i for i, c in enumerate(FAULT_CODES)}).to_numpy()
        fault, info["fault_rounds"] = _fit_es(FAULT_PARAMS, X[pos], y_fault, day[pos], balanced_weights(y_fault),
                                              max_rounds=config.fault_max_rounds)
        info["fit_seconds"] = round(time.perf_counter() - t0, 2)
        return cls(norm, risk, fault, cols, info, risk_cb, config, cols)

    # ---- fixed path (audit M1 + M6)
    @classmethod
    def _fit_fixed(cls, train_rows, feats, norm, config):
        t0 = time.perf_counter()
        end = int(train_rows["day"].max()) + 1
        fit_end, es_start = end - INNER_VAL_DAYS - HORIZON_DAYS, end - INNER_VAL_DAYS
        risk_cap = config.risk_max_rounds or MAX_ROUNDS
        fault_cap = config.fault_max_rounds or MAX_ROUNDS
        aug_on = bool(config.cold_start_every)

        # outer design: norm/features on all outer-training rows
        norm = norm or NormModel.fit(base_signals(train_rows))
        if feats is None:
            feats = build_features(train_rows.drop(columns=[TARGET]), norm)
        cols = select_features(feature_columns(feats), config.drop)
        aug = (cold_start_augment(train_rows, norm, config.cold_start_every, config.cold_start_window)
               if aug_on else None)
        outer = _design(train_rows, feats, cols, aug)

        # inner design: norm fit on inner-fit rows only; features rebuilt causally with it
        inner_rows = train_rows[train_rows["day"] < fit_end]
        inner_norm = NormModel.fit(base_signals(inner_rows))
        inner_feats = build_features(train_rows.drop(columns=[TARGET]), inner_norm)
        day_of = train_rows.set_index("row_id")["day"]
        f_days = day_of.loc[inner_feats["row_id"]].to_numpy()
        inner_aug = (cold_start_augment(inner_rows, inner_norm, config.cold_start_every, config.cold_start_window)
                     if aug_on else None)
        ifit = _design(train_rows, inner_feats[f_days < fit_end], cols, inner_aug)
        ies = _design(train_rows, inner_feats[f_days >= es_start], cols)

        info = {"feature_set": FEATURE_SET, "config": asdict(config), "n_features": len(cols),
                "n_train_rows": int(_main_mask(outer, config).sum()), "n_augmented_rows": int(outer.aug.sum()),
                "n_pos": int((outer.y != HEALTHY).sum()), "inner_fit_end_day": fit_end, "inner_es_start_day": es_start}

        # main risk model
        o, f = outer.sel(_main_mask(outer, config)), ifit.sel(_main_mask(ifit, config))
        risk = risk_cb = None
        if config.risk_model in ("lgbm", "ensemble"):
            params = {**RISK_PARAMS, "metric": config.risk_es_metric}
            d_fit = lgb.Dataset(f.X, f.y_risk, weight=_risk_weights(f, config))
            best = _probe_lgb(params, d_fit, lgb.Dataset(ies.X, ies.y_risk, reference=d_fit), risk_cap)
            info["risk_rounds"] = _final_rounds(best, risk_cap)
            risk = lgb.train(params, lgb.Dataset(o.X, o.y_risk, weight=_risk_weights(o, config)), info["risk_rounds"])
        if config.risk_model in ("catboost", "ensemble"):
            best = _probe_catboost(f.X, f.y_risk, _risk_weights(f, config), ies.X, ies.y_risk, risk_cap)
            info["catboost_rounds"] = _final_rounds(best, risk_cap)
            risk_cb = _fit_catboost_final(o.X, o.y_risk, _risk_weights(o, config), info["catboost_rounds"])

        # fault model: class weights from the rows each stage may use
        of, ff = outer.sel(_fault_mask(outer, config)), ifit.sel(_fault_mask(ifit, config))
        ef = ies.sel(ies.y != HEALTHY)
        d_fit = lgb.Dataset(ff.X, ff.y_fault, weight=balanced_weights(ff.y_fault))
        d_es = lgb.Dataset(ef.X, ef.y_fault, weight=balanced_weights(ef.y_fault, reference=ff.y_fault), reference=d_fit)
        info["fault_rounds"] = _final_rounds(_probe_lgb(FAULT_PARAMS, d_fit, d_es, fault_cap), fault_cap)
        fault = lgb.train(FAULT_PARAMS, lgb.Dataset(of.X, of.y_fault, weight=balanced_weights(of.y_fault)),
                          info["fault_rounds"])

        # optional cold-start risk model (rows with short observed history)
        risk_cold = None
        if config.cold_model:
            oc, fc = outer.sel(_cold_mask(outer, config)), ifit.sel(_cold_mask(ifit, config))
            es_aug = cold_start_augment(train_rows, inner_norm, 0, config.cold_hist_days + 1, starts=[es_start])
            ec = _design(train_rows, es_aug, cols)
            params = {**RISK_PARAMS, "metric": "binary_logloss"}
            d_fit = lgb.Dataset(fc.X, fc.y_risk)
            if ec.y_risk.sum() >= 5:
                best = _probe_lgb(params, d_fit, lgb.Dataset(ec.X, ec.y_risk, reference=d_fit), risk_cap)
            else:
                best = info.get("risk_rounds", 200)
            info["cold_rounds"] = _final_rounds(best, risk_cap)
            info["cold_train_rows"], info["cold_train_pos"] = len(oc.y), int(oc.y_risk.sum())
            risk_cold = lgb.train(params, lgb.Dataset(oc.X, oc.y_risk), info["cold_rounds"])

        # optional non-boosting auxiliary risk models (fit strictly on outer training rows only)
        risk_et = risk_mlp = aux_cat_cols = aux_num_cols = None
        if config.ens_weight_et > 0 or config.ens_weight_mlp > 0:
            aux_cat_cols = _cat_cols(o.X)
            Xn = _numeric_design(o.X, aux_cat_cols)
            aux_num_cols = list(Xn.columns)
            if config.ens_weight_et > 0:
                t_et = time.perf_counter()
                risk_et = _fit_et(Xn, o.y_risk, _risk_weights(o, config))
                info["et_fit_seconds"] = round(time.perf_counter() - t_et, 2)
            if config.ens_weight_mlp > 0:
                t_mlp = time.perf_counter()
                risk_mlp = _fit_mlp(Xn, o.y_risk)
                info["mlp_fit_seconds"] = round(time.perf_counter() - t_mlp, 2)

        info["fit_seconds"] = round(time.perf_counter() - t0, 2)
        return cls(norm, risk, fault, cols, info, risk_cb, config, cols, risk_cold,
                   risk_et, risk_mlp, aux_cat_cols, aux_num_cols)

    def risk_score(self, X: pd.DataFrame, hist_days=None) -> np.ndarray:
        cfg = self.config or ModelConfig()
        if cfg.risk_model == "lgbm":
            r = self.risk.predict(X)
        elif cfg.risk_model == "catboost":
            r = _catboost_predict(self.risk_cb, X)
        else:
            w = cfg.ens_weight_lgbm
            r = w * self.risk.predict(X) + (1 - w) * _catboost_predict(self.risk_cb, X)
        w_et = getattr(cfg, "ens_weight_et", 0.0) if getattr(self, "risk_et", None) is not None else 0.0
        w_mlp = getattr(cfg, "ens_weight_mlp", 0.0) if getattr(self, "risk_mlp", None) is not None else 0.0
        total_aux = w_et + w_mlp
        if total_aux > 0:
            r = (1.0 - total_aux) * r
            Xn = _numeric_design(X, getattr(self, "aux_cat_cols", None) or _cat_cols(X),
                                 getattr(self, "aux_num_cols", None))
            if w_et > 0:
                r = r + w_et * self.risk_et.predict_proba(Xn)[:, 1]
            if w_mlp > 0:
                r = r + w_mlp * self.risk_mlp.predict_proba(Xn)[:, 1]
        if self.risk_cold is not None and hist_days is not None:
            cold = np.asarray(hist_days) <= cfg.cold_hist_days
            if cold.any():
                r = r.copy()
                r[cold] = self.risk_cold.predict(X[cold])
        return r

    def predict_features(self, feats: pd.DataFrame) -> pd.DataFrame:
        X = feats[self.features]
        hist = feats["hist_days"].to_numpy() if "hist_days" in feats else None
        out = pd.DataFrame({"row_id": feats["row_id"].to_numpy(), "risk_7d": self.risk_score(X, hist)})
        p = self.fault.predict(feats[self.fault_features or self.features])
        for i, c in enumerate(FAULT_CODES):
            out[f"p_{c}"] = p[:, i]
        return out

    def predict(self, hist: pd.DataFrame, row_ids=None) -> pd.DataFrame:
        """Causal predictions for rows of `hist` (label-free history frame). Features use the
        whole history; only rows in `row_ids` (default: all) are scored by the models."""
        feats = build_features(hist, self.norm)
        if row_ids is not None:
            feats = feats[feats.row_id.isin(set(row_ids))]
        return self.predict_features(feats)

    def save(self, path):
        joblib.dump(self, path)

    @staticmethod
    def load(path) -> "PMModel":
        return joblib.load(path)


def fault_labels(pred: pd.DataFrame, policy: str = "argmax", tau: float = 0.5) -> np.ndarray:
    """policy 'argmax': most likely fault on every row.
    policy 'threshold': most likely fault if risk_7d >= tau, else 'healthy'."""
    p = pred[[f"p_{c}" for c in FAULT_CODES]].to_numpy()
    top = np.asarray(FAULT_CODES, dtype=object)[p.argmax(axis=1)]
    if policy == "argmax":
        return top
    if policy == "threshold":
        return np.where(pred["risk_7d"].to_numpy() >= tau, top, HEALTHY)
    raise ValueError(policy)
