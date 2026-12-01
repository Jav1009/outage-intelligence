import datetime as dt
import pandas as pd
import plotly.express as px
import streamlit as st
from config import DESCRIPTIONS, COMMUNITIES_FILE
from modules.jamaica_map import draw_jamaica, load_parish_shapes
from modules.places import load_facilities
from modules.report_store import add_entered_report, check_and_save_reports, load_entered_reports

PIN_ZOOM = 9


# This function lists the community names in a parish from both sheets, sorted A to Z.
def community_choices(parish, facilities):
    communities = pd.read_csv(COMMUNITIES_FILE)
    names = set(communities.loc[communities["Parish"] == parish, "Community"])
    names |= set(facilities.loc[facilities["parish"] == parish, "community"])
    return sorted(names)


# This function asks where the outage is and returns parish, community, lat and lon.
# The location starts at the chosen known place and can be moved by typing new numbers.
def location_inputs(facilities):
    parishes = sorted(facilities["parish"].unique())
    parish = st.selectbox("Parish", parishes, index=parishes.index("Kingston"))
    places = facilities[facilities["parish"] == parish].reset_index(drop=True)
    labels = places["facility"] + " (" + places["community"] + ")"
    place_index = st.selectbox("Near which known place?", range(len(places)), format_func=lambda i: labels[i])
    place = places.iloc[place_index]
    community = st.selectbox(
        "Community", community_choices(parish, facilities),
        index=community_choices(parish, facilities).index(place["community"]),
        accept_new_options=True, help="Pick from the list or type a new name.",
    )
    left, right = st.columns(2)
    lat = left.number_input("Latitude", value=float(place["lat"]), format="%.4f", step=0.001, key=f"lat-{parish}-{place_index}")
    lon = right.number_input("Longitude", value=float(place["lon"]), format="%.4f", step=0.001, key=f"lon-{parish}-{place_index}")
    return parish, community or "", lat, lon


# This function asks when it happened, what was seen, and how many customers.
def detail_inputs():
    left, right = st.columns(2)
    day = left.date_input("Date", value=dt.date.today())
    clock = right.time_input("Time", value=dt.datetime.now().time().replace(second=0, microsecond=0))
    description = st.selectbox("What happened", DESCRIPTIONS, accept_new_options=True,
                               help="Pick from the list or type what the customer said.")
    customers = st.number_input("Customers affected", min_value=0, value=1, step=1,
                                help="All reports for a community or parish together cannot be more than the homes there (Dwellings, communities sheet 2022).")
    return dt.datetime.combine(day, clock), description or "", int(customers)


# This function shows a small map with a pin where the report will go.
def show_pin(lat, lon):
    pin = pd.DataFrame({"lat": [lat], "lon": [lon]})
    figure = px.scatter_map(pin, lat="lat", lon="lon", zoom=PIN_ZOOM, height=380)
    figure.update_traces(marker={"size": 16, "color": "#d62728"}, hovertemplate="Report goes here<extra></extra>")
    draw_jamaica(figure, load_parish_shapes())
    figure.update_layout(map_center={"lat": lat, "lon": lon}, map_zoom=PIN_ZOOM)
    figure.update_layout(margin={"l": 0, "r": 0, "t": 0, "b": 0})
    st.plotly_chart(figure, width="stretch")


# This function saves the report and says clearly whether it worked.
def save_report(report):
    try:
        add_entered_report(report)
    except ValueError as error:
        for problem in error.args[0]:
            st.error(problem)
        return
    except OSError as error:
        st.error(f"Could not save the report: {error}")
        return
    st.success(f"Saved: {report['customers_affected']} customers in {report['community']}, {report['parish']}.")


# This function shows the saved reports so they can be edited or deleted.
def show_saved_reports():
    st.subheader("Saved reports")
    reports = load_entered_reports()
    if reports.empty:
        st.info("No reports entered yet.")
        return
    st.caption("Change a cell or tick rows and press Delete on the keyboard, then press Save changes.")
    edited = st.data_editor(reports, num_rows="dynamic", width="stretch", hide_index=True, key="saved_reports")
    if st.button("Save changes"):
        save_edits(edited.dropna(subset=["lat", "lon"]))


# This function saves edits to the table, or shows why they were refused.
def save_edits(edited):
    try:
        check_and_save_reports(edited)
    except ValueError as error:
        for problem in error.args[0]:
            st.error(problem)
        return
    st.success(f"Saved {len(edited)} reports.")


# This function runs the Enter reports page.
def main():
    st.set_page_config(page_title="Enter reports", layout="wide")
    st.title("📝 Enter outage reports")
    st.caption("Reports saved here appear on the main page when 'Entered' or 'Both' is picked in the sidebar.")
    facilities = load_facilities()
    form_side, map_side = st.columns([3, 2])
    with form_side:
        parish, community, lat, lon = location_inputs(facilities)
        time, description, customers = detail_inputs()
    with map_side:
        show_pin(lat, lon)
    if st.button("Save report", type="primary"):
        save_report({"time": time, "lat": lat, "lon": lon, "parish": parish, "community": community,
                     "description": description, "customers_affected": customers})
    show_saved_reports()


main()
