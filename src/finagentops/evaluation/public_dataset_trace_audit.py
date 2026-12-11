"""Summarize a bounded Hugging Face dataset-server preview of agent traces.

The output intentionally contains aggregate counts and quantiles only. It does
not identify GPU service time, queue delay, or infrastructure state.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

DATASET = "harvardMadsys/freeinference_agentic_trace"
DATASET_REVISION = "f65ece8f88f53e3d4e86766b565b8bc3f79344b1"
LICENSE = "CC-BY-4.0"
DATASET_PAPER = "https://doi.org/10.5281/zenodo.23903440"
QUANTILES = (0.5, 0.9, 0.95, 0.99)


def _numeric(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else None


def _quantiles(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {f"p{int(q * 100)}": None for q in QUANTILES}
    ordered = sorted(values)
    result = {}
    for q in QUANTILES:
        index = (len(ordered) - 1) * q
        low, high = math.floor(index), math.ceil(index)
        frac = index - low
        result[f"p{int(q * 100)}"] = ordered[low] * (1 - frac) + ordered[high] * frac
    return result


def _mapping_list(parent: dict[str, Any], key: str, where: str) -> list[dict[str, Any]]:
    value = parent.get(key, [])
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"{where}.{key} must be a list of objects")
    return value


def summarize_preview(preview: dict[str, Any], *, input_sha256: str,
                      generated_utc: str | None = None) -> dict[str, Any]:
    rows = preview.get("rows")
    if not isinstance(rows, list):
        raise ValueError("preview must contain a rows list")
    top_sessions = []
    for i, wrapped in enumerate(rows):
        if not isinstance(wrapped, dict) or not isinstance(wrapped.get("row"), dict):
            raise ValueError(f"preview row {i} must contain a row object")
        top_sessions.append(wrapped["row"])

    sessions_by_depth: Counter[int] = Counter()
    observed_session_ids: set[str] = set()
    session_id_occurrences = 0
    harnesses: Counter[str] = Counter()
    days: Counter[str] = Counter()
    models: Counter[str] = Counter()
    providers: Counter[str] = Counter()
    finish_reasons: Counter[str] = Counter()
    tool_categories: Counter[str] = Counter()
    request_durations: list[float] = []
    ttft: list[float] = []
    input_tokens: list[float] = []
    output_tokens: list[float] = []
    cached_tokens: list[float] = []
    tool_latencies: list[float] = []
    request_times: list[float] = []
    request_intervals: list[tuple[float, float]] = []
    total_requests = 0
    total_tools = 0
    missing_ttft = 0
    invalid_token_values = 0
    invalid_timestamp_values = 0
    invalid_duration_pairs = 0

    def visit(session: dict[str, Any], depth: int, origin: str) -> None:
        nonlocal total_requests, total_tools, missing_ttft, invalid_token_values
        nonlocal invalid_timestamp_values, invalid_duration_pairs
        nonlocal session_id_occurrences
        sessions_by_depth[depth] += 1
        session_id = session.get("session_id")
        if isinstance(session_id, str):
            observed_session_ids.add(session_id)
            session_id_occurrences += 1
        # These outputs are explicitly top-level counts; nested subagent
        # sessions are counted separately by recursive_session_count_by_depth.
        if depth == 0:
            harness = session.get("harness")
            day = session.get("day")
            if isinstance(harness, str):
                harnesses[harness] += 1
            if isinstance(day, str):
                days[day] += 1
        for request_index, request in enumerate(_mapping_list(session, "requests", origin)):
            total_requests += 1
            where = f"{origin}.requests[{request_index}]"
            model = request.get("model")
            provider = request.get("provider")
            reason = request.get("finish_reason")
            if isinstance(model, str):
                models[model] += 1
            if isinstance(provider, str):
                providers[provider] += 1
            if isinstance(reason, str):
                finish_reasons[reason] += 1

            start = _numeric(request.get("start_ms"))
            end = _numeric(request.get("end_ms"))
            if request.get("start_ms") is not None and start is None:
                invalid_timestamp_values += 1
            if request.get("end_ms") is not None and end is None:
                invalid_timestamp_values += 1
            if start is not None:
                request_times.append(start)
            if start is not None and end is not None and end >= start:
                request_durations.append(end - start)
                request_intervals.append((start, end))
            elif start is not None or end is not None:
                invalid_duration_pairs += 1

            first = _numeric(request.get("ttft_ms"))
            if first is None:
                missing_ttft += 1
            else:
                ttft.append(first)

            tokens = request.get("provider_tokens")
            if tokens is not None and not isinstance(tokens, dict):
                raise ValueError(f"{where}.provider_tokens must be an object or null")
            for key, target in (("prompt", input_tokens), ("completion", output_tokens), ("cached", cached_tokens)):
                value = _numeric(tokens.get(key)) if tokens else None
                if value is not None:
                    target.append(value)
                elif tokens is not None and tokens.get(key) is not None:
                    invalid_token_values += 1

            tools = _mapping_list(request, "tool_calls", where)
            total_tools += len(tools)
            for tool_index, tool in enumerate(tools):
                category = tool.get("category")
                if isinstance(category, str):
                    tool_categories[category] += 1
                latency = _numeric(tool.get("latency_ms"))
                if latency is not None:
                    tool_latencies.append(latency)
                subagent = tool.get("subagent")
                if subagent is not None:
                    if not isinstance(subagent, dict):
                        raise ValueError(f"{where}.tool_calls[{tool_index}].subagent must be object or null")
                    visit(subagent, depth + 1, f"{where}.tool_calls[{tool_index}].subagent")

    for index, session in enumerate(top_sessions):
        visit(session, 0, f"preview.rows[{index}].row")

    return {
        "schema_version": 1,
        "generated_utc": generated_utc or datetime.now(timezone.utc).isoformat(),
        "dataset": DATASET,
        "dataset_revision": DATASET_REVISION,
        "dataset_revision_note": (
            "Hub metadata commit observed during acquisition; the dataset-server rows endpoint "
            "does not expose a revision parameter. The raw preview SHA-256 pins the analyzed bytes."
        ),
        "license": LICENSE,
        "dataset_paper_url": DATASET_PAPER,
        "source_api": "https://datasets-server.huggingface.co/rows?dataset=harvardMadsys%2Ffreeinference_agentic_trace&config=traces&split=week_2026_05_17&offset=0&length=100",
        "evidence_type": "bounded preview from the published production agent-serving trace; descriptive schema audit only",
        "source_preview": {
            "input_sha256": input_sha256,
            "requested_offset": 0,
            "requested_length": 100,
            "returned_top_level_sessions": len(top_sessions),
            "week_split_rows_reported": preview.get("num_rows_total"),
            "rows_per_page_reported": preview.get("num_rows_per_page"),
            "partial_response": preview.get("partial"),
        },
        "observed_preview": {
            "recursive_session_count_by_depth": {str(k): v for k, v in sorted(sessions_by_depth.items())},
            "session_id_occurrence_count": session_id_occurrences,
            "unique_session_id_count": len(observed_session_ids),
            "duplicate_session_id_occurrence_count": session_id_occurrences - len(observed_session_ids),
            "day_counts_in_top_level_sessions": dict(sorted(days.items())),
            "top_level_harness_counts": dict(sorted(harnesses.items())),
            "request_count_including_nested_subagents": total_requests,
            "tool_call_count_including_nested_subagents": total_tools,
            # Keep only cardinalities: low-frequency model/provider labels can
            # be identifying even when the dataset pseudonymizes them.
            "distinct_model_label_count": len(models),
            "distinct_anonymized_provider_label_count": len(providers),
            "finish_reason_counts": dict(sorted(finish_reasons.items())),
            "tool_category_counts": dict(sorted(tool_categories.items())),
            "request_duration_ms_r7": _quantiles(request_durations),
            "ttft_ms_r7": _quantiles(ttft),
            "ttft_missing_request_count": missing_ttft,
            "provider_prompt_tokens_r7": _quantiles(input_tokens),
            "provider_completion_tokens_r7": _quantiles(output_tokens),
            "provider_cached_tokens_r7": _quantiles(cached_tokens),
            "tool_latency_ms_r7": _quantiles(tool_latencies),
            "request_start_time_ms_min_max": ([min(request_times), max(request_times)] if request_times else None),
            "invalid_timestamp_value_count": invalid_timestamp_values,
            "invalid_or_incomplete_duration_pair_count": invalid_duration_pairs,
            "invalid_token_value_count": invalid_token_values,
            "request_start_interarrival_ms_r7": _quantiles(
                [b - a for a, b in zip(sorted(request_times), sorted(request_times)[1:])]
            ),
            "max_overlapping_observed_requests": _max_overlap(request_intervals),
        },
        "limitations": [
            "This is the first 100 returned session rows from one week split, not a random or representative sample.",
            "The published trace reports application/provider response latency and TTFT, not GPU execution time or a separate queue-delay measurement.",
            "Provider identifiers are anonymized and infrastructure/GPU configuration is not joined to these request records.",
            "Separate FreeInference GPU telemetry has not been linked to these sessions; do not join without shared identifiers and verified temporal alignment.",
            "No statistical or population inference is made from this schema preview.",
        ],
    }


def _max_overlap(intervals: list[tuple[float, float]]) -> int:
    """Maximum overlap for half-open [start,end) observed request intervals."""
    events: list[tuple[float, int]] = []
    for start, end in intervals:
        if end > start:
            events.extend(((start, 1), (end, -1)))
    active = maximum = 0
    for _, delta in sorted(events):  # end (-1) precedes start (+1) at ties
        active += delta
        maximum = max(maximum, active)
    return maximum


def load_preview(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if path.suffix == ".gz":
        payload = gzip.decompress(raw)
    else:
        payload = raw
    try:
        preview = json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"could not parse dataset-server JSON preview: {path}") from exc
    if not isinstance(preview, dict):
        raise ValueError("dataset-server preview must be a JSON object")
    return preview, digest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="dataset-server JSON response or .json.gz")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    preview, digest = load_preview(args.input)
    summary = summarize_preview(preview, input_sha256=digest)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}: {summary['observed_preview']['request_count_including_nested_subagents']} requests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
