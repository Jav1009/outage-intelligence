# tests/test_report_store.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

import pandas as pd
import config
from modules import report_store

GOOD = dict(time=pd.Timestamp("2026-11-20 19:00"), latitude=18.0, longitude=-76.85,
            service_zone="Zone Central", description="No power since evening",
            customers_affected=5)


def use_temp_file(tmp_path, monkeypatch):
    monkeypatch.setattr(report_store, "ENTERED_REPORTS_FILE", tmp_path / "entered.csv")


def test_check_report_accepts_good_report():
    assert report_store.check_report(GOOD) == []


def test_check_report_names_each_problem():
    bad = dict(GOOD, service_zone="Nowhere", description=" ", latitude=40.0, longitude=0.0,
               customers_affected=0)
    problems = report_store.check_report(bad)
    assert len(problems) == 5
    assert any(p.startswith("Latitude") for p in problems)
    assert any(p.startswith("Customers") for p in problems)
    assert report_store.check_report(dict(GOOD, customers_affected=config.MAX_CUSTOMERS_PER_REPORT + 1))


def test_save_load_and_clear(tmp_path, monkeypatch):
    use_temp_file(tmp_path, monkeypatch)
    assert report_store.load_entered_reports().empty
    report_store.add_entered_report(GOOD)
    report_store.add_entered_report(dict(GOOD, customers_affected=7))
    saved = report_store.load_entered_reports()
    assert len(saved) == 2 and saved["customers_affected"].tolist() == [5, 7]
    shaped = report_store.as_analysis_reports(saved)
    assert shaped["report_id"].tolist() == ["E001", "E002"]
    assert (shaped["true_incident_id"] == config.ENTERED_ID).all()
    report_store.clear_entered_reports()
    assert report_store.load_entered_reports().empty


def test_invalid_report_is_not_saved(tmp_path, monkeypatch):
    use_temp_file(tmp_path, monkeypatch)
    try:
        report_store.add_entered_report(dict(GOOD, customers_affected=0))
        raise AssertionError("should have raised")
    except ValueError:
        pass
    assert report_store.load_entered_reports().empty


def test_damaged_file_does_not_crash(tmp_path, monkeypatch):
    use_temp_file(tmp_path, monkeypatch)
    (tmp_path / "entered.csv").write_text("not,a,real\nfile\n")
    assert report_store.load_entered_reports().empty
