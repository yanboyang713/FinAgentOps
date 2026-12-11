import csv
import hashlib
from pathlib import Path

import pytest

from finagentops.evaluation.azure_to_blis_trace import export_trace


def test_export_preserves_ordered_arrivals_and_token_counts(tmp_path: Path):
    source = tmp_path / "AzureLLMInferenceTrace_conv.csv"
    source.write_text(
        "TIMESTAMP,ContextTokens,GeneratedTokens\n"
        "2023-11-16 00:00:01.0000000,32,8\n"
        "2023-11-16 00:00:00.5000000,16,4\n",
        encoding="utf-8",
    )
    prefix = tmp_path / "out" / "conv"
    manifest = export_trace(source, "conv", prefix, limit=2, seed=9)
    assert manifest["request_count"] == 2
    assert manifest["source_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert manifest["unknown_fields"] == [
        "model identity/revision", "hardware", "measured latency", "queue", "SLO"
    ]
    assert prefix.with_suffix(".yaml").read_text() == (
        "trace_version: 4\ntime_unit: microseconds\nmode: converted\nworkload_seed: 9\n"
    )
    with prefix.with_suffix(".csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert [(int(row["arrival_time_us"]), int(row["input_tokens"]),
             int(row["output_tokens"])) for row in rows] == [(0, 16, 4), (500_000, 32, 8)]
    assert all(row["model"] == "" and row["deadline_us"] == "0" for row in rows)
    assert all(row["first_chunk_time_us"] == row["last_chunk_time_us"] == "0" for row in rows)


def test_export_rejects_nonpositive_lengths_and_invalid_selection(tmp_path: Path):
    source = tmp_path / "bad.csv"
    source.write_text(
        "TIMESTAMP,ContextTokens,GeneratedTokens\n"
        "2023-11-16 00:00:00.0000000,0,4\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="positive input"):
        export_trace(source, "code", tmp_path / "bad")
    with pytest.raises(ValueError, match="dataset"):
        export_trace(source, "unknown", tmp_path / "bad")
