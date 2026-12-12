#!/usr/bin/env python3
"""Cross-check the corrected frontier on one existing development workflow."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import resource
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from finagentops.simulation.inference_economics import InferenceEndpoint, ModelSpec
from finagentops.simulation.pandora_frontier import solve_recurrent_pandora_frontier
from finagentops.simulation.pandora_price_search import (
    _nondominated_action_indices,
    solve_risk_constrained_pandora,
)
from finagentops.simulation.workload_economics import (
    ScenarioState,
    generate_workflow_decision_instance,
)
from run_recurrent_pandora_experiment import build_transition, load_jsonl, make_sensors


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/pandora_frontier/recurrent_frontier_workload_crosscheck_20261212.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    output = args.output if args.output.is_absolute() else ROOT / args.output
    run_config = json.loads(config_path.read_text())
    base_path = ROOT / run_config["base_config"]
    base = json.loads(base_path.read_text())
    source_path = ROOT / base["source_config"]
    source = json.loads(source_path.read_text())
    workflows = load_jsonl(ROOT / base["data_file"])
    matches = [w for w in workflows
               if f"{w['domain']}/{w['run_id']}" == run_config["workflow_id"]]
    if len(matches) != 1:
        raise ValueError("configured workflow ID must identify exactly one trace")
    workflow = matches[0]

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
    transition = build_transition(prior, run_config["state_persistence"])
    costs_full = tuple(tuple(instance.costs[a][z]
                             for a in range(len(instance.action_names)))
                       for z in range(len(instance.state_names)))
    risks_full = tuple(tuple(instance.violations[a][z]
                             for a in range(len(instance.action_names)))
                       for z in range(len(instance.state_names)))
    keep = _nondominated_action_indices(costs_full, risks_full)
    actions = tuple(instance.action_names[i] for i in keep)
    costs = tuple(tuple(row[i] for i in keep) for row in costs_full)
    risks = tuple(tuple(row[i] for i in keep) for row in risks_full)
    sensor_names = tuple(x["name"] for x in source["state_scenarios"])
    sensors = make_sensors(base, source, sensor_names)
    switching = tuple(tuple(0.0 for _ in actions) for _ in actions)
    horizon = int(run_config["horizon"])
    epsilon = float(run_config["chance_limit"])

    start = time.perf_counter()
    cpu_start = resource.getrusage(resource.RUSAGE_SELF).ru_utime
    timed_out = False

    def timeout_handler(signum, frame):
        raise TimeoutError("CORR-04 workload cross-check cap reached")

    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(int(run_config["wall_cap_seconds"]))
    try:
        frontier = solve_recurrent_pandora_frontier(
            prior, transition, actions, costs, risks, sensors, horizon, epsilon,
            switching,
        )
        priced = solve_risk_constrained_pandora(
            prior, transition, actions, costs, risks, sensors, horizon, epsilon,
            switching, max_price_iterations=int(base.get("price_search_iterations", 36)),
            absolute_duality_gap=float(base.get("duality_gap_tolerance", 1e-8)),
            relative_duality_gap=float(base.get("duality_gap_tolerance", 1e-8)),
        )
    except TimeoutError:
        timed_out = True
        frontier = priced = None
    finally:
        signal.alarm(0)

    record = {
        "run_id": run_config["run_id"],
        "status": "timeout" if timed_out else "complete",
        "evaluation_status": "single development workflow solver integration check; synthetic/unmatched economics",
        "repository_revision": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip(),
        "config_path": str(config_path.relative_to(ROOT)),
        "config_sha256": sha256(config_path),
        "base_config_sha256": sha256(base_path),
        "source_config_sha256": sha256(source_path),
        "source_workflow_id": run_config["workflow_id"],
        "workflow_sha256": hashlib.sha256(
            json.dumps(workflow, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
        "frontier_sha256": sha256(ROOT / "src/finagentops/simulation/pandora_frontier.py"),
        "price_search_sha256": sha256(ROOT / "src/finagentops/simulation/pandora_price_search.py"),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "python": sys.version,
        "platform": platform.platform(),
        "cpu_only": True,
        "gpu_or_paid_resources": False,
        "wall_seconds": time.perf_counter() - start,
        "user_cpu_seconds": resource.getrusage(resource.RUSAGE_SELF).ru_utime - cpu_start,
        "state_count": len(prior),
        "original_action_count": len(instance.action_names),
        "retained_action_indices": keep,
        "retained_action_count": len(actions),
        "action_labels": [str(x) for x in actions],
        "prior": prior,
        "transition": transition,
        "costs_state_action": costs,
        "violation_state_action": risks,
        "sensors": [
            {"name": s.name, "fee": s.cost, "likelihood_outcome_state": s.likelihood}
            for s in sensors
        ],
        "horizon": horizon,
        "chance_limit": epsilon,
    }
    if not timed_out:
        record["frontier"] = {
            "feasible": frontier.randomized_expected_cost is not None,
            "randomized_cost": frontier.randomized_expected_cost,
            "randomized_risk": frontier.randomized_violation_probability,
            "frontier_size": len(frontier.frontier),
            "expanded_states": frontier.expanded_states,
            "max_frontier_size": frontier.max_frontier_size,
        }
        record["risk_price"] = {
            "feasible": priced.feasible,
            "cost": priced.expected_cost,
            "risk": priced.violation_probability,
            "duality_gap": priced.duality_gap,
            "belief_states_evaluated": priced.belief_states_evaluated,
        }
        if priced.feasible != (frontier.randomized_expected_cost is not None):
            record["agreement"] = False
            raise AssertionError("solver feasibility does not agree")
        if priced.feasible:
            cost_delta = priced.expected_cost - frontier.randomized_expected_cost
            risk_delta = priced.violation_probability - frontier.randomized_violation_probability
            record["agreement"] = {
                "cost_delta": cost_delta,
                "risk_delta": risk_delta,
                "within_price_gap_plus_1e-8": abs(cost_delta) <= (priced.duality_gap or 0.0) + 1e-8,
                "risk_within_1e-9": abs(risk_delta) <= 1e-9,
            }
            if not record["agreement"]["within_price_gap_plus_1e-8"] or not record["agreement"]["risk_within_1e-9"]:
                raise AssertionError(f"solver values differ beyond tolerance: {record['agreement']}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(record, indent=2) + "\n")
    print(f"{record['status']}: wrote {output}")


if __name__ == "__main__":
    main()
