# tests/tune_many_storms.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

import pandas as pd
from modules.simulate import generate_storm
from modules.cluster import cluster_reports
from modules.evaluate import cluster_accuracy, incident_summary

TUNE_SEEDS = list(range(201, 211))   # tuning only. Never use these to report a score.
storms = {s: generate_storm(s) for s in TUNE_SEEDS}

rows = []
for eps in [0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.6, 0.7, 0.8, 1.0]:
    for ms in [2, 3, 4, 5]:
        accs, founds = [], []
        for storm in storms.values():
            out = cluster_reports(storm, eps, ms)
            accs.append(cluster_accuracy(out))
            founds.append(incident_summary(out)["found"])
        rows.append({
            "eps_km": eps, "min_samples": ms,
            "mean_accuracy": round(sum(accs) / len(accs), 3),
            "worst_accuracy": round(min(accs), 3),
            "mean_found_of_7": round(sum(founds) / len(founds), 2),
        })

table = pd.DataFrame(rows).sort_values(["mean_accuracy", "mean_found_of_7"], ascending=False)
print(table.head(12).to_string(index=False))