#!/usr/bin/env python3
"""Summarize exact subset policies without treating grid cells as samples."""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

SUBSETS = (
    "none", "site0_compute", "site1_compute", "network",
    "site0_compute+site1_compute", "site0_compute+network",
    "site1_compute+network", "site0_compute+site1_compute+network",
)
CLASSES = ("deterministic", "root_randomized")


def n(row, field):
    value = row[field]
    return None if value in ("", "None") else float(value)


def stats(values):
    values = [value for value in values if value is not None]
    if not values:
        return {"n": 0, "mean": None, "positive": 0, "minimum": None, "maximum": None}
    return {
        "n": len(values), "mean": math.fsum(values) / len(values),
        "positive": sum(value > 1e-10 for value in values),
        "minimum": min(values), "maximum": max(values),
    }


def analyze(path: Path):
    raw = path.read_bytes()
    rows = list(csv.DictReader(raw.decode("utf-8").splitlines()))
    if len(rows) != 384 * 8 * 2:
        raise ValueError(f"expected 6144 rows, found {len(rows)}")
    lookup = {}
    for row in rows:
        key = (int(row["cell_id"]), row["policy_class"], row["sensor_subset"])
        if key in lookup:
            raise ValueError(f"duplicate policy row: {key}")
        lookup[key] = row
        if row["feasible"] == "True":
            if n(row, "violation_probability") > n(row, "chance_limit") + 1e-9:
                raise ValueError(f"shared chance constraint violated in {key}")
    expected = {(i, cls, subset) for i in range(384)
                for cls in CLASSES for subset in SUBSETS}
    if set(lookup) != expected:
        raise ValueError("registered cell/class/subset grid is incomplete")

    result = {
        "experiment_id": "JOINT-PROV-SUBSET-01",
        "input": str(path),
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "rows": len(rows),
        "scenario_cells": 384,
        "classes": {},
        "comparisons": {},
        "evidence_boundary": "deterministic synthetic grid; no population confidence intervals",
    }
    subset_map = {}
    for cls in CLASSES:
        noinfo = {i: lookup[(i, cls, "none")] for i in range(384)}
        by_subset = {}
        for subset in SUBSETS:
            subset_rows = [lookup[(i, cls, subset)] for i in range(384)]
            matched = [row for i, row in enumerate(subset_rows)
                       if row["feasible"] == "True" and noinfo[i]["feasible"] == "True"]
            gross = [n(noinfo[int(row["cell_id"])], "operating_cost") - n(row, "operating_cost")
                     for row in matched]
            net = [n(noinfo[int(row["cell_id"])], "total_cost") - n(row, "total_cost")
                   for row in matched]
            fees = [n(row, "inspection_cost") for row in matched]
            if any(abs(net_i - (gross_i - fee_i)) > 1e-9
                   for gross_i, net_i, fee_i in zip(gross, net, fees)):
                raise ValueError(f"gross/fee/net identity failed: {cls}/{subset}")
            risks = [n(row, "violation_probability") for row in matched]
            costs = [n(row, "total_cost") for row in matched]
            by_subset[subset] = {
                "feasible_cells": sum(row["feasible"] == "True" for row in subset_rows),
                "paired_noinfo_feasible_cells": len(matched),
                "mean_total_cost_on_paired_cells": stats(costs)["mean"],
                "mean_violation_on_paired_cells": stats(risks)["mean"],
                "mean_gross_voi": stats(gross)["mean"],
                "mean_inspection_fee": stats(fees)["mean"],
                "mean_net_voi": stats(net)["mean"],
                "positive_net_cells": stats(net)["positive"],
            }
        result["classes"][cls] = by_subset
        subset_map[cls] = by_subset

        comparisons = {}
        for i in range(384):
            single_rows = [lookup[(i, cls, subset)] for subset in SUBSETS[1:4]]
            feasible_singles = [row for row in single_rows if row["feasible"] == "True"]
            best_single = min(feasible_singles, key=lambda row: n(row, "total_cost"), default=None)
            pair = lookup[(i, cls, "site0_compute+site1_compute")]
            full = lookup[(i, cls, "site0_compute+site1_compute+network")]
            net_only = lookup[(i, cls, "network")]
            if best_single is not None and pair["feasible"] == "True":
                comparisons.setdefault("compute_pair_vs_best_single", []).append(
                    n(best_single, "total_cost") - n(pair, "total_cost"))
            if pair["feasible"] == "True" and full["feasible"] == "True":
                comparisons.setdefault("full_vs_compute_pair", []).append(
                    n(pair, "total_cost") - n(full, "total_cost"))
            baseline = noinfo[i]
            if baseline["feasible"] == "True" and net_only["feasible"] == "True":
                comparisons.setdefault("network_only_net_voi", []).append(
                    n(baseline, "total_cost") - n(net_only, "total_cost"))
        result["comparisons"][cls] = {
            name: stats(values) for name, values in comparisons.items()
        }
        # Keep explicit counts and paired denominators, since feasibility can vary.
        result["comparisons"][cls]["denominators"] = {
            name: len(values) for name, values in comparisons.items()
        }
    return result


def main():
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
