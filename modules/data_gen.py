import numpy as np
import pandas as pd
from config import DESCRIPTIONS, SEED, STORM_START
from modules.places import load_facilities, load_parish_population

INCIDENT_CENTRE_SPREAD = 0.01   # about 1 km from the chosen facility
INCIDENT_REPORT_SPREAD = 0.003  # about 300 m between reports of one incident
ISOLATED_SPREAD = 0.04          # about 4 km, so one-off reports are scattered


# This function makes fictional outage reports placed around real facilities.
# true_incident is 1, 2, 3... for reports from one incident and 0 for one-off reports.
def generate_reports(n_incidents=6, n_noise=10, seed=SEED):
    rng = np.random.default_rng(seed)
    facilities = load_facilities()
    weights = _facility_weights(facilities)
    start = pd.Timestamp(STORM_START)
    rows = []
    for incident in range(1, n_incidents + 1):
        rows += _incident_reports(rng, facilities, weights, start, incident)
    for _ in range(n_noise):
        rows.append(_isolated_report(rng, facilities, weights, start))
    return pd.DataFrame(rows).sort_values("time").reset_index(drop=True)


# This function gives each facility a chance of being picked based on its parish population.
# Busy parishes get more reports than quiet ones.
def _facility_weights(facilities):
    population = load_parish_population().set_index("parish")["population"]
    per_parish = facilities["parish"].map(facilities["parish"].value_counts())
    weights = facilities["parish"].map(population).fillna(population.mean()) / per_parish
    return (weights / weights.sum()).to_numpy()


# This function picks one facility at random using the parish weights.
def _pick_facility(rng, facilities, weights):
    return facilities.iloc[rng.choice(len(facilities), p=weights)]


# This function makes the group of reports for one incident.
# The reports are bunched close together and arrive within 25 minutes.
def _incident_reports(rng, facilities, weights, start, incident):
    place = _pick_facility(rng, facilities, weights)
    centre_lat = place["lat"] + rng.normal(0, INCIDENT_CENTRE_SPREAD)
    centre_lon = place["lon"] + rng.normal(0, INCIDENT_CENTRE_SPREAD)
    incident_start = start + pd.Timedelta(minutes=int(rng.integers(0, 180)))
    reports = []
    for _ in range(int(rng.integers(5, 12))):
        reports.append(_report(
            rng, place,
            time=incident_start + pd.Timedelta(minutes=int(rng.integers(0, 25))),
            lat=centre_lat + rng.normal(0, INCIDENT_REPORT_SPREAD),
            lon=centre_lon + rng.normal(0, INCIDENT_REPORT_SPREAD),
            customers=int(rng.integers(1, 40)),
            incident=incident,
        ))
    return reports


# This function makes one report that does not belong to any incident.
def _isolated_report(rng, facilities, weights, start):
    place = _pick_facility(rng, facilities, weights)
    return _report(
        rng, place,
        time=start + pd.Timedelta(minutes=int(rng.integers(0, 240))),
        lat=place["lat"] + rng.normal(0, ISOLATED_SPREAD),
        lon=place["lon"] + rng.normal(0, ISOLATED_SPREAD),
        customers=int(rng.integers(1, 5)),
        incident=0,
    )


# This function builds one report row.
def _report(rng, place, time, lat, lon, customers, incident):
    return {
        "time": time,
        "lat": lat,
        "lon": lon,
        "parish": place["parish"],
        "community": place["community"],
        "description": str(rng.choice(DESCRIPTIONS)),
        "customers_affected": customers,
        "true_incident": incident,
    }
