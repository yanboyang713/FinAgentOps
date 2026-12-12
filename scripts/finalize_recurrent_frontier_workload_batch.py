#!/usr/bin/env python3
"""Summarize preserved complete/timeout cases from a stopped exact batch."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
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
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--reason", required=True)
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    run_dir = args.run_dir if args.run_dir.is_absolute() else ROOT / args.run_dir
    config = json.loads(config_path.read_text())
    cases = []
    for index, workflow_id in enumerate(config["workflow_ids"]):
        case_config = run_dir / "per_workflow_configs" / f"case_{index:02d}.json"
        case_output = run_dir / "per_workflow_results" / f"case_{index:02d}.json"
        if not case_config.exists() and not case_output.exists():
            break
        entry = {"index": index, "workflow_id": workflow_id}
        if case_config.exists():
            entry.update({"config_path": str(case_config.relative_to(ROOT)),
                          "config_sha256": digest(case_config)})
        if case_output.exists():
            result = json.loads(case_output.read_text())
            entry.update({
                "result_path": str(case_output.relative_to(ROOT)),
                "result_sha256": digest(case_output),
                "status": result["status"],
                "wall_seconds": result.get("wall_seconds"),
                "state_count": result.get("state_count"),
                "original_action_count": result.get("original_action_count"),
                "retained_action_count": result.get("retained_action_count"),
                "frontier": result.get("frontier"),
                "risk_price": result.get("risk_price"),
                "agreement": result.get("agreement"),
            })
        else:
            entry["status"] = "interrupted_or_not_started"
        cases.append(entry)

    manifest = {
        "run_id": config["run_id"],
        "status": "partial_stopped",
        "evaluation_status": "incomplete development-only exact-solver scalability/correctness cross-check",
        "termination_reason": args.reason,
        "config_path": str(config_path.relative_to(ROOT)),
        "config_sha256": digest(config_path),
        "finalizer_sha256": digest(Path(__file__).resolve()),
        "batch_runner_sha256": digest(ROOT / "scripts/crosscheck_recurrent_frontier_workloads.py"),
        "case_runner_sha256": digest(ROOT / "scripts/crosscheck_recurrent_frontier_workload.py"),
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
        "workflow_count_started_or_completed": len(cases),
        "workflow_count_completed": sum(x.get("status") == "complete" for x in cases),
        "workflow_count_timed_out": sum(x.get("status") == "timeout" for x in cases),
        "workflow_count_interrupted_or_unresolved": sum(
            x.get("status") == "interrupted_or_not_started" for x in cases
        ),
        "unstarted_workflows": config["workflow_ids"][len(cases):],
        "cases": cases,
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    output = run_dir / "manifest.json"
    output.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"wrote partial-run manifest: {output}")


if __name__ == "__main__":
    main()
