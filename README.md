# ClinicCheck Weekly Appointments Validator

A pure-Python command-line tool (standard library only) that reads a messy weekly clinic
appointments CSV, validates every row against the business rules below, writes a clean CSV,
a rejected CSV that names every broken rule, and a weekly report whose figures are checked
against hand calculations. Built as Independent Project 1 for AMIT Learning's
AI-Powered Data Science & Machine Learning programme.

**All data in this repository is synthetic.** The patient references, doctors and fees were
invented for the exercise; no real patient data, names or phone numbers appear anywhere.

## Rules

| # | Rule | Reason code | Example of a bad value |
|---|---|---|---|
| 1 | `appointment_id` is required | `MISSING_ID` | (empty) |
| 2 | `appointment_id` must be unique in input order, including rejected rows | `DUPLICATE_ID` | `A001` appearing twice |
| 3 | `patient_ref` must be `P` followed by digits | `BAD_PATIENT_REF` | `Sara Ali`, `P12a`, (empty) |
| 4 | `doctor` is required after cleaning | `MISSING_DOCTOR` | `   ` |
| 5 | `department` must be general, dental, pediatrics or cardiology | `UNKNOWN_DEPARTMENT` | `neurology` |
| 6 | `date` must be a real `YYYY-MM-DD` date (February allows 29) | `BAD_DATE` | `2025-02-30`, `2025-6-2` |
| 7 | `date` must fall inside the report week | `DATE_OUTSIDE_WEEK` | `2025-06-09` |
| 8 | `time` must be a valid 24-hour `HH:MM` | `BAD_TIME` | `25:00`, `14:60` |
| 9 | Start time must be between 08:00 and 20:00 inclusive | `OUTSIDE_HOURS` | `21:00`, `00:00` |
| 10 | `duration_min` must be 15, 30, 45 or 60 (a trailing `min` is removed) | `BAD_DURATION` | `20`, `90` |
| 11 | `status` must be scheduled, completed, cancelled or no_show | `UNKNOWN_STATUS` | `done` |
| 12 | `fee_egp` must be a number, not negative, and positive when completed | `BAD_FEE` | `-100`, `EGP 0`, `abc` |
| 13 | A doctor cannot be double-booked on the same date and time | `DOUBLE_BOOKING` | a second `09:00` for the same doctor |

A row can break several rules at once: every code is collected and written to
`rejected_appointments.csv` separated by semicolons. `cancelled` and `no_show` rows never
occupy a slot, so they never cause a `DOUBLE_BOOKING`.

The report week and every allowed value live in `config.py` (`WEEK_START`, `WEEK_END`,
`ALLOWED_STATUSES`, `ALLOWED_DEPARTMENTS`, `ALLOWED_DURATIONS`, `OPENING_HOUR`,
`CLOSING_HOUR`).

## How to run

Python 3 only, no packages to install. Run every command from the project folder:

Windows (Miniforge Prompt or PowerShell):

```bat
python main.py
python check_report.py
```

macOS and Linux:

```bash
python3 main.py
python3 check_report.py
```

The tool also works from the parent folder, because the paths are built from the location of
`main.py`:

```bash
python3 clinic-appointments-report/main.py
```

Outputs are written to `output/`: `clean_appointments.csv`, `rejected_appointments.csv`,
`weekly_report.txt` and `weekly_report.json`. The `output/` folder is created if it is
missing and is ignored by Git; copies of a real run are committed in `sample_output/`.

## Project structure

```text
clinic-appointments-report/
  main.py            run the pipeline and write the four output files
  config.py          week dates and every allowed value
  loader.py          safe CSV loader and row normaliser
  validation.py      one function per rule, plus the cross-record checks
  reporting.py       report calculations (no printing, no file reading)
  writer.py          the four output writers
  check_report.py    hand-verified self-check against data/test_fixture.csv
  data/appointments_raw.csv   33 synthetic rows for the weekly run
  data/test_fixture.csv       14 synthetic rows covering every reason code
  sample_output/              copies of the four generated files
```

## Sample report

```text
ClinicCheck Weekly Appointments Report
======================================
Week: 2025-06-02 to 2025-06-08

Rows read: 33
Valid rows: 14
Rejected rows: 19

Rejection reasons
  BAD_DATE: 1
  BAD_DURATION: 1
  BAD_FEE: 3
  BAD_PATIENT_REF: 2
  BAD_TIME: 2
  DATE_OUTSIDE_WEEK: 1
  DOUBLE_BOOKING: 2
  DUPLICATE_ID: 1
  MISSING_DOCTOR: 1
  MISSING_ID: 1
  OUTSIDE_HOURS: 2
  UNKNOWN_DEPARTMENT: 1
  UNKNOWN_STATUS: 1

Appointments per date
  2025-06-02: 3
  2025-06-03: 2
  2025-06-04: 2
  2025-06-05: 2
  2025-06-06: 1
  2025-06-07: 1
  2025-06-08: 3

Appointments per doctor
  Dr. Mona Kamal: 3
  Dr. Nadia Hassan: 4
  Dr. Omar Sami: 3
  Dr. Youssef Adel: 4

Appointments per status
  cancelled: 1
  completed: 6
  no_show: 2
  scheduled: 5

Completed revenue by department (EGP)
  cardiology: 900.00
  dental: 1600.00
  general: 700.00
  pediatrics: 800.00
  total: 4000.00

Unique patients: 14
Busiest date: 2025-06-02 (3 appointments)

No-show rate per doctor
  Dr. Mona Kamal: 0.0%
  Dr. Nadia Hassan: 33.3%
  Dr. Omar Sami: 33.3%
  Dr. Youssef Adel: 0.0%

Rows read 33 = valid 14 + rejected 19 (OK)
```

The last line is the reconciliation check: every raw row ends up in exactly one of the two
CSV files, and the tool prints a warning if valid + rejected does not equal rows read.

## Hand-verified checks

`check_report.py` runs the same functions on `data/test_fixture.csv`, whose 14 rows are
designed so that every one of the 13 reason codes appears at least once. The expected values
were calculated by hand and written in the comment block at the top of the file before the
code was run: 14 rows read, 4 valid, 10 rejected, each reason code once, completed revenue
1550.00 (350 general + 1200 dental), status counts completed 2 / no_show 1 / scheduled 1,
4 unique patients, busiest date 2025-06-02 with 2 appointments, Nadia Hassan's no-show rate
50.0%, Omar Sami 0.0%, and Hala Fouad `n/a` because she has no completed or no_show rows.

Every line prints PASS, and the script ends with `SUMMARY: all checks PASS`.

`data/edge_fixture.csv` also covers opening and closing times, week boundaries,
zero completed fees, a repeated ID after an invalid row, a cancelled appointment
on a booked slot, and preservation of the original ID in rejected output.

## Debugging story

The first version of `no_show_rates` counted only the doctors who had a completed or a
no_show row, so a doctor whose only valid appointment was scheduled silently disappeared from
the report. The self-check caught it as a missing `n/a` line. I set a conditional breakpoint
on the loop over the rate table for the doctor with the scheduled row, watched the
`completed` and `no_shows` dictionaries in the Variables panel, and saw that the doctor never
entered either one. The fix was to build the doctor list from every valid row and then treat
a zero denominator as `n/a` instead of dividing.

A second bug was found the same way: the first version checked for a double booking before it
knew whether the date and time were readable, which produced a `DOUBLE_BOOKING` code on rows
that already carried `BAD_DATE`. The slot check now runs only when the doctor, date and time
are all valid.

## AI use

An AI assistant wrote most of this project from the brief. Every figure was verified by
running `python check_report.py` (all checks PASS), by running the tool from the project
folder and from its parent folder and confirming the output files are identical, and by
comparing the fixture numbers with the hand calculation in the comment block above.
Only the synthetic data in this repository was used.
