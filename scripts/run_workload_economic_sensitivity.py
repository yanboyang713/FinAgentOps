#!/usr/bin/env python3
"""Run the preregistered synthetic compute-state sensitivity grid."""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
from pathlib import Path

from generate_workload_economic_instances import (  # noqa: E402
    ROOT, load_jsonl, select_development_workflows,
)
from finagentops.simulation.inference_economics import (  # noqa: E402
    InferenceEndpoint, ModelSpec, exact_information_values,
)
from finagentops.simulation.workload_economics import (  # noqa: E402
    ScenarioState, generate_workflow_decision_instance,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "results/integrated_economics_sensitivity_20261211T1045")
    args = parser.parse_args()
    config_path = ROOT / "configs/integrated_economics/development.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    data_path = ROOT / config["data_file"]
    heldout = json.loads((ROOT / config["heldout_metadata"]).read_text(encoding="utf-8"))["workflows"]
    workflows = select_development_workflows(load_jsonl(data_path), heldout,
                                             config["maximum_workflows"], config["maximum_nodes"])
    model = ModelSpec(**config["model"])
    api = InferenceEndpoint("trace-api", "external_api", "trace_mixture", "unknown",
                            model_revision="unknown", billing_mode="tokens")
    gpu = InferenceEndpoint(**config["gpu_endpoint"])
    base_likelihood = config["observation_likelihood"]
    fee = float(config["inspection_fee_usd_proxy"])
    detail = []
    cells = []
    for p_congested in (0.05, 0.15, 0.30):
        for throughput in (0.15, 0.30, 0.60):
            states = [
                ScenarioState("nominal", 0.95 - p_congested, True, 1.0),
                ScenarioState("congested", p_congested, True, throughput),
                ScenarioState("unavailable", 0.05, False, 1.0),
            ]
            obs_names = [f"signal_{i}" for i in range(len(base_likelihood))]
            likelihood = {obs: dict(zip((s.name for s in states), row))
                          for obs, row in zip(obs_names, base_likelihood)}
            row_values = []
            for workflow in workflows:
                instance = generate_workflow_decision_instance(
                    workflow, model, api, gpu, states, base_likelihood,
                    deadline_factor=config["deadline_factor"],
                    arrival_rate_per_second=config["arrival_rate_per_second"],
                    max_nodes=config["maximum_nodes"],
                )
                costs = {action: dict(zip(instance.state_names, values))
                         for action, values in zip(instance.action_names, instance.costs)}
                value = exact_information_values(dict(zip(instance.state_names, instance.prior)),
                                                 costs, likelihood)
                prior = dict(zip(instance.state_names, instance.prior))
                base_action = min(instance.action_names, key=lambda a: sum(
                    prior[s] * costs[a][s] for s in instance.state_names))
                switch_prob = 0.0
                for obs, posterior in value.posterior_by_observation.items():
                    obs_action = min(instance.action_names, key=lambda a: sum(
                        posterior[s] * costs[a][s] for s in instance.state_names))
                    p_obs = sum(prior[s] * likelihood[obs][s] for s in instance.state_names)
                    if obs_action != base_action:
                        switch_prob += p_obs
                item = {
                    "workflow_id": instance.workflow_id,
                    "pattern": workflow["pattern"],
                    "evpi_usd_proxy": value.evpi,
                    "gross_voi_usd_proxy": value.gross_voi,
                    "net_voi_usd_proxy": value.gross_voi - fee,
                    "placement_switch_probability": switch_prob,
                }
                row_values.append(item)
                detail.append({"congestion_probability": p_congested,
                               "congested_throughput_multiplier": throughput, **item})
            cells.append({
                "congestion_probability": p_congested,
                "congested_throughput_multiplier": throughput,
                "workflow_count": len(row_values),
                "mean_evpi_usd_proxy": statistics.mean(r["evpi_usd_proxy"] for r in row_values),
                "mean_gross_voi_usd_proxy": statistics.mean(r["gross_voi_usd_proxy"] for r in row_values),
                "mean_net_voi_usd_proxy": statistics.mean(r["net_voi_usd_proxy"] for r in row_values),
                "workflows_with_positive_gross_voi": sum(r["gross_voi_usd_proxy"] > 1e-12 for r in row_values),
                "mean_placement_switch_probability": statistics.mean(r["placement_switch_probability"] for r in row_values),
            })
    out = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir
    out.mkdir(parents=True, exist_ok=False)
    manifest = {
        "run_id": "INTEG-01-preregistered-synthetic-sensitivity",
        "source_revision": "337b2ace32dc2ceabed06e3ce41e75249f38e44b",
        "data_sha256": hashlib.sha256(data_path.read_bytes()).hexdigest(),
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "selected_workflows": [f"{x.get('domain','unknown')}/{x['run_id']}" for x in workflows],
        "grid": {"congestion_probability": [0.05, 0.15, 0.30],
                 "throughput_multiplier": [0.15, 0.30, 0.60],
                 "unavailable_probability": 0.05},
        "state_action_evaluations": 9 * 3 * sum(2 ** len(w["nodes"]) for w in workflows),
        "evidence": "trace-derived OAT workloads and costs; uncalibrated synthetic compute states/rates/observation channel",
        "heldout_records_used": 0,
    }
    (out / "sensitivity_cells.json").write_text(json.dumps(cells, indent=2) + "\n")
    (out / "workflow_sensitivity.json").write_text(json.dumps(detail, indent=2) + "\n")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"output_dir": str(out), "cells": len(cells),
                      "evaluations": manifest["state_action_evaluations"]}, indent=2))


if __name__ == "__main__":
    main()
