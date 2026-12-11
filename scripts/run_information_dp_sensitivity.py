#!/usr/bin/env python3
"""Run a CPU-only synthetic sensitivity study for the exact belief DP.

No row in this experiment is an empirical cloud measurement. The state/action
cost table exists only to test dynamic information value and persistence.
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
    solve_no_inspection,
    solve_perfect_current_observation,
)


def run(output: Path) -> dict:
    prior = (0.5, 0.5)
    costs = ((0.0, 10.0), (6.0, 0.0))
    switching = ((0.0, 1.0), (1.0, 0.0))
    accuracy = 0.8
    horizons = (1, 2, 5, 10)
    persistence_values = (0.5, 0.8, 0.95, 0.99)
    fee_values = (0.0, 0.5, 2.0)
    rows = []
    started = time.perf_counter()
    for persistence in persistence_values:
        transition = ((persistence, 1 - persistence), (1 - persistence, persistence))
        sensor0 = Sensor("compute_condition", 0.0, ((accuracy, 1 - accuracy), (1 - accuracy, accuracy)))
        for horizon in horizons:
            baseline = solve_no_inspection(prior, transition, costs, horizon, switching)
            perfect = solve_perfect_current_observation(prior, transition, costs, horizon, switching)
            free_sensor = solve_finite_horizon(prior, transition, costs, (sensor0,), horizon, switching)
            for fee in fee_values:
                sensor = Sensor("compute_condition", fee, sensor0.likelihood)
                result = solve_finite_horizon(prior, transition, costs, (sensor,), horizon, switching)
                rows.append({
                    "persistence_probability": persistence,
                    "horizon_executions": horizon,
                    "inspection_fee_cost_units": fee,
                    "signal_accuracy": accuracy,
                    "no_inspection_operational_cost": baseline,
                    "zero_fee_adaptive_operational_cost": free_sensor.value,
                    "fee_policy_total_cost": result.value,
                    "gross_information_value_of_zero_fee_adaptive_policy": baseline - free_sensor.value,
                    "net_information_value_at_fee": baseline - result.value,
                    "perfect_current_state_observation_cost_bound": perfect,
                    "first_inspection_selected": result.inspect,
                    "first_signal_contingent_action": result.action,
                    "expected_inspections_over_horizon": result.expected_inspections,
                    "expected_action_switches_over_horizon": result.expected_switches,
                    "probability_any_action_switch": result.probability_any_switch,
                    "evidence_type": "synthetic exact-model sensitivity; not calibrated GPU/cloud evidence",
                })
    result = {
        "study_id": "INFODP-SYNTH-20261211",
        "generated_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "source_revision": "working tree based on c47c7b43bea429392ea5cb32495f5b8e1a72407a",
        "environment": {"python": platform.python_version(), "platform": platform.platform(), "cpu_only": True},
        "runtime_seconds": time.perf_counter() - started,
        "budget": {"horizons": list(horizons), "persistence_values": list(persistence_values), "fees": list(fee_values), "states": 2, "actions": 2},
        "assumptions": {
            "prior": list(prior),
            "transition": "symmetric two-state Markov chain; diagonal entry is persistence probability",
            "operating_cost_by_action_and_state": [list(x) for x in costs],
            "switching_cost": [list(x) for x in switching],
            "sensor": "one optional binary observation per execution, accuracy 0.8 conditional on current latent state; fee charged each time acquired",
            "inspection_timing": "observe current state noisily, select action, then state transitions",
            "cost_units": "arbitrary synthetic units",
        },
        "rows": rows,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/information_dp_development_20261211/sensitivity.json"))
    args = parser.parse_args()
    data = run(args.output)
    print(f"wrote {args.output}: {len(data['rows'])} cells in {data['runtime_seconds']:.3f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
