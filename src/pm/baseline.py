"""Re-implementation of organizer/baseline/predict.py as a function, so the
baseline can be scored on our local validation folds. Formulas are copied
verbatim; tests/test_baseline.py checks equality with the organizer script."""
import numpy as np
import pandas as pd


def baseline_scores(x: pd.DataFrame) -> pd.DataFrame:
    """Per-fault rule scores. `x` needs sensor columns and nominal_current_a."""
    s = pd.DataFrame({
        "bearing_wear": (x.vibration_high_mm_s - .4) / 2 + (x.bearing_temp_mean_c - 65) / 30,
        "imbalance": (x.vibration_1x_mm_s - .5) / 2,
        "misalignment": (x.vibration_2x_mm_s - .4) / 2 + (x.coupling_temp_c - 60) / 30,
        "winding_overheat": (x.winding_temp_mean_c - 75) / 35,
        "lubrication_loss": (x.bearing_temp_mean_c - 75) / 25 - x.vibration_mean_mm_s / 3,
        "overload": (x.load_pct - 100) / 30 + (x.current_a / x.nominal_current_a - 1),
        "cavitation": (8 - x.pressure_bar) / 5 + (.16 - x.flow_m3_h) * 5 + x.vibration_high_mm_s / 3,
    }, index=x.index).fillna(-5)
    return s


def baseline_predict(x: pd.DataFrame) -> pd.DataFrame:
    """Return row_id, risk_7d, fault_type as the organizer baseline would."""
    s = baseline_scores(x)
    risk = 1 / (1 + np.exp(-4 * (s.max(axis=1) - .8)))
    fault = s.idxmax(axis=1).where(risk >= .5, "healthy")
    return pd.DataFrame({"row_id": x.row_id, "risk_7d": risk, "fault_type": fault,
                         "fault_argmax": s.idxmax(axis=1)})
