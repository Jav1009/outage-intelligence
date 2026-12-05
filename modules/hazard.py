# modules/hazard.py
"""Second AI step: a small text model that flags reports that sound dangerous
(a wire down, sparks, fire), even when the exact keywords are missing.

It only feeds the Safety check note. It never changes a priority level."""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline, make_union

from config import MESSY_TUNE_SEEDS
from modules.priority import is_hazard as keyword_hazard
from modules.simulate import generate_storm
from modules.wording import true_hazard

MODEL_FILE = Path(__file__).resolve().parent.parent / "models" / "hazard_model.joblib"
THRESHOLD = 0.5


def training_data():
    """Reports from the messy TUNING storms (seeds 401-410) and their hazard answers."""
    text = pd.concat([generate_storm(s, messy=True)["description"] for s in MESSY_TUNE_SEEDS])
    return text.reset_index(drop=True), text.map(true_hazard).astype(int)


def build_model():
    """TF-IDF on words and on letter groups (so typos like 'sparkin' still match) + logistic regression."""
    features = make_union(
        TfidfVectorizer(ngram_range=(1, 2), lowercase=True),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True),
    )
    return make_pipeline(features, LogisticRegression(class_weight="balanced", max_iter=1000))


def train_and_save():
    """Train on the tuning storms and save the model in models/."""
    text, label = training_data()
    model = build_model().fit(text, label)
    MODEL_FILE.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_FILE)
    return model


def load_model():
    """Saved model if it loads; otherwise train a fresh one (takes about a second)."""
    try:
        return joblib.load(MODEL_FILE)
    except Exception:
        return train_and_save()


def model_hazard(descriptions, model=None):
    """True for each report the text model thinks is a hazard."""
    model = model or load_model()
    if len(descriptions) == 0:
        return pd.Series(False, index=descriptions.index)
    prob = model.predict_proba(descriptions.astype(str))[:, 1]
    return pd.Series(prob >= THRESHOLD, index=descriptions.index)


def hazard_scores(descriptions, model=None):
    """Precision and recall of the keyword rule and the text model on any list of reports."""
    truth = descriptions.map(true_hazard)
    rows = []
    for name, flagged in (("Keywords (baseline)", keyword_hazard(descriptions)),
                          ("Text model", model_hazard(descriptions, model))):
        tp = int((flagged & truth).sum())
        fp = int((flagged & ~truth).sum())
        fn = int((~flagged & truth).sum())
        rows.append({"method": name,
                     "precision": tp / (tp + fp) if tp + fp else float("nan"),
                     "recall": tp / (tp + fn) if tp + fn else float("nan"),
                     "caught": tp, "missed": fn, "false_alarms": fp})
    return pd.DataFrame(rows).set_index("method")
