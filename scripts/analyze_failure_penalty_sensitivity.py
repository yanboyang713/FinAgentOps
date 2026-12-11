"""Paired cluster analysis for exact failure-penalty sensitivity audits."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import statistics
from pathlib import Path


def read_instances(path: Path) -> dict[tuple[str, str, str], dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    return {(row["workflow_id"], row["pattern"], row["topology"]): row for row in rows}


def _mean(rows: list[dict[str, str]], key: str) -> float:
    return statistics.fmean(float(row[key]) for row in rows)


def analyze(root: Path, penalties: list[str], bootstrap_samples: int,
            bootstrap_seed: int) -> list[dict[str, float | int]]:
    data = {label: read_instances(root / f"penalty_{label.replace('.', 'p')}" / "instances.csv")
            for label in penalties}
    baseline_label = min(penalties, key=lambda label: abs(float(label) - 0.05))
    baseline = data[baseline_label]
    keys = sorted(baseline)
    if any(set(rows) != set(keys) for rows in data.values()):
        raise ValueError("all penalty runs must contain identical workflow/topology cases")
    clusters = sorted({(workflow_id, pattern) for workflow_id, pattern, _ in keys})
    rng = random.Random(bootstrap_seed)
    cluster_draws = [
        [rng.choice(clusters) for _ in clusters]
        for _ in range(bootstrap_samples)
    ]
    output = []
    for label, rows_by_key in data.items():
        rows = [rows_by_key[key] for key in keys]
        risk_switches = sum(
            rows_by_key[key]["exact_risk_mapping"] != baseline[key]["exact_risk_mapping"]
            for key in keys
        )
        mean_switches = sum(
            rows_by_key[key]["exact_mean_mapping"] != baseline[key]["exact_mean_mapping"]
            for key in keys
        )
        certificate = all(
            int(rows_by_key[key]["strict_feasibility_pi_is_cost_optimal_under_chance_limit"])
            == 1 for key in keys
        )
        cluster_deltas = {}
        evpi_cluster_values = {}
        for cluster in clusters:
            cluster_keys = [key for key in keys if key[:2] == cluster]
            cluster_deltas[cluster] = statistics.fmean(
                float(rows_by_key[key]["exact_risk_expected_cost_usd"])
                - float(baseline[key]["exact_risk_expected_cost_usd"])
                for key in cluster_keys
            )
            if certificate:
                evpi_cluster_values[cluster] = statistics.fmean(
                    float(rows_by_key[key]["risk_neutral_cost_saving_vs_full_state_pi_usd"])
                    for key in cluster_keys
                )
        bootstrap_means = [
            statistics.fmean(cluster_deltas[cluster] for cluster in sample)
            for sample in cluster_draws
        ]
        bootstrap_means.sort()
        low = bootstrap_means[int(0.025 * (bootstrap_samples - 1))]
        high = bootstrap_means[int(0.975 * (bootstrap_samples - 1))]
        evpi_bootstrap = sorted(
            statistics.fmean(evpi_cluster_values[cluster] for cluster in sample)
            for sample in cluster_draws
        ) if certificate else []
        output.append({
            "failure_penalty_usd": float(label),
            "case_count": len(rows),
            "workflow_clusters": len(clusters),
            "risk_mapping_changes_vs_0p05": risk_switches,
            "mean_mapping_changes_vs_0p05": mean_switches,
            "mean_exact_risk_expected_cost_usd": _mean(rows, "exact_risk_expected_cost_usd"),
            "mean_exact_mean_expected_cost_usd": _mean(rows, "exact_mean_expected_cost_usd"),
            "mean_network_posterior_score_reduction_usd": _mean(
                rows, "network_posterior_score_reduction_usd"),
            "mean_full_state_posterior_score_reduction_usd": _mean(
                rows, "full_state_posterior_score_reduction_usd"),
            "risk_neutral_evpi_certificate_passed": int(certificate),
            "mean_certified_risk_neutral_evpi_usd": (
                _mean(rows, "risk_neutral_cost_saving_vs_full_state_pi_usd")
                if certificate else float("nan")),
            "certified_evpi_ci95_low_usd": (
                evpi_bootstrap[int(0.025 * (bootstrap_samples - 1))]
                if evpi_bootstrap else float("nan")),
            "certified_evpi_ci95_high_usd": (
                evpi_bootstrap[int(0.975 * (bootstrap_samples - 1))]
                if evpi_bootstrap else float("nan")),
            "mean_full_state_pi_violation_probability": _mean(rows, "full_state_pi_violation_probability"),
            "world_states_with_failing_map_cheaper_total": sum(
                int(row["states_where_failing_map_is_cheaper"]) for row in rows),
            "paired_risk_cost_delta_vs_0p05_usd": _mean([
                {"delta": float(rows_by_key[key]["exact_risk_expected_cost_usd"])
                          - float(baseline[key]["exact_risk_expected_cost_usd"])}
                for key in keys
            ], "delta"),
            "paired_risk_cost_delta_ci95_low_usd": low,
            "paired_risk_cost_delta_ci95_high_usd": high,
            "bootstrap_samples": bootstrap_samples,
            "bootstrap_seed": bootstrap_seed,
        })
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-root", type=Path, required=True)
    parser.add_argument("--penalties", nargs="+", default=["0.00", "0.05", "0.50", "5.00"])
    parser.add_argument("--bootstrap-samples", type=int, default=2000)
    parser.add_argument("--bootstrap-seed", type=int, default=7331)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = analyze(args.input_root, args.penalties, args.bootstrap_samples, args.bootstrap_seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    sources = [
        Path(__file__).resolve(),
        Path(__file__).resolve().parents[1] / "src/finagentops/evaluation/audit_scalable_model.py",
        Path(__file__).resolve().parents[1] / "src/finagentops/simulation/chance_constrained_information.py",
        Path(__file__).resolve().parents[1] / "src/finagentops/simulation/scalable_experiment.py",
    ]
    manifest = {
        "input_root": str(args.input_root),
        "input_sha256": {
            label: hashlib.sha256(
                (args.input_root / f"penalty_{label.replace('.', 'p')}" / "instances.csv")
                .read_bytes()
            ).hexdigest()
            for label in args.penalties
        },
        "penalties_usd": [float(x) for x in args.penalties],
        "bootstrap_samples": args.bootstrap_samples,
        "bootstrap_seed": args.bootstrap_seed,
        "bootstrap_resampling": "one seed-driven workflow-cluster resample set reused across all penalty levels for paired cost deltas and EVPI intervals",
        "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        "output": str(args.output),
        "interpretation": "illustrative uncalibrated penalty sensitivity; not a penalty estimate",
    }
    args.output.with_suffix(".metadata.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output} ({len(rows)} penalty levels)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
