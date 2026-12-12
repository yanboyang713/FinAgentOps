#!/usr/bin/env python3
"""Evaluate all registered sensor subsets on JOINT-PROV-CHANCE-01 inputs."""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
import signal
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from finagentops.simulation.joint_resource_voi import (  # noqa: E402
    binary_factor_sensors, enumerate_actions, objective_profile_representatives,
)
from finagentops.simulation.pandora_frontier import InspectionSensor  # noqa: E402
from run_joint_resource_opportunity_screen import _problem  # noqa: E402
from run_joint_resource_chance_screen import (  # noqa: E402
    evaluate_policy, evaluate_root_mixture, frontier_outcome,
    verify_frontier_evaluation,
)


class ScenarioTimeout(Exception):
    pass


def _alarm_handler(signum, frame):
    raise ScenarioTimeout("per-scenario wall-time limit reached")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate_subset(prior, names, costs, risks, sensors, epsilon, policy_class):
    result = frontier_outcome(prior, names, costs, risks, sensors, epsilon)
    verify_frontier_evaluation(result, prior, costs, risks, sensors)
    if policy_class == "deterministic":
        if result.deterministic is None:
            return None
        return evaluate_policy(result.deterministic.policy, prior, costs, risks, sensors)
    return evaluate_root_mixture(result.randomized_policy_mixture,
                                 prior, costs, risks, sensors)


def evaluate_scenario(base, params, rent, epsilon):
    pattern, deadline, p_site, corr, p_network, accuracy, fee = params
    problem = _problem(base, pattern, deadline, p_site, corr, p_network)
    problem = replace(
        problem,
        sites=tuple(replace(site, slots=2, provisioning_cost_per_slot=rent)
                    for site in problem.sites),
        choose_provisioning=True,
    )
    matrices = enumerate_actions(problem)
    reps = objective_profile_representatives(matrices.costs, matrices.violations)
    names = tuple(matrices.action_names[index] for index in reps)
    costs = tuple(matrices.costs[index] for index in reps)
    risks = tuple(matrices.violations[index] for index in reps)
    prior = tuple(world.probability for world in problem.worlds)
    sensors = tuple(InspectionSensor(sensor.name, sensor.fee, sensor.likelihood)
                    for sensor in binary_factor_sensors(problem.worlds, accuracy, fee))
    if tuple(sensor.name for sensor in sensors) != (
            "site0_compute", "site1_compute", "network"):
        raise ValueError("sensor identity/order differs from locked protocol")

    subsets = []
    for size in range(len(sensors) + 1):
        subsets.extend(itertools.combinations(range(len(sensors)), size))
    rows = []
    for policy_class in ("deterministic", "root_randomized"):
        for subset in subsets:
            chosen = tuple(sensors[index] for index in subset)
            metrics = evaluate_subset(prior, names, costs, risks, chosen,
                                      epsilon, policy_class)
            rows.append({
                "pattern": pattern,
                "deadline": deadline,
                "p_site": p_site,
                "correlation": corr,
                "p_network": p_network,
                "accuracy": accuracy,
                "inspection_fee_each": fee,
                "slot_rent": rent,
                "chance_limit": epsilon,
                "policy_class": policy_class,
                "sensor_subset": "+".join(sensor.name for sensor in chosen) or "none",
                "sensor_count": len(chosen),
                "feasible": metrics is not None,
                "operating_cost": None if metrics is None else metrics[0],
                "inspection_cost": None if metrics is None else metrics[1],
                "total_cost": None if metrics is None else metrics[0] + metrics[1],
                "violation_probability": None if metrics is None else metrics[2],
                "runtime_seconds": None,
            })
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/joint_resource_voi/provisioning_sensor_subsets_20261212.json")
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    config_path = (ROOT / args.config).resolve()
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    source_path = (ROOT / cfg["source_protocol"]).resolve()
    source = json.loads(source_path.read_text(encoding="utf-8"))
    base_path = (ROOT / source["base_instance_config"]).resolve()
    base = json.loads(base_path.read_text(encoding="utf-8"))
    output = Path(args.output_dir)
    if not output.is_absolute():
        output = ROOT / output
    output.mkdir(parents=True, exist_ok=False)

    design = base["design"]
    grid = list(itertools.product(
        design["patterns"], design["deadlines"],
        design["site_degradation_probability"],
        design["site_degradation_correlation"],
        design["network_degradation_probability"],
        design["binary_sensor_accuracy"], design["inspection_fee"],
    ))
    if len(grid) != cfg["registered_cells"]:
        raise ValueError("registered factorial size mismatch")
    budget_seconds = cfg["limits"]["cpu_budget_minutes"] * 60
    per_cell = cfg["limits"]["per_scenario_wall_seconds"]
    started_wall, started_cpu = time.perf_counter(), time.process_time()
    completed, timed_out = 0, None
    prior_handler = signal.signal(signal.SIGALRM, _alarm_handler)
    result_path = output / "results.jsonl"
    fieldnames = [
        "cell_id", "pattern", "deadline", "p_site", "correlation",
        "p_network", "accuracy", "inspection_fee_each", "slot_rent",
        "chance_limit", "policy_class", "sensor_subset", "sensor_count",
        "feasible", "operating_cost", "inspection_cost", "total_cost",
        "violation_probability", "runtime_seconds",
    ]
    try:
        with result_path.open("w", encoding="utf-8") as jsonl, \
                (output / "results.csv").open("w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            for cell_id, params in enumerate(grid):
                if time.process_time() - started_cpu >= budget_seconds:
                    break
                one_started = time.perf_counter()
                signal.alarm(per_cell)
                try:
                    rows = evaluate_scenario(
                        base, params, cfg["slot_rent_units_per_slot_episode"],
                        cfg["chance_limit"],
                    )
                except ScenarioTimeout:
                    timed_out = cell_id
                    break
                finally:
                    signal.alarm(0)
                elapsed = time.perf_counter() - one_started
                for row in rows:
                    row["cell_id"] = cell_id
                    row["runtime_seconds"] = elapsed
                    writer.writerow(row)
                    jsonl.write(json.dumps(row, sort_keys=True) + "\n")
                csvfile.flush()
                jsonl.flush()
                completed += 1
                if completed % 16 == 0:
                    print(f"completed {completed}/{len(grid)} scenarios; "
                          f"cpu={time.process_time()-started_cpu:.1f}s", flush=True)
    finally:
        signal.signal(signal.SIGALRM, prior_handler)

    metadata = {
        "experiment_id": cfg["experiment_id"],
        "evidence_class": cfg["evidence_class"],
        "config": str(config_path.relative_to(ROOT)),
        "config_sha256": sha256(config_path),
        "source_protocol": str(source_path.relative_to(ROOT)),
        "source_protocol_sha256": sha256(source_path),
        "base_config": str(base_path.relative_to(ROOT)),
        "base_config_sha256": sha256(base_path),
        "model_sha256": sha256(ROOT / "src/finagentops/simulation/joint_resource_voi.py"),
        "frontier_sha256": sha256(ROOT / "src/finagentops/simulation/pandora_frontier.py"),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "source_revision": __import__("subprocess").check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "working_tree_dirty_at_run": bool(__import__("subprocess").check_output(
            ["git", "status", "--porcelain"], cwd=ROOT, text=True).strip()),
        "registered_scenarios": len(grid),
        "subset_rows_per_scenario": 16,
        "completed_scenarios": completed,
        "completed_rows": completed * 16,
        "timed_out_scenario": timed_out,
        "status": "complete" if completed == len(grid) else "partial",
        "runtime_wall_seconds": time.perf_counter() - started_wall,
        "runtime_cpu_seconds": time.process_time() - started_cpu,
        "cpu_budget_minutes": cfg["limits"]["cpu_budget_minutes"],
        "per_scenario_wall_seconds": per_cell,
        "results_csv_sha256": sha256(output / "results.csv"),
        "results_jsonl_sha256": sha256(result_path),
    }
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n",
                                          encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    return 0 if metadata["status"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
