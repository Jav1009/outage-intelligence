import pandas as pd
from modules.clustering import cluster_reports
from modules.data_gen import generate_reports
from modules.evaluation import percent_correct
from modules.places import load_facilities, load_parish_population
from modules.priority import distance_km, rank_incidents


# This function checks the facilities sheet loads with points and locations.
def test_facilities_load():
    facilities = load_facilities()
    assert len(facilities) == 93
    assert facilities[["lat", "lon", "points"]].notna().all().all()


# This function checks every parish gets a population from the communities sheet.
def test_parish_population():
    population = load_parish_population()
    assert len(population) == 14
    assert (population["population"] > 0).all()


# This function checks the same seed gives the same reports.
def test_reports_repeatable():
    pd.testing.assert_frame_equal(generate_reports(seed=7), generate_reports(seed=7))


# This function checks DBSCAN finds most reports correctly on default settings.
def test_dbscan_beats_chance():
    reports = generate_reports(n_incidents=8, n_noise=15, seed=42)
    assert percent_correct(reports["true_incident"], cluster_reports(reports)) > 80


# This function checks the distance maths: 0.01 degree of latitude is about 1.1 km.
def test_distance():
    assert abs(distance_km(18.0, -76.8, 18.01, -76.8) - 1.11) < 0.01


# This function checks an incident right beside KPH picks up the hospital's 500 points.
def test_priority_counts_nearby_facility():
    reports = pd.DataFrame({
        "lat": [17.9769] * 3, "lon": [-76.7950] * 3, "parish": ["Kingston"] * 3,
        "community": ["Downtown Kingston"] * 3, "customers_affected": [10, 10, 10],
        "time": pd.to_datetime(["2026-11-20 18:00"] * 3),
    })
    ranking = rank_incidents(reports, [0, 0, 0], load_facilities(), radius_km=0.1)
    assert "Kingston Public Hospital (KPH)" in ranking.loc[0, "facilities_nearby"]
    assert ranking.loc[0, "score"] >= 30 + 500


# This function checks no groups gives an empty list instead of an error.
def test_priority_with_no_groups():
    reports = generate_reports(n_incidents=1, n_noise=0, seed=1)
    ranking = rank_incidents(reports, [-1] * len(reports), load_facilities())
    assert ranking.empty


# This function checks the parish map has all 14 parishes and no customers go missing.
def test_parish_totals_cover_island():
    from modules.jamaica_map import load_parish_shapes, parish_outage_totals
    reports = generate_reports(seed=42)
    totals = parish_outage_totals(reports, cluster_reports(reports), load_parish_shapes())
    assert len(totals) == 14
    assert totals["customers_affected"].sum() == reports["customers_affected"].sum()


# This function checks a bad report names every wrong box.
def test_check_report_names_fields():
    from modules.report_store import check_report
    problems = check_report({"lat": 10.0, "lon": -76.8, "community": "", "description": "x", "customers_affected": 0})
    joined = " ".join(problems)
    assert "Latitude" in joined and "Community" in joined and "Customers affected" in joined
    assert "Longitude" not in joined


# This function checks an entered report is saved, loaded back and used by the grouping.
def test_entered_report_round_trip(tmp_path, monkeypatch):
    import modules.report_store as store
    monkeypatch.setattr(store, "ENTERED_REPORTS_FILE", tmp_path / "entered.csv")
    for _ in range(3):
        store.add_entered_report({
            "time": pd.Timestamp("2026-12-01 09:00"), "lat": 17.9769, "lon": -76.7950,
            "parish": "Kingston", "community": "Downtown Kingston",
            "description": "Whole street is dark", "customers_affected": 12,
        })
    reports = store.as_analysis_reports(store.load_entered_reports())
    assert len(reports) == 3
    assert list(cluster_reports(reports)) == [0, 0, 0]


# This function checks a community cannot get more customers than homes there.
def test_community_home_limit():
    from modules.report_store import check_home_limits
    reports = pd.DataFrame({"parish": ["Kingston", "Kingston"], "community": ["Denham Town Part 1"] * 2,
                            "customers_affected": [1500, 200]})
    problems = check_home_limits(reports)
    assert len(problems) == 1 and "Denham Town Part 1" in problems[0] and "1,690" in problems[0]


# This function checks a community not in the sheet is still held to the parish homes.
def test_parish_home_limit():
    from modules.report_store import check_home_limits
    reports = pd.DataFrame({"parish": ["Kingston"], "community": ["Downtown Kingston"],
                            "customers_affected": [6000000]})
    problems = check_home_limits(reports)
    assert len(problems) == 1 and "29,007" in problems[0]


# This function checks a report that breaks the limit is refused and nothing is saved.
def test_over_limit_report_not_saved(tmp_path, monkeypatch):
    import pytest
    import modules.report_store as store
    monkeypatch.setattr(store, "ENTERED_REPORTS_FILE", tmp_path / "entered.csv")
    with pytest.raises(ValueError):
        store.add_entered_report({
            "time": pd.Timestamp("2026-12-01 09:00"), "lat": 17.9769, "lon": -76.7950,
            "parish": "Kingston", "community": "Downtown Kingston",
            "description": "Whole street is dark", "customers_affected": 100000,
        })
    assert not (tmp_path / "entered.csv").exists()
