import csv
import json
import pytest

from finagentops.evaluation.public_benchmark_registry import (
    parse_mlperf_detail_log,
    quantiles,
    select_mlperf_server_rows,
    summarize_azure_trace,
)


def test_quantiles_use_linear_interpolation():
    assert quantiles([1, 2, 3, 4]) == pytest.approx(
        {"p50": 2.5, "p90": 3.7, "p95": 3.85, "p99": 3.97, "p100": 4.0}
    )


def test_azure_summary_preserves_trace_scope_and_schema(tmp_path):
    source = tmp_path / "trace.csv"
    with source.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["TIMESTAMP", "ContextTokens", "GeneratedTokens"])
        writer.writeheader()
        writer.writerows([
            {"TIMESTAMP": "2023-11-16 00:00:00.0000000", "ContextTokens": 10, "GeneratedTokens": 2},
            {"TIMESTAMP": "2023-11-16 00:00:01.5000000", "ContextTokens": 20, "GeneratedTokens": 4},
        ])
    summary = summarize_azure_trace(source, "https://example.test/trace", "test fixture")
    assert summary["request_count"] == 2
    assert summary["observed_span_seconds"] == 1.5
    assert summary["mean_arrival_rate_per_second"] == 2 / 3
    assert summary["context_tokens"]["p50"] == 15
    assert "TTFT" in summary["absent_fields"]
    assert summary["evidence_type"].startswith("externally collected")


def test_mlperf_filter_does_not_pool_nonmatching_workloads(tmp_path):
    path = tmp_path / "summary.json"
    valid = {"Availability": "available", "Category": "closed", "Suite": "datacenter",
             "Model": "llama3.1-8b", "Scenario": "Server", "Performance_Result": 10}
    invalid = {**valid, "Scenario": "Offline"}
    path.write_text(json.dumps([valid, invalid]))
    assert select_mlperf_server_rows(path) == [valid]


def test_parse_mlperf_detail_log_converts_only_aggregate_metrics(tmp_path):
    path = tmp_path / "l40s_server_run_1.txt"
    entries = [
        ("result_validity", "VALID"),
        ("result_query_count", 13368),
        ("result_scheduled_samples_per_sec", 9.3),
        ("result_completed_samples_per_sec", 9.2),
        ("result_completed_tokens_per_second", 1207.14),
        ("result_first_token_mean_latency_ns", 123_000_000),
        ("result_first_token_95.00_percentile_latency_ns", 258_000_000),
        ("result_mean_latency_ns", 6_300_000_000),
        ("result_95.00_percentile_latency_ns", 9_900_000_000),
        ("result_time_to_output_token_mean", 48_000_000),
        ("result_time_per_output_token_95.00_percentile_ns", 76_000_000),
    ]
    path.write_text(
        "".join(
            ":::MLLOG " + json.dumps({"key": key, "value": value}) + "\n"
            for key, value in entries
        ),
        encoding="utf-8",
    )
    profile = parse_mlperf_detail_log(
        path, result_id="5.1-test", accelerator="L40S", source_url="https://example.test/log"
    )
    assert profile["query_count"] == 13368
    assert profile["run_id"] == "run_1"
    assert profile["independent_run_count"] == 1
    assert profile["ttft_ms"]["mean"] == pytest.approx(123)
    assert profile["ttft_ms"]["p95"] == pytest.approx(258)
    assert profile["end_to_end_latency_ms"]["p95"] == pytest.approx(9900)
    assert profile["time_per_output_token_ms"]["mean"] == pytest.approx(48)
    assert profile["time_per_output_token_ms"]["p95"] == pytest.approx(76)
    assert "individual request metric records" in profile["not_reported"]
    assert "independent repeated-run uncertainty interval" in profile["not_reported"]
    assert "queue delay as a separate component" in profile["not_reported"]


def test_parse_mlperf_detail_log_requires_core_result_metrics(tmp_path):
    path = tmp_path / "incomplete.txt"
    path.write_text(':::MLLOG {"key":"result_query_count","value":2}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="missing required metrics"):
        parse_mlperf_detail_log(
            path, result_id="x", accelerator="GPU", source_url="https://example.test"
        )
