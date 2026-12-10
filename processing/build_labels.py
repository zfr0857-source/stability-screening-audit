"""Build the 9,000-candidate label table from dataset2 and frozen predictions."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

COLUMNS = [
    "sample_id", "protein_id", "mutation", "p_mean", "ddG", "ddG_ML",
    "mut_ci", "wt_ci", "wt_n", "ci_half", "ci_old", "hq_half",
    "hq_full_old", "G0", "in_dataset3_single", "in_dataset3_full",
    "split_class", "label_L0", "label_L1", "label_L3", "label_L3_worst",
    "label_L4", "label_L5", "sign_ml_agree",
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", default=str(ROOT / "raw"))
    parser.add_argument("--membership",
                        default=str(ROOT / "data" / "membership_audit.csv"))
    parser.add_argument("--out", default=str(ROOT / "data" / "labels_9000.csv"))
    args = parser.parse_args()
    raw = Path(args.raw)

    frames = [
        pd.read_parquet(
            raw / "megascale/dataset2" / f"train{i}.parquet",
            columns=["WT_name", "mut_type", "deltaG", "deltaG_95CI",
                     "ddG_ML", "Stabilizing_mut"],
        )
        for i in (0, 1)
    ]
    data = pd.concat(frames, ignore_index=True)
    data["mut_type"] = data["mut_type"].astype(str)
    data["ddG_MLn"] = pd.to_numeric(data["ddG_ML"], errors="coerce")
    data["stable"] = (
        data["Stabilizing_mut"].astype(str).str.lower()
        .map({"true": True, "false": False})
    )

    wt = data[data["mut_type"] == "wt"]
    wt_mean = wt.groupby("WT_name")["deltaG"].mean()
    wt_ci = wt.groupby("WT_name")["deltaG_95CI"].mean()
    wt_n = wt.groupby("WT_name").size()

    mutations = data[data["mut_type"] != "wt"].groupby(
        ["WT_name", "mut_type"]
    ).agg(
        mut_deltaG=("deltaG", "mean"),
        mut_ci=("deltaG_95CI", "max"),
        ddG_ML=("ddG_MLn", "mean"),
        stable=("stable", "max"),
    ).reset_index()

    predictions = pd.read_csv(raw / "stage23/predictions.csv")[
        ["sample_id", "protein_id", "mutation", "p_mean"]
    ]
    merged = predictions.merge(
        mutations, left_on=["protein_id", "mutation"],
        right_on=["WT_name", "mut_type"], how="left",
    )

    membership = pd.read_csv(args.membership)
    membership = membership[membership["stage"] == "Stage23_9000"][[
        "sample_id", "in_dataset3_single", "in_dataset3_full", "split_class",
    ]]
    merged = merged.merge(membership, on="sample_id", how="left")

    merged["wt_deltaG"] = merged["protein_id"].map(wt_mean)
    merged["wt_ci"] = merged["protein_id"].map(wt_ci)
    merged["wt_n"] = merged["protein_id"].map(wt_n)
    merged["ddG"] = merged["mut_deltaG"] - merged["wt_deltaG"]
    merged["label_L0"] = (merged["ddG"] > 0).astype(int)
    merged["label_L1"] = (merged["ddG_ML"] > 0).astype(float)
    merged["hq_half"] = (
        ((merged["mut_ci"] / 2) <= 0.5) & ((merged["wt_ci"] / 2) <= 0.5)
    )
    merged["hq_full_old"] = (
        (merged["mut_ci"] <= 0.5) & (merged["wt_ci"] <= 0.5)
    )
    merged["ci_half"] = np.sqrt(
        (merged["mut_ci"] / 2) ** 2 + (merged["wt_ci"] / 2) ** 2 / merged["wt_n"]
    )
    merged["ci_old"] = 1.96 * np.sqrt(
        merged["mut_ci"] ** 2 + merged["wt_ci"] ** 2 / merged["wt_n"]
    )
    merged["label_L3"] = ((merged["ddG"] - merged["ci_half"]) > 0).astype(int)
    merged["label_L3_worst"] = (
        (merged["ddG"] - (merged["mut_ci"] / 2 + merged["wt_ci"] / 2)) > 0
    ).astype(int)
    merged["G0"] = merged["wt_deltaG"] < 4.75
    merged["label_L4"] = np.where(
        merged["G0"], (merged["ddG"] > 0).astype(int), np.nan
    )
    merged["label_L5"] = merged["stable"].eq(True).astype(int)
    merged["sign_ml_agree"] = (
        np.sign(merged["ddG"]) == np.sign(merged["ddG_ML"])
    ).astype(int)

    merged[COLUMNS].to_csv(args.out, index=False)
    print(f"wrote {args.out} ({len(merged)} candidates)")


if __name__ == "__main__":
    main()
