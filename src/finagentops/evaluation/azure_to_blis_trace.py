"""Export Azure workload-only request fields as a BLIS TraceV4 pair.

The Azure trace does not include serving model or measured response times. The
export therefore leaves model blank (deployment scenario supplies the profile)
and leaves outcome timestamps at zero. It preserves only arrival and token
counts; this adapter does not calibrate or infer GPU-serving performance.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
from datetime import datetime
from pathlib import Path


BLIS_COLUMNS = (
    "request_id", "client_id", "tenant_id", "slo_class", "session_id",
    "round_index", "prefix_group", "prefix_length", "streaming",
    "input_tokens", "output_tokens", "text_tokens", "image_tokens",
    "audio_tokens", "video_tokens", "reason_ratio", "model", "deadline_us",
    "arrival_time_us", "first_chunk_time_us", "last_chunk_time_us", "status",
    "think_time_us",
)


def _timestamp(value: str) -> datetime:
    value = value.strip()
    if "." in value:
        whole, fraction = value.split(".", 1)
        value = f"{whole}.{fraction[:6]}"
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S.%f")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def export_trace(source: Path, dataset: str, output_prefix: Path,
                 *, limit: int | None = 500, seed: int = 6111) -> dict:
    if dataset not in {"code", "conv"}:
        raise ValueError("dataset must be 'code' or 'conv'")
    if limit is not None and limit < 1:
        raise ValueError("limit must be positive or None")
    requests: list[tuple[datetime, int, int]] = []
    with source.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        required = {"TIMESTAMP", "ContextTokens", "GeneratedTokens"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"unexpected Azure trace schema: {source}")
        for row in reader:
            input_tokens = int(row["ContextTokens"])
            output_tokens = int(row["GeneratedTokens"])
            if input_tokens <= 0 or output_tokens <= 0:
                raise ValueError("BLIS replay needs positive input and output token counts")
            requests.append((_timestamp(row["TIMESTAMP"]), input_tokens, output_tokens))
    requests.sort(key=lambda row: row[0])
    if limit is not None:
        requests = requests[:limit]
    if not requests:
        raise ValueError("no trace requests selected")

    output_prefix.parent.mkdir(parents=True, exist_ok=True)
    header_path = output_prefix.with_suffix(".yaml")
    data_path = output_prefix.with_suffix(".csv")
    header_path.write_text(
        f"trace_version: 4\ntime_unit: microseconds\nmode: converted\nworkload_seed: {seed}\n",
        encoding="utf-8",
    )
    origin = requests[0][0]
    with data_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=BLIS_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for request_id, (timestamp, input_tokens, output_tokens) in enumerate(requests):
            arrival_us = round((timestamp - origin).total_seconds() * 1_000_000)
            writer.writerow({
                "request_id": request_id,
                "client_id": f"azure-2023-{dataset}",
                "tenant_id": f"azure-2023-{dataset}",
                "slo_class": "standard",
                "session_id": "",
                "round_index": 0,
                "prefix_group": "",
                "prefix_length": 0,
                "streaming": "true",
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "text_tokens": input_tokens,
                "image_tokens": 0,
                "audio_tokens": 0,
                "video_tokens": 0,
                "reason_ratio": 0,
                "model": "",
                "deadline_us": 0,
                "arrival_time_us": arrival_us,
                "first_chunk_time_us": 0,
                "last_chunk_time_us": 0,
                "status": "ok",
                "think_time_us": "",
            })
    return {
        "format": "BLIS TraceV4",
        "dataset": dataset,
        "source_file": source.name,
        "source_sha256": sha256(source),
        "source_url": (
            "https://github.com/Azure/AzurePublicDataset/blob/master/data/"
            f"AzureLLMInferenceTrace_{dataset}.csv"
        ),
        "request_count": len(requests),
        "limit": limit,
        "seed": seed,
        "header_file": str(header_path),
        "data_file": str(data_path),
        "input_fields_preserved": ["timestamp (microsecond precision)", "ContextTokens", "GeneratedTokens"],
        "unknown_fields": ["model identity/revision", "hardware", "measured latency", "queue", "SLO"],
        "synthetic_fields": [
            "BLIS-required client/tenant labels", "blank model (scenario supplies simulated model)",
            "no deadline", "status label", "zero first/last chunk outcome timestamps",
        ],
        "limitations": "Workload-format conversion only; BLIS scenario supplies a synthetic serving profile. No GPU performance is measured or inferred.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--dataset", choices=("code", "conv"), required=True)
    parser.add_argument("--output-prefix", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=500)
    parser.add_argument("--seed", type=int, default=6111)
    args = parser.parse_args()
    manifest = export_trace(args.source, args.dataset, args.output_prefix,
                            limit=args.limit, seed=args.seed)
    print(
        f"wrote {manifest['request_count']} requests to "
        f"{manifest['header_file']} and {manifest['data_file']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
