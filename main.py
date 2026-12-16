"""ClinicCheck: validate a messy weekly clinic CSV and write a verified report.

Run it from the project folder (python main.py) or from its parent folder
(python clinic-appointments-report/main.py); the paths are built from the
location of this file, so both runs give identical output files.
"""
import sys
from pathlib import Path

from config import WEEK_END, WEEK_START
from loader import MissingColumnsError, load_raw_rows, normalise_row
from reporting import build_report
from validation import process_rows
from writer import (
    write_clean_csv,
    write_json_report,
    write_rejected_csv,
    write_text_report,
)

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "appointments_raw.csv"
OUTPUT_DIR = BASE_DIR / "output"


def run(raw_path, output_dir):
    """Validate the raw file and write the four output files. Returns the report."""
    raw_rows = load_raw_rows(raw_path)
    normalised_rows = [normalise_row(row) for row in raw_rows]
    valid_rows, rejected_rows = process_rows(normalised_rows)
    report = build_report(len(raw_rows), valid_rows, rejected_rows)

    output_dir.mkdir(exist_ok=True)
    write_clean_csv(output_dir / "clean_appointments.csv", valid_rows)
    write_rejected_csv(output_dir / "rejected_appointments.csv", rejected_rows)
    write_text_report(output_dir / "weekly_report.txt", report)
    write_json_report(output_dir / "weekly_report.json", report)
    return report


def main():
    """Run the tool and print a short summary; return an exit code."""
    print(f"ClinicCheck report week: {WEEK_START} to {WEEK_END}")
    try:
        report = run(DATA_FILE, OUTPUT_DIR)
    except FileNotFoundError:
        print(f"Error: data file not found: {DATA_FILE}")
        return 1
    except MissingColumnsError as error:
        print(f"Error: {error}")
        return 1

    print(f"Rows read: {report['rows_read']}")
    print(f"Valid rows: {report['valid_rows']}")
    print(f"Rejected rows: {report['rejected_rows']}")
    total = report["valid_rows"] + report["rejected_rows"]
    if total != report["rows_read"]:
        print(
            f"Warning: rows read {report['rows_read']} does not equal "
            f"valid {report['valid_rows']} + rejected {report['rejected_rows']}"
        )
    print(f"Completed revenue: {report['total_completed_revenue_egp']:.2f} EGP")
    print(f"Output files written to: {OUTPUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
