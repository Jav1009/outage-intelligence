# tests/tune_messy_storms.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

import pandas as pd
from config import MESSY_TUNE_SEEDS
from modules.simulate import generate_storm
from modules.cluster import cluster_reports
from modules.evaluate import cluster_accuracy, incident_summary

# Tuning only (seeds 401-410). Never report a score from these storms.
storms = [generate_storm(s, messy=True) for s in MESSY_TUNE_SEEDS]
rows = []
for eps in [0.2, 0.3, 0.4, 0.5, 0.6, 0.8]:
    for ms in [2, 3, 4, 5]:
        outs = [cluster_reports(s, eps, ms) for s in storms]
        accs = [cluster_accuracy(o) for o in outs]
        rows.append({"eps_km": eps, "min_samples": ms,
                     "mean_accuracy": round(sum(accs) / len(accs), 3),
                     "worst_accuracy": round(min(accs), 3),
                     "mean_found_of_7": round(sum(incident_summary(o)["found"] for o in outs) / len(outs), 2)})
table = pd.DataFrame(rows).sort_values(["mean_accuracy", "mean_found_of_7"], ascending=False)
text = "Messy TUNING storms (seeds 401 to 410). Top 10 settings:\n\n" + table.head(10).to_string(index=False)
print(text)
(pathlib.Path(__file__).resolve().parent.parent / "docs" / "messy_tuning_results.txt").write_text(text + "\n")
