"""Configuration constants for the ClinicCheck weekly appointments validator.

Every magic value used by the rules lives here so the rules stay readable.
"""

# The report week. ISO date strings compare correctly because the format is fixed.
WEEK_START = "2025-06-02"
WEEK_END = "2025-06-08"

# Columns the raw CSV must have, in the order the brief lists them.
REQUIRED_COLUMNS = [
    "appointment_id",
    "patient_ref",
    "doctor",
    "department",
    "date",
    "time",
    "duration_min",
    "status",
    "fee_egp",
]

ALLOWED_DEPARTMENTS = {"general", "dental", "pediatrics", "cardiology"}
ALLOWED_STATUSES = {"scheduled", "completed", "cancelled", "no_show"}
ALLOWED_DURATIONS = {15, 30, 45, 60}

# Statuses that occupy a doctor's slot; cancelled and no_show never block a slot.
SLOT_BLOCKING_STATUSES = {"scheduled", "completed"}

OPENING_HOUR = 8
CLOSING_HOUR = 20

# Maximum days per month, used by the date rule (February allows 29).
MAX_DAYS_PER_MONTH = {
    1: 31,
    2: 29,
    3: 31,
    4: 30,
    5: 31,
    6: 30,
    7: 31,
    8: 31,
    9: 30,
    10: 31,
    11: 30,
    12: 31,
}
