#!/usr/bin/env python3
"""Summarize and plot the preregistered synthetic provisioning screen."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RENTS = (0.05, 0.20, 0.50)
COLORS = {"fixed": "#7B8794", "noinfo": "#264653", "single": "#E69F00", "adaptive": "#0072B2"}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def quantile(values, q):
    return float(np.quantile(np.asarray(values, dtype=float), q, method="linear"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--output-dir", default="results/joint_resource_voi_20261212/provisioning_screen_dev_v1")
    parser.add_argument("--figure-dir", default="manuscripts/extended/figures")
    args = parser.parse_args()
    input_dir = Path(args.input_dir)
    if not input_dir.is_absolute():
        input_dir = ROOT / input_dir
    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = ROOT / output_dir
    figure_dir = Path(args.figure_dir)
    if not figure_dir.is_absolute():
        figure_dir = ROOT / figure_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    figure_dir.mkdir(parents=True, exist_ok=True)

    source = input_dir / "results.csv"
    rows = list(csv.DictReader(source.open(encoding="utf-8", newline="")))
    if len(rows) != 1152:
        raise ValueError(f"expected 1,152 complete registered scenarios, found {len(rows)}")
    numeric = ["slot_rent", "base_fixed_one_cost", "noinfo_cost", "evpi",
               "best_single_gross_voi", "best_single_net_voi", "adaptive_gross_voi",
               "adaptive_net_voi", "adaptive_minus_single_net", "noinfo_risk",
               "single_risk", "adaptive_risk"]
    for row in rows:
        for key in numeric:
            row[key] = float(row[key])
        for prefix in ("noinfo", "single", "adaptive"):
            for key in ("cost", "operating_cost", "inspection_cost", "risk",
                        "activation_cost", "provisioning_cost", "service_cost",
                        "transfer_cost", "late_penalty_cost"):
                row[f"{prefix}_{key}"] = float(row[f"{prefix}_{key}"])

    grouped = {rent: [row for row in rows if row["slot_rent"] == rent] for rent in RENTS}
    if any(len(group) != 384 for group in grouped.values()):
        raise ValueError("each registered rent level must contain exactly 384 rows")

    # Internal accounting and ordering checks before summarizing.
    for row in rows:
        for prefix in ("noinfo", "single", "adaptive"):
            components = math.fsum(row[f"{prefix}_{name}_cost"] for name in
                                   ("activation", "provisioning", "service", "transfer", "late_penalty"))
            if not math.isclose(components, row[f"{prefix}_operating_cost"], abs_tol=1e-9):
                raise AssertionError(f"{prefix} cost ledger does not balance")
        if row["adaptive_cost"] > row["single_cost"] + 1e-9:
            raise AssertionError("exact adaptive policy is worse than the single-sensor restriction")
        if row["single_cost"] > row["noinfo_cost"] + 1e-9:
            raise AssertionError("optional single-sensor policy is worse than no information")
        if row["adaptive_gross_voi"] > row["evpi"] + 1e-8:
            raise AssertionError("gross VOI exceeds the full-information bound")
        if row["noinfo_cost"] > row["base_fixed_one_cost"] + 1e-9:
            raise AssertionError("expanded provisioning action set worsens no-information optimum")

    paired = {}
    by_cell = {}
    for row in rows:
        by_cell.setdefault(int(row["base_cell_id"]), []).append(row)
    if len(by_cell) != 384 or any(len(v) != 3 for v in by_cell.values()):
        raise ValueError("rent sensitivity is not a complete 384-cell paired design")
    for cell_id, group in by_cell.items():
        group.sort(key=lambda row: row["slot_rent"])
        for metric in ("noinfo_cost", "single_cost", "adaptive_cost", "base_fixed_one_cost"):
            vals = [row[metric] for row in group]
            if any(vals[i + 1] < vals[i] - 1e-9 for i in range(2)):
                raise AssertionError(f"cost fell as rent rose in cell {cell_id}: {metric}")
        advantages = [row["base_fixed_one_cost"] - row["noinfo_cost"] for row in group]
        if any(advantages[i + 1] > advantages[i] + 1e-9 for i in range(2)):
            raise AssertionError(f"extra-capacity advantage increased with rent in cell {cell_id}")

    summary = {
        "experiment_id": "JOINT-PROV-01",
        "evidence_class": "exploratory deterministic synthetic factorial; no statistical sampling",
        "source_results_sha256": digest(source),
        "run_metadata_sha256": digest(input_dir / "metadata.json"),
        "scenario_count": len(rows),
        "paired_base_cells": len(by_cell),
        "invariants": {
            "component_ledgers_balance": True,
            "adaptive_no_worse_than_best_single": True,
            "optional_single_no_worse_than_no_information": True,
            "gross_voi_within_evpi": True,
            "expanded_capacity_noinfo_no_worse_than_fixed_one": True,
            "all_costs_nondecreasing_in_slot_rent_per_cell": True,
            "extra_capacity_advantage_nonincreasing_in_rent_per_cell": True,
        },
        "rent_sensitivity": [],
    }
    for rent in RENTS:
        rs = grouped[rent]
        record = {"slot_rent_units_per_episode": rent, "n_scenarios": len(rs)}
        metrics = {
            "fixed_one_cost": [r["base_fixed_one_cost"] for r in rs],
            "optimized_provisioning_noinfo_cost": [r["noinfo_cost"] for r in rs],
            "evpi": [r["evpi"] for r in rs],
            "best_single_gross_voi": [r["best_single_gross_voi"] for r in rs],
            "best_single_net_voi": [r["best_single_net_voi"] for r in rs],
            "adaptive_gross_voi": [r["adaptive_gross_voi"] for r in rs],
            "adaptive_net_voi": [r["adaptive_net_voi"] for r in rs],
            "adaptive_minus_best_single_net": [r["adaptive_minus_single_net"] for r in rs],
            "noinfo_risk": [r["noinfo_risk"] for r in rs],
            "single_risk": [r["single_risk"] for r in rs],
            "adaptive_risk": [r["adaptive_risk"] for r in rs],
            "adaptive_expected_provision_cost": [r["adaptive_provisioning_cost"] for r in rs],
        }
        for name, values in metrics.items():
            record[name] = {
                "mean": statistics.mean(values),
                "median": statistics.median(values),
                "q10": quantile(values, 0.10),
                "q90": quantile(values, 0.90),
            }
        record["positive_adaptive_net_value_cells"] = sum(r["adaptive_net_voi"] > 1e-10 for r in rs)
        record["positive_adaptive_over_single_cells"] = sum(r["adaptive_minus_single_net"] > 1e-10 for r in rs)
        record["mean_positive_adaptive_over_single_gain"] = statistics.mean(
            [r["adaptive_minus_single_net"] for r in rs if r["adaptive_minus_single_net"] > 1e-10]
        ) if record["positive_adaptive_over_single_cells"] else 0.0
        record["fixed_one_to_optimized_provisioning_mean_reduction_fraction"] = statistics.mean(
            (r["base_fixed_one_cost"] - r["noinfo_cost"]) / r["base_fixed_one_cost"]
            for r in rs
        )
        summary["rent_sensitivity"].append(record)
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
        "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 9,
        "legend.fontsize": 7, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.18, "grid.linestyle": "-",
        "savefig.bbox": "tight", "pdf.fonttype": 42, "ps.fonttype": 42,
    })
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.0))
    x = np.arange(len(RENTS))
    width = 0.34
    for offset, key, label, color in (
        (-width / 2, "fixed_one_cost", "Fixed one-slot reference", COLORS["fixed"]),
        (width / 2, "optimized_provisioning_noinfo_cost", "Optimized provisioning, no inspection", COLORS["noinfo"]),
    ):
        means = [summary["rent_sensitivity"][i][key]["mean"] for i in range(len(RENTS))]
        lo = [means[i] - summary["rent_sensitivity"][i][key]["q10"] for i in range(len(RENTS))]
        hi = [summary["rent_sensitivity"][i][key]["q90"] - means[i] for i in range(len(RENTS))]
        axes[0].bar(x + offset, means, width=width, color=color, label=label,
                    yerr=np.array([lo, hi]), capsize=2, linewidth=0)
    axes[0].set_xticks(x, [f"{rent:g}" for rent in RENTS])
    axes[0].set_xlabel("Per-slot rent (synthetic units / episode)")
    axes[0].set_ylabel("Expected cost (synthetic units)")
    axes[0].set_title("Provisioning choice and cost")
    axes[0].legend(frameon=False, loc="best")

    comparisons = (
        ("best_single_net_voi", "Best single sensor", COLORS["single"]),
        ("adaptive_net_voi", "Exact adaptive inspection", COLORS["adaptive"]),
        ("adaptive_minus_single_net", "Adaptive increment over single", "#009E73"),
    )
    offsets = np.linspace(-width, width, len(comparisons))
    for offset, (key, label, color) in zip(offsets, comparisons):
        by_rent = [[r[key] for r in grouped[rent]] for rent in RENTS]
        means = [statistics.mean(v) for v in by_rent]
        lo = [means[i] - quantile(by_rent[i], .10) for i in range(len(RENTS))]
        hi = [quantile(by_rent[i], .90) - means[i] for i in range(len(RENTS))]
        axes[1].bar(x + offset, means, width=width / 3, color=color, label=label,
                    yerr=np.array([lo, hi]), capsize=2, linewidth=0)
    axes[1].axhline(0, color="#333333", linewidth=.8)
    axes[1].set_xticks(x, [f"{rent:g}" for rent in RENTS])
    axes[1].set_xlabel("Per-slot rent (synthetic units / episode)")
    axes[1].set_ylabel("Net value relative to no inspection")
    axes[1].set_title("Information value")
    axes[1].legend(frameon=False, loc="best")
    fig.text(.5, .005, "Bars show means; whiskers span the 10th–90th percentiles of 384 deterministic scenario cells (not confidence intervals).",
             ha="center", fontsize=7)
    fig.tight_layout(rect=(0, .055, 1, 1))
    for suffix in ("pdf", "svg", "png"):
        fig.savefig(figure_dir / f"joint-provisioning-sensitivity.{suffix}",
                    dpi=300 if suffix == "png" else None)
    plt.close(fig)
    print(json.dumps({"summary": str(output_dir / "summary.json"),
                      "figure": str(figure_dir / "joint-provisioning-sensitivity.pdf"),
                      "source_results_sha256": summary["source_results_sha256"],
                      "invariants": summary["invariants"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
