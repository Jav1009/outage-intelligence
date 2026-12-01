import json
import plotly.express as px
import plotly.graph_objects as go
from config import PARISHES_FILE

JAMAICA_CENTRE = {"lat": 18.13, "lon": -77.30}
JAMAICA_ZOOM = 7.7
NOT_GROUPED = -1
JAMAICA_BOUNDS = {"west": -78.7, "east": -75.9, "south": 17.5, "north": 18.8}
SEA_COLOUR = "#dbe9f4"
LAND_COLOUR = "#f5f1e6"
BORDER_COLOUR = "#7a7a7a"


# This function loads the parish outlines and renames "Saint Ann" to "St Ann" to match the sheets.
def load_parish_shapes():
    shapes = json.loads(PARISHES_FILE.read_text())
    for feature in shapes["features"]:
        name = feature["properties"]["shapeName"]
        feature["properties"]["parish"] = name.replace("Saint ", "St ")
    return shapes


# This function counts outages and customers without power in every parish.
# Parishes with no reports still appear with zeros.
def parish_outage_totals(reports, groups, shapes):
    all_parishes = [feature["properties"]["parish"] for feature in shapes["features"]]
    grouped = reports.assign(group=groups)
    totals = grouped.groupby("parish").agg(
        reports=("parish", "size"),
        customers_affected=("customers_affected", "sum"),
    )
    incidents = grouped[grouped["group"] != NOT_GROUPED].groupby("parish")["group"].nunique()
    totals = totals.join(incidents.rename("incidents")).reindex(all_parishes)
    return totals.fillna(0).astype(int).rename_axis("parish").reset_index()


# This function draws Jamaica with each parish shaded by customers without power.
# A bubble marks each possible outage area, sized by customers and labelled with its rank.
def build_jamaica_outage_map(reports, groups, ranking, shapes):
    totals = parish_outage_totals(reports, groups, shapes)
    figure = _parish_layer(totals, shapes)
    _add_parish_names(figure, shapes)
    _add_outage_bubbles(figure, ranking)
    figure.update_layout(margin={"l": 0, "r": 0, "t": 0, "b": 0}, legend={"x": 0.01, "y": 0.99})
    lock_to_jamaica(figure)
    return figure


# This function draws Jamaica's parishes as the background of any map, with no map service needed.
# Land is beige, parish borders grey, and the sea light blue.
def draw_jamaica(figure, shapes):
    figure.update_layout(map_style="white-bg", map_layers=[
        _sea_layer(),
        {"source": shapes, "type": "fill", "color": LAND_COLOUR, "below": "traces"},
        {"source": shapes, "type": "line", "color": BORDER_COLOUR, "line": {"width": 1}, "below": "traces"},
    ])
    figure.add_trace(_parish_name_trace(shapes))
    figure.update_layout(map_bounds=JAMAICA_BOUNDS)


# This function colours the sea and stops the map from being dragged away from Jamaica.
def lock_to_jamaica(figure):
    figure.update_layout(map_style="white-bg", map_layers=[_sea_layer()], map_bounds=JAMAICA_BOUNDS)


# This function makes a light-blue box covering the sea around Jamaica.
def _sea_layer():
    west, east = JAMAICA_BOUNDS["west"], JAMAICA_BOUNDS["east"]
    south, north = JAMAICA_BOUNDS["south"], JAMAICA_BOUNDS["north"]
    box = [[west, south], [east, south], [east, north], [west, north], [west, south]]
    sea = {"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": [box]}}
    return {"source": sea, "type": "fill", "color": SEA_COLOUR, "below": "traces"}


# This function shades each parish from pale yellow (no outages) to dark red (many).
def _parish_layer(totals, shapes):
    return px.choropleth_map(
        totals, geojson=shapes, locations="parish", featureidkey="properties.parish",
        color="customers_affected", color_continuous_scale="YlOrRd",
        hover_name="parish",
        hover_data={"parish": False, "incidents": True, "reports": True, "customers_affected": True},
        labels={"customers_affected": "Customers without power"},
        center=JAMAICA_CENTRE, zoom=JAMAICA_ZOOM, height=600, opacity=0.85, map_style="white-bg",
    )


# This function writes each parish name in the middle of the parish.
def _add_parish_names(figure, shapes):
    figure.add_trace(_parish_name_trace(shapes))


# This function makes the layer of parish names.
def _parish_name_trace(shapes):
    centres = [_shape_centre(feature) for feature in shapes["features"]]
    return go.Scattermap(
        lat=[centre[0] for centre in centres], lon=[centre[1] for centre in centres],
        mode="text", text=[feature["properties"]["parish"] for feature in shapes["features"]],
        textfont={"size": 12, "color": "#333333"}, hoverinfo="skip", showlegend=False,
    )


# This function finds the middle of a parish outline (average of its largest ring's corners).
def _shape_centre(feature):
    geometry = feature["geometry"]
    polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
    ring = max((polygon[0] for polygon in polygons), key=len)
    return sum(point[1] for point in ring) / len(ring), sum(point[0] for point in ring) / len(ring)


# This function adds a bubble for each possible outage area on top of the parishes.
def _add_outage_bubbles(figure, ranking):
    if ranking.empty:
        return
    figure.add_trace(go.Scattermap(
        lat=ranking["lat"], lon=ranking["lon"], mode="markers+text",
        marker={"size": _bubble_sizes(ranking["customers_affected"]), "color": "#111111", "opacity": 0.7},
        text=["#" + str(rank) for rank in ranking["rank"]],
        textposition="top right", textfont={"size": 13, "color": "#111111"},
        hovertext=_bubble_labels(ranking), hoverinfo="text",
        name="Outage area (#priority)",
    ))


# This function makes bubble sizes between 12 and 40 so big outages stand out.
def _bubble_sizes(customers):
    spread = max(customers.max() - customers.min(), 1)
    return (12 + 28 * (customers - customers.min()) / spread).tolist()


# This function writes the hover text for each outage bubble.
def _bubble_labels(ranking):
    return [
        f"#{row.rank} {row.community}, {row.parish}<br>"
        f"{row.reports} reports · {row.customers_affected} customers<br>Score {row.score}"
        for row in ranking.itertuples()
    ]
