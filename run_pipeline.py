"""Run the six-step analysis and write step outputs plus Figure 7."""
import json
from pathlib import Path

from pipeline import figure, loaders, steps

ROOT = Path(__file__).resolve().parent
OUTPUTS = ROOT / "outputs"


def compute():
    loaders.verify_inputs()
    labels = loaders.load_labels()
    stage9 = loaders.load_stage9()
    thresholds = loaders.load_thresholds()
    membership_table = loaders.load_membership()
    wt = loaders.load_wt_replicates()
    return {
        "membership": steps.membership(labels, loaders.load_dataset_counts()),
        "interval_field": loaders.load_interval_audit(),
        "label_contracts": steps.label_contracts(labels),
        "historical_pools": steps.historical_pools(stage9),
        "decision_metrics": steps.decision_metrics(stage9, thresholds, membership_table),
        "conservative_bound": steps.conservative_bound(labels, wt),
        "effect_strata": steps.effect_strata(labels),
        "failure_domains": steps.failure_domains(loaders.load_failures()),
    }


def write_steps(results):
    mapping = [
        ("01_membership.json", "membership"),
        ("02_label_contracts.json", "label_contracts"),
        ("03_screening.json", "historical_pools"),
        ("04_decision.json", "decision_metrics"),
        ("05_bounds.json", "conservative_bound"),
        ("06_effect_strata.json", "effect_strata"),
    ]
    for filename, key in mapping:
        (OUTPUTS / filename).write_text(json.dumps(results[key], indent=2))


def main():
    results = compute()
    OUTPUTS.mkdir(exist_ok=True)
    write_steps(results)
    (OUTPUTS / "results.json").write_text(json.dumps(results, indent=2))
    figure.render(
        loaders.load_figure_values(),
        OUTPUTS / "figure7.png",
        OUTPUTS / "figure7.svg",
    )

    membership = results["membership"]
    print("[1/6] membership: {}/{} in full Dataset 3; {} G0-like, {} G0-verified".format(
        membership["in_full_dataset3"], membership["candidates"],
        membership["g0_like_domains"], membership["g0_verified_domains"]))

    l0 = results["label_contracts"]["L0"]
    print("[2/6] label contracts: L0 {:+.3f}, ddG_ML {:+.3f}, U0 {:+.3f}, U2 {:+.3f}".format(
        l0["delta"], results["label_contracts"]["ddG_ML_direction"]["delta"],
        results["label_contracts"]["U0"]["delta"],
        results["label_contracts"]["U2"]["delta"]))

    pools = results["historical_pools"]
    print("[3/6] screening: combined {:+.3f}, evaluation {:+.3f}, G0-46 {:+.3f}/{:.3f}".format(
        pools["combined_300"]["delta"], pools["evaluation_only"]["delta"],
        pools["combined_300_g0"]["delta"], pools["evaluation_only_g0"]["delta"]))

    decision = results["decision_metrics"]["all_50"]
    print("[4/6] decision: T0 {:.3f}, T3 {:.3f}, delta {:+.3f} [{:+.3f}, {:+.3f}]".format(
        decision["mcc_T0"], decision["mcc_T3"], decision["delta"],
        decision["ci_low"], decision["ci_high"]))

    bound = results["conservative_bound"]
    print("[5/6] bounds: U3 {:+.3f} [{:.3f}, {:.3f}], unknown-aware {:+.3f}".format(
        bound["delta"], bound["ci_low"], bound["ci_high"], bound["max_delta"]))

    effects = results["effect_strata"]
    print("[6/6] effects: weak/strong AUC {:.3f}/{:.3f} (hist), {:.3f}/{:.3f} (G0), {:.3f}/{:.3f} (D3)".format(
        effects["hist_30_weak"]["auc"], effects["hist_30_strong"]["auc"],
        effects["g0_26_weak"]["auc"], effects["g0_26_strong"]["auc"],
        effects["dataset3_26_weak"]["auc"], effects["dataset3_26_strong"]["auc"]))

    print("G0 failures:", ", ".join(results["failure_domains"]))
    print("Wrote", OUTPUTS / "results.json")
    print("Wrote", OUTPUTS / "figure7.png")


if __name__ == "__main__":
    main()
