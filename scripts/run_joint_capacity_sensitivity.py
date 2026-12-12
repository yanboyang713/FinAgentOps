#!/usr/bin/env python3
"""Run exact capacity sensitivity on the registered synthetic opportunity grid."""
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
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from finagentops.simulation.joint_resource_voi import (  # noqa: E402
    binary_factor_sensors, enumerate_actions, summarize_opportunity,
)
from finagentops.simulation.pandora_frontier import InspectionSensor, solve_pandora_frontier  # noqa: E402
from run_joint_resource_chance_screen import (  # noqa: E402
    evaluate_policy as evaluate_frontier_policy,
    evaluate_root_mixture,
    frontier_outcome,
    verify_frontier_evaluation,
)
from run_joint_resource_opportunity_screen import _problem


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/joint_resource_voi/capacity_sensitivity_20261212.json")
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    cfg_path = (ROOT / args.config).resolve()
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    base_path = (ROOT / cfg["base_instance_config"]).resolve()
    base = json.loads(base_path.read_text(encoding="utf-8"))
    output = Path(args.output_dir)
    if not output.is_absolute():
        output = ROOT / output
    output.mkdir(parents=True, exist_ok=False)
    d = base["design"]
    cells = list(itertools.product(
        d["patterns"], d["deadlines"], d["site_degradation_probability"],
        d["site_degradation_correlation"], d["network_degradation_probability"],
        d["binary_sensor_accuracy"], d["inspection_fee"],
    ))
    if len(cells) * len(cfg["capacity_vectors"]) != cfg["registered_scenarios"]:
        raise ValueError("capacity grid differs from preregistered scenario count")
    started = time.perf_counter()
    rows = []
    rows_path = output / "results.jsonl"
    epsilon = float(cfg["chance_limit"])
    for cell_id, cell in enumerate(cells):
        pattern, deadline, p_site, corr, p_network, accuracy, fee = cell
        for cap_index, capacities in enumerate(cfg["capacity_vectors"]):
            instance_cfg = json.loads(json.dumps(base))
            for site_cfg, slots in zip(instance_cfg["sites"], capacities):
                site_cfg["slots"] = int(slots)
            problem = _problem(instance_cfg, pattern, deadline, p_site, corr, p_network)
            matrices = enumerate_actions(problem)
            prior = tuple(w.probability for w in problem.worlds)
            sensors = binary_factor_sensors(problem.worlds, accuracy, fee)
            summary = summarize_opportunity(
                prior, matrices.costs, sensors, matrices.violations,
                matrices.placements,
            )
            # The risk-neutral exact policy must retain the perfect-state EVPI bound.
            if summary.exact_adaptive.operating_cost < summary.perfect_information_cost - 1e-9:
                raise AssertionError("capacity case violates the EVPI lower bound")
            representatives = []
            seen = set()
            for action, (cost, risk) in enumerate(zip(matrices.costs, matrices.violations)):
                signature = (cost, risk)
                if signature not in seen:
                    seen.add(signature)
                    representatives.append(action)
            costs = tuple(matrices.costs[a] for a in representatives)
            risks = tuple(matrices.violations[a] for a in representatives)
            names = tuple(matrices.action_names[a] for a in representatives)
            frontier_sensors = tuple(InspectionSensor(s.name, s.fee, s.likelihood)
                                     for s in sensors)

            def solve_frontier(selected_sensors):
                result = frontier_outcome(prior, names, costs, risks,
                                          selected_sensors, epsilon)
                verify_frontier_evaluation(result, prior, costs, risks, selected_sensors)
                det = (None if result.deterministic is None else
                       evaluate_frontier_policy(result.deterministic.policy, prior,
                                                costs, risks, selected_sensors))
                rand = evaluate_root_mixture(result.randomized_policy_mixture,
                                             prior, costs, risks, selected_sensors)
                return result, det, rand

            no_result, no_det, no_rand = solve_frontier(())
            singles = [solve_frontier((sensor,)) for sensor in frontier_sensors]
            all_result, all_det, all_rand = solve_frontier(frontier_sensors)
            perfect_sensor = InspectionSensor(
                "free_full_state", 0.0,
                tuple(tuple(float(outcome == state) for state in range(len(prior)))
                      for outcome in range(len(prior))),
            )
            pi_result, pi_det, pi_rand = solve_frontier((perfect_sensor,))

            def total(metrics):
                return None if metrics is None else metrics[0] + metrics[1]

            det_single = [total(x[1]) for x in singles if x[1] is not None]
            rand_single = [total(x[2]) for x in singles if x[2] is not None]
            row = {
                "cell_id": cell_id, "capacity_index": cap_index,
                "slots_site0": capacities[0], "slots_site1": capacities[1],
                "pattern": pattern, "deadline": deadline,
                "p_site_degraded": p_site, "site_degradation_correlation": corr,
                "p_network_degraded": p_network, "sensor_accuracy": accuracy,
                "sensor_fee_each": fee, "raw_action_count": len(matrices.action_names),
                "unique_cost_risk_profiles": len(representatives),
                "risk_neutral_noinfo_cost": summary.no_information.total_cost,
                "risk_neutral_adaptive_operating_cost": summary.exact_adaptive.operating_cost,
                "risk_neutral_adaptive_fee": summary.exact_adaptive.inspection_cost,
                "risk_neutral_adaptive_total": summary.exact_adaptive.total_cost,
                "risk_neutral_best_single_total": summary.best_single.total_cost,
                "risk_neutral_evpi": summary.evpi,
                "risk_neutral_adaptive_net_voi": summary.no_information.total_cost - summary.exact_adaptive.total_cost,
                "risk_neutral_violation_probability": summary.exact_adaptive.violation_probability,
                "risk_neutral_multi_sensor_gain_vs_single": summary.best_single.total_cost - summary.exact_adaptive.total_cost,
                "chance_noinfo_det_total": total(no_det),
                "chance_best_single_det_total": min(det_single, default=None),
                "chance_all_sensor_det_total": total(all_det),
                "chance_perfect_det_total": total(pi_det),
                "chance_all_sensor_det_risk": None if all_det is None else all_det[2],
                "chance_all_sensor_det_fee": None if all_det is None else all_det[1],
                "chance_noinfo_rand_total": total(no_rand),
                "chance_best_single_rand_total": min(rand_single, default=None),
                "chance_all_sensor_rand_total": total(all_rand),
                "chance_perfect_rand_total": total(pi_rand),
                "chance_all_sensor_rand_risk": None if all_rand is None else all_rand[2],
                "chance_all_sensor_rand_fee": None if all_rand is None else all_rand[1],
            }
            rows.append(row)
            with rows_path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(row, sort_keys=True) + "\n")
        if cell_id % 16 == 15:
            print(f"completed {cell_id + 1}/{len(cells)} base cells; {len(rows)}/{cfg['registered_scenarios']} capacity cases",
                  flush=True)

    with (output / "results.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    # Compare each capacity vector against [1, 1] within the identical scenario.
    baselines = {int(r["cell_id"]): r for r in rows if r["capacity_index"] == 0}
    violations = []
    comparable_pairs = 0
    for row in rows:
        baseline = baselines[int(row["cell_id"])]
        if row["capacity_index"] == 0:
            continue
        for column in (
            "risk_neutral_noinfo_cost", "risk_neutral_best_single_total",
            "risk_neutral_adaptive_total", "chance_noinfo_det_total",
            "chance_best_single_det_total", "chance_all_sensor_det_total",
            "chance_perfect_det_total", "chance_noinfo_rand_total",
            "chance_best_single_rand_total", "chance_all_sensor_rand_total",
            "chance_perfect_rand_total",
        ):
            base_value = baseline[column]
            expanded_value = row[column]
            if base_value is not None and expanded_value is not None:
                comparable_pairs += 1
                if float(expanded_value) > float(base_value) + 1e-9:
                    violations.append((row["cell_id"], row["capacity_index"], column,
                                       float(base_value), float(expanded_value)))
    if violations:
        raise AssertionError(f"cost monotonicity check failed: {violations[:3]}")
    metadata = {
        "experiment_id": cfg["experiment_id"], "evidence_class": cfg["evidence_class"],
        "source_revision": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                           check=True, capture_output=True, text=True).stdout.strip(),
        "working_tree_dirty_at_run": bool(subprocess.run(
            ["git", "status", "--porcelain"], cwd=ROOT, check=True,
            capture_output=True, text=True).stdout.strip()),
        "config_sha256": sha256(cfg_path), "base_config_sha256": sha256(base_path),
        "model_sha256": sha256(ROOT / "src/finagentops/simulation/joint_resource_voi.py"),
        "frontier_sha256": sha256(ROOT / "src/finagentops/simulation/pandora_frontier.py"),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "scenario_count": len(rows), "base_cell_count": len(cells),
        "capacity_vectors": cfg["capacity_vectors"],
        "runtime_wall_seconds": time.perf_counter() - started,
        "within_policy_class_capacity_monotonicity_comparisons": comparable_pairs,
        "within_policy_class_capacity_monotonicity_violations": len(violations),
        "all_rows_have_evpi_bound_check": True,
        "chance_limit_provenance": cfg["chance_limit_provenance"],
    }
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
