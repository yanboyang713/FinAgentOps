import gzip
import json

import pytest

from finagentops.evaluation.public_dataset_trace_audit import load_preview, summarize_preview


def sample_preview():
    return {
        "num_rows_total": 1,
        "num_rows_per_page": 1,
        "partial": False,
        "rows": [{"row": {
            "day": "2026-05-17", "harness": "example", "session_id": "must-not-leak",
            "requests": [{
                "start_ms": 1000, "end_ms": 2000, "ttft_ms": 100,
                "model": "model-a", "provider": "anon-x", "finish_reason": "tool_calls",
                "provider_tokens": {"prompt": 20, "completion": 5, "cached": 3},
                "tool_calls": [{"category": "shell", "latency_ms": 50, "outcome": "ok",
                                "subagent": {
                                    "day": "2026-05-17", "harness": "subagent",
                                    "requests": [{"start_ms": 1100, "end_ms": 1500,
                                                  "ttft_ms": None, "model": "model-b",
                                                  "provider_tokens": {"prompt": 4, "completion": 2},
                                                  "tool_calls": []}]
                                }}]
            }]
        }}]
    }


def test_summary_counts_nested_requests_and_keeps_evidence_boundary():
    summary = summarize_preview(sample_preview(), input_sha256="abc", generated_utc="fixed")
    data = summary["observed_preview"]
    assert data["recursive_session_count_by_depth"] == {"0": 1, "1": 1}
    assert data["top_level_harness_counts"] == {"example": 1}
    assert data["day_counts_in_top_level_sessions"] == {"2026-05-17": 1}
    assert data["request_count_including_nested_subagents"] == 2
    assert data["tool_call_count_including_nested_subagents"] == 1
    assert data["session_id_occurrence_count"] == 1
    assert data["unique_session_id_count"] == 1
    assert data["duplicate_session_id_occurrence_count"] == 0
    assert data["request_duration_ms_r7"]["p50"] == 700
    assert data["max_overlapping_observed_requests"] == 2
    assert data["ttft_missing_request_count"] == 1
    assert data["provider_prompt_tokens_r7"]["p50"] == 12
    assert "must-not-leak" not in json.dumps(summary)
    assert "model-a" not in json.dumps(summary)
    assert "anon-x" not in json.dumps(summary)
    assert "GPU execution time" in summary["limitations"][1]


def test_load_preview_handles_gzip_and_hashes_source(tmp_path):
    path = tmp_path / "sample.json.gz"
    raw = json.dumps(sample_preview()).encode()
    path.write_bytes(gzip.compress(raw))
    preview, digest = load_preview(path)
    assert preview["num_rows_total"] == 1
    assert len(digest) == 64


def test_malformed_nested_session_is_rejected():
    preview = sample_preview()
    preview["rows"][0]["row"]["requests"][0]["tool_calls"][0]["subagent"]["requests"] = "bad"
    with pytest.raises(ValueError, match="must be a list"):
        summarize_preview(preview, input_sha256="abc")


def test_invalid_times_and_tokens_are_counted_separately():
    preview = sample_preview()
    request = preview["rows"][0]["row"]["requests"][0]
    request["end_ms"] = "not-a-time"
    request["provider_tokens"]["prompt"] = -1
    summary = summarize_preview(preview, input_sha256="abc")
    observed = summary["observed_preview"]
    assert observed["invalid_timestamp_value_count"] == 1
    assert observed["invalid_or_incomplete_duration_pair_count"] == 1
    assert observed["invalid_token_value_count"] == 1
