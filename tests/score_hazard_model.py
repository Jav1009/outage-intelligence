# tests/score_hazard_model.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

import pandas as pd
from config import MESSY_TEST_SEEDS
from modules.simulate import generate_storm
from modules.hazard import hazard_scores, model_hazard, load_model
from modules.priority import is_hazard
from modules.wording import true_hazard

# Train on seeds 401-410 wording, test on seeds 501-510 (wording the model never saw).
model = load_model()
text = pd.concat([generate_storm(s, messy=True)["description"] for s in MESSY_TEST_SEEDS]).reset_index(drop=True)
scores = hazard_scores(text, model)

# Which phrases did each method get wrong?
phrases = pd.DataFrame({"phrase": text, "is_hazard": text.map(true_hazard),
                        "keywords": is_hazard(text), "model": model_hazard(text, model)})
wrong = phrases[(phrases["keywords"] != phrases["is_hazard"]) | (phrases["model"] != phrases["is_hazard"])]
wrong = wrong.groupby(["phrase", "is_hazard", "keywords", "model"]).size().reset_index(name="reports")

out = (f"Hazard wording, {len(text)} reports from 10 messy TEST storms (seeds {MESSY_TEST_SEEDS[0]} to {MESSY_TEST_SEEDS[-1]})\n"
       "Model trained on seeds 401-410 wording only; test wording is different.\n\n"
       + scores.round(3).to_string() + "\n\nPhrases either method got wrong:\n\n" + wrong.to_string(index=False))
print(out)
(pathlib.Path(__file__).resolve().parent.parent / "docs" / "hazard_results.txt").write_text(out + "\n")
