# modules/priority.py
import numpy as np
import pandas as pd
from config import (HOSPITALS, HOSPITAL_RADIUS_KM, CRITICAL_CUSTOMERS,
                    HIGH_CUSTOMERS, HAZARD_WORDS)

LEVEL_ORDER = {"Critical": 0, "High": 1, "Routine": 2}


def distance_km(lat1, lon1, lat2, lon2):
    """Straight-line distance in km between two points on Earth (haversine)."""
    lat1, lon1, lat2, lon2 = (np.radians(v) for v in (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(a))


def nearest_hospital(lat, lon):
    """(name, km) of the closest fictional hospital, or None if there are none."""
    if not HOSPITALS:
        return None
    return min(((name, float(distance_km(lat, lon, h["lat"], h["lon"])))
                for name, h in HOSPITALS.items()), key=lambda pair: pair[1])


def priority_level(customers, hospital=None):
    """Return (level, reason) using the written rules.

    hospital is (name, km) of the closest hospital to the incident centre, or None.
    Critical: a fictional hospital within HOSPITAL_RADIUS_KM, OR 300+ customers.
    High:     100 to 299 customers.
    Routine:  under 100 customers.
    """
    if hospital is not None and hospital[1] <= HOSPITAL_RADIUS_KM:
        return "Critical", f"{hospital[0]} is {hospital[1]:.1f} km away"
    if customers >= CRITICAL_CUSTOMERS:
        return "Critical", f"{customers} customers affected (300+)"
    if customers >= HIGH_CUSTOMERS:
        return "High", f"{customers} customers affected (100 to 299)"
    return "Routine", f"{customers} customers affected (under 100)"


def is_hazard(descriptions):
    """True for each report whose wording mentions a hazard word."""
    text = descriptions.str.lower()
    hit = pd.Series(False, index=descriptions.index)
    for word in HAZARD_WORDS:
        hit |= text.str.contains(word, regex=False)
    return hit


def build_priority_list(df, pred_col="predicted_incident_id", hazard_fn=None):
    """One row per possible incident, ranked most urgent first.

    Tie-break: more customers first, then more reports.
    The Safety check column is information only. It never changes the level.
    hazard_fn(descriptions) -> True/False per report; default is the keyword rule.
    """
    hazard_fn = hazard_fn or is_hazard
    columns = ["rank", "incident", "priority", "reason", "safety",
               "customers_affected", "reports", "zones", "first_report",
               "latitude", "longitude"]
    rows = []
    for inc_id, g in df[df[pred_col] != 0].groupby(pred_col):
        zones = sorted(g["service_zone"].unique())
        customers = int(g["customers_affected"].sum())
        centre_lat, centre_lon = g["latitude"].mean(), g["longitude"].mean()
        level, reason = priority_level(customers, nearest_hospital(centre_lat, centre_lon))
        hazards = int(hazard_fn(g["description"]).sum())
        rows.append({
            "incident": inc_id,
            "priority": level,
            "reason": reason,
            "safety": f"Safety check: {hazards} hazard report(s)" if hazards else "",
            "customers_affected": customers,
            "reports": len(g),
            "zones": ", ".join(zones),
            "latitude": centre_lat,
            "longitude": centre_lon,
            "first_report": g["time"].min(),
        })

    if not rows:
        return pd.DataFrame(columns=columns)

    out = pd.DataFrame(rows)
    out["_order"] = out["priority"].map(LEVEL_ORDER)
    out = out.sort_values(["_order", "customers_affected", "reports"],
                          ascending=[True, False, False]).drop(columns="_order")
    out.insert(0, "rank", range(1, len(out) + 1))
    return out.reset_index(drop=True)


def isolated_hazard_reports(df, pred_col="predicted_incident_id", hazard_fn=None):
    """Isolated reports that mention a hazard word (a downed line is a safety issue
    even when nobody else nearby reported it)."""
    hazard_fn = hazard_fn or is_hazard
    iso = df[df[pred_col] == 0]
    keep = ["report_id", "time", "service_zone", "description",
            "customers_affected", "latitude", "longitude"]
    return iso[hazard_fn(iso["description"])][keep].reset_index(drop=True)