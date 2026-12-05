# config.py
from pathlib import Path

SEED_STORM1 = 42   # storm used for TUNING eps and min_samples
SEED_STORM2 = 7    # storm used for the REPORTED score (never tune on it)

# Storms used to choose and to check the settings (never mix the two)
TUNE_SEEDS = list(range(201, 211))   # used to choose eps and min_samples
TEST_SEEDS = list(range(301, 311))   # used once to report the score

# Messy storms (page 3 and the "Messy storm" choices). Tune on 401-410, test once on 501-510.
MESSY_TUNE_SEEDS = list(range(401, 411))
MESSY_TEST_SEEDS = list(range(501, 511))
MESSY = {
    "location_error_km": 0.30,   # extra phone/GPS error on every report
    "thin_incidents": 2,         # incidents stretched along a power line, not round
    "thin_length_km": 1.2,
    "shrink_chance": 0.30,       # chance an incident ends up with only 45-65% of its reports
    "duplicate_share": 0.12,     # share of reports repeated by the same household
    "late_share": 0.25,          # share of reports that arrive 30-150 minutes late
    "extra_noise": 12,           # extra isolated reports, spread about 4 km
}

# Best settings on the MESSY tuning storms (seeds 401-410), see tests/tune_messy_storms.py.
# Reported next to the locked clean settings, never instead of them.
MESSY_EPS_KM = 0.5
MESSY_MIN_SAMPLES = 2

STORM_START = "2026-11-20 18:00"

# 6 fictional zones (centres are made up, not real JPS zones)
ZONES = {
    "Zone Central": {"lat": 18.00, "lon": -76.85},
    "Zone North":   {"lat": 18.05, "lon": -76.80},
    "Zone East":    {"lat": 18.00, "lon": -76.80},
    "Zone West":    {"lat": 17.97, "lon": -76.92},
    "Zone South":   {"lat": 17.95, "lon": -76.88},
    "Zone Harbour": {"lat": 17.97, "lon": -76.74},
}

# Fictional hospitals (names and places are made up). A hospital counts for priority
# when it is within HOSPITAL_RADIUS_KM of the centre of a possible incident.
HOSPITALS = {
    "North General Hospital (fictional)":  {"lat": 18.05 - 0.2 * 0.009, "lon": -76.80 - 0.4 * 0.009},
    "South Community Hospital (fictional)": {"lat": 17.95 + 0.2 * 0.009, "lon": -76.88 - 0.3 * 0.009},
}
HOSPITAL_RADIUS_KM = 1.0

# One row per real incident:
# (zone, km east of zone centre, km north of zone centre, min reports, max reports)
INCIDENT_PLAN = [
    ("Zone North",   0.0,  0.0, 7, 11),  # 1  \ HARD CASE A: one zone, two
    ("Zone North",   1.2,  0.3, 6, 10),  # 2  / incidents, about 1.2 km apart
    ("Zone East",   -2.2,  0.0, 6, 10),  # 3  \ HARD CASE B: two incidents close
    ("Zone Central", 2.2,  0.0, 6, 10),  # 4  / together, across a zone border
    ("Zone West",    0.0,  0.0, 7, 11),  # 5
    ("Zone South",   0.0,  0.0, 7, 11),  # 6
    ("Zone Harbour", 0.0,  0.0, 4, 6),   # 7  small incident (tests min_samples)
]

N_NOISE = 12  # isolated one-off reports

DESCRIPTIONS = [
    "No power since evening",
    "Lights flickering then off",
    "Loud bang then power lost",
    "Sparks seen near pole",
    "Line down across road",
    "Whole street is dark",
]

# Re-tuned on 10 storms (seeds 201-210), see tests/tune_many_storms.py
EPS_KM = 0.4
MIN_SAMPLES = 3

# Priority rules (from the proposal)
CRITICAL_CUSTOMERS = 300   # 300 or more customers = Critical
HIGH_CUSTOMERS = 100       # 100 to 299 = High; under 100 = Routine

# Optional rules (stretch goal)
HAZARD_WORDS = ["sparks", "line down"]

# Jamaica map (works offline: the parish outlines are a small file in data/demo)
DATA_DIR = Path(__file__).parent / "data"
PARISHES_FILE = DATA_DIR / "demo" / "jamaica_parishes.geojson"
JAMAICA_BOUNDS = {"west": -78.7, "east": -75.9, "south": 17.5, "north": 18.8}
JAMAICA_LAT = (17.6, 18.6)     # a report outside these limits is not in Jamaica
JAMAICA_LON = (-78.5, -76.1)

# Reports typed in on page 4 are saved here (never used for the accuracy check)
ENTERED_REPORTS_FILE = DATA_DIR / "entered" / "entered_reports.csv"
MAX_CUSTOMERS_PER_REPORT = 500
LIVE_ID = 99      # true_incident_id for reports added in the sidebar (no answer key)
ENTERED_ID = 98   # true_incident_id for reports typed in on page 4 (no answer key)
