import numpy as np
from sklearn.cluster import DBSCAN
from config import EPS_KM, MIN_SAMPLES

EARTH_RADIUS_KM = 6371.0


# This function groups nearby reports into possible incidents with DBSCAN.
# It returns a list of group numbers, with -1 for reports left on their own.
def cluster_reports(reports, eps_km=EPS_KM, min_samples=MIN_SAMPLES):
    points = np.radians(reports[["lat", "lon"]].to_numpy())
    model = DBSCAN(
        eps=eps_km / EARTH_RADIUS_KM,
        min_samples=min_samples,
        metric="haversine",
        algorithm="ball_tree",
    )
    return model.fit_predict(points)


# This function is the no-AI baseline: every report in the same community is one group.
# It returns a list of group numbers.
def group_by_community(reports):
    return reports["community"].astype("category").cat.codes.to_numpy()
