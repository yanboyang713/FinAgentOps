#!/usr/bin/env python3
"""Generate trace-derived small workload cost/violation matrices and exact VOI."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from finagentops.simulation.inference_economics import (  # noqa: E402
    InferenceEndpoint, ModelSpec, exact_information_values,
)
from finagentops.simulation.chance_constrained_information import (  # noqa: E402
    solve_finite_policy_frontier,
)
from finagentops.simulation.workload_economics import (  # noqa: E402
    ScenarioState, generate_workflow_decision_instance,
)
from finagentops.evaluation.analyze_inference_reference import (  # noqa: E402
    split_development_workflows,
)


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def select_development_workflows(rows: list[dict], heldout: list[dict], limit: int,
                                 max_nodes: int) -> list[dict]:
    dev = [row for row in split_development_workflows(rows, heldout)
           if (0 < len(row.get("nodes", [])) <= max_nodes
               and all(int(n.get("output_tokens", 0)) >= 1 for n in row["nodes"]))]
    # Deterministic exploratory selector: cycle sorted pattern/domain buckets
    # and take each bucket's lowest run_id first. This is not random sampling.
    groups: dict[tuple[str, str], list[dict]] = {}
    for row in sorted(dev, key=lambda x: (x.get("pattern", ""), x.get("domain", ""), x["run_id"])):
        groups.setdefault((row.get("pattern", ""), row.get("domain", "")), []).append(row)
    buckets = [iter(group) for group in groups.values()]
    selected: list[dict] = []
    while len(selected) < limit:
        moved = False
        for bucket in buckets:
            if len(selected) >= limit:
                break
            try:
                selected.append(next(bucket))
                moved = True
            except StopIteration:
                continue
        if not moved:
            break
    return selected


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=ROOT / "configs/integrated_economics/development.json")
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "results/integrated_economics_corrected_20261211T1055")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    data_path, heldout_path = ROOT / config["data_file"], ROOT / config["heldout_metadata"]
    rows = load_jsonl(data_path)
    heldout_meta = json.loads(heldout_path.read_text(encoding="utf-8"))
    heldout = heldout_meta["workflows"]
    dev_rows = split_development_workflows(rows, heldout)
    workflows = select_development_workflows(rows, heldout, config["maximum_workflows"],
                                             config["maximum_nodes"])
    model = ModelSpec(**config["model"])
    api = InferenceEndpoint("trace-api", "external_api", "trace_mixture", "unknown",
                            model_revision="unknown", billing_mode="tokens")
    gpu = InferenceEndpoint(**config["gpu_endpoint"])
    states = [ScenarioState(**row) for row in config["state_scenarios"]]
    state_names = [state.name for state in states]
    obs_names = [f"signal_{i}" for i in range(len(config["observation_likelihood"]))]
    likelihood = {obs: dict(zip(state_names, row))
                  for obs, row in zip(obs_names, config["observation_likelihood"])}

    args.output_dir.mkdir(parents=True, exist_ok=False)
    matrix_rows, summary_rows = [], []
    evaluation_count = 0
    max_actions_observed = 0
    for workflow in workflows:
        instance = generate_workflow_decision_instance(
            workflow, model, api, gpu, states, config["observation_likelihood"],
            deadline_factor=config["deadline_factor"],
            arrival_rate_per_second=config["arrival_rate_per_second"],
            max_nodes=config["maximum_nodes"],
        )
        evaluation_count += len(instance.action_names) * len(instance.state_names)
        max_actions_observed = max(max_actions_observed, len(instance.action_names))
        costs = {action: dict(zip(instance.state_names, values))
                 for action, values in zip(instance.action_names, instance.costs)}
        voi = exact_information_values(dict(zip(instance.state_names, instance.prior)), costs, likelihood)
        for action_i, action in enumerate(instance.action_names):
            for state_i, state_name in enumerate(instance.state_names):
                matrix_rows.append({
                    "workflow_id": instance.workflow_id, "action": action,
                    "state": state_name, "prior": instance.prior[state_i],
                    "cost_usd_proxy": instance.costs[action_i][state_i],
                    "api_execution_usd": instance.api_expenditures[action_i][state_i],
                    "gpu_execution_usd_proxy": instance.gpu_expenditures_proxy[action_i][state_i],
                    "fixed_provisioning_usd": 0.0,
                    "network_transfer_usd": 0.0,
                    "information_acquisition_usd": 0.0,
                    "slo_penalty_usd": 0.0,
                    "violation": instance.violations[action_i][state_i],
                    "makespan_seconds": instance.makespans_seconds[action_i][state_i],
                })
        best_action = min(costs, key=lambda a: sum(instance.prior[i] * costs[a][s]
                                                   for i, s in enumerate(instance.state_names)))
        risk_neutral_switch_probability = 0.0
        for obs, posterior in voi.posterior_by_observation.items():
            posterior_action = min(instance.action_names, key=lambda a: sum(
                posterior[s] * costs[a][s] for s in instance.state_names))
            p_obs = sum(instance.prior[i] * likelihood[obs][s]
                        for i, s in enumerate(instance.state_names))
            if posterior_action != best_action:
                risk_neutral_switch_probability += p_obs
        actions = list(instance.action_names)
        states_by_action = [list(values) for values in instance.costs]
        risks_by_action = [list(values) for values in instance.violations]
        p_signal, signal_labels, joint_costs, joint_risks = [], [], [], []
        for state_i, state_name in enumerate(instance.state_names):
            for obs_name, by_state in likelihood.items():
                p_signal.append(instance.prior[state_i] * by_state[state_name])
                signal_labels.append(obs_name)
                joint_costs.append([values[state_i] for values in states_by_action])
                joint_risks.append([values[state_i] for values in risks_by_action])
        chance_limit = float(config["chance_limit"])
        no_info = solve_finite_policy_frontier(
            [*instance.prior], ["none"] * len(instance.state_names), actions,
            [[values[s] for values in states_by_action] for s in range(len(instance.state_names))],
            [[values[s] for values in risks_by_action] for s in range(len(instance.state_names))],
            chance_limit,
        )
        noisy_policy = solve_finite_policy_frontier(
            p_signal, signal_labels, actions, joint_costs, joint_risks, chance_limit,
        )
        pi_policy = solve_finite_policy_frontier(
            list(instance.prior), list(instance.state_names), actions,
            [[values[s] for values in states_by_action] for s in range(len(instance.state_names))],
            [[values[s] for values in risks_by_action] for s in range(len(instance.state_names))],
            chance_limit,
        )
        no_info_action = no_info.actions_by_signal[0][1]
        observed_action = dict(noisy_policy.actions_by_signal)
        signal_mass = {name: sum(p_signal[i] for i, label in enumerate(signal_labels) if label == name)
                       for name in dict.fromkeys(signal_labels)}
        switch_probability = sum(mass for name, mass in signal_mass.items()
                                 if observed_action[name] != no_info_action)
        inspection_fee = float(config["inspection_fee_usd_proxy"])
        pointwise_actions = {
            state: min(instance.action_names, key=lambda a: costs[a][state])
            for state in instance.state_names
        }
        pointwise_violation = sum(
            instance.prior[s] * instance.violations[instance.action_names.index(pointwise_actions[state])][s]
            for s, state in enumerate(instance.state_names)
        )
        summary_rows.append({
            "workflow_id": instance.workflow_id,
            "domain": workflow["domain"], "pattern": workflow["pattern"],
            "node_count": len(workflow["nodes"]), "action_count": len(instance.action_names),
            "prior_optimal_cost_usd_proxy": voi.prior_optimal_cost,
            "perfect_information_cost_usd_proxy": voi.perfect_information_cost,
            "evpi_usd_proxy": voi.evpi,
            "noisy_observation_cost_usd_proxy": voi.noisy_observation_cost,
            "gross_voi_usd_proxy": voi.gross_voi,
            "net_voi_at_scenario_fee_usd_proxy": voi.gross_voi - inspection_fee,
            "risk_neutral_placement_switch_probability": risk_neutral_switch_probability,
            "shared_chance_deterministic_placement_switch_probability": switch_probability,
            "shared_chance_no_info_cost_usd_proxy": no_info.expected_cost,
            "shared_chance_observation_cost_usd_proxy": noisy_policy.expected_cost,
            "shared_chance_perfect_state_cost_usd_proxy": pi_policy.expected_cost,
            "shared_chance_gross_voi_usd_proxy": no_info.expected_cost - noisy_policy.expected_cost,
            "shared_chance_evpi_usd_proxy": no_info.expected_cost - pi_policy.expected_cost,
            "shared_chance_violation_probability_after_signal": noisy_policy.violation_probability,
            "pointwise_cost_minimum_policy_violation_probability": pointwise_violation,
            "pointwise_cost_minimum_chance_feasible": pointwise_violation <= chance_limit,
            "best_prior_action": best_action,
            "quality_equivalent": instance.quality_equivalent,
            "posterior_by_observation": voi.posterior_by_observation,
        })
    (args.output_dir / "cost_violation_matrices.json").write_text(
        json.dumps(matrix_rows, indent=2) + "\n", encoding="utf-8")
    (args.output_dir / "workflow_voi.json").write_text(
        json.dumps(summary_rows, indent=2) + "\n", encoding="utf-8")
    try:
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = "unknown"
    manifest = {
        "run_id": config["run_id"], "source_revision": revision,
        "data_sha256": hashlib.sha256(data_path.read_bytes()).hexdigest(),
        "config_sha256": hashlib.sha256(args.config.read_bytes()).hexdigest(),
        "heldout_id_count": len(heldout), "development_population": len(rows) - len(heldout),
        "eligible_development_population": sum(
            0 < len(x.get("nodes", [])) <= config["maximum_nodes"]
            and all(int(n.get("output_tokens", 0)) >= 1 for n in x["nodes"])
            for x in dev_rows),
        "excluded_zero_output_workflows": sum(
            0 < len(x.get("nodes", [])) <= config["maximum_nodes"]
            and any(int(n.get("output_tokens", 0)) < 1 for n in x["nodes"])
            for x in dev_rows),
        "selected_workflows": [f"{x.get('domain', 'unknown')}/{x['run_id']}" for x in workflows],
        "selected_pattern_counts": {pattern: sum(x.get("pattern") == pattern for x in workflows)
                                    for pattern in sorted({x.get("pattern", "") for x in workflows})},
        "selected_workflow_count": len(workflows), "state_count": len(states),
        "max_actions": max_actions_observed,
        "total_state_action_evaluations": evaluation_count,
        "python": platform.python_version(), "platform": platform.platform(),
        "evidence_status": "trace-ledger inputs + uncalibrated synthetic GPU/uncertainty scenario",
        "quality_equivalence": False,
        "working_tree_dirty": bool(subprocess.check_output(
            ["git", "status", "--porcelain"], cwd=ROOT, text=True).strip()),
        "implementation_sha256": hashlib.sha256(
            (ROOT / "src/finagentops/simulation/workload_economics.py").read_bytes()).hexdigest(),
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    (args.output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output_dir": str(args.output_dir), "workflows": len(workflows),
                      "state_action_evaluations": manifest["total_state_action_evaluations"]}, indent=2))


if __name__ == "__main__":
    main()
