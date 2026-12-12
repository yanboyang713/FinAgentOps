#!/usr/bin/env python3
"""Exact shared ex-ante chance-constrained screen on JOINT-OPP-01 matrices."""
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
    binary_factor_sensors, enumerate_actions, objective_profile_representatives,
)
from finagentops.simulation.pandora_frontier import InspectionSensor, solve_pandora_frontier  # noqa: E402
from run_joint_resource_opportunity_screen import _problem, sha256  # noqa: E402


def evaluate_policy(policy, belief, costs, risks, sensors):
    """Evaluate encoded deterministic frontier policy; return cost/fee/risk/inspections."""
    n_worlds = len(belief)
    if policy[0] == 0:
        action = int(policy[1])
        operating = math.fsum(belief[z] * costs[action][z] for z in range(n_worlds))
        risk = math.fsum(belief[z] * risks[action][z] for z in range(n_worlds))
        return operating, 0.0, risk, 0.0, {action: 1.0}
    if policy[0] != 1:
        raise ValueError("unknown frontier policy encoding")
    sensor_index = int(policy[1])
    sensor = sensors[sensor_index]
    by_outcome = dict(policy[2])
    operating = fee = risk = inspections = 0.0
    action_mass: dict[int, float] = {}
    fee = sensor.cost
    inspections = 1.0
    for outcome, child in by_outcome.items():
        likelihood = sensor.likelihood[outcome]
        joint = tuple(belief[z] * likelihood[z] for z in range(n_worlds))
        probability = math.fsum(joint)
        if probability <= 0:
            continue
        posterior = tuple(x / probability for x in joint)
        child_values = evaluate_policy(child, posterior, costs, risks, sensors)
        operating += probability * child_values[0]
        fee += probability * child_values[1]
        risk += probability * child_values[2]
        inspections += probability * child_values[3]
        for action, mass in child_values[4].items():
            action_mass[action] = action_mass.get(action, 0.0) + probability * mass
    return operating, fee, risk, inspections, action_mass


def evaluate_root_mixture(mixture, prior, costs, risks, sensors):
    if not mixture:
        return None
    operating = fee = risk = inspections = 0.0
    action_mass = {}
    for weight, policy in mixture:
        values = evaluate_policy(policy, prior, costs, risks, sensors)
        operating += weight * values[0]
        fee += weight * values[1]
        risk += weight * values[2]
        inspections += weight * values[3]
        for action, mass in values[4].items():
            action_mass[action] = action_mass.get(action, 0.0) + weight * mass
    return operating, fee, risk, inspections, action_mass


def frontier_outcome(prior, names, costs_action_world, risks_action_world, sensors, epsilon):
    # The existing oracle uses world x action layout; exact profile reduction
    # above is action x world and only removes identical objective outcomes.
    costs_world_action = tuple(tuple(costs_action_world[a][z] for a in range(len(names)))
                               for z in range(len(prior)))
    risks_world_action = tuple(tuple(risks_action_world[a][z] for a in range(len(names)))
                               for z in range(len(prior)))
    return solve_pandora_frontier(prior, names, costs_world_action,
                                  risks_world_action, sensors, epsilon)


def verify_frontier_evaluation(result, prior, costs, risks, sensors):
    """Cross-check returned frontier values against the serialized policy trees."""
    if result.deterministic is not None:
        values = evaluate_policy(result.deterministic.policy, prior, costs, risks, sensors)
        if (not math.isclose(values[0] + values[1], result.deterministic.expected_cost,
                             rel_tol=1e-10, abs_tol=1e-10)
                or not math.isclose(values[2], result.deterministic.violation_probability,
                                    rel_tol=1e-10, abs_tol=1e-10)):
            raise AssertionError("deterministic frontier policy evaluation mismatch")
    if result.randomized_policy_mixture:
        values = evaluate_root_mixture(result.randomized_policy_mixture, prior,
                                       costs, risks, sensors)
        if (not math.isclose(values[0] + values[1], result.randomized_cost,
                             rel_tol=1e-10, abs_tol=1e-10)
                or not math.isclose(values[2], result.randomized_violation_probability,
                                    rel_tol=1e-10, abs_tol=1e-10)):
            raise AssertionError("randomized frontier mixture evaluation mismatch")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/joint_resource_voi/shared_chance_policy_screen_20261212.json")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--max-cells", type=int, default=None,
                        help="deterministic prefix limit for complexity smoke runs")
    args = parser.parse_args()
    cfg_path = (ROOT / args.config).resolve()
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    base_path = (ROOT / cfg["base_instance_config"]).resolve()
    base = json.loads(base_path.read_text(encoding="utf-8"))
    epsilon = float(cfg["chance_limit"])
    if not 0 <= epsilon <= 1:
        raise ValueError("chance limit must be in [0,1]")
    output_dir = Path(args.output_dir) if args.output_dir else ROOT / "results/joint_resource_voi_20261212/shared_chance_screen_v1"
    if not output_dir.is_absolute():
        output_dir = ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=False)
    design = base["design"]
    cells = list(itertools.product(
        design["patterns"], design["deadlines"],
        design["site_degradation_probability"], design["site_degradation_correlation"],
        design["network_degradation_probability"], design["binary_sensor_accuracy"],
        design["inspection_fee"],
    ))
    if len(cells) != base["max_cells"]:
        raise ValueError("base cell count does not match preregistration")
    max_cells = len(cells) if args.max_cells is None else args.max_cells
    if max_cells < 1 or max_cells > len(cells):
        raise ValueError("max-cells must be between 1 and the registered grid size")
    cells = cells[:max_cells]
    rows = []
    rows_path = output_dir / "results.jsonl"
    start = time.perf_counter()
    cpu_start = time.process_time()
    for cell_id, cell in enumerate(cells):
        pattern, deadline, p_site, corr, p_network, accuracy, fee = cell
        cell_start = time.perf_counter()
        problem = _problem(base, pattern, deadline, p_site, corr, p_network)
        matrices = enumerate_actions(problem)
        prior = tuple(world.probability for world in problem.worlds)
        sensors_full = binary_factor_sensors(problem.worlds, accuracy, fee)
        reps = objective_profile_representatives(matrices.costs, matrices.violations)
        names = tuple(matrices.action_names[i] for i in reps)
        costs = tuple(matrices.costs[i] for i in reps)
        risks = tuple(matrices.violations[i] for i in reps)
        sensors = tuple(InspectionSensor(s.name, s.fee, s.likelihood) for s in sensors_full)
        no_info = frontier_outcome(prior, names, costs, risks, (), epsilon)
        verify_frontier_evaluation(no_info, prior, costs, risks, ())
        singles = [frontier_outcome(prior, names, costs, risks, (sensor,), epsilon)
                   for sensor in sensors]
        for result, sensor in zip(singles, sensors):
            verify_frontier_evaluation(result, prior, costs, risks, (sensor,))
        all_signals = frontier_outcome(prior, names, costs, risks, sensors, epsilon)
        verify_frontier_evaluation(all_signals, prior, costs, risks, sensors)
        perfect_sensor = InspectionSensor(
            "free_full_state", 0.0,
            tuple(tuple(float(y == z) for z in range(len(prior))) for y in range(len(prior))),
        )
        perfect = frontier_outcome(prior, names, costs, risks, (perfect_sensor,), epsilon)
        verify_frontier_evaluation(perfect, prior, costs, risks, (perfect_sensor,))

        no_det = None if no_info.deterministic is None else evaluate_policy(
            no_info.deterministic.policy, prior, costs, risks, (),)
        no_rand = evaluate_root_mixture(no_info.randomized_policy_mixture, prior, costs, risks, ())
        single_det_rows = [evaluate_policy(x.deterministic.policy, prior, costs, risks, (s,))
                           if x.deterministic is not None else None
                           for x, s in zip(singles, sensors)]
        single_rand_rows = [evaluate_root_mixture(x.randomized_policy_mixture, prior, costs, risks, (s,))
                            for x, s in zip(singles, sensors)]
        best_single_det = min((x for x in single_det_rows if x is not None),
                              key=lambda x: x[0] + x[1], default=None)
        best_single_rand = min((x for x in single_rand_rows if x is not None),
                               key=lambda x: (math.inf if x is None else x[0] + x[1]), default=None)
        all_det = (evaluate_policy(all_signals.deterministic.policy, prior, costs, risks, sensors)
                   if all_signals.deterministic is not None else None)
        all_rand = evaluate_root_mixture(all_signals.randomized_policy_mixture, prior,
                                         costs, risks, sensors)
        pi_det = (evaluate_policy(perfect.deterministic.policy, prior, costs, risks, (perfect_sensor,))
                  if perfect.deterministic is not None else None)
        pi_rand = evaluate_root_mixture(perfect.randomized_policy_mixture, prior,
                                        costs, risks, (perfect_sensor,))

        def total(metrics):
            return None if metrics is None else metrics[0] + metrics[1]
        no_det_total = total(no_det)
        no_rand_total = total(no_rand)
        row = {
            "cell_id": cell_id, "pattern": pattern, "deadline": deadline,
            "p_site_degraded": p_site, "site_degradation_correlation": corr,
            "p_network_degraded": p_network, "sensor_accuracy": accuracy,
            "sensor_fee_each": fee, "chance_limit": epsilon,
            "raw_schedule_actions": len(matrices.action_names),
            "unique_cost_risk_profiles": len(reps),
            "no_info_det_total": no_det_total,
            "no_info_det_risk": None if no_det is None else no_det[2],
            "no_info_rand_total": no_rand_total,
            "no_info_rand_risk": None if no_rand is None else no_rand[2],
            "best_single_det_total": total(best_single_det),
            "best_single_det_risk": None if best_single_det is None else best_single_det[2],
            "best_single_rand_total": total(best_single_rand),
            "best_single_rand_risk": None if best_single_rand is None else best_single_rand[2],
            "all_sensor_det_total": total(all_det),
            "all_sensor_det_risk": None if all_det is None else all_det[2],
            "all_sensor_det_fee": None if all_det is None else all_det[1],
            "all_sensor_rand_total": total(all_rand),
            "all_sensor_rand_risk": None if all_rand is None else all_rand[2],
            "all_sensor_rand_fee": None if all_rand is None else all_rand[1],
            "perfect_det_total": total(pi_det),
            "perfect_det_risk": None if pi_det is None else pi_det[2],
            "perfect_rand_total": total(pi_rand),
            "perfect_rand_risk": None if pi_rand is None else pi_rand[2],
            "det_joint_gain_over_single": (None if all_det is None or best_single_det is None
                                           else best_single_det[0] + best_single_det[1] - all_det[0] - all_det[1]),
            "rand_joint_gain_over_single": (None if all_rand is None or best_single_rand is None
                                            else best_single_rand[0] + best_single_rand[1] - all_rand[0] - all_rand[1]),
            "det_net_voi_vs_no_info": (None if all_det is None or no_det is None
                                       else no_det[0] + no_det[1] - all_det[0] - all_det[1]),
            "rand_net_voi_vs_no_info": (None if all_rand is None or no_rand is None
                                        else no_rand[0] + no_rand[1] - all_rand[0] - all_rand[1]),
            "det_pi_value_over_no_info": (None if pi_det is None or no_det is None
                                          else no_det[0] + no_det[1] - pi_det[0] - pi_det[1]),
            "rand_pi_value_over_no_info": (None if pi_rand is None or no_rand is None
                                           else no_rand[0] + no_rand[1] - pi_rand[0] - pi_rand[1]),
            "frontier_size_all_sensors": len(all_signals.frontier),
            "expanded_information_states_all_sensors": all_signals.expanded_information_states,
            "cell_runtime_seconds": time.perf_counter() - cell_start,
        }
        rows.append(row)
        with rows_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, sort_keys=True) + "\n")
        if cell_id % 8 == 7:
            print(f"completed {cell_id + 1}/{len(cells)}; wall={time.perf_counter()-start:.1f}s; cpu={time.process_time()-cpu_start:.1f}s", flush=True)
    elapsed = time.perf_counter() - start
    cpu_elapsed = time.process_time() - cpu_start
    columns = list(rows[0])
    with (output_dir / "results.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    def count_positive(col):
        return sum(value is not None and value > 1e-12 for value in (r[col] for r in rows))
    metadata = {
        "experiment_id": cfg["experiment_id"], "evidence_class": cfg["evidence_label"],
        "chance_limit": epsilon, "chance_limit_provenance": cfg["chance_limit_provenance"],
        "source_revision": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                           check=True, capture_output=True, text=True).stdout.strip(),
        "working_tree_dirty_at_run": bool(subprocess.run(["git", "status", "--porcelain"],
                                                          cwd=ROOT, check=True,
                                                          capture_output=True, text=True).stdout.strip()),
        "config_sha256": sha256(cfg_path), "base_instance_config_sha256": sha256(base_path),
        "model_sha256": sha256(ROOT / "src/finagentops/simulation/joint_resource_voi.py"),
        "oracle_sha256": sha256(ROOT / "src/finagentops/simulation/pandora_frontier.py"),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "processed_cells": len(rows), "registered_cells": len(list(itertools.product(
            design["patterns"], design["deadlines"], design["site_degradation_probability"],
            design["site_degradation_correlation"], design["network_degradation_probability"],
            design["binary_sensor_accuracy"], design["inspection_fee"]))),
        "runtime_wall_seconds": elapsed, "runtime_cpu_seconds": cpu_elapsed,
        "cpu_budget_minutes": cfg["cpu_budget_minutes"],
        "positive_deterministic_joint_gain_over_single_cells": count_positive("det_joint_gain_over_single"),
        "positive_randomized_joint_gain_over_single_cells": count_positive("rand_joint_gain_over_single"),
        "positive_deterministic_net_voi_cells": count_positive("det_net_voi_vs_no_info"),
        "positive_randomized_net_voi_cells": count_positive("rand_net_voi_vs_no_info"),
        "all_cells_processed": len(rows) == 384,
        "partial_rows_sha256": sha256(rows_path),
        "csv_sha256": sha256(output_dir / "results.csv"),
    }
    (output_dir / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
