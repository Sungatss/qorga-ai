"""Isolated Mission 6 challengers; production pipeline is unchanged."""
from contextlib import contextmanager
from unittest.mock import patch
import numpy as np
import pandas as pd
from . import models
from .features import NormModel, build_features, base_signals

# Core signed degradation signals (+1 rises before failure, -1 drops before failure).
STAGE_SIGNED = (
    ('lv_mean', 1.0),
    ('lv_1x', 1.0),
    ('lv_2x', 1.0),
    ('lv_high', 1.0),
    ('bearing_temp_mean_c_res', 1.0),
    ('winding_temp_mean_c_res', 1.0),
    ('coupling_temp_c_res', 1.0),
    ('bearing_minus_coupling_res', 1.0),
    ('current_ratio_res', 1.0),
    ('load_pct', 1.0),
    ('pressure_bar', -1.0),
    ('flow_m3_h', -1.0),
)
STAGE_DYN = (
    'lv_mean',
    'bearing_temp_mean_c_res',
    'winding_temp_mean_c_res',
    'coupling_temp_c_res',
    'bearing_minus_coupling_res',
    'load_pct',
)


_ORIG_NORM_FIT = NormModel.fit.__func__


def fit_research_norm(base_train: pd.DataFrame, pack: str = 'none') -> NormModel:
    """Fit NormModel strictly on `base_train`, plus train-only robust type stats for `stage`."""
    norm = _ORIG_NORM_FIT(NormModel, base_train)
    if pack == 'stage':
        res = norm.add_residuals(base_train)
        res['bearing_minus_coupling_res'] = res['bearing_temp_mean_c_res'] - res['coupling_temp_c_res']
        stats = {}
        for s, _ in STAGE_SIGNED:
            for t, g in res.groupby('asset_type', observed=True):
                v = g[s].dropna()
                if len(v) >= 20:
                    iqr = float((v.quantile(0.75) - v.quantile(0.25)) / 1.349)
                    stats[(str(t), s)] = (float(v.median()), max(iqr, 1e-3))
        norm.m6_type_stats = stats
    return norm


def _stage_features(b: pd.DataFrame, norm: NormModel) -> dict:
    stats = getattr(norm, 'm6_type_stats', None)
    if stats is None:
        raise ValueError('stage pack requires norm fit via fit_research_norm(..., "stage")')
    b = b.copy()
    b['bearing_minus_coupling_res'] = b['bearing_temp_mean_c_res'] - b['coupling_temp_c_res']
    key = b['asset_id']
    # Strictly causal repair-cycle index: increments on days_since_repair == 0 using rows <= t only.
    cycle = (b['days_since_repair'] == 0).groupby(key, sort=False).cumsum()
    ckey = [key, cycle]
    types = b['asset_type'].astype(str)
    uniq_types = types.unique()

    extra = {'m6_bmc_res': b['bearing_minus_coupling_res']}
    z_clean_list, z_type_list = [], []

    for s, sgn in STAGE_SIGNED:
        x = b[s]
        m3 = x.groupby(ckey, sort=False).rolling(3, min_periods=1).mean().reset_index(level=[0, 1], drop=True)
        lag21 = x.groupby(ckey, sort=False).shift(21)
        r60 = lag21.groupby(ckey, sort=False).rolling(60, min_periods=7)
        cmed = r60.median().reset_index(level=[0, 1], drop=True)
        ciqr = ((r60.quantile(0.75) - r60.quantile(0.25)) / 1.349).reset_index(level=[0, 1], drop=True)

        tmed = types.map({t: stats.get((t, s), (np.nan, np.nan))[0] for t in uniq_types}).astype(float).to_numpy()
        tiqr = types.map({t: stats.get((t, s), (np.nan, np.nan))[1] for t in uniq_types}).astype(float).to_numpy()
        scale = np.maximum(ciqr.to_numpy(), 0.25 * np.where(np.isnan(tiqr), 0.0, tiqr))
        scale = np.maximum(scale, 1e-3)

        cz_arr = sgn * (m3.to_numpy() - cmed.to_numpy()) / scale
        tz_arr = sgn * (m3.to_numpy() - tmed) / np.maximum(tiqr, 1e-3)
        extra[f'm6_cz_{s}'] = pd.Series(cz_arr, index=b.index)
        z_clean_list.append(cz_arr)
        z_type_list.append(tz_arr)

        if s in STAGE_DYN:
            extra[f'm6_ramp14_{s}'] = m3 - m3.groupby(ckey, sort=False).shift(14)
            dz = sgn * (x.to_numpy() - cmed.to_numpy()) / scale
            exc = pd.Series(np.where(np.isnan(dz), np.nan, np.maximum(0.0, dz - 2.0)), index=b.index)
            extra[f'm6_cum21_{s}'] = exc.groupby(ckey, sort=False).rolling(21, min_periods=1).sum().reset_index(level=[0, 1], drop=True)

    Z_c = np.vstack(z_clean_list)
    has_c = ~np.isnan(Z_c)
    any_c = has_c.any(axis=0)
    cnt_c = has_c.sum(axis=0)
    Z_c_fill = np.where(has_c, Z_c, -np.inf)
    Z_c_sort = np.sort(Z_c_fill, axis=0)
    cz_max = np.where(any_c, Z_c_sort[-1], np.nan)
    cz_top2 = np.where(cnt_c >= 2, 0.5 * (Z_c_sort[-1] + Z_c_sort[-2]), cz_max)
    cz_sum = np.where(any_c, np.nansum(np.maximum(0.0, np.where(has_c, Z_c, 0.0) - 2.0), axis=0), np.nan)
    cz_n25 = np.where(any_c, np.sum(has_c & (Z_c > 2.5), axis=0).astype(float), np.nan)
    cz_n40 = np.where(any_c, np.sum(has_c & (Z_c > 4.0), axis=0).astype(float), np.nan)

    s_cz_max = pd.Series(cz_max, index=b.index)
    cz_max_lag7 = s_cz_max.groupby(ckey, sort=False).shift(7)
    cz_trend7 = s_cz_max - cz_max_lag7
    cz_gt25 = pd.Series(np.where(np.isnan(cz_max), np.nan, (cz_max > 2.5).astype(float)), index=b.index)
    cz_exc = pd.Series(np.where(np.isnan(cz_max), np.nan, np.maximum(0.0, cz_max - 2.0)), index=b.index)

    extra['m6_comp_cz_max'] = s_cz_max
    extra['m6_comp_cz_top2'] = pd.Series(cz_top2, index=b.index)
    extra['m6_comp_cz_sum_pos'] = pd.Series(cz_sum, index=b.index)
    extra['m6_comp_cz_n25'] = pd.Series(cz_n25, index=b.index)
    extra['m6_comp_cz_n40'] = pd.Series(cz_n40, index=b.index)
    extra['m6_comp_cz_dur21'] = cz_gt25.groupby(ckey, sort=False).rolling(21, min_periods=1).sum().reset_index(level=[0, 1], drop=True)
    extra['m6_comp_cz_cum21'] = cz_exc.groupby(ckey, sort=False).rolling(21, min_periods=1).sum().reset_index(level=[0, 1], drop=True)
    extra['m6_comp_cz_trend7'] = cz_trend7
    extra['m6_comp_cz_proj7'] = s_cz_max + cz_trend7

    Z_t = np.vstack(z_type_list)
    has_t = ~np.isnan(Z_t)
    any_t = has_t.any(axis=0)
    cnt_t = has_t.sum(axis=0)
    Z_t_fill = np.where(has_t, Z_t, -np.inf)
    Z_t_sort = np.sort(Z_t_fill, axis=0)
    tz_max = np.where(any_t, Z_t_sort[-1], np.nan)
    tz_top2 = np.where(cnt_t >= 2, 0.5 * (Z_t_sort[-1] + Z_t_sort[-2]), tz_max)
    tz_n25 = np.where(any_t, np.sum(has_t & (Z_t > 2.5), axis=0).astype(float), np.nan)

    s_tz_max = pd.Series(tz_max, index=b.index)
    tz_trend7 = s_tz_max - s_tz_max.groupby(ckey, sort=False).shift(7)
    tz_gt25 = pd.Series(np.where(np.isnan(tz_max), np.nan, (tz_max > 2.5).astype(float)), index=b.index)
    tz_exc = pd.Series(np.where(np.isnan(tz_max), np.nan, np.maximum(0.0, tz_max - 2.0)), index=b.index)

    extra['m6_comp_tz_max'] = s_tz_max
    extra['m6_comp_tz_top2'] = pd.Series(tz_top2, index=b.index)
    extra['m6_comp_tz_n25'] = pd.Series(tz_n25, index=b.index)
    extra['m6_comp_tz_dur14'] = tz_gt25.groupby(ckey, sort=False).rolling(14, min_periods=1).sum().reset_index(level=[0, 1], drop=True)
    extra['m6_comp_tz_cum14'] = tz_exc.groupby(ckey, sort=False).rolling(14, min_periods=1).sum().reset_index(level=[0, 1], drop=True)
    extra['m6_comp_tz_trend7'] = tz_trend7
    extra['m6_comp_tz_proj7'] = s_tz_max + tz_trend7
    return extra


def research_features(rows, norm, pack):
    f = build_features(rows, norm)
    if pack == 'none':
        return f
    b = norm.add_residuals(base_signals(rows))
    key = b.asset_id
    if pack == 'load':
        load = (b.load_pct.clip(lower=20) / 100)
        signals = {'current_load': b.current_per_load,
                   'bearing_load': b.bearing_temp_mean_c_rise / load,
                   'coupling_load': b.coupling_temp_c_rise / load,
                   'vibration_load': b.lv_mean - np.log(load)}
        for name, s in signals.items():
            g = s.groupby(key, sort=False)
            mean = g.rolling(3, min_periods=1).mean().reset_index(level=0, drop=True)
            f['m6_'+name+'_mean3'] = mean
            f['m6_'+name+'_delta7'] = mean - mean.groupby(key, sort=False).shift(7)
            f['m6_'+name+'_std7'] = g.rolling(7, min_periods=2).std().reset_index(level=0, drop=True)
    elif pack == 'ewma':
        for name in ['bearing_temp_mean_c_res','winding_temp_mean_c_res','coupling_temp_c_res','lv_mean','lv_high','load_pct']:
            g = b[name].groupby(key, sort=False)
            fast = g.transform(lambda x:x.ewm(span=3,adjust=False).mean())
            slow = g.transform(lambda x:x.ewm(span=14,adjust=False).mean())
            f['m6_'+name+'_ewm3'] = fast
            f['m6_'+name+'_ewm_gap'] = fast-slow
    elif pack == 'stage':
        extra = pd.DataFrame(_stage_features(b, norm), index=b.index)
        f = pd.concat([f, extra], axis=1)
    else:
        raise ValueError(pack)
    return f


@contextmanager
def training_context(pack='none', positive_weight=1.0, seed=42, lgb_overrides=None, catboost_overrides=None):
    """Scoped patches affect only a sequential research fit, including inner preprocessing."""
    original_weights = models._risk_weights
    lgb_upd = {'seed': seed, **(lgb_overrides or {})}
    cb_upd = {'random_seed': seed, **(catboost_overrides or {})}
    with patch.object(models, 'build_features', lambda d, n: research_features(d, n, pack)), \
         patch.object(models.NormModel, 'fit', classmethod(lambda cls, bt: fit_research_norm(bt, pack))), \
         patch.object(models, '_risk_weights', lambda d, c: original_weights(d, c) * np.where(d.y_risk, positive_weight, 1.0)), \
         patch.dict(models.RISK_PARAMS, lgb_upd), \
         patch.dict(models.CATBOOST_PARAMS, cb_upd):
        yield


class ResearchModel:
    """Persisted risk challenger plus unchanged fold-specific fault model."""
    def __init__(self, model, pack):
        self.model, self.pack = model, pack

    def predict(self, history, row_ids):
        f = research_features(history, self.model.norm, self.pack)
        return self.model.predict_features(f[f.row_id.isin(row_ids)])


MC8_CATBOOST_PARAMS = dict(
    iterations=1200, learning_rate=0.06, depth=5, l2_leaf_reg=5.0,
    loss_function='MultiClass', eval_metric='MultiClass',
    thread_count=8, verbose=False, allow_writing_files=False,
)


def fit_mc8_catboost(train_rows: pd.DataFrame, norm: NormModel, cfg, seed: int = 42):
    """Fit 8-class CatBoost risk model (0=healthy, 1..7=FAULT_CODES) using exact audit-M1 inner-ES probe."""
    import time
    from catboost import CatBoostClassifier, Pool
    from .features import feature_columns
    from .schema import FAULT_CODES, HEALTHY, HORIZON_DAYS, TARGET

    t0 = time.perf_counter()
    end = int(train_rows['day'].max()) + 1
    fit_end = end - models.INNER_VAL_DAYS - HORIZON_DAYS
    es_start = end - models.INNER_VAL_DAYS
    cap = MC8_CATBOOST_PARAMS['iterations']
    cmap = {HEALTHY: 0, **{c: i + 1 for i, c in enumerate(FAULT_CODES)}}

    feats = build_features(train_rows.drop(columns=[TARGET]), norm)
    cols = feature_columns(feats)
    aug = models.cold_start_augment(train_rows, norm, cfg.cold_start_every, cfg.cold_start_window) if cfg.cold_start_every else None
    outer = models._design(train_rows, feats, cols, aug)
    o = outer.sel(models._main_mask(outer, cfg))

    inner_rows = train_rows[train_rows['day'] < fit_end]
    inner_norm = _ORIG_NORM_FIT(NormModel, base_signals(inner_rows))
    inner_feats = build_features(train_rows.drop(columns=[TARGET]), inner_norm)
    day_of = train_rows.set_index('row_id')['day']
    f_days = day_of.loc[inner_feats['row_id']].to_numpy()
    inner_aug = models.cold_start_augment(inner_rows, inner_norm, cfg.cold_start_every, cfg.cold_start_window) if cfg.cold_start_every else None
    ifit = models._design(train_rows, inner_feats[f_days < fit_end], cols, inner_aug)
    f = ifit.sel(models._main_mask(ifit, cfg))
    ies = models._design(train_rows, inner_feats[f_days >= es_start], cols)

    y8_f = pd.Series(f.y).map(cmap).to_numpy()
    y8_e = pd.Series(ies.y).map(cmap).to_numpy()
    y8_o = pd.Series(o.y).map(cmap).to_numpy()
    cat = models._cat_cols(f.X)
    params = {**MC8_CATBOOST_PARAMS, 'random_seed': seed}

    probe = CatBoostClassifier(**params, od_type='Iter', od_wait=100)
    probe.fit(Pool(models._cat_frame(f.X), y8_f, weight=models._risk_weights(f, cfg), cat_features=cat),
              eval_set=Pool(models._cat_frame(ies.X), y8_e, cat_features=cat), use_best_model=True)
    rounds = models._final_rounds(probe.get_best_iteration(), cap)

    cb_mc = CatBoostClassifier(**{**params, 'iterations': rounds})
    cb_mc.fit(Pool(models._cat_frame(o.X), y8_o, weight=models._risk_weights(o, cfg), cat_features=cat))
    info = {
        'feature_set': 'v1', 'n_features': len(cols), 'n_train_rows': len(o.y),
        'n_augmented_rows': int(o.aug.sum()), 'n_pos': int((o.y != HEALTHY).sum()),
        'inner_fit_end_day': fit_end, 'inner_es_start_day': es_start,
        'mc8_best_iter': int(probe.get_best_iteration()), 'mc8_rounds': int(rounds),
        'mc8_fit_seconds': round(time.perf_counter() - t0, 2),
    }
    return cb_mc, cols, info


class MultiClassRiskModel:
    """Persisted 8-class CatBoost risk model (1 - P(healthy)) optionally blended with control binary learners."""
    def __init__(self, norm, fault, fault_features, features, cb_mc,
                 risk_lgb=None, risk_cb=None, weights=(0.0, 0.0, 1.0), info=None):
        self.norm = norm
        self.fault = fault
        self.fault_features = fault_features
        self.features = features
        self.cb_mc = cb_mc
        self.risk_lgb = risk_lgb
        self.risk_cb = risk_cb
        self.weights = weights  # (w_lgb, w_bin_cb, w_mc8_cb)
        self.info = info or {}

    def predict_components(self, history, row_ids):
        f = build_features(history, self.norm)
        f = f[f.row_id.isin(set(row_ids))]
        X = f[self.features]
        r_mc = 1.0 - self.cb_mc.predict_proba(models._cat_frame(X))[:, 0]
        r_lgb = self.risk_lgb.predict(X) if self.risk_lgb is not None else None
        r_cb = models._catboost_predict(self.risk_cb, X) if self.risk_cb is not None else None
        return f, r_lgb, r_cb, r_mc

    def predict(self, history, row_ids):
        from .schema import FAULT_CODES
        f, r_lgb, r_cb, r_mc = self.predict_components(history, row_ids)
        wl, wc, wm = self.weights
        risk = wm * r_mc
        if wl and r_lgb is not None:
            risk = risk + wl * r_lgb
        if wc and r_cb is not None:
            risk = risk + wc * r_cb
        out = pd.DataFrame({'row_id': f['row_id'].to_numpy(), 'risk_7d': risk})
        p = self.fault.predict(f[self.fault_features])
        for i, c in enumerate(FAULT_CODES):
            out[f'p_{c}'] = p[:, i]
        return out


def logit_avg(p1: np.ndarray, p2: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """Row-wise, strictly causal log-odds average of two probability vectors."""
    q1 = np.clip(np.asarray(p1, float), eps, 1.0 - eps)
    q2 = np.clip(np.asarray(p2, float), eps, 1.0 - eps)
    z = 0.5 * (np.log(q1 / (1.0 - q1)) + np.log(q2 / (1.0 - q2)))
    return 1.0 / (1.0 + np.exp(-z))


def _numeric_design(X: pd.DataFrame, cat_cols: list[str], columns: list[str] | None = None) -> pd.DataFrame:
    Xn = pd.get_dummies(X, columns=cat_cols, dtype=float)
    if columns is not None:
        Xn = Xn.reindex(columns=columns, fill_value=0.0)
    return Xn


def fit_aux_sklearn(train_rows: pd.DataFrame, norm: NormModel, cfg, kind: str, seed: int = 42):
    """Fit a train-only scikit-learn auxiliary risk model (ExtraTrees or MLP) on v1 features."""
    import time
    from sklearn.ensemble import ExtraTreesClassifier
    from sklearn.impute import SimpleImputer
    from sklearn.neural_network import MLPClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from .features import feature_columns
    from .schema import HEALTHY, TARGET

    t0 = time.perf_counter()
    feats = build_features(train_rows.drop(columns=[TARGET]), norm)
    cols = feature_columns(feats)
    aug = models.cold_start_augment(train_rows, norm, cfg.cold_start_every, cfg.cold_start_window) if cfg.cold_start_every else None
    outer = models._design(train_rows, feats, cols, aug)
    o = outer.sel(models._main_mask(outer, cfg))
    w = models._risk_weights(o, cfg)
    cat = models._cat_cols(o.X)
    Xn = _numeric_design(o.X, cat)
    num_cols = list(Xn.columns)

    if kind == 'et':
        pipe = make_pipeline(
            SimpleImputer(strategy='median'),
            ExtraTreesClassifier(n_estimators=200, max_depth=16, min_samples_leaf=10,
                                 n_jobs=1, random_state=seed),
        )
        pipe.fit(Xn, o.y_risk, extratreesclassifier__sample_weight=w)
    elif kind == 'mlp':
        pipe = make_pipeline(
            SimpleImputer(strategy='median', add_indicator=True),
            StandardScaler(),
            MLPClassifier(hidden_layer_sizes=(64, 32), alpha=1.0, max_iter=40,
                          early_stopping=False, random_state=seed),
        )
        pipe.fit(Xn, o.y_risk)
    else:
        raise ValueError(kind)

    info = {
        'aux_kind': kind, 'n_features': len(cols), 'n_num_cols': len(num_cols),
        'n_train_rows': len(o.y), 'n_pos': int((o.y != HEALTHY).sum()),
        'aux_fit_seconds': round(time.perf_counter() - t0, 2),
    }
    return pipe, cols, cat, num_cols, info


class BlendRiskModel:
    """Persisted risk blend combining control LightGBM + CatBoost (prob or logit avg) with optional aux sklearn models."""
    def __init__(self, control_model, use_logit: bool = False, aux_model=None,
                 aux_weight: float = 0.0, cat_cols=None, num_cols=None, info=None,
                 aux_models=None):
        self.control = control_model
        self.use_logit = use_logit
        self.aux_model = aux_model
        self.aux_weight = aux_weight
        self.cat_cols = cat_cols or []
        self.num_cols = num_cols or []
        self.info = info or {}
        # Optional list of (name, weight, pipe, cat_cols, num_cols) for multi-family blends (e.g. ET + MLP)
        self.aux_models = aux_models or []

    def predict_components(self, history, row_ids):
        f = build_features(history, self.control.norm)
        f = f[f.row_id.isin(set(row_ids))]
        X = f[self.control.features]
        r_lgb = self.control.risk.predict(X)
        r_cb = models._catboost_predict(self.control.risk_cb, X)
        r_base = logit_avg(r_lgb, r_cb) if self.use_logit else 0.5 * r_lgb + 0.5 * r_cb
        if self.aux_models:
            aux_preds = {}
            for aname, _, pipe, ccols, ncols in self.aux_models:
                Xn = _numeric_design(X, ccols, ncols)
                aux_preds[aname] = pipe.predict_proba(Xn)[:, 1]
            return f, r_lgb, r_cb, r_base, aux_preds
        r_aux = None
        if self.aux_model is not None:
            Xn = _numeric_design(X, self.cat_cols, self.num_cols)
            r_aux = self.aux_model.predict_proba(Xn)[:, 1]
        return f, r_lgb, r_cb, r_base, r_aux

    def predict(self, history, row_ids):
        from .schema import FAULT_CODES
        f, _, _, r_base, r_aux = self.predict_components(history, row_ids)
        if self.aux_models:
            total_w = sum(w for _, w, _, _, _ in self.aux_models)
            risk = (1.0 - total_w) * r_base
            for aname, w, _, _, _ in self.aux_models:
                risk = risk + w * r_aux[aname]
        else:
            risk = (1.0 - self.aux_weight) * r_base + self.aux_weight * r_aux if (r_aux is not None and self.aux_weight > 0) else r_base
        out = pd.DataFrame({'row_id': f['row_id'].to_numpy(), 'risk_7d': risk})
        p = self.control.fault.predict(f[self.control.fault_features or self.control.features])
        for i, c in enumerate(FAULT_CODES):
            out[f'p_{c}'] = p[:, i]
        return out
