"""Mission 11 research learners; no mutations to production configuration or artifacts."""
from dataclasses import dataclass

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from threadpoolctl import threadpool_limits

from . import models
from .calibration import check_separation
from .features import NormModel, base_signals, build_features, feature_columns
from .schema import HORIZON_DAYS, TARGET

ROUNDS = 200
BLEND_WEIGHT = 0.2
HARD_SIGNALS = ["bearing_temp_mean_c_res", "winding_temp_mean_c_res", "coupling_temp_c_res",
                "current_ratio_res", "lv_mean", "lv_high", "lv_1x", "lv_2x", "load_pct"]


def training_design(rows, norm):
    """Exactly the established augmentation, with all labels used only as targets/weights."""
    f = build_features(rows.drop(columns=[TARGET]), norm)
    cols = feature_columns(f)
    augmented = models.cold_start_augment(rows, norm, 25, 35)
    return models._design(rows, f, cols, augmented)


def hard_negative_weights(design):
    """Fit type-wise robust anomaly thresholds on ORIGINAL healthy training rows only.

    Missing structural sensors do not contribute. No inferred failure dates, asset IDs,
    future rows or validation labels are used. Returns weights, not new model features.
    """
    scores = np.zeros(len(design.X))
    ref_mask = (design.y_risk == 0) & ~design.aug
    for kind in design.X.asset_type.unique():
        all_mask = (design.X.asset_type == kind).to_numpy()
        reference = design.X.loc[ref_mask & all_mask, HARD_SIGNALS]
        if reference.empty:
            continue
        center = reference.median()
        scale = (reference.quantile(.75) - reference.quantile(.25)).where(lambda v: v > 1e-6, 1.)
        z = ((design.X.loc[all_mask, HARD_SIGNALS] - center) / scale).abs().max(axis=1).fillna(0)
        zr = ((reference - center) / scale).abs().max(axis=1).fillna(0)
        scores[all_mask] = (z > zr.quantile(.99)).to_numpy()
    return np.where(design.aug, .3, 1.) * np.where((design.y_risk == 0) & (scores > 0), 3., 1.)


def ranking_order(days):
    """LightGBM ranking groups must be contiguous; sort X/y/weights with the same order."""
    order = np.argsort(np.asarray(days), kind="stable")
    _, sizes = np.unique(np.asarray(days)[order], return_counts=True)
    return order, sizes.tolist()


def _rank_fit(design, seed):
    order, groups = ranking_order(design.day)
    params = dict(objective="lambdarank", metric="None", label_gain=[0, 1],
                  lambdarank_truncation_level=30, learning_rate=.03, num_leaves=15,
                  min_data_in_leaf=40, feature_fraction=.8, lambda_l2=3.,
                  verbosity=-1, seed=seed, num_threads=6, deterministic=True, force_col_wise=True)
    dataset = lgb.Dataset(design.X.iloc[order], design.y_risk[order], group=groups,
                          weight=np.where(design.aug, .3, 1.)[order])
    return lgb.train(params, dataset, ROUNDS)


@dataclass
class Auxiliary:
    kind: str
    model: object
    calibration: object = None
    categorical: list | None = None
    numeric: list | None = None

    def predict(self, features):
        if self.kind == "rf20":
            X = models._numeric_design(features, self.categorical, self.numeric)
            return self.model.predict_proba(X)[:, 1]
        scores = self.model.predict(features)
        if self.kind == "rank20":
            with threadpool_limits(limits=1, user_api="blas"):
                return self.calibration.predict_proba(scores[:, None])[:, 1]
        return scores


def fit_auxiliary(rows, norm, kind, evaluation_rows, *, seed=42):
    """All fitting is before the purged outer evaluation, which supplies metadata only."""
    check_separation(rows, evaluation_rows)
    if rows.day.max() + HORIZON_DAYS >= evaluation_rows.day.min():
        raise ValueError("seven-day label purge is required")
    design = training_design(rows, norm)
    info = {"n_features": len(design.X.columns), "n_train_rows": len(design.y),
            "n_original_rows": int((~design.aug).sum()), "n_positive_rows": int(design.y_risk.sum()),
            "seed": seed, "blend_weight": BLEND_WEIGHT}
    if kind == "rf20":
        cat = models._cat_cols(design.X)
        X = models._numeric_design(design.X, cat)
        pipe = make_pipeline(SimpleImputer(strategy="median"),
                             RandomForestClassifier(n_estimators=200, max_depth=12, min_samples_leaf=10,
                                                    max_features=.7, bootstrap=True, n_jobs=6, random_state=seed))
        pipe.fit(X, design.y_risk, randomforestclassifier__sample_weight=np.where(design.aug, .3, 1.))
        # Training is parallel; summation during inference is serial and deterministic.
        pipe[-1].n_jobs = 1
        info["parameters"] = pipe[-1].get_params()
        return Auxiliary(kind, pipe, categorical=cat, numeric=list(X.columns)), info
    if kind == "hardneg20":
        weights = hard_negative_weights(design)
        params = {**models.RISK_PARAMS, "metric": "binary_logloss", "seed": seed, "num_threads": 6}
        booster = lgb.train(params, lgb.Dataset(design.X, design.y_risk, weight=weights), ROUNDS)
        info.update(rounds=ROUNDS, hard_negative_rows=int(((design.y_risk == 0) &
                    (weights > np.where(design.aug, .3, 1.))).sum()), parameters=params)
        return Auxiliary(kind, booster), info
    if kind != "rank20":
        raise ValueError(f"unknown hypothesis {kind}")
    end = int(rows.day.max()) + 1
    inner_end, calibration_start = end - 47, end - 40
    inner = rows[rows.day < inner_end]
    calibration_rows = rows[rows.day >= calibration_start]
    check_separation(inner, calibration_rows)
    check_separation(calibration_rows, evaluation_rows)
    inner_norm = NormModel.fit(base_signals(inner))
    probe = _rank_fit(training_design(inner, inner_norm), seed)
    cf = build_features(rows.drop(columns=[TARGET]), inner_norm).set_index("row_id")
    Xcal = cf.loc[calibration_rows.row_id, design.X.columns]
    raw = probe.predict(Xcal)
    y = (calibration_rows[TARGET] != "healthy").astype(int).to_numpy()
    with threadpool_limits(limits=1, user_api="blas"):
        calibration = LogisticRegression(C=1., solver="lbfgs", max_iter=500).fit(raw[:, None], y)
    if calibration.coef_[0, 0] <= 0:
        raise ValueError("rank score calibration is not increasing; reject hypothesis")
    booster = _rank_fit(design, seed)
    info.update(rounds=ROUNDS, parameters=booster.params, inner_fit_max_day=int(inner.day.max()),
                calibration_min_day=int(calibration_rows.day.min()), calibration_max_day=int(calibration_rows.day.max()),
                calibration_rows=len(calibration_rows), calibration_coefficient=float(calibration.coef_[0, 0]),
                calibration_intercept=float(calibration.intercept_[0]))
    return Auxiliary(kind, booster, calibration=calibration), info


@dataclass
class Challenger:
    """Self-contained saved fold artifact: frozen quad + one new risk learner."""
    control: object
    auxiliary: Auxiliary
    weight: float = BLEND_WEIGHT

    def predict(self, history, row_ids):
        base = self.control.predict(history, row_ids)
        f = build_features(history, self.control.control.norm).set_index("row_id").loc[base.row_id]
        extra = self.auxiliary.predict(f[self.control.control.features])
        if not np.isfinite(extra).all() or ((extra < 0) | (extra > 1)).any():
            raise ValueError("invalid auxiliary risk; no clipping allowed")
        base["risk_7d"] = (1 - self.weight) * base.risk_7d.to_numpy() + self.weight * extra
        return base
