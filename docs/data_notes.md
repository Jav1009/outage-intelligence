# Data notes: every simulation assumption

All data in this project is **fictional**. It shows the software works; it cannot show the model would work on real outage reports. Nothing here belongs to a real utility.

## Where each thing comes from

| Item | Source / assumption |
|---|---|
| Zones (6) | Made up. Centres are placed in the Kingston area only so the map looks familiar. They are not JPS zones. |
| Hospitals (2) | Made up: "North General Hospital (fictional)" and "South Community Hospital (fictional)", placed 0.3 to 0.5 km from a zone centre. |
| Incidents (7) | `INCIDENT_PLAN` in `config.py`: 4 to 11 reports each. Two hard cases: two incidents about 1.2 km apart in Zone North, and two about 0.9 km apart across the East/Central border. |
| Report spread | Reports of one incident are spread about 250 m around its centre. Each storm nudges incident centres by about 150 m so storms differ. |
| Report times | An incident's reports arrive within 25 minutes of each other; incidents start within the first 3 hours of the storm (storm start 2026-11-20 18:00). |
| Isolated reports (12) | Spread about 3 km around a random zone centre, 1 to 4 customers each. |
| Customers per report | 3 to 49 for incident reports (an assumption, not measured). |
| Wording | Six fixed phrases. Hazard wording ("sparks", "line down") is given to about 30% of incidents (60% of their reports) and 15% of isolated reports, using a separate random generator so locations and scores do not change. |
| Seeds | Storm 1 = 42, Storm 2 = 7, tuning storms 201 to 210, test storms 301 to 310. |
| Parish outlines | `data/demo/jamaica_parishes.geojson`: geoBoundaries ADM1, simplified. Credit geoBoundaries and check the licence before publishing. |
| Entered reports | Typed in on page 4; saved in `data/entered/entered_reports.csv`; customers per report limited to 1 to 500 (an assumption); latitude 17.6 to 18.6 and longitude -78.5 to -76.1. They have no answer key and are never used for accuracy. |

## Messy storms and wording (added 5 Dec)

Messy storms start from a clean storm, then (own random generator, seed + 9000): 0.3 km extra location error on each report; 2 incidents stretched along a random line 1.2 km long; each incident has a 30% chance of keeping only 45 to 65% of its reports; 12% of reports are duplicated a few minutes later; 25% of reports arrive 30 to 150 minutes late; 12 extra isolated reports spread about 4 km. Every number is an assumption, not measured. Time is not used by the grouping, so late reports only change report order.

Wording (`modules/wording.py`): 40 invented training phrases (seeds 401 to 410) and 21 different held-out test phrases (all other messy seeds). Hazard wording goes in about 30% of incidents (60% of their reports) and 15% of isolated reports. One test phrase, "No sparks, no fire, just no power", is deliberately a false alarm for the keyword rule. All phrases were written by the same author, which makes the hazard test easier than a real one.

## Priority rules

Critical: a fictional hospital within 1 km of the incident centre (the average position of its reports), or 300+ customers. High: 100 to 299. Routine: under 100. "Customers affected" adds up the customers named in each report, so it may double count.

## Known weaknesses of the simulation

- Incidents are tight, round clusters, which suits DBSCAN. Real outages follow power lines and can be long and thin.
- Real reports are late, duplicated, wrongly located or missing. We do not simulate that.
- The first settings were tuned on one easy storm. We re-tuned on 10 storms and tested once on 10 new ones.
