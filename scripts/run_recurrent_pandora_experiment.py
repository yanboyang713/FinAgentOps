#!/usr/bin/env python3
"""Run recurrent risk-budgeted Pandora tests on workflow-generated economics.

This experiment uses trace-derived DAG/token/API ledger inputs with the existing
uncalibrated GPU scenario and an explicitly synthetic state transition and
availability probe. It does not claim measured cloud savings or equivalent
API/local model quality.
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
    InspectionSensor, solve_recurrent_pandora_frontier,
)
from finagentops.simulation.workload_economics import (  # noqa: E402
    ScenarioState, generate_workflow_decision_instance,
)


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def select_splits(rows: list[dict], heldout_meta: list[dict], limit: int,
                  max_nodes: int) -> tuple[list[dict], list[dict]]:
    heldout_keys = {(x["domain"], x["run_id"]) for x in heldout_meta}
    eligible = [x for x in rows if 0 < len(x.get("nodes", [])) <= max_nodes
                and all(int(n.get("output_tokens", 0)) >= 1 for n in x["nodes"])]

    def take(candidates):
        groups: dict[str, list[dict]] = {}
        for row in sorted(candidates, key=lambda x: (x.get("pattern", ""),
                                                      x.get("domain", ""), x["run_id"])):
            groups.setdefault(row.get("pattern", "unknown"), []).append(row)
        selected, offset = [], 0
        keys = sorted(groups)
        while len(selected) < limit:
            progressed = False
            for key in keys:
                if offset < len(groups[key]) and len(selected) < limit:
                    selected.append(groups[key][offset])
                    progressed = True
            if not progressed:
                break
            offset += 1
        return selected

    return (take([x for x in eligible if (x.get("domain"), x["run_id"]) not in heldout_keys]),
            take([x for x in eligible if (x.get("domain"), x["run_id"]) in heldout_keys]))


def make_sensors(experiment_config: dict, source_config: dict,
                 state_names: tuple[str, ...]) -> tuple[InspectionSensor, ...]:
    fee = float(experiment_config["inspection_fee_per_sensor_usd_proxy"])
    base_signal = InspectionSensor(
        "synthetic_compute_signal", fee,
        tuple(tuple(float(x) for x in row)
              for row in source_config["observation_likelihood"]),
    )
    accuracy = float(experiment_config["availability_probe_accuracy"])
    is_available = tuple(name != "unavailable" for name in state_names)
    availability = InspectionSensor(
        "synthetic_gpu_availability_probe", fee,
        (tuple(accuracy if up else 1.0 - accuracy for up in is_available),
         tuple(1.0 - accuracy if up else accuracy for up in is_available)),
    )
    return base_signal, availability


def build_transition(prior: tuple[float, ...], persistence: float):
    if not 0 <= persistence <= 1:
        raise ValueError("state_persistence must lie in [0,1]")
    n = len(prior)
    return tuple(tuple(persistence * float(i == j) + (1.0 - persistence) * prior[j]
                       for j in range(n)) for i in range(n))


def entropy(probabilities: list[float]) -> float:
    return -math.fsum(p * math.log2(p) for p in probabilities if p > 0)


def evaluate_policy(policy: tuple, prior: tuple[float, ...], transition,
                    operating_cost, risks, switching, sensors):
    n_states = len(prior)
    memo = {}

    def recurse(node: tuple, previous: int | None, failed_before: bool):
        key = (node, previous, failed_before)
        if key in memo:
            return memo[key]
        tag = node[0]
        if tag == 2:
            result = tuple((0.0, 0.0, float(failed_before), 0.0)
                           for _ in range(n_states))
        elif tag == 1:
            _, sensor_index, branches = node
            sensor = sensors[sensor_index]
            child_values = {y: recurse(child, previous, failed_before)
                            for y, child in branches}
            current = []
            for z in range(n_states):
                acc = [0.0, sensor.cost, 0.0, 0.0]
                for y, likelihood in enumerate(sensor.likelihood):
                    p_y = likelihood[z]
                    if p_y == 0:
                        continue
                    child = child_values[y]
                    for k in (0, 1, 2, 3):
                        acc[k] += p_y * child[z][k]
                current.append(tuple(acc))
            result = tuple(current)
        elif tag == 0:
            _, action, event_branches = node
            future_values = {
                event: recurse(child, action, failed_before or bool(event))
                for event, child in event_branches
            }
            current = []
            for z in range(n_states):
                switch_cost = 0.0 if previous is None else switching[previous][action]
                expected = [operating_cost[z][action] + switch_cost,
                            0.0, 0.0,
                            float(previous is not None and previous != action)]
                for event, event_probability in (
                    (False, 1.0 - risks[z][action]),
                    (True, risks[z][action]),
                ):
                    future = tuple(math.fsum(
                        transition[z][zp] * future_values[int(event)][zp][k]
                        for zp in range(n_states)
                    ) for k in range(4))
                    for k in range(4):
                        expected[k] += event_probability * future[k]
                current.append((
                    expected[0], expected[1], expected[2], expected[3],
                ))
            result = tuple(current)
        else:
            raise ValueError(f"unknown policy node tag {tag}")
        memo[key] = result
        return result

    values = recurse(policy, None, False)
    names = ("operational_cost_usd_proxy", "inspection_cost_usd_proxy",
             "violation_probability", "expected_switch_count")
    expected = {names[k]: math.fsum(prior[z] * values[z][k] for z in range(n_states))
                for k in range(4)}
    expected["total_cost_usd_proxy"] = (expected["operational_cost_usd_proxy"]
                                         + expected["inspection_cost_usd_proxy"])
    expected["expected_inspection_count"] = (expected["inspection_cost_usd_proxy"]
                                              / sensors[0].cost if sensors else 0.0)
    return expected


def collect_solution(label: str, result, policy_class: str, prior, transition,
                     costs, risks, switching, sensors, epsilon):
    if policy_class == "deterministic":
        if result.deterministic is None:
            return None
        raw_policies = ((1.0, result.deterministic.policy),)
    else:
        raw_policies = result.randomized_policy_mixture
        if not raw_policies:
            return None
    keys = ("operational_cost_usd_proxy", "inspection_cost_usd_proxy",
            "violation_probability", "expected_switch_count",
            "total_cost_usd_proxy", "expected_inspection_count")
    vals = {key: math.fsum(weight * evaluate_policy(policy, prior, transition,
                                                   costs, risks, switching, sensors)[key]
                            for weight, policy in raw_policies) for key in keys}
    vals.update({"method": label, "policy_class": policy_class,
                 "slo_feasible": vals["violation_probability"] <= epsilon + 1e-10})
    return vals


def solve_workflow(workflow: dict, config: dict, source: dict,
                   sensors_both: tuple[InspectionSensor, ...],
                   chance_limit: float) -> dict:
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
    horizon = int(config["horizon"])
    summary = {}
    runtimes = {}
    diagnostics = {}

    def solve(label, sensors):
        started = time.perf_counter()
        solved = solve_recurrent_pandora_frontier(
            prior, transition, instance.action_names, costs, risks, sensors,
            horizon, chance_limit, switching,
        )
        runtimes[label] = time.perf_counter() - started
        diagnostics[label] = {"frontier_size": len(solved.frontier),
                              "expanded_states": solved.expanded_states,
                              "max_frontier_size": solved.max_frontier_size}
        det = collect_solution(f"{label}_deterministic", solved, "deterministic",
                               prior, transition, costs, risks, switching, sensors,
                               chance_limit)
        rnd = collect_solution(f"{label}_randomized", solved, "randomized",
                               prior, transition, costs, risks, switching, sensors,
                               chance_limit)
        if det is not None:
            summary[f"{label}_deterministic"] = det
        if rnd is not None:
            summary[f"{label}_randomized"] = rnd
        return solved

    no_info = solve("no_inspection", ())
    singleton_solutions = []
    for i, sensor in enumerate(sensors_both):
        singleton_solutions.append((i, solve(f"single_{sensor.name}", (sensor,))))
    joint = solve("rbpf", sensors_both)

    def val(solved, randomized=False):
        return (solved.randomized_expected_cost if randomized
                else solved.deterministic_expected_cost)

    best_det = min(singleton_solutions,
                   key=lambda item: math.inf if val(item[1]) is None else val(item[1]))
    best_rnd = min(singleton_solutions,
                   key=lambda item: math.inf if val(item[1], True) is None else val(item[1], True))
    best_sensor = sensors_both[best_det[0]].name
    best_rnd_sensor = sensors_both[best_rnd[0]].name
    summary["best_single_sensor_deterministic"] = summary.get(
        f"single_{best_sensor}_deterministic")
    summary["best_single_sensor_randomized"] = summary.get(
        f"single_{best_rnd_sensor}_randomized")

    # Uncertainty-guided policy selects the sensor with highest prior-predictive
    # Shannon entropy, then optimizes its full recurrent use under the same risk
    # constraint. This isolates sensor ranking from deployment optimization.
    sensor_entropy = []
    for sensor in sensors_both:
        p_y = [math.fsum(prior[z] * row[z] for z in range(len(prior)))
               for row in sensor.likelihood]
        sensor_entropy.append(-math.fsum(p * math.log2(p) for p in p_y if p > 0))
    entropy_i = max(range(len(sensors_both)), key=lambda i: (sensor_entropy[i], -i))
    entropy_name = sensors_both[entropy_i].name
    summary["uncertainty_guided_deterministic"] = summary.get(
        f"single_{entropy_name}_deterministic")

    # Periodic baseline: inspect the selected singleton sensor every epoch.
    # This is the exact best policy under that fixed sensor set, not a heuristic
    # policy that is assumed to be globally optimal.
    summary["periodic_best_single_sensor_deterministic"] = dict(
        summary.get(f"single_{best_sensor}_deterministic") or {})
    if summary["periodic_best_single_sensor_deterministic"]:
        summary["periodic_best_single_sensor_deterministic"]["method"] = "periodic_best_single_sensor_deterministic"

    # Perfect observation of the current state at every epoch, free; upper bound.
    identity = tuple(tuple(float(y == z) for z in range(len(prior)))
                     for y in range(len(prior)))
    pi_sensor = InspectionSensor("perfect_state_oracle", 0.0, identity)
    pi = solve("perfect_information", (pi_sensor,))

    baseline_det = summary.get("no_inspection_deterministic")
    baseline_rnd = summary.get("no_inspection_randomized")
    for label, method in list(summary.items()):
        if method is None:
            continue
        is_random = method["policy_class"] == "randomized"
        baseline = baseline_rnd if is_random else baseline_det
        if baseline is None:
            method["gross_voi_usd_proxy"] = None
            method["net_voi_usd_proxy"] = None
            continue
        method["gross_voi_usd_proxy"] = (baseline["operational_cost_usd_proxy"]
                                          - method["operational_cost_usd_proxy"])
        method["net_voi_usd_proxy"] = (baseline["total_cost_usd_proxy"]
                                        - method["total_cost_usd_proxy"])

    # Cross-check the selected DP vector against a separately evaluated policy.
    for label, solved in (("no_inspection", no_info), ("rbpf", joint)):
        for policy_class, signature in (("deterministic", solved.deterministic),):
            if signature is not None:
                evaluated = evaluate_policy(signature.policy, prior, transition,
                                            costs, risks, switching,
                                            () if label == "no_inspection" else sensors_both)
                dp_cost = math.fsum(prior[z] * signature.cost_by_state[z]
                                    for z in range(len(prior)))
                dp_risk = math.fsum(prior[z] * signature.violation_by_state[z]
                                    for z in range(len(prior)))
                if not math.isclose(dp_cost, evaluated["total_cost_usd_proxy"],
                                    rel_tol=1e-9, abs_tol=1e-12):
                    raise AssertionError(f"policy cost cross-check failed for {label}")
                if not math.isclose(dp_risk, evaluated["violation_probability"],
                                    rel_tol=1e-9, abs_tol=1e-12):
                    raise AssertionError(f"policy risk cross-check failed for {label}")

    return {
        "workflow_id": instance.workflow_id, "domain": workflow["domain"],
        "pattern": workflow["pattern"], "node_count": len(workflow["nodes"]),
        "action_count": len(instance.action_names), "state_count": len(instance.state_names),
        "quality_equivalent": instance.quality_equivalent,
        "state_names": instance.state_names, "prior": prior,
        "transition": transition, "horizon": horizon, "chance_limit_any_slo_violation": chance_limit,
        "methods": summary, "runtime_seconds": runtimes,
        "frontier_diagnostics": diagnostics,
        "selected_single_sensor": best_sensor,
        "selected_single_randomized_sensor": best_rnd_sensor,
        "uncertainty_guided_sensor": entropy_name,
        "sensor_entropies_bits": {x.name: sensor_entropy[i]
                                  for i, x in enumerate(sensors_both)},
    }


def paired_bootstrap(rows, method, baseline, reps, seed):
    deltas = []
    for row in rows:
        candidate = row["methods"].get(method)
        reference = row["methods"].get(baseline)
        if candidate is None or reference is None or not candidate["slo_feasible"]:
            continue
        deltas.append(reference["total_cost_usd_proxy"] - candidate["total_cost_usd_proxy"])
    if not deltas:
        return {"n": 0, "mean_savings_usd_proxy": None, "ci95": None}
    rng = random.Random(seed)
    means = sorted(math.fsum(rng.choice(deltas) for _ in deltas) / len(deltas)
                   for _ in range(reps))
    return {"n": len(deltas), "mean_savings_usd_proxy": statistics.fmean(deltas),
            "ci95": [means[int(.025 * (reps - 1))], means[int(.975 * (reps - 1))]],
            "scope": "paired bootstrap over selected workflow clusters; synthetic parameters fixed"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path,
                        default=ROOT / "configs/pandora_frontier/recurrent_development.json")
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "results/pandora_frontier_20261211/recurrent_v1")
    parser.add_argument("--split", choices=("development", "heldout", "both"), default="development")
    parser.add_argument("--pattern", choices=("sequential", "supervisor", "parallel"),
                        help="development pilot filter; held-out runs must include all patterns")
    parser.add_argument("--limit", type=int, help="temporary development-workflow limit; do not use for held-out")
    args = parser.parse_args()
    if not args.config.is_absolute():
        args.config = ROOT / args.config
    if not args.output_dir.is_absolute():
        args.output_dir = ROOT / args.output_dir
    args.output_dir = args.output_dir.resolve()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    source = json.loads((ROOT / config["source_config"]).read_text(encoding="utf-8"))
    data_path = ROOT / config["data_file"]
    metadata_path = ROOT / config["heldout_metadata"]
    workflows = load_jsonl(data_path)
    heldout_meta = json.loads(metadata_path.read_text(encoding="utf-8"))["workflows"]
    dev, heldout = select_splits(workflows, heldout_meta,
                                 int(config["maximum_workflows_per_split"]),
                                 int(config["maximum_nodes"]))
    sensors = make_sensors(config, source, tuple(x["name"] for x in source["state_scenarios"]))
    split_map = {"development": dev, "heldout": heldout}
    selected = split_map if args.split == "both" else {args.split: split_map[args.split]}
    if args.pattern is not None:
        if args.split != "development":
            parser.error("--pattern is only permitted for development pilots")
        selected = {"development": [w for w in selected["development"]
                                    if w.get("pattern") == args.pattern]}
    if args.limit is not None:
        if args.split == "heldout" or args.split == "both":
            parser.error("--limit is only permitted for a development-only pilot")
        selected = {"development": selected["development"][:args.limit]}
    args.output_dir.mkdir(parents=True, exist_ok=False)
    records = {}
    for split, items in selected.items():
        records[split] = [solve_workflow(w, config, source, sensors,
                                         float(config["chance_limit_any_slo_violation"]))
                          for w in items]
        (args.output_dir / f"{split}.json").write_text(
            json.dumps(records[split], indent=2) + "\n", encoding="utf-8")
    methods = ("rbpf_deterministic", "best_single_sensor_deterministic",
               "rbpf_randomized", "best_single_sensor_randomized")
    summaries = {}
    for split, items in records.items():
        summaries[split] = {
            name: paired_bootstrap(
                items, name,
                "no_inspection_randomized" if name.endswith("randomized")
                else "no_inspection_deterministic",
                int(config["bootstrap_replicates"]),
                int(config["seed"]) + (split == "heldout"),
            ) for name in methods
        }
        summaries[split]["rbpf_incremental_vs_best_single_deterministic"] = paired_bootstrap(
            items, "rbpf_deterministic", "best_single_sensor_deterministic",
            int(config["bootstrap_replicates"]), int(config["seed"]) + 2,
        )
        summaries[split]["rbpf_incremental_vs_best_single_randomized"] = paired_bootstrap(
            items, "rbpf_randomized", "best_single_sensor_randomized",
            int(config["bootstrap_replicates"]), int(config["seed"]) + 3,
        )
        summaries[split]["workflow_count"] = len(items)
    (args.output_dir / "summary.json").write_text(json.dumps(summaries, indent=2) + "\n",
                                                    encoding="utf-8")
    try:
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = "unknown"
    manifest = {
        "run_id": config["run_id"], "source_revision": revision,
        "algorithm_sha256": hashlib.sha256((ROOT / "src/finagentops/simulation/pandora_frontier.py").read_bytes()).hexdigest(),
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "config_sha256": hashlib.sha256(args.config.read_bytes()).hexdigest(),
        "source_config_sha256": hashlib.sha256((ROOT / config["source_config"]).read_bytes()).hexdigest(),
        "data_sha256": hashlib.sha256(data_path.read_bytes()).hexdigest(),
        "heldout_metadata_sha256": hashlib.sha256(metadata_path.read_bytes()).hexdigest(),
        "selected_workflows": {split: [f"{x['domain']}/{x['run_id']}" for x in items]
                               for split, items in selected.items()},
        "python": platform.python_version(), "platform": platform.platform(),
        "cpu_only": True, "paid_resources": False,
        "evidence_status": "trace-derived workflow inputs; uncalibrated synthetic compute/observation/transition economics",
        "quality_equivalent": False, "bootstrap_seed": config["seed"],
        "bootstrap_replicates": config["bootstrap_replicates"],
        "output_dir": str(args.output_dir.relative_to(ROOT)),
    }
    (args.output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                    encoding="utf-8")
    print(json.dumps({"summary": summaries, "manifest": manifest}, indent=2))


if __name__ == "__main__":
    main()
