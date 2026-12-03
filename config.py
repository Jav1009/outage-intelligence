# config.py
SEED_STORM1 = 42   # storm used for TUNING eps and min_samples
SEED_STORM2 = 7    # storm used for the REPORTED score (never tune on it)

STORM_START = "2026-11-20 18:00"

# 6 fictional zones (centres are made up, not real JPS zones)
ZONES = {
    "Zone Central": {"lat": 18.00, "lon": -76.85, "hospital": False},
    "Zone North":   {"lat": 18.05, "lon": -76.80, "hospital": True},
    "Zone East":    {"lat": 18.00, "lon": -76.80, "hospital": False},
    "Zone West":    {"lat": 17.97, "lon": -76.92, "hospital": False},
    "Zone South":   {"lat": 17.95, "lon": -76.88, "hospital": True},   # was 17.93, -76.85
    "Zone Harbour": {"lat": 17.97, "lon": -76.74, "hospital": False},  # was 17.95, -76.78                                      
}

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

# Chosen on Storm 1 only (see tests/tune_storm1.py)
EPS_KM = 0.6
MIN_SAMPLES = 3

# Priority rules (from the proposal)
CRITICAL_CUSTOMERS = 300   # 300 or more customers = Critical
HIGH_CUSTOMERS = 100       # 100 to 299 = High; under 100 = Routine

# Optional rules (stretch goal)
HAZARD_WORDS = ["sparks", "line down"]
HAZARD_MIN_REPORTS = 3   # hazard reports needed to raise an incident one level