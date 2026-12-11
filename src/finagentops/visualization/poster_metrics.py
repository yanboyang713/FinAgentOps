"""Reproduce the two-seed topology summary and paired-difference figure for poster.html."""
from __future__ import annotations

import csv
import json
import math
import random
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
POSTER_OUTPUT = ROOT / "results/poster"
RUNS = (
    ROOT / "results/exact_adaptive/episodes.csv",
    ROOT / "results/exact_adaptive_seed6112/episodes.csv",
)
TOPOLOGIES = ("full_mesh", "hub_and_spoke", "selective_peering")
POLICIES = (
    "cheapest_feasible", "no_inspection", "adaptive_voi", "exact_adaptive",
    "random_exact_matched", "inspect_all",
)
PAIRED_POLICIES = ("no_inspection", "adaptive_voi", "exact_adaptive")
N_BOOTSTRAP = 2000


def read_rows() -> list[dict]:
    rows = []
    for seed, path in enumerate(RUNS):
        with path.open(newline="", encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                row["state_seed"] = seed
                for key in ("total_cost_usd", "latency_ms"):
                    row[key] = float(row[key])
                row["slo_violation"] = int(row["slo_violation"])
                row["inspection_count"] = int(row["inspection_count"])
                rows.append(row)
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def topology_summary(rows: list[dict]) -> list[dict]:
    output = []
    for policy in POLICIES:
        for topology in TOPOLOGIES:
            group = [r for r in rows if r["policy"] == policy and r["topology"] == topology]
            cluster_costs: dict[tuple[str, str], list[float]] = defaultdict(list)
            for row in group:
                cluster_costs[(row["domain"], row["run_id"])].append(row["total_cost_usd"])
            cluster_means = [statistics.mean(values) for values in cluster_costs.values()]
            rng = random.Random(20261129 + sum(map(ord, policy + topology)))
            boot = [statistics.mean(cluster_means[rng.randrange(len(cluster_means))]
                                    for _ in range(len(cluster_means)))
                    for _ in range(N_BOOTSTRAP)]
            boot.sort()
            output.append({
                "policy": policy,
                "topology": topology,
                "workflow_state_observations": len(group),
                "mean_total_cost_usd": statistics.mean(r["total_cost_usd"] for r in group),
                "cluster_bootstrap_ci95_low_usd": boot[50],
                "cluster_bootstrap_ci95_high_usd": boot[1949],
                "mean_latency_ms": statistics.mean(r["latency_ms"] for r in group),
                "slo_violations": sum(r["slo_violation"] for r in group),
                "slo_violation_rate": statistics.mean(r["slo_violation"] for r in group),
                "mean_inspections": statistics.mean(r["inspection_count"] for r in group),
            })
    return output


def topology_deltas(rows: list[dict]) -> list[dict]:
    grouped: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[(row["policy"], row["domain"], row["run_id"], row["topology"])].append(row)
    clusters = sorted({(r["domain"], r["run_id"]) for r in rows})
    result = []
    for policy in PAIRED_POLICIES:
        for topology in TOPOLOGIES[1:]:
            cost_delta, latency_delta = [], []
            for domain, run_id in clusters:
                test = grouped[(policy, domain, run_id, topology)]
                reference = grouped[(policy, domain, run_id, "full_mesh")]
                cost_delta.append(statistics.mean(x["total_cost_usd"] for x in test)
                                  - statistics.mean(x["total_cost_usd"] for x in reference))
                latency_delta.append(statistics.mean(x["latency_ms"] for x in test)
                                     - statistics.mean(x["latency_ms"] for x in reference))
            seed = 888 + sum(map(ord, policy + topology))
            rng = random.Random(seed)
            boot = [statistics.mean(cost_delta[rng.randrange(len(cost_delta))]
                                    for _ in range(len(cost_delta)))
                    for _ in range(N_BOOTSTRAP)]
            boot.sort()
            result.append({
                "policy": policy,
                "comparison_topology": topology,
                "reference_topology": "full_mesh",
                "workflow_clusters": len(clusters),
                "state_seeds_per_cluster": 2,
                "mean_cost_delta_usd": statistics.mean(cost_delta),
                "paired_bootstrap_ci95_low_usd": boot[50],
                "paired_bootstrap_ci95_high_usd": boot[1949],
                "mean_latency_delta_ms": statistics.mean(latency_delta),
                "bootstrap_replicates": N_BOOTSTRAP,
            })
    return result


def policy_deltas_vs_noinspection(rows: list[dict]) -> list[dict]:
    grouped: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[(row["policy"], row["domain"], row["run_id"], row["topology"])].append(row)
    clusters = sorted({(r["domain"], r["run_id"]) for r in rows})
    output = []
    for policy in ("adaptive_voi", "exact_adaptive"):
        for topology in TOPOLOGIES:
            differences = []
            for domain, run_id in clusters:
                method = grouped[(policy, domain, run_id, topology)]
                baseline = grouped[("no_inspection", domain, run_id, topology)]
                differences.append(
                    statistics.mean(r["total_cost_usd"] for r in method)
                    - statistics.mean(r["total_cost_usd"] for r in baseline)
                )
            rng = random.Random(411 + sum(map(ord, policy + topology)))
            boot = [statistics.mean(differences[rng.randrange(len(differences))]
                                    for _ in range(len(differences)))
                    for _ in range(N_BOOTSTRAP)]
            boot.sort()
            output.append({
                "policy": policy,
                "topology": topology,
                "baseline": "no_inspection",
                "workflow_clusters": len(clusters),
                "state_seeds_per_cluster": 2,
                "mean_cost_delta_usd": statistics.mean(differences),
                "paired_bootstrap_ci95_low_usd": boot[50],
                "paired_bootstrap_ci95_high_usd": boot[1949],
                "bootstrap_replicates": N_BOOTSTRAP,
            })
    return output


def svg_figure(summary: list[dict]) -> str:
    width, height = 1320, 680
    x0, x1 = 345, 1280
    lo, hi = 18.5, 22.0  # mUSD per workflow; include the full inspect-all intervals
    x = lambda value: x0 + (value - lo) / (hi - lo) * (x1 - x0)
    colors = {"full_mesh": "#243458", "hub_and_spoke": "#1889a8", "selective_peering": "#e87916"}
    shapes = {"full_mesh": "circle", "hub_and_spoke": "square", "selective_peering": "diamond"}
    policy_names = {
        "cheapest_feasible": "Lowest-cost feasible\nplacement",
        "no_inspection": "Risk-adjusted placement\nwithout testing",
        "adaptive_voi": "Proposed: value-guided\nlink testing",
        "exact_adaptive": "Adaptive dynamic program\n(finite-model benchmark)",
        "random_exact_matched": "Random link testing\n(matched test count)",
        "inspect_all": "Measure every link",
    }
    topology_names = {"full_mesh": "Full mesh", "hub_and_spoke": "Hub-and-spoke",
                      "selective_peering": "Selective peering"}
    text = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
            '<title id="title">Mean realized total cost for six placement and inspection policies across three topologies</title>',
            '<desc id="desc">Each policy row has one mean-cost point and workflow-cluster bootstrap 95 percent interval for full mesh, hub-and-spoke, and selective peering. The axis is shown in thousandths of a U.S. dollar per workflow.</desc>',
            '<rect width="100%" height="100%" fill="#fff"/>',
            '<text x="345" y="38" font-family="Arial,sans-serif" font-size="24" font-weight="700" fill="#243458">Mean cost across all six policies and three topologies</text>',
            '<text x="345" y="66" font-family="Arial,sans-serif" font-size="17" fill="#52627a">Thousandths of a U.S. dollar per workflow · points are means · whiskers are 95% workflow-cluster bootstrap intervals · focused axis</text>']
    ticks = (18.5, 19.0, 19.5, 20.0, 20.5, 21.0, 21.5, 22.0)
    y_top, y_bottom = 88, 575
    for tick in ticks:
        xx = x(tick)
        text.append(f'<line x1="{xx:.1f}" y1="{y_top}" x2="{xx:.1f}" y2="{y_bottom}" stroke="#d9e0e8" stroke-width="1.2"/>')
        text.append(f'<text x="{xx:.1f}" y="603" text-anchor="middle" font-family="Arial,sans-serif" font-size="16" fill="#45536a">{tick:.1f}</text>')
    table = {(row["policy"], row["topology"]): row for row in summary}
    offsets = {"full_mesh": -18, "hub_and_spoke": 0, "selective_peering": 18}
    for i, policy in enumerate(POLICIES):
        center = 125 + i * 77
        if policy == "adaptive_voi":
            text.append(f'<rect x="8" y="{center-34}" width="1292" height="68" rx="5" fill="#fff5e8" stroke="#ef7900" stroke-width="2.5"/>')
        if i:
            sep_y = center - 39
            text.append(f'<line x1="12" y1="{sep_y}" x2="1300" y2="{sep_y}" stroke="#e7ebef" stroke-width="1"/>')
        if policy == "adaptive_voi":
            text.append(f'<text x="20" y="{center-4}" font-family="Arial,sans-serif" font-size="13" font-weight="700" letter-spacing="1" fill="#cc6500">PROPOSED METHOD</text>')
            text.append(f'<text x="20" y="{center+18}" font-family="Arial,sans-serif" font-size="16" font-weight="700" fill="#243458">Value-guided link testing</text>')
        else:
            label_lines = policy_names[policy].split("\n")
            start_y = center - (8 if len(label_lines) == 2 else 0)
            for line_index, label in enumerate(label_lines):
                text.append(f'<text x="12" y="{start_y + line_index*18}" font-family="Arial,sans-serif" font-size="14" font-weight="700" fill="#243458">{label}</text>')
        for topology in TOPOLOGIES:
            row = table[(policy, topology)]
            mean = row["mean_total_cost_usd"] * 1000
            low = row["cluster_bootstrap_ci95_low_usd"] * 1000
            high = row["cluster_bootstrap_ci95_high_usd"] * 1000
            yy = center + offsets[topology]
            color = colors[topology]
            text.append(f'<line x1="{x(low):.1f}" y1="{yy}" x2="{x(high):.1f}" y2="{yy}" stroke="{color}" stroke-width="4" stroke-linecap="round"/>')
            text.append(f'<line x1="{x(low):.1f}" y1="{yy-6}" x2="{x(low):.1f}" y2="{yy+6}" stroke="{color}" stroke-width="1.7"/>')
            text.append(f'<line x1="{x(high):.1f}" y1="{yy-6}" x2="{x(high):.1f}" y2="{yy+6}" stroke="{color}" stroke-width="1.7"/>')
            xx = x(mean)
            if shapes[topology] == "circle":
                text.append(f'<circle cx="{xx:.1f}" cy="{yy}" r="7" fill="{color}" stroke="#fff" stroke-width="1.5"/>')
            elif shapes[topology] == "square":
                text.append(f'<rect x="{xx-6:.1f}" y="{yy-6}" width="12" height="12" fill="{color}" stroke="#fff" stroke-width="1.5"/>')
            else:
                text.append(f'<path d="M {xx:.1f} {yy-8} L {xx+8:.1f} {yy} L {xx:.1f} {yy+8} L {xx-8:.1f} {yy} Z" fill="{color}" stroke="#fff" stroke-width="1.5"/>')
    text.append('<text x="812" y="633" text-anchor="middle" font-family="Arial,sans-serif" font-size="17" fill="#243458">Lower realized cost  ←  Mean total cost (thousandths of a dollar per workflow)  →  Higher cost</text>')
    legend = [('full_mesh', 285), ('hub_and_spoke', 565), ('selective_peering', 870)]
    for topology, lx in legend:
        color, shape = colors[topology], shapes[topology]
        if shape == "circle":
            text.append(f'<circle cx="{lx}" cy="662" r="7" fill="{color}"/>')
        elif shape == "square":
            text.append(f'<rect x="{lx-6}" y="656" width="12" height="12" fill="{color}"/>')
        else:
            text.append(f'<path d="M {lx} 654 L {lx+8} 662 L {lx} 670 L {lx-8} 662 Z" fill="{color}"/>')
        text.append(f'<text x="{lx+14}" y="667" font-family="Arial,sans-serif" font-size="16" fill="#52627a">{topology_names[topology]}</text>')
    text.append('<line x1="1100" y1="662" x2="1140" y2="662" stroke="#52627a" stroke-width="4"/><text x="1150" y="667" font-family="Arial,sans-serif" font-size="16" fill="#52627a">95% confidence interval</text>')
    text.append('</svg>')
    return "\n".join(text)


def main() -> None:
    rows = read_rows()
    summary = topology_summary(rows)
    deltas = topology_deltas(rows)
    policy_deltas = policy_deltas_vs_noinspection(rows)
    write_csv(POSTER_OUTPUT / "poster_topology_summary.csv", summary)
    write_csv(POSTER_OUTPUT / "poster_topology_deltas.csv", deltas)
    write_csv(POSTER_OUTPUT / "poster_policy_deltas.csv", policy_deltas)
    (POSTER_OUTPUT / "poster_policy_topology_cost.svg").write_text(svg_figure(summary), encoding="utf-8")
    (POSTER_OUTPUT / "metadata.json").write_text(json.dumps({
        "input_runs": [str(path.relative_to(ROOT)) for path in RUNS],
        "state_seeds": [6111, 6112],
        "workflow_clusters": 403,
        "bootstrap_samples": N_BOOTSTRAP,
        "bootstrap_seed_base": 20261129,
        "generated_files": ["poster_topology_summary.csv", "poster_topology_deltas.csv",
                            "poster_policy_deltas.csv", "poster_policy_topology_cost.svg"],
    }, indent=2) + "\n", encoding="utf-8")
    print(f"summarized {len(rows)} workflow-state-policy-topology outcomes")
    print(f"wrote {len(summary)} summary rows, {len(deltas)} topology deltas, {len(policy_deltas)} paired method deltas, and results/poster/poster_policy_topology_cost.svg")


if __name__ == "__main__":
    main()
