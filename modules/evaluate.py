# modules/evaluate.py
PRED = "predicted_incident_id"
TRUE = "true_incident_id"

COVERAGE = 0.5   # a group must hold at least half of the incident's reports
PURITY = 0.7     # and at least 70% of the group must belong to that incident


def cluster_accuracy(df, pred_col=PRED, true_col=TRUE):
    """Share of reports placed in the right incident (0 = isolated)."""
    correct = 0
    for pred_id, group in df.groupby(pred_col):
        if pred_id == 0:
            correct += (group[true_col] == 0).sum()
        else:
            majority = group[true_col].mode().iloc[0]
            correct += (group[true_col] == majority).sum()
    return correct / len(df)


def incident_outcomes(df, pred_col=PRED, true_col=TRUE):
    """For each real incident: found, merged, split or missed."""
    outcomes = {}
    for t, g in df[df[true_col] != 0].groupby(true_col):
        n = len(g)
        grouped = g[g[pred_col] != 0]
        if grouped.empty:
            outcomes[t] = "missed"
            continue
        main = grouped[pred_col].mode().iloc[0]        # the group holding most of its reports
        coverage = (g[pred_col] == main).sum() / n
        cluster = df[df[pred_col] == main]
        purity = (cluster[true_col] == t).sum() / len(cluster)
        if coverage >= COVERAGE and purity >= PURITY:
            outcomes[t] = "found"
        elif coverage >= COVERAGE:
            outcomes[t] = "merged"      # its group swallowed another incident
        elif len(grouped) / n >= COVERAGE:
            outcomes[t] = "split"       # spread over several groups
        else:
            outcomes[t] = "missed"      # mostly left as isolated
    return outcomes


def incident_summary(df, pred_col=PRED, true_col=TRUE):
    """Counts of found / merged / split / missed."""
    result = {"found": 0, "merged": 0, "split": 0, "missed": 0}
    for outcome in incident_outcomes(df, pred_col, true_col).values():
        result[outcome] += 1
    return result


def score_storms(seeds, eps_km, min_samples, messy=False):
    """Score DBSCAN and both baselines on several storms. One row per storm and method."""
    import pandas as pd
    from modules.simulate import generate_storm
    from modules.cluster import cluster_reports, baseline_by_zone, baseline_distance_rule

    rows = []
    for seed in seeds:
        storm = generate_storm(seed, messy)
        methods = {
            "DBSCAN (locked settings)": cluster_reports(storm, eps_km, min_samples),
            "Distance rule (no minimum)": baseline_distance_rule(storm, eps_km),
            "Zone baseline": baseline_by_zone(storm),
        }
        for name, out in methods.items():
            rows.append({"seed": seed, "method": name, "reports": len(storm),
                         "accuracy": cluster_accuracy(out), **incident_summary(out)})
    return pd.DataFrame(rows)


def summarise_storms(res):
    """Mean, worst and best accuracy plus found/merged/split/missed totals per method."""
    return res.groupby("method").agg(
        mean_accuracy=("accuracy", "mean"),
        worst_accuracy=("accuracy", "min"),
        best_accuracy=("accuracy", "max"),
        incidents_found_per_storm=("found", "mean"),
        total_merged=("merged", "sum"),
        total_split=("split", "sum"),
        total_missed=("missed", "sum"),
    ).round(3)


def eps_sweep(seeds, eps_values, min_samples, messy=False):
    """Mean accuracy of DBSCAN on several storms for each distance setting."""
    import pandas as pd
    from modules.simulate import generate_storm
    from modules.cluster import cluster_reports

    storms = [generate_storm(s, messy) for s in seeds]
    rows = []
    for eps in eps_values:
        accs = [cluster_accuracy(cluster_reports(s, eps, min_samples)) for s in storms]
        rows.append({"eps_km": eps, "mean_accuracy": sum(accs) / len(accs), "worst_accuracy": min(accs)})
    return pd.DataFrame(rows)


def score_messy_storms(seeds, eps, min_samples, messy_eps, messy_min_samples):
    """Summary on messy storms: DBSCAN with the locked clean settings and with the settings
    chosen on messy tuning storms, each next to a distance rule at the same distance,
    plus the zone baseline."""
    import pandas as pd

    locked = score_storms(seeds, eps, min_samples, messy=True)
    tuned = score_storms(seeds, messy_eps, messy_min_samples, messy=True)
    tuned = tuned[~tuned["method"].str.startswith("Zone")].copy()
    tuned["method"] = tuned["method"].map({
        "DBSCAN (locked settings)": f"DBSCAN (messy-tuned {messy_eps} km / {messy_min_samples})",
        "Distance rule (no minimum)": f"Distance rule ({messy_eps} km, no minimum)"})
    locked["method"] = locked["method"].replace(
        {"Distance rule (no minimum)": f"Distance rule ({eps} km, no minimum)"})
    return summarise_storms(pd.concat([locked, tuned], ignore_index=True))
