# modules/cluster.py
import numpy as np
from sklearn.cluster import DBSCAN

EARTH_RADIUS_KM = 6371.0


def cluster_reports(df, eps_km=0.5, min_samples=3):
    """Group nearby reports into possible incidents with DBSCAN.

    predicted_incident_id: 1, 2, 3... = possible incident, 0 = isolated report.
    """
    coords = np.radians(df[["latitude", "longitude"]].to_numpy())
    model = DBSCAN(
        eps=eps_km / EARTH_RADIUS_KM,   # km -> radians
        min_samples=min_samples,
        metric="haversine",
        algorithm="ball_tree",
    )
    labels = model.fit_predict(coords)   # DBSCAN: -1 = noise
    out = df.copy()
    out["predicted_incident_id"] = labels + 1   # 0 = isolated, 1+ = incident
    return out


def baseline_by_zone(df):
    """No-AI baseline: every report in the same zone = one 'incident'."""
    out = df.copy()
    codes = {z: i + 1 for i, z in enumerate(sorted(df["service_zone"].unique()))}
    out["predicted_incident_id"] = out["service_zone"].map(codes)
    return out

def baseline_distance_rule(df, eps_km=0.6):
    """No-minimum baseline: join any reports within eps_km of each other.

    Same distance rule as DBSCAN, but with the minimum-group-size rule switched
    off. A report that ends up alone is treated as isolated.
    """
    out = cluster_reports(df, eps_km=eps_km, min_samples=1)
    sizes = out["predicted_incident_id"].map(out["predicted_incident_id"].value_counts())
    out.loc[sizes == 1, "predicted_incident_id"] = 0
    return out