# tests/tune_storm1.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

import pandas as pd
from config import SEED_STORM1
from modules.simulate import generate_storm
from modules.cluster import cluster_reports, baseline_by_zone
from modules.evaluate import cluster_accuracy, incident_summary

storm1 = generate_storm(SEED_STORM1)

base = baseline_by_zone(storm1)
print(f"Baseline (by zone) on Storm 1: accuracy {cluster_accuracy(base):.0%}, "
      f"{incident_summary(base)}\n")

rows = []
for eps in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0, 1.2, 1.5]:
    for ms in [2, 3, 4, 5, 6]:
        out = cluster_reports(storm1, eps, ms)
        rows.append({"eps_km": eps, "min_samples": ms,
                     "accuracy": round(cluster_accuracy(out), 3),
                     **incident_summary(out)})

table = pd.DataFrame(rows).sort_values(["found", "accuracy"], ascending=False)
print(table.head(10).to_string(index=False))