"""Match 30-domain and 50-domain candidates to MegaScale Dataset 3."""
import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def split_class(splits):
    if "test" in splits:
        return "standard_test"
    if "val" in splits:
        return "standard_val"
    if "train" in splits:
        return "standard_train"
    if "train_s669" in splits:
        return "train_s669"
    if any(name.startswith("cv_test") for name in splits):
        return "cv_test"
    if any(name.startswith("cv_val") for name in splits):
        return "cv_val_only"
    if any(name.startswith("cv_train") for name in splits):
        return "cv_train"
    return "absent"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", default=str(ROOT / "raw"))
    parser.add_argument("--out", default=str(ROOT / "data" / "membership_audit.csv"))
    args = parser.parse_args()
    raw = Path(args.raw)

    full = pd.read_parquet(
        raw / "megascale/dataset3_full.parquet", columns=["WT_name", "mut_type"]
    )
    full["mut_type"] = full["mut_type"].astype(str)
    full_keys = set(zip(full["WT_name"].astype(str), full["mut_type"]))

    single_dir = raw / "megascale/dataset3_single"
    files = [
        single_dir / "train-00000-of-00003.parquet",
        single_dir / "train-00001-of-00003.parquet",
        single_dir / "train-00002-of-00003.parquet",
        single_dir / "val-00000-of-00001.parquet",
        single_dir / "test.parquet",
    ]
    frames = []
    for path in files:
        part = pd.read_parquet(path, columns=["WT_name", "mut_type", "split_name"])
        part["WT_name"] = part["WT_name"].astype(str)
        part["mut_type"] = part["mut_type"].astype(str)
        frames.append(part)
    single = pd.concat(frames, ignore_index=True)
    single["key"] = single["WT_name"] + "|" + single["mut_type"]
    single_keys = set(zip(single["WT_name"], single["mut_type"]))
    split_map = single.groupby("key")["split_name"].apply(set).to_dict()

    dataset2 = pd.concat([
        pd.read_parquet(raw / "megascale/dataset2" / f"train{i}.parquet",
                        columns=["WT_name", "mut_type", "deltaG"])
        for i in (0, 1)
    ], ignore_index=True)
    dataset2["mut_type"] = dataset2["mut_type"].astype(str)
    wt = dataset2[dataset2["mut_type"] == "wt"].groupby("WT_name")["deltaG"].mean()

    manifests = {
        "Stage23_9000": pd.read_csv(raw / "stage23/manifest.csv"),
        "Stage9_15000": pd.read_csv(raw / "stage9/manifest.csv"),
    }
    rows = []
    for stage, manifest in manifests.items():
        for protein_id, mutation, sample_id in manifest[
            ["protein_id", "mutation", "sample_id"]
        ].itertuples(index=False):
            key = f"{protein_id}|{mutation}"
            rows.append({
                "stage": stage,
                "sample_id": sample_id,
                "protein_id": protein_id,
                "mutation": mutation,
                "key": key,
                "in_dataset3_single": (protein_id, mutation) in single_keys,
                "in_dataset3_full": (protein_id, mutation) in full_keys,
                "split_class": split_class(split_map.get(key, set())),
            })
    table = pd.DataFrame(rows)
    table["wt_deltaG"] = table["protein_id"].map(wt)
    table["inferred_G0"] = table["wt_deltaG"] < 4.75
    table.to_csv(args.out, index=False)
    print(f"wrote {args.out} ({len(table)} candidates)")


if __name__ == "__main__":
    main()
