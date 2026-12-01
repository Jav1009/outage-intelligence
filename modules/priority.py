# modules/priority.py
import pandas as pd
from config import ZONES, CRITICAL_CUSTOMERS, HIGH_CUSTOMERS

LEVEL_ORDER = {"Critical": 0, "High": 1, "Routine": 2}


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


def build_priority_list(df, pred_col="predicted_incident_id"):
    """One row per possible incident, ranked most urgent first.

    Tie-break: more customers first, then more reports.
    """
    rows = []
    for inc_id, g in df[df[pred_col] != 0].groupby(pred_col):
        zones = sorted(g["service_zone"].unique())
        customers = int(g["customers_affected"].sum())
        has_hospital = any(ZONES[z]["hospital"] for z in zones)
        level, reason = priority_level(customers, has_hospital)
        rows.append({
            "incident": inc_id,
            "priority": level,
            "reason": reason,
            "customers_affected": customers,
            "reports": len(g),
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