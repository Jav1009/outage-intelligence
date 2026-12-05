# modules/simulate.py
import numpy as np
import pandas as pd
from config import (ZONES, INCIDENT_PLAN, N_NOISE, DESCRIPTIONS, STORM_START, HAZARD_WORDS,
                    MESSY, MESSY_TUNE_SEEDS)
from modules.wording import bank
KM = 0.009  # about 1 km in degrees (good enough for a simulation)


def generate_storm(seed, messy=False):
    """Make one fictional storm of outage reports.

    messy=True adds real-world mess (see make_messy). The clean storm is unchanged.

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
    df = assign_wording(df, seed)
    return make_messy(df, seed) if messy else df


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


def make_messy(df, seed):
    """Turn a clean storm into a messy one. Uses its own random generator.

    Adds: phone location error, incidents stretched along a power line, small incidents,
    duplicate reports, late reports, extra isolated reports, and varied wording.
    The answer key (true_incident_id) stays correct.
    """
    rng = np.random.default_rng(seed + 9000)
    out = df.copy()
    ids = sorted(int(i) for i in out["true_incident_id"].unique() if i != 0)
    thin = set(int(i) for i in rng.choice(ids, size=min(MESSY["thin_incidents"], len(ids)), replace=False))

    # 1. thin incidents along a line; other incidents get extra location error
    for inc in ids:
        rows = out.index[out["true_incident_id"] == inc]
        if inc in thin:
            lat0, lon0 = out.loc[rows, "latitude"].mean(), out.loc[rows, "longitude"].mean()
            angle = rng.uniform(0, np.pi)
            along = rng.uniform(-0.5, 0.5, len(rows)) * MESSY["thin_length_km"]
            across = rng.normal(0, 0.08, len(rows))
            out.loc[rows, "latitude"] = lat0 + (along * np.sin(angle) + across * np.cos(angle)) * KM
            out.loc[rows, "longitude"] = lon0 + (along * np.cos(angle) - across * np.sin(angle)) * KM
        else:
            out.loc[rows, "latitude"] += rng.normal(0, MESSY["location_error_km"], len(rows)) * KM
            out.loc[rows, "longitude"] += rng.normal(0, MESSY["location_error_km"], len(rows)) * KM

    # 2. some incidents end up with far fewer reports
    drop = []
    for inc in ids:
        if rng.random() < MESSY["shrink_chance"]:
            rows = list(out.index[out["true_incident_id"] == inc])
            keep = max(2, round(len(rows) * rng.uniform(0.45, 0.65)))
            drop += [int(r) for r in rng.choice(rows, size=len(rows) - keep, replace=False)]
    out = out.drop(index=drop)

    # 3. duplicates: the same household reports twice, a few minutes later
    real = out.index[out["true_incident_id"] != 0]
    n_dup = round(len(real) * MESSY["duplicate_share"])
    dups = out.loc[rng.choice(real, size=n_dup, replace=False)].copy()
    dups["time"] += pd.to_timedelta(rng.integers(2, 21, len(dups)), unit="m")
    dups["latitude"] += rng.normal(0, 0.05, len(dups)) * KM
    dups["longitude"] += rng.normal(0, 0.05, len(dups)) * KM
    out = pd.concat([out, dups])

    # 4. late reports
    real = out.index[out["true_incident_id"] != 0]
    late = rng.random(len(out)) < MESSY["late_share"]
    late &= (out["true_incident_id"] != 0).to_numpy()
    out.loc[late, "time"] += pd.to_timedelta(rng.integers(30, 151, int(late.sum())), unit="m")

    # 5. extra isolated reports, spread wider
    zone_names = list(ZONES)
    extra = []
    for _ in range(MESSY["extra_noise"]):
        zone = str(rng.choice(zone_names))
        extra.append({
            "time": pd.Timestamp(STORM_START) + pd.Timedelta(minutes=int(rng.integers(0, 300))),
            "latitude": ZONES[zone]["lat"] + rng.normal(0, 4) * KM,
            "longitude": ZONES[zone]["lon"] + rng.normal(0, 4) * KM,
            "service_zone": zone, "description": "",
            "customers_affected": int(rng.integers(1, 5)), "true_incident_id": 0,
        })
    out = pd.concat([out.drop(columns="report_id"), pd.DataFrame(extra)], ignore_index=True)

    # 6. varied wording from the TRAIN or TEST bank
    out = out.sort_values("time").reset_index(drop=True)
    out.insert(0, "report_id", [f"R{i:03d}" for i in range(1, len(out) + 1)])
    return assign_varied_wording(out, seed)


def assign_varied_wording(df, seed):
    """Hazard wording in about 30% of incidents (60% of their reports) and 15% of isolated
    reports. Seeds 401-410 use TRAIN wording; every other messy storm uses held-out TEST wording."""
    hazard_pool, normal_pool = bank("train" if seed in MESSY_TUNE_SEEDS else "test")
    rng = np.random.default_rng(seed + 9100)
    out = df.copy()
    ids = sorted(int(i) for i in out["true_incident_id"].unique() if i != 0)
    hazard_inc = set(int(i) for i in rng.choice(ids, size=max(1, round(len(ids) * 0.3)), replace=False))
    words = []
    for inc in out["true_incident_id"]:
        inc = int(inc)
        p_hazard = 0.6 if inc in hazard_inc else (0.15 if inc == 0 else 0.0)
        pool = hazard_pool if rng.random() < p_hazard else normal_pool
        words.append(str(rng.choice(pool)))
    out["description"] = words
    return out
