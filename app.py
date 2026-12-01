import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from config import EPS_KM, FACILITY_RADIUS_KM, MIN_SAMPLES, SEED
from modules.clustering import cluster_reports, group_by_community
from modules.data_gen import generate_reports
from modules.evaluation import compare_methods
from modules.jamaica_map import build_jamaica_outage_map, draw_jamaica, load_parish_shapes
from modules.places import load_facilities
from modules.priority import rank_incidents
from modules.report_store import as_analysis_reports, load_entered_reports

FACILITY_COLOURS = {
    "Hospital": "#d62728",
    "Police": "#1f3a93",
    "Fire": "#ff7f0e",
    "Power": "#9467bd",
    "Water": "#17becf",
}
OTHER_FACILITY_COLOUR = "#555555"
JAMAICA_CENTRE = {"lat": 18.12, "lon": -77.30}


# This function draws the sidebar and returns the settings the user picked.
def sidebar_settings():
    st.sidebar.header("Reports to use")
    source = st.sidebar.radio("Data", ["Simulated", "Entered", "Both"], horizontal=True,
                              help="Entered = reports typed in on the Enter reports page.")
    st.sidebar.header("Simulation settings")
    settings = {
        "source": source,
        "n_incidents": st.sidebar.slider("Number of real incidents", 1, 15, 8),
        "n_noise": st.sidebar.slider("Isolated one-off reports", 0, 40, 15),
        "seed": int(st.sidebar.number_input("Random seed", value=SEED, step=1)),
    }
    st.sidebar.header("Grouping settings (DBSCAN)")
    settings["eps_km"] = st.sidebar.slider("Max distance between reports (km)", 0.2, 3.0, EPS_KM, 0.1)
    settings["min_samples"] = st.sidebar.slider("Min reports to form a group", 2, 8, MIN_SAMPLES)
    settings["radius_km"] = st.sidebar.slider("Facility radius for priority (km)", 0.5, 5.0, FACILITY_RADIUS_KM, 0.5)
    settings["show_facilities"] = st.sidebar.checkbox("Show facilities on map", value=True)
    return settings


# This function picks a map colour for a facility type.
def facility_colour(facility_type):
    for keyword, colour in FACILITY_COLOURS.items():
        if keyword in facility_type:
            return colour
    return OTHER_FACILITY_COLOUR


# This function draws the summary numbers across the top.
def show_metrics(reports, groups, ranking):
    columns = st.columns(4)
    columns[0].metric("Total reports", len(reports))
    columns[1].metric("Possible incidents found", len(ranking))
    columns[2].metric("Customers affected", int(reports["customers_affected"].sum()))
    columns[3].metric("Reports left on their own", int((groups == -1).sum()))


# This function builds the map of reports, coloured by the group DBSCAN gave them.
def build_map(reports, groups, facilities, show_facilities):
    labelled = reports.assign(group=["On its own" if g == -1 else f"Incident {g + 1}" for g in groups])
    figure = px.scatter_map(
        labelled, lat="lat", lon="lon", color="group",
        hover_data=["source", "time", "parish", "community", "description", "customers_affected"],
        center=JAMAICA_CENTRE, zoom=7.7, height=620,
    )
    figure.update_traces(marker={"size": 11, "opacity": 1.0})
    draw_jamaica(figure, load_parish_shapes())
    if show_facilities:
        add_facility_layer(figure, facilities)
        figure.data = _facilities_first(figure.data)
    return figure


# This function puts the facility dots underneath so the outage reports stay on top.
def _facilities_first(traces):
    facility_traces = [trace for trace in traces if "pts)" in (trace.name or "")]
    return tuple(facility_traces) + tuple(trace for trace in traces if trace not in facility_traces)


# This function adds the facilities to the map as larger dots, one legend entry per type.
def add_facility_layer(figure, facilities):
    for facility_type, places in facilities.groupby("type"):
        figure.add_trace(go.Scattermap(
            lat=places["lat"], lon=places["lon"], mode="markers",
            marker={"size": 16, "color": facility_colour(facility_type), "opacity": 0.35},
            name=f"{facility_type} ({places['points'].iloc[0]} pts)",
            text=places["facility"] + " - " + places["community"],
            hoverinfo="text",
        ))


# This function shows the ranked incident list and the rule behind it.
def show_priority(ranking, radius_km):
    st.subheader("Priority list")
    st.caption(
        f"Score = customers affected + points of every facility within {radius_km} km "
        "of the incident centre (points come from the facilities sheet). "
        "This is a rule, not an AI guess. A possible incident is not a confirmed cause."
    )
    columns = ["rank", "parish", "community", "reports", "customers_affected",
               "facility_points", "score", "facilities_nearby", "first_report"]
    st.dataframe(ranking[columns], width="stretch", hide_index=True)


# This function gets the reports for the chosen source: simulated, entered or both.
def load_reports(settings):
    simulated = generate_reports(settings["n_incidents"], settings["n_noise"], settings["seed"]).assign(source="Simulated")
    if settings["source"] == "Simulated":
        return simulated
    entered = as_analysis_reports(load_entered_reports())
    if settings["source"] == "Entered":
        return entered
    return pd.concat([simulated, entered], ignore_index=True)


# This function shows how well DBSCAN did against the baseline.
# Only simulated reports have an answer key, so entered reports are left out of the check.
def show_evaluation(reports, groups):
    st.subheader("How well did the grouping work?")
    has_answer = (reports["source"] == "Simulated").to_numpy()
    if not has_answer.any():
        st.info("Entered reports have no answer key, so the check only runs on simulated reports.")
        return
    reports, groups = reports[has_answer], groups[has_answer]
    table = compare_methods(reports["true_incident"], group_by_community(reports), groups)
    st.dataframe(table, width="stretch", hide_index=True)
    st.caption("Checked against the answer key (true_incident) that the simulator wrote. "
               "The answer key is never used to make the groups.")


# This function runs the whole page.
def main():
    st.set_page_config(page_title="Outage Intelligence", layout="wide")
    st.title("⚡ Outage Intelligence")
    st.warning("Research Prototype: Simulated outage reports placed around real Jamaican "
               "facilities (approximate locations). No real customer data.")
    settings = sidebar_settings()
    facilities = load_facilities()
    reports = load_reports(settings)
    if reports.empty:
        st.info("No entered reports yet. Add some on the Enter reports page (left menu), or pick Simulated.")
        return
    groups = cluster_reports(reports, settings["eps_km"], settings["min_samples"])
    ranking = rank_incidents(reports, groups, facilities, settings["radius_km"])
    show_metrics(reports, groups, ranking)
    st.subheader("Jamaica outage map")
    st.caption("Parishes are shaded by customers without power. Each bubble is a possible outage area; "
               "bigger = more customers, the number is its place on the priority list.")
    st.plotly_chart(build_jamaica_outage_map(reports, groups, ranking, load_parish_shapes()), width="stretch")
    st.subheader("Reports and facilities map")
    st.caption("Small solid dots are outage reports (coloured by incident). Big faded dots are facilities.")
    st.plotly_chart(build_map(reports, groups, facilities, settings["show_facilities"]), width="stretch")
    show_priority(ranking, settings["radius_km"])
    show_evaluation(reports, groups)
    with st.expander("Report table"):
        st.dataframe(reports.assign(found_group=groups), width="stretch", hide_index=True)
    with st.expander("Facilities sheet"):
        st.dataframe(facilities, width="stretch", hide_index=True)


main()
