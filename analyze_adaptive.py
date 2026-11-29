"""Aggregate exact/greedy adaptive experiment directories with paired bootstrap CIs."""
from __future__ import annotations

import argparse
import csv
import random
import statistics
from pathlib import Path


def read_rows(paths: list[Path]) -> list[dict]:
    rows = []
    for replicate, path in enumerate(paths):
        with path.open(newline="", encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                row["replicate"] = str(replicate)
                rows.append(row)
    return rows


def summarize(rows: list[dict], samples: int, seed: int) -> list[dict]:
    methods = ("no_inspection", "adaptive_voi", "exact_adaptive", "random_matched",
               "random_exact_matched", "inspect_all")
    output = []
    for topology in sorted({r["topology"] for r in rows}):
        data = {(r["replicate"], r["domain"], r["run_id"], r["policy"]): r
                for r in rows if r["topology"] == topology}
        keys = sorted({k[:3] for k in data if k[3] == "no_inspection"})
        for method in methods:
            values = [data[(*k, method)] for k in keys if (*k, method) in data]
            if not values:
                continue
            costs = [float(r["total_cost_usd"]) for r in values]
            by_workflow: dict[tuple[str, str], list[float]] = {}
            for k in keys:
                if (*k, method) in data:
                    workflow_key = (k[1], k[2])
                    delta = (float(data[(*k, method)]["total_cost_usd"])
                             - float(data[(*k, "no_inspection")]["total_cost_usd"]))
                    by_workflow.setdefault(workflow_key, []).append(delta)
            paired = [statistics.mean(ds) for ds in by_workflow.values()]
            rng = random.Random(seed + sum(map(ord, topology + method)))
            boot = sorted(statistics.mean(paired[rng.randrange(len(paired))]
                                          for _ in paired) for _ in range(samples)) if paired else []
            output.append({
                "topology": topology, "policy": method, "n": len(values),
                "mean_total_cost_usd": statistics.mean(costs),
                "mean_inspections": statistics.mean(float(r["inspection_count"]) for r in values),
                "slo_violation_rate": statistics.mean(float(r["slo_violation"]) for r in values),
                "paired_delta_vs_no_inspection_usd": statistics.mean(paired) if paired else 0.0,
                "paired_bootstrap_ci95_low": boot[int(.025 * samples)] if boot else 0.0,
                "paired_bootstrap_ci95_high": boot[min(samples - 1, int(.975 * samples))] if boot else 0.0,
                "bootstrap_clusters": len(paired),
                "bootstrap_samples": samples,
            })
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", nargs="+", type=Path,
                        help="Experiment output directories, each containing episodes.csv")
    parser.add_argument("--output", type=Path, default=Path("results/adaptive_comparison.csv"))
    parser.add_argument("--bootstrap-samples", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=600)
    args = parser.parse_args()
    rows = read_rows([d / "episodes.csv" for d in args.directories])
    summary = summarize(rows, args.bootstrap_samples, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(f"wrote {len(summary)} topology-policy summaries to {args.output}")


if __name__ == "__main__":
    main()
