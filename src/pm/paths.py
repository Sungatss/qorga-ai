"""Filesystem locations. Override the raw-data directory with PM_DATA_DIR."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = Path(os.environ.get("PM_DATA_DIR", ROOT / "data" / "raw"))
ORGANIZER = ROOT / "organizer"
OUTPUTS = ROOT / "outputs"
MODELS = OUTPUTS / "models"
DASHBOARD = OUTPUTS / "dashboard"
EXPERIMENTS = ROOT / "experiments"
SUBMISSION = OUTPUTS / "predictions.csv"
