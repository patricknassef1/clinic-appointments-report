"""Load the raw appointments CSV and normalise its text values.

The raw file is only ever read: cleaning produces new dictionaries.
"""
import csv

from config import REQUIRED_COLUMNS


class MissingColumnsError(ValueError):
    """Raised when the raw CSV does not contain every required column."""


def load_raw_rows(path):
    """Read the raw CSV and return a list of row dictionaries.

    Each dictionary also carries the row's line number in the raw file
    under the key '_row_number' (header is line 1, so data starts at 2).
    Raises FileNotFoundError when the file is missing and
    MissingColumnsError when a required column is absent.
    """
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        missing = [name for name in REQUIRED_COLUMNS if name not in fieldnames]
        if missing:
            raise MissingColumnsError(
                "Required column missing: " + ", ".join(missing)
            )
        rows = []
        for row_number, raw_row in enumerate(reader, start=2):
            row = {}
            for key, value in raw_row.items():
                if key is None:
                    continue
                row[key] = "" if value is None else value
            row["_row_number"] = row_number
            rows.append(row)
    return rows


def normalise_row(raw_row):
    """Return a cleaned copy of one raw row; the input row is not changed.

    Text is stripped, status and department are lowercased, and the doctor
    name is title-cased with repeated internal spaces collapsed to one.
    """
    cleaned = {}
    for key, value in raw_row.items():
        if key == "_row_number":
            cleaned[key] = value
        else:
            cleaned[key] = "" if value is None else str(value).strip()
    cleaned["_raw_appointment_id"] = raw_row.get("appointment_id", "") or ""
    cleaned["status"] = cleaned.get("status", "").lower()
    cleaned["department"] = cleaned.get("department", "").lower()
    cleaned["doctor"] = " ".join(cleaned.get("doctor", "").split()).title()
    return cleaned
