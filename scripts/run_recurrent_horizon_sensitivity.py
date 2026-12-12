#!/usr/bin/env python3
"""Paired exact risk-price sensitivity over recurrence horizon and persistence."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import resource
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from run_recurrent_pandora_experiment import (  # noqa: E402
    load_jsonl,
    make_sensors,
    paired_bootstrap,
    select_splits,
)
from run_recurrent_pandora_price_search import solve_one  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(rows: list[dict], reps: int, seed: int) -> dict:
    if not rows:
        return {"workflow_count": 0, "status": "no_completed_workflows"}
    joint_vs_single = paired_bootstrap(rows, "joint", "best_single", reps, seed)
    single_vs_none = paired_bootstrap(rows, "best_single", "no_inspection", reps, seed + 1)
    deltas = [row["methods"]["best_single"]["total_cost_usd_proxy"]
              - row["methods"]["joint"]["total_cost_usd_proxy"] for row in rows]
    return {
        "workflow_count": len(rows),
        "joint_incremental_net_value_vs_best_single": joint_vs_single,
        "joint_positive_count_vs_best_single": sum(value > 1e-12 for value in deltas),
        "best_single_net_value_vs_no_inspection": single_vs_none,
        "best_single_positive_count_vs_no_inspection": sum(
            row["methods"]["no_inspection"]["total_cost_usd_proxy"]
            - row["methods"]["best_single"]["total_cost_usd_proxy"] > 1e-12
            for row in rows
        ),
        "joint_max_residual_duality_gap": max(
            row["methods"]["joint"].get("duality_gap_usd_proxy", float("inf"))
            for row in rows
        ),
        "best_single_selected_sensors": {
            name: sum(row["methods"]["best_single"].get("selected_sensor") == name
                      for row in rows)
            for name in sorted({row["methods"]["best_single"].get("selected_sensor")
                                for row in rows
                                if row["methods"]["best_single"].get("selected_sensor")})
        },
        "best_single_acquired_sensor_counts": {
            name: sum(name in row["methods"]["best_single"].get("inspection_sensors", [])
                      for row in rows)
            for name in sorted({name for row in rows
                                for name in row["methods"]["best_single"].get("inspection_sensors", [])})
        },
        "joint_sensor_selection_counts": {
            name: sum(name in row["methods"]["joint"].get("inspection_sensors", [])
                      for row in rows)
            for name in sorted({name for row in rows
                                for name in row["methods"]["joint"].get("inspection_sensors", [])})
        },
        "mean_solver_runtime_seconds": {
            "no_inspection": sum(row["methods"]["no_inspection"]["runtime_seconds"]
                                  for row in rows) / len(rows),
            "best_single_search_all_candidates": sum(
                row["best_single_search_runtime_seconds"] for row in rows
            ) / len(rows),
            "joint": sum(row["methods"]["joint"]["runtime_seconds"]
                         for row in rows) / len(rows),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path,
                        default=ROOT / "configs/pandora_frontier/recurrent_sensitivity_dev_20261212.json")
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "results/pandora_frontier_20261212/recurrent_sensitivity_dev_v2")
    parser.add_argument("--resume-from", type=Path,
                        help="reuse complete cell outputs from a prior interrupted run")
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    output = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir
    config = json.loads(config_path.read_text())
    base_path = ROOT / config["base_config"]
    base = json.loads(base_path.read_text())
    source_path = ROOT / base["source_config"]
    source = json.loads(source_path.read_text())
    trace_path = ROOT / base["data_file"]
    metadata_path = ROOT / base["heldout_metadata"]
    workflows, heldout = load_jsonl(trace_path), json.loads(metadata_path.read_text())["workflows"]
    development, _ = select_splits(
        workflows, heldout, int(config["workflow_limit"]), int(base["maximum_nodes"])
    )
    output.mkdir(parents=True, exist_ok=False)
    resume_dir = None
    if args.resume_from is not None:
        resume_dir = args.resume_from if args.resume_from.is_absolute() else ROOT / args.resume_from
    started_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    start = time.perf_counter()
    cpu_start = resource.getrusage(resource.RUSAGE_SELF).ru_utime
    status = "complete"
    cells: list[dict] = []
    for horizon in config["horizons"]:
        for persistence in config["state_persistence"]:
            cell_path = output / f"h{horizon}_rho{str(persistence).replace('.', 'p')}.json"
            cell_start = time.perf_counter()
            if resume_dir is not None:
                old_path = resume_dir / cell_path.name
                if old_path.exists():
                    old_cell = json.loads(old_path.read_text())
                    expected_ids = [workflow["domain"] + "/" + workflow["run_id"]
                                    for workflow in development]
                    if (old_cell.get("workflow_ids") != expected_ids
                            or old_cell.get("horizon") != int(horizon)
                            or old_cell.get("state_persistence") != float(persistence)
                            or old_cell.get("workflow_count") != len(development)):
                        raise ValueError(f"resume cell provenance mismatch: {old_path}")
                    old_cell["summary"] = summarize(
                        old_cell["workflows"], int(config["bootstrap_replicates"]),
                        int(config["bootstrap_seed"]) + int(horizon * 100 + persistence * 1000),
                    )
                    old_cell["reused_from"] = str(old_path.relative_to(ROOT))
                    old_cell["reused_from_sha256"] = sha256(old_path)
                    cells.append(old_cell)
                    cell_path.write_text(json.dumps(old_cell, indent=2) + "\n")
                    print(f"Reused validated completed cell {old_path.name}", flush=True)
                    continue
            cell_config = dict(base)
            cell_config["horizon"] = int(horizon)
            cell_config["state_persistence"] = float(persistence)
            sensors = make_sensors(
                cell_config, source, tuple(row["name"] for row in source["state_scenarios"])
            )
            rows = []
            cell_status = "complete"
            interrupted_workflow_id = None
            for workflow in development:
                elapsed_wall = time.perf_counter() - start
                elapsed_cpu = resource.getrusage(resource.RUSAGE_SELF).ru_utime - cpu_start
                if (elapsed_wall >= float(config["wall_cap_seconds"])
                        or elapsed_cpu >= float(config["cpu_cap_seconds"])):
                    status = "cap_reached_partial_results_preserved"
                    cell_status = status
                    interrupted_workflow_id = (
                        workflow.get("domain", "") + "/" + workflow.get("run_id", "")
                    )
                    break
                def timeout_handler(signum, frame):
                    raise TimeoutError("per-workflow wall cap reached")

                signal.signal(signal.SIGALRM, timeout_handler)
                workflow_id = workflow.get("domain", "") + "/" + workflow.get("run_id", "")
                print(json.dumps({"event": "workflow_start", "horizon": int(horizon),
                                  "state_persistence": float(persistence),
                                  "workflow_id": workflow_id}), flush=True)
                signal.alarm(int(config["per_workflow_wall_cap_seconds"]))
                try:
                    result = solve_one(
                        workflow, cell_config, source, sensors,
                        float(cell_config["chance_limit_any_slo_violation"]),
                        prune_dominated_actions=True,
                    )
                except TimeoutError:
                    cell_status = "per_workflow_timeout_partial_results_preserved"
                    status = cell_status
                    interrupted_workflow_id = workflow_id
                    break
                finally:
                    signal.alarm(0)
                result["best_single_search_runtime_seconds"] = sum(
                    item["runtime_seconds"] for item in
                    result["methods"]["single_sensor_candidates"].values()
                )
                # Keep outcome summaries, not large policy-tree serializations.
                for method in ("no_inspection", "best_single", "joint"):
                    result["methods"][method].pop("policy_mixture", None)
                # Preserve both singleton runtimes for fair best-single search accounting.
                result["methods"].pop("single_sensor_candidates", None)
                rows.append(result)
                checkpoint = {
                    "horizon": int(horizon),
                    "state_persistence": float(persistence),
                    "status": "in_progress",
                    "workflow_count": len(rows),
                    "workflow_ids": [row["workflow_id"] for row in rows],
                    "workflows": rows,
                }
                cell_path.with_suffix(".partial.json").write_text(
                    json.dumps(checkpoint, indent=2) + "\n"
                )
            summary = summarize(rows, int(config["bootstrap_replicates"]),
                                int(config["bootstrap_seed"]) + int(horizon * 100 + persistence * 1000))
            cell = {
                "horizon": int(horizon),
                "state_persistence": float(persistence),
                "workflow_count": len(rows),
                "status": (cell_status if status == "complete" else status),
                "interrupted_workflow_id": interrupted_workflow_id,
                "workflow_ids": [row["workflow_id"] for row in rows],
                "summary": summary,
                "wall_seconds": time.perf_counter() - cell_start,
                "workflows": rows,
            }
            cells.append(cell)
            cell_path.write_text(json.dumps(cell, indent=2) + "\n")
            print(json.dumps({key: cell[key] for key in
                              ("horizon", "state_persistence", "workflow_count", "summary")},
                             indent=2), flush=True)
            if status != "complete":
                break
        if status != "complete":
            break

    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True, check=True).stdout.strip()
    assumptions = dict(base["provenance"])
    assumptions["state_transition"] = (
        f"Synthetic stationary refresh kernel P={config['state_persistence'][0]} I + "
        f"(1-{config['state_persistence'][0]}) 1 p^T for the configured persistence "
        "grid; values are not telemetry-calibrated."
        if len(config["state_persistence"]) == 1 else
        "Synthetic stationary refresh kernel P=rho I + (1-rho) 1 p^T, with rho varied "
        "over the configured persistence grid; no value is telemetry-calibrated."
    )
    assumptions["risk_semantics"] = (
        f"Probability of at least one per-workflow SLO violation over the configured "
        f"horizon H={config['horizons']}; one shared ex-ante budget across latent states "
        "and inspection outcomes. The SLO event is observed before the next execution. "
        "The infrastructure transition is conditionally independent of that event given "
        "current state/action."
    )
    assumptions["decision_timing"] = (
        "At most one noisy infrastructure sensor may be purchased per workflow execution; "
        "then placement occurs, the SLO event is observed, and the infrastructure state "
        "transitions before the next execution."
    )
    manifest = {
        "run_id": config["run_id"],
        "started_at_utc": started_utc,
        "completed_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "wall_seconds": time.perf_counter() - start,
        "process_user_cpu_seconds": resource.getrusage(resource.RUSAGE_SELF).ru_utime - cpu_start,
        "status": status,
        "repository_revision": revision,
        "python": sys.version,
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "cpu_only": True,
        "gpu_or_paid_resources": False,
        "evaluation_status": "exploratory development-only synthetic sensitivity",
        "config_path": str(config_path.relative_to(ROOT)),
        "config_sha256": sha256(config_path),
        "base_config_path": str(base_path.relative_to(ROOT)),
        "base_config_sha256": sha256(base_path),
        "source_config_sha256": sha256(source_path),
        "trace_sha256": sha256(trace_path),
        "heldout_metadata_sha256": sha256(metadata_path),
        "algorithm_sha256": sha256(ROOT / "src/finagentops/simulation/pandora_price_search.py"),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "workflow_ids": [f"{row['domain']}/{row['run_id']}" for row in development],
        "resumed_from": (str(resume_dir.relative_to(ROOT)) if resume_dir is not None else None),
        "grid": {"horizons": config["horizons"], "state_persistence": config["state_persistence"]},
        "synthetic_assumptions": assumptions,
        "cells": [{key: cell[key] for key in (
            "horizon", "state_persistence", "workflow_count", "workflow_ids",
            "status", "interrupted_workflow_id", "summary", "wall_seconds"
        )} for cell in cells],
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote {output / 'manifest.json'}", flush=True)


if __name__ == "__main__":
    main()
