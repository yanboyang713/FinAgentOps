#!/usr/bin/env python3
"""Reproduce one exploratory action-lookahead counterexample.

This seeded parameter search is not preregistered and its first hit is only a
constructive counterexample, not a sampled performance estimate. The resulting
parameters are also fixed in a regression test.
"""

from __future__ import annotations

import json
import argparse
from pathlib import Path

import numpy as np

from finagentops.simulation.finite_horizon_information import (
    Sensor,
    solve_finite_horizon,
    solve_myopic_inspection,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path,
        default=Path("results/information_dp_development_20261211/action_lookahead_counterexample.json"),
    )
    args = parser.parse_args()
    rng = np.random.default_rng(314159)
    for trial in range(10_000):
        persistence = float(rng.uniform(0.55, 0.99))
        transition = ((persistence, 1 - persistence),
                      (1 - persistence, persistence))
        a, b = rng.uniform(0.2, 20.0, size=2)
        d, e = rng.uniform(0.2, 20.0, size=2)
        operating = ((0.0, float(a)), (float(d), 0.0))
        switching_fee = float(rng.uniform(0.0, 10.0))
        switching = ((0.0, switching_fee), (switching_fee, 0.0))
        accuracy = float(rng.uniform(0.55, 0.99))
        likelihood = ((accuracy, 1 - accuracy), (1 - accuracy, accuracy))
        inspection_fee = float(rng.uniform(0.0, 10.0))
        horizon = int(rng.integers(2, 7))
        prior_p = float(rng.uniform(0.1, 0.9))
        prior = (prior_p, 1 - prior_p)
        sensor = Sensor("signal", inspection_fee, likelihood)

        exact = solve_finite_horizon(
            prior, transition, operating, (sensor,), horizon, switching
        )
        myopic = solve_myopic_inspection(
            prior, transition, operating, (sensor,), horizon, switching
        )
        action_lookahead = solve_myopic_inspection(
            prior, transition, operating, (sensor,), horizon, switching,
            optimize_actions_for_continuation=True,
        )
        action_gap = myopic.value - action_lookahead.value
        if action_gap > 1e-6:
            result = {
                "evidence_type": "exploratory synthetic counterexample; not a performance sample",
                "seed": 314159,
                "first_hit_trial_zero_based": trial,
                "prior": prior,
                "state_persistence": persistence,
                "operating_cost_by_action_and_state": operating,
                "switching_cost": switching,
                "sensor_accuracy": accuracy,
                "inspection_fee": inspection_fee,
                "horizon": horizon,
                "exact_expected_total_cost": exact.value,
                "myopic_expected_total_cost": myopic.value,
                "sensor_myopic_action_lookahead_cost": action_lookahead.value,
                "action_lookahead_gap": action_gap,
                "first_inspections": {
                    "exact": exact.inspect,
                    "myopic": myopic.inspect,
                    "sensor_myopic_action_lookahead": action_lookahead.inspect,
                },
                "limitations": [
                    "Parameter search is exploratory and selected on a positive policy gap.",
                    "Costs/probabilities are arbitrary synthetic values; no cloud inference follows.",
                    "The separate fixed-parameter unit test is the concise regression artifact.",
                ],
            }
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n",
                                   encoding="utf-8")
            print(f"wrote {args.output}: trial {trial}, action gap {action_gap:.6f}")
            return 0
    raise RuntimeError("no action-lookahead counterexample found within the fixed search budget")


if __name__ == "__main__":
    raise SystemExit(main())
