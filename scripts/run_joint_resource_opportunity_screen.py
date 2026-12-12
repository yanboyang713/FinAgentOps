#!/usr/bin/env python3
"""Run the preregistered small exact shared-capacity VOI design grid."""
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

from finagentops.simulation.joint_resource_voi import (  # noqa: E402
    ResourceProblem, Site, Task, binary_factor_sensors, correlated_binary_site_prior,
    enumerate_actions, evaluate_policy, expected_sensor_usage, fixed_order_policy,
    summarize_opportunity,
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _problem(config: dict, pattern: str, deadline: float, p_site: float,
             correlation: float, p_network: float):
    work = float(config["workload"]["task_work_units"])
    tasks = tuple(Task(f"w{w}_t{t}", f"w{w}", work)
                  for w in range(2) for t in range(2))
    transfer = float(config["workload"]["cross_site_transfer_units_per_edge"])
    if pattern == "two_chains":
        edges = (("w0_t0", "w0_t1", transfer), ("w1_t0", "w1_t1", transfer))
    elif pattern == "independent_tasks":
        edges = ()
    else:
        raise ValueError(f"unknown DAG pattern: {pattern}")
    site_cfg = config["sites"]
    sites = tuple(Site(x["name"], int(x["slots"]),
                       float(x["throughput_work_units_per_second"]),
                       float(x["operating_cost_units_per_second"]),
                       float(x["activation_cost_units_per_episode"])) for x in site_cfg)
    degraded = tuple(float(x["degraded_throughput_multiplier"]) for x in site_cfg)
    if len(sites) != 2:
        raise ValueError("registered screen expects two sites")
    worlds = correlated_binary_site_prior(
        p_site, correlation, p_network,
        site_throughput=(1.0, degraded[0]),
        network_multiplier=(1.0, float(config["network"]["degraded_bandwidth_multiplier"])),
    )
    # The initial design uses the same degraded multiplier at each site.
    if not math.isclose(degraded[0], degraded[1]):
        raise ValueError("site degradation multipliers must match for this registered prior helper")
    deadlines = (("w0", deadline), ("w1", deadline))
    penalties = tuple((f"w{w}", float(config["workload"]["workflow_late_penalty"]))
                      for w in range(2))
    network = config["network"]
    problem = ResourceProblem(
        tasks=tasks, edges=edges, deadlines=deadlines, late_penalties=penalties,
        sites=sites, worlds=worlds,
        base_network_bandwidth=float(network["base_bandwidth_transfer_units_per_second"]),
        base_network_latency=float(network["base_latency_seconds_per_cross_site_edge"]),
        transfer_cost_per_unit=float(network["transfer_cost_units_per_data_unit"]),
    )
    return problem


def independent_placement_baseline(problem: ResourceProblem, matrices,
                                   action_groups: tuple[tuple[int, ...], ...]) -> tuple[float, int]:
    """Choose each workflow route in isolation, then execute the joint routes.

    The final execution is evaluated on the same shared finite-slot scheduler
    as every other policy. Only the route choices ignore the other workflow.
    """
    prior = tuple(world.probability for world in problem.worlds)
    task_ids = tuple(task.task_id for task in problem.tasks)
    selected: dict[str, int] = {}
    workflow_ids = tuple(sorted({task.workflow_id for task in problem.tasks}))
    for workflow_id in workflow_ids:
        tasks = tuple(task for task in problem.tasks if task.workflow_id == workflow_id)
        ids = {task.task_id for task in tasks}
        sub = replace(
            problem,
            tasks=tasks,
            edges=tuple(edge for edge in problem.edges if edge[0] in ids and edge[1] in ids),
            deadlines=tuple(item for item in problem.deadlines if item[0] == workflow_id),
            late_penalties=tuple(item for item in problem.late_penalties if item[0] == workflow_id),
        )
        submatrices = enumerate_actions(sub)
        submeans = [math.fsum(prior[z] * submatrices.costs[a][z] for z in range(len(prior)))
                    for a in range(len(submatrices.action_names))]
        chosen = min(range(len(submeans)), key=lambda a: (submeans[a], a))
        for task_index, task in enumerate(tasks):
            selected[task.task_id] = submatrices.placements[chosen][task_index]
    joint_route = tuple(selected[task_id] for task_id in task_ids)
    eligible = [a for a, group in enumerate(action_groups) if group == joint_route]
    if not eligible:
        raise AssertionError("independent route must be in the joint action space")
    means = [math.fsum(prior[z] * matrices.costs[a][z] for z in range(len(prior)))
             for a in eligible]
    best = min(range(len(eligible)), key=lambda k: (means[k], eligible[k]))
    return means[best], eligible[best]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/joint_resource_voi/opportunity_screen_20261212.json")
    parser.add_argument("--output-dir", default=None,
                        help="unique result directory (defaults to the registered directory)")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    config_path = (ROOT / args.config).resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    output_dir = Path(args.output_dir) if args.output_dir else ROOT / "results/joint_resource_voi_20261212/opportunity_screen_dev_v1"
    if not output_dir.is_absolute():
        output_dir = ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=False)
    design = config["design"]
    cells = list(itertools.product(
        design["patterns"], design["deadlines"],
        design["site_degradation_probability"], design["site_degradation_correlation"],
        design["network_degradation_probability"], design["binary_sensor_accuracy"],
        design["inspection_fee"],
    ))
    if len(cells) != config["max_cells"]:
        raise ValueError(f"registered cell count {config['max_cells']} != generated {len(cells)}")
    limits = config["limits"]
    if (len(config["sites"]) > limits["max_sites"]
            or len(config["workload"]) < 1):
        raise ValueError("configuration exceeds registered infrastructure limits")
    rows = []
    start = time.perf_counter()
    cpu_start = time.process_time()
    for cell_id, cell in enumerate(cells):
        pattern, deadline, p_site, corr, p_network, accuracy, fee = cell
        cell_start = time.perf_counter()
        problem = _problem(config, pattern, deadline, p_site, corr, p_network)
        matrices = enumerate_actions(problem)
        if len(matrices.placements) > limits["max_task_site_placements"] * limits["max_topological_priorities"]:
            raise ValueError("generated action count exceeds registered exact cap")
        prior = tuple(world.probability for world in problem.worlds)
        sensors = binary_factor_sensors(problem.worlds, accuracy, fee)
        summary = summarize_opportunity(
            prior, matrices.costs, sensors, matrices.violations,
            action_groups=matrices.placements,
        )
        independent_cost, independent_action = independent_placement_baseline(
            problem, matrices, matrices.placements)
        best_single = summary.best_single
        greedy = summary.greedy_sequential
        nonadaptive = summary.best_nonadaptive_subset
        adaptive = summary.exact_adaptive
        exact_sensor_use = expected_sensor_usage(adaptive.policy, prior, sensors)
        forced_sensor_values = []
        for sensor_index, sensor in enumerate(sensors):
            forced_policy = fixed_order_policy((sensor_index,), prior, matrices.costs, sensors)
            forced_metrics = evaluate_policy(
                forced_policy, prior, matrices.costs, sensors, matrices.violations,
                summary.no_information.policy.action_index, matrices.placements,
            )
            forced_gross = summary.no_information.operating_cost - forced_metrics.operating_cost
            forced_sensor_values.append((forced_gross, forced_gross - forced_metrics.inspection_cost,
                                         forced_metrics.placement_switch_probability,
                                         forced_metrics.violation_probability))
        rows.append({
            "cell_id": cell_id,
            "pattern": pattern,
            "deadline": deadline,
            "p_site_degraded": p_site,
            "site_degradation_correlation": corr,
            "p_network_degraded": p_network,
            "sensor_accuracy": accuracy,
            "sensor_fee_each": fee,
            "world_count": len(problem.worlds),
            "placement_count": len(set(matrices.placements)),
            "schedule_action_count": len(matrices.action_names),
            "no_info_operating_cost": summary.no_information.operating_cost,
            "no_info_violation_probability": summary.no_information.violation_probability,
            "independent_placement_operating_cost": independent_cost,
            "coordination_gain": independent_cost - summary.no_information.operating_cost,
            "perfect_information_cost": summary.perfect_information_cost,
            "evpi": summary.evpi,
            "best_single_total_cost": best_single.total_cost,
            "best_single_gross_voi": summary.no_information.operating_cost - best_single.operating_cost,
            "best_single_net_voi": summary.no_information.total_cost - best_single.total_cost,
            "best_single_fee_expected": best_single.inspection_cost,
            "best_single_expected_inspections": best_single.expected_inspections,
            "best_single_violation_probability": best_single.violation_probability,
            "best_single_placement_switch_probability": best_single.placement_switch_probability,
            "greedy_total_cost": greedy.total_cost,
            "greedy_inspection_cost": greedy.inspection_cost,
            "greedy_expected_inspections": greedy.expected_inspections,
            "greedy_violation_probability": greedy.violation_probability,
            "nonadaptive_total_cost": nonadaptive.total_cost,
            "nonadaptive_inspection_cost": nonadaptive.inspection_cost,
            "exact_adaptive_total_cost": adaptive.total_cost,
            "exact_adaptive_gross_voi": summary.no_information.operating_cost - adaptive.operating_cost,
            "exact_adaptive_net_voi": summary.no_information.total_cost - adaptive.total_cost,
            "exact_adaptive_inspection_cost": adaptive.inspection_cost,
            "exact_adaptive_expected_inspections": adaptive.expected_inspections,
            "exact_adaptive_violation_probability": adaptive.violation_probability,
            "exact_adaptive_placement_switch_probability": adaptive.placement_switch_probability,
            "p_acquire_site0_sensor": exact_sensor_use[0],
            "p_acquire_site1_sensor": exact_sensor_use[1],
            "p_acquire_network_sensor": exact_sensor_use[2],
            "site0_forced_gross_voi": forced_sensor_values[0][0],
            "site0_forced_net_voi": forced_sensor_values[0][1],
            "site0_forced_placement_switch": forced_sensor_values[0][2],
            "site0_forced_violation_probability": forced_sensor_values[0][3],
            "site1_forced_gross_voi": forced_sensor_values[1][0],
            "site1_forced_net_voi": forced_sensor_values[1][1],
            "site1_forced_placement_switch": forced_sensor_values[1][2],
            "site1_forced_violation_probability": forced_sensor_values[1][3],
            "network_forced_gross_voi": forced_sensor_values[2][0],
            "network_forced_net_voi": forced_sensor_values[2][1],
            "network_forced_placement_switch": forced_sensor_values[2][2],
            "network_forced_violation_probability": forced_sensor_values[2][3],
            "multi_sensor_gain_over_single": best_single.total_cost - adaptive.total_cost,
            "adaptivity_gain_over_best_nonadaptive": nonadaptive.total_cost - adaptive.total_cost,
            "screen_evpi_covers_fee": summary.evpi > fee + 1e-12,
            "positive_net_information_value": summary.no_information.total_cost - adaptive.total_cost > 1e-12,
            "independent_baseline_action_index": independent_action,
            "cell_runtime_seconds": time.perf_counter() - cell_start,
        })
        if cell_id % 32 == 31:
            print(f"completed {cell_id + 1}/{len(cells)} cells", flush=True)
    elapsed = time.perf_counter() - start
    cpu_elapsed = time.process_time() - cpu_start
    csv_path = output_dir / "results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    net_values = [row["exact_adaptive_net_voi"] for row in rows]
    metadata = {
        "experiment_id": config["experiment_id"],
        "evidence_class": "exploratory synthetic exact finite-state stress-test grid",
        "config_path": str(config_path.relative_to(ROOT)),
        "config_sha256": sha256(config_path),
        "source_revision": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                           check=True, capture_output=True, text=True).stdout.strip(),
        "working_tree_dirty_at_run": bool(subprocess.run(
            ["git", "status", "--porcelain"], cwd=ROOT, check=True,
            capture_output=True, text=True).stdout.strip()),
        "module_sha256": sha256(ROOT / "src/finagentops/simulation/joint_resource_voi.py"),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "grid_cell_count": len(rows),
        "seed_recorded_but_no_random_sampling": config["seed"],
        "runtime_wall_seconds": elapsed,
        "runtime_cpu_seconds": cpu_elapsed,
        "cpu_budget_minutes": limits["cpu_budget_minutes"],
        "wall_budget_minutes": limits["wall_budget_minutes"],
        "minimum_exact_net_voi": min(net_values),
        "maximum_exact_net_voi": max(net_values),
        "positive_exact_net_voi_cells": sum(value > 1e-12 for value in net_values),
        "zero_or_negative_exact_net_voi_cells": sum(value <= 1e-12 for value in net_values),
        "cells_evpi_covers_sensor_fee": sum(row["screen_evpi_covers_fee"] for row in rows),
        "cells_with_positive_multi_sensor_gain_over_single": sum(
            row["multi_sensor_gain_over_single"] > 1e-12 for row in rows),
        "cells_with_positive_adaptivity_gain_over_nonadaptive": sum(
            row["adaptivity_gain_over_best_nonadaptive"] > 1e-12 for row in rows),
        "result_csv_sha256": sha256(csv_path),
        "parameter_provenance": config["evidence_labels"],
        "interpretation_limit": "No measured/provider-calibrated savings, external workload generalization, or algorithmic novelty is established by this synthetic design grid.",
    }
    (output_dir / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
