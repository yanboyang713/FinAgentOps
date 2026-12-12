#!/usr/bin/env python3
"""Evaluate risk-budgeted Pandora frontiers on trace-derived workflow models.

The workflow and economic model is inherited from INTEG-01. The second
inspection channel is a declared synthetic availability probe; it is not a
measured telemetry model. Development and held-out workflows are selected
before execution and reported separately.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from finagentops.simulation.inference_economics import (  # noqa: E402
    InferenceEndpoint, ModelSpec,
)
from finagentops.simulation.pandora_frontier import (  # noqa: E402
    InspectionSensor, PolicySignature, solve_pandora_frontier,
)
from finagentops.simulation.workload_economics import (  # noqa: E402
    ScenarioState, generate_workflow_decision_instance,
)


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def split_workflows(rows: list[dict], heldout_meta: list[dict], limit: int,
                    max_nodes: int) -> tuple[list[dict], list[dict]]:
    heldout_keys = {(x["domain"], x["run_id"]) for x in heldout_meta}
    eligible = [x for x in rows if 0 < len(x.get("nodes", [])) <= max_nodes
                and all(int(n.get("output_tokens", 0)) >= 1 for n in x["nodes"])]
    heldout_rows = [x for x in eligible if (x.get("domain"), x["run_id"]) in heldout_keys]
    dev_rows = [x for x in eligible if (x.get("domain"), x["run_id"]) not in heldout_keys]

    def balanced_take(candidates: list[dict]) -> list[dict]:
        groups: dict[str, list[dict]] = {}
        for row in sorted(candidates, key=lambda x: (x.get("pattern", ""),
                                                      x.get("domain", ""), x["run_id"])):
            groups.setdefault(row.get("pattern", "unknown"), []).append(row)
        keys = sorted(groups)
        selected = []
        offset = 0
        while len(selected) < limit:
            advanced = False
            for key in keys:
                if offset < len(groups[key]) and len(selected) < limit:
                    selected.append(groups[key][offset])
                    advanced = True
            if not advanced:
                break
            offset += 1
        return selected

    return balanced_take(dev_rows), balanced_take(heldout_rows)


def build_sensors(source_config: dict, experiment_config: dict) -> tuple[InspectionSensor, ...]:
    source = source_config["observation_likelihood"]
    fee = float(experiment_config["inspection_fee_per_sensor_usd_proxy"])
    accuracy = float(experiment_config["availability_probe_accuracy"])
    # The first channel is the existing synthetic three-outcome observation.
    categorical = InspectionSensor(
        "synthetic_compute_signal", fee,
        tuple(tuple(float(x) for x in row) for row in source),
    )
    # The second channel directly probes GPU up/down status with declared
    # sensitivity/specificity; measurement errors are assumed conditionally
    # independent of the first synthetic channel given the scenario state.
    health = InspectionSensor(
        "synthetic_gpu_availability_probe", fee,
        ((accuracy, accuracy, 1.0 - accuracy),
         (1.0 - accuracy, 1.0 - accuracy, accuracy)),
    )
    return categorical, health


def policy_statistics(policy: tuple, prior: tuple[float, ...],
                      costs: tuple[tuple[float, ...], ...],
                      risks: tuple[tuple[float, ...], ...],
                      sensors: tuple[InspectionSensor, ...],
                      reference_action: int | None) -> dict:
    n_worlds = len(prior)

    def visit(node: tuple, belief: tuple[float, ...]) -> tuple[float, float, float, float]:
        if node[0] == 0:
            action = node[1]
            op = math.fsum(belief[z] * costs[z][action] for z in range(n_worlds))
            violation = math.fsum(belief[z] * risks[z][action] for z in range(n_worlds))
            switch = float(reference_action is not None and action != reference_action)
            return op, 0.0, violation, switch
        _, sensor_index, branches = node
        sensor = sensors[sensor_index]
        fee = sensor.cost
        op = risk = switch = 0.0
        branch_map = dict(branches)
        for y, likelihood in enumerate(sensor.likelihood):
            joint = tuple(belief[z] * likelihood[z] for z in range(n_worlds))
            probability = math.fsum(joint)
            if probability <= 0:
                continue
            posterior = tuple(x / probability for x in joint)
            child_op, child_fee, child_risk, child_switch = visit(branch_map[y], posterior)
            op += probability * child_op
            fee += probability * child_fee
            risk += probability * child_risk
            switch += probability * child_switch
        return op, fee, risk, switch

    op, fee, violation, switch = visit(policy, prior)
    return {"operational_cost_usd_proxy": op,
            "inspection_cost_usd_proxy": fee,
            "total_cost_usd_proxy": op + fee,
            "violation_probability": violation,
            "placement_switch_probability": switch}


def evaluate_result(label: str, signature: PolicySignature | None,
                    mixture: tuple[tuple[float, tuple], ...], prior: tuple[float, ...],
                    costs: tuple[tuple[float, ...], ...], risks: tuple[tuple[float, ...], ...],
                    sensors: tuple[InspectionSensor, ...], reference_action: int | None) -> dict | None:
    if signature is None and not mixture:
        return None
    if signature is not None:
        vals = policy_statistics(signature.policy, prior, costs, risks, sensors, reference_action)
        vals["policy_class"] = "deterministic"
        vals["policy_tree"] = signature.policy
    else:
        components = [(weight, policy_statistics(policy, prior, costs, risks,
                                                  sensors, reference_action))
                      for weight, policy in mixture]
        keys = ("operational_cost_usd_proxy", "inspection_cost_usd_proxy",
                "total_cost_usd_proxy", "violation_probability",
                "placement_switch_probability")
        vals = {key: math.fsum(weight * item[key] for weight, item in components)
                for key in keys}
        vals["policy_class"] = "root_lottery_over_deterministic_policies"
        vals["policy_tree_mixture"] = mixture
    vals["method"] = label
    return vals


def entropy(probabilities: list[float]) -> float:
    return -math.fsum(p * math.log2(p) for p in probabilities if p > 0)


def solve_instance(workflow: dict, infra_config: dict, sensors: tuple[InspectionSensor, ...],
                   chance_limit: float) -> dict:
    model = ModelSpec(**infra_config["model"])
    api = InferenceEndpoint("trace-api", "external_api", "trace_mixture", "unknown",
                            model_revision="unknown", billing_mode="tokens")
    gpu = InferenceEndpoint(**infra_config["gpu_endpoint"])
    states = tuple(ScenarioState(**x) for x in infra_config["state_scenarios"])
    instance = generate_workflow_decision_instance(
        workflow, model, api, gpu, states, infra_config["observation_likelihood"],
        deadline_factor=infra_config["deadline_factor"],
        arrival_rate_per_second=infra_config["arrival_rate_per_second"],
        max_nodes=infra_config["maximum_nodes"],
    )
    prior = tuple(instance.prior)
    costs = tuple(tuple(instance.costs[a][z] for a in range(len(instance.action_names)))
                  for z in range(len(instance.state_names)))
    risks = tuple(tuple(instance.violations[a][z] for a in range(len(instance.action_names)))
                  for z in range(len(instance.state_names)))
    start = time.perf_counter()
    no_info = solve_pandora_frontier(prior, instance.action_names, costs, risks, (), chance_limit)
    no_info_seconds = time.perf_counter() - start
    reference_action = None if no_info.deterministic is None else no_info.deterministic.policy[1]

    results: dict[str, dict | None] = {}
    results["no_inspection_deterministic"] = evaluate_result(
        "no_inspection_deterministic", no_info.deterministic, (), prior, costs, risks, (), reference_action
    )
    results["no_inspection_randomized"] = evaluate_result(
        "no_inspection_randomized", None, no_info.randomized_policy_mixture,
        prior, costs, risks, (), reference_action
    )

    single_results = []
    sensor_times = {}
    for index, sensor in enumerate(sensors):
        start = time.perf_counter()
        result = solve_pandora_frontier(prior, instance.action_names, costs, risks,
                                        (sensor,), chance_limit)
        sensor_times[sensor.name] = time.perf_counter() - start
        single_results.append((index, result))
        results[f"single_{sensor.name}_deterministic"] = evaluate_result(
            f"single_{sensor.name}_deterministic", result.deterministic, (),
            prior, costs, risks, (sensor,), reference_action,
        )
        results[f"single_{sensor.name}_randomized"] = evaluate_result(
            f"single_{sensor.name}_randomized", None, result.randomized_policy_mixture,
            prior, costs, risks, (sensor,), reference_action,
        )

    # Strong myopic baseline: choose the best exact singleton under the same
    # shared chance constraint, not a score-based or per-branch approximation.
    def result_cost(item, randomized=False):
        if randomized:
            return math.inf if item.randomized_cost is None else item.randomized_cost
        return math.inf if item.deterministic is None else item.deterministic.expected_cost

    best_single_i, best_single = min(single_results,
                                     key=lambda pair: result_cost(pair[1]))
    results["best_single_sensor_deterministic"] = results[
        f"single_{sensors[best_single_i].name}_deterministic"]
    best_single_ri, best_single_r = min(single_results,
                                        key=lambda pair: result_cost(pair[1], randomized=True))
    results["best_single_sensor_randomized"] = results[
        f"single_{sensors[best_single_ri].name}_randomized"]

    entropies = []
    for sensor in sensors:
        outcome_probabilities = [math.fsum(prior[z] * row[z] for z in range(len(prior)))
                                 for row in sensor.likelihood]
        entropies.append(entropy(outcome_probabilities))
    uncertainty_i = max(range(len(sensors)), key=lambda i: (entropies[i], -i))
    results["uncertainty_guided_single"] = results[
        f"single_{sensors[uncertainty_i].name}_deterministic"]

    # A paired random sensor-selection baseline mixes the singleton optimal
    # policies. If its aggregate violation is infeasible, retain its metrics
    # and mark it infeasible rather than silently repairing its policy.
    random_components = [(1.0 / len(sensors), results[
        f"single_{sensor.name}_deterministic"]) for sensor in sensors]
    if all(item is not None for _, item in random_components):
        random_metrics = {key: math.fsum(weight * item[key] for weight, item in random_components)
                          for key in ("operational_cost_usd_proxy", "inspection_cost_usd_proxy",
                                      "total_cost_usd_proxy", "violation_probability",
                                      "placement_switch_probability")}
        random_metrics.update({"method": "random_single_sensor",
                               "policy_class": "uniform_lottery_over_single_sensor_policies",
                               "slo_feasible": random_metrics["violation_probability"] <= chance_limit + 1e-12})
        results["random_single_sensor"] = random_metrics
    else:
        results["random_single_sensor"] = None

    start = time.perf_counter()
    joint = solve_pandora_frontier(prior, instance.action_names, costs, risks, sensors, chance_limit)
    joint_seconds = time.perf_counter() - start
    results["rbpf_deterministic"] = evaluate_result(
        "rbpf_deterministic", joint.deterministic, (), prior, costs, risks,
        sensors, reference_action,
    )
    results["rbpf_randomized"] = evaluate_result(
        "rbpf_randomized", None, joint.randomized_policy_mixture,
        prior, costs, risks, sensors, reference_action,
    )

    # Perfect information is an upper-bound benchmark. Randomized PI can
    # emulate any noisy observation policy and shares the same global epsilon.
    identity = tuple(tuple(float(y == z) for z in range(len(prior)))
                     for y in range(len(prior)))
    pi_sensor = InspectionSensor("perfect_state_oracle", 0.0, identity)
    pi = solve_pandora_frontier(prior, instance.action_names, costs, risks,
                                (pi_sensor,), chance_limit)
    results["perfect_information_deterministic"] = evaluate_result(
        "perfect_information_deterministic", pi.deterministic, (), prior, costs, risks,
        (pi_sensor,), reference_action,
    )
    results["perfect_information_randomized"] = evaluate_result(
        "perfect_information_randomized", None, pi.randomized_policy_mixture,
        prior, costs, risks, (pi_sensor,), reference_action,
    )

    # Compute comparable gross/net values relative to the matching no-signal
    # policy class. Gross excludes inspection fees; net includes them.
    for key, value in results.items():
        if value is None or not key.endswith(("deterministic", "randomized")):
            continue
        ref_key = "no_inspection_randomized" if value["policy_class"] != "deterministic" else "no_inspection_deterministic"
        reference = results[ref_key]
        if reference is None:
            continue
        gross = reference["operational_cost_usd_proxy"] - value["operational_cost_usd_proxy"]
        net = reference["total_cost_usd_proxy"] - value["total_cost_usd_proxy"]
        value["gross_voi_usd_proxy"] = gross
        value["net_voi_usd_proxy"] = net
        value["inspection_count_expected"] = (
            value["inspection_cost_usd_proxy"] /
            float(sensors[0].cost)
        )
        value["slo_feasible"] = value["violation_probability"] <= chance_limit + 1e-12

    return {
        "workflow_id": instance.workflow_id,
        "domain": workflow["domain"], "pattern": workflow["pattern"],
        "node_count": len(workflow["nodes"]), "action_count": len(instance.action_names),
        "state_count": len(instance.state_names), "quality_equivalent": instance.quality_equivalent,
        "state_names": instance.state_names, "state_prior": prior,
        "chance_limit": chance_limit, "methods": results,
        "runtime_seconds": {"no_information": no_info_seconds,
                             "each_single_sensor": sensor_times,
                             "rbpf": joint_seconds},
        "frontier_diagnostics": {"joint_frontier_size": len(joint.frontier),
                                 "joint_expanded_information_states": joint.expanded_information_states,
                                 "joint_max_frontier_size": joint.max_frontier_size},
        "sensor_entropies_bits": {sensor.name: entropies[i]
                                  for i, sensor in enumerate(sensors)},
        "selected_single_sensor": sensors[best_single_i].name,
        "uncertainty_guided_sensor": sensors[uncertainty_i].name,
    }


def paired_bootstrap(rows: list[dict], method: str, baseline: str,
                     reps: int, seed: int) -> dict:
    pairs = []
    for row in rows:
        a, b = row["methods"].get(method), row["methods"].get(baseline)
        if a is None or b is None or not a.get("slo_feasible", False):
            continue
        pairs.append(b["total_cost_usd_proxy"] - a["total_cost_usd_proxy"])
    if not pairs:
        return {"n": 0, "mean_savings_usd_proxy": None, "ci95": None}
    rng = random.Random(seed)
    means = [math.fsum(rng.choice(pairs) for _ in pairs) / len(pairs) for _ in range(reps)]
    means.sort()
    return {"n": len(pairs), "mean_savings_usd_proxy": statistics.fmean(pairs),
            "ci95": [means[int(0.025 * (reps - 1))], means[int(0.975 * (reps - 1))]],
            "scope": "paired bootstrap over selected workflow clusters; scenario inputs fixed"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/pandora_frontier/development.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results/pandora_frontier_20261211")
    parser.add_argument("--split", choices=("development", "heldout", "both"), default="both")
    args = parser.parse_args()
    if not args.config.is_absolute():
        args.config = ROOT / args.config
    if not args.output_dir.is_absolute():
        args.output_dir = ROOT / args.output_dir
    args.output_dir = args.output_dir.resolve()
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    src_cfg = json.loads((ROOT / cfg["source_config"]).read_text(encoding="utf-8"))
    data_path = ROOT / cfg["data_file"]
    metadata_path = ROOT / cfg["heldout_metadata"]
    rows = load_jsonl(data_path)
    heldout_meta = json.loads(metadata_path.read_text(encoding="utf-8"))["workflows"]
    dev, heldout = split_workflows(rows, heldout_meta,
                                   int(cfg["maximum_workflows_per_split"]),
                                   int(cfg["maximum_nodes"]))
    sensors = build_sensors(src_cfg, cfg)
    selected = {"development": dev, "heldout": heldout}
    run_splits = selected if args.split == "both" else {args.split: selected[args.split]}
    args.output_dir.mkdir(parents=True, exist_ok=False)
    all_outputs = {}
    for split_name, workflows in run_splits.items():
        rows_out = [solve_instance(workflow, src_cfg, sensors, float(cfg["chance_limit"]))
                    for workflow in workflows]
        all_outputs[split_name] = rows_out
        (args.output_dir / f"{split_name}.json").write_text(
            json.dumps(rows_out, indent=2) + "\n", encoding="utf-8")
    summary = {}
    method_names = ("best_single_sensor_deterministic", "rbpf_deterministic",
                    "best_single_sensor_randomized", "rbpf_randomized")
    for split_name, rows_out in all_outputs.items():
        summary[split_name] = {
            method: paired_bootstrap(rows_out, method,
                                     "no_inspection_randomized" if method.endswith("randomized")
                                     else "no_inspection_deterministic",
                                     int(cfg["bootstrap_replicates"]),
                                     int(cfg["seed"]) + (0 if split_name == "development" else 1))
            for method in method_names
        }
        summary[split_name]["workflow_count"] = len(rows_out)
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n",
                                                    encoding="utf-8")
    try:
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = "unknown"
    manifest = {
        "run_id": cfg["run_id"], "source_revision": revision,
        "config_sha256": hashlib.sha256(args.config.read_bytes()).hexdigest(),
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "algorithm_sha256": hashlib.sha256((ROOT / "src/finagentops/simulation/pandora_frontier.py").read_bytes()).hexdigest(),
        "data_sha256": hashlib.sha256(data_path.read_bytes()).hexdigest(),
        "source_config_sha256": hashlib.sha256((ROOT / cfg["source_config"]).read_bytes()).hexdigest(),
        "heldout_metadata_sha256": hashlib.sha256(metadata_path.read_bytes()).hexdigest(),
        "python": platform.python_version(), "platform": platform.platform(),
        "cpu_only": True, "gpu_or_paid_resources": False,
        "evidence_status": "trace-derived workflow inputs; uncalibrated synthetic GPU economics and inspection channel",
        "quality_equivalent": False,
        "selected_workflows": {split: [f"{x['domain']}/{x['run_id']}" for x in wf]
                               for split, wf in run_splits.items()},
        "bootstrap_replicates": cfg["bootstrap_replicates"], "bootstrap_seed": cfg["seed"],
        "output_dir": str(args.output_dir.relative_to(ROOT)),
    }
    (args.output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                    encoding="utf-8")
    print(json.dumps({"outputs": sorted(all_outputs), "summary": summary,
                      "manifest": manifest}, indent=2))


if __name__ == "__main__":
    main()
