# app.py
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from config import SEED_STORM1, SEED_STORM2, EPS_KM, MIN_SAMPLES, ZONES, DESCRIPTIONS, HAZARD_MIN_REPORTS
from modules.simulate import generate_storm, make_live_reports
from modules.cluster import cluster_reports, baseline_by_zone
from modules.evaluate import cluster_accuracy, incident_summary, incident_outcomes
from modules.priority import build_priority_list

st.set_page_config(page_title="Outage Intelligence", layout="wide")
st.title("⚡ Outage Intelligence")
st.warning(
    "Research Prototype: Simulated Utility Data. Zones, hospitals and reports are fictional."
)

GREY = "#9e9e9e"
PALETTE = px.colors.qualitative.Dark24
OFFLINE = "Offline (no map tiles)"
ONLINE = "OpenStreetMap (needs internet)"


@st.cache_data
def load_storm(seed):
    return generate_storm(seed)


def label(incident_id):
    return "Isolated" if incident_id == 0 else f"Incident {incident_id}"


def colour_map(ids):
    cmap = {"Isolated": GREY}
    for i in sorted(set(ids)):
        if i != 0:
            cmap[label(i)] = PALETTE[(i - 1) % len(PALETTE)]
    return cmap


def make_map(data, column, title, background):
    plot = data.copy()
    plot["group"] = plot[column].map(label)
    cmap = colour_map(plot[column])
    hover = ["report_id", "time", "service_zone", "description", "customers_affected"]

    if background == OFFLINE:
        fig = px.scatter(
            plot,
            x="longitude",
            y="latitude",
            color="group",
            color_discrete_map=cmap,
            hover_data=hover,
            height=540,
            title=title,
        )
        fig.add_scatter(
            x=[z["lon"] for z in ZONES.values()],
            y=[z["lat"] for z in ZONES.values()],
            mode="markers+text",
            text=[
                n + (" (hospital)" if z["hospital"] else "") for n, z in ZONES.items()
            ],
            textposition="top center",
            marker=dict(symbol="square", size=9, color="black"),
            showlegend=False,
            hoverinfo="skip",
        )
        # keep distances roughly true: 1 degree of longitude is shorter than 1 of latitude
        fig.update_yaxes(scaleanchor="x", scaleratio=1 / np.cos(np.radians(18)))
        fig.update_xaxes(title="Longitude")
        fig.update_yaxes(title="Latitude")
    else:
        fig = px.scatter_map(
            plot,
            lat="latitude",
            lon="longitude",
            color="group",
            color_discrete_map=cmap,
            hover_data=hover,
            zoom=10,
            height=540,
            map_style="open-street-map",
            title=title,
            center=dict(lat=plot["latitude"].mean(), lon=plot["longitude"].mean()),
        )
    fig.update_traces(marker=dict(size=11), selector=dict(mode="markers"))
    st.plotly_chart(fig, width="stretch")


# ---------------- Sidebar ----------------
page = st.sidebar.radio(
    "Page", ["1. Map and incidents", "2. Priority list", "3. Accuracy check"]
)

st.sidebar.header("Explore")
storm_choice = st.sidebar.selectbox(
    "Storm to show", ["Storm 2 (reported)", "Storm 1 (tuning)"]
)
seed = SEED_STORM2 if storm_choice.startswith("Storm 2") else SEED_STORM1
eps_km = st.sidebar.slider(
    "Max distance between reports (km)", 0.1, 3.0, float(EPS_KM), 0.1
)
min_samples = st.sidebar.slider(
    "Min reports to form an incident", 2, 10, int(MIN_SAMPLES)
)
background = st.sidebar.radio("Map background", [OFFLINE, ONLINE])
st.sidebar.caption(
    "Sliders affect pages 1 and 2 only. Page 3 always uses the locked settings."
)
if (eps_km, min_samples) != (EPS_KM, MIN_SAMPLES):
    st.sidebar.info(f"Locked settings are {EPS_KM} km and {MIN_SAMPLES} reports.")

st.sidebar.header("Priority options")
use_keywords = st.sidebar.checkbox("Raise priority for hazard words (sparks, line down)", value=False)
min_hazard = st.sidebar.slider("Hazard reports needed", 1, 5, HAZARD_MIN_REPORTS)

# ---------------- Live demo reports (pages 1 and 2 only) ----------------
if "live" not in st.session_state:
    st.session_state.live = pd.DataFrame()

base_storm = load_storm(seed)

st.sidebar.header("Add live reports")
live_zone = st.sidebar.selectbox("Zone", list(ZONES))
live_east = st.sidebar.slider("Km east of zone centre", -4.0, 4.0, 2.0, 0.5)
live_north = st.sidebar.slider("Km north of zone centre", -4.0, 4.0, 2.0, 0.5)
live_n = st.sidebar.slider("Number of reports", 1, 10, 5)
live_desc = st.sidebar.selectbox("Report wording", ["Random"] + DESCRIPTIONS)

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

storm = pd.concat([base_storm, st.session_state.live], ignore_index=True)
df = cluster_reports(storm, eps_km, min_samples)

# ---------------- Page 1 ----------------
if page.startswith("1"):
    st.subheader("Map and incidents")
    c1, c2, c3 = st.columns(3)
    c1.metric("Reports", len(df))
    c2.metric(
        "Possible incidents",
        df.loc[df["predicted_incident_id"] != 0, "predicted_incident_id"].nunique(),
    )
    c3.metric("Isolated reports", int((df["predicted_incident_id"] == 0).sum()))

    tab_ai, tab_truth = st.tabs(
        ["AI grouping (DBSCAN)", "Answer key (simulation only)"]
    )
    with tab_ai:
        make_map(
            df,
            "predicted_incident_id",
            "Possible incidents (grey = isolated report)",
            background,
        )
    with tab_truth:
        make_map(
            df,
            "true_incident_id",
            "Real simulated incidents (grey = isolated report)",
            background,
        )
    st.caption(
        "DBSCAN groups reports by place only. It does not know the cause of any outage."
    )

    with st.expander("All reports"):
        st.dataframe(df, width="stretch", hide_index=True)

# ---------------- Page 2 ----------------
elif page.startswith("2"):
    st.subheader("Priority list")
    st.caption(
        "Ranked by written rules, not by AI. The AI part is the grouping on page 1."
    )
    pr = build_priority_list(df, use_keywords=use_keywords, min_hazard=min_hazard)

    def colour_row(row):
        colours = {"Critical": "#f8d7da", "High": "#fff3cd", "Routine": "#d4edda"}
        return [f"background-color: {colours[row['priority']]}; color: black"] * len(
            row
        )

    st.dataframe(pr.style.apply(colour_row, axis=1), width="stretch", hide_index=True)

    with st.expander("The rules"):
        st.markdown(
            "- **Critical:** a fictional hospital in the zone, or 300+ customers affected\n"
            "- **High:** 100 to 299 customers affected\n"
            "- **Routine:** under 100 customers affected\n"
            "- **Tie-break:** more customers first, then more reports"
        )

# ---------------- Page 3 ----------------
else:
    st.subheader("Accuracy check: Storm 2")
    st.caption(
        f"Settings were tuned on Storm 1 only and locked at {EPS_KM} km and {MIN_SAMPLES} reports. "
        "Storm 2 was never used for tuning."
    )
    storm2 = load_storm(SEED_STORM2)
    ai = cluster_reports(storm2, EPS_KM, MIN_SAMPLES)
    base = baseline_by_zone(storm2)

    c1, c2, c3 = st.columns(3)
    c1.metric("Reports", len(storm2))
    c2.metric("DBSCAN: placed correctly", f"{cluster_accuracy(ai):.0%}")
    c3.metric("Baseline (by zone): placed correctly", f"{cluster_accuracy(base):.0%}")

    ai_s, base_s = incident_summary(ai), incident_summary(base)
    table = pd.DataFrame(
        [
            {"Method": "DBSCAN", **{k.capitalize(): v for k, v in ai_s.items()}},
            {
                "Method": "Baseline (group by zone)",
                **{k.capitalize(): v for k, v in base_s.items()},
            },
        ]
    )
    st.markdown("**Real incidents: found, merged, split or missed**")
    st.dataframe(table, width="stretch", hide_index=True)

    st.markdown("**Outcome for each real incident**")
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
        "on real outage reports. The answer key comes from our own simulation. "
        "Results come from one storm."
    )
