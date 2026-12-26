"""Rule functions for the ClinicCheck appointments validator.

Every rule is a small function that returns the reason codes it found.
validate_row collects all of them, so one row can report several problems.
"""
from config import (
    ALLOWED_DEPARTMENTS,
    ALLOWED_DURATIONS,
    ALLOWED_STATUSES,
    CLOSING_HOUR,
    MAX_DAYS_PER_MONTH,
    OPENING_HOUR,
    SLOT_BLOCKING_STATUSES,
    WEEK_END,
    WEEK_START,
)


def check_appointment_id(row):
    """Return MISSING_ID when the appointment id is empty."""
    return [] if row["appointment_id"] else ["MISSING_ID"]


def check_patient_ref(row):
    """Return BAD_PATIENT_REF unless the reference is P followed by digits."""
    ref = row["patient_ref"]
    if len(ref) >= 2 and ref[0] == "P" and ref[1:].isdigit():
        return []
    return ["BAD_PATIENT_REF"]


def check_doctor(row):
    """Return MISSING_DOCTOR when the doctor name is empty after cleaning."""
    return [] if row["doctor"] else ["MISSING_DOCTOR"]


def check_department(row):
    """Return UNKNOWN_DEPARTMENT when the department is not an allowed one."""
    return [] if row["department"] in ALLOWED_DEPARTMENTS else ["UNKNOWN_DEPARTMENT"]


def check_date(row):
    """Check the date format, that it is a real date, and that it is in the week."""
    text = row["date"]
    parts = text.split("-")
    if len(parts) != 3 or [len(part) for part in parts] != [4, 2, 2]:
        return ["BAD_DATE"]
    if not all(part.isdigit() for part in parts):
        return ["BAD_DATE"]
    year, month, day = (int(part) for part in parts)
    if month < 1 or month > 12:
        return ["BAD_DATE"]
    if day < 1 or day > MAX_DAYS_PER_MONTH[month]:
        return ["BAD_DATE"]
    if year < 1000:
        return ["BAD_DATE"]
    if text < WEEK_START or text > WEEK_END:
        return ["DATE_OUTSIDE_WEEK"]
    return []


def check_time(row):
    """Check the 24-hour format and the clinic opening hours."""
    text = row["time"]
    parts = text.split(":")
    if len(parts) != 2 or [len(part) for part in parts] != [2, 2]:
        return ["BAD_TIME"]
    if not all(part.isdigit() for part in parts):
        return ["BAD_TIME"]
    hour, minute = int(parts[0]), int(parts[1])
    if hour > 23 or minute > 59:
        return ["BAD_TIME"]
    if hour * 60 + minute < OPENING_HOUR * 60 or hour * 60 + minute > CLOSING_HOUR * 60:
        return ["OUTSIDE_HOURS"]
    return []


def parse_duration(row):
    """Return the duration in minutes as an int, or None when it cannot be read."""
    text = row["duration_min"].lower().replace("min", "").strip()
    try:
        return int(text)
    except ValueError:
        return None


def check_duration(row):
    """Return BAD_DURATION unless the duration is one of the allowed values."""
    duration = parse_duration(row)
    if duration in ALLOWED_DURATIONS:
        return []
    return ["BAD_DURATION"]


def check_status(row):
    """Return UNKNOWN_STATUS when the status is not one of the allowed values."""
    return [] if row["status"] in ALLOWED_STATUSES else ["UNKNOWN_STATUS"]


def parse_fee(row):
    """Return the fee as a float, or None when the text is not a number."""
    text = row["fee_egp"].upper().replace("EGP", "").replace(",", "").strip()
    try:
        return float(text)
    except ValueError:
        return None


def check_fee(row):
    """Check that the fee is a number, is not negative, and is positive when completed."""
    fee = parse_fee(row)
    if fee is None:
        return ["BAD_FEE"]
    if fee < 0:
        return ["BAD_FEE"]
    if row["status"] == "completed" and fee <= 0:
        return ["BAD_FEE"]
    return []


def validate_row(row, seen_ids, booked_slots):
    """Validate one normalised row and return (reason_codes, converted_row).

    seen_ids holds the appointment ids already accepted, booked_slots the
    (doctor, date, time) tuples already taken by scheduled or completed rows.
    An empty reason list means the row is valid.
    """
    reasons = []
    reasons += check_appointment_id(row)
    reasons += check_patient_ref(row)
    reasons += check_doctor(row)
    reasons += check_department(row)
    reasons += check_date(row)
    reasons += check_time(row)
    reasons += check_duration(row)
    reasons += check_status(row)
    reasons += check_fee(row)

    appointment_id = row["appointment_id"]
    if appointment_id and appointment_id in seen_ids:
        reasons.append("DUPLICATE_ID")

    slot = (row["doctor"], row["date"], row["time"])
    slot_is_readable = (
        row["doctor"]
        and "BAD_DATE" not in reasons
        and "DATE_OUTSIDE_WEEK" not in reasons
        and "BAD_TIME" not in reasons
    )
    if row["status"] in SLOT_BLOCKING_STATUSES and slot_is_readable:
        if slot in booked_slots:
            reasons.append("DOUBLE_BOOKING")

    converted = {
        "appointment_id": appointment_id,
        "patient_ref": row["patient_ref"],
        "doctor": row["doctor"],
        "department": row["department"],
        "date": row["date"],
        "time": row["time"],
        "duration_min": parse_duration(row),
        "status": row["status"],
        "fee_egp": parse_fee(row),
    }
    return reasons, converted


def process_rows(normalised_rows):
    """Validate rows in file order and return (valid_rows, rejected_rows)."""
    valid_rows = []
    rejected_rows = []
    seen_ids = set()
    booked_slots = set()
    for row in normalised_rows:
        reasons, converted = validate_row(row, seen_ids, booked_slots)
        if reasons:
            rejected_rows.append(
                {
                    "row_number": row["_row_number"],
                    "appointment_id": row.get("_raw_appointment_id", row["appointment_id"]),
                    "reasons": reasons,
                }
            )
            if row["appointment_id"]:
                seen_ids.add(row["appointment_id"])
            continue
        valid_rows.append(converted)
        seen_ids.add(converted["appointment_id"])
        if converted["status"] in SLOT_BLOCKING_STATUSES:
            booked_slots.add((converted["doctor"], converted["date"], converted["time"]))
    return valid_rows, rejected_rows
