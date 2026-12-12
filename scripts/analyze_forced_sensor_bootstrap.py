#!/usr/bin/env python3
"""Reproduce descriptive, pattern-stratified intervals from saved sensor-value rows."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import random
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _strata(rows: list[dict]) -> dict[str, list[int]]:
    groups: dict[str, list[int]] = {}
    for index, row in enumerate(rows):
        groups.setdefault(str(row["pattern"]), []).append(index)
    if len(groups) != 3 or any(len(indices) != 4 for indices in groups.values()):
        raise ValueError("expected exactly four workflows in each of three DAG patterns")
    return dict(sorted(groups.items()))


def analyze_cohort(rows: list[dict], replicates: int, seed: int,
                   confidence_level: float) -> dict:
    if replicates < 1 or not 0 < confidence_level < 1:
        raise ValueError("replicates must be positive and confidence level in (0, 1)")
    groups = _strata(rows)
    sensors = sorted(rows[0]["sensors"])
    classes = ("risk_neutral", "deterministic_shared_chance",
               "randomized_shared_chance")
    values = {}
    for sensor in sensors:
        values[sensor] = {}
        for policy_class in classes:
            raw = [float(row["sensors"][sensor][policy_class]["net_voi_after_fee"])
                   for row in rows]
            values[sensor][policy_class] = raw

    rng = random.Random(seed)
    bootstrap_means = {
        (sensor, policy_class): []
        for sensor in sensors for policy_class in classes
    }
    paired_difference = []
    ordered_groups = [indices for indices in groups.values()]
    for _ in range(replicates):
        sample_indices = []
        for indices in ordered_groups:
            sample_indices.extend(rng.choice(indices) for _ in range(len(indices)))
        # Each stratum is sampled at its original size; the pooled mean
        # therefore gives the three DAG patterns equal weight.
        for sensor in sensors:
            for policy_class in classes:
                sample_mean = math.fsum(
                    values[sensor][policy_class][index] for index in sample_indices
                ) / len(sample_indices)
                bootstrap_means[(sensor, policy_class)].append(sample_mean)
        compute_key = next((name for name in sensors if "compute" in name), None)
        avail_key = next((name for name in sensors if "availability" in name), None)
        if compute_key and avail_key:
            compute = values[compute_key]["randomized_shared_chance"]
            avail = values[avail_key]["randomized_shared_chance"]
            paired_difference.append(math.fsum(
                compute[index] - avail[index] for index in sample_indices
            ) / len(sample_indices))

    alpha = 1.0 - confidence_level
    lower_index = int((alpha / 2.0) * (replicates - 1))
    upper_index = int((1.0 - alpha / 2.0) * (replicates - 1))
    summary = {}
    for sensor in sensors:
        summary[sensor] = {}
        for policy_class in classes:
            raw = values[sensor][policy_class]
            samples = sorted(bootstrap_means[(sensor, policy_class)])
            summary[sensor][policy_class] = {
                "n": len(raw),
                "mean": statistics.fmean(raw),
                "median": statistics.median(raw),
                "minimum": min(raw),
                "maximum": max(raw),
                "positive_count": sum(value > 0 for value in raw),
                "bootstrap_percentile_interval": [samples[lower_index], samples[upper_index]],
            }
    if paired_difference:
        paired_sorted = sorted(paired_difference)
        summary["paired_randomized_compute_minus_availability"] = {
            "mean": statistics.fmean(
                values[next(name for name in sensors if "compute" in name)]
                ["randomized_shared_chance"][i]
                - values[next(name for name in sensors if "availability" in name)]
                ["randomized_shared_chance"][i]
                for i in range(len(rows))
            ),
            "bootstrap_percentile_interval": [paired_sorted[lower_index],
                                              paired_sorted[upper_index]],
        }
    return {
        "workflow_ids": [row["workflow_id"] for row in rows],
        "strata": {pattern: len(indices) for pattern, indices in groups.items()},
        "results": summary,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/pandora_frontier/forced_sensor_bootstrap_20261212.json")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    config_path = ROOT / args.config
    config = json.loads(config_path.read_text(encoding="utf-8"))
    source_paths = [ROOT / path for path in config["source_artifacts"]]
    cohorts = []
    for source_path in source_paths:
        artifact = json.loads(source_path.read_text(encoding="utf-8"))
        if artifact.get("status") != "complete":
            raise ValueError(f"source artifact is not complete: {source_path}")
        cohorts.append({
            "source_artifact": str(source_path.relative_to(ROOT)),
            "source_sha256": sha256(source_path),
            **analyze_cohort(artifact["rows"], int(config["replicates"]),
                             int(config["seed"]), float(config["confidence_level"])),
        })
    output = {
        "analysis_id": config["analysis_id"],
        "status": "complete",
        "evidence_status": config["evidence_status"],
        "config": str(config_path.relative_to(ROOT)),
        "config_sha256": sha256(config_path),
        "replicates": int(config["replicates"]),
        "seed": int(config["seed"]),
        "confidence_level": float(config["confidence_level"]),
        "interval": "percentile; order-statistic indices floor(alpha/2*(B-1)) and floor((1-alpha/2)*(B-1))",
        "resampling": config["resampling"],
        "python": sys.version,
        "platform": platform.platform(),
        "repository_revision": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
            capture_output=True, check=True,
        ).stdout.strip(),
        "cohorts": cohorts,
    }
    requested_output = Path(args.output)
    output_path = requested_output if requested_output.is_absolute() else ROOT / requested_output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, indent=2, sort_keys=True) + "\n",
                           encoding="utf-8")
    display_path = (str(output_path.relative_to(ROOT))
                    if output_path.is_relative_to(ROOT) else str(output_path))
    print(json.dumps({
        "analysis_id": output["analysis_id"],
        "output": display_path,
        "cohorts": len(cohorts),
        "replicates": output["replicates"],
    }, indent=2))


if __name__ == "__main__":
    main()
