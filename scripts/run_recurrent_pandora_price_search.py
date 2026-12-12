#!/usr/bin/env python3
"""Evaluate risk-price sequential inspection on trace-derived workflow models.

The source workflows are trace-derived, but self-hosted serving rates,
availability/throughput uncertainty, signal quality and prices remain synthetic
or uncalibrated. Outputs are economic-model proxies, not measured savings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from finagentops.simulation.pandora_price_search import (  # noqa: E402
    solve_risk_constrained_pandora,
)
from finagentops.simulation.workload_economics import (  # noqa: E402
    ScenarioState, generate_workflow_decision_instance,
)
from run_recurrent_pandora_experiment import (  # noqa: E402
    build_transition, load_jsonl, make_sensors, paired_bootstrap, select_splits,
)
from finagentops.simulation.inference_economics import (  # noqa: E402
    InferenceEndpoint, ModelSpec,
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def referenced_sensors(policy: tuple) -> set[int]:
    """Return sensor indices appearing anywhere in a recurrent policy tree."""
    tag = policy[0]
    if tag == 2:
        return set()
    if tag == 1:
        _, sensor_index, branches = policy
        found = {sensor_index}
        for _, child in branches:
            found.update(referenced_sensors(child))
        return found
    if tag == 0:
        _, _, event_branches = policy
        found = set()
        for _, child in event_branches:
            found.update(referenced_sensors(child))
        return found
    raise ValueError(f"unknown policy tree node {tag}")


def solve_one(workflow, config, source, sensors, epsilon,
              prune_dominated_actions=False):
    model = ModelSpec(**source["model"])
    api = InferenceEndpoint("trace-api", "external_api", "trace_mixture", "unknown",
                            model_revision="unknown", billing_mode="tokens")
    gpu = InferenceEndpoint(**source["gpu_endpoint"])
    states = tuple(ScenarioState(**x) for x in source["state_scenarios"])
    instance = generate_workflow_decision_instance(
        workflow, model, api, gpu, states, source["observation_likelihood"],
        deadline_factor=source["deadline_factor"],
        arrival_rate_per_second=source["arrival_rate_per_second"],
        max_nodes=source["maximum_nodes"],
    )
    prior = tuple(instance.prior)
    transition = build_transition(prior, float(config["state_persistence"]))
    costs = tuple(tuple(instance.costs[a][z] for a in range(len(instance.action_names)))
                  for z in range(len(instance.state_names)))
    risks = tuple(tuple(instance.violations[a][z] for a in range(len(instance.action_names)))
                  for z in range(len(instance.state_names)))
    switching = tuple(tuple(float(config["switching_cost_usd_proxy"])
                            if i != j else 0.0 for j in range(len(instance.action_names)))
                      for i in range(len(instance.action_names)))

    method_results = {}
    for label, sensor_set in (("no_inspection", ()),
                              ("best_single", None),
                              ("joint", sensors)):
        candidates = ([(f"single_{s.name}", (s,)) for s in sensors]
                      if sensor_set is None else [(label, sensor_set)])
        solved = []
        for candidate_label, candidate_sensors in candidates:
            started = time.perf_counter()
            result = solve_risk_constrained_pandora(
                prior, transition, instance.action_names, costs, risks,
                candidate_sensors, int(config["horizon"]), epsilon, switching,
                max_price_iterations=int(config.get("price_search_iterations", 36)),
                absolute_duality_gap=float(config.get("duality_gap_tolerance", 1e-8)),
                relative_duality_gap=float(config.get("duality_gap_tolerance", 1e-8)),
                prune_dominated_actions=prune_dominated_actions,
            )
            runtime = time.perf_counter() - started
            if not result.feasible:
                record = {"feasible": False, "runtime_seconds": runtime,
                          "belief_states_evaluated": result.belief_states_evaluated}
            else:
                total = float(result.expected_cost)
                inspection = float(result.inspection_cost)
                record = {
                    "feasible": result.violation_probability <= epsilon + 1e-10,
                    "slo_feasible": result.violation_probability <= epsilon + 1e-10,
                    "operational_cost_usd_proxy": total - inspection,
                    "inspection_cost_usd_proxy": inspection,
                    "expected_inspection_count": (
                        inspection / candidate_sensors[0].cost
                        if candidate_sensors and candidate_sensors[0].cost > 0 else 0.0
                    ),
                    "total_cost_usd_proxy": total,
                    "violation_probability": result.violation_probability,
                    "gross_voi_usd_proxy": None,
                    "net_voi_usd_proxy": None,
                    "duality_gap_usd_proxy": result.duality_gap,
                    "dual_lower_bound_usd_proxy": result.dual_lower_bound,
                    "risk_price_usd_proxy_per_probability": result.risk_price,
                    "policy_mixture": result.policy_mixture,
                    "inspection_sensors": sorted({
                        candidate_sensors[index].name
                        for _, tree in result.policy_mixture
                        for index in referenced_sensors(tree)
                    }),
                    "runtime_seconds": runtime,
                    "belief_states_evaluated": result.belief_states_evaluated,
                    "price_evaluations": result.iterations,
                    "original_action_count": result.original_action_count,
                    "retained_action_count": result.retained_action_count,
                }
            solved.append((candidate_label, record))

        if label == "best_single":
            feasible = [(name, item) for name, item in solved if item.get("feasible")]
            if feasible:
                method_results[label] = min(feasible,
                                            key=lambda pair: pair[1]["total_cost_usd_proxy"])[1]
                method_results[label]["selected_sensor"] = min(
                    feasible, key=lambda pair: pair[1]["total_cost_usd_proxy"]
                )[0]
            else:
                method_results[label] = {"feasible": False}
            method_results["single_sensor_candidates"] = dict(solved)
        else:
            method_results[label] = solved[0][1]

    no_info = method_results["no_inspection"]
    if no_info.get("feasible"):
        baseline_total = no_info["total_cost_usd_proxy"]
        baseline_operational = no_info["operational_cost_usd_proxy"]
        for label in ("best_single", "joint"):
            item = method_results[label]
            if item.get("feasible"):
                item["gross_voi_usd_proxy"] = baseline_operational - item[
                    "operational_cost_usd_proxy"]
                item["net_voi_usd_proxy"] = baseline_total - item[
                    "total_cost_usd_proxy"]
    return {
        "workflow_id": instance.workflow_id,
        "domain": workflow["domain"],
        "pattern": workflow["pattern"],
        "node_count": len(workflow["nodes"]),
        "action_count": len(instance.action_names),
        "state_count": len(instance.state_names),
        "quality_equivalent": instance.quality_equivalent,
        "horizon": int(config["horizon"]),
        "chance_limit": epsilon,
        "methods": method_results,
    }


def main():
    started_wall = time.perf_counter()
    started_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path,
                        default=ROOT / "configs/pandora_frontier/recurrent_price_search_development.json")
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "results/pandora_frontier_20261211/price_search_development_v1")
    parser.add_argument("--split", choices=("development", "heldout"), default="development")
    parser.add_argument("--limit", type=int, help="development pilot only")
    parser.add_argument("--prune-dominated-actions", action="store_true",
                        help="apply exact statewise cost/risk action reduction (zero switching only)")
    args = parser.parse_args()
    args.config = args.config if args.config.is_absolute() else ROOT / args.config
    args.output_dir = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir
    config = json.loads(args.config.read_text(encoding="utf-8"))
    source_path = ROOT / config["source_config"]
    source = json.loads(source_path.read_text(encoding="utf-8"))
    trace_path = ROOT / config["data_file"]
    metadata_path = ROOT / config["heldout_metadata"]
    workflows = load_jsonl(trace_path)
    heldout_meta = json.loads(metadata_path.read_text(encoding="utf-8"))["workflows"]
    dev, heldout = select_splits(workflows, heldout_meta,
                                 int(config["maximum_workflows_per_split"]),
                                 int(config["maximum_nodes"]))
    selected = dev if args.split == "development" else heldout
    if args.limit is not None:
        if args.split != "development":
            parser.error("--limit is restricted to development pilots")
        selected = selected[:args.limit]
    args.output_dir.mkdir(parents=True, exist_ok=False)
    sensors = make_sensors(config, source,
                           tuple(row["name"] for row in source["state_scenarios"]))
    rows = [solve_one(w, config, source, sensors,
                      float(config["chance_limit_any_slo_violation"]),
                      args.prune_dominated_actions) for w in selected]
    (args.output_dir / f"{args.split}.json").write_text(
        json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    baseline = "no_inspection"
    summary = {}
    for method in ("best_single", "joint"):
        deltas = [row["methods"][baseline]["total_cost_usd_proxy"]
                  - row["methods"][method]["total_cost_usd_proxy"]
                  for row in rows if row["methods"][baseline].get("feasible")
                  and row["methods"][method].get("feasible")]
        summary[method] = paired_bootstrap(
            rows, method, baseline, int(config["bootstrap_replicates"]),
            int(config["seed"]),
        )
        summary[method]["mean_net_voi_usd_proxy"] = summary[method][
            "mean_savings_usd_proxy"]
        summary[method]["positive_count"] = sum(x > 1e-12 for x in deltas)
        summary[method]["all_deltas_usd_proxy"] = deltas
    joint_deltas = [row["methods"]["best_single"]["total_cost_usd_proxy"]
                    - row["methods"]["joint"]["total_cost_usd_proxy"]
                    for row in rows if row["methods"]["best_single"].get("feasible")
                    and row["methods"]["joint"].get("feasible")]
    summary["joint_incremental_vs_best_single"] = paired_bootstrap(
        rows, "joint", "best_single", int(config["bootstrap_replicates"]),
        int(config["seed"]) + 1,
    )
    summary["joint_incremental_vs_best_single"]["positive_count"] = sum(
        x > 1e-12 for x in joint_deltas
    )
    try:
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"],
                                           cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = "unknown"
    manifest = {
        "run_id": config["run_id"] + "-price-search",
        "split": args.split,
        "started_at_utc": started_utc,
        "completed_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "wall_seconds": time.perf_counter() - started_wall,
        "repository_revision": revision,
        "python": sys.version,
        "platform": platform.platform(),
        "cpu_count": __import__("os").cpu_count(),
        "config_sha256": digest(args.config),
        "source_config_sha256": digest(source_path),
        "trace_sha256": digest(trace_path),
        "heldout_metadata_sha256": digest(metadata_path),
        "prune_dominated_actions": args.prune_dominated_actions,
        "algorithm_sha256": digest(ROOT / "src/finagentops/simulation/pandora_price_search.py"),
        "runner_sha256": digest(Path(__file__).resolve()),
        "synthetic_assumptions": config["provenance"],
        "workflow_count": len(rows),
        "workflow_ids": [row["workflow_id"] for row in rows],
        "summary": summary,
    }
    (args.output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
