"""Write the ClinicCheck output files.

All four files are written from the report dictionary and the row lists,
so the tool always produces the same files for the same input.
"""
import csv
import json

CLEAN_HEADER = [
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
REJECTED_HEADER = ["row_number", "appointment_id", "reason_codes"]


def write_clean_csv(path, valid_rows):
    """Write the valid appointments with normalised and converted values."""
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(CLEAN_HEADER)
        for row in valid_rows:
            writer.writerow(
                [
                    row["appointment_id"],
                    row["patient_ref"],
                    row["doctor"],
                    row["department"],
                    row["date"],
                    row["time"],
                    row["duration_min"],
                    row["status"],
                    f"{row['fee_egp']:.2f}",
                ]
            )


def write_rejected_csv(path, rejected_rows):
    """Write every rejected row with its row number and reason codes."""
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(REJECTED_HEADER)
        for rejected in rejected_rows:
            writer.writerow(
                [
                    rejected["row_number"],
                    rejected["appointment_id"],
                    ";".join(rejected["reasons"]),
                ]
            )


def write_text_report(path, report):
    """Write the weekly report as readable text, ending with the reconciliation line."""
    lines = [
        "ClinicCheck Weekly Appointments Report",
        "======================================",
        f"Week: {report['week_start']} to {report['week_end']}",
        "",
        f"Rows read: {report['rows_read']}",
        f"Valid rows: {report['valid_rows']}",
        f"Rejected rows: {report['rejected_rows']}",
        "",
        "Rejection reasons",
    ]
    if report["reason_counts"]:
        for code in sorted(report["reason_counts"]):
            lines.append(f"  {code}: {report['reason_counts'][code]}")
    else:
        lines.append("  none")
    lines.append("")
    lines.append("Appointments per date")
    for day in sorted(report["appointments_per_date"]):
        lines.append(f"  {day}: {report['appointments_per_date'][day]}")
    lines.append("")
    lines.append("Appointments per doctor")
    for doctor in sorted(report["appointments_per_doctor"]):
        lines.append(f"  {doctor}: {report['appointments_per_doctor'][doctor]}")
    lines.append("")
    lines.append("Appointments per status")
    for status in sorted(report["status_counts"]):
        lines.append(f"  {status}: {report['status_counts'][status]}")
    lines.append("")
    lines.append("Completed revenue by department (EGP)")
    if report["revenue_by_department"]:
        for department in sorted(report["revenue_by_department"]):
            lines.append(f"  {department}: {report['revenue_by_department'][department]:.2f}")
    else:
        lines.append("  none")
    lines.append(f"  total: {report['total_completed_revenue_egp']:.2f}")
    lines.append("")
    lines.append(f"Unique patients: {report['unique_patients']}")
    lines.append(
        f"Busiest date: {report['busiest_date']} ({report['busiest_date_count']} appointments)"
    )
    lines.append("")
    lines.append("No-show rate per doctor")
    for doctor in sorted(report["no_show_rate_per_doctor"]):
        lines.append(f"  {doctor}: {report['no_show_rate_per_doctor'][doctor]}")
    lines.append("")
    total = report["valid_rows"] + report["rejected_rows"]
    status = "OK" if total == report["rows_read"] else "MISMATCH"
    lines.append(
        f"Rows read {report['rows_read']} = valid {report['valid_rows']} + "
        f"rejected {report['rejected_rows']} ({status})"
    )
    with open(path, "w", newline="", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def write_json_report(path, report):
    """Write the same report as JSON with an indent of 2."""
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
