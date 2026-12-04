# tests/score_storm2.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

from config import SEED_STORM2, EPS_KM, MIN_SAMPLES
from modules.simulate import generate_storm
from modules.cluster import cluster_reports, baseline_by_zone
from modules.evaluate import cluster_accuracy, incident_summary, incident_outcomes

storm2 = generate_storm(SEED_STORM2)
ai = cluster_reports(storm2, EPS_KM, MIN_SAMPLES)
base = baseline_by_zone(storm2)

lines = [
    f"STORM 2 RESULTS (eps = {EPS_KM} km, min_samples = {MIN_SAMPLES}, locked from the 10-storm tuning, Storm 2 not used)",
    f"Reports: {len(storm2)} | Real incidents: {storm2['true_incident_id'].nunique() - 1}",
    "",
    f"DBSCAN   accuracy {cluster_accuracy(ai):.0%} | {incident_summary(ai)}",
    f"Baseline accuracy {cluster_accuracy(base):.0%} | {incident_summary(base)}",
    "",
    f"DBSCAN outcome per real incident: {incident_outcomes(ai)}",
]
text = "\n".join(lines)
print(text)

pathlib.Path("docs").mkdir(exist_ok=True)
pathlib.Path("docs/storm2_results.txt").write_text(text, encoding="utf-8")