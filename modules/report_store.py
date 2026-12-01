import pandas as pd
from config import ENTERED_REPORTS_FILE
from modules.places import load_community_homes, load_parish_homes

REPORT_COLUMNS = ["time", "lat", "lon", "parish", "community", "description", "customers_affected"]
JAMAICA_LAT = (17.6, 18.6)
JAMAICA_LON = (-78.5, -76.1)


# This function loads the reports typed in on the Enter reports page.
# It returns an empty table if nothing has been saved yet.
def load_entered_reports():
    if not ENTERED_REPORTS_FILE.exists():
        return pd.DataFrame(columns=REPORT_COLUMNS)
    reports = pd.read_csv(ENTERED_REPORTS_FILE, parse_dates=["time"])
    return reports[REPORT_COLUMNS]


# This function saves the full list of entered reports to the CSV file.
def save_entered_reports(reports):
    ENTERED_REPORTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    reports[REPORT_COLUMNS].to_csv(ENTERED_REPORTS_FILE, index=False)


# This function adds one checked report to the saved list.
# It raises ValueError with the problems if the report is not valid.
def add_entered_report(report):
    problems = check_report(report)
    if problems:
        raise ValueError(problems)
    reports = load_entered_reports()
    new_row = pd.DataFrame([report])[REPORT_COLUMNS]
    combined = new_row if reports.empty else pd.concat([reports, new_row], ignore_index=True)
    check_and_save_reports(combined)


# This function saves the full list only if no community or parish goes over its number of homes.
# It raises ValueError with the problems if a total is too high.
def check_and_save_reports(reports):
    problems = check_home_limits(reports)
    if problems:
        raise ValueError(problems)
    save_entered_reports(reports)


# This function checks the customer totals against the homes (dwellings) in the communities sheet.
# A community in the sheet uses its own homes; every parish uses the parish total.
def check_home_limits(reports):
    if reports.empty:
        return []
    totals = reports.assign(customers_affected=reports["customers_affected"].astype(int))
    return _community_problems(totals) + _parish_problems(totals)


# This function finds communities whose reports add up to more customers than homes there.
def _community_problems(reports):
    totals = reports.groupby(["parish", "community"], as_index=False)["customers_affected"].sum()
    known = totals.merge(load_community_homes(), on=["parish", "community"])
    over = known[known["customers_affected"] > known["homes"]]
    return [
        f"Customers affected: {row.community} ({row.parish}) would total {row.customers_affected:,}, "
        f"but it only has {row.homes:,} homes (2022)."
        for row in over.itertuples()
    ]


# This function finds parishes whose reports add up to more customers than homes there.
def _parish_problems(reports):
    totals = reports.groupby("parish", as_index=False)["customers_affected"].sum()
    known = totals.merge(load_parish_homes(), on="parish")
    over = known[known["customers_affected"] > known["homes"]]
    return [
        f"Customers affected: {row.parish} would total {row.customers_affected:,}, "
        f"but the parish only has {row.homes:,} homes (2022)."
        for row in over.itertuples()
    ]


# This function checks a report and returns a list of problems, each naming the box that is wrong.
def check_report(report):
    problems = []
    if not str(report.get("community", "")).strip():
        problems.append("Community: type the community or district name.")
    if not str(report.get("description", "")).strip():
        problems.append("What happened: pick or type what the customer said.")
    if not JAMAICA_LAT[0] <= report.get("lat", 0) <= JAMAICA_LAT[1]:
        problems.append(f"Latitude: must be between {JAMAICA_LAT[0]} and {JAMAICA_LAT[1]} to be in Jamaica.")
    if not JAMAICA_LON[0] <= report.get("lon", 0) <= JAMAICA_LON[1]:
        problems.append(f"Longitude: must be between {JAMAICA_LON[0]} and {JAMAICA_LON[1]} to be in Jamaica.")
    if report.get("customers_affected", 0) < 1:
        problems.append("Customers affected: must be 1 or more.")
    return problems


# This function puts entered reports in the same shape as simulated ones.
# Entered reports have no answer key, so true_incident is left blank.
def as_analysis_reports(reports):
    shaped = reports.copy()
    shaped["time"] = pd.to_datetime(shaped["time"])
    shaped["customers_affected"] = shaped["customers_affected"].astype(int)
    shaped["true_incident"] = pd.NA
    shaped["source"] = "Entered"
    return shaped
