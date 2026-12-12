#!/usr/bin/env python3
"""Run the registered exact finite-model provisioning sensitivity."""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from finagentops.simulation.joint_resource_voi import (  # noqa: E402
    _terminal, binary_factor_sensors, enumerate_actions, evaluate_policy,
    solve_exact_adaptive, solve_nonadaptive_subset,
)
from run_joint_resource_opportunity_screen import _problem  # noqa: E402


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def policy_cost_components(policy, prior, matrices, sensors):
    values = {}
    for index, name in enumerate(matrices.cost_component_names):
        metrics = evaluate_policy(policy, prior, matrices.cost_components[index], sensors)
        values[name] = metrics.operating_cost
    return values


def policy_row(prefix, metrics, policy, baseline_action, matrices, prior, sensors):
    action_probabilities = metrics.terminal_action_probabilities
    baseline_route = matrices.placements[baseline_action]
    baseline_slots = matrices.provisioned_slots[baseline_action]
    placement_switch = math.fsum(
        p for p, route in zip(action_probabilities, matrices.placements)
        if route != baseline_route
    )
    provisioning_switch = math.fsum(
        p for p, slots in zip(action_probabilities, matrices.provisioned_slots)
        if slots != baseline_slots
    )
    components = policy_cost_components(policy, prior, matrices, sensors)
    return {
        f"{prefix}_cost": metrics.total_cost,
        f"{prefix}_operating_cost": metrics.operating_cost,
        f"{prefix}_inspection_cost": metrics.inspection_cost,
        f"{prefix}_risk": metrics.violation_probability,
        f"{prefix}_inspections": metrics.expected_inspections,
        f"{prefix}_placement_switch": placement_switch,
        f"{prefix}_provision_switch": provisioning_switch,
        f"{prefix}_expected_slots": [
            math.fsum(p * slots[i] for p, slots in zip(action_probabilities,
                                                       matrices.provisioned_slots))
            for i in range(len(matrices.provisioned_slots[0]))
        ],
        **{f"{prefix}_{name}_cost": value for name, value in components.items()},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/joint_resource_voi/provisioning_screen_20261212.json")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--max-cpu-minutes", type=float, default=10.0)
    parser.add_argument("--max-cells", type=int, default=None,
                        help="optional prefix cap for a labeled validation/pilot run")
    args = parser.parse_args()
    config_path = (ROOT / args.config).resolve()
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    base_path = (ROOT / cfg["base_instance_config"]).resolve()
    base_cfg = json.loads(base_path.read_text(encoding="utf-8"))
    output = Path(args.output_dir)
    if not output.is_absolute():
        output = ROOT / output
    output.mkdir(parents=True, exist_ok=False)

    design = base_cfg["design"]
    base_cells = list(itertools.product(
        design["patterns"], design["deadlines"],
        design["site_degradation_probability"], design["site_degradation_correlation"],
        design["network_degradation_probability"], design["binary_sensor_accuracy"],
        design["inspection_fee"],
    ))
    if len(base_cells) != cfg["registered_base_scenarios"]:
        raise ValueError("base factorial size does not match the locked protocol")
    cells = [(base_id, cell, float(rent))
             for base_id, cell in enumerate(base_cells)
             for rent in cfg["slot_rent_units_per_episode"]]
    if len(cells) != cfg["registered_total_scenarios"]:
        raise ValueError("expanded factorial size does not match the locked protocol")
    if args.max_cells is not None:
        if not 1 <= args.max_cells <= len(cells):
            raise ValueError("max-cells must select a nonempty registered prefix")
        cells = cells[:args.max_cells]

    fields = ["cell_id", "base_cell_id", "pattern", "deadline", "p_site", "correlation",
              "p_network", "accuracy", "inspection_fee", "slot_rent", "base_fixed_one_cost",
              "noinfo_cost", "evpi", "best_single_gross_voi", "best_single_net_voi",
              "adaptive_gross_voi", "adaptive_net_voi", "adaptive_minus_single_net",
              "action_count", "runtime_seconds"]
    for prefix in ("noinfo", "single", "adaptive"):
        fields.extend([f"{prefix}_{field}" for field in (
            "cost", "operating_cost", "inspection_cost", "risk", "inspections",
            "placement_switch", "provision_switch", "expected_slots",
            "activation_cost", "provisioning_cost", "service_cost", "transfer_cost",
            "late_penalty_cost",
        )])
    results_path = output / "results.csv"
    started, cpu_started = time.perf_counter(), time.process_time()
    completed = 0
    with results_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        stream.flush()
        for cell_id, (base_id, cell, rent) in enumerate(cells):
            if (time.process_time() - cpu_started) >= args.max_cpu_minutes * 60:
                break
            pattern, deadline, p_site, corr, p_network, accuracy, fee = cell
            tick = time.perf_counter()
            base_problem = _problem(base_cfg, pattern, deadline, p_site, corr, p_network)
            sites = tuple(replace(site, slots=2, provisioning_cost_per_slot=rent)
                          for site in base_problem.sites)
            problem = replace(base_problem, sites=sites, choose_provisioning=True)
            matrices = enumerate_actions(problem)
            prior = tuple(world.probability for world in problem.worlds)
            sensors = binary_factor_sensors(problem.worlds, accuracy, fee)
            baseline_action = _terminal(prior, matrices.costs).action_index
            no_policy = _terminal(prior, matrices.costs)
            single_policy = solve_nonadaptive_subset(prior, matrices.costs, sensors,
                                                       max_sensors=1)
            adaptive_policy = solve_exact_adaptive(prior, matrices.costs, sensors)
            no = evaluate_policy(no_policy, prior, matrices.costs, sensors,
                                 matrices.violations, baseline_action,
                                 matrices.placements)
            single = evaluate_policy(single_policy, prior, matrices.costs, sensors,
                                     matrices.violations, baseline_action,
                                     matrices.placements)
            adaptive = evaluate_policy(adaptive_policy, prior, matrices.costs, sensors,
                                       matrices.violations, baseline_action,
                                       matrices.placements)
            # The fixed-one reference uses the same slot rent and base economics.
            fixed_one_problem = replace(
                problem,
                sites=tuple(replace(site, slots=1) for site in problem.sites),
            )
            fixed_one = enumerate_actions(fixed_one_problem)
            fixed_action = _terminal(prior, fixed_one.costs).action_index
            fixed_one_cost = math.fsum(prior[z] * fixed_one.costs[fixed_action][z]
                                       for z in range(len(prior)))
            perfect_cost = math.fsum(
                world.probability * min(matrices.costs[a][z]
                                        for a in range(len(matrices.action_names)))
                for z, world in enumerate(problem.worlds)
            )
            row = {
                "cell_id": cell_id, "base_cell_id": base_id, "pattern": pattern,
                "deadline": deadline, "p_site": p_site, "correlation": corr,
                "p_network": p_network, "accuracy": accuracy, "inspection_fee": fee,
                "slot_rent": rent, "base_fixed_one_cost": fixed_one_cost,
                "noinfo_cost": no.total_cost,
                "evpi": no.operating_cost - perfect_cost,
                "best_single_gross_voi": no.operating_cost - single.operating_cost,
                "best_single_net_voi": no.total_cost - single.total_cost,
                "adaptive_gross_voi": no.operating_cost - adaptive.operating_cost,
                "adaptive_net_voi": no.total_cost - adaptive.total_cost,
                "adaptive_minus_single_net": single.total_cost - adaptive.total_cost,
                "action_count": len(matrices.action_names),
                "runtime_seconds": time.perf_counter() - tick,
            }
            row.update(policy_row("noinfo", no, no_policy, baseline_action,
                                  matrices, prior, sensors))
            row.update(policy_row("single", single, single_policy, baseline_action,
                                  matrices, prior, sensors))
            row.update(policy_row("adaptive", adaptive, adaptive_policy, baseline_action,
                                  matrices, prior, sensors))
            for key, value in row.items():
                if isinstance(value, list):
                    row[key] = json.dumps(value, separators=(",", ":"))
            writer.writerow(row)
            stream.flush()
            completed += 1

    metadata = {
        "experiment_id": cfg["experiment_id"],
        "evidence_class": cfg["evidence_class"],
        "interpretation": "Synthetic exact finite route/list-schedule model only; no measured cloud prices or calibrated inference.",
        "config": str(config_path.relative_to(ROOT)),
        "config_sha256": digest(config_path),
        "base_config": str(base_path.relative_to(ROOT)),
        "base_config_sha256": digest(base_path),
        "runner_sha256": digest(Path(__file__).resolve()),
        "source_sha256": digest(ROOT / "src/finagentops/simulation/joint_resource_voi.py"),
        "registered_cells": cfg["registered_total_scenarios"],
        "requested_cells": len(cells),
        "completed_cells": completed,
        "status": "complete" if completed == len(cells) else "partial_cpu_budget",
        "elapsed_wall_seconds": time.perf_counter() - started,
        "elapsed_cpu_seconds": time.process_time() - cpu_started,
        "max_cpu_minutes": args.max_cpu_minutes,
        "fixed_one_reference_includes_slot_rent": True,
        "policy_class": cfg["policy_classes"],
    }
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n",
                                           encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    return 0 if completed == len(cells) else 2


if __name__ == "__main__":
    raise SystemExit(main())
