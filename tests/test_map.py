# tests/test_map.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

from modules.jamaica_map import (load_parish_shapes, legend_order, colour_map, make_report_map,
                                 make_pin_map, ISLAND, STORM_AREA)
from modules.simulate import generate_storm
from modules.cluster import cluster_reports
from modules.priority import build_priority_list


def test_parish_file_has_all_14_parishes():
    names = [f["properties"]["parish"] for f in load_parish_shapes()["features"]]
    assert len(names) == 14 and "St Ann" in names and "Kingston" in names


def test_legend_is_in_number_order_with_isolated_last():
    assert legend_order([0, 1, 10, 2, 3]) == ["Incident 1", "Incident 2", "Incident 3", "Incident 10", "Isolated"]
    assert legend_order([0, 98, 99, 2, 1], truth=True) == [
        "Incident 1", "Incident 2", "Entered reports", "Added demo reports", "Isolated"]


def test_colours_are_fixed_per_incident():
    a, b = colour_map([0, 1, 2, 3]), colour_map([3, 2, 1, 4])
    assert all(a[k] == b[k] for k in ("Incident 1", "Incident 2", "Incident 3"))
    assert a["Isolated"] == "#7f7f7f"


def test_map_builds_offline_with_ordered_legend_and_hospitals():
    df = cluster_reports(generate_storm(7), 0.4, 3)
    pr = build_priority_list(df)
    for view in (STORM_AREA, ISLAND):
        fig = make_report_map(df, "predicted_incident_id", "t", "offline", view=view, priority=pr)
        names = [t.name for t in fig.data if t.name]
        incidents = [n for n in names if n.startswith("Incident")]
        assert incidents == sorted(incidents, key=lambda n: int(n.split()[1]))
        assert names.index("Isolated") > names.index(incidents[-1])
        assert "Hospital (fictional)" in names
        assert fig.layout.map.style == "white-bg"          # no map tiles needed


def test_pin_map_builds():
    assert make_pin_map(18.0, -76.8).layout.map.style == "white-bg"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("All map tests passed")
