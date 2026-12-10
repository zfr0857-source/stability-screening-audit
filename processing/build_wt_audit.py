"""Build per-domain wild-type replicate summaries from MegaScale dataset2."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", default=str(ROOT / "raw"))
    parser.add_argument("--out", default=str(ROOT / "data" / "wt_replicates.csv"))
    args = parser.parse_args()

    raw = Path(args.raw)
    frames = [
        pd.read_parquet(raw / "megascale/dataset2" / f"train{i}.parquet",
                        columns=["WT_name", "mut_type", "deltaG", "deltaG_95CI"])
        for i in (0, 1)
    ]
    data = pd.concat(frames, ignore_index=True)
    data["mut_type"] = data["mut_type"].astype(str)

    wt = data[data["mut_type"] == "wt"]
    summary = wt.groupby("WT_name").agg(
        wt=("deltaG", "mean"),
        half_mean=("deltaG_95CI", lambda x: (x / 2).mean()),
        half_rms=("deltaG_95CI", lambda x: np.sqrt(np.mean((x / 2) ** 2))),
        half_max=("deltaG_95CI", lambda x: (x / 2).max()),
        sd=("deltaG", "std"),
        n=("deltaG", "size"),
    ).reset_index()
    domains = pd.read_csv(raw / "stage23/manifest.csv")["protein_id"].unique()
    summary = summary[summary["WT_name"].isin(domains)].reset_index(drop=True)
    summary.to_csv(args.out, index=False)
    print(f"wrote {args.out} ({len(summary)} domains)")


if __name__ == "__main__":
    main()
