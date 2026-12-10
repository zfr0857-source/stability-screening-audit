"""Assemble the frozen 50-domain prediction, label and threshold tables."""
import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", default=str(ROOT / "raw"))
    parser.add_argument("--out", default=str(ROOT / "data"))
    args = parser.parse_args()

    raw = Path(args.raw) / "stage9"
    out = Path(args.out)

    predictions = pd.read_csv(raw / "predictions.csv")[[
        "sample_id", "protein_id", "mutation", "pool", "domain_group",
        "p_seed0", "p_seed1", "p_seed2", "p_mean",
    ]]
    labels = pd.read_csv(raw / "labels.csv")[[
        "sample_id", "ddG", "label", "wt_mean", "n_rep", "status",
    ]]
    thresholds = pd.read_csv(raw / "thresholds.csv")[[
        "protein_id", "domain_group", "method", "threshold",
        "pred_pos_rate_all", "q_used",
    ]]
    predictions.to_csv(out / "stage9_predictions.csv", index=False)
    labels.to_csv(out / "stage9_labels.csv", index=False)
    thresholds.to_csv(out / "stage9_thresholds.csv", index=False)
    print(f"wrote stage9 tables to {out}")


if __name__ == "__main__":
    main()
