# app.py
import pandas as pd
import plotly.express as px
import streamlit as st

from config import (SEED_STORM1, SEED_STORM2, EPS_KM, MIN_SAMPLES, ZONES, DESCRIPTIONS,
                    HOSPITAL_RADIUS_KM, TUNE_SEEDS, TEST_SEEDS, STORM_START,
                    MAX_CUSTOMERS_PER_REPORT, MESSY_EPS_KM, MESSY_MIN_SAMPLES,
                    MESSY_TUNE_SEEDS, MESSY_TEST_SEEDS)
from modules.simulate import generate_storm, make_live_reports
from modules.cluster import cluster_reports, baseline_by_zone
from modules.evaluate import (cluster_accuracy, incident_summary, incident_outcomes,
                              score_storms, summarise_storms, eps_sweep, score_messy_storms)
from modules.priority import build_priority_list, isolated_hazard_reports, is_hazard
from modules.hazard import load_model, model_hazard, hazard_scores
from modules.jamaica_map import make_report_map, make_pin_map, label, ISLAND, STORM_AREA
from modules.report_store import (load_entered_reports, add_entered_report,
                                  clear_entered_reports, as_analysis_reports)

OFFLINE = "Jamaica outline (offline)"
ONLINE = "OpenStreetMap (needs internet)"
PAGES = ["1. Map and incidents", "2. Priority list", "3. Accuracy check", "4. Enter reports"]

st.set_page_config(page_title="Outage Intelligence", layout="wide", page_icon="💡")
st.title("⚡ Outage Intelligence")
st.warning(
    "Research Prototype: Simulated Utility Data. Zones, hospitals and reports are fictional."
)


STORMS = {   # label: (seed, messy)
    "Storm 2 (reported)": (SEED_STORM2, False),
    "Storm 1 (tuning)": (SEED_STORM1, False),
    "Messy storm A (seed 501)": (501, True),
    "Messy storm B (seed 502)": (502, True),
}


@st.cache_data
def load_storm(seed, messy=False):
    return generate_storm(seed, messy)


@st.cache_resource
def hazard_model():
    return load_model()


@st.cache_data
def messy_scores():
    return score_messy_storms(MESSY_TEST_SEEDS, EPS_KM, MIN_SAMPLES, MESSY_EPS_KM, MESSY_MIN_SAMPLES)


@st.cache_data
def hazard_test_scores():
    text = pd.concat([generate_storm(s, messy=True)["description"] for s in MESSY_TEST_SEEDS])
    return hazard_scores(text.reset_index(drop=True), hazard_model()), len(text)


@st.cache_data
def test_storm_scores():
    return score_storms(TEST_SEEDS, EPS_KM, MIN_SAMPLES)


@st.cache_data
def tuning_curve():
    return eps_sweep(TUNE_SEEDS, [0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.6, 0.7, 0.8, 1.0], MIN_SAMPLES)


def show_map(data, column, title, truth=False, priority=None):
    kind = "offline" if background == OFFLINE else "online"
    fig = make_report_map(data, column, title, kind, view=map_view, truth=truth,
                          priority=priority)
    st.plotly_chart(fig, width="stretch")


# ---------------- Sidebar ----------------
page = st.sidebar.radio("Page", PAGES)

st.sidebar.header("Explore")
storm_choice = st.sidebar.selectbox("Storm to show", list(STORMS))
seed, messy_storm = STORMS[storm_choice]


def reset_to_locked():
    st.session_state["eps_km"] = float(EPS_KM)
    st.session_state["min_samples"] = int(MIN_SAMPLES)


eps_km = st.sidebar.slider(
    "Max distance between reports (km)", 0.1, 3.0, float(EPS_KM), 0.1, key="eps_km"
)
min_samples = st.sidebar.slider(
    "Min reports to form an incident", 2, 10, int(MIN_SAMPLES), key="min_samples"
)
st.sidebar.button("Reset to locked settings", on_click=reset_to_locked)

exploring = (round(eps_km, 2), min_samples) != (round(EPS_KM, 2), MIN_SAMPLES)
if messy_storm and page[0] in "12":
    st.info(
        "Messy storm: duplicates, late reports, location errors and stretched-out incidents. "
        f"The locked {EPS_KM} km / {MIN_SAMPLES} settings were tuned on clean storms. "
        "See page 3 for how they cope."
    )
if exploring and page[0] in "12":
    st.error(
        f"Exploring: these settings ({eps_km} km, {min_samples} reports) were NOT tested. "
        f"The tested, locked settings are {EPS_KM} km and {MIN_SAMPLES} reports."
    )

safety_method = st.sidebar.radio(
    "Safety check method", ["Text model (trained)", "Keywords (baseline)"],
    help="Flags reports that sound dangerous. It never changes a priority level.",
)
hazard_fn = (lambda d: model_hazard(d, hazard_model())) if safety_method.startswith("Text") else is_hazard

background = st.sidebar.radio("Map background", [OFFLINE, ONLINE])
map_view = st.sidebar.radio("Map view", [STORM_AREA, ISLAND], horizontal=True)
st.sidebar.caption(
    "Sliders affect pages 1 and 2 only. Page 3 uses fixed, stated settings."
)

# ---------------- Live demo reports (pages 1 and 2 only) ----------------
if "live" not in st.session_state:
    st.session_state.live = pd.DataFrame()

base_storm = load_storm(seed, messy_storm)

st.sidebar.header("Add live reports")
live_zone = st.sidebar.selectbox("Zone", list(ZONES))
live_east = st.sidebar.slider("Km east of zone centre", -4.0, 4.0, 2.0, 0.5)
live_north = st.sidebar.slider("Km north of zone centre", -4.0, 4.0, 2.0, 0.5)
live_n = st.sidebar.slider("Number of reports", 1, 10, 5)
live_desc = st.sidebar.selectbox(
    "Report wording", ["Random"] + DESCRIPTIONS + ["Cable is lying across the road, very dangerous"])

if st.sidebar.button("Add reports"):
    current = pd.concat([base_storm, st.session_state.live], ignore_index=True)
    new = make_live_reports(
        live_zone,
        live_east,
        live_north,
        live_n,
        first_time=current["time"].max() + pd.Timedelta(minutes=5),
        seed=1000 + len(st.session_state.live),
        start_number=len(st.session_state.live) + 1,
        description=None if live_desc == "Random" else live_desc,
    )
    st.session_state.live = pd.concat([st.session_state.live, new], ignore_index=True)

if st.sidebar.button("Clear added reports"):
    st.session_state.live = pd.DataFrame()

st.sidebar.caption("Added reports are for the demo only. Page 3 ignores them.")

# Reports typed in on page 4 can be mixed into pages 1 and 2
entered = as_analysis_reports(load_entered_reports())
use_entered = False
if len(entered):
    use_entered = st.sidebar.checkbox(f"Include {len(entered)} entered report(s)", value=True)

parts = [base_storm, st.session_state.live] + ([entered] if use_entered else [])
storm = pd.concat([p for p in parts if len(p)], ignore_index=True)
df = cluster_reports(storm, eps_km, min_samples)

# ---------------- Page 1 ----------------
if page.startswith("1"):
    st.subheader("Map and incidents")
    n_incidents = df.loc[df["predicted_incident_id"] != 0, "predicted_incident_id"].nunique()
    c1, c2, c3 = st.columns(3)
    c1.metric("Reports", len(df))
    c2.metric("Possible incidents", n_incidents)
    c3.metric("Isolated reports", int((df["predicted_incident_id"] == 0).sum()))

    pr = build_priority_list(df)
    tab_ai, tab_truth = st.tabs(
        ["AI grouping (DBSCAN)", "Answer key (simulation only)"]
    )
    with tab_ai:
        show_map(df, "predicted_incident_id",
                 "Possible incidents (grey = isolated report)",
                 priority=pr)
    with tab_truth:
        show_map(df, "true_incident_id",
                 "Real simulated incidents (grey = isolated report)", truth=True)
    st.caption(
        "Legend: incidents are listed in number order with their priority rank, isolated reports "
        f"last. Red dot = fictional hospital; the red ring is {HOSPITAL_RADIUS_KM:g} km around it. "
        "Hover over any dot for details. "
        "DBSCAN groups reports by place only. It does not know the cause of any outage."
    )

    with st.expander("Incidents at a glance (text version of the map legend)"):
        glance = (
            df[df["predicted_incident_id"] != 0]
            .groupby("predicted_incident_id")
            .agg(reports=("report_id", "size"),
                 zones=("service_zone", lambda z: ", ".join(sorted(set(z)))))
            .reset_index()
        )
        glance.insert(0, "Incident", glance.pop("predicted_incident_id").map(label))
        st.dataframe(glance, width="stretch", hide_index=True)
    with st.expander("All reports"):
        st.dataframe(df, width="stretch", hide_index=True)

# ---------------- Page 2 ----------------
elif page.startswith("2"):
    st.subheader("Priority list")
    st.caption(
        "Ranked by written rules, not by AI. The AI part is the grouping on page 1."
    )
    pr = build_priority_list(df, hazard_fn=hazard_fn)

    def colour_row(row):
        colours = {"Critical": "#f8d7da", "High": "#fff3cd", "Routine": "#d4edda"}
        return [f"background-color: {colours[row['priority']]}; color: black"] * len(row)

    if pr.empty:
        st.info("No possible incidents with these settings.")
    else:
        shown = pr.drop(columns=["latitude", "longitude"])
        st.dataframe(shown.style.apply(colour_row, axis=1), width="stretch", hide_index=True,
                     column_config={"safety": st.column_config.TextColumn("Safety check", width="medium"),
                                    "reason": st.column_config.TextColumn("Reason", width="large")})
        st.download_button("Download priority list (CSV)", shown.to_csv(index=False),
                           file_name="priority_list.csv", mime="text/csv")
    st.caption(
        "Customers affected = the sum of the customers named in each report of the incident. "
        "Two reports may describe the same customers, so treat it as an upper estimate."
    )

    st.markdown("**Isolated reports needing attention** (hazard wording, no nearby incident)")
    iso = isolated_hazard_reports(df, hazard_fn=hazard_fn)
    if iso.empty:
        st.caption("None in this storm.")
    else:
        st.dataframe(iso, width="stretch", hide_index=True)
    with st.expander("The rules"):
        st.markdown(
            f"- **Critical:** a fictional hospital within {HOSPITAL_RADIUS_KM:g} km of the "
            "incident centre, or 300+ customers affected\n"
            "- **High:** 100 to 299 customers affected\n"
            "- **Routine:** under 100 customers affected\n"
            "- **Tie-break:** more customers first, then more reports\n"
            "- **Safety check:** shown separately when a report says sparks or line down. "
            "It never changes the priority level."
        )

# ---------------- Page 3 ----------------
elif page.startswith("3"):
    st.subheader("Accuracy check")

    tab_clean, tab_messy, tab_hazard = st.tabs(
        ["Clean storms", "Messy storms", "Hazard wording (second AI step)"])

    with tab_messy:
        st.caption(
            "Real storms are messier than our first simulation: reports are duplicated, arrive late, "
            "carry phone-location errors, and some incidents stretch along a power line or stay small. "
            f"Scored on {len(MESSY_TEST_SEEDS)} fresh messy storms (seeds {MESSY_TEST_SEEDS[0]} to "
            f"{MESSY_TEST_SEEDS[-1]}). A second setting was chosen on separate messy tuning storms "
            f"(seeds {MESSY_TUNE_SEEDS[0]} to {MESSY_TUNE_SEEDS[-1]})."
        )
        ms = messy_scores()
        locked_row = ms.loc["DBSCAN (locked settings)"]
        tuned_row = ms.loc[f"DBSCAN (messy-tuned {MESSY_EPS_KM} km / {MESSY_MIN_SAMPLES})"]
        zone_row = ms.loc["Zone baseline"]
        m1, m2, m3 = st.columns(3)
        m1.metric(f"DBSCAN, locked {EPS_KM} km / {MIN_SAMPLES}", f"{locked_row['mean_accuracy']:.0%}",
                  help="The clean-storm settings, unchanged")
        m2.metric(f"DBSCAN, messy-tuned {MESSY_EPS_KM} km / {MESSY_MIN_SAMPLES}", f"{tuned_row['mean_accuracy']:.0%}")
        m3.metric("Zone baseline", f"{zone_row['mean_accuracy']:.0%}")
        pct_cols = {c: "{:.0%}" for c in ["mean_accuracy", "worst_accuracy", "best_accuracy"]}
        st.dataframe(ms.style.format({**pct_cols, "incidents_found_per_storm": "{:.1f}"}),
                     width="stretch")
        clean_mean = summarise_storms(test_storm_scores()).loc["DBSCAN (locked settings)", "mean_accuracy"]
        drop = (clean_mean - locked_row["mean_accuracy"]) * 100
        same = abs(tuned_row["mean_accuracy"] - ms.loc[f"Distance rule ({MESSY_EPS_KM} km, no minimum)", "mean_accuracy"]) < 1e-9
        st.caption(
            f"What this shows: messy reports cost DBSCAN about {drop:.0f} points with the locked settings, "
            f"and it missed {int(locked_row['total_missed'])} incidents across the storms, because small "
            "incidents end up with fewer than 3 reports. "
            + ("The best setting on messy storms uses a minimum of 2, which makes DBSCAN behave like the "
               "simple distance rule (identical scores), so the AI adds nothing over the rule here. "
               if same else "")
            + "Both clearly beat grouping by zone."
        )

    with tab_hazard:
        st.caption(
            "The second AI step is a small text model (TF-IDF + logistic regression) that flags "
            "reports that sound dangerous even when the keywords 'sparks' or 'line down' are missing. "
            "It only feeds the Safety check note and never changes a priority level."
        )
        hs, n_reports = hazard_test_scores()
        st.markdown(f"**{n_reports} reports from {len(MESSY_TEST_SEEDS)} messy test storms, "
                    "written with wording the model never saw in training**")
        st.dataframe(hs.style.format({"precision": "{:.0%}", "recall": "{:.0%}"}), width="stretch")
        st.warning(
            "Read these numbers carefully. We wrote both the training phrases and the test phrases, "
            "and we wrote the test hazards in different words from the keywords on purpose. So the "
            "keyword rule scoring 0% and the model 100% shows the *idea* works on our invented wording. "
            "It does not mean the model would be that good on real customer calls. "
            "The keyword rule is perfect when the wording is only the original six phrases. "
            "A fairer test would use phrases written by someone outside the team."
        )

        st.markdown("**Try it:** type a report and see what each method says")
        probe = st.text_input("Report wording", "Cable is lying across the road, very dangerous")
        if probe.strip():
            one = pd.Series([probe])
            c_key, c_mod = st.columns(2)
            c_key.metric("Keywords", "Hazard" if bool(is_hazard(one)[0]) else "Not flagged")
            c_mod.metric("Text model", "Hazard" if bool(model_hazard(one, hazard_model())[0]) else "Not flagged")
            st.caption("The model leans on words like wire, pole and burning. It can be fooled, for "
                       "example by 'the wires look fine', and it can miss a hazard described in words it has not seen.")

    with tab_clean:
        scores = test_storm_scores()
        summary = summarise_storms(scores)
        st.caption(
            f"Locked settings: {EPS_KM} km and {MIN_SAMPLES} reports. Our first settings (0.6 km) were "
            "tuned on one easy storm: they scored 100% there but only 85% on 10 new storms "
            "(docs/multi_storm_results_first_try.txt). So we re-tuned on 10 storms "
            f"(seeds {TUNE_SEEDS[0]} to {TUNE_SEEDS[-1]}) and tested once on {len(TEST_SEEDS)} new "
            f"storms (seeds {TEST_SEEDS[0]} to {TEST_SEEDS[-1]}). Nothing was changed after that test."
        )
        dbscan = summary.loc["DBSCAN (locked settings)"]
        zone = summary.loc["Zone baseline"]
        c1, c2, c3 = st.columns(3)
        c1.metric("DBSCAN: mean placed correctly", f"{dbscan['mean_accuracy']:.0%}",
                  help=f"Worst storm {dbscan['worst_accuracy']:.0%}, best {dbscan['best_accuracy']:.0%}")
        c2.metric("Zone baseline: mean placed correctly", f"{zone['mean_accuracy']:.0%}",
                  help=f"Worst storm {zone['worst_accuracy']:.0%}, best {zone['best_accuracy']:.0%}")
        c3.metric("DBSCAN: incidents found per storm", f"{dbscan['incidents_found_per_storm']:.1f} of 7")

        st.markdown(f"**Results over {len(TEST_SEEDS)} test storms (mean and range)**")
        nice = summary.rename(columns=lambda c: c.replace("_", " ").capitalize())
        pct = ["Mean accuracy", "Worst accuracy", "Best accuracy"]
        st.dataframe(nice.style.format({**{c: "{:.0%}" for c in pct}, "Incidents found per storm": "{:.1f}"}),
                     width="stretch")
        st.markdown("**Accuracy in each test storm**")
        per_storm = scores.pivot(index="seed", columns="method", values="accuracy")
        st.dataframe(per_storm.style.format("{:.0%}"), width="stretch")
        rule = summary.loc["Distance rule (no minimum)"]
        gap = dbscan["mean_accuracy"] - rule["mean_accuracy"]
        verdict = ("DBSCAN scored higher than" if gap > 0.005 else
                   "DBSCAN scored about the same as" if gap > -0.005 else
                   "DBSCAN scored lower than")
        st.caption(
            "The distance rule uses the same distance setting as DBSCAN but has no minimum-group rule. "
            f"It is a stronger no-AI baseline than grouping by zone. On these storms {verdict} the "
            f"distance rule ({dbscan['mean_accuracy']:.1%} against {rule['mean_accuracy']:.1%}), "
            "so DBSCAN's clear gain is over the zone baseline only."
        )

        st.markdown("**How the distance setting changes accuracy (tuning storms)**")
        curve = tuning_curve()
        fig = px.line(curve, x="eps_km", y=["mean_accuracy", "worst_accuracy"], markers=True,
                      labels={"eps_km": "Max distance between reports (km)", "value": "Placed correctly",
                              "variable": ""}, height=320)
        fig.add_vline(x=EPS_KM, line_dash="dash", annotation_text="locked")
        fig.update_yaxes(tickformat=".0%", range=[0.5, 1.0])
        st.plotly_chart(fig, width="stretch")

        st.markdown("**One example storm: Storm 2**")
        storm2 = load_storm(SEED_STORM2)
        ai = cluster_reports(storm2, EPS_KM, MIN_SAMPLES)
        base = baseline_by_zone(storm2)
        ai_s, base_s = incident_summary(ai), incident_summary(base)
        table = pd.DataFrame(
            [
                {"Method": "DBSCAN", "Placed correctly": f"{cluster_accuracy(ai):.0%}",
                 **{k.capitalize(): v for k, v in ai_s.items()}},
                {"Method": "Baseline (group by zone)", "Placed correctly": f"{cluster_accuracy(base):.0%}",
                 **{k.capitalize(): v for k, v in base_s.items()}},
            ]
        )
        st.dataframe(table, width="stretch", hide_index=True)
        ai_o, base_o = incident_outcomes(ai), incident_outcomes(base)
        per_incident = pd.DataFrame(
            {
                "Incident": [label(i) for i in ai_o],
                "DBSCAN": list(ai_o.values()),
                "Baseline": [base_o[i] for i in ai_o],
            }
        )
        st.dataframe(per_incident, width="stretch", hide_index=True)

        st.markdown(
            "**Limits:** the data is simulated, so this shows the software works, not that it would work "
            "on real outage reports. The answer key comes from our own simulation, and the simulation "
            "suits DBSCAN. Storm 2 is one example, not the headline: use the 10-storm mean."
        )

# ---------------- Page 4 ----------------
else:
    st.subheader("Enter reports")
    st.caption(
        "Type in an outage report for a fictional zone. It appears on pages 1 and 2 (tick the "
        "box in the sidebar). Entered reports have no answer key, so page 3 never uses them."
    )
    form_side, map_side = st.columns([3, 2])
    with form_side:
        zone = st.selectbox("Zone", list(ZONES), key="entry_zone")
        left, right = st.columns(2)
        lat = left.number_input("Latitude", value=float(ZONES[zone]["lat"]), format="%.4f",
                                step=0.001, key=f"entry_lat_{zone}")
        lon = right.number_input("Longitude", value=float(ZONES[zone]["lon"]), format="%.4f",
                                 step=0.001, key=f"entry_lon_{zone}")
        day_col, time_col = st.columns(2)
        start = pd.Timestamp(STORM_START)
        day = day_col.date_input("Date", value=start.date())
        clock = time_col.time_input("Time", value=start.time())
        description = st.selectbox("What happened", DESCRIPTIONS, accept_new_options=True,
                                   help="Pick from the list or type what the customer said.")
        customers = st.number_input("Customers affected", min_value=0,
                                    max_value=MAX_CUSTOMERS_PER_REPORT * 2, value=5, step=1)
    with map_side:
        st.plotly_chart(make_pin_map(lat, lon), width="stretch")

    if "saved_msg" in st.session_state:
        st.success(st.session_state.pop("saved_msg"))
    if st.button("Save report", type="primary"):
        report = {
            "time": pd.Timestamp.combine(day, clock),
            "latitude": lat,
            "longitude": lon,
            "service_zone": zone,
            "description": description or "",
            "customers_affected": int(customers),
        }
        try:
            add_entered_report(report)
        except ValueError as error:
            for problem in error.args[0]:
                st.error(problem)
        except OSError as error:
            st.error(f"Could not save the report: {error}")
        else:
            st.session_state["saved_msg"] = f"Saved: {customers} customers in {zone}."
            st.rerun()   # so the sidebar count and the saved table update

    saved = load_entered_reports()
    st.markdown("**Saved reports**")
    if saved.empty:
        st.info("No reports entered yet.")
    else:
        st.dataframe(saved, width="stretch", hide_index=True)
        sure = st.checkbox("I want to delete all entered reports")
        if st.button("Delete all entered reports", disabled=not sure):
            clear_entered_reports()
            st.rerun()
