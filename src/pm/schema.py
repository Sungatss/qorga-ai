"""Column names and label codes shared by the pipeline, tests and dashboard."""
import pandas as pd

# Same order as CODES in organizer/validate.py (checked by tests/test_organizer.py).
CODES = ["healthy", "bearing_wear", "imbalance", "misalignment", "winding_overheat",
         "lubrication_loss", "overload", "cavitation"]
HEALTHY = "healthy"
FAULT_CODES = CODES[1:]

TARGET = "fault_7d"
HORIZON_DAYS = 7
DAY0 = pd.Timestamp("2026-01-01")  # first train date; `day` = days since DAY0

ID_COLS = ["row_id", "asset_id", "asset_type", "date"]
SENSOR_COLS = [
    "bearing_temp_mean_c", "bearing_temp_max_c", "winding_temp_mean_c", "winding_temp_max_c",
    "coupling_temp_c", "vibration_mean_mm_s", "vibration_max_mm_s", "vibration_1x_mm_s",
    "vibration_2x_mm_s", "vibration_high_mm_s", "current_a", "pressure_bar", "flow_m3_h",
]
OPERATING_COLS = ["load_pct", "rpm", "ambient_temp_c", "starts", "operating_hours",
                  "days_since_repair"]
ASSET_COLS = ["workshop", "nominal_power_kw", "commissioning_date", "nominal_current_a",
              "nominal_rpm"]
ASSET_TYPES = ["motor", "pump", "fan", "gearbox"]

SUBMISSION_COLUMNS = ["row_id", "risk_7d", "fault_type"]
