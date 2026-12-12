#!/usr/bin/env python3
"""Exact H=1 forced-sensor value under risk-neutral and shared-risk objectives."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import platform
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from finagentops.simulation.inference_economics import InferenceEndpoint, ModelSpec  # noqa: E402
from finagentops.simulation.pandora_frontier import (  # noqa: E402
    InspectionSensor,
    PolicySignature,
    solve_pandora_frontier,
)
from finagentops.simulation.workload_economics import (  # noqa: E402
    ScenarioState,
    generate_workflow_decision_instance,
)
from run_recurrent_pandora_experiment import load_jsonl, make_sensors, select_splits  # noqa: E402


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def best_policy(signatures: tuple[PolicySignature, ...], epsilon: float,
                *, randomized: bool) -> tuple[float, float] | None:
    """Return minimum (cost, risk), optionally over a root lottery of two trees."""
    if not signatures:
        return None
    candidates = []
    for sig in signatures:
        cost = sig.expected_cost
        risk = sig.violation_probability
        if risk <= epsilon + 1e-12:
            candidates.append((cost, risk))
    if randomized:
        for left in signatures:
            for right in signatures:
                r_low = min(left.violation_probability, right.violation_probability)
                r_high = max(left.violation_probability, right.violation_probability)
                if r_low > epsilon + 1e-12 or r_high <= epsilon + 1e-12:
                    continue
                if math.isclose(r_high, r_low, rel_tol=1e-12, abs_tol=1e-15):
                    continue
                high_sig = left if left.violation_probability == r_high else right
                low_sig = right if high_sig is left else left
                p_high = (epsilon - r_low) / (r_high - r_low)
                cost = (p_high * high_sig.expected_cost
                        + (1.0 - p_high) * low_sig.expected_cost)
                risk = p_high * r_high + (1.0 - p_high) * r_low
                candidates.append((cost, risk))
    return min(candidates, key=lambda item: (item[0], item[1])) if candidates else None


def forced_sensor_signatures(prior, actions, costs, risks, sensor):
    """Enumerate one-step action maps after a mandatory sensor observation.

    The general solver's Pareto frontier may discard a sensor-rooted policy
    because the no-inspection policy can imitate it without paying the fee.
    Enumerating the small H=1 action maps here preserves the forced-inspection
    comparison, including the always-ignore-the-signal policy.
    """
    n_worlds = len(prior)
    n_actions = len(actions)
    n_outcomes = len(sensor.likelihood)
    signatures = []
    for action_by_outcome in itertools.product(range(n_actions), repeat=n_outcomes):
        expected_cost = math.fsum(
            prior[z] * math.fsum(
                sensor.likelihood[y][z] * costs[z][action_by_outcome[y]]
                for y in range(n_outcomes)
            ) for z in range(n_worlds)
        )
        violation = math.fsum(
            prior[z] * math.fsum(
                sensor.likelihood[y][z] * risks[z][action_by_outcome[y]]
                for y in range(n_outcomes)
            ) for z in range(n_worlds)
        )
        policy = (1, 0, tuple((y, (0, action))
                             for y, action in enumerate(action_by_outcome)))
        signatures.append(PolicySignature(expected_cost, violation, policy))
    # Retain the nondominated forced-policy points. This does not compare them
    # against the no-inspection policy, so mandatory inspection remains visible.
    ordered = sorted(signatures, key=lambda s: (s.expected_cost,
                                                s.violation_probability,
                                                repr(s.policy)))
    frontier = []
    best_risk = math.inf
    for sig in ordered:
        if sig.violation_probability < best_risk - 1e-14:
            frontier.append(sig)
            best_risk = sig.violation_probability
    return tuple(frontier)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    output = args.output if args.output.is_absolute() else ROOT / args.output
    config = json.loads(config_path.read_text())
    base_path = ROOT / config["base_config"]
    base = json.loads(base_path.read_text())
    source_path = ROOT / base["source_config"]
    source = json.loads(source_path.read_text())
    trace_path = ROOT / base["data_file"]
    metadata_path = ROOT / base["heldout_metadata"]
    traces = load_jsonl(trace_path)
    heldout = json.loads(metadata_path.read_text())["workflows"]
    requested_ids = config.get("workflow_ids")
    selection_limit = len(traces) if requested_ids else int(config["workflow_limit"])
    development_pool, _ = select_splits(
        traces, heldout, selection_limit, int(base["maximum_nodes"])
    )
    if requested_ids:
        by_id = {f"{row.get('domain')}/{row['run_id']}": row
                 for row in development_pool}
        if len(set(requested_ids)) != len(requested_ids):
            raise ValueError("workflow_ids must be unique")
        missing = [workflow_id for workflow_id in requested_ids
                   if workflow_id not in by_id]
        if missing:
            raise ValueError(f"requested workflow IDs are absent or held out: {missing}")
        development = [by_id[workflow_id] for workflow_id in requested_ids]
    else:
        development = development_pool
    model = ModelSpec(**source["model"])
    api = InferenceEndpoint("trace-api", "external_api", "trace_mixture", "unknown",
                            model_revision="unknown", billing_mode="tokens")
    gpu = InferenceEndpoint(**source["gpu_endpoint"])
    states = tuple(ScenarioState(**x) for x in source["state_scenarios"])
    sensors = make_sensors(base, source, tuple(x.name for x in states))
    started = time.perf_counter()
    rows = []
    for workflow in development:
        instance = generate_workflow_decision_instance(
            workflow, model, api, gpu, states, source["observation_likelihood"],
            deadline_factor=source["deadline_factor"],
            arrival_rate_per_second=source["arrival_rate_per_second"],
            max_nodes=source["maximum_nodes"],
        )
        prior = tuple(instance.prior)
        actions = tuple(instance.action_names)
        costs = tuple(tuple(instance.costs[a][z] for a in range(len(actions)))
                      for z in range(len(instance.state_names)))
        risks = tuple(tuple(instance.violations[a][z] for a in range(len(actions)))
                      for z in range(len(instance.state_names)))
        epsilon = float(config["chance_limit"])
        no_signal = solve_pandora_frontier(prior, actions, costs, risks, (), epsilon)
        no_info_det = best_policy(no_signal.frontier, epsilon, randomized=False)
        no_info_rand = best_policy(no_signal.frontier, epsilon, randomized=True)
        risk_neutral_no_info = min(
            math.fsum(prior[z] * costs[z][a] for z in range(len(prior)))
            for a in range(len(actions))
        )
        sensor_results = {}
        for sensor in sensors:
            forced = forced_sensor_signatures(prior, actions, costs, risks, sensor)
            det = best_policy(forced, epsilon, randomized=False)
            rand = best_policy(forced, epsilon, randomized=True)

            # Check that combining the explicit no-inspection policies with
            # the enumerated mandatory-sensor policies recovers the general
            # exact one-sensor solver's optional-inspection optimum.
            exact = solve_pandora_frontier(
                prior, actions, costs, risks, (sensor,), epsilon
            )
            charged_forced = tuple(
                PolicySignature(sig.expected_cost + sensor.cost,
                                sig.violation_probability, sig.policy)
                for sig in forced
            )
            option_set = (*no_signal.frontier, *charged_forced)
            enum_det = best_policy(option_set, epsilon, randomized=False)
            enum_rand = best_policy(option_set, epsilon, randomized=True)
            exact_det = (None if exact.deterministic is None else
                         (exact.deterministic.expected_cost,
                          exact.deterministic.violation_probability))
            exact_rand = (exact.randomized_cost,
                          exact.randomized_violation_probability)
            for label, enumerated, oracle in (
                ("deterministic", enum_det, exact_det),
                ("randomized", enum_rand, exact_rand),
            ):
                if enumerated is None or oracle[0] is None:
                    assert enumerated is None and oracle[0] is None, \
                        f"{label} one-sensor feasibility mismatch for {instance.workflow_id}"
                else:
                    assert math.isclose(enumerated[0], oracle[0],
                                        rel_tol=1e-9, abs_tol=1e-10), \
                        f"{label} one-sensor cost mismatch for {instance.workflow_id}"
                    assert math.isclose(enumerated[1], oracle[1],
                                        rel_tol=1e-9, abs_tol=1e-10), \
                        f"{label} one-sensor risk mismatch for {instance.workflow_id}"

            # Risk-neutral expected cost with a forced observation, evaluated
            # directly from the generated state/action matrix.
            expected_operating = 0.0
            for y, likelihood in enumerate(sensor.likelihood):
                p_y = math.fsum(prior[z] * likelihood[z] for z in range(len(prior)))
                if p_y <= 0:
                    continue
                posterior = tuple(prior[z] * likelihood[z] / p_y
                                  for z in range(len(prior)))
                expected_operating += p_y * min(
                    math.fsum(posterior[z] * costs[z][a]
                              for z in range(len(prior)))
                    for a in range(len(actions))
                )
            sensor_results[sensor.name] = {
                "fee_usd_proxy": sensor.cost,
                "risk_neutral": {
                    "no_information_cost": risk_neutral_no_info,
                    "forced_signal_operating_cost": expected_operating,
                    "gross_voi_before_fee": risk_neutral_no_info - expected_operating,
                    "net_voi_after_fee": risk_neutral_no_info - expected_operating - sensor.cost,
                },
                "deterministic_shared_chance": {
                    "no_information_cost": (None if no_info_det is None else no_info_det[0]),
                    "forced_signal_total_cost": (None if det is None else det[0] + sensor.cost),
                    "forced_signal_operating_cost": (None if det is None else det[0]),
                    "gross_voi_before_fee": (None if no_info_det is None or det is None
                                             else no_info_det[0] - det[0]),
                    "net_voi_after_fee": (None if no_info_det is None or det is None
                                          else no_info_det[0] - det[0] - sensor.cost),
                    "forced_signal_risk": (None if det is None else det[1]),
                },
                "randomized_shared_chance": {
                    "no_information_cost": (None if no_info_rand is None else no_info_rand[0]),
                    "forced_signal_total_cost": (None if rand is None else rand[0] + sensor.cost),
                    "forced_signal_operating_cost": (None if rand is None else rand[0]),
                    "gross_voi_before_fee": (None if no_info_rand is None or rand is None
                                             else no_info_rand[0] - rand[0]),
                    "net_voi_after_fee": (None if no_info_rand is None or rand is None
                                          else no_info_rand[0] - rand[0] - sensor.cost),
                    "forced_signal_risk": (None if rand is None else rand[1]),
                },
                "forced_policy_frontier_count": len(forced),
                "optional_one_sensor_oracle": {
                    "deterministic": (None if exact.deterministic is None else {
                        "expected_total_cost": exact.deterministic.expected_cost,
                        "violation_probability": exact.deterministic.violation_probability,
                        "root_policy_tag": exact.deterministic.policy[0],
                        "root_sensor_index": (exact.deterministic.policy[1]
                                              if exact.deterministic.policy[0] == 1
                                              else None),
                    }),
                    "randomized_expected_total_cost": exact.randomized_cost,
                    "randomized_violation_probability": exact.randomized_violation_probability,
                    "randomized_root_policy_tags": [policy[0]
                        for _, policy in exact.randomized_policy_mixture],
                    "randomized_root_sensor_indices": [policy[1] if policy[0] == 1 else None
                        for _, policy in exact.randomized_policy_mixture],
                },
                "enumeration_crosscheck": {
                    "deterministic_cost_abs_error": (None if enum_det is None
                                                       or exact_det is None else
                                                       abs(enum_det[0] - exact_det[0])),
                    "deterministic_risk_abs_error": (None if enum_det is None
                                                       or exact_det is None else
                                                       abs(enum_det[1] - exact_det[1])),
                    "randomized_cost_abs_error": (None if enum_rand is None
                                                   or exact_rand[0] is None else
                                                   abs(enum_rand[0] - exact_rand[0])),
                    "randomized_risk_abs_error": (None if enum_rand is None
                                                   or exact_rand[1] is None else
                                                   abs(enum_rand[1] - exact_rand[1])),
                },
            }
        rows.append({
            "workflow_id": instance.workflow_id,
            "pattern": workflow["pattern"],
            "node_count": len(workflow["nodes"]),
            "action_count": len(actions),
            "chance_limit": epsilon,
            "no_information_deterministic": no_info_det,
            "no_information_randomized": no_info_rand,
            "sensors": sensor_results,
        })
    manifest = {
        "run_id": config["run_id"],
        "status": "complete",
        "evaluation_status": "exploratory follow-up: exact H=1 sensor value decomposition on fixed development matrices",
        "protocol_status": config.get(
            "protocol_status", "post-hoc development diagnostic; not preregistered or confirmatory"
        ),
        "forced_sensor_method": "enumerate one-step observation-to-action maps, retain the within-forced-sensor cost-risk frontier, and compare with no-signal policies in the same decision class",
        "config_path": str(config_path.relative_to(ROOT)),
        "config_sha256": digest(config_path),
        "base_config_sha256": digest(base_path),
        "source_config_sha256": digest(source_path),
        "trace_sha256": digest(trace_path),
        "heldout_metadata_sha256": digest(metadata_path),
        "frontier_sha256": digest(ROOT / "src/finagentops/simulation/pandora_frontier.py"),
        "runner_sha256": digest(Path(__file__).resolve()),
        "repository_revision": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip(),
        "python": sys.version,
        "platform": platform.platform(),
        "cpu_only": True,
        "gpu_or_paid_resources": False,
        "workflow_ids": [row["workflow_id"] for row in rows],
        "wall_seconds": time.perf_counter() - started,
        "rows": rows,
        "interpretation": config.get(
            "interpretation", "Exploratory finite-model diagnostic; not real-cloud evidence."
        ),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"complete: wrote {output}")


if __name__ == "__main__":
    main()
