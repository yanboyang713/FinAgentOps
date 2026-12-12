#!/usr/bin/env python3
"""Recompute paired ALG-02 summaries from saved JSON without rerunning solvers."""
from __future__ import annotations

import json
import hashlib
import random
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = (
    ROOT / "results/pandora_frontier_20261212/action_pruning_dev_v2",
    ROOT / "results/pandora_frontier_20261212/action_pruning_fresh_v1",
)
TOL = 1e-9
BOOTSTRAPS = 10_000
BOOTSTRAP_SEED = 20261213


def verify(run_dir: Path) -> dict[str, object]:
    manifest = json.loads((run_dir / "manifest.json").read_text())
    records_path = run_dir / "paired_runtime.json"
    records = json.loads(records_path.read_text())
    assert hashlib.sha256(records_path.read_bytes()).hexdigest() == manifest["records_sha256"]
    assert len(records) == 36
    workflows = sorted({r["workflow_id"] for r in records})
    assert len(workflows) == 12
    manifest_ids = manifest.get("workflow_ids", manifest.get("development_workflow_ids"))
    assert sorted(manifest_ids) == workflows
    for row in records:
        assert row["solution_preserved"]
        assert len(row["unpruned_runs"]) == len(row["pruned_runs"]) == 2
        for a, b in zip(row["unpruned_runs"], row["pruned_runs"]):
            assert abs(a["expected_cost"] - b["expected_cost"]) <= TOL
            assert abs(a["inspection_cost"] - b["inspection_cost"]) <= TOL
            assert abs(a["violation_probability"] - b["violation_probability"]) <= TOL
            assert a["original_action_count"] == b["original_action_count"]
    joint = [r for r in records if r["sensor_set"] == "joint"]
    ratios = [
        statistics.median(x["wall_seconds"] for x in r["unpruned_runs"])
        / statistics.median(x["wall_seconds"] for x in r["pruned_runs"])
        for r in joint
    ]
    assert all(abs(a-b) < 1e-12 for a, b in zip(ratios, (r["speedup"] for r in joint)))
    rng = random.Random(BOOTSTRAP_SEED)
    means = [statistics.mean(rng.choice(ratios) for _ in ratios)
             for _ in range(BOOTSTRAPS)]
    ci = [sorted(means)[249], sorted(means)[9749]]
    removed = statistics.mean(r["fraction_actions_removed"] for r in joint)
    mean_states_unpruned = statistics.mean(
        r["unpruned_runs"][0]["belief_states_evaluated"] for r in joint)
    mean_states_pruned = statistics.mean(
        r["pruned_runs"][0]["belief_states_evaluated"] for r in joint)
    mean_workflow_state_ratio = statistics.mean(
        r["unpruned_runs"][0]["belief_states_evaluated"]
        / r["pruned_runs"][0]["belief_states_evaluated"] for r in joint)
    max_gap = max(x["duality_gap"] for r in joint
                  for x in (*r["unpruned_runs"], *r["pruned_runs"]))
    result = {
        "run_id": manifest["run_id"],
        "workflows": len(workflows),
        "joint_mean_speedup": statistics.mean(ratios),
        "joint_median_speedup": statistics.median(ratios),
        "joint_mean_speedup_bootstrap_95_ci": ci,
        "workflow_medians_faster": sum(x > 1 for x in ratios),
        "mean_action_fraction_removed": removed,
        "mean_belief_states_unpruned": mean_states_unpruned,
        "mean_belief_states_reduced": mean_states_pruned,
        "belief_state_evaluation_reduction": mean_states_unpruned / mean_states_pruned,
        "mean_workflow_belief_state_ratio": mean_workflow_state_ratio,
        "median_speedup_by_pattern": {
            pattern: statistics.median(r["speedup"] for r in joint
                                       if r["pattern"] == pattern)
            for pattern in sorted({r["pattern"] for r in joint})
        },
        "maximum_joint_duality_gap": max_gap,
        "paired_cost_fee_risk_checks": 2 * len(records),
    }
    assert abs(result["joint_mean_speedup"] - manifest["joint_mode_mean_speedup"]) < 1e-12
    assert abs(result["joint_median_speedup"] - manifest["joint_mode_median_speedup"]) < 1e-12
    assert all(abs(a-b) < 1e-12 for a, b in zip(
        ci, manifest["joint_mode_workflow_bootstrap_95_ci"]))
    assert abs(removed - manifest["mean_action_fraction_removed"]) < 1e-12
    return result


if __name__ == "__main__":
    results = [verify(directory) for directory in RUNS]
    dev_manifest = json.loads((RUNS[0] / "manifest.json").read_text())
    dev_ids = set(dev_manifest.get("workflow_ids", dev_manifest.get("development_workflow_ids", [])))
    fresh = json.loads((RUNS[1] / "manifest.json").read_text())
    fresh_ids = set(fresh["workflow_ids"])
    config = json.loads((ROOT / fresh["workflow_ids_file"]).read_text())
    assert fresh_ids.isdisjoint(dev_ids)
    assert fresh_ids == set(config["workflow_ids"])
    for prior_file in (
        ROOT / "results/pandora_frontier_20261211/price_search_development_v1/development.json",
        ROOT / "results/pandora_frontier_20261211/price_search_heldout_v1/heldout.json",
    ):
        prior = json.loads(prior_file.read_text())
        assert fresh_ids.isdisjoint({row["workflow_id"] for row in prior})
    for result in results:
        print(json.dumps(result, indent=2))
