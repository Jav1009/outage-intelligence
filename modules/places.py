import pandas as pd
from config import FACILITIES_FILE, COMMUNITIES_FILE

FACILITY_COLUMNS = {
    "Parish": "parish",
    "Community": "community",
    "Facility": "facility",
    "Type": "type",
    "Points": "points",
    "Latitude (approx)": "lat",
    "Longitude (approx)": "lon",
    "Notes": "notes",
}


# This function loads the facilities sheet (hospitals, police, fire, etc.).
# It returns one row per facility with short column names.
def load_facilities():
    facilities = pd.read_csv(FACILITIES_FILE, encoding="utf-8-sig")
    return facilities.rename(columns=FACILITY_COLUMNS)


# This function adds up the 2022 population of every community in each parish.
# It returns a table of parish and population.
def load_parish_population():
    communities = pd.read_csv(COMMUNITIES_FILE)
    totals = communities.groupby("Parish")["Population (2022)"].sum()
    return totals.rename("population").reset_index().rename(columns={"Parish": "parish"})


# This function loads the 2022 number of homes (dwellings) in every community.
# It returns one row per community with parish, community and homes.
def load_community_homes():
    communities = pd.read_csv(COMMUNITIES_FILE)
    communities = communities.rename(columns={"Parish": "parish", "Community": "community",
                                              "Dwellings (2022)": "homes"})
    return communities[["parish", "community", "homes"]]


# This function adds up the 2022 homes (dwellings) in each parish.
def load_parish_homes():
    homes = load_community_homes()
    return homes.groupby("parish", as_index=False)["homes"].sum()
