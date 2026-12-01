# ⚡ Outage Intelligence: Grouping Outage Reports into Possible Incidents

**Smart Caribbean Utilities · End-of-Year AI Project 2026 · Associate of Science in AI, Amber National AI Lab**
**Group 19** · Project C: AI Outage Intelligence

> **Research Prototype: Simulated Utility Data.**
> All outage reports are **simulated**. They are placed around real Jamaican public facilities (hospitals, police stations, fire stations, power plants, water works, airports, ports) using **approximate** public locations from `data/demo/jamaica_facilities.csv`. No real customers, names, addresses or meter data are used. Nothing here represents a real utility company.

---

> 📘 **Full documentation:** [`docs/DOCUMENTATION.md`](docs/DOCUMENTATION.md) explains the code, every data column, the AI, the priority rule and the results.

## 1. What this project does

During a storm, an operator may receive hundreds of separate outage reports. This prototype:

1. Creates simulated outage reports (time, location, zone, description, customers affected).
2. Plots them on a map.
3. Groups nearby reports into **possible incidents** using DBSCAN.
4. Shows incident counts and affected zones.
5. Produces a **priority list** using clear, written rules (not AI guesses).

**Intended user:** a control-room operator deciding which areas to send crews to first.

**What the AI does *not* do:** it does not know the *cause* of an outage. It only groups reports by place (and, later, time). Output is a *possible incident*, never a confirmed cause.

---

## 2. Quick start

### Requirements
- Python 3.10 or newer
- Git

### Install

```bash
# 1. Get the code
git clone https://github.com/<your-username-or-org>/outage-intelligence.git
cd outage-intelligence

# 2. Create and activate a virtual environment
python -m venv .venv

# Windows:
.venv\Scripts\activate
# Mac / Linux:
source .venv/bin/activate

# 3. Install libraries
pip install -r requirements.txt
```

### Run the app

```bash
streamlit run app.py
```

The app opens in your browser at `http://localhost:8501`.

The app works **offline**: all data is generated locally, with no internet or API keys needed.

---

## 3. Project structure

```
outage-intelligence/
├── app.py              # Streamlit screen only
├── config.py           # Settings: seed, fictional zones, descriptions
├── modules/
│   ├── places.py       # Loads the facilities and communities sheets
│   ├── data_gen.py     # Generates simulated outage reports around facilities
│   ├── clustering.py   # DBSCAN grouping + group-by-community baseline
│   ├── evaluation.py   # Compares groups with the answer key
│   ├── priority.py     # Ranks incidents: customers + nearby facility points
│   └── jamaica_map.py  # Parish map of Jamaica shaded by customers without power
├── data/
│   ├── raw/            # Generated or original data
│   └── demo/           # Small cleaned files used by the demo
├── models/             # Saved settings/models
├── tests/              # pytest checks: `python -m pytest tests`
├── docs/               # Research log, data notes, slides
├── requirements.txt
└── README.md
```

---

## 4. Data

| Item | Detail |
|---|---|
| Source | Synthetic reports from `modules/data_gen.py`, placed around the facilities in `data/demo/jamaica_facilities.csv` |
| Facilities sheet | 93 places across 14 parishes, each with a priority `Points` value (Major hospital 500, Specialist hospital 450, General hospital 400, Power plant 300, Water/Dam 250, Police HQ / Fire / Refinery 200, Airport / Seaport 150) and approximate lat/lon |
| Communities sheet | `data/demo/jamaica_communities.csv`: 772 communities with 2022 population; parish totals decide how likely a parish is to get reports |
| Size | Roughly 50–150 reports (adjustable in the app sidebar) |
| Columns | `time`, `lat`, `lon`, `parish`, `community`, `description`, `customers_affected`, `true_incident` |
| Ground truth | `true_incident` records which simulated incident each report belongs to (`0` = isolated report). Used **only** for evaluation. |
| Reproducibility | A fixed random seed (`SEED` in `config.py`) gives the same data every run |
| Licence / privacy | Fully synthetic; no personal data |

Every assumption behind the simulation is documented in [`docs/data_notes.md`](docs/data_notes.md).

---

## 5. How the AI works

- **Method:** DBSCAN, a clustering method that groups points that are close together and leaves isolated points alone. Two settings matter: the distance (`eps`, about 1 km) and the minimum reports in a group (`min_samples`).
- **Baseline (no AI):** group reports by community only.
- **Priority list:** one written rule in `modules/priority.py`: **score = customers affected + points of every facility within 2 km of the incident centre** (radius adjustable in the app). Points come straight from the facilities sheet.

---

## 6. Evaluation

We measure how well the clusters match the incidents we created: the percentage of reports placed in the correct incident.

| Method | Reports placed correctly |
|---|---|
| Baseline (group by community) | 94.7% (ARI 0.754) |
| DBSCAN | 100.0% (ARI 1.000) |

Settings used: `eps = 1.0 km`, `min_samples = 3`. Test data: 76 reports, 8 incidents + 15 one-off reports, seed 42.

Over 20 simulated storms (seeds 1–20): baseline 90.0% (ARI 0.699), DBSCAN 94.7% (ARI 0.935). See [docs/DOCUMENTATION.md §9](docs/DOCUMENTATION.md#9-evaluation-and-results).

Failures and why: when two simulated incidents land around the same town (e.g. seed 9: Lucea twice, Spanish Town twice), DBSCAN merges them, because it groups by place only. Adding time to the grouping is the next improvement.

---

## 7. Limits

- Data is **simulated**. Results show the software works, not that it would work on a real grid.
- Clustering depends on the `eps` and `min_samples` settings; poor settings can merge separate incidents or miss small ones.
- The model groups by location only; it cannot identify the physical cause of an outage.
- A real utility would also need real outage-management data, network topology (which feeder serves which street), and operator validation.

---

## 8. Team

| Member | Role | Main contributions |
|---|---|---|
| _Name_ | Team lead | |
| _Name_ | Data and model developer | |
| _Name_ | Interface developer | |
| _Name_ | Tester and presenter | |

Trainer / reviewer: Mr. Solomon Jones

---

## 9. Key dates

| Date | Milestone |
|---|---|
| Fri 27 Nov | Working AI core |
| Fri 4 Dec | Feature-complete |
| Tue 8 Dec | Internal board review |
| Fri 11 Dec | Feature freeze |
| Mon 14 Dec | Symposium, UTech Papine |

---

## 10. Sources

_List every source: title, organisation/author, date, link._

- Parish boundaries: geoBoundaries (gbOpen JAM ADM1, simplified), source OpenStreetMap / Wambacher 2011, licence CC BY-SA 2.0, https://www.geoboundaries.org, saved as `data/demo/jamaica_parishes.geojson`
- scikit-learn documentation: DBSCAN
- Streamlit documentation
- Plotly documentation
