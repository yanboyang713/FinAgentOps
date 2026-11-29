"""Render paired cost deltas and observed SLO rates from analyze_adaptive output."""
from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/finagentops-matplotlib")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


POLICIES = ("adaptive_voi", "exact_adaptive", "random_matched",
            "random_exact_matched", "inspect_all")
LABELS = {
    "adaptive_voi": "Greedy VOI", "exact_adaptive": "Exact adaptive",
    "random_matched": "Random, greedy budget", "random_exact_matched": "Random, exact budget",
    "inspect_all": "Inspect all",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary_csv", type=Path)
    parser.add_argument("--output", type=Path, default=Path("results/adaptive_comparison.svg"))
    args = parser.parse_args()
    with args.summary_csv.open(newline="", encoding="utf-8") as stream:
        data = list(csv.DictReader(stream))
    topologies = ("full_mesh", "hub_and_spoke", "selective_peering")
    colors = {p: c for p, c in zip(POLICIES, ("#2878B5", "#D9534F", "#58A55C", "#9B59B6", "#777777"))}
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.0), gridspec_kw={"width_ratios": [1.5, 1]})
    offsets = [0.24, 0.12, 0.0, -0.12, -0.24]
    for yi, topology in enumerate(topologies):
        for j, policy in enumerate(POLICIES):
            row = next(r for r in data if r["topology"] == topology and r["policy"] == policy)
            delta = float(row["paired_delta_vs_no_inspection_usd"]) * 1000
            low = float(row["paired_bootstrap_ci95_low_usd"]) * 1000 if "paired_bootstrap_ci95_low_usd" in row else float(row["paired_bootstrap_ci95_low"]) * 1000
            high = float(row["paired_bootstrap_ci95_high_usd"]) * 1000 if "paired_bootstrap_ci95_high_usd" in row else float(row["paired_bootstrap_ci95_high"]) * 1000
            y = yi + offsets[j]
            axes[0].errorbar(delta, y, xerr=[[delta - low], [high - delta]], fmt="o",
                             color=colors[policy], capsize=2.5, markersize=5,
                             label=LABELS[policy] if yi == 0 else None)
            rate = float(row["slo_violation_rate"]) * 100
            axes[1].scatter(rate, y, color=colors[policy], s=28,
                            label=LABELS[policy] if yi == 0 else None)
    names = ["Full mesh", "Hub and spoke", "Selective peering"]
    for ax in axes:
        ax.set_yticks(range(len(topologies)), names)
        ax.invert_yaxis()
        ax.grid(axis="x", color="#dddddd", linewidth=.7)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].axvline(0, color="#333333", linewidth=.9)
    axes[0].set_xlabel("Paired cost change vs no inspection (mUSD/workflow)")
    axes[0].set_title("Realized total cost")
    axes[1].set_xlabel("Observed SLO violations (%)")
    axes[1].set_title("SLO outcomes")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False)
    fig.suptitle("Adaptive inspection across 403 workflows and two network-state seeds", y=.98)
    fig.tight_layout(rect=(0, .17, 1, .93))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, bbox_inches="tight")


if __name__ == "__main__":
    main()
