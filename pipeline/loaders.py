import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

G1_DOMAINS = {"2K52.pdb", "2M7O.pdb", "1SF0.pdb"}
G1_DOMAINS_50 = {"2KRS.pdb", "2PTL.pdb", "5LWC.pdb", "r14_263_TrROS_Hall.pdb"}
UNVERIFIED_G0 = {"2PFU.pdb"}

TOP_N = 10
BOOTSTRAP_DRAWS = 10000
BOOTSTRAP_SEED = 20261130

LABEL_COLUMNS = {
    "label_L0": "L0",
    "label_L1": "ddG_ML_direction",
    "label_L3": "U0",
    "label_L3_worst": "U2",
    "label_L4": "G0_only",
    "label_L5": "Stabilizing_mut",
}


def verify_inputs():
    manifest = DATA / "MANIFEST.sha256"
    if not manifest.exists():
        raise SystemExit("missing data/MANIFEST.sha256")
    for line in manifest.read_text().splitlines():
        if not line.strip():
            continue
        digest, name = line.split("  ", 1)
        path = DATA / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit(f"input checksum mismatch: {name}")


def load_labels():
    return pd.read_csv(DATA / "labels_9000.csv")


def load_wt_replicates():
    return pd.read_csv(DATA / "wt_replicates.csv")


def load_dataset_counts():
    return json.loads((DATA / "dataset_counts.json").read_text())


def load_interval_audit():
    return pd.read_csv(DATA / "interval_field_audit.csv").iloc[0].to_dict()


def load_stage9():
    predictions = pd.read_csv(DATA / "stage9_predictions.csv")
    labels = pd.read_csv(DATA / "stage9_labels.csv")[["sample_id", "ddG", "label"]]
    data = predictions.merge(labels, on="sample_id")
    return data[data["ddG"].abs() >= 1e-4].copy()


def load_thresholds():
    return pd.read_csv(DATA / "stage9_thresholds.csv")


def load_membership():
    return pd.read_csv(DATA / "membership_audit.csv")


def load_failures():
    return pd.read_csv(DATA / "g0_failures.csv")


def load_figure_values():
    return pd.read_csv(DATA / "figure7_values.csv")
