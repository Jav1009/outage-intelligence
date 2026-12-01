import numpy as np
import pandas as pd
from config import FACILITY_RADIUS_KM

EARTH_RADIUS_KM = 6371.0
NOT_GROUPED = -1


# This function turns grouped reports into a ranked list of possible incidents.
# Score = customers affected + points of every facility within the radius.
def rank_incidents(reports, groups, facilities, radius_km=FACILITY_RADIUS_KM):
    grouped = reports.assign(group=groups)
    grouped = grouped[grouped["group"] != NOT_GROUPED]
    if grouped.empty:
        return _empty_ranking()
    incidents = grouped.groupby("group").apply(_summarise_incident, include_groups=False)
    nearby = incidents.apply(lambda row: _facilities_near(row, facilities, radius_km), axis=1)
    incidents["facilities_nearby"] = nearby.map(lambda found: ", ".join(found["facility"]))
    incidents["facility_points"] = nearby.map(lambda found: int(found["points"].sum()))
    incidents["score"] = incidents["customers_affected"] + incidents["facility_points"]
    return _order(incidents)


# This function sums up the reports in one possible incident.
def _summarise_incident(group):
    return pd.Series({
        "lat": group["lat"].mean(),
        "lon": group["lon"].mean(),
        "parish": group["parish"].mode().iloc[0],
        "community": group["community"].mode().iloc[0],
        "reports": len(group),
        "customers_affected": int(group["customers_affected"].sum()),
        "first_report": group["time"].min(),
    })


# This function finds the facilities within the radius of an incident centre.
def _facilities_near(incident, facilities, radius_km):
    distance = distance_km(incident["lat"], incident["lon"], facilities["lat"], facilities["lon"])
    return facilities[distance <= radius_km]


# This function gives the straight-line distance in km between two points on Earth.
def distance_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = (np.radians(value) for value in (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))


# This function sorts incidents by score and numbers them 1, 2, 3...
def _order(incidents):
    ranked = incidents.sort_values(["score", "first_report"], ascending=[False, True])
    ranked = ranked.reset_index().rename(columns={"group": "incident_group"})
    ranked.insert(0, "rank", range(1, len(ranked) + 1))
    return ranked


# This function returns an empty ranking when no incidents were found.
def _empty_ranking():
    return pd.DataFrame(columns=[
        "rank", "incident_group", "lat", "lon", "parish", "community", "reports",
        "customers_affected", "first_report", "facilities_nearby", "facility_points", "score",
    ])
