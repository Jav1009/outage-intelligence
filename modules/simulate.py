# modules/simulate.py
import numpy as np
import pandas as pd
from config import ZONES, INCIDENT_PLAN, N_NOISE, DESCRIPTIONS, STORM_START, HAZARD_WORDS
KM = 0.009  # about 1 km in degrees (good enough for a simulation)


def generate_storm(seed):
    """Make one fictional storm of outage reports.

    true_incident_id: 1, 2, 3... = real incident, 0 = isolated one-off report.
    This column is the 'answer key'. The AI never sees it.
    """
    rng = np.random.default_rng(seed)
    start = pd.Timestamp(STORM_START)
    rows = []

    for inc_id, (zone, east, north, n_lo, n_hi) in enumerate(INCIDENT_PLAN, start=1):
        # Small random nudge so Storm 1 and Storm 2 are different storms
        centre_lat = ZONES[zone]["lat"] + (north + rng.normal(0, 0.15)) * KM
        centre_lon = ZONES[zone]["lon"] + (east + rng.normal(0, 0.15)) * KM
        incident_start = start + pd.Timedelta(minutes=int(rng.integers(0, 180)))

        for _ in range(int(rng.integers(n_lo, n_hi + 1))):
            rows.append(
                {
                    "time": incident_start
                    + pd.Timedelta(minutes=int(rng.integers(0, 25))),
                    "latitude": centre_lat + rng.normal(0, 0.25) * KM,  # ~250 m spread
                    "longitude": centre_lon + rng.normal(0, 0.25) * KM,
                    "service_zone": zone,
                    "description": str(rng.choice(DESCRIPTIONS)),
                    "customers_affected": int(rng.integers(3, 50)),
                    "true_incident_id": inc_id,
                }
            )

    for _ in range(N_NOISE):
        zone = str(rng.choice(list(ZONES)))
        rows.append(
            {
                "time": start + pd.Timedelta(minutes=int(rng.integers(0, 240))),
                "latitude": ZONES[zone]["lat"] + rng.normal(0, 3) * KM,  # ~3 km spread
                "longitude": ZONES[zone]["lon"] + rng.normal(0, 3) * KM,
                "service_zone": zone,
                "description": str(rng.choice(DESCRIPTIONS)),
                "customers_affected": int(rng.integers(1, 5)),
                "true_incident_id": 0,
            }
        )

    df = pd.DataFrame(rows).sort_values("time").reset_index(drop=True)
    df.insert(0, "report_id", [f"R{i:03d}" for i in range(1, len(df) + 1)])
    return assign_wording (df, seed)

def make_live_reports(zone, east_km, north_km, n, first_time, seed, start_number=1, description=None):
    """Make n demo reports near a spot you choose (km from a zone centre)."""
    rng = np.random.default_rng(seed)
    rows = []
    for k in range(n):
        rows.append({
            "report_id": f"L{start_number + k:03d}",
            "time": first_time + pd.Timedelta(minutes=int(rng.integers(0, 10))),
            "latitude": ZONES[zone]["lat"] + (north_km + rng.normal(0, 0.25)) * KM,
            "longitude": ZONES[zone]["lon"] + (east_km + rng.normal(0, 0.25)) * KM,
            "service_zone": zone,
            "description": description or str(rng.choice(DESCRIPTIONS)),
            "customers_affected": int(rng.integers(3, 50)),
            "true_incident_id": 99,   # 99 = live demo incident
        })
    return pd.DataFrame(rows)

HAZARD_DESCRIPTIONS = [d for d in DESCRIPTIONS if any(w in d.lower() for w in HAZARD_WORDS)]
NORMAL_DESCRIPTIONS = [d for d in DESCRIPTIONS if d not in HAZARD_DESCRIPTIONS]


def assign_wording(df, seed):
    """Put hazard wording in only SOME incidents (plus a few isolated reports).

    Uses its own random generator, so locations, times and scores do not change.
    """
    rng = np.random.default_rng(seed + 5000)
    out = df.copy()
    incident_ids = sorted(i for i in out["true_incident_id"].unique() if i != 0)
    n_hazard = max(1, round(len(incident_ids) * 0.3))        # about 2 of 7
    hazard_incidents = set(int(i) for i in rng.choice(incident_ids, size=n_hazard, replace=False))

    for idx, row in out.iterrows():
        inc = int(row["true_incident_id"])
        if inc in hazard_incidents:
            pool = HAZARD_DESCRIPTIONS if rng.random() < 0.6 else NORMAL_DESCRIPTIONS
        elif inc == 0:
            pool = HAZARD_DESCRIPTIONS if rng.random() < 0.15 else NORMAL_DESCRIPTIONS
        else:
            pool = NORMAL_DESCRIPTIONS
        out.at[idx, "description"] = str(rng.choice(pool))
    return out