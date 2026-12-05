# tests/score_messy_storms.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

from config import EPS_KM, MIN_SAMPLES, MESSY_EPS_KM, MESSY_MIN_SAMPLES, MESSY_TEST_SEEDS
from modules.evaluate import score_messy_storms

# 10 fresh MESSY storms (seeds 501-510). Report what this says, whatever it says.
summary = score_messy_storms(MESSY_TEST_SEEDS, EPS_KM, MIN_SAMPLES, MESSY_EPS_KM, MESSY_MIN_SAMPLES)

text = (f"10 MESSY test storms (seeds {MESSY_TEST_SEEDS[0]} to {MESSY_TEST_SEEDS[-1]})\n"
        f"Locked clean settings {EPS_KM} km / {MIN_SAMPLES}; messy-tuned {MESSY_EPS_KM} km / {MESSY_MIN_SAMPLES} "
        "(chosen on seeds 401-410)\n\n" + summary.to_string())
print(text)
(pathlib.Path(__file__).resolve().parent.parent / "docs" / "messy_storm_results.txt").write_text(text + "\n")
