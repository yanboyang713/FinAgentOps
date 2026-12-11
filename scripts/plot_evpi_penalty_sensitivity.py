#!/usr/bin/env python3
"""Plot certified finite-cohort EVPI intervals against the inspection fee."""
from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/finagentops-matplotlib-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-prefix", type=Path, required=True)
    args = parser.parse_args()

    with args.input.open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    required = {
        "failure_penalty_usd", "risk_neutral_evpi_certificate_passed",
        "mean_certified_risk_neutral_evpi_usd", "certified_evpi_ci95_low_usd",
        "certified_evpi_ci95_high_usd",
    }
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"input must include columns: {sorted(required)}")
    rows.sort(key=lambda row: float(row["failure_penalty_usd"]))
    if any(int(row["risk_neutral_evpi_certificate_passed"]) != 1 for row in rows):
        raise ValueError("cannot plot uncertified EVPI rows")

    labels = [f"${float(row['failure_penalty_usd']):g}" for row in rows]
    means = [float(row["mean_certified_risk_neutral_evpi_usd"]) for row in rows]
    lows = [float(row["certified_evpi_ci95_low_usd"]) for row in rows]
    highs = [float(row["certified_evpi_ci95_high_usd"]) for row in rows]
    if any(not (0 < low <= mean <= high) for low, mean, high in zip(lows, means, highs)):
        raise ValueError("expected positive ordered confidence intervals for log scale")

    fig, ax = plt.subplots(figsize=(6.6, 3.7), constrained_layout=True)
    x = list(range(len(rows)))
    lower_error = [mean - low for mean, low in zip(means, lows)]
    upper_error = [high - mean for high, mean in zip(highs, means)]
    colors = ["#D97706" if float(row["failure_penalty_usd"]) == 0.05
              else "#2563EB" for row in rows]
    for i, color in enumerate(colors):
        penalty = float(rows[i]["failure_penalty_usd"])
        if penalty == 0.05:
            label = "historical $0.05 input (not calibrated)"
        elif i == 0:
            label = "uncalibrated sensitivity"
        else:
            label = "_nolegend_"
        ax.errorbar(x[i], means[i], yerr=[[lower_error[i]], [upper_error[i]]],
                    fmt="o", color=color, ecolor=color, capsize=4, markersize=6,
                    linewidth=1.4, zorder=3, label=label)
    fee = 0.0005
    ax.axhline(fee, color="#B91C1C", linestyle="--", linewidth=1.3,
               label="single-execution inspection fee")
    ax.set_yscale("log")
    ax.set_xticks(x, labels)
    ax.set_xlabel("Per-violation failure penalty (USD; synthetic except historical setting)")
    ax.set_ylabel("Certified expected-cost EVPI (USD/workflow)")
    ax.set_title("One-execution information bound and inspection fee")
    ax.grid(axis="y", which="both", alpha=0.22)
    ax.legend(frameon=False, loc="upper left")
    ax.text(0.99, 0.025, "95% workflow-cluster bootstrap intervals; 15 clusters",
            ha="right", va="bottom", transform=ax.transAxes, fontsize=8)

    args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
    for extension in ("pdf", "svg"):
        fig.savefig(args.output_prefix.with_suffix(f".{extension}"),
                    format=extension, metadata={"Date": None})
    plt.close(fig)
    print(f"wrote {args.output_prefix.with_suffix('.pdf')} and .svg")


if __name__ == "__main__":
    main()
