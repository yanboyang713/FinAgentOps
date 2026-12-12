#!/usr/bin/env python3
"""Exact pairwise information decomposition on the frozen JOINT-OPP grid."""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from finagentops.simulation.joint_resource_voi import (  # noqa: E402
    binary_factor_sensors, enumerate_actions, evaluate_policy, solve_exact_adaptive,
)
from finagentops.simulation.pandora_frontier import InspectionSensor, solve_pandora_frontier  # noqa: E402
from run_joint_resource_opportunity_screen import _problem
from run_joint_resource_chance_screen import (
    evaluate_policy as evaluate_frontier_policy,
    evaluate_root_mixture,
    verify_frontier_evaluation,
)


def _frontier(prior, costs, risks, sensors, epsilon):
    names = tuple(f"a{i}" for i in range(len(costs)))
    world_costs = tuple(tuple(costs[a][z] for a in range(len(names)))
                        for z in range(len(prior)))
    world_risks = tuple(tuple(risks[a][z] for a in range(len(names)))
                        for z in range(len(prior)))
    result = solve_pandora_frontier(prior, names, world_costs, world_risks,
                                   sensors, epsilon)
    verify_frontier_evaluation(result, prior, costs, risks, sensors)
    deterministic = (None if result.deterministic is None else
                     evaluate_frontier_policy(result.deterministic.policy,
                                              prior, costs, risks, sensors))
    randomized = evaluate_root_mixture(result.randomized_policy_mixture,
                                       prior, costs, risks, sensors)
    return deterministic, randomized


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/joint_resource_voi/opportunity_screen_20261212.json")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--risk-neutral-reference",
                        default="results/joint_resource_voi_20261212/opportunity_screen_dev_v3/results.csv",
                        help="completed 384-cell opportunity CSV used for the all-sensors cross-check")
    args = parser.parse_args()
    config = json.loads((ROOT / args.config).read_text(encoding="utf-8"))
    output = Path(args.output_dir)
    if not output.is_absolute():
        output = ROOT / output
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    config_path = (ROOT / args.config).resolve()
    reference_path = Path(args.risk_neutral_reference)
    if not reference_path.is_absolute():
        reference_path = ROOT / reference_path
    with reference_path.open(newline="", encoding="utf-8") as f:
        v3_costs = {int(row["cell_id"]): float(row["exact_adaptive_total_cost"])
                    for row in csv.DictReader(f)}
    if len(v3_costs) != 384:
        raise ValueError("risk-neutral reference must contain all 384 cells")
    d = config["design"]
    cells = itertools.product(d["patterns"], d["deadlines"],
                              d["site_degradation_probability"],
                              d["site_degradation_correlation"],
                              d["network_degradation_probability"],
                              d["binary_sensor_accuracy"], d["inspection_fee"])
    rows = []
    epsilon = 0.10
    for cell_id, cell in enumerate(cells):
        pattern, deadline, p_site, corr, p_network, accuracy, fee = cell
        problem = _problem(config, pattern, deadline, p_site, corr, p_network)
        matrices = enumerate_actions(problem)
        prior = tuple(w.probability for w in problem.worlds)
        all_sensors = binary_factor_sensors(problem.worlds, accuracy, fee)
        no_info_action = min(
            range(len(matrices.costs)),
            key=lambda a: (math.fsum(prior[z] * matrices.costs[a][z]
                                     for z in range(len(prior))), a),
        )
        subsets = [subset for size in range(4)
                   for subset in itertools.combinations(range(3), size)]
        values = {}
        for subset in subsets:
            sensors = tuple(all_sensors[i] for i in subset)
            policy = solve_exact_adaptive(prior, matrices.costs, sensors)
            metrics = evaluate_policy(policy, prior, matrices.costs, sensors,
                                      matrices.violations, no_info_action,
                                      matrices.placements)
            frontier_sensors = tuple(InspectionSensor(s.name, s.fee, s.likelihood)
                                     for s in sensors)
            representatives = []
            seen = set()
            for a, (cost, risk) in enumerate(zip(matrices.costs, matrices.violations)):
                signature = (cost, risk)
                if signature not in seen:
                    seen.add(signature)
                    representatives.append(a)
            costs = tuple(matrices.costs[a] for a in representatives)
            risks = tuple(matrices.violations[a] for a in representatives)
            det, rand = _frontier(prior, costs, risks, frontier_sensors, epsilon)
            values[subset] = (metrics, det, rand)
        all_metric = values[(0, 1, 2)][0]
        all_det, all_rand = values[(0, 1, 2)][1:]
        singles = []
        for i in range(3):
            m = values[(i,)][0]
            singles.append(m.total_cost)
        best_single = min(singles)
        for subset in itertools.combinations(range(3), 2):
            m, det, rand = values[subset]
            det_single = [values[(i,)][1] for i in range(3)]
            rand_single = [values[(i,)][2] for i in range(3)]
            eligible_det = [x[0] + x[1] for x in det_single if x is not None]
            eligible_rand = [x[0] + x[1] for x in rand_single if x is not None]
            det_total = None if det is None else det[0] + det[1]
            rand_total = None if rand is None else rand[0] + rand[1]
            rows.append({
                "cell_id": cell_id, "pattern": pattern, "deadline": deadline,
                "p_site_degraded": p_site, "site_degradation_correlation": corr,
                "p_network_degraded": p_network, "sensor_accuracy": accuracy,
                "sensor_fee_each": fee, "pair": "+".join(map(str, subset)),
                "pair_rn_total": m.total_cost, "pair_rn_fee": m.inspection_cost,
                "pair_rn_switch": m.placement_switch_probability,
                "pair_rn_action_switch": math.fsum(
                    probability for action, probability in enumerate(m.terminal_action_probabilities)
                    if action != no_info_action
                ),
                "pair_rn_incremental_gain_vs_best_single": best_single - m.total_cost,
                "all3_rn_total": all_metric.total_cost,
                "all3_rn_matches_reference": abs(all_metric.total_cost - v3_costs[cell_id]) <= 1e-9,
                "pair_det_total": det_total,
                "best_single_det_total": min(eligible_det, default=None),
                "pair_det_gain_vs_single": (None if det_total is None or not eligible_det
                                             else min(eligible_det) - det_total),
                "all3_det_total": (None if all_det is None else all_det[0] + all_det[1]),
                "pair_det_delta_vs_all3": (None if det_total is None or all_det is None
                                            else det_total - all_det[0] - all_det[1]),
                "pair_rand_total": rand_total,
                "best_single_rand_total": min(eligible_rand, default=None),
                "pair_rand_gain_vs_single": (None if rand_total is None or not eligible_rand
                                              else min(eligible_rand) - rand_total),
                "all3_rand_total": (None if all_rand is None else all_rand[0] + all_rand[1]),
                "pair_rand_delta_vs_all3": (None if rand_total is None or all_rand is None
                                             else rand_total - all_rand[0] - all_rand[1]),
            })
        if cell_id % 32 == 31:
            print(f"completed {cell_id + 1}/384", flush=True)
    with (output / "pairwise.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    def sha256(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    meta = {
        "experiment_id": "JOINT-COMP-01", "cells": 384, "pair_rows": len(rows),
        "evidence_class": "post-hoc exact decomposition of preregistered synthetic grid",
        "chance_limit": epsilon, "risk_neutral_all3_crosschecked_to":
            str(reference_path.relative_to(ROOT)) if reference_path.is_relative_to(ROOT) else str(reference_path),
        "note": "No sampled population inference; each row is a deterministic scenario.",
        "source_revision": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                           check=True, capture_output=True, text=True).stdout.strip(),
        "working_tree_dirty_at_run": bool(subprocess.run(
            ["git", "status", "--porcelain"], cwd=ROOT, check=True,
            capture_output=True, text=True).stdout.strip()),
        "config_sha256": sha256(config_path),
        "risk_neutral_reference_sha256": sha256(reference_path),
        "module_sha256": sha256(ROOT / "src/finagentops/simulation/joint_resource_voi.py"),
        "oracle_sha256": sha256(ROOT / "src/finagentops/simulation/pandora_frontier.py"),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "runtime_wall_seconds": time.perf_counter() - started,
        "all_risk_neutral_all3_crosschecks_passed": all(
            row["all3_rn_matches_reference"] for row in rows),
        "supersedes": [
            "complementarity_decomposition_v1: switch accounting omitted baseline action",
            "complementarity_decomposition_v2: switch accounting omitted baseline action",
        ],
    }
    (output / "metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
