"""Rebuild processed data from raw MegaScale files, then run the analysis."""
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent

STEPS = [
    "build_membership.py",
    "build_wt_audit.py",
    "build_labels.py",
    "build_stage9.py",
]


def write_manifest():
    data = ROOT / "data"
    lines = []
    for path in sorted(data.iterdir()):
        if path.name == "MANIFEST.sha256" or not path.is_file():
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.name}")
    (data / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", default=str(ROOT / "raw"))
    parser.add_argument("--skip-pipeline", action="store_true")
    args = parser.parse_args()

    for step in STEPS:
        subprocess.run([sys.executable, str(HERE / step), "--raw", args.raw],
                       check=True)
    write_manifest()
    print("rebuilt data/MANIFEST.sha256")

    if not args.skip_pipeline:
        subprocess.run([sys.executable, str(ROOT / "run_pipeline.py")],
                       check=True)


if __name__ == "__main__":
    main()
