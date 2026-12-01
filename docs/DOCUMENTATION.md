# ⚡ Outage Intelligence: Full Project Documentation

**Smart Caribbean Utilities · End-of-Year AI Project 2026 · Associate of Science in AI, Amber National AI Lab**
**Group 19 · Project C: AI Outage Intelligence**
Trainer / reviewer: Mr. Solomon Jones · Symposium: Monday 14 December 2026, UTech Papine

> **Research prototype.** The outage reports are **simulated**, or typed in by hand on the Enter reports page. They are placed around real Jamaican public facilities using **approximate** public locations. No real customer, name, address or meter data is used. Nothing here represents a real utility company.

---

## Contents

1. [The project in one page](#1-the-project-in-one-page)
2. [Install and run](#2-install-and-run)
3. [Using the app](#3-using-the-app)
4. [How the pieces fit together](#4-how-the-pieces-fit-together)
5. [The data: every file and every column](#5-the-data-every-file-and-every-column)
6. [How the AI works (DBSCAN)](#6-how-the-ai-works-dbscan)
7. [The priority rule](#7-the-priority-rule)
8. [Rules for entered reports](#8-rules-for-entered-reports)
9. [Evaluation and results](#9-evaluation-and-results)
10. [Code reference: every file and function](#10-code-reference-every-file-and-function)
11. [Settings you can change](#11-settings-you-can-change)
12. [Tests](#12-tests)
13. [Limits, ethics and what a real utility would need](#13-limits-ethics-and-what-a-real-utility-would-need)
14. [Troubleshooting](#14-troubleshooting)
15. [Glossary](#15-glossary)
16. [Sources and credits](#16-sources-and-credits)

---

## 1. The project in one page

### The problem
During a storm, a utility control room can receive hundreds of separate outage reports ("no power", "line down", "loud bang"). Many of them describe the **same** fault: one broken line can black out a whole street, and every house on that street may call in. An operator reading the reports one by one cannot quickly see:

- how many separate problems there really are,
- where they are, and
- which one to send a crew to first.

### What this prototype does
1. **Collects outage reports.** They are either simulated (made up by the computer, with a hidden answer key) or typed in by a person on the **Enter reports** page.
2. **Groups nearby reports into possible incidents** using **DBSCAN**, a clustering method from machine learning.
3. **Shows everything on maps of Jamaica.** The parish map is shaded by customers without power. The second map shows every report and every hospital, police station, fire station and other important facility.
4. **Ranks the incidents** with a clear, written rule: *customers affected + the points of every important facility within 2 km*.
5. **Measures how well the grouping worked** by comparing it with the simulator's answer key and with a simple no-AI method (group by community).

### Who it is for
A **control-room operator** deciding which areas to send crews to first.

### What it does NOT do
- It does **not** find the **cause** of an outage. It only groups reports by **place**. Every group is a *possible* incident, never a confirmed fault.
- It does **not** use real customer or utility data.
- The priority list is a **rule written by people**, not an AI guess, so anyone can check why an incident is ranked where it is.

---

## 2. Install and run

### Requirements
- Python 3.10 or newer (tested on Python 3.12)
- Git

### Install

```bash
git clone https://github.com/Jav1009/outage-intelligence.git
cd outage-intelligence

python -m venv .venv
# Windows:
.venv\Scripts\activate
# Mac / Linux:
source .venv/bin/activate

pip install -r requirements.txt
pip install pytest          # only needed to run the tests
```

### Run the app

```bash
streamlit run app.py
```

The app opens at **http://localhost:8501**. It works **offline**: all data and the Jamaica map outline are stored in the project, so no internet, map service or API key is needed.

### Run the tests

```bash
python -m pytest tests
```

All 13 tests should pass.

---

## 3. Using the app

The app has two pages, listed in the left-hand menu: **app** (the main page) and **Enter Reports**.

### 3.1 Main page

#### Sidebar settings

| Setting | What it does | Default |
|---|---|---|
| **Data**: Simulated / Entered / Both | Which reports to use. *Simulated* = computer-made reports. *Entered* = reports typed in on the Enter reports page. *Both* = the two together. | Simulated |
| Number of real incidents | How many true outages the simulator creates (1–15) | 8 |
| Isolated one-off reports | How many random single reports ("noise") are added (0–40) | 15 |
| Random seed | Changes the random numbers. The same seed always gives the same data. | 42 |
| Max distance between reports (km) | DBSCAN's `eps`: how close two reports must be to count as neighbours (0.2–3.0 km) | 1.0 |
| Min reports to form a group | DBSCAN's `min_samples`: how many reports a group needs (2–8) | 3 |
| Facility radius for priority (km) | How close a facility must be to an incident to add its points (0.5–5.0 km) | 2.0 |
| Show facilities on map | Turns the facility dots on or off on the second map | On |

#### What the page shows (top to bottom)

1. **Four numbers:** total reports, possible incidents found, customers affected, and reports left on their own (reports DBSCAN did not put in any group).
2. **Jamaica outage map:** all 14 parishes drawn from the boundary file. Each parish is shaded from pale yellow (no customers without power) to dark red (most). A dark bubble marks each possible incident: bigger means more customers, and **#1, #2 …** is its place on the priority list. Hovering shows the details.
3. **Reports and facilities map:** every report as a small solid dot coloured by its group ("Incident 1", "Incident 2"… or "On its own"), with the 93 facilities as big faded dots underneath, coloured by type (hospital red, police blue, fire orange, power purple, water teal, other grey).
4. **Priority list:** the ranked table of incidents (columns explained in [section 5.6](#56-priority-list-table)).
5. **How well did the grouping work?:** DBSCAN compared with the baseline on the simulated reports (see [section 9](#9-evaluation-and-results)).
6. **Report table** (click to open): every report with the group DBSCAN gave it.
7. **Facilities sheet** (click to open): the full facilities table.

### 3.2 Enter Reports page

Used to type in an outage report by hand, for example from a phone call.

| Box | What to enter |
|---|---|
| **Parish** | One of the 14 parishes |
| **Near which known place?** | A facility in that parish. This fills in the latitude and longitude, and the red pin on the small map moves there. |
| **Community** | Pick from the list (communities sheet + facilities sheet for that parish) or type a new name |
| **Latitude / Longitude** | Filled in from the known place. Change them to move the pin. |
| **Date / Time** | When the outage was reported (defaults to now) |
| **What happened** | Pick a description or type your own |
| **Customers affected** | How many customers (homes) are without power |

- Press **Save report**. A **green** message appears only after the report is really saved. If anything is wrong, a **red** message names the box and the reason (see [section 8](#8-rules-for-entered-reports)).
- **Saved reports** lists everything entered so far. Change a cell, or select rows and press Delete on the keyboard, then press **Save changes**. Edits go through the same checks.
- Entered reports appear on the main page when **Data** is set to *Entered* or *Both*.
- A single report does not become an incident by itself. DBSCAN needs at least `min_samples` (default 3) reports within `eps` (default 1 km) of each other. A lone report still appears as a dot and still counts in its parish's colour.

---

## 4. How the pieces fit together

### 4.1 Data flow

```mermaid
flowchart LR
    F[jamaica_facilities.csv<br/>93 places + points] --> G[data_gen.py<br/>simulated reports]
    C[jamaica_communities.csv<br/>population + homes] --> G
    E[Enter Reports page] --> S[report_store.py<br/>checks + saves CSV]
    C --> S
    G --> R[Reports table]
    S --> R
    R --> D[clustering.py<br/>DBSCAN groups]
    D --> P[priority.py<br/>score + rank]
    F --> P
    D --> V[evaluation.py<br/>vs answer key + baseline]
    P --> M[jamaica_map.py<br/>parish map + bubbles]
    B[jamaica_parishes.geojson<br/>parish outlines] --> M
    M --> A[app.py<br/>main page]
    P --> A
    V --> A
```

In words:
1. Reports come from the **simulator** (`data_gen.py`), from the **saved entered reports** (`report_store.py`), or from both.
2. **DBSCAN** (`clustering.py`) gives each report a group number, or −1 if it is on its own.
3. **Priority** (`priority.py`) turns each group into one incident, finds the facilities near it, scores it and ranks it.
4. **Evaluation** (`evaluation.py`) compares the groups with the simulator's answer key and with the baseline.
5. **Maps** (`jamaica_map.py`) draw Jamaica from the parish outline file and put the results on top.
6. **`app.py`** shows it all on one page.

### 4.2 Folder structure

```
outage-intelligence/
├── app.py                     # Main page (Streamlit screen only)
├── config.py                  # All settings and file paths
├── pages/
│   └── 1_Enter_Reports.py     # Second page: type in reports by hand
├── modules/
│   ├── places.py              # Loads the facilities and communities sheets
│   ├── data_gen.py            # Makes simulated outage reports
│   ├── clustering.py          # DBSCAN grouping + group-by-community baseline
│   ├── evaluation.py          # Scores groups against the answer key
│   ├── priority.py            # Ranks incidents: customers + nearby facility points
│   ├── jamaica_map.py         # Draws Jamaica's parishes; outage map
│   └── report_store.py        # Saves, loads and checks entered reports
├── data/
│   ├── demo/
│   │   ├── jamaica_facilities.csv    # 93 facilities with points and locations
│   │   ├── jamaica_communities.csv   # 772 communities: population + homes (2022)
│   │   └── jamaica_parishes.geojson  # Outlines of the 14 parishes
│   └── entered/
│       └── entered_reports.csv       # Reports typed in (local only, not on GitHub)
├── tests/
│   └── test_core.py           # 13 automatic checks
├── docs/
│   └── DOCUMENTATION.md       # This file
├── requirements.txt
└── README.md
```

### 4.3 Libraries used

| Library | Used for |
|---|---|
| **Streamlit** | The web app: pages, sliders, forms, tables |
| **pandas** | Tables of reports, facilities and communities |
| **NumPy** | Random numbers for the simulator, distance maths |
| **scikit-learn** | DBSCAN clustering and the Adjusted Rand Index score |
| **Plotly** | All maps (MapLibre-based `scatter_map` and `choropleth_map`) |
| **pytest** | Automatic tests |

---

## 5. The data: every file and every column

### 5.1 `data/demo/jamaica_facilities.csv`: important places

93 rows, one per facility, covering all 14 parishes. These are real public places with **approximate** coordinates. They are used to place simulated incidents, to draw the facility dots, and to add priority points.

| Column (in file) | Name in code | Type | Meaning |
|---|---|---|---|
| `Parish` | `parish` | text | Parish the facility is in, e.g. `Kingston`, `St Andrew` |
| `Community` | `community` | text | Community or town, e.g. `Downtown Kingston` |
| `Facility` | `facility` | text | Name, e.g. `Kingston Public Hospital (KPH)` |
| `Type` | `type` | text | Kind of facility (see table below) |
| `Points` | `points` | whole number | Priority points the facility adds when an outage is near it |
| `Latitude (approx)` | `lat` | decimal degrees | North–south position (≈17.8 to 18.5 for Jamaica) |
| `Longitude (approx)` | `lon` | decimal degrees | East–west position (≈ −78.4 to −76.2; negative = west of Greenwich) |
| `Notes` | `notes` | text | Short description, e.g. `Maternity hospital beside KPH` |

`places.load_facilities()` renames the columns to the short names. The file is read with `utf-8-sig` because it contains a dash (–) in some type names.

**Facility types and points**

| Type | Points | How many |
|---|---|---|
| Hospital – Major/Regional | 500 | 5 |
| Hospital – Specialist | 450 | 7 |
| Hospital – General/Community | 400 | 16 |
| Power Plant | 300 | 9 |
| Water Treatment/Dam | 250 | 5 |
| Police Division HQ | 200 | 19 |
| Fire Station | 200 | 26 |
| Fuel Refinery | 200 | 1 |
| Airport | 150 | 3 |
| Seaport | 150 | 2 |
| **Total** | | **93** |

The points reflect how much harm a power loss there causes. Hospitals keep people alive, power plants and water works serve whole areas, and police and fire stations answer emergencies.

**Facilities per parish:** Clarendon 7, Hanover 3, Kingston 13, Manchester 6, Portland 4, St Andrew 15, St Ann 7, St Catherine 8, St Elizabeth 5, St James 8, St Mary 5, St Thomas 4, Trelawny 4, Westmoreland 4.

### 5.2 `data/demo/jamaica_communities.csv`: population and homes

772 rows, one per community, for all 14 parishes (2022 figures).

| Column (in file) | Name in code | Type | Meaning | Used for |
|---|---|---|---|---|
| `Parish` | `parish` | text | Parish | Joining to other tables |
| `Community` | `community` | text | Community name. Large ones are split, e.g. `Denham Town Part 1`. | Community list on the Enter page; home limits |
| `Population (2022)` | `population` | whole number | People living there | Busier parishes get more simulated reports |
| `Dwellings (2022)` | `homes` | whole number | Homes (dwellings) there | **Limit on customers entered** (section 8) |

**Why homes and not people for the limit?** A power company counts *customers* as accounts, which is roughly one per home, not one per person. So "customers affected" in a community should never be more than its number of homes.

Note that 38 community names appear in more than one parish, so the code always looks a community up by **parish and name together**.

**Parish totals**

| Parish | Population (2022) | Homes (2022) | Communities |
|---|---|---|---|
| Clarendon | 258,643 | 78,312 | 79 |
| Hanover | 69,778 | 25,943 | 36 |
| Kingston | 89,187 | 29,007 | 16 |
| Manchester | 193,688 | 61,996 | 75 |
| Portland | 84,975 | 27,447 | 45 |
| St Andrew | 583,716 | 193,044 | 72 |
| St Ann | 175,307 | 62,511 | 52 |
| St Catherine | 542,762 | 167,414 | 54 |
| St Elizabeth | 153,201 | 54,390 | 60 |
| St James | 188,650 | 70,686 | 76 |
| St Mary | 116,500 | 38,660 | 48 |
| St Thomas | 94,481 | 32,587 | 51 |
| Trelawny | 77,427 | 30,193 | 36 |
| Westmoreland | 146,206 | 54,622 | 72 |
| **Jamaica** | **2,774,521** | **926,812** | **772** |

### 5.3 `data/demo/jamaica_parishes.geojson`: the map of Jamaica

The outline of each of the 14 parishes as polygons (GeoJSON format), from geoBoundaries (OpenStreetMap data). It is used to **draw Jamaica** on every map without any outside map service.

| Property | Meaning |
|---|---|
| `shapeName` | Parish name as spelled in the file, e.g. `Saint Ann` |
| `shapeISO` | ISO code, e.g. `JM-06` |
| `shapeID`, `shapeGroup`, `shapeType` | geoBoundaries identifiers (`JAM`, `ADM1` = first-level divisions) |
| `parish` *(added by the code)* | `shapeName` with "Saint " changed to "St ", so it matches the CSV sheets (`St Ann`) |

### 5.4 Simulated reports (made by `data_gen.py`)

Each row is one outage report.

| Column | Type | Meaning |
|---|---|---|
| `time` | date-time | When the report came in. The storm starts at 2026-11-20 18:00 (`STORM_START`). |
| `lat`, `lon` | decimal degrees | Where the report came from |
| `parish` | text | Parish of the facility the report was placed around |
| `community` | text | Community of that facility |
| `description` | text | One of six made-up customer descriptions (e.g. "Sparks seen near pole") |
| `customers_affected` | whole number | Customers without power in this report: 1–39 for incident reports, 1–4 for one-off reports |
| `true_incident` | whole number | **Answer key.** 1, 2, 3 … = which simulated incident the report belongs to. 0 = an isolated one-off report. Used **only** to score the results, never to make the groups. |
| `source` | text | Always `Simulated` (added by `app.py`) |

**How the simulator places reports**
- **Incident reports:** pick a facility (busier parishes are more likely), move about **1 km** away from it to get the incident centre, then create **5–11 reports** scattered about **300 m** around that centre, all within **25 minutes** of each other, starting at a random time in the first 3 hours of the storm.
- **One-off reports:** pick a facility, then place one report about **4 km** away at a random time in the first 4 hours.
- **Parish weighting:** a facility's chance of being picked = its parish population ÷ the number of facilities in that parish. So St Andrew (583,716 people) gets far more reports than Hanover (69,778), but a parish with many facilities does not get extra reports just for having more facilities.
- The same **seed** always gives exactly the same reports.

With the default settings (8 incidents, 15 one-offs, seed 42) there are **76 reports**: 61 belong to incidents (sizes 9, 8, 5, 7, 10, 6, 10, 6) and 15 are one-offs.

### 5.5 Entered reports: `data/entered/entered_reports.csv`

Created the first time a report is saved on the Enter Reports page. This file is listed in `.gitignore`, so it stays on the computer it was typed on and is **not uploaded to GitHub**.

| Column | Type | Meaning |
|---|---|---|
| `time` | date-time | Date + time entered on the form |
| `lat`, `lon` | decimal degrees | Location (from the known place, or typed) |
| `parish` | text | Parish chosen |
| `community` | text | Community chosen or typed |
| `description` | text | What happened |
| `customers_affected` | whole number | Customers without power (1 or more, within the home limits) |

When used on the main page, `report_store.as_analysis_reports()` adds `true_incident` = blank (there is no answer key for real entries) and `source` = `Entered`.

### 5.6 Priority list table

Made by `priority.rank_incidents()`; one row per possible incident.

| Column | Meaning |
|---|---|
| `rank` | 1 = most urgent |
| `incident_group` | The group number DBSCAN gave (0, 1, 2 …) |
| `lat`, `lon` | Incident centre = the average position of its reports |
| `parish`, `community` | The most common parish and community among its reports |
| `reports` | How many reports are in the group |
| `customers_affected` | Total customers across those reports |
| `first_report` | Time of the earliest report in the group |
| `facilities_nearby` | Names of facilities within the radius (default 2 km) |
| `facility_points` | Total points of those facilities |
| `score` | `customers_affected + facility_points` |

Incidents are sorted by `score` (highest first). If two have the same score, the one reported earlier comes first.

### 5.7 Parish totals (behind the Jamaica outage map)

Made by `jamaica_map.parish_outage_totals()`; always 14 rows, with zeros for parishes that have no reports.

| Column | Meaning |
|---|---|
| `parish` | Parish name |
| `reports` | Reports in the parish |
| `customers_affected` | Total customers without power (sets the parish colour) |
| `incidents` | Number of different DBSCAN groups with reports in the parish |

### 5.8 Evaluation table

| Column | Meaning |
|---|---|
| `Method` | "Baseline (group by community)" or "DBSCAN" |
| `Reports placed correctly (%)` | See section 9.1 |
| `Agreement score (ARI)` | Adjusted Rand Index, see section 9.1 |

---

## 6. How the AI works (DBSCAN)

### 6.1 The idea
**DBSCAN** (Density-Based Spatial Clustering of Applications with Noise) groups points that are **packed closely together** and leaves **lonely points alone**. That fits outages well:
- a real fault creates a **tight bunch** of reports in one area, and
- random one-off reports (a single house with a tripped breaker) are **isolated** and should not be grouped.

Unlike some other methods (such as k-means), DBSCAN does **not** need to be told how many incidents there are. It finds that number itself, and it has a built-in idea of "noise" (−1 = not in any group).

### 6.2 The two settings

| Setting | Code name | Default | Meaning |
|---|---|---|---|
| Distance | `eps` / `EPS_KM` | 1.0 km | Two reports closer than this are **neighbours** |
| Group size | `min_samples` / `MIN_SAMPLES` | 3 | A report with at least this many reports (itself included) within `eps` is a **core** report that starts or grows a group |

How a group forms:
1. Find every **core** report (enough neighbours within 1 km).
2. Core reports that are neighbours join the same group, and the group keeps growing through chains of core reports.
3. Non-core reports within 1 km of a core report join that group as **edge** reports.
4. Everything else is **noise** → group −1 → "On its own".

### 6.3 Measuring distance on the Earth
Latitude and longitude are angles, not kilometres. The code uses the **haversine** distance, the straight-line distance over the curved surface of the Earth (radius 6,371 km):
- `clustering.py` converts lat/lon to radians and runs DBSCAN with `metric="haversine"`. Because haversine distances come out in radians, `eps` is given as `EPS_KM / 6371`.
- `priority.distance_km()` uses the same formula to find facilities near an incident.

Check: 0.01° of latitude ≈ 1.11 km (this is one of the tests).

### 6.4 The baseline (no AI)
To show that DBSCAN adds value, we compare it with a simple method a person could do by hand: **put every report from the same community in one group** (`clustering.group_by_community()`). The weakness: one-off reports get lumped in with real incidents that share their community, and an incident that crosses a community border gets split.

---

## 7. The priority rule

```
score = customers affected + (points of every facility within 2 km of the incident centre)
```

- **Customers affected** = the total of `customers_affected` over all reports in the group.
- **Facility points** come straight from the `Points` column of the facilities sheet. Every facility within the radius counts.
- The radius can be changed in the sidebar (0.5–5 km).

**Worked example** (default settings, seed 42):

| Rank | Place | Customers | Facilities within 2 km | Points | Score |
|---|---|---|---|---|---|
| #1 | May Pen, Clarendon | 192 | May Pen Hospital (400) + May Pen Police Station (200) + May Pen Fire Station (200) | 800 | **992** |
| #2 | Spanish Town, St Catherine | 168 | Spanish Town Hospital + Police + Fire | 800 | **968** |
| #5 | Spaldings, Manchester | 242 | Percy Junor Hospital | 400 | **642** |

Spaldings has the **most** customers (242) but ranks below May Pen, because May Pen's outage also threatens a hospital, a police station and a fire station.

**Why a rule and not AI?** In an emergency, an operator and their supervisor must be able to see and defend *why* one area comes before another. A written rule is open, fair and easy to check. It is also easy to change if the utility values things differently.

---

## 8. Rules for entered reports

Before a report is saved (`report_store.check_report()` and `check_home_limits()`), every rule below must pass. If one fails, **nothing is saved** and the red message names the box.

| Box | Rule | Message if broken |
|---|---|---|
| Community | Must not be empty | "Community: type the community or district name." |
| What happened | Must not be empty | "What happened: pick or type what the customer said." |
| Latitude | 17.6 to 18.6 (inside Jamaica) | "Latitude: must be between 17.6 and 18.6 to be in Jamaica." |
| Longitude | −78.5 to −76.1 (inside Jamaica) | "Longitude: must be between -78.5 and -76.1 to be in Jamaica." |
| Customers affected | 1 or more | "Customers affected: must be 1 or more." |
| Customers affected | **Community limit:** if the community is in the communities sheet, the total customers of **all** its saved reports plus this one must not be more than its **homes (Dwellings 2022)** | e.g. "Customers affected: Denham Town Part 1 (Kingston) would total 1,800, but it only has 1,690 homes (2022)." |
| Customers affected | **Parish limit:** the total customers of all reports in the parish must not be more than the parish's **homes**. This also covers community names that are not in the sheet (such as "Downtown Kingston" or a newly typed name). | e.g. "Customers affected: Kingston would total 31,709, but the parish only has 29,007 homes (2022)." |

The same home limits are checked when the **Saved reports** table is edited and **Save changes** is pressed.

---

## 9. Evaluation and results

### 9.1 How we score the groups
Only **simulated** reports have an answer key (`true_incident`), so only they are scored. The answer key is used **after** grouping, never during it.

**Reports placed correctly (%)** (`evaluation.percent_correct()`):
- For each group found, take the real incident that most of its reports came from. Those reports count as correct; the rest of the group counts as wrong.
- A report left **on its own** (−1) is correct only if it really was a one-off (`true_incident = 0`).
- Correct ÷ all reports × 100.

**Agreement score: Adjusted Rand Index (ARI)** (`evaluation.agreement_score()`, from scikit-learn):
- Looks at every **pair** of reports and asks: "Are these two together in the answer key, and are they together in our groups?"
- **1.0** = perfect match. **0** = no better than random. It can go slightly below 0.
- It is stricter than the percentage, because it punishes both merging two incidents and splitting one.

### 9.2 Results: default settings (seed 42, 76 reports, 8 incidents + 15 one-offs, eps 1.0 km, min_samples 3)

| Method | Reports placed correctly | ARI |
|---|---|---|
| Baseline (group by community) | 94.7% | 0.754 |
| **DBSCAN** | **100.0%** | **1.000** |

### 9.3 Results over 20 different storms (seeds 1–20, 8 incidents + 15 one-offs)

One seed can be lucky, so we ran 20 different simulated storms.

| Method | Correct % (average) | Correct % (worst) | ARI (average) |
|---|---|---|---|
| Baseline (group by community) | 90.0% | 77.9% | 0.699 |
| **DBSCAN (eps 1.0 km, min 3)** | **94.7%** | **81.8%** | **0.935** |

**Busier storm** (15 incidents + 40 one-offs, 20 seeds): baseline 80.8% / ARI 0.419 against **DBSCAN 92.4% / ARI 0.911**. The more noise there is, the further the baseline falls behind, because it cannot tell one-off reports from real incidents.

### 9.4 How the settings change the result (20 seeds, 8 incidents + 15 one-offs)

| eps (km) | min_samples | Correct % (avg) | ARI (avg) | What happens |
|---|---|---|---|---|
| 0.3 | 3 | 61.8% | 0.209 | Too small: incidents break into pieces, many reports left alone |
| 0.5 | 3 | 90.4% | 0.754 | Still splits some incidents |
| **1.0** | **3** | **94.7%** | **0.935** | **Best: the chosen setting** |
| 2.0 | 3 | 92.1% | 0.888 | Starts merging nearby incidents |
| 3.0 | 3 | 89.2% | 0.831 | Merges more, pulls one-offs into groups |
| 1.0 | 2 | 94.7% | 0.923 | Slightly more one-offs pulled into groups |
| 1.0 | 5 | 94.4% | 0.931 | About the same as 3 |
| 1.0 | 8 | 68.0% | 0.484 | Too strict: small incidents (5–7 reports) are missed |

**Chosen settings: `eps = 1.0 km`, `min_samples = 3`.** The incident reports are spread about 300 m around their centre, so 1 km comfortably links reports from the same incident while keeping most separate incidents apart.

### 9.5 Failures and why
The worst storm for DBSCAN was **seed 9 (81.8%)**. Looking at it closely:
- Two simulated incidents were both placed around **Lucea** (Hanover), and two around **Spanish Town** (St Catherine).
- Their reports overlapped, so DBSCAN joined each pair into one group (2 merges).
- All 15 one-off reports were still correctly left alone.

**Lesson:** DBSCAN groups by **place only**. Two different faults in the same small area at different times will look like one incident. Adding **time** to the grouping (for example, only joining reports within an hour of each other) is the most useful next improvement.

---

## 10. Code reference: every file and function

The code follows Clean Code rules: small functions that each do one thing, clear names, settings in one place (`config.py`), and every function has a short plain-English comment above it. Functions whose names start with `_` are helpers used only inside their own file.

### `config.py`: settings and paths
| Name | Value | Meaning |
|---|---|---|
| `SEED` | 42 | Default random seed |
| `DATA_DIR` | `data/demo` | Folder of the data files |
| `FACILITIES_FILE`, `COMMUNITIES_FILE`, `PARISHES_FILE` | | Paths to the three data files |
| `ENTERED_REPORTS_FILE` | `data/entered/entered_reports.csv` | Where entered reports are saved |
| `STORM_START` | `2026-11-20 18:00` | Start of the simulated storm |
| `EPS_KM` | 1.0 | DBSCAN distance |
| `MIN_SAMPLES` | 3 | DBSCAN group size |
| `FACILITY_RADIUS_KM` | 2.0 | Radius for facility points |
| `DESCRIPTIONS` | 6 texts | Made-up customer descriptions |

### `modules/places.py`: loading the sheets
| Function | What it does | Returns |
|---|---|---|
| `load_facilities()` | Reads the facilities CSV and renames columns to short names | Table, 93 rows |
| `load_parish_population()` | Adds up 2022 population per parish | Table: `parish`, `population` |
| `load_community_homes()` | Reads homes (Dwellings) per community | Table: `parish`, `community`, `homes` |
| `load_parish_homes()` | Adds up homes per parish | Table: `parish`, `homes` |

### `modules/data_gen.py`: the simulator
| Function | What it does |
|---|---|
| `generate_reports(n_incidents, n_noise, seed)` | Main function: makes incident reports and one-off reports, sorted by time |
| `_facility_weights(facilities)` | Chance of each facility being picked (parish population ÷ facilities in the parish) |
| `_pick_facility(rng, facilities, weights)` | Picks one facility at random using those chances |
| `_incident_reports(...)` | Makes 5–11 bunched reports for one incident |
| `_isolated_report(...)` | Makes one scattered one-off report |
| `_report(...)` | Builds one report row |

Constants: `INCIDENT_CENTRE_SPREAD = 0.01°` (≈1 km), `INCIDENT_REPORT_SPREAD = 0.003°` (≈300 m), `ISOLATED_SPREAD = 0.04°` (≈4 km).

### `modules/clustering.py`: grouping
| Function | What it does | Returns |
|---|---|---|
| `cluster_reports(reports, eps_km, min_samples)` | Runs DBSCAN with haversine distance | Group number per report, −1 = on its own |
| `group_by_community(reports)` | The baseline: one group per community | Group number per report |

### `modules/evaluation.py`: scoring
| Function | What it does |
|---|---|
| `percent_correct(true_incidents, found_groups)` | % of reports placed correctly (section 9.1) |
| `_correct_in_group(group, found)` | Counts correct reports in one found group |
| `agreement_score(true_incidents, found_groups)` | Adjusted Rand Index |
| `compare_methods(true, baseline, dbscan)` | Builds the two-row comparison table |
| `_method_row(name, true, groups)` | Builds one row of that table |

### `modules/priority.py`: ranking
| Function | What it does |
|---|---|
| `rank_incidents(reports, groups, facilities, radius_km)` | Main function: one row per incident, with nearby facilities, points, score and rank |
| `_summarise_incident(group)` | Centre, parish, community, number of reports, customers and first time for one group |
| `_facilities_near(incident, facilities, radius_km)` | Facilities within the radius |
| `distance_km(lat1, lon1, lat2, lon2)` | Haversine distance in km |
| `_order(incidents)` | Sorts by score (then earliest report) and numbers the ranks |
| `_empty_ranking()` | Empty table when there are no incidents |

### `modules/jamaica_map.py`: drawing Jamaica
| Function | What it does |
|---|---|
| `load_parish_shapes()` | Reads the GeoJSON and adds a `parish` name that matches the sheets ("St Ann") |
| `parish_outage_totals(reports, groups, shapes)` | Reports, customers and incidents per parish (all 14) |
| `build_jamaica_outage_map(reports, groups, ranking, shapes)` | The shaded parish map with names and numbered bubbles |
| `draw_jamaica(figure, shapes)` | Draws land, parish borders, sea and names under any map, and locks the view to Jamaica |
| `lock_to_jamaica(figure)` | Sea colour + stops the map being dragged away from Jamaica |
| `_sea_layer()` | Light-blue box for the sea |
| `_parish_layer(totals, shapes)` | Parishes coloured pale yellow → dark red by customers |
| `_add_parish_names` / `_parish_name_trace(shapes)` | Parish names at the middle of each parish |
| `_shape_centre(feature)` | Middle of a parish outline (average of its corner points) |
| `_add_outage_bubbles(figure, ranking)` | Bubbles labelled #1, #2 … |
| `_bubble_sizes(customers)` | Bubble size between 12 and 40 by customers |
| `_bubble_labels(ranking)` | Hover text for each bubble |

### `modules/report_store.py`: entered reports
| Function | What it does |
|---|---|
| `load_entered_reports()` | Reads the saved CSV (empty table if none yet) |
| `save_entered_reports(reports)` | Writes the CSV |
| `add_entered_report(report)` | Checks one new report, adds it to the list, checks home limits, saves. Raises `ValueError` with the problems if anything fails. |
| `check_and_save_reports(reports)` | Saves a whole list only if it passes the home limits (used by table edits) |
| `check_home_limits(reports)` | Runs the community and parish home checks |
| `_community_problems(reports)` | Communities whose customers would exceed their homes |
| `_parish_problems(reports)` | Parishes whose customers would exceed their homes |
| `check_report(report)` | Empty-box, inside-Jamaica and at-least-1 checks; each message names the box |
| `as_analysis_reports(reports)` | Shapes entered reports like simulated ones (`true_incident` blank, `source = Entered`) |

### `app.py`: main page
| Function | What it does |
|---|---|
| `sidebar_settings()` | Draws the sidebar and returns the choices |
| `load_reports(settings)` | Simulated, entered or both |
| `facility_colour(type)` | Map colour for a facility type |
| `show_metrics(reports, groups, ranking)` | The four numbers at the top |
| `build_map(...)` | The reports and facilities map |
| `_facilities_first(traces)` | Puts facility dots underneath the reports |
| `add_facility_layer(figure, facilities)` | Facility dots, one legend entry per type |
| `show_priority(ranking, radius_km)` | Priority table and the rule |
| `show_evaluation(reports, groups)` | Comparison table (simulated reports only) |
| `main()` | Runs the page in order |

### `pages/1_Enter_Reports.py`: Enter reports page
| Function | What it does |
|---|---|
| `community_choices(parish, facilities)` | Community names for the parish from both sheets, A–Z |
| `location_inputs(facilities)` | Parish, known place, community, latitude, longitude |
| `detail_inputs()` | Date, time, what happened, customers |
| `show_pin(lat, lon)` | Small map of Jamaica with a red pin |
| `save_report(report)` | Saves; shows green on success or red messages naming each problem |
| `show_saved_reports()` | Editable table of saved reports |
| `save_edits(edited)` | Saves table edits after the home-limit check |
| `main()` | Runs the page |

---

## 11. Settings you can change

| To change… | Edit | Default |
|---|---|---|
| Grouping distance | `EPS_KM` in `config.py` (or the sidebar) | 1.0 km |
| Minimum group size | `MIN_SAMPLES` in `config.py` (or the sidebar) | 3 |
| Facility radius | `FACILITY_RADIUS_KM` in `config.py` (or the sidebar) | 2.0 km |
| Facility points | The `Points` column of `jamaica_facilities.csv` | see 5.1 |
| Add a facility | Add a row to `jamaica_facilities.csv` | |
| Customer descriptions | `DESCRIPTIONS` in `config.py` | 6 texts |
| Storm start time | `STORM_START` in `config.py` | 2026-11-20 18:00 |
| Default seed | `SEED` in `config.py` | 42 |

---

## 12. Tests

Run with `python -m pytest tests`. All 13 pass.

| Test | What it checks |
|---|---|
| `test_facilities_load` | 93 facilities load with no missing location or points |
| `test_parish_population` | All 14 parishes get a population |
| `test_reports_repeatable` | Same seed → exactly the same reports |
| `test_dbscan_beats_chance` | DBSCAN places more than 80% of reports correctly on default settings |
| `test_distance` | 0.01° latitude ≈ 1.11 km |
| `test_priority_counts_nearby_facility` | An incident at KPH picks up its 500 points |
| `test_priority_with_no_groups` | No groups → empty list, no crash |
| `test_parish_totals_cover_island` | Parish map has all 14 parishes and no customers go missing |
| `test_check_report_names_fields` | A bad report gets a message naming each wrong box |
| `test_entered_report_round_trip` | Saved reports load back and DBSCAN groups them |
| `test_community_home_limit` | Denham Town Part 1 cannot go over its 1,690 homes |
| `test_parish_home_limit` | Kingston cannot go over its 29,007 homes |
| `test_over_limit_report_not_saved` | A report over the limit is refused and nothing is written |

---

## 13. Limits, ethics and what a real utility would need

**Limits**
- **Simulated data:** the results show the software works on our simulated storms, not that it would work on a real grid.
- **Place only:** two separate faults close together are merged (see 9.5). Time is not used yet.
- **Settings matter:** a poor `eps` or `min_samples` merges incidents or misses small ones (see 9.4).
- **No cause:** the system cannot say *why* the power is out.
- **Approximate locations:** facility coordinates are approximate, so "within 2 km" is approximate too.
- **Straight-line distance:** the electricity network follows feeders and roads, not straight lines.
- **Parish centre labels:** parish names are placed at the average of each outline's corner points. Kingston and St Andrew are small, so their labels can overlap.

**Ethics and privacy**
- No personal data: reports have no names, phone numbers or account numbers.
- Every result is labelled a *possible* incident, so operators are not misled into thinking a cause is confirmed.
- The priority rule is written down and shown on screen, so decisions can be explained and challenged.
- A human operator always makes the final decision.

**What a real utility would need**
- Real outage-management system data (calls, smart-meter "last gasp" signals).
- **Network topology:** which feeder and transformer serves which street, so reports can be grouped by the equipment they share.
- Time-aware grouping and crew-location data.
- Testing with real operators, and approval of the priority points by the utility.

---

## 14. Troubleshooting

| Problem | Fix |
|---|---|
| Page shows an `ImportError` or old behaviour after code changes | Streamlit does not always reload files in `modules/`. Stop the app (Ctrl+C) and run `streamlit run app.py` again. |
| Main page says "No entered reports yet" | You picked *Entered* but nothing has been saved. Add reports on the Enter Reports page, or pick *Simulated*. |
| My entered report has no bubble on the map | It needs at least 3 reports (`min_samples`) within 1 km (`eps`). It still shows as a dot and still counts in its parish colour. |
| "would total …, but it only has … homes" | The customers entered for that community or parish would be more than its homes. Lower the number, or check for a typo. |
| `pip install -r requirements.txt` fails on Windows | `requirements.txt` is saved in UTF-16. Re-save it as UTF-8, or install the main libraries directly: `pip install streamlit pandas numpy scikit-learn plotly`. |
| Port 8501 is busy | `streamlit run app.py --server.port 8502` |

---

## 15. Glossary

| Term | Meaning |
|---|---|
| **Outage report** | One message that power is out at a place and time |
| **Incident** | One real fault that may cause many reports |
| **Possible incident** | A group of reports the system *thinks* is one incident |
| **Clustering** | Machine learning that groups similar items without being told the answers (unsupervised learning) |
| **DBSCAN** | A clustering method that groups closely packed points and leaves lonely points as noise |
| **eps** | DBSCAN's neighbour distance (here 1 km) |
| **min_samples** | Reports needed to start a group (here 3) |
| **Noise / −1** | A report DBSCAN did not put in any group ("On its own") |
| **Haversine** | Formula for the distance between two points on a sphere |
| **Baseline** | A simple, no-AI method used for comparison |
| **Answer key / ground truth** | `true_incident`: the simulator's record of which incident each report really came from |
| **ARI** | Adjusted Rand Index: 1 = groups match the answer key perfectly, 0 = random |
| **Seed** | A number that makes "random" data repeat exactly |
| **Choropleth** | A map where areas are coloured by a number |
| **GeoJSON** | A file format for map shapes |
| **Dwellings** | Homes; used as the most customers a community can have |

---

## 16. Sources and credits

- **Facilities sheet** (`jamaica_facilities.csv`): compiled by Group 19; public facility names with approximate locations.
- **Communities sheet** (`jamaica_communities.csv`): 2022 community population and dwellings, compiled by Group 19.
- **Parish boundaries:** geoBoundaries (gbOpen, JAM ADM1, simplified), from OpenStreetMap / Wambacher 2011, licence CC BY-SA 2.0. https://www.geoboundaries.org
- scikit-learn documentation: DBSCAN; Adjusted Rand Index. https://scikit-learn.org
- Ester, M., Kriegel, H.-P., Sander, J. and Xu, X. (1996). *A density-based algorithm for discovering clusters in large spatial databases with noise.* Proceedings of KDD-96.
- Streamlit documentation. https://docs.streamlit.io
- Plotly Python documentation (maps). https://plotly.com/python
