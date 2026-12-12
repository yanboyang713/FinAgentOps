#!/usr/bin/env python3
"""Audit and summarize the frozen JOINT-PROV-CHANCE-01 CSV grid."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path


def _number(row: dict[str, str], key: str) -> float | None:
    value = row.get(key, "")
    return None if value in ("", "None") else float(value)


def _stats(rows: list[dict[str, str]], key: str) -> dict[str, float | int | None]:
    values = [_number(row, key) for row in rows]
    values = [value for value in values if value is not None]
    if not values:
        return {"n": 0, "mean": None, "min": None, "max": None, "positive": 0}
    return {
        "n": len(values),
        "mean": math.fsum(values) / len(values),
        "min": min(values),
        "max": max(values),
        "positive": sum(value > 1e-10 for value in values),
    }


def analyze(input_path: Path) -> dict:
    raw = input_path.read_bytes()
    rows = list(csv.DictReader(raw.decode("utf-8").splitlines()))
    if len(rows) != 384 or len({row["cell_id"] for row in rows}) != 384:
        raise ValueError("expected 384 unique registered cells")
    max_identity_error = 0.0
    for row in rows:
        for policy_class in ("det", "rand"):
            pairs = (
                (f"{policy_class}_best_single_gross_voi",
                 f"{policy_class}_best_single_net_voi",
                 f"best_single_{policy_class}_fee"),
                (f"{policy_class}_all_sensor_gross_voi",
                 f"{policy_class}_net_voi_vs_noinfo",
                 f"all_sensor_{policy_class}_fee"),
            )
            for gross_key, net_key, fee_key in pairs:
                gross, net, fee = (_number(row, key) for key in
                                   (gross_key, net_key, fee_key))
                if gross is not None:
                    if net is None or fee is None:
                        raise ValueError(f"missing VOI accounting field in {row['cell_id']}")
                    max_identity_error = max(max_identity_error,
                                             abs(net - (gross - fee)))
    if max_identity_error > 1e-10:
        raise ValueError(f"net != gross - fee (max error {max_identity_error})")

    out: dict = {
        "experiment_id": "JOINT-PROV-CHANCE-01",
        "input": str(input_path),
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "registered_cells": len(rows),
        "gross_net_fee_max_identity_error": max_identity_error,
        "classes": {},
        "feasibility_counts": {},
        "increment_over_best_single": {},
    }
    for policy_class in ("det", "rand"):
        label = "deterministic" if policy_class == "det" else "root_randomized"
        noinfo_key = f"noinfo_{policy_class}_total"
        common = [row for row in rows if _number(row, noinfo_key) is not None]
        block = {}
        for policy, prefix in (("no_information", "noinfo_"),
                               ("best_single", "best_single_"),
                               ("all_sensors", "all_sensor_"),
                               ("perfect_information", "perfect_")):
            total_key = f"{prefix}{policy_class}_total"
            risk_key = f"{prefix}{policy_class}_risk"
            feasible_rows = [row for row in rows if _number(row, total_key) is not None]
            paired_rows = [row for row in common if _number(row, total_key) is not None]
            block[policy] = {
                "feasible_cells": len(feasible_rows),
                "mean_total_on_noinfo_feasible_cells": _stats(paired_rows, total_key)["mean"],
                "mean_violation_on_noinfo_feasible_cells": _stats(paired_rows, risk_key)["mean"],
            }
        for policy, key in (("best_single", f"{policy_class}_best_single_gross_voi"),
                            ("all_sensors", f"{policy_class}_all_sensor_gross_voi")):
            block[policy]["gross_voi"] = _stats(common, key)
            net_key = (f"{policy_class}_best_single_net_voi" if policy == "best_single"
                       else f"{policy_class}_net_voi_vs_noinfo")
            fee_key = (f"best_single_{policy_class}_fee" if policy == "best_single"
                       else f"all_sensor_{policy_class}_fee")
            block[policy]["net_voi"] = _stats(common, net_key)
            block[policy]["mean_inspection_fee"] = _stats(common, fee_key)["mean"]
        out["classes"][label] = block

        both_informed = [row for row in rows
                         if _number(row, f"best_single_{policy_class}_total") is not None
                         and _number(row, f"all_sensor_{policy_class}_total") is not None]
        gains = [(_number(row, f"best_single_{policy_class}_total")
                  - _number(row, f"all_sensor_{policy_class}_total"))
                 for row in both_informed]
        out["increment_over_best_single"][label] = {
            "comparable_feasible_cells": len(gains),
            "positive_cells": sum(value > 1e-10 for value in gains),
            "mean_gain": math.fsum(gains) / len(gains) if gains else None,
            "max_gain": max(gains) if gains else None,
        }

        feasibility_keys = {
            "no_information": f"noinfo_{policy_class}_total",
            "best_single": f"best_single_{policy_class}_total",
            "all_sensors": f"all_sensor_{policy_class}_total",
            "perfect_information": f"perfect_{policy_class}_total",
        }
        for policy, key in feasibility_keys.items():
            out["feasibility_counts"].setdefault(label, {})[policy] = sum(
                _number(row, key) is not None for row in rows
            )
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    summary = analyze(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
