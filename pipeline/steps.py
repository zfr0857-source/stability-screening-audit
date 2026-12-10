import numpy as np
import pandas as pd
from sklearn.metrics import matthews_corrcoef, roc_auc_score

from . import loaders

TOP_N = loaders.TOP_N
LABEL_COLUMNS = loaders.LABEL_COLUMNS


def screen(df, label_col, pool=None, top_n=TOP_N, drop_missing=True):
    rows = []
    for protein_id, group in df.groupby("protein_id", sort=True):
        if pool is not None:
            group = group[group["pool"] == pool]
        if drop_missing:
            group = group[group[label_col].notna()]
        if len(group) < top_n:
            continue
        ranked = group.sort_values(["p_mean", "sample_id"], ascending=[False, True])
        top = ranked.head(top_n)
        positives = int(group[label_col].sum())
        rows.append({
            "protein_id": protein_id,
            "hits": int(top[label_col].sum()),
            "expected": top_n * positives / len(group),
        })
    return pd.DataFrame(rows, columns=["protein_id", "hits", "expected"])


def summarize(frame):
    diff = frame["hits"] - frame["expected"]
    return {
        "domains": int(len(frame)),
        "mean_hit": float(frame["hits"].mean()),
        "mean_random": float(frame["expected"].mean()),
        "delta": float(diff.mean()),
    }


def bootstrap_ci(values):
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(loaders.BOOTSTRAP_SEED)
    draws = np.array([
        rng.choice(values, len(values)).mean()
        for _ in range(loaders.BOOTSTRAP_DRAWS)
    ])
    return float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))


def membership(labels, counts):
    full = labels[labels["in_dataset3_full"]]
    single = labels[labels["in_dataset3_single"]]
    g0 = labels[labels["G0"]]
    g0_verified = labels[labels["G0"] & labels["in_dataset3_full"]]
    return {
        "dataset3_full": counts["dataset3_full"],
        "dataset3_single": counts["dataset3_single"],
        "candidates": int(len(labels)),
        "in_full_dataset3": int(len(full)),
        "in_single_dataset3": int(len(single)),
        "in_standard_test": int((labels["split_class"] == "standard_test").sum()),
        "domains_total": int(labels["protein_id"].nunique()),
        "domains_in_full_dataset3": int(full["protein_id"].nunique()),
        "domains_in_single_dataset3": int(single["protein_id"].nunique()),
        "g0_like_domains": int(g0["protein_id"].nunique()),
        "g0_verified_domains": int(g0_verified["protein_id"].nunique()),
        "g0_unverified_domains": sorted(loaders.UNVERIFIED_G0),
        "g1_domains": sorted(loaders.G1_DOMAINS),
    }


def label_contracts(labels):
    return {
        name: summarize(screen(labels, column))
        for column, name in LABEL_COLUMNS.items()
    }


def historical_pools(stage9):
    g0_pool = stage9[~stage9["protein_id"].isin(loaders.G1_DOMAINS_50)]
    return {
        "combined_300": summarize(screen(stage9, "label")),
        "evaluation_only": summarize(screen(stage9, "label", pool="eval")),
        "combined_300_g0": summarize(screen(g0_pool, "label")),
        "evaluation_only_g0": summarize(screen(g0_pool, "label", pool="eval")),
    }


def _mcc_by_domain(data, thresholds, method):
    cutoffs = thresholds.loc[thresholds["method"] == method].set_index(
        "protein_id"
    )["threshold"]
    scores = {}
    for protein_id, group in data.groupby("protein_id", sort=True):
        group = group[group["pool"] == "eval"]
        if group.empty:
            continue
        truth = group["label"].astype(int).to_numpy()
        if len(np.unique(truth)) < 2:
            continue
        cutoff = float(cutoffs.get(protein_id, 0.5))
        predicted = (group["p_mean"].to_numpy() >= cutoff).astype(int)
        scores[protein_id] = matthews_corrcoef(truth, predicted)
    return pd.Series(scores, dtype=float)


def decision_metrics(stage9, thresholds, membership_table):
    in_dataset3 = membership_table.loc[
        (membership_table["stage"] == "Stage9_15000")
        & membership_table["in_dataset3_full"],
        "sample_id",
    ]
    pools = {
        "all_50": stage9,
        "g0_46": stage9[~stage9["protein_id"].isin(loaders.G1_DOMAINS_50)],
        "dataset3_46": stage9[stage9["sample_id"].isin(in_dataset3)],
    }
    result = {}
    for name, pool in pools.items():
        t0 = _mcc_by_domain(pool, thresholds, "T0_source")
        t3 = _mcc_by_domain(pool, thresholds, "T3_rate_prior_groupK10")
        delta = (t3 - t0).dropna()
        low, high = bootstrap_ci(delta.to_numpy())
        result[name] = {
            "domains": int(len(delta)),
            "mcc_T0": float(t0.mean()),
            "mcc_T3": float(t3.mean()),
            "delta": float(delta.mean()),
            "ci_low": low,
            "ci_high": high,
            "positive_domains": int((delta > 0).sum()),
        }
    return result


def conservative_bound(labels, wt_replicates):
    wt = wt_replicates.set_index("WT_name")
    data = labels.copy()
    data["u3_half_width"] = (
        data["mut_ci"] / 2
        + data["protein_id"].map(wt["half_max"])
        + data["protein_id"].map(wt["sd"]).fillna(0.0)
    )
    data["positive"] = ((data["ddG"] - data["u3_half_width"]) > 0).astype(int)
    data["negative"] = ((data["ddG"] + data["u3_half_width"]) < 0).astype(int)
    data["unknown"] = 1 - ((data["positive"] == 1) | (data["negative"] == 1)).astype(int)

    rows = []
    for protein_id, group in data.groupby("protein_id", sort=True):
        ranked = group.sort_values(["p_mean", "sample_id"], ascending=[False, True])
        top = ranked.head(TOP_N)
        positives = int(group["positive"].sum())
        unknown_all = int(group["unknown"].sum())
        unknown_top = int(top["unknown"].sum())
        hits = int(top["positive"].sum())
        rows.append({
            "protein_id": protein_id,
            "hits": hits,
            "expected": TOP_N * positives / len(group),
            "unknown": unknown_top,
            "max_hits": hits + unknown_top,
            "expected_high": TOP_N * (positives + unknown_all) / len(group),
        })
    frame = pd.DataFrame(rows)
    delta = (frame["hits"] - frame["expected"]).to_numpy()
    low, high = bootstrap_ci(delta)
    return {
        "domains": int(len(frame)),
        "mean_hit": float(frame["hits"].mean()),
        "mean_random": float(frame["expected"].mean()),
        "delta": float(delta.mean()),
        "ci_low": low,
        "ci_high": high,
        "mean_max_hits": float(frame["max_hits"].mean()),
        "mean_random_high": float(frame["expected_high"].mean()),
        "max_delta": float((frame["max_hits"] - frame["expected_high"]).mean()),
        "unknown_hits": int(frame["unknown"].sum()),
    }


def effect_strata(labels):
    g0_domains = set(labels.loc[labels["G0"], "protein_id"]) - loaders.UNVERIFIED_G0
    pools = {
        "hist_30": labels,
        "g0_26": labels[labels["protein_id"].isin(g0_domains)],
        "dataset3_26": labels[labels["in_dataset3_full"]],
    }
    strata = {"weak": (0.0, 0.5), "strong": (1.5, np.inf)}
    result = {}
    for pool_name, frame in pools.items():
        for stratum, (low, high) in strata.items():
            subset = frame[
                (frame["ddG"].abs() >= low) & (frame["ddG"].abs() < high)
            ]
            result[f"{pool_name}_{stratum}"] = {
                "n": int(len(subset)),
                "auc": float(roc_auc_score(
                    (subset["ddG"] > 0).astype(int), subset["p_mean"]
                )),
                "mean_abs_ddg": float(subset["ddG"].abs().mean()),
            }
    return result


def failure_domains(failures):
    return sorted(failures["protein_id"].tolist())
