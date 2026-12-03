# modules/priority.py
import pandas as pd
from config import (ZONES, CRITICAL_CUSTOMERS, HIGH_CUSTOMERS,
                    HAZARD_WORDS, HAZARD_MIN_REPORTS)

LEVEL_ORDER = {"Critical": 0, "High": 1, "Routine": 2}
RAISE = {"Routine": "High", "High": "Critical", "Critical": "Critical"}


def priority_level(customers, has_hospital):
    """Return (level, reason) using the written rules.

    Critical: a fictional hospital is in the zone, OR 300+ customers.
    High:     100 to 299 customers.
    Routine:  under 100 customers.
    """
    if has_hospital:
        return "Critical", "Fictional hospital in zone"
    if customers >= CRITICAL_CUSTOMERS:
        return "Critical", f"{customers} customers affected (300+)"
    if customers >= HIGH_CUSTOMERS:
        return "High", f"{customers} customers affected (100 to 299)"
    return "Routine", f"{customers} customers affected (under 100)"


def count_hazard_reports(g):
    """How many reports in this incident mention a hazard word."""
    text = g["description"].str.lower()
    hit = pd.Series(False, index=g.index)
    for word in HAZARD_WORDS:
        hit |= text.str.contains(word, regex=False)
    return int(hit.sum())


def build_priority_list(df, pred_col="predicted_incident_id",
                        use_keywords=False, min_hazard=HAZARD_MIN_REPORTS):
    """One row per possible incident, ranked most urgent first.

    Tie-break: more customers first, then more reports.
    Optional: raise an incident one level if enough reports mention a hazard word.
    """
    rows = []
    for inc_id, g in df[df[pred_col] != 0].groupby(pred_col):
        zones = sorted(g["service_zone"].unique())
        customers = int(g["customers_affected"].sum())
        has_hospital = any(ZONES[z]["hospital"] for z in zones)
        level, reason = priority_level(customers, has_hospital)

        row_extra = {}
        if use_keywords:
            hazards = count_hazard_reports(g)
            row_extra["hazard_reports"] = hazards
            if hazards >= min_hazard and level != "Critical":
                level = RAISE[level]
                reason += f"; raised one level ({hazards} hazard reports)"

        rows.append({
            "incident": inc_id,
            "priority": level,
            "reason": reason,
            "customers_affected": customers,
            "reports": len(g),
            **row_extra,
            "zones": ", ".join(zones),
            "first_report": g["time"].min(),
        })

    if not rows:
        return pd.DataFrame(columns=["rank", "incident", "priority", "reason",
                                     "customers_affected", "reports", "zones",
                                     "first_report"])

    out = pd.DataFrame(rows)
    out["_order"] = out["priority"].map(LEVEL_ORDER)
    out = out.sort_values(["_order", "customers_affected", "reports"],
                          ascending=[True, False, False]).drop(columns="_order")
    out.insert(0, "rank", range(1, len(out) + 1))
    return out.reset_index(drop=True)