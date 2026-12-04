# tests/score_many_storms.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

from config import EPS_KM, MIN_SAMPLES, TEST_SEEDS
from modules.evaluate import score_storms, summarise_storms

SEEDS = TEST_SEEDS   # 10 fresh storms, never used for tuning

res = score_storms(SEEDS, EPS_KM, MIN_SAMPLES)
summary = summarise_storms(res)

text = (f"{len(SEEDS)} test storms (seeds {SEEDS[0]} to {SEEDS[-1]}), "
        f"locked settings {EPS_KM} km / {MIN_SAMPLES} reports\n\n"
        + summary.to_string())
print(text)
print("\nPer storm:\n" + res.pivot(index="seed", columns="method", values="accuracy").round(3).to_string())

pathlib.Path("docs").mkdir(exist_ok=True)
pathlib.Path("docs/multi_storm_results.txt").write_text(text, encoding="utf-8")