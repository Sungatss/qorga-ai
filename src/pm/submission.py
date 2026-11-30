"""Writing the official predictions.csv (row_id,risk_7d,fault_type only)."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

from . import paths
from .schema import CODES, SUBMISSION_COLUMNS


def organizer_validate():
    """Load the unmodified organizer validate() function."""
    spec = importlib.util.spec_from_file_location("organizer_validate", paths.ORGANIZER / "validate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.validate


RISK_TOL = 1e-9  # only float rounding of a weighted probability average may be clipped


def make_submission(row_id, risk, fault_type) -> pd.DataFrame:
    """Build the official frame. Invalid model output raises; it is never clipped into range."""
    ids, r = pd.Series(np.asarray(row_id)), np.asarray(risk, float)
    if ids.isna().any() or ids.duplicated().any():
        raise ValueError("row_id must be present and unique")
    if not np.isfinite(r).all():
        raise ValueError(f"non-finite risk_7d in {int((~np.isfinite(r)).sum())} rows")
    if ((r < -RISK_TOL) | (r > 1 + RISK_TOL)).any():
        raise ValueError(f"risk_7d outside [0, 1]: min {r.min()}, max {r.max()}")
    sub = pd.DataFrame({"row_id": ids.to_numpy(), "risk_7d": np.clip(r, 0, 1),
                        "fault_type": np.asarray(fault_type, dtype=object)})
    bad = set(sub["fault_type"]) - set(CODES)
    if bad:
        raise ValueError(f"invalid fault codes: {bad}")
    return sub[SUBMISSION_COLUMNS]


def write_submission(sub: pd.DataFrame, path: Path = paths.SUBMISSION,
                     test_path: Path = paths.DATA_RAW / "test.csv") -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sub[SUBMISSION_COLUMNS].to_csv(path, index=False)
    organizer_validate()(str(path), str(test_path))  # raises on any format problem
    return path
