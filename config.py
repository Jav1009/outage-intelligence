from pathlib import Path

# This sets the seed so the same "random" data comes out every run.
SEED = 42

# These are the paths to the facility and community sheets.
DATA_DIR = Path(__file__).parent / "data" / "demo"
FACILITIES_FILE = DATA_DIR / "jamaica_facilities.csv"
COMMUNITIES_FILE = DATA_DIR / "jamaica_communities.csv"
PARISHES_FILE = DATA_DIR / "jamaica_parishes.geojson"

# This is where reports typed in on the Enter reports page are saved.
ENTERED_REPORTS_FILE = Path(__file__).parent / "data" / "entered" / "entered_reports.csv"

# This is the start time of the simulated storm.
STORM_START = "2026-11-20 18:00"

# These are the DBSCAN settings: reports within EPS_KM of each other join one group.
EPS_KM = 1.0
MIN_SAMPLES = 3

# This is how close (km) a facility must be to an incident to add its points.
FACILITY_RADIUS_KM = 2.0

# These are the made-up things a customer might say when reporting.
DESCRIPTIONS = [
    "No power since evening",
    "Lights flickering then off",
    "Loud bang then power lost",
    "Sparks seen near pole",
    "Line down across road",
    "Whole street is dark",
]
