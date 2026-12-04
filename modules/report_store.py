# modules/report_store.py
"""Reports typed in on page 4. They are saved in a small CSV file so they survive a
restart. They have no answer key, so they are never used for the accuracy check."""
import pandas as pd

from config import (ZONES, ENTERED_REPORTS_FILE, ENTERED_ID, JAMAICA_LAT, JAMAICA_LON,
                    MAX_CUSTOMERS_PER_REPORT)

SAVED_COLUMNS = ["time", "latitude", "longitude", "service_zone", "description",
                 "customers_affected"]


def load_entered_reports():
    """Saved reports, or an empty table if nothing has been saved yet."""
    if not ENTERED_REPORTS_FILE.exists():
        return pd.DataFrame(columns=SAVED_COLUMNS)
    try:
        saved = pd.read_csv(ENTERED_REPORTS_FILE, parse_dates=["time"])
        return saved[SAVED_COLUMNS]
    except (ValueError, KeyError, pd.errors.ParserError):
        return pd.DataFrame(columns=SAVED_COLUMNS)   # damaged file: start again


def check_report(report):
    """List of problems with a report (empty list = fine). Each names the box to fix."""
    problems = []
    if report.get("service_zone") not in ZONES:
        problems.append("Zone: pick one of the fictional zones.")
    if not str(report.get("description", "")).strip():
        problems.append("What happened: pick or type what the customer said.")
    if not JAMAICA_LAT[0] <= report.get("latitude", 0) <= JAMAICA_LAT[1]:
        problems.append(f"Latitude: must be between {JAMAICA_LAT[0]} and {JAMAICA_LAT[1]} to be in Jamaica.")
    if not JAMAICA_LON[0] <= report.get("longitude", 0) <= JAMAICA_LON[1]:
        problems.append(f"Longitude: must be between {JAMAICA_LON[0]} and {JAMAICA_LON[1]} to be in Jamaica.")
    if not 1 <= report.get("customers_affected", 0) <= MAX_CUSTOMERS_PER_REPORT:
        problems.append(f"Customers affected: must be 1 to {MAX_CUSTOMERS_PER_REPORT}.")
    return problems


def add_entered_report(report):
    """Check and save one report. Raises ValueError(list of problems) if it is not valid."""
    problems = check_report(report)
    if problems:
        raise ValueError(problems)
    saved = load_entered_reports()
    row = pd.DataFrame([report])[SAVED_COLUMNS]
    save_entered_reports(row if saved.empty else pd.concat([saved, row], ignore_index=True))


def save_entered_reports(reports):
    """Write the whole list of entered reports to the CSV file."""
    ENTERED_REPORTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    reports[SAVED_COLUMNS].to_csv(ENTERED_REPORTS_FILE, index=False)


def clear_entered_reports():
    """Delete every saved entered report."""
    if ENTERED_REPORTS_FILE.exists():
        ENTERED_REPORTS_FILE.unlink()


def as_analysis_reports(saved):
    """Put saved reports in the same shape as simulated ones (ids E001, E002 ...)."""
    out = saved.copy()
    out["time"] = pd.to_datetime(out["time"])
    out["customers_affected"] = out["customers_affected"].astype(int)
    out.insert(0, "report_id", [f"E{i:03d}" for i in range(1, len(out) + 1)])
    out["true_incident_id"] = ENTERED_ID
    return out
