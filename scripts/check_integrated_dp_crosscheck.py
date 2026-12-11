#!/usr/bin/env python3
"""Feed a generated workflow matrix into the existing exact one-epoch DP."""
from __future__ import annotations

import json
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from finagentops.simulation.finite_horizon_information import Sensor, solve_finite_horizon


def main() -> None:
    root = ROOT
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-dir", type=Path,
                        default=root / "results/integrated_economics_development_20261211T1040")
    args = parser.parse_args()
    result_dir = args.result_dir if args.result_dir.is_absolute() else root / args.result_dir
    rows = json.loads((result_dir / "cost_violation_matrices.json").read_text())
    config = json.loads((root / "configs/integrated_economics/development.json").read_text())
    first_id = rows[0]["workflow_id"]
    selected = [row for row in rows if row["workflow_id"] == first_id]
    action_names = list(dict.fromkeys(row["action"] for row in selected))
    state_names = list(dict.fromkeys(row["state"] for row in selected))
    cost_by = {(r["action"], r["state"]): r["cost_usd_proxy"] for r in selected}
    costs = [[cost_by[a, s] for s in state_names] for a in action_names]
    prior = [next(r["prior"] for r in selected if r["state"] == s) for s in state_names]
    signal_rows = tuple(tuple(row) for row in config["observation_likelihood"])
    outputs = []
    for fee in (0.0, float(config["inspection_fee_usd_proxy"])):
        decision = solve_finite_horizon(
            prior, [[float(i == j) for j in range(len(prior))] for i in range(len(prior))],
            costs, [Sensor("compute", fee, signal_rows)], horizon=1,
        )
        outputs.append({"inspection_fee_usd_proxy": fee, "optimal_value_usd_proxy": decision.value,
                        "inspect": decision.inspect, "action_index_if_no_inspection": decision.action,
                        "expected_inspections": decision.expected_inspections})
    (result_dir / "finite_horizon_crosscheck.json").write_text(json.dumps({
        "workflow_id": first_id, "horizon": 1, "state_transition": "identity",
        "source": "cost_violation_matrices.json generated from OAT trace and synthetic compute scenario",
        "decisions": outputs,
    }, indent=2) + "\n")
    print(json.dumps({"workflow_id": first_id, "decisions": outputs}, indent=2))


if __name__ == "__main__":
    main()
