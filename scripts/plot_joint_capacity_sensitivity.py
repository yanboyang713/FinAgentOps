#!/usr/bin/env python3
"""Plot descriptive summaries from the frozen JOINT-CAP-01 result table."""
from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/finagentops-capacity-plot-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-prefix", type=Path, required=True)
    args = parser.parse_args()
    with args.input.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 1536:
        raise ValueError(f"expected all 1536 registered rows, got {len(rows)}")
    vectors = []
    for index in range(4):
        group = [r for r in rows if int(r["capacity_index"]) == index]
        if len(group) != 384:
            raise ValueError("each capacity vector must have 384 complete paired cells")
        vectors.append(group)
    labels = [f"({g[0]['slots_site0']}, {g[0]['slots_site1']})" for g in vectors]
    mean_evpi = [sum(float(r["risk_neutral_evpi"]) for r in g) / len(g) for g in vectors]
    mean_net = [sum(float(r["risk_neutral_adaptive_net_voi"]) for r in g) / len(g)
                for g in vectors]
    feasible = {
        "No inspection": [sum(r["chance_noinfo_det_total"] != "" for r in g) for g in vectors],
        "All sensors": [sum(r["chance_all_sensor_det_total"] != "" for r in g) for g in vectors],
        "Free perfect state": [sum(r["chance_perfect_det_total"] != "" for r in g) for g in vectors],
    }

    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(8.0, 3.35), constrained_layout=True)
    x = list(range(len(labels)))
    width = 0.34
    ax0.bar([i - width / 2 for i in x], mean_evpi, width, color="#2563EB",
            label="Perfect-information bound (EVPI)")
    ax0.bar([i + width / 2 for i in x], mean_net, width, color="#D97706",
            label="Exact adaptive net VOI")
    ax0.set_xticks(x, labels)
    ax0.set_xlabel("Available slots per site (private, public)")
    ax0.set_ylabel("Mean synthetic cost units")
    ax0.set_title("Information value by capacity", fontsize=9)
    ax0.grid(axis="y", alpha=0.22)
    ax0.legend(frameon=False, fontsize=7.5)

    colors = ["#374151", "#D97706", "#059669"]
    for (label, counts), color in zip(feasible.items(), colors):
        ax1.plot(x, counts, marker="o", markersize=4.5, linewidth=1.7,
                 color=color, label=label)
    ax1.set_xticks(x, labels)
    ax1.set_ylim(0, 400)
    ax1.set_yticks([0, 96, 192, 288, 384])
    ax1.set_xlabel("Available slots per site (private, public)")
    ax1.set_ylabel("Feasible scenarios (of 384)")
    ax1.set_title("Capacity changes service feasibility", fontsize=9)
    ax1.grid(axis="y", alpha=0.22)
    ax1.legend(frameon=False, fontsize=7.5)
    fig.suptitle("Exact finite-list-schedule sensitivity; synthetic assumptions", fontsize=9)

    args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
    for extension in ("pdf", "svg"):
        fig.savefig(args.output_prefix.with_suffix(f".{extension}"),
                    format=extension, metadata={"Date": None})
    plt.close(fig)
    print(f"wrote {args.output_prefix.with_suffix('.pdf')} and .svg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
