#!/usr/bin/env python3
"""Decompose recurrent policy value by sensor on fixed development workflows."""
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

from run_recurrent_pandora_experiment import load_jsonl, make_sensors, select_splits  # noqa: E402
from run_recurrent_pandora_price_search import solve_one  # noqa: E402


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def slim(record: dict, baseline: dict) -> dict:
    if not record.get("feasible"):
        return {"feasible": False, "runtime_seconds": record.get("runtime_seconds")}
    operating = float(record["operational_cost_usd_proxy"])
    fee = float(record["inspection_cost_usd_proxy"])
    total = float(record["total_cost_usd_proxy"])
    return {
        "feasible": True,
        "operating_cost_usd_proxy": operating,
        "inspection_cost_usd_proxy": fee,
        "total_cost_usd_proxy": total,
        "gross_voi_usd_proxy_vs_no_inspection": (
            float(baseline["operational_cost_usd_proxy"]) - operating
        ),
        "net_voi_usd_proxy_vs_no_inspection": (
            float(baseline["total_cost_usd_proxy"]) - total
        ),
        "probability_of_any_slo_violation": record["violation_probability"],
        "expected_inspection_count": record.get("expected_inspection_count", 0.0),
        "residual_duality_gap_usd_proxy": record.get("duality_gap_usd_proxy"),
        "runtime_seconds": record.get("runtime_seconds"),
        "inspection_sensor_set": record.get("inspection_sensors", []),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    output = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir
    config = json.loads(config_path.read_text())
    base_path = ROOT / config["base_config"]
    base = json.loads(base_path.read_text())
    source_path = ROOT / base["source_config"]
    source = json.loads(source_path.read_text())
    trace_path = ROOT / base["data_file"]
    heldout_path = ROOT / base["heldout_metadata"]
    workflows = load_jsonl(trace_path)
    heldout = json.loads(heldout_path.read_text())["workflows"]
    development, _ = select_splits(
        workflows, heldout, int(config["workflow_limit"]), int(base["maximum_nodes"])
    )
    if not development:
        raise ValueError("development split is empty")
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    cpu_started = resource.getrusage(resource.RUSAGE_SELF).ru_utime
    cells = []
    status = "complete"
    for horizon in config["horizons"]:
        rows = []
        interrupted_workflow = None
        for workflow in development:
            cpu_elapsed = resource.getrusage(resource.RUSAGE_SELF).ru_utime - cpu_started
            if (time.perf_counter() - started >= float(config["total_wall_cap_seconds"])
                    or cpu_elapsed >= float(config["total_cpu_cap_seconds"])):
                status = "total_budget_partial"
                interrupted_workflow = f"{workflow['domain']}/{workflow['run_id']}"
                break
            workflow_id = f"{workflow['domain']}/{workflow['run_id']}"
            print(json.dumps({"event": "workflow_start", "horizon": horizon,
                              "workflow_id": workflow_id}), flush=True)
            run_config = dict(base)
            run_config.update({
                "horizon": int(horizon),
                "state_persistence": float(config["state_persistence"]),
                "chance_limit_any_slo_violation": float(config["chance_limit"]),
            })
            sensor_names = tuple(x["name"] for x in source["state_scenarios"])
            sensors = make_sensors(run_config, source, sensor_names)
            alarm = {"fired": False}

            def timeout_handler(signum, frame):
                alarm["fired"] = True
                raise TimeoutError("per-workflow EVAL-05 cap reached")

            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(int(config["workflow_wall_cap_seconds"]))
            try:
                result = solve_one(
                    workflow, run_config, source, sensors,
                    float(config["chance_limit"]), prune_dominated_actions=True,
                )
            except TimeoutError:
                signal.alarm(0)
                status = "per_workflow_timeout_partial"
                interrupted_workflow = workflow_id
                break
            finally:
                signal.alarm(0)

            methods = result["methods"]
            baseline = methods["no_inspection"]
            if not baseline.get("feasible"):
                raise RuntimeError(
                    "no-inspection baseline is infeasible; gross/net comparisons need a feasible baseline"
                )
            candidates = methods["single_sensor_candidates"]
            sensor_values = {
                name: slim(record, baseline)
                for name, record in candidates.items()
            }
            feasible_single = [x for x in sensor_values.values() if x.get("feasible")]
            best_single = min(feasible_single,
                              key=lambda x: x["total_cost_usd_proxy"]) if feasible_single else None
            row = {
                "workflow_id": workflow_id,
                "pattern": result["pattern"],
                "node_count": result["node_count"],
                "action_count": result["action_count"],
                "no_inspection": slim(baseline, baseline),
                "single_sensor_candidates": sensor_values,
                "best_single": best_single,
                "joint": slim(methods["joint"], baseline),
            }
            rows.append(row)
            checkpoint = {
                "run_id": config["run_id"], "horizon": int(horizon),
                "state_persistence": float(config["state_persistence"]),
                "status": "in_progress", "workflow_count": len(rows), "rows": rows,
            }
            (output / f"h{horizon}.partial.json").write_text(
                json.dumps(checkpoint, indent=2) + "\n"
            )
        cell = {
            "horizon": int(horizon),
            "state_persistence": float(config["state_persistence"]),
            "status": status if status != "complete" else "complete",
            "workflow_count": len(rows),
            "interrupted_workflow_id": interrupted_workflow,
            "rows": rows,
        }
        cells.append(cell)
        (output / f"h{horizon}.json").write_text(json.dumps(cell, indent=2) + "\n")
        if status != "complete":
            break

    manifest = {
        "run_id": config["run_id"],
        "status": status,
        "evaluation_status": "development-only sensor value decomposition; synthetic/unmatched economics",
        "config_path": str(config_path.relative_to(ROOT)),
        "config_sha256": digest(config_path),
        "base_config_sha256": digest(base_path),
        "source_config_sha256": digest(source_path),
        "trace_sha256": digest(trace_path),
        "heldout_metadata_sha256": digest(heldout_path),
        "algorithm_sha256": digest(ROOT / "src/finagentops/simulation/pandora_price_search.py"),
        "runner_sha256": digest(Path(__file__).resolve()),
        "repository_revision": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip(),
        "python": sys.version,
        "platform": platform.platform(),
        "cpu_only": True,
        "gpu_or_paid_resources": False,
        "workflow_ids": [f"{w['domain']}/{w['run_id']}" for w in development],
        "wall_seconds": time.perf_counter() - started,
        "process_user_cpu_seconds": resource.getrusage(resource.RUSAGE_SELF).ru_utime - cpu_started,
        "cells": cells,
        "interpretation": config["interpretation"],
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{status}: wrote {output / 'manifest.json'}", flush=True)


if __name__ == "__main__":
    main()
