#!/usr/bin/env python3
"""Run bounded frontier/price-solver agreement checks on fixed workflows."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import resource
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path,
                        default=ROOT / "configs/pandora_frontier/recurrent_frontier_workloads_crosscheck_20261212.json")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    output = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir
    config = json.loads(config_path.read_text())
    output.mkdir(parents=True, exist_ok=False)
    config_dir = output / "per_workflow_configs"
    results_dir = output / "per_workflow_results"
    config_dir.mkdir()
    results_dir.mkdir()

    start = time.perf_counter()
    cpu_start = resource.getrusage(resource.RUSAGE_SELF).ru_utime
    child_cpu_start = resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime
    cases = []
    for index, workflow_id in enumerate(config["workflow_ids"]):
        elapsed_cpu = (
            resource.getrusage(resource.RUSAGE_SELF).ru_utime - cpu_start
            + resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime - child_cpu_start
        )
        if elapsed_cpu >= float(config["total_cpu_cap_seconds"]):
            break
        case_config = {
            "run_id": f"{config['run_id']}-case-{index:02d}",
            "base_config": config["base_config"],
            "workflow_id": workflow_id,
            "horizon": int(config["horizon"]),
            "state_persistence": float(config["state_persistence"]),
            "chance_limit": float(config["chance_limit"]),
            "safe_action_reduction": config["safe_action_reduction"],
            "wall_cap_seconds": int(config["per_workflow_wall_cap_seconds"]),
            "provenance": config["provenance"],
        }
        case_config_path = config_dir / f"case_{index:02d}.json"
        case_output = results_dir / f"case_{index:02d}.json"
        case_config_path.write_text(json.dumps(case_config, indent=2) + "\n")
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/crosscheck_recurrent_frontier_workload.py"),
             "--config", str(case_config_path), "--output", str(case_output)],
            cwd=ROOT, capture_output=True, text=True,
            timeout=int(config["per_workflow_wall_cap_seconds"]) + 15,
        )
        case = {
            "workflow_id": workflow_id,
            "config_path": str(case_config_path.relative_to(ROOT)),
            "config_sha256": digest(case_config_path),
            "result_path": str(case_output.relative_to(ROOT)),
            "exit_code": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
            "status": "complete" if result.returncode == 0 and case_output.exists() else "failed",
        }
        if case_output.exists():
            child_result = json.loads(case_output.read_text())
            case["solver_status"] = child_result["status"]
            case["state_count"] = child_result.get("state_count")
            case["original_action_count"] = child_result.get("original_action_count")
            case["retained_action_count"] = child_result.get("retained_action_count")
            case["wall_seconds"] = child_result.get("wall_seconds")
            case["frontier"] = child_result.get("frontier")
            case["risk_price"] = child_result.get("risk_price")
            case["agreement"] = child_result.get("agreement")
        cases.append(case)
        if case["status"] != "complete":
            break

    cpu_used = (
        resource.getrusage(resource.RUSAGE_SELF).ru_utime - cpu_start
        + resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime - child_cpu_start
    )
    complete = all(x["status"] == "complete" and x.get("solver_status") == "complete"
                   for x in cases)
    passed = complete and len(cases) == len(config["workflow_ids"]) and all(
        x.get("agreement", {}).get("within_price_gap_plus_1e-8", False)
        and x.get("agreement", {}).get("risk_within_1e-9", False)
        for x in cases
    )
    manifest = {
        "run_id": config["run_id"],
        "status": "passed" if passed else "partial_or_failed",
        "evaluation_status": "development-only exact-solver cross-check, not policy-performance comparison",
        "config_path": str(config_path.relative_to(ROOT)),
        "config_sha256": digest(config_path),
        "runner_sha256": digest(Path(__file__).resolve()),
        "single_workflow_runner_sha256": digest(ROOT / "scripts/crosscheck_recurrent_frontier_workload.py"),
        "frontier_sha256": digest(ROOT / "src/finagentops/simulation/pandora_frontier.py"),
        "price_search_sha256": digest(ROOT / "src/finagentops/simulation/pandora_price_search.py"),
        "repository_revision": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip(),
        "python": sys.version,
        "platform": platform.platform(),
        "cpu_only": True,
        "gpu_or_paid_resources": False,
        "workflow_count_requested": len(config["workflow_ids"]),
        "workflow_count_completed": len(cases),
        "wall_seconds": time.perf_counter() - start,
        "cpu_seconds_including_children": cpu_used,
        "cases": cases,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{manifest['status']}: {len(cases)}/{len(config['workflow_ids'])} workflows; wrote {output / 'manifest.json'}")
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
