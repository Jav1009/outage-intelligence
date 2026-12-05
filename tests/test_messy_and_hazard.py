# tests/test_messy_and_hazard.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

import pandas as pd
from config import MESSY_TUNE_SEEDS, MESSY_TEST_SEEDS
from modules.simulate import generate_storm
from modules.cluster import cluster_reports
from modules.evaluate import cluster_accuracy
from modules.hazard import load_model, model_hazard, hazard_scores
from modules.priority import is_hazard, build_priority_list
from modules.wording import HAZARD_TRAIN, HAZARD_TEST, NORMAL_TRAIN, NORMAL_TEST, true_hazard


def test_clean_storm_is_unchanged_by_the_messy_option():
    clean = generate_storm(7)
    assert len(clean) == 68
    assert round(cluster_accuracy(cluster_reports(clean, 0.4, 3)), 3) == 0.897
    assert generate_storm(7, messy=False).equals(clean)


def test_messy_storm_is_repeatable_and_messier():
    a, b = generate_storm(501, messy=True), generate_storm(501, messy=True)
    assert a.equals(b)
    assert (a["true_incident_id"] == 0).sum() > (generate_storm(501)["true_incident_id"] == 0).sum()
    assert a["report_id"].is_unique and a["report_id"].iloc[0] == "R001"
    assert set(a["true_incident_id"]) >= {0, 1}          # answer key kept


def test_messy_storms_score_lower_than_clean_with_locked_settings():
    clean = [cluster_accuracy(cluster_reports(generate_storm(s), 0.4, 3)) for s in range(301, 306)]
    messy = [cluster_accuracy(cluster_reports(generate_storm(s, True), 0.4, 3)) for s in MESSY_TEST_SEEDS[:5]]
    assert sum(messy) / 5 < sum(clean) / 5


def test_train_and_test_wording_do_not_overlap():
    assert not (set(HAZARD_TRAIN) | set(NORMAL_TRAIN)) & (set(HAZARD_TEST) | set(NORMAL_TEST))
    train = pd.concat([generate_storm(s, True)["description"] for s in MESSY_TUNE_SEEDS[:3]])
    test = pd.concat([generate_storm(s, True)["description"] for s in MESSY_TEST_SEEDS[:3]])
    assert not set(train) & set(test)


def test_hazard_answer_key():
    assert true_hazard("Sparks seen near pole") and true_hazard("Transformer is smoking")
    assert not true_hazard("No sparks, no fire, just no power")


def test_keywords_still_work_and_model_catches_unseen_wording():
    model = load_model()
    words = pd.Series(["Sparks seen near pole", "Burning smell coming from the utility box",
                       "Whole street is dark"])
    assert is_hazard(words).tolist() == [True, False, False]
    assert model_hazard(words, model).tolist() == [True, True, False]


def test_hazard_scores_have_the_expected_shape():
    text = pd.concat([generate_storm(s, True)["description"] for s in MESSY_TEST_SEEDS[:2]]).reset_index(drop=True)
    scores = hazard_scores(text)
    assert list(scores.index) == ["Keywords (baseline)", "Text model"]
    assert scores.loc["Text model", "recall"] > scores.loc["Keywords (baseline)", "recall"]


def test_priority_list_accepts_the_text_model():
    df = cluster_reports(generate_storm(501, True), 0.5, 2)
    keyword = build_priority_list(df)
    model = build_priority_list(df, hazard_fn=lambda d: model_hazard(d))
    assert list(keyword["incident"]) == list(model["incident"])          # levels never change
    assert list(keyword["priority"]) == list(model["priority"])
