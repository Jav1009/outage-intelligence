# tests/test_app.py  (run with: python -m pytest tests)
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT))

import pytest
from streamlit.testing.v1 import AppTest

PAGES = ["1. Map and incidents", "2. Priority list", "3. Accuracy check", "4. Enter reports"]


def open_page(page):
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
    at.sidebar.radio[0].set_value(page).run()
    return at


@pytest.mark.parametrize("page", PAGES)
def test_page_runs_without_errors(page):
    at = open_page(page)
    assert not at.exception


def test_priority_table_is_shown_on_page_2():
    at = open_page(PAGES[1])
    assert len(at.dataframe) >= 2          # priority table + (isolated reports table or caption)
    assert at.dataframe[0].value["priority"].isin(["Critical", "High", "Routine"]).all()


def test_rules_text_has_one_tie_break_line():
    at = open_page(PAGES[1])
    rules = " ".join(m.value for m in at.markdown)
    assert rules.count("Tie-break") == 1


def test_exploring_warning_and_reset():
    at = open_page(PAGES[0])
    assert not at.error
    at.sidebar.slider[0].set_value(1.0).run()
    assert any("Exploring" in e.value for e in at.error)
    at.sidebar.button[0].click().run()          # Reset to locked settings
    assert not at.error


def test_messy_storm_and_text_model_options_run():
    at = open_page(PAGES[1])
    at.sidebar.selectbox[0].set_value("Messy storm A (seed 501)").run()
    assert not at.exception
    at.sidebar.radio[1].set_value("Keywords (baseline)").run()     # Safety check method
    assert not at.exception


def test_page_3_shows_messy_and_hazard_tabs():
    at = open_page(PAGES[2])
    assert not at.exception
    assert [t.label for t in at.tabs] == ["Clean storms", "Messy storms", "Hazard wording (second AI step)"]
