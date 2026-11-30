"""Post-hoc calibration of risk_7d, evaluated strictly chronologically.

Protocol (fixed in code before any calibration result was computed):
- A calibrator is fit on out-of-fold (OOF) predictions of EARLIER validation windows and evaluated on
  a LATER window. Fit and evaluation rows must be disjoint and every fit row must be earlier than every
  evaluation row (`check_separation`, raises otherwise). A calibrator is never evaluated on its own
  fitting rows.
- Candidates (no tuning): identity, platt, isotonic, history_platt.
- Pairs: primary val150-200 -> val200-250; confirmation chain on robustness folds
  val100-150-g2 -> val150-200-g3 and g2+g3 -> val200-250-g4 (evaluated once).
- Adoption for dashboard display: lower Brier AND lower ECE than identity on every pair.
  Adoption for the submission's risk_7d: additionally AP not lower than identity on every pair
  (monotone calibrators leave AP unchanged by construction, so they bring no metric benefit there).
"""
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

EPS = 1e-6
SHORT_HISTORY = 14  # days; the cold-start subgroup used throughout validation


def _logit(p):
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


class Identity:
    kind = "identity"

    def fit(self, risk, y, hist):
        return self

    def predict(self, risk, hist):
        return np.asarray(risk, float)


class Platt:
    """Logistic regression on logit(risk): monotone, 2 parameters."""
    kind = "platt"

    def fit(self, risk, y, hist):
        self.m = LogisticRegression(C=1e6, max_iter=1000).fit(_logit(risk)[:, None], y)
        return self

    def predict(self, risk, hist):
        return self.m.predict_proba(_logit(risk)[:, None])[:, 1]


class Isotonic:
    """Non-parametric monotone map (piecewise constant: creates ties, so AP may change slightly)."""
    kind = "isotonic"

    def fit(self, risk, y, hist):
        self.m = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip").fit(np.asarray(risk, float), y)
        return self

    def predict(self, risk, hist):
        return self.m.predict(np.asarray(risk, float))


class HistoryPlatt:
    """Platt scaling with a separate intercept/slope for short observation history
    (hist_days <= SHORT_HISTORY). Not monotone across groups, so it can change pooled AP."""
    kind = "history_platt"

    def _X(self, risk, hist):
        z = _logit(risk)
        s = (np.asarray(hist) <= SHORT_HISTORY).astype(float)
        return np.column_stack([z, s, s * z])

    def fit(self, risk, y, hist):
        self.m = LogisticRegression(C=1.0, max_iter=1000).fit(self._X(risk, hist), y)
        return self

    def predict(self, risk, hist):
        return self.m.predict_proba(self._X(risk, hist))[:, 1]


CALIBRATORS = {c.kind: c for c in (Identity, Platt, Isotonic, HistoryPlatt)}


def check_separation(fit_rows: pd.DataFrame, eval_rows: pd.DataFrame) -> None:
    """Raise if calibration data could leak into its evaluation."""
    if set(fit_rows.row_id) & set(eval_rows.row_id):
        raise ValueError("calibration fit and evaluation rows overlap")
    if fit_rows.day.max() >= eval_rows.day.min():
        raise ValueError(f"calibration fit rows (max day {fit_rows.day.max()}) are not strictly earlier than "
                         f"evaluation rows (min day {eval_rows.day.min()})")


def fit_and_apply(kind: str, fit_rows: pd.DataFrame, eval_rows: pd.DataFrame) -> np.ndarray:
    """Fit calibrator `kind` on fit_rows (risk_7d, pos, hist_days) and return calibrated eval risks."""
    check_separation(fit_rows, eval_rows)
    cal = CALIBRATORS[kind]().fit(fit_rows.risk_7d.to_numpy(), fit_rows.pos.astype(int).to_numpy(),
                                  fit_rows.hist_days.to_numpy())
    return cal.predict(eval_rows.risk_7d.to_numpy(), eval_rows.hist_days.to_numpy())
