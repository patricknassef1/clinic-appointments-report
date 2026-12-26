"""Report calculations for ClinicCheck.

Every function here only calculates and returns a value: no printing and
no file reading, so the numbers can be checked on their own.
"""
from config import MAX_DAYS_PER_MONTH, WEEK_END, WEEK_START


def week_dates():
    """Return every ISO date of the report week, in order."""
    year, month, day = map(int, WEEK_START.split("-"))
    days = []
    while True:
        current = f"{year:04d}-{month:02d}-{day:02d}"
        if current > WEEK_END:
            break
        days.append(current)
        day += 1
        leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        last_day = 28 + int(leap) if month == 2 else MAX_DAYS_PER_MONTH[month]
        if day > last_day:
            day = 1
            month += 1
            if month > 12:
                month = 1
                year += 1
    return days


def appointments_per_date(valid_rows):
    """Return a count for every date of the week, including dates with zero."""
    counts = {day: 0 for day in week_dates()}
    for row in valid_rows:
        counts[row["date"]] = counts.get(row["date"], 0) + 1
    return counts


def appointments_per_doctor(valid_rows):
    """Return how many valid appointments each doctor has."""
    counts = {}
    for row in valid_rows:
        counts[row["doctor"]] = counts.get(row["doctor"], 0) + 1
    return counts


def status_counts(valid_rows):
    """Return how many valid appointments have each status."""
    counts = {}
    for row in valid_rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return counts


def completed_revenue_by_department(valid_rows):
    """Return completed revenue in EGP for each department that earned any."""
    totals = {}
    for row in valid_rows:
        if row["status"] == "completed":
            totals[row["department"]] = totals.get(row["department"], 0.0) + row["fee_egp"]
    return totals


def total_completed_revenue(valid_rows):
    """Return the completed revenue in EGP for the whole week."""
    return round(sum(completed_revenue_by_department(valid_rows).values()), 2)


def unique_patients(valid_rows):
    """Return how many different patient references appear in the valid rows."""
    return len({row["patient_ref"] for row in valid_rows})


def busiest_date(valid_rows):
    """Return (date, count) for the busiest day, or (None, 0) when nothing is booked."""
    counts = appointments_per_date(valid_rows)
    best_day = None
    best_count = 0
    for day in week_dates():
        if counts.get(day, 0) > best_count:
            best_day = day
            best_count = counts[day]
    return best_day, best_count


def no_show_rates(valid_rows):
    """Return each doctor's no-show rate as a percentage, or 'n/a' when undefined."""
    completed = {}
    no_shows = {}
    doctors = {row["doctor"] for row in valid_rows}
    for row in valid_rows:
        doctor = row["doctor"]
        if row["status"] == "completed":
            completed[doctor] = completed.get(doctor, 0) + 1
        elif row["status"] == "no_show":
            no_shows[doctor] = no_shows.get(doctor, 0) + 1
    rates = {}
    for doctor in sorted(doctors):
        attended = completed.get(doctor, 0)
        missed = no_shows.get(doctor, 0)
        denominator = attended + missed
        if denominator == 0:
            rates[doctor] = "n/a"
        else:
            rates[doctor] = f"{round(missed / denominator * 100, 1)}%"
    return rates


def reason_counts(rejected_rows):
    """Return how many rows were rejected for each reason code."""
    counts = {}
    for rejected in rejected_rows:
        for code in rejected["reasons"]:
            counts[code] = counts.get(code, 0) + 1
    return counts


def build_report(rows_read, valid_rows, rejected_rows):
    """Return the whole weekly report as one dictionary."""
    busiest_day, busiest_count = busiest_date(valid_rows)
    return {
        "week_start": WEEK_START,
        "week_end": WEEK_END,
        "rows_read": rows_read,
        "valid_rows": len(valid_rows),
        "rejected_rows": len(rejected_rows),
        "reason_counts": reason_counts(rejected_rows),
        "appointments_per_date": appointments_per_date(valid_rows),
        "appointments_per_doctor": appointments_per_doctor(valid_rows),
        "status_counts": status_counts(valid_rows),
        "revenue_by_department": {
            key: round(value, 2)
            for key, value in sorted(completed_revenue_by_department(valid_rows).items())
        },
        "total_completed_revenue_egp": total_completed_revenue(valid_rows),
        "unique_patients": unique_patients(valid_rows),
        "busiest_date": busiest_day,
        "busiest_date_count": busiest_count,
        "no_show_rate_per_doctor": no_show_rates(valid_rows),
    }
