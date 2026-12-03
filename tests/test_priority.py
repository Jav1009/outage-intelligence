# tests/test_priority.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

import pandas as pd
from modules.priority import priority_level, build_priority_list


def test_levels():
    assert priority_level(50, False)[0] == "Routine"
    assert priority_level(99, False)[0] == "Routine"
    assert priority_level(100, False)[0] == "High"
    assert priority_level(299, False)[0] == "High"
    assert priority_level(300, False)[0] == "Critical"
    assert priority_level(10, True)[0] == "Critical"    # hospital beats small count


def test_tie_break():
    t = pd.Timestamp("2026-11-20 18:00")
    rows = []
    # Incident 1: Zone East, 120 customers, 2 reports -> High
    rows += [dict(time=t, service_zone="Zone East", customers_affected=60, predicted_incident_id=1)] * 2
    # Incident 2: Zone East, 120 customers, 3 reports -> High (more reports, ranks first)
    rows += [dict(time=t, service_zone="Zone East", customers_affected=40, predicted_incident_id=2)] * 3
    # Incident 3: Zone East, 150 customers -> High (more customers, ranks first)
    rows += [dict(time=t, service_zone="Zone East", customers_affected=75, predicted_incident_id=3)] * 2
    out = build_priority_list(pd.DataFrame(rows))
    assert out["incident"].tolist() == [3, 2, 1]

def test_keywords():
    t = pd.Timestamp("2026-11-20 18:00")
    rows = [dict(time=t, service_zone="Zone East", customers_affected=20,
                 predicted_incident_id=1, description="Sparks seen near pole")] * 3
    off = build_priority_list(pd.DataFrame(rows))
    on = build_priority_list(pd.DataFrame(rows), use_keywords=True, min_hazard=3)
    assert off["priority"].iloc[0] == "Routine"   # 60 customers
    assert on["priority"].iloc[0] == "High"       # raised one level

if __name__ == "__main__":
    test_levels()
    test_tie_break()
    print("All priority tests passed")