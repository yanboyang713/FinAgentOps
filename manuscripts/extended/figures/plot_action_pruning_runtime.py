#!/usr/bin/env python3
"""Replot frozen ALG-02 paired exact-solver runtime artifacts (no new runs)."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[3]
RUNS = {
    "Development": ROOT / "results/pandora_frontier_20261212/action_pruning_dev_v2",
    "Fresh internal": ROOT / "results/pandora_frontier_20261212/action_pruning_fresh_v1",
}
COLORS = {"Development": "#0072B2", "Fresh internal": "#D55E00"}
MARKERS = {"parallel": "o", "sequential": "s", "supervisor": "^"}


def main() -> None:
    print("loading saved paired timing artifacts", flush=True)
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["DejaVu Serif"],
        "font.size": 9, "axes.labelsize": 9, "legend.fontsize": 8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.18, "grid.linestyle": "-",
        "savefig.bbox": "tight", "pdf.fonttype": 42,
    })
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.15))
    ax, ax2 = axes
    y_positions = {"Development": 1, "Fresh internal": 0}
    for label, run_dir in RUNS.items():
        records = json.loads((run_dir / "paired_runtime.json").read_text())
        manifest = json.loads((run_dir / "manifest.json").read_text())
        joint = [r for r in records if r["sensor_set"] == "joint"]
        color = COLORS[label]
        ypos = y_positions[label]
        offsets = {"parallel": -0.18, "sequential": 0.0, "supervisor": 0.18}
        for pattern, marker in MARKERS.items():
            subset = [r for r in joint if r["pattern"] == pattern]
            ax.scatter([r["speedup"] for r in subset],
                       [ypos + offsets[pattern]] * len(subset),
                       marker=marker, s=34, color=color,
                       edgecolor="white", linewidth=0.5,
                       label=f"{label}: {pattern}" if label == "Development" else None,
                       zorder=3)
            ax2.scatter([r["fraction_actions_removed"] for r in subset],
                        [ypos + offsets[pattern]] * len(subset),
                        marker=marker, s=34, color=color,
                        edgecolor="white", linewidth=0.5, zorder=3)
        mean = manifest["joint_mode_mean_speedup"]
        lo, hi = manifest["joint_mode_workflow_bootstrap_95_ci"]
        ax.errorbar(mean, ypos - 0.34, xerr=[[mean-lo], [hi-mean]],
                    fmt="D", color=color, capsize=3, markersize=4,
                    zorder=4)
        ax.text(0.99, ypos + 0.28,
                f"median {manifest['joint_mode_median_speedup']:.2f}x",
                transform=ax.get_yaxis_transform(), ha="right", va="center",
                color=color, fontsize=8)
    print("rendering vector plot", flush=True)
    ax.axvline(1, color="#555555", linestyle="--", linewidth=1)
    ax.set_xscale("log")
    ax.set_xlim(0.8, 35)
    ax.set_yticks([0, 1], ["Fresh internal", "Development"])
    ax.set_xlabel("Exact solver speedup (unpruned / reduced; log scale)")
    ax.set_title("Solver runtime")
    ax2.set_xlim(-0.03, 1.03)
    ax2.set_xticks(np.arange(0, 1.01, 0.2), [f"{x:.0%}" for x in np.arange(0, 1.01, 0.2)])
    ax2.set_yticks([0, 1], ["Fresh internal", "Development"])
    ax2.set_xlabel("Placement actions removed")
    ax2.set_title("Reduction size")
    fig.suptitle("Observation-preserving action reduction on 24 generated workflows", y=0.99)
    legend_handles = [
        Line2D([], [], marker="o", color="black", linestyle="None", markersize=5, label="Parallel DAG"),
        Line2D([], [], marker="s", color="black", linestyle="None", markersize=5, label="Sequential DAG"),
        Line2D([], [], marker="^", color="black", linestyle="None", markersize=5, label="Supervisor DAG"),
        Line2D([], [], marker="o", color=COLORS["Development"], linestyle="None", markersize=5, label="Development"),
        Line2D([], [], marker="o", color=COLORS["Fresh internal"], linestyle="None", markersize=5, label="Fresh internal"),
        Line2D([], [], marker="D", color="#555555", linestyle="-", markersize=4, label="Mean; 95% workflow bootstrap CI"),
    ]
    fig.legend(handles=legend_handles, loc="lower center", bbox_to_anchor=(0.5, -0.02),
               ncol=3, frameon=False, fontsize=7.5)
    fig.subplots_adjust(left=0.10, right=0.98, top=0.83, bottom=0.25, wspace=0.34)
    out = Path(__file__).resolve().parent / "action_pruning_runtime.pdf"
    fig.savefig(out)
    print("wrote PDF", flush=True)
    fig.savefig(out.with_suffix(".svg"))
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    main()
