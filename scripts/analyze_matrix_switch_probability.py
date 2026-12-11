#!/usr/bin/env python3
"""Compute risk-neutral action-switch probabilities from a frozen matrix."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-dir", type=Path,
                        default=ROOT / "results/integrated_economics_development_20261211T1040")
    args = parser.parse_args()
    result_dir = args.result_dir if args.result_dir.is_absolute() else ROOT / args.result_dir
    config = json.loads((ROOT / "configs/integrated_economics/development.json").read_text())
    rows = json.loads((result_dir / "cost_violation_matrices.json").read_text())
    state_rows = config["state_scenarios"]
    state_names = [r["name"] for r in state_rows]
    prior = {r["name"]: r["probability"] for r in state_rows}
    q = {f"signal_{i}": dict(zip(state_names, row))
         for i, row in enumerate(config["observation_likelihood"])}
    summaries = []
    for workflow_id in dict.fromkeys(r["workflow_id"] for r in rows):
        group = [r for r in rows if r["workflow_id"] == workflow_id]
        actions = list(dict.fromkeys(r["action"] for r in group))
        costs = {a: {r["state"]: r["cost_usd_proxy"] for r in group if r["action"] == a}
                 for a in actions}
        no_info = min(actions, key=lambda a: sum(prior[s] * costs[a][s] for s in state_names))
        switch_probability = 0.0
        by_signal = {}
        for signal, likelihood in q.items():
            p_signal = sum(prior[s] * likelihood[s] for s in state_names)
            if p_signal == 0:
                continue
            posterior = {s: prior[s] * likelihood[s] / p_signal for s in state_names}
            action = min(actions, key=lambda a: sum(posterior[s] * costs[a][s] for s in state_names))
            by_signal[signal] = action
            if action != no_info:
                switch_probability += p_signal
        summaries.append({"workflow_id": workflow_id, "no_information_action": no_info,
                          "action_by_signal": by_signal,
                          "risk_neutral_placement_switch_probability": switch_probability})
    (result_dir / "risk_neutral_switch_probability.json").write_text(
        json.dumps(summaries, indent=2) + "\n")
    print(json.dumps({"workflows": len(summaries),
                      "mean_risk_neutral_switch_probability": sum(
                          r["risk_neutral_placement_switch_probability"] for r in summaries) / len(summaries)}, indent=2))


if __name__ == "__main__":
    main()
