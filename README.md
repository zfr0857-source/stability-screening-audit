# Protein stability screening audit

Reproduces the Top-10 stabiliser screening results from experimental labels and
frozen model scores. No model is trained or re-run.

## Two ways to run

Quick, using the processed data in `data/`:

```
python -m pip install -r requirements.txt
python run_pipeline.py
python -m unittest discover -s tests -v
```

Full, rebuilding processed data from `raw/` first:

```
python processing/build_all.py
```

`build_all.py` runs membership, WT audit, label build and Stage-9 assembly,
refreshes `data/MANIFEST.sha256`, then runs the analysis pipeline.

## Pipeline

```
raw/                          MegaScale parquet + frozen predictions
  -> processing/build_membership.py   Dataset-3 membership per candidate
  -> processing/build_wt_audit.py     WT replicate half-width and SD
  -> processing/build_labels.py       9,000-candidate label table
  -> processing/build_stage9.py       50-domain prediction/label tables
data/                          processed tables (included)
  -> 01 membership
  -> 02 label contracts
  -> 03 screening
  -> 04 decision
  -> 05 bounds
  -> 06 effects
outputs/results.json + figure7.png/.svg
```

Each analysis step writes `outputs/01_membership.json` through
`outputs/06_effect_strata.json` before the combined `outputs/results.json`.

## Raw layout

`raw/` is included in the full-data archive and excluded from the lightweight
upload package. Expected layout:

```
raw/megascale/dataset2/train0.parquet
raw/megascale/dataset2/train1.parquet
raw/megascale/dataset3_full.parquet
raw/megascale/dataset3_single/train-00000-of-00003.parquet
raw/megascale/dataset3_single/train-00001-of-00003.parquet
raw/megascale/dataset3_single/train-00002-of-00003.parquet
raw/megascale/dataset3_single/val-00000-of-00001.parquet
raw/megascale/dataset3_single/test.parquet
raw/stage23/predictions.csv
raw/stage23/manifest.csv
raw/stage9/predictions.csv
raw/stage9/labels.csv
raw/stage9/thresholds.csv
raw/stage9/manifest.csv
```

MegaScale files are public (`RosettaCommons/MegaScale`, CC-BY-4.0). The Stage-9
and Stage-23 files are frozen predictions and sealed experimental labels.

## Processed data

| file | content |
|---|---|
| `labels_9000.csv` | 9,000 candidates: scores, ddG, ddG_ML, intervals, membership, all label versions |
| `stage9_predictions.csv` | frozen 50-domain predictions |
| `stage9_labels.csv` | sealed experimental labels for the 50-domain pool |
| `stage9_thresholds.csv` | per-domain T0/T3 thresholds |
| `membership_audit.csv` | per-candidate Dataset-3 membership for both pools |
| `wt_replicates.csv` | wild-type replicate summary per domain |
| `dataset_counts.json` | Dataset-3 full/single row, key and domain counts |
| `interval_field_audit.csv` | interval-width field check |
| `g0_failures.csv` | domains below random in the G0 analysis |
| `figure7_values.csv` | values plotted in Figure 7 |
| `MANIFEST.sha256` | SHA-256 of every processed input |

Labels are experimental ΔG/ΔΔG measurements from MegaScale. Model outputs
(`p_mean`) are frozen scores used only for ranking; they are not labels.

## Reproducibility

- Pinned versions in `requirements.txt`.
- Fixed bootstrap seed (`20261130`, 10,000 draws).
- Every processed input is hashed; the pipeline refuses to run on a mismatch.
- `tests/test_expected.py` checks 8 reported values.
- `tests/test_reproducible.py` checks the manifest and that two independent runs
  produce identical JSON.
- Rebuilding from `raw/` reproduces the processed tables and the same 8 values;
  verified on the full local dataset.

## Repository metadata

Description: Top-10 stabiliser screening audit on MegaScale-derived domains.

Suggested topics: `protein-stability`, `ddg`, `benchmark-audit`,
`reproducibility`.

## Notes

- G0-like has 27 domains. G0-verified excludes 2PFU and equals the full
  Dataset-3 pool (26 domains).
- The combined and evaluation-only 50-domain results are different estimands,
  not two versions of one number.
- U3 is an assumption-dependent bound, not a formal 95% interval.
- Scope is statistical reproduction; model inference and training are outside
  this package.
