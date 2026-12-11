"""Development-only API trace versus reserved-GPU cost break-even analysis.

This deliberately does not compare model quality or claim GPU serving capacity.
It answers only how many workflows/hour would amortize one published instance
hour against the historical trace API charge, before performance constraints.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import subprocess
import statistics
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def split_development_workflows(workflows: list[dict], heldout_records: list[dict]) -> list[dict]:
    """Exclude globally unique (domain, run_id) pairs, not run_id alone."""
    heldout_keys = {(record["domain"], record["run_id"]) for record in heldout_records}
    return [row for row in workflows if (row["domain"], row["run_id"]) not in heldout_keys]


def main() -> None:
    started = time.perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/inference/reference.json"))
    parser.add_argument("--data-file", type=Path, default=Path("results/open_agent_traces/workflows.jsonl"))
    parser.add_argument("--heldout-metadata", type=Path,
                        default=Path("results/site_scaling_corrected_20261211/metadata.json"))
    parser.add_argument("--output-dir", type=Path,
                        default=Path("results/inference_economics_development_20261211"))
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    heldout_meta = json.loads(args.heldout_metadata.read_text(encoding="utf-8"))
    heldout_records = heldout_meta["workflows"]
    heldout_ids = {(row["domain"], row["run_id"]) for row in heldout_records}
    all_workflows = [json.loads(line) for line in args.data_file.read_text(encoding="utf-8").splitlines()
                     if line.strip()]
    dev = split_development_workflows(all_workflows, heldout_records)
    if not dev:
        raise ValueError("development set is empty after excluding locked held-out workflows")

    hourly_rate = float(config["reference_endpoint"]["hourly_instance_usd"])
    frequencies = [int(x) for x in config["workload_frequency_per_hour"]]
    horizons = [int(x) for x in config["planning_horizon_executions"]]
    detail_rows = []
    grouped_rows = []
    for workflow in dev:
        api_cost = math.fsum(float(node["api_cost_usd"]) for node in workflow["nodes"])
        input_tokens = sum(int(node["input_tokens"]) for node in workflow["nodes"])
        output_tokens = sum(int(node["output_tokens"]) for node in workflow["nodes"])
        threshold = hourly_rate / api_cost if api_cost > 0 else math.inf
        for frequency in frequencies:
            gpu_cost_per_execution = hourly_rate / frequency
            utilization_requirement_proxy = output_tokens * frequency / 3600
            for executions in horizons:
                horizon_hours = executions / frequency
                api_total = api_cost * executions
                gpu_total = hourly_rate * horizon_hours
                detail_rows.append({
                    "run_id": workflow["run_id"], "domain": workflow["domain"],
                    "pattern": workflow["pattern"], "executions": executions,
                    "workflow_frequency_per_hour": frequency,
                    "planning_horizon_hours": horizon_hours,
                    "observed_trace_api_usd_per_workflow": api_cost,
                    "reserved_gpu_usd_per_workflow": gpu_cost_per_execution,
                    "api_reference_total_usd": api_total,
                    "gpu_reserved_total_usd": gpu_total,
                    "cost_only_break_even_workflows_per_hour": threshold,
                    "observed_input_tokens_per_workflow": input_tokens,
                    "observed_output_tokens_per_workflow": output_tokens,
                    "required_output_token_rate_tokens_per_second": utilization_requirement_proxy,
                    "capacity_evaluated": False,
                    "quality_equivalent": False,
                })
    for frequency in frequencies:
        for executions in horizons:
            rows = [r for r in detail_rows if r["workflow_frequency_per_hour"] == frequency
                    and r["executions"] == executions]
            api = [r["observed_trace_api_usd_per_workflow"] for r in rows]
            gpu = [r["reserved_gpu_usd_per_workflow"] for r in rows]
            break_even = [r["cost_only_break_even_workflows_per_hour"] for r in rows]
            rates = [r["required_output_token_rate_tokens_per_second"] for r in rows]
            grouped_rows.append({
                "executions": executions,
                "workflow_frequency_per_hour": frequency,
                "planning_horizon_hours": executions / frequency,
                "development_workflows": len(rows),
                "mean_api_cost_per_workflow_usd": math.fsum(api) / len(api),
                "median_api_cost_per_workflow_usd": statistics.median(api),
                "reserved_gpu_cost_per_workflow_usd": hourly_rate / frequency,
                "mean_api_total_usd": math.fsum(api) * executions / len(api),
                "gpu_reserved_total_usd": hourly_rate * executions / frequency,
                "median_break_even_frequency_per_hour": statistics.median(break_even),
                "mean_required_output_rate_tokens_per_second": math.fsum(rates) / len(rates),
                "capacity_evaluated": False,
                "quality_equivalent": False,
            })

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in (("per_workflow_sensitivity.csv", detail_rows),
                       ("summary.csv", grouped_rows)):
        with (args.output_dir / name).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    heldout_digest = hashlib.sha256("\n".join(
        f"{domain}\t{run_id}" for domain, run_id in sorted(heldout_ids)).encode()).hexdigest()
    try:
        revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
                                  capture_output=True, text=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, check=True,
                                    capture_output=True, text=True).stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        revision, dirty = None, None
    (args.output_dir / "metadata.json").write_text(json.dumps({
        "command": ["python3", *sys.argv], "source_revision": revision,
        "working_tree_dirty": dirty, "runtime_seconds": round(time.perf_counter() - started, 3),
        "development_workflows": len(dev), "heldout_workflows_excluded": len(heldout_ids),
        "heldout_domain_run_ids_sha256": heldout_digest,
        "model_profile": config["model"], "reference_endpoint": config["reference_endpoint"],
        "api_reference": config["api_reference"], "frequencies_per_hour": frequencies,
        "planning_horizons": horizons,
        "assumptions": [
            "one reserved GPU instance is billed continuously over the planning horizon",
            "API trace charge is historical and not quality-equivalent to local Llama 3.1 8B",
            "no inference throughput, queueing, availability, SLA, network, disk, or startup effects",
            "capacity and quality-equivalence columns are false; this is cost-only sensitivity",
        ],
    }, indent=2) + "\n", encoding="utf-8")
    (args.output_dir / "README.md").write_text(
        "# API reference versus reserved-GPU cost sensitivity\n\n"
        f"This development-only descriptive calculation uses {len(dev)} OAT workflows and excludes "
        f"the {len(heldout_ids)} locked site-scaling held-out workflows by (domain, run_id). It compares the observed "
        "trace API bill with one GCP L4 instance-hour amortized over a declared arrival frequency. "
        "The models are not quality-equivalent, and GPU capacity is not tested. Do not interpret "
        "the break-even frequency as a deployment recommendation. The analysis intentionally omits "
        "throughput, queueing, cold starts, availability, SLO penalties, networking, disk, and taxes; "
        "those need calibrated measurements before computing a substantive compute EVPI. Full input "
        "assumptions and provenance are in `metadata.json`.\n",
        encoding="utf-8")
    print(f"wrote {len(detail_rows)} development rows; excluded {len(heldout_ids)} held-out (domain, run_id) pairs")


if __name__ == "__main__":
    main()
