#!/usr/bin/env python3
"""Paired CPU benchmark for exact statewise placement-action dominance reduction.

The inputs are the locked ALG-01 development workloads and its existing
uncalibrated cost/risk model. This benchmark changes no economic parameter.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from finagentops.simulation.inference_economics import InferenceEndpoint, ModelSpec
from finagentops.simulation.pandora_price_search import solve_risk_constrained_pandora
from finagentops.simulation.workload_economics import (
    ScenarioState, generate_workflow_decision_instance,
)
from run_recurrent_pandora_experiment import (
    build_transition, load_jsonl, make_sensors, select_splits,
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT /
                        "configs/pandora_frontier/recurrent_price_search_development.json")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--workflow-limit", type=int, default=12,
                        help="development-only subset size (maximum 12)")
    parser.add_argument("--workflow-ids-file", type=Path,
                        help="pre-registered IDs for a fresh non-overlapping internal evaluation")
    parser.add_argument("--seed", type=int, default=20261212)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    if not 1 <= args.workflow_limit <= 12:
        parser.error("--workflow-limit must be in [1, 12]")
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    out = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir
    source = json.loads((ROOT / "configs/integrated_economics/development.json")
                        .read_text(encoding="utf-8"))
    config = json.loads(config_path.read_text(encoding="utf-8"))
    trace_path = ROOT / config["data_file"]
    meta_path = ROOT / config["heldout_metadata"]
    workflows = load_jsonl(trace_path)
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))["workflows"]
    development, prior_heldout = select_splits(
        workflows, metadata, int(config["maximum_workflows_per_split"]),
        int(config["maximum_nodes"])
    )
    if args.workflow_ids_file is not None:
        ids_path = (args.workflow_ids_file if args.workflow_ids_file.is_absolute()
                    else ROOT / args.workflow_ids_file)
        preregistration = json.loads(ids_path.read_text(encoding="utf-8"))
        lookup = {f"{row['domain']}/{row['run_id']}": row for row in workflows
                  if 0 < len(row.get("nodes", [])) <= int(config["maximum_nodes"])
                  and all(int(node.get("output_tokens", 0)) >= 1
                          for node in row.get("nodes", []))}
        selected_ids = preregistration["workflow_ids"]
        old_ids = {f"{row['domain']}/{row['run_id']}"
                   for row in (*development, *prior_heldout)}
        if (len(selected_ids) != len(set(selected_ids))
                or any(key not in lookup for key in selected_ids)
                or any(key in old_ids for key in selected_ids)):
            raise ValueError("fresh workflow IDs are invalid or overlap a prior ALG-01 split")
        development = [lookup[key] for key in selected_ids]
        if hashlib.sha256(trace_path.read_bytes()).hexdigest() != preregistration[
            "trace_sha256"
        ]:
            raise ValueError("fresh workflow selection refers to a different trace revision")
    if len(development) > 12:
        raise RuntimeError("diagnostic budget is limited to 12 development workflows")
    if args.workflow_ids_file is None:
        development = development[:args.workflow_limit]
    sensors = make_sensors(config, source,
                           tuple(row["name"] for row in source["state_scenarios"]))
    sensor_sets = {"none": (), "compute": (sensors[0],), "joint": sensors}
    epsilon = float(config["chance_limit_any_slo_violation"])
    rng = random.Random(args.seed)
    records = []
    started = time.perf_counter()
    started_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    provenance_hashes = {
        "config_sha256": sha256(config_path),
        "source_config_sha256": sha256(ROOT / "configs/integrated_economics/development.json"),
        "trace_sha256": sha256(trace_path),
        "heldout_metadata_sha256": sha256(meta_path),
        "algorithm_sha256": sha256(ROOT / "src/finagentops/simulation/pandora_price_search.py"),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "workflow_ids_file_sha256": (
            sha256(args.workflow_ids_file if args.workflow_ids_file.is_absolute()
                   else ROOT / args.workflow_ids_file)
            if args.workflow_ids_file is not None else None
        ),
    }
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"],
                                       cwd=ROOT, text=True).strip()

    for workflow in development:
        model = ModelSpec(**source["model"])
        api = InferenceEndpoint("trace-api", "external_api", "trace_mixture", "unknown",
                                model_revision="unknown", billing_mode="tokens")
        gpu = InferenceEndpoint(**source["gpu_endpoint"])
        states = tuple(ScenarioState(**row) for row in source["state_scenarios"])
        instance = generate_workflow_decision_instance(
            workflow, model, api, gpu, states, source["observation_likelihood"],
            deadline_factor=source["deadline_factor"],
            arrival_rate_per_second=source["arrival_rate_per_second"],
            max_nodes=source["maximum_nodes"],
        )
        prior = tuple(instance.prior)
        transition = build_transition(prior, float(config["state_persistence"]))
        costs = tuple(tuple(instance.costs[a][z]
                            for a in range(len(instance.action_names)))
                      for z in range(len(instance.state_names)))
        risks = tuple(tuple(instance.violations[a][z]
                            for a in range(len(instance.action_names)))
                      for z in range(len(instance.state_names)))
        for set_name, sensor_subset in sensor_sets.items():
            # Interleave order to reduce systematic warm-cache/order bias.
            order = [False, True]
            rng.shuffle(order)
            values = {False: [], True: []}
            for repeat in range(args.repeats + 1):
                current_order = order if repeat % 2 == 0 else list(reversed(order))
                for prune in current_order:
                    start = time.perf_counter()
                    result = solve_risk_constrained_pandora(
                        prior, transition, instance.action_names, costs, risks,
                        sensor_subset, int(config["horizon"]), epsilon,
                        max_price_iterations=int(config.get("price_search_iterations", 36)),
                        absolute_duality_gap=float(config.get("duality_gap_tolerance", 1e-8)),
                        relative_duality_gap=float(config.get("duality_gap_tolerance", 1e-8)),
                        prune_dominated_actions=prune,
                    )
                    elapsed = time.perf_counter() - start
                    # First paired run is a warm-up and is excluded from summaries.
                    values[prune].append({
                        "repeat": repeat,
                        "wall_seconds": elapsed,
                        "expected_cost": result.expected_cost,
                        "inspection_cost": result.inspection_cost,
                        "violation_probability": result.violation_probability,
                        "duality_gap": result.duality_gap,
                        "original_action_count": result.original_action_count,
                        "retained_action_count": result.retained_action_count,
                        "belief_states_evaluated": result.belief_states_evaluated,
                    })
            base = values[False][1:]
            reduced = values[True][1:]
            if any(abs(x["expected_cost"] - y["expected_cost"]) > 1e-9
                   or abs(x["violation_probability"] - y["violation_probability"]) > 1e-9
                   or abs(x["inspection_cost"] - y["inspection_cost"]) > 1e-9
                   for x, y in zip(base, reduced)):
                raise AssertionError(
                    f"dominance reduction changed {workflow['domain']}/{workflow['run_id']} "
                    f"sensor_set={set_name}: unpruned={base[0]}, pruned={reduced[0]}"
                )
            base_median = statistics.median(x["wall_seconds"] for x in base)
            reduced_median = statistics.median(x["wall_seconds"] for x in reduced)
            records.append({
                "workflow_id": instance.workflow_id,
                "domain": workflow["domain"],
                "pattern": workflow["pattern"],
                "action_count": len(instance.action_names),
                "sensor_set": set_name,
                "unpruned_runs": base,
                "pruned_runs": reduced,
                "median_unpruned_seconds": base_median,
                "median_pruned_seconds": reduced_median,
                "speedup": base_median / reduced_median if reduced_median else None,
                "fraction_actions_removed": 1.0 - reduced[0]["retained_action_count"] /
                reduced[0]["original_action_count"],
                "solution_preserved": True,
            })
        print(f"completed {workflow['domain']}/{workflow['run_id']}", flush=True)

    rng_boot = random.Random(args.seed + 1)
    speedups = [x["speedup"] for x in records if x["sensor_set"] == "joint"]
    boots = []
    for _ in range(10000):
        sample = [speedups[rng_boot.randrange(len(speedups))]
                  for _ in range(len(speedups))]
        boots.append(statistics.mean(sample))
    records_path = out / "paired_runtime.json"
    manifest_path = out / "manifest.json"
    out.mkdir(parents=True, exist_ok=False)
    records_path.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    manifest = {
        "run_id": ("ALG-02-dominated-action-pruning-fresh-20261212-v1"
                   if args.workflow_ids_file is not None
                   else "ALG-02-dominated-action-pruning-dev-20261212-v2"),
        "split": ("fresh_internal_evaluation" if args.workflow_ids_file is not None
                  else "development"),
        "started_at_utc": started_utc,
        "repository_revision": revision,
        "python": sys.version,
        "platform": platform.platform(),
        "cpu_count": __import__("os").cpu_count(),
        **provenance_hashes,
        "elapsed_wall_seconds": time.perf_counter() - started,
        "workflow_ids": [x["workflow_id"] for x in records[::3]],
        "unique_workflows": len(development),
        "workflow_limit": args.workflow_limit,
        "workflow_ids_file": (str(args.workflow_ids_file)
                              if args.workflow_ids_file is not None else None),
        "repeats_per_mode_excluding_warmup": args.repeats,
        "risk_budget": epsilon,
        "switching_cost": 0.0,
        "criteria": "paired expected cost, inspection cost, and risk must agree within 1e-9; report each Lagrangian duality gap separately",
        "joint_mode_mean_speedup": statistics.mean(speedups),
        "joint_mode_median_speedup": statistics.median(speedups),
        "joint_mode_workflow_bootstrap_95_ci": [
            sorted(boots)[249], sorted(boots)[9749]
        ],
        "mean_action_fraction_removed": statistics.mean(
            x["fraction_actions_removed"] for x in records if x["sensor_set"] == "joint"
        ),
        "records_sha256": hashlib.sha256(records_path.read_bytes()).hexdigest(),
        "interpretation": "CPU runtime result on trace-derived DAGs and uncalibrated synthetic economics; not a cloud cost or GPU throughput measurement",
    }
    manifest["completed_at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
