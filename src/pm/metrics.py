"""Official metrics, mirroring organizer/evaluate.py exactly."""
import numpy as np
from sklearn.metrics import average_precision_score, f1_score

from .schema import FAULT_CODES, HEALTHY


def official_scores(y_true, risk, fault_pred) -> dict:
    """AP of risk vs (y_true != healthy) over all rows; macro-F1 over the 7 fault
    labels computed only on rows whose true label is a fault."""
    y_true = np.asarray(y_true, dtype=object)
    fault_pred = np.asarray(fault_pred, dtype=object)
    mask = y_true != HEALTHY
    n_pos = int(mask.sum())
    if n_pos == 0:
        return {"ap": float("nan"), "macro_f1": float("nan"), "n_rows": len(y_true), "n_pos": 0}
    ap = average_precision_score(mask, np.asarray(risk, dtype=float))
    f1 = f1_score(y_true[mask], fault_pred[mask], labels=FAULT_CODES, average="macro",
                  zero_division=0)
    return {"ap": float(ap), "macro_f1": float(f1), "n_rows": len(y_true), "n_pos": n_pos}
