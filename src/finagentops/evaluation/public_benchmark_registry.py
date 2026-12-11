"""Build a provenance-preserving summary from public request traces and MLPerf.

This module summarizes observable workload and benchmark fields only. It never
turns aggregate benchmark throughput into per-request TTFT/TPOT or a GPU timing
model. Input files are downloaded separately and remain outside the repository.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path


QUANTILES = (0.50, 0.90, 0.95, 0.99, 1.00)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def quantiles(values: list[float]) -> dict[str, float]:
    """Return linearly interpolated sample quantiles (R-7 convention)."""
    if not values:
        raise ValueError("quantiles require at least one value")
    ordered = sorted(values)

    def at(probability: float) -> float:
        position = (len(ordered) - 1) * probability
        lower = math.floor(position)
        upper = math.ceil(position)
        weight = position - lower
        return ordered[lower] * (1 - weight) + ordered[upper] * weight

    return {f"p{int(q * 100):02d}": at(q) for q in QUANTILES}


def summarize_azure_trace(path: Path, source_url: str, collection_note: str) -> dict:
    requests: list[tuple[datetime, int, int]] = []
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        required = {"TIMESTAMP", "ContextTokens", "GeneratedTokens"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"unexpected Azure trace schema in {path}")
        for row in reader:
            timestamp = row["TIMESTAMP"].strip()
            if "." in timestamp:
                whole, fraction = timestamp.split(".", 1)
                timestamp = f"{whole}.{fraction[:6]}"
            stamp = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S.%f")
            context, generated = int(row["ContextTokens"]), int(row["GeneratedTokens"])
            if context < 0 or generated < 0:
                raise ValueError("token counts must be nonnegative")
            requests.append((stamp, context, generated))
    if not requests:
        raise ValueError(f"empty trace: {path}")
    requests.sort(key=lambda item: item[0])
    arrivals = [(b[0] - a[0]).total_seconds() for a, b in zip(requests, requests[1:])]
    contexts = [r[1] for r in requests]
    outputs = [r[2] for r in requests]
    span = (requests[-1][0] - requests[0][0]).total_seconds()
    return {
        "dataset": "Azure Public Dataset LLM inference trace",
        "source_url": source_url,
        "source_file": path.name,
        "sha256": sha256(path),
        "evidence_type": "externally collected request trace; workload only",
        "collection_note": collection_note,
        "observed_timestamp_start": requests[0][0].isoformat(sep=" "),
        "observed_timestamp_end": requests[-1][0].isoformat(sep=" "),
        "request_count": len(requests),
        "observed_span_seconds": span,
        "mean_arrival_rate_per_second": (len(requests) - 1) / span if span > 0 else None,
        "interarrival_seconds": quantiles(arrivals) if arrivals else {},
        "context_tokens": quantiles(contexts),
        "generated_tokens": quantiles(outputs),
        "total_context_tokens": sum(contexts),
        "total_generated_tokens": sum(outputs),
        "absent_fields": [
            "prompt text", "model identity/revision", "precision", "GPU/hardware",
            "concurrency", "TTFT", "TPOT", "queue delay", "GPU utilization",
            "memory/KV occupancy", "SLO outcomes", "endpoint failures",
        ],
        "limitations": "The observed trace is a sample, not a declared full-day workload. Timestamps and token lengths do not identify the serving system or its performance.",
    }


def select_mlperf_server_rows(path: Path) -> list[dict]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    selected = []
    for row in rows:
        if (
            str(row.get("Availability", "")).lower() == "available"
            and str(row.get("Category", "")).lower() == "closed"
            and str(row.get("Suite", "")).lower() == "datacenter"
            and str(row.get("Model", "")).lower() == "llama3.1-8b"
            and str(row.get("Scenario", "")).lower() == "server"
            and isinstance(row.get("Performance_Result"), (int, float))
        ):
            selected.append(row)
    return sorted(selected, key=lambda row: str(row.get("ID", "")))


def parse_mlperf_detail_log(path: Path, *, result_id: str, accelerator: str,
                            source_url: str) -> dict:
    """Extract aggregate LoadGen metrics; detail logs contain no per-query table."""
    metrics: dict[str, object] = {}
    prefix = ":::MLLOG "
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith(prefix):
            continue
        entry = json.loads(line[len(prefix):])
        key = entry.get("key")
        if isinstance(key, str) and key.startswith("result_"):
            metrics[key] = entry.get("value")
    required = (
        "result_query_count",
        "result_first_token_mean_latency_ns",
        "result_mean_latency_ns",
        "result_completed_tokens_per_second",
        "result_scheduled_samples_per_sec",
    )
    missing = [key for key in required if key not in metrics]
    if missing:
        raise ValueError(f"MLPerf detail log missing required metrics {missing}: {path}")

    def milliseconds(key: str) -> float | None:
        value = metrics.get(key)
        return None if value is None else float(value) / 1_000_000

    run_match = re.search(r"(run_[0-9]+)$", path.stem)
    return {
        "result_id": result_id,
        "accelerator": accelerator,
        "source_url": source_url,
        "source_file": path.name,
        "run_id": run_match.group(1) if run_match else path.stem,
        "independent_run_count": 1,
        "sha256": sha256(path),
        "evidence_type": "externally measured benchmark aggregate; LoadGen summary metrics",
        "validity": metrics.get("result_validity"),
        "query_count": int(metrics["result_query_count"]),
        "scheduled_qps": float(metrics["result_scheduled_samples_per_sec"]),
        "completed_qps": float(metrics.get("result_completed_samples_per_sec", 0.0)),
        "completed_tokens_per_second": float(metrics["result_completed_tokens_per_second"]),
        "end_to_end_latency_ms": {
            "mean": milliseconds("result_mean_latency_ns"),
            "p50": milliseconds("result_50.00_percentile_latency_ns"),
            "p90": milliseconds("result_90.00_percentile_latency_ns"),
            "p95": milliseconds("result_95.00_percentile_latency_ns"),
            "p99": milliseconds("result_99.00_percentile_latency_ns"),
        },
        "ttft_ms": {
            "mean": milliseconds("result_first_token_mean_latency_ns"),
            "p50": milliseconds("result_first_token_50.00_percentile_latency_ns"),
            "p90": milliseconds("result_first_token_90.00_percentile_latency_ns"),
            "p95": milliseconds("result_first_token_95.00_percentile_latency_ns"),
            "p99": milliseconds("result_first_token_99.00_percentile_latency_ns"),
        },
        "time_per_output_token_ms": {
            "mean": milliseconds("result_time_to_output_token_mean"),
            "p50": milliseconds("result_time_per_output_token_50.00_percentile_ns"),
            "p90": milliseconds("result_time_per_output_token_90.00_percentile_ns"),
            "p95": milliseconds("result_time_per_output_token_95.00_percentile_ns"),
            "p99": milliseconds("result_time_per_output_token_99.00_percentile_ns"),
        },
        "not_reported": [
            "individual request metric records",
            "independent repeated-run uncertainty interval",
            "queue delay as a separate component",
            "GPU utilization and KV-cache occupancy",
            "arrival/token-length trace aligned to each observed latency",
        ],
        "limits": (
            "Aggregate benchmark profile only. Do not infer a per-request empirical "
            "distribution from percentiles or treat within-run query quantiles as "
            "independent repeated-run uncertainty. Do not combine this run with "
            "other hardware results as a controlled accelerator comparison."
        ),
    }


def build_registry(raw_root: Path, output: Path,
                   mlperf_detail_paths: dict[str, Path] | None = None) -> dict:
    azure_root = raw_root / "azure_llm_2023"
    azure_sources = {
        "code": "https://github.com/Azure/AzurePublicDataset/blob/master/data/AzureLLMInferenceTrace_code.csv",
        "conv": "https://github.com/Azure/AzurePublicDataset/blob/master/data/AzureLLMInferenceTrace_conv.csv",
    }
    traces = {}
    for name, source in azure_sources.items():
        traces[name] = summarize_azure_trace(
            azure_root / f"AzureLLMInferenceTrace_{name}.csv",
            source,
            "The release documentation describes the 2023 collection as November 11, while the visible records in these files are timestamped November 16, 2023; the discrepancy is retained rather than silently reconciled.",
        )
    mlperf_path = raw_root / "mlperf_v5_1" / "summary_results.json"
    rows = select_mlperf_server_rows(mlperf_path)
    registry = {
        "schema_version": 1,
        "generated_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "evidence_boundary": "Source-derived summaries only; no local GPU performance measurements or simulation calibration are claimed.",
        "azure_llm_2023": traces,
        "mlperf_inference_v5_1_llama31_8b_server": {
            "source_url": "https://github.com/mlcommons/inference_results_v5.1",
            "source_file": mlperf_path.name,
            "sha256": sha256(mlperf_path),
            "evidence_type": "externally submitted benchmark summary",
            "filter": "Availability=available, Category=closed, Suite=datacenter, Model=llama3.1-8b, Scenario=Server",
            "row_count": len(rows),
            "profiles": rows,
            "absent_fields_in_summary": [
                "request-level TTFT/TPOT distributions", "queue delay", "per-request input/output token lengths",
                "GPU utilization", "KV-cache occupancy", "failure/availability rates",
            ],
            "limitations": "Rows use different accelerators, counts, precisions, software, and system configurations; they are separate benchmark profiles and must not be pooled as interchangeable service rates. Aggregate tokens/s is not per-request decode throughput.",
        },
    }
    detail_specs = {
        "l40s": {
            "result_id": "5.1-0082",
            "accelerator": "NVIDIA L40S",
            "url": "https://raw.githubusercontent.com/mlcommons/inference_results_v5.1/main/closed/RedHat/results/IBM_Cloud_gx3-48x240x2l40s_vLLM/llama3.1-8b/Server/performance/run_1/mlperf_log_detail.txt",
        },
        "h100": {
            "result_id": "5.1-0083",
            "accelerator": "NVIDIA H100-SXM-80GB",
            "url": "https://raw.githubusercontent.com/mlcommons/inference_results_v5.1/main/closed/RedHat/results/XE8640_4xH100_vLLM/llama3.1-8b/Server/performance/run_1/mlperf_log_detail.txt",
        },
    }
    if mlperf_detail_paths:
        registry["mlperf_v5_1_detail_logs"] = {
            label: parse_mlperf_detail_log(
                path,
                result_id=detail_specs[label]["result_id"],
                accelerator=detail_specs[label]["accelerator"],
                source_url=detail_specs[label]["url"],
            )
            for label, path in mlperf_detail_paths.items()
        }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(registry, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return registry


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-root", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("results/public_benchmarks_development_20261211/registry.json"))
    parser.add_argument("--mlperf-l40s-detail", type=Path)
    parser.add_argument("--mlperf-h100-detail", type=Path)
    args = parser.parse_args()
    detail_paths = {
        label: path for label, path in (
            ("l40s", args.mlperf_l40s_detail),
            ("h100", args.mlperf_h100_detail),
        ) if path is not None
    }
    result = build_registry(args.raw_root, args.output, detail_paths)
    print(f"Wrote {args.output}: {sum(x['request_count'] for x in result['azure_llm_2023'].values())} Azure requests, {result['mlperf_inference_v5_1_llama31_8b_server']['row_count']} MLPerf profiles")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
