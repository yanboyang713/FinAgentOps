"""Plot paired cost effects and planning time across site counts."""
from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/finagentops-matplotlib")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary_csv", type=Path)
    parser.add_argument("--output", type=Path, default=Path("results/site_scaling/site_scaling.svg"))
    args = parser.parse_args()
    with args.summary_csv.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    topologies = ("full_mesh", "hub_and_spoke", "selective_peering")
    policies = ("no_inspection", "adaptive_voi", "random_matched", "inspect_all_physical")
    colors = {"no_inspection":"#444444", "adaptive_voi":"#176b87",
              "random_matched":"#7d9d55", "inspect_all_physical":"#a34040"}
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    for topology in topologies:
        for policy in policies:
            group = sorted((r for r in rows if r["topology"] == topology and r["policy"] == policy
                            and float(r["service_scale"]) == 1 and float(r["payload_scale"]) == 1),
                           key=lambda r: int(r["site_count"]))
            if not group:
                continue
            x = [int(r["site_count"]) for r in group]
            y = [float(r["paired_delta_vs_no_inspection_usd"]) * 1000 for r in group]
            lo = [float(r["paired_bootstrap_ci95_low_usd"]) * 1000 for r in group]
            hi = [float(r["paired_bootstrap_ci95_high_usd"]) * 1000 for r in group]
            label = f"{topology}: {policy}"
            axes[0].plot(x, y, marker="o", color=colors[policy], linestyle={"full_mesh":"-", "hub_and_spoke":"--", "selective_peering":":"}[topology], label=label)
            axes[0].fill_between(x, lo, hi, color=colors[policy], alpha=.08)
            axes[1].plot(x,
                         [float(r["paired_delta_vs_three_site_no_inspection_usd"]) * 1000 for r in group],
                         marker="o", color=colors[policy], linestyle={"full_mesh":"-", "hub_and_spoke":"--", "selective_peering":":"}[topology], label=label)
            rt = [max(1e-6, float(r["mean_policy_search_seconds"])) for r in group]
            axes[2].plot(x, rt, marker="o", color=colors[policy], linestyle={"full_mesh":"-", "hub_and_spoke":"--", "selective_peering":":"}[topology], label=label)
    axes[0].axhline(0, color="#333333", linewidth=.8)
    axes[0].set_ylabel("Paired cost change (mUSD/workflow)")
    axes[0].set_xlabel("Available deployment sites")
    axes[0].set_title("Information vs same-N no inspection")
    axes[1].axhline(0, color="#333333", linewidth=.8)
    axes[1].set_ylabel("Paired cost change (mUSD/workflow)")
    axes[1].set_xlabel("Available deployment sites")
    axes[1].set_title("Policy vs 3-site no-inspection anchor")
    axes[2].set_yscale("log")
    axes[2].set_ylabel("Policy decision time (seconds, log)")
    axes[2].set_xlabel("Available deployment sites")
    axes[2].set_title("Search computation")
    for ax in axes:
        ax.grid(alpha=.25)
        ax.spines[["top", "right"]].set_visible(False)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, fontsize=7, frameon=False)
    fig.tight_layout(rect=(0, .19, 1, 1))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, bbox_inches="tight")


if __name__ == "__main__":
    main()
