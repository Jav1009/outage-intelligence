# tests/test_priority.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

import pandas as pd
from config import HOSPITALS
from modules.priority import priority_level, build_priority_list, isolated_hazard_reports

T = pd.Timestamp("2026-11-20 18:00")


def row(zone, customers, inc, desc="No power since evening"):
    return dict(time=T, service_zone=zone, customers_affected=customers,
                predicted_incident_id=inc, description=desc,
                report_id="R", latitude=18.0, longitude=-76.8)


def test_levels():
    assert priority_level(50)[0] == "Routine"
    assert priority_level(99)[0] == "Routine"
    assert priority_level(100)[0] == "High"
    assert priority_level(299)[0] == "High"
    assert priority_level(300)[0] == "Critical"
    assert priority_level(10, ("Some hospital", 0.5))[0] == "Critical"      # hospital close
    assert priority_level(10, ("Some hospital", 1.0))[0] == "Critical"      # exactly 1 km counts
    assert priority_level(10, ("Some hospital", 1.5))[0] == "Routine"       # too far


def test_hospital_by_distance():
    name, h = next(iter(HOSPITALS.items()))
    near = dict(row("Zone North", 10, 1), latitude=h["lat"] + 0.002, longitude=h["lon"])
    far = dict(row("Zone North", 10, 2), latitude=h["lat"] + 0.05, longitude=h["lon"])   # about 5.5 km
    out = build_priority_list(pd.DataFrame([near] * 3 + [far] * 3))
    levels = dict(zip(out["incident"], out["priority"]))
    assert levels == {1: "Critical", 2: "Routine"}
    assert "km away" in out.loc[out["incident"] == 1, "reason"].iloc[0]


def test_tie_break():
    rows = [row("Zone East", 60, 1)] * 2 + [row("Zone East", 40, 2)] * 3 + [row("Zone East", 75, 3)] * 2
    out = build_priority_list(pd.DataFrame(rows))
    assert out["incident"].tolist() == [3, 2, 1]


def test_safety_flag_does_not_change_level():
    rows = [row("Zone East", 20, 1, "Sparks seen near pole")] * 3
    out = build_priority_list(pd.DataFrame(rows))
    assert out["priority"].iloc[0] == "Routine"          # 60 customers, level unchanged
    assert "3 hazard" in out["safety"].iloc[0]


def test_isolated_hazard_list():
    rows = [row("Zone East", 2, 0, "Line down across road"), row("Zone East", 2, 0)]
    out = isolated_hazard_reports(pd.DataFrame(rows))
    assert len(out) == 1


if __name__ == "__main__":
    test_levels()
    test_hospital_by_distance()
    test_tie_break()
    test_safety_flag_does_not_change_level()
    test_isolated_hazard_list()
    print("All priority tests passed")