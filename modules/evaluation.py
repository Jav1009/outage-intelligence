import pandas as pd
from sklearn.metrics import adjusted_rand_score

ISOLATED = 0
NOT_GROUPED = -1


# This function works out the percent of reports placed correctly.
# Each found group is matched to the real incident most of its reports came from.
def percent_correct(true_incidents, found_groups):
    pairs = pd.DataFrame({"truth": list(true_incidents), "found": list(found_groups)})
    correct = sum(_correct_in_group(group, found) for found, group in pairs.groupby("found"))
    return 100.0 * correct / len(pairs)


# This function counts the correct reports inside one found group.
# A report left on its own is correct only if it really was a one-off.
def _correct_in_group(group, found):
    if found == NOT_GROUPED:
        return int((group["truth"] == ISOLATED).sum())
    return int(group["truth"].value_counts().iloc[0])


# This function scores how closely the found groups match the real ones (1.0 = perfect).
def agreement_score(true_incidents, found_groups):
    return adjusted_rand_score(list(true_incidents), list(found_groups))


# This function compares the baseline and DBSCAN on the same reports.
# It returns a small table for the app and the README.
def compare_methods(true_incidents, baseline_groups, dbscan_groups):
    rows = [
        _method_row("Baseline (group by community)", true_incidents, baseline_groups),
        _method_row("DBSCAN", true_incidents, dbscan_groups),
    ]
    return pd.DataFrame(rows)


# This function builds one row of the comparison table.
def _method_row(name, true_incidents, groups):
    return {
        "Method": name,
        "Reports placed correctly (%)": round(percent_correct(true_incidents, groups), 1),
        "Agreement score (ARI)": round(agreement_score(true_incidents, groups), 3),
    }
