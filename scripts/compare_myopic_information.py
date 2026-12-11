#!/usr/bin/env python3
"""Compare exact recurrent information control with an immediate-VOI policy.

All cases are synthetic, exactly evaluated finite-state models. This is a
decision-policy diagnostic, not a cloud-performance or savings experiment.
"""

from __future__ import annotations

import argparse
import json
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

from finagentops.simulation.finite_horizon_information import (
    Sensor,
    solve_finite_horizon,
    solve_myopic_inspection,
)


def run(output: Path) -> dict:
    prior = (0.5, 0.5)
    operating = ((0.0, 10.0), (6.0, 0.0))
    switching = ((0.0, 1.0), (1.0, 0.0))
    accuracy = 0.8
    persistence_values = (0.5, 0.8, 0.95, 0.99)
    fees = (0.0, 0.5, 2.0)
    horizons = (1, 3, 5, 7)
    rows = []
    started = time.perf_counter()
    for persistence in persistence_values:
        transition = ((persistence, 1 - persistence),
                      (1 - persistence, persistence))
        likelihood = ((accuracy, 1 - accuracy), (1 - accuracy, accuracy))
        for fee in fees:
            sensor = Sensor("state_signal", fee, likelihood)
            for horizon in horizons:
                optimal = solve_finite_horizon(
                    prior, transition, operating, (sensor,), horizon, switching
                )
                myopic = solve_myopic_inspection(
                    prior, transition, operating, (sensor,), horizon, switching
                )
                sensor_myopic = solve_myopic_inspection(
                    prior, transition, operating, (sensor,), horizon, switching,
                    optimize_actions_for_continuation=True,
                )
                gap = myopic.value - optimal.value
                sensor_gap = sensor_myopic.value - optimal.value
                action_gap = myopic.value - sensor_myopic.value
                if gap < -1e-9 or sensor_gap < -1e-9 or action_gap < -1e-9:
                    raise ArithmeticError("myopic policy beat the exact DP; check policy evaluation")
                if abs(gap - sensor_gap - action_gap) > 1e-8:
                    raise ArithmeticError("sensor/action lookahead gap decomposition failed")
                rows.append({
                    "state_persistence": persistence,
                    "inspection_fee": fee,
                    "horizon_executions": horizon,
                    "optimal_expected_total_cost": optimal.value,
                    "myopic_expected_total_cost": myopic.value,
                    "myopic_sensor_exact_action_cost": sensor_myopic.value,
                    "myopic_minus_optimal_cost": max(0.0, gap),
                    "myopic_sensor_cost_gap": max(0.0, sensor_gap),
                    "myopic_action_cost_gap_given_myopic_sensor_rule": max(0.0, action_gap),
                    "exact_first_inspection": optimal.inspect,
                    "myopic_first_inspection": myopic.inspect,
                    "exact_expected_inspections": optimal.expected_inspections,
                    "myopic_expected_inspections": myopic.expected_inspections,
                    "myopic_sensor_exact_action_expected_inspections": sensor_myopic.expected_inspections,
                    "exact_probability_any_switch": optimal.probability_any_switch,
                    "myopic_probability_any_switch": myopic.probability_any_switch,
                })

    gaps = [row["myopic_minus_optimal_cost"] for row in rows]
    positive = [row for row in rows if row["myopic_minus_optimal_cost"] > 1e-9]
    sensor_positive = [row for row in rows if row["myopic_sensor_cost_gap"] > 1e-9]
    result = {
        "study_id": "INFO-DP-MYOPIC-SYNTH-20261211",
        "generated_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "source_revision": "working tree based on c47c7b43bea429392ea5cb32495f5b8e1a72407a",
        "environment": {"python": platform.python_version(), "platform": platform.platform(), "cpu_only": True},
        "runtime_seconds": time.perf_counter() - started,
        "budget": {"cells": len(rows), "horizons": list(horizons), "persistence": list(persistence_values), "fees": list(fees), "states": 2, "actions": 2, "sensors": 1},
        "model": {
            "prior": list(prior),
            "transition": "symmetric two-state Markov chain with stated diagonal persistence",
            "operating_cost_by_action_and_state": [list(row) for row in operating],
            "switching_cost": [list(row) for row in switching],
            "sensor_accuracy": accuracy,
            "sensor_fee_each_inspection": True,
            "cost_units": "arbitrary synthetic units",
        },
        "policy_definitions": {
            "exact": "optimal finite-horizon belief-tree DP for expected total inspection plus operating and switching cost",
            "myopic": "at each epoch inspect iff one-epoch gross VOI exceeds fee, then minimize current posterior cost; ignores continuation value",
        },
        "summary": {
            "positive_gap_cells": len(positive),
            "cells": len(rows),
            "maximum_cost_gap": max(gaps, default=0.0),
            "mean_cost_gap_over_all_cells": sum(gaps) / len(gaps) if gaps else 0.0,
            "mean_gap_when_positive": sum(row["myopic_minus_optimal_cost"] for row in positive) / len(positive) if positive else 0.0,
            "sensor_lookahead_gap_cells": len(sensor_positive),
            "maximum_sensor_lookahead_gap": max((row["myopic_sensor_cost_gap"] for row in rows), default=0.0),
            "maximum_action_lookahead_gap_under_myopic_sensor_rule": max((row["myopic_action_cost_gap_given_myopic_sensor_rule"] for row in rows), default=0.0),
            "confidence_intervals": "not applicable: exact deterministic synthetic grid; no sampling",
        },
        "limitations": [
            "Arbitrary costs and transition/observation probabilities; no GPU, cloud, workload, price, or calibrated infrastructure data.",
            "The deterministic parameter grid is not a statistical sample; no confidence interval or population claim is appropriate.",
            "The comparison establishes policy differences only in this finite model and is not a general approximation guarantee or novelty result.",
        ],
        "rows": rows,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=Path("results/information_dp_development_20261211/myopic_comparison.json"))
    args = parser.parse_args()
    result = run(args.output)
    print(f"wrote {args.output}: {result['summary']['positive_gap_cells']}/{len(result['rows'])} positive-gap cells; max gap {result['summary']['maximum_cost_gap']:.6g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
