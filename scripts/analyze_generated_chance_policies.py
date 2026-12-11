#!/usr/bin/env python3
"""Apply deterministic and randomized shared-chance oracles to fixed matrices."""
from __future__ import annotations

import json
import sys
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from finagentops.simulation.chance_constrained_information import (  # noqa: E402
    solve_finite_randomized_policy,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-dir", type=Path,
                        default=ROOT / "results/integrated_economics_development_20261211T1040")
    args = parser.parse_args()
    result_dir = args.result_dir if args.result_dir.is_absolute() else ROOT / args.result_dir
    matrix = json.loads((result_dir / "cost_violation_matrices.json").read_text())
    config = json.loads((ROOT / "configs/integrated_economics/development.json").read_text())
    likelihood = config["observation_likelihood"]
    limit = config["chance_limit"]
    out = []
    for workflow_id in dict.fromkeys(row["workflow_id"] for row in matrix):
        rows = [row for row in matrix if row["workflow_id"] == workflow_id]
        actions = list(dict.fromkeys(row["action"] for row in rows))
        states = list(dict.fromkeys(row["state"] for row in rows))
        n_obs = len(likelihood)
        state_prior = [next(r["prior"] for r in rows if r["state"] == z) for z in states]
        c = {(r["action"], r["state"]): r["cost_usd_proxy"] for r in rows}
        v = {(r["action"], r["state"]): r["violation"] for r in rows}
        base_costs = [[c[a, z] for a in actions] for z in states]
        base_risks = [[v[a, z] for a in actions] for z in states]
        noinfo = solve_finite_randomized_policy(
            state_prior, ["none"] * len(states), actions, base_costs, base_risks, limit,
        )
        noisy_weights, noisy_signals, noisy_costs, noisy_risks = [], [], [], []
        for zi, z in enumerate(states):
            for yi in range(n_obs):
                noisy_weights.append(state_prior[zi] * likelihood[yi][zi])
                noisy_signals.append(f"signal_{yi}")
                noisy_costs.append(base_costs[zi])
                noisy_risks.append(base_risks[zi])
        noisy = solve_finite_randomized_policy(
            noisy_weights, noisy_signals, actions, noisy_costs, noisy_risks, limit,
        )
        perfect = solve_finite_randomized_policy(
            state_prior, states, actions, base_costs, base_risks, limit,
        )
        if not (perfect.expected_cost <= noisy.expected_cost + 1e-10
                and noisy.expected_cost <= noinfo.expected_cost + 1e-10):
            raise ArithmeticError(f"randomized information ordering failed for {workflow_id}")
        out.append({
            "workflow_id": workflow_id,
            "randomized_no_information_cost_usd_proxy": noinfo.expected_cost,
            "randomized_no_information_violation_probability": noinfo.violation_probability,
            "randomized_noisy_signal_cost_usd_proxy": noisy.expected_cost,
            "randomized_noisy_signal_violation_probability": noisy.violation_probability,
            "randomized_full_state_cost_usd_proxy": perfect.expected_cost,
            "randomized_full_state_violation_probability": perfect.violation_probability,
            "randomized_noisy_gross_voi_usd_proxy": noinfo.expected_cost - noisy.expected_cost,
            "randomized_full_state_gain_usd_proxy": noinfo.expected_cost - perfect.expected_cost,
            "ordering_validated_on_case": True,
        })
    (result_dir / "randomized_shared_chance_policies.json").write_text(
        json.dumps({"chance_limit": limit,
                    "interpretation": "Exact finite LP oracle on fixed generated matrices; not empirical calibration.",
                    "workflows": out}, indent=2) + "\n")
    print(json.dumps({"workflows": len(out),
                      "mean_randomized_noisy_gross_voi": sum(r["randomized_noisy_gross_voi_usd_proxy"] for r in out) / len(out),
                      "maximum_violation": max(r["randomized_noisy_signal_violation_probability"] for r in out)}, indent=2))


if __name__ == "__main__":
    main()
