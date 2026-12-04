# modules/jamaica_map.py
"""Maps for the app. The Jamaica map needs no internet: the parish outlines come
from data/demo/jamaica_parishes.geojson (geoBoundaries, simplified)."""
import json

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from config import (ZONES, HOSPITALS, HOSPITAL_RADIUS_KM, PARISHES_FILE,
                    JAMAICA_BOUNDS, LIVE_ID, ENTERED_ID)

SEA_COLOUR = "#dbe9f4"
LAND_COLOUR = "#f5f1e6"
BORDER_COLOUR = "#7a7a7a"
GREY = "#7f7f7f"
EXTRA_COLOURS = {ENTERED_ID: "#8c564b", LIVE_ID: "#000000"}
PALETTE = px.colors.qualitative.Dark24
JAMAICA_CENTRE = {"lat": 18.13, "lon": -77.30}
JAMAICA_ZOOM = 7.4
EXTRA_NAMES = {ENTERED_ID: "Entered reports", LIVE_ID: "Added demo reports"}  # answer-key view only

ISLAND = "Whole island"
STORM_AREA = "Storm area"


def load_parish_shapes():
    """Parish outlines as GeoJSON, with 'Saint X' shortened to 'St X'."""
    shapes = json.loads(PARISHES_FILE.read_text(encoding="utf-8"))
    for feature in shapes["features"]:
        feature["properties"]["parish"] = feature["properties"]["shapeName"].replace("Saint ", "St ")
    return shapes


# ---------- legend order and colours ----------

def label(incident_id, truth=False):
    """Legend text for an incident number. 0 = isolated report."""
    if incident_id == 0:
        return "Isolated"
    if truth and incident_id in EXTRA_NAMES:
        return EXTRA_NAMES[incident_id]
    return f"Incident {incident_id}"


def _id_order(ids, truth=False):
    """Incident numbers in legend order: 1, 2, 3 ... (not 1, 10, 2), then entered/added
    reports (answer-key view), then 0 = Isolated last."""
    ids = set(int(i) for i in ids)
    extras = set(EXTRA_NAMES) if truth else set()
    return (sorted(i for i in ids if i != 0 and i not in extras)
            + sorted(ids & extras) + ([0] if 0 in ids else []))


def legend_order(ids, truth=False):
    """Legend text in the order the legend should show."""
    return [label(i, truth) for i in _id_order(ids, truth)]


def colour_map(ids, truth=False):
    """One fixed colour per incident number, so the same incident has the same colour
    wherever it is drawn. Isolated = grey."""
    cmap = {label(0): GREY}
    for i in set(ids):
        if i == 0:
            continue
        cmap[label(i, truth)] = (EXTRA_COLOURS[i] if truth and i in EXTRA_COLOURS
                                 else PALETTE[(i - 1) % len(PALETTE)])
    return cmap


# ---------- background ----------

def _sea_layer():
    w, e, s, n = (JAMAICA_BOUNDS[k] for k in ("west", "east", "south", "north"))
    box = [[w, s], [e, s], [e, n], [w, n], [w, s]]
    sea = {"type": "Feature", "properties": {},
           "geometry": {"type": "Polygon", "coordinates": [box]}}
    return {"source": sea, "type": "fill", "color": SEA_COLOUR, "below": "traces"}


def _shape_centre(feature):
    geometry = feature["geometry"]
    polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
    ring = max((p[0] for p in polygons), key=len)
    return sum(pt[1] for pt in ring) / len(ring), sum(pt[0] for pt in ring) / len(ring)


def _parish_names(shapes):
    centres = [_shape_centre(f) for f in shapes["features"]]
    return go.Scattermap(
        lat=[c[0] for c in centres], lon=[c[1] for c in centres], mode="text",
        text=[f["properties"]["parish"] for f in shapes["features"]],
        textfont={"size": 11, "color": "#555555"}, hoverinfo="skip", showlegend=False,
    )


def _draw_jamaica(fig, shapes):
    """Sea, land and parish borders, drawn by the browser with no map service."""
    fig.update_layout(map_style="white-bg", map_layers=[
        _sea_layer(),
        {"source": shapes, "type": "fill", "color": LAND_COLOUR, "below": "traces"},
        {"source": shapes, "type": "line", "color": BORDER_COLOUR,
         "line": {"width": 1}, "below": "traces"},
    ])
    fig.add_trace(_parish_names(shapes))


# ---------- view ----------

def _view(data, view):
    """Centre and zoom for the whole island or for the area the reports cover."""
    if view == ISLAND or data.empty:
        return JAMAICA_CENTRE, JAMAICA_ZOOM
    lat, lon = data["latitude"], data["longitude"]
    lat_span = max(lat.max() - lat.min(), 0.02) * 1.4
    lon_span = max(lon.max() - lon.min(), 0.02) * 1.4
    zoom = min(np.log2(360 * 900 / (512 * lon_span)), np.log2(360 * 520 / (512 * lat_span))) - 0.2
    centre = {"lat": float((lat.max() + lat.min()) / 2), "lon": float((lon.max() + lon.min()) / 2)}
    return centre, float(min(zoom, 12.5))


def _add_hospitals(fig):
    fig.add_trace(go.Scattermap(
        lat=[h["lat"] for h in HOSPITALS.values()], lon=[h["lon"] for h in HOSPITALS.values()],
        mode="markers+text", text=["H"] * len(HOSPITALS), textfont={"color": "white", "size": 11},
        marker={"size": 20, "color": "#d62728"}, name="Hospital (fictional)", legendrank=3000,
        hovertext=list(HOSPITALS), hoverinfo="text",
    ))
    # a ring showing the distance inside which a hospital makes an incident Critical
    angles = np.linspace(0, 2 * np.pi, 49)
    lat_r = HOSPITAL_RADIUS_KM / 111.0
    for name, h in HOSPITALS.items():
        lon_r = HOSPITAL_RADIUS_KM / (111.0 * np.cos(np.radians(h["lat"])))
        fig.add_trace(go.Scattermap(
            lat=h["lat"] + lat_r * np.sin(angles), lon=h["lon"] + lon_r * np.cos(angles),
            mode="lines", line={"color": "#d62728", "width": 1.5}, showlegend=False,
            hoverinfo="skip",
        ))


def _add_zone_centres(fig, names=True):
    """Zone centres. Names are drawn on the map only when zoomed in; hover always works."""
    fig.add_trace(go.Scattermap(
        lat=[z["lat"] for z in ZONES.values()], lon=[z["lon"] for z in ZONES.values()],
        mode="markers+text" if names else "markers",
        text=[n.replace("Zone ", "") for n in ZONES],
        textposition="bottom right", textfont={"size": 11, "color": "#222222"},
        marker={"size": 8, "color": "#222222"}, name="Zone centre (fictional)",
        legendrank=3100, hovertext=list(ZONES), hoverinfo="text",
    ))


def make_report_map(data, column, title, background, view=STORM_AREA, truth=False,
                    priority=None, show_hospitals=True, show_zones=True, height=560):
    """Map of reports coloured by incident, with a legend in number order.

    background: 'offline' draws Jamaica from the parish file; 'online' uses OpenStreetMap.
    priority: optional priority list. Each legend entry then ends with its priority rank
    (written in the legend, not on the map, so it also works with no map fonts).
    """
    plot = data.copy()
    ranks = {} if priority is None or priority.empty else dict(zip(priority["incident"], priority["rank"]))

    def name(i):
        i = int(i)
        return label(i, truth) + (f" · priority #{ranks[i]}" if i in ranks and not truth else "")

    plot["group"] = plot[column].map(name)
    base_names = colour_map(plot[column], truth)
    cmap = {name(i): base_names[label(int(i), truth)] for i in set(plot[column])}
    order = [name(i) for i in _id_order(plot[column], truth)]
    centre, zoom = _view(plot, view)
    fig = px.scatter_map(
        plot, lat="latitude", lon="longitude", color="group",
        color_discrete_map=cmap,
        category_orders={"group": order},
        hover_data=["report_id", "time", "service_zone", "description", "customers_affected"],
        center=centre, zoom=zoom, height=height, title=title,
        map_style="open-street-map",
    )
    fig.update_traces(marker={"size": 11, "opacity": 0.95})
    for rank, trace in enumerate(fig.data):          # legend order = trace order
        trace.legendrank = 1000 + rank
    if background == "offline":
        _draw_jamaica(fig, load_parish_shapes())
        fig.update_layout(map_bounds=JAMAICA_BOUNDS)
    if show_hospitals:
        _add_hospitals(fig)
    if show_zones:
        _add_zone_centres(fig, names=(view != ISLAND))
    fig.update_layout(
        legend={"title": {"text": "Legend"}, "traceorder": "normal", "itemsizing": "constant"},
        margin={"l": 0, "r": 0, "t": 40, "b": 0},
    )
    return fig


def make_pin_map(lat, lon, height=360):
    """Small offline map with one pin, used on the Enter reports page."""
    pin = pd.DataFrame({"latitude": [lat], "longitude": [lon]})
    fig = px.scatter_map(pin, lat="latitude", lon="longitude", zoom=10, height=height,
                         center={"lat": lat, "lon": lon})
    fig.update_traces(marker={"size": 16, "color": "#d62728"},
                      hovertemplate="Report goes here<extra></extra>")
    _draw_jamaica(fig, load_parish_shapes())
    fig.update_layout(map_bounds=JAMAICA_BOUNDS, margin={"l": 0, "r": 0, "t": 0, "b": 0})
    return fig
