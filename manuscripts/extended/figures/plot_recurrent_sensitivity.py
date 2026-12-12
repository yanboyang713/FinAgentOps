#!/usr/bin/env python3
"""Plot the frozen EVAL-03 recurrent horizon/persistence artifact."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[3]
ARTIFACT = ROOT / "results/pandora_frontier_20261212/recurrent_sensitivity_dev_v3/manifest.json"
OUT = Path(__file__).resolve().parent


def main() -> None:
    manifest = json.loads(ARTIFACT.read_text())
    cells = manifest["cells"]
    persistences = [0.0, 0.95, 1.0]
    colors = {0.0: "#3B6FB6", 0.95: "#D17A22", 1.0: "#4A8F63"}
    markers = {0.0: "o", 0.95: "s", 1.0: "^"}
    offsets = {0.0: -0.055, 0.95: 0.0, 1.0: 0.055}

    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.25), constrained_layout=True)
    ax = axes[0]
    for rho in persistences:
        xs, means, lows, highs = [], [], [], []
        for cell in cells:
            if cell["state_persistence"] != rho:
                continue
            item = cell["summary"]["best_single_net_value_vs_no_inspection"]
            lo, hi = item["ci95"]
            xs.append(cell["horizon"] + offsets[rho])
            means.append(item["mean_savings_usd_proxy"])
            lows.append(item["mean_savings_usd_proxy"] - lo)
            highs.append(hi - item["mean_savings_usd_proxy"])
        ax.errorbar(
            xs, means, yerr=[lows, highs], label=fr"$\rho={rho:g}$",
            color=colors[rho], marker=markers[rho], linewidth=1.5,
            markersize=5, capsize=3, zorder=3,
        )
    ax.axhline(0, color="#555555", linewidth=0.8, linestyle="--", zorder=1)
    ax.set_xticks([1, 2, 3], ["1", "2", "3"])
    ax.set_xlabel("Workflow executions, $H$")
    ax.set_ylabel("Best-single net VOI vs no inspection\n(USD proxy / workflow)")
    ax.set_title("Single compute-sensor policy")
    ax.grid(axis="y", color="#D9DDE3", linewidth=0.7)
    ax.legend(title="State persistence", frameon=False, loc="upper left")

    ax = axes[1]
    for rho in persistences:
        subset = [cell for cell in cells if cell["state_persistence"] == rho]
        xs = [cell["horizon"] + offsets[rho] for cell in subset]
        deltas = [cell["summary"]["joint_incremental_net_value_vs_best_single"]
                  ["mean_savings_usd_proxy"] for cell in subset]
        ax.plot(xs, deltas, marker=markers[rho], color=colors[rho],
                linestyle="none", markersize=5, label=fr"$\rho={rho:g}$")
    ax.axhline(0, color="#555555", linewidth=0.9, linestyle="--", zorder=1)
    ax.set_xticks([1, 2, 3], ["1", "2", "3"])
    ax.set_xlabel("Workflow executions, $H$")
    ax.set_ylabel("Joint policy net value vs best single\n(USD proxy / workflow)")
    ax.set_title("Incremental value of second sensor")
    ax.set_ylim(-5e-5, 5e-5)
    ax.set_yticks([-5e-5, 0.0, 5e-5], ["−5×10⁻⁵", "0", "5×10⁻⁵"])
    ax.grid(axis="y", color="#D9DDE3", linewidth=0.7)
    ax.text(0.98, 0.91, "0 for all 9 cells", transform=ax.transAxes,
            ha="right", va="top", fontsize=8.5, color="#444444")

    fig.suptitle("Recurring-workflow sensitivity (synthetic development model)", fontsize=11)
    fig.savefig(OUT / "recurrent_horizon_persistence.pdf", bbox_inches="tight")
    fig.savefig(OUT / "recurrent_horizon_persistence.svg", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
