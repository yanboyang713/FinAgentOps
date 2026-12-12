#!/usr/bin/env python3
"""Run exact shared-chance policies on priced finite-capacity actions."""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
import signal
import subprocess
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


class CellTimeout(Exception):
    pass


def _alarm_handler(signum, frame):
    raise CellTimeout("per-cell wall-time limit reached")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def policy_total(metrics):
    return None if metrics is None else metrics[0] + metrics[1]


def expected_slots(metrics, slot_profiles, n_sites):
    if metrics is None:
        return None
    mass = metrics[4]
    return [math.fsum(probability * slot_profiles[action][site]
                      for action, probability in mass.items())
            for site in range(n_sites)]


def switch_probability(metrics, baseline, groups):
    if metrics is None or baseline is None:
        return None
    base_mass = baseline[4]
    base_actions = [action for action, probability in base_mass.items()
                    if probability > 1e-10]
    if len(base_actions) != 1:
        return None
    base_group = groups[base_actions[0]]
    return math.fsum(probability for action, probability in metrics[4].items()
                     if groups[action] != base_group)


def run_cell(base, params, rent, epsilon):
    pattern, deadline, p_site, corr, p_network, accuracy, fee = params
    problem = _problem(base, pattern, deadline, p_site, corr, p_network)
    sites = tuple(replace(site, slots=2, provisioning_cost_per_slot=rent)
                  for site in problem.sites)
    problem = replace(problem, sites=sites, choose_provisioning=True)
    matrices = enumerate_actions(problem)
    prior = tuple(world.probability for world in problem.worlds)
    sensors_raw = binary_factor_sensors(problem.worlds, accuracy, fee)
    representatives = objective_profile_representatives(matrices.costs, matrices.violations)
    names = tuple(matrices.action_names[i] for i in representatives)
    route_profiles = tuple(matrices.placements[i] for i in representatives)
    slot_profiles = tuple(matrices.provisioned_slots[i] for i in representatives)
    costs = tuple(matrices.costs[i] for i in representatives)
    risks = tuple(matrices.violations[i] for i in representatives)
    sensors = tuple(InspectionSensor(s.name, s.fee, s.likelihood) for s in sensors_raw)

    no_info = frontier_outcome(prior, names, costs, risks, (), epsilon)
    verify_frontier_evaluation(no_info, prior, costs, risks, ())
    singles = []
    for sensor in sensors:
        result = frontier_outcome(prior, names, costs, risks, (sensor,), epsilon)
        verify_frontier_evaluation(result, prior, costs, risks, (sensor,))
        singles.append(result)
    all_sensors = frontier_outcome(prior, names, costs, risks, sensors, epsilon)
    verify_frontier_evaluation(all_sensors, prior, costs, risks, sensors)
    perfect_sensor = InspectionSensor(
        "free_full_state", 0.0,
        tuple(tuple(float(y == z) for z in range(len(prior))) for y in range(len(prior))),
    )
    perfect = frontier_outcome(prior, names, costs, risks, (perfect_sensor,), epsilon)
    verify_frontier_evaluation(perfect, prior, costs, risks, (perfect_sensor,))

    no_det = (None if no_info.deterministic is None else
              evaluate_policy(no_info.deterministic.policy, prior, costs, risks, ()))
    no_rand = evaluate_root_mixture(no_info.randomized_policy_mixture, prior,
                                    costs, risks, ())
    singles_det = [None if result.deterministic is None else evaluate_policy(
        result.deterministic.policy, prior, costs, risks, (sensor,))
        for result, sensor in zip(singles, sensors)]
    singles_rand = [evaluate_root_mixture(result.randomized_policy_mixture,
                                          prior, costs, risks, (sensor,))
                    for result, sensor in zip(singles, sensors)]
    best_single_det = min((x for x in singles_det if x is not None),
                          key=lambda x: x[0] + x[1], default=None)
    best_single_rand = min(
        singles_rand, key=lambda x: math.inf if x is None else x[0] + x[1],
        default=None,
    )
    all_det = (None if all_sensors.deterministic is None else
               evaluate_policy(all_sensors.deterministic.policy, prior,
                               costs, risks, sensors))
    all_rand = evaluate_root_mixture(all_sensors.randomized_policy_mixture,
                                     prior, costs, risks, sensors)
    pi_det = (None if perfect.deterministic is None else evaluate_policy(
        perfect.deterministic.policy, prior, costs, risks, (perfect_sensor,)))
    pi_rand = evaluate_root_mixture(perfect.randomized_policy_mixture,
                                    prior, costs, risks, (perfect_sensor,))

    def net(base_metric, test_metric):
        return (None if base_metric is None or test_metric is None else
                base_metric[0] + base_metric[1] - test_metric[0] - test_metric[1])

    def gross(base_metric, test_metric):
        """Operating-cost reduction before paying for observations."""
        return (None if base_metric is None or test_metric is None else
                base_metric[0] - test_metric[0])

    row = {
        "pattern": pattern, "deadline": deadline, "p_site": p_site,
        "correlation": corr, "p_network": p_network, "accuracy": accuracy,
        "inspection_fee_each": fee, "slot_rent": rent, "chance_limit": epsilon,
        "raw_actions": len(matrices.action_names),
        "unique_cost_risk_profiles": len(representatives),
        "noinfo_det_total": policy_total(no_det),
        "noinfo_det_risk": None if no_det is None else no_det[2],
        "noinfo_rand_total": policy_total(no_rand),
        "noinfo_rand_risk": None if no_rand is None else no_rand[2],
        "best_single_det_total": policy_total(best_single_det),
        "best_single_det_operating": None if best_single_det is None else best_single_det[0],
        "best_single_det_fee": None if best_single_det is None else best_single_det[1],
        "best_single_det_risk": None if best_single_det is None else best_single_det[2],
        "best_single_rand_total": policy_total(best_single_rand),
        "best_single_rand_operating": None if best_single_rand is None else best_single_rand[0],
        "best_single_rand_fee": None if best_single_rand is None else best_single_rand[1],
        "best_single_rand_risk": None if best_single_rand is None else best_single_rand[2],
        "all_sensor_det_total": policy_total(all_det),
        "all_sensor_det_operating": None if all_det is None else all_det[0],
        "all_sensor_det_risk": None if all_det is None else all_det[2],
        "all_sensor_det_fee": None if all_det is None else all_det[1],
        "all_sensor_rand_total": policy_total(all_rand),
        "all_sensor_rand_operating": None if all_rand is None else all_rand[0],
        "all_sensor_rand_risk": None if all_rand is None else all_rand[2],
        "all_sensor_rand_fee": None if all_rand is None else all_rand[1],
        "perfect_det_total": policy_total(pi_det),
        "perfect_det_risk": None if pi_det is None else pi_det[2],
        "perfect_rand_total": policy_total(pi_rand),
        "perfect_rand_risk": None if pi_rand is None else pi_rand[2],
        "det_joint_net_gain_over_single": net(best_single_det, all_det),
        "rand_joint_net_gain_over_single": net(best_single_rand, all_rand),
        "det_best_single_gross_voi": gross(no_det, best_single_det),
        "rand_best_single_gross_voi": gross(no_rand, best_single_rand),
        "det_best_single_net_voi": net(no_det, best_single_det),
        "rand_best_single_net_voi": net(no_rand, best_single_rand),
        "det_all_sensor_gross_voi": gross(no_det, all_det),
        "rand_all_sensor_gross_voi": gross(no_rand, all_rand),
        "det_net_voi_vs_noinfo": net(no_det, all_det),
        "rand_net_voi_vs_noinfo": net(no_rand, all_rand),
        "det_pi_gap_from_noinfo": net(no_det, pi_det),
        "rand_pi_gap_from_noinfo": net(no_rand, pi_rand),
        "all_sensor_frontier_size": len(all_sensors.frontier),
        "all_sensor_information_states": all_sensors.expanded_information_states,
        "all_sensor_max_frontier_size": all_sensors.max_frontier_size,
        "det_single_route_switch_probability": switch_probability(
            best_single_det, no_det, route_profiles),
        "det_single_slot_switch_probability": switch_probability(
            best_single_det, no_det, slot_profiles),
        "det_all_route_switch_probability": switch_probability(
            all_det, no_det, route_profiles),
        "det_all_slot_switch_probability": switch_probability(
            all_det, no_det, slot_profiles),
        "det_noinfo_expected_slots": expected_slots(no_det, slot_profiles, len(problem.sites)),
        "det_single_expected_slots": expected_slots(best_single_det, slot_profiles, len(problem.sites)),
        "det_all_expected_slots": expected_slots(all_det, slot_profiles, len(problem.sites)),
    }
    return row


def pilot_parameters(cfg):
    p = cfg["pilot_cell"]
    return (p["pattern"], p["deadline"], p["site_degradation_probability"],
            p["site_degradation_correlation"], p["network_degradation_probability"],
            p["sensor_accuracy"], p["inspection_fee"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/joint_resource_voi/provisioning_chance_screen_20261212.json")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--pilot", action="store_true",
                        help="run only the predeclared maximum-branching complexity cell")
    args = parser.parse_args()
    config_path = (ROOT / args.config).resolve()
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    base_path = (ROOT / cfg["base_instance_config"]).resolve()
    base = json.loads(base_path.read_text(encoding="utf-8"))
    output = Path(args.output_dir)
    if not output.is_absolute():
        output = ROOT / output
    output.mkdir(parents=True, exist_ok=False)
    design = base["design"]
    grid = list(itertools.product(
        design["patterns"], design["deadlines"],
        design["site_degradation_probability"], design["site_degradation_correlation"],
        design["network_degradation_probability"], design["binary_sensor_accuracy"],
        design["inspection_fee"],
    ))
    if len(grid) != cfg["registered_cells"]:
        raise ValueError("registered factorial size mismatch")
    if args.pilot:
        cells = [("pilot_max_branch", pilot_parameters(cfg))]
    else:
        cells = [(f"grid_{i:03d}", params) for i, params in enumerate(grid)]

    result_path = output / "results.jsonl"
    started, cpu_started = time.perf_counter(), time.process_time()
    completed, timed_out = 0, None
    alarm_seconds = int(cfg["limits"]["per_cell_wall_seconds"])
    if not hasattr(signal, "SIGALRM"):
        raise RuntimeError("registered bounded runner requires POSIX per-cell alarm support")
    prior_handler = signal.signal(signal.SIGALRM, _alarm_handler)
    try:
        with result_path.open("w", encoding="utf-8") as stream:
            for cell_id, (cell_name, params) in enumerate(cells):
                cpu_spent = time.process_time() - cpu_started
                if cpu_spent >= cfg["limits"]["cpu_budget_minutes"] * 60:
                    break
                tick = time.perf_counter()
                signal.setitimer(signal.ITIMER_REAL, alarm_seconds)
                try:
                    row = run_cell(base, params, cfg["slot_rent_units_per_slot_episode"],
                                   cfg["chance_limit"])
                except CellTimeout as exc:
                    timed_out = {"cell_id": cell_id, "cell_name": cell_name,
                                 "parameters": params, "message": str(exc)}
                    break
                finally:
                    signal.setitimer(signal.ITIMER_REAL, 0)
                row.update({"cell_id": cell_id, "cell_name": cell_name,
                            "runtime_seconds": time.perf_counter() - tick})
                stream.write(json.dumps(row, sort_keys=True) + "\n")
                stream.flush()
                completed += 1
                if completed % 4 == 0:
                    print(f"completed {completed}/{len(cells)}; cpu={time.process_time()-cpu_started:.1f}s",
                          flush=True)
    finally:
        signal.signal(signal.SIGALRM, prior_handler)

    metadata = {
        "experiment_id": cfg["experiment_id"],
        "evidence_class": cfg["evidence_class"],
        "config": str(config_path.relative_to(ROOT)), "config_sha256": sha256(config_path),
        "base_config": str(base_path.relative_to(ROOT)), "base_config_sha256": sha256(base_path),
        "model_sha256": sha256(ROOT / "src/finagentops/simulation/joint_resource_voi.py"),
        "frontier_sha256": sha256(ROOT / "src/finagentops/simulation/pandora_frontier.py"),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "source_revision": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                           check=True, capture_output=True, text=True).stdout.strip(),
        "working_tree_dirty_at_run": bool(subprocess.run(["git", "status", "--porcelain"],
                                                          cwd=ROOT, check=True,
                                                          capture_output=True, text=True).stdout.strip()),
        "run_mode": "pilot_complexity_only" if args.pilot else "registered_full_grid",
        "registered_cells": cfg["registered_cells"], "requested_cells": len(cells),
        "completed_cells": completed, "timed_out_cell": timed_out,
        "status": "pilot_complete" if args.pilot and completed == 1 else
                  ("complete" if completed == len(cells) else "partial_or_timed_out"),
        "runtime_wall_seconds": time.perf_counter() - started,
        "runtime_cpu_seconds": time.process_time() - cpu_started,
        "max_cpu_minutes": cfg["limits"]["cpu_budget_minutes"],
        "per_cell_wall_seconds": alarm_seconds,
        "result_jsonl_sha256": sha256(result_path),
        "max_frontier_scope": "route + slot vector + topological priority with earliest-slot list scheduling",
    }
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n",
                                           encoding="utf-8")
    if not args.pilot and completed:
        records = [json.loads(line) for line in result_path.read_text().splitlines()]
        with (output / "results.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
        metadata["result_csv_sha256"] = sha256(output / "results.csv")
        (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n",
                                               encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    return 0 if metadata["status"] in ("complete", "pilot_complete") else 2


if __name__ == "__main__":
    raise SystemExit(main())
