"""Hand-verified self-check for ClinicCheck, run against data/test_fixture.csv.

Expected values were calculated by hand from the fixture BEFORE the code was
run. The fixture is 14 rows (header is line 1, so data rows are lines 2-15):

  line 2  A001 P001 Nadia Hassan general    2025-06-02 09:00 completed  EGP 350  -> valid
  line 3  A002 P002 Omar Sami    dental     2025-06-02 10:00 completed  1,200    -> valid
  line 4  A003 P003 Nadia Hassan general    2025-06-02 09:00 scheduled  300      -> DOUBLE_BOOKING
          (same doctor, date and time as the accepted A001 in line 2)
  line 5  A004 P004 Nadia Hassan general    2025-06-03 09:00 no_show    0        -> valid
  line 6  A005 "Sara Ali"        pediatrics 2025-06-03 11:00 scheduled  250      -> BAD_PATIENT_REF
  line 7  A006 P006 Mona Kamal   pediatrics 2025-06-09 11:00 scheduled  250      -> DATE_OUTSIDE_WEEK
  line 8  A007 P007 Youssef Adel cardiology 2025-02-30 12:00 done       400      -> BAD_DATE;UNKNOWN_STATUS
  line 9  A001 P008 Youssef Adel cardiology 2025-06-04 13:00 scheduled  400      -> DUPLICATE_ID
  line 10 A009 P009 Nadia Hassan cardiology 2025-06-05 25:00 scheduled  500      -> BAD_TIME
  line 11 A010 P010 Omar Sami    dental     2025-06-05 21:00 scheduled  500      -> OUTSIDE_HOURS;BAD_DURATION
          (21:00 is after the 20:00 close and 20 is not an allowed duration)
  line 12 A011 P011 Hala Fouad   pediatrics 2025-06-06 15:00 scheduled  EGP 800  -> valid
          (scheduled, so Hala Fouad has no completed and no no_show rows: her rate is n/a)
  line 13 (no id) P012 (no doctor) general  2025-06-06 15:00 scheduled  500      -> MISSING_ID;MISSING_DOCTOR
  line 14 A013 P013 Mona Kamal   neurology  2025-06-07 16:00 scheduled  500      -> UNKNOWN_DEPARTMENT
  line 15 A014 P014 Nadia Hassan general    2025-06-07 17:00 completed  -100     -> BAD_FEE

Hand calculation of the expected report:
  rows read 14, valid 4, rejected 10, and 4 + 10 = 14.
  Each of the 13 reason codes appears exactly once across the 10 rejected rows
  (two rows carry two codes: lines 8 and 11, and line 13 carries two as well).
  Completed revenue: 350 (general) + 1200 (dental) = 1550.00 (a scheduled row earns nothing).
  Status counts among valid rows: completed 2, no_show 1, scheduled 1.
  Appointments per date: 06-02 two, 06-03 one, 06-06 one, the other four days zero.
  Unique patients: P001, P002, P004, P011 = 4.
  Busiest date: 2025-06-02 with 2 appointments.
  No-show rate: Nadia Hassan 1 / (1 + 1) = 50.0%; Omar Sami 0 / (1 + 0) = 0.0%;
  Hala Fouad has neither completed nor no_show rows, so her rate is n/a.
"""
from pathlib import Path

from loader import load_raw_rows, normalise_row
from reporting import build_report
from validation import process_rows

BASE_DIR = Path(__file__).resolve().parent
FIXTURE_FILE = BASE_DIR / "data" / "test_fixture.csv"

EXPECTED_ROWS_READ = 14
EXPECTED_VALID = 4
EXPECTED_REJECTED = 10
EXPECTED_REASON_CODES = [
    "MISSING_ID",
    "DUPLICATE_ID",
    "BAD_PATIENT_REF",
    "MISSING_DOCTOR",
    "UNKNOWN_DEPARTMENT",
    "BAD_DATE",
    "DATE_OUTSIDE_WEEK",
    "BAD_TIME",
    "OUTSIDE_HOURS",
    "BAD_DURATION",
    "UNKNOWN_STATUS",
    "BAD_FEE",
    "DOUBLE_BOOKING",
]
EXPECTED_REVENUE_TOTAL = 1550.00
EXPECTED_REVENUE_BY_DEPARTMENT = {"dental": 1200.00, "general": 350.00}
EXPECTED_STATUS_COUNTS = {"completed": 2, "no_show": 1, "scheduled": 1}
EXPECTED_PER_DATE = {
    "2025-06-02": 2,
    "2025-06-03": 1,
    "2025-06-04": 0,
    "2025-06-05": 0,
    "2025-06-06": 1,
    "2025-06-07": 0,
    "2025-06-08": 0,
}
EXPECTED_UNIQUE_PATIENTS = 4
EXPECTED_BUSIEST_DATE = "2025-06-02"
EXPECTED_NADIA_NO_SHOW = "50.0%"
EXPECTED_OMAR_NO_SHOW = "0.0%"
EXPECTED_HALA_NO_SHOW = "n/a"


def check(label, actual, expected):
    """Print PASS or FAIL for one comparison and return 1 when it fails."""
    if actual == expected:
        print(f"PASS {label}")
        return 0
    print(f"FAIL {label}: expected {expected!r}, got {actual!r}")
    return 1


def main():
    """Run every comparison against the hand-calculated answer key."""
    raw_rows = load_raw_rows(FIXTURE_FILE)
    normalised_rows = [normalise_row(row) for row in raw_rows]
    valid_rows, rejected_rows = process_rows(normalised_rows)
    report = build_report(len(raw_rows), valid_rows, rejected_rows)

    failures = 0
    edge_raw = load_raw_rows(BASE_DIR / "data" / "edge_fixture.csv")
    edge_valid, edge_rejected = process_rows([normalise_row(row) for row in edge_raw])
    failures += check("edge valid IDs", [row["appointment_id"] for row in edge_valid],
                      ["E001", "E003", "E005", "E010"])
    failures += check("edge rejection reasons", [(row["appointment_id"], row["reasons"]) for row in edge_rejected],
                      [("E002", ["OUTSIDE_HOURS"]), ("E004", ["OUTSIDE_HOURS"]),
                       ("E006", ["DATE_OUTSIDE_WEEK"]), ("E007", ["BAD_FEE"]),
                       ("E008", ["BAD_FEE"]), ("E008", ["DUPLICATE_ID"]),
                       (" E011 ", ["BAD_FEE"])])
    failures += check("rows read", report["rows_read"], EXPECTED_ROWS_READ)
    failures += check("valid rows", report["valid_rows"], EXPECTED_VALID)
    failures += check("rejected rows", report["rejected_rows"], EXPECTED_REJECTED)
    failures += check(
        "reconciliation",
        report["valid_rows"] + report["rejected_rows"],
        report["rows_read"],
    )
    failures += check(
        "every reason code seen once",
        sorted(report["reason_counts"]),
        sorted(EXPECTED_REASON_CODES),
    )
    failures += check(
        "reason counts",
        report["reason_counts"],
        {code: 1 for code in EXPECTED_REASON_CODES},
    )
    failures += check("completed revenue", report["total_completed_revenue_egp"], EXPECTED_REVENUE_TOTAL)
    failures += check(
        "revenue by department", report["revenue_by_department"], EXPECTED_REVENUE_BY_DEPARTMENT
    )
    failures += check("status counts", report["status_counts"], EXPECTED_STATUS_COUNTS)
    failures += check("appointments per date", report["appointments_per_date"], EXPECTED_PER_DATE)
    failures += check("unique patients", report["unique_patients"], EXPECTED_UNIQUE_PATIENTS)
    failures += check("busiest date", report["busiest_date"], EXPECTED_BUSIEST_DATE)
    failures += check(
        "Nadia Hassan no-show rate",
        report["no_show_rate_per_doctor"].get("Dr. Nadia Hassan"),
        EXPECTED_NADIA_NO_SHOW,
    )
    failures += check(
        "Omar Sami no-show rate",
        report["no_show_rate_per_doctor"].get("Dr. Omar Sami"),
        EXPECTED_OMAR_NO_SHOW,
    )
    failures += check(
        "Hala Fouad no-show rate",
        report["no_show_rate_per_doctor"].get("Dr. Hala Fouad"),
        EXPECTED_HALA_NO_SHOW,
    )
    failures += check(
        "bad date and unknown status together",
        [row["reasons"] for row in rejected_rows if row["appointment_id"] == "A007"],
        [["BAD_DATE", "UNKNOWN_STATUS"]],
    )

    print("")
    if failures == 0:
        print("SUMMARY: all checks PASS")
    else:
        print(f"SUMMARY: {failures} check(s) FAILED")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
