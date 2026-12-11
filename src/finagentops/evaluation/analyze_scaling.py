"""Paired, workflow-clustered summaries for site-count scaling runs."""
from __future__ import annotations

import argparse
import csv
import random
import statistics
from collections import defaultdict
from pathlib import Path


def read_rows(paths: list[Path]) -> list[dict]:
    output = []
    for path in paths:
        with path.open(newline="", encoding="utf-8") as stream:
            output.extend(csv.DictReader(stream))
    return output


def summarize(rows: list[dict], bootstrap_samples: int = 2000, seed: int = 7331) -> list[dict]:
    group_keys = ("site_count", "topology", "service_scale", "payload_scale")
    grouped = defaultdict(list)
    for row in rows:
        grouped[tuple(row[k] for k in group_keys)].append(row)
    output = []
    methods = sorted({row["policy"] for row in rows})
    for group, group_rows in sorted(grouped.items()):
        data = {(r["domain"], r["workflow_id"], r["seed"], r["policy"]): r for r in group_rows}
        workflows = sorted({(r["domain"], r["workflow_id"]) for r in group_rows})
        baseline = {(*workflow, r["seed"]): r for r in group_rows if r["policy"] == "no_inspection"
                    for workflow in [(r["domain"], r["workflow_id"])]}
        for method in methods:
            method_rows = [r for r in group_rows if r["policy"] == method]
            paired = defaultdict(list)
            paired_miss = defaultdict(list)
            switches = []
            for row in method_rows:
                key = (row["domain"], row["workflow_id"], row["seed"])
                base = baseline.get(key)
                if base is None:
                    continue
                workflow_key = key[:2]
                paired[workflow_key].append(float(row["total_cost_usd"]) - float(base["total_cost_usd"]))
                paired_miss[workflow_key].append(int(row["realized_slo_violation"]) -
                                                  int(base["realized_slo_violation"]))
                switches.append(row["mapping"] != base["mapping"])
            cluster_deltas = [statistics.fmean(v) for v in paired.values()]
            cluster_misses = [statistics.fmean(v) for v in paired_miss.values()]
            rng = random.Random(seed + sum(map(ord, "|".join(group) + method)))
            boot = sorted(statistics.fmean(cluster_deltas[rng.randrange(len(cluster_deltas))]
                                           for _ in cluster_deltas)
                          for _ in range(bootstrap_samples)) if cluster_deltas else []
            output.append({
                "site_count": int(group[0]), "topology": group[1],
                "service_scale": float(group[2]), "payload_scale": float(group[3]),
                "policy": method, "episodes": len(method_rows), "workflow_clusters": len(cluster_deltas),
                "mean_total_cost_usd": statistics.fmean(float(r["total_cost_usd"]) for r in method_rows),
                "mean_api_cost_usd": statistics.fmean(float(r["realized_api_cost_usd"]) for r in method_rows),
                "mean_compute_cost_usd": statistics.fmean(float(r["realized_compute_cost_usd"]) for r in method_rows),
                "mean_egress_cost_usd": statistics.fmean(float(r["realized_egress_cost_usd"]) for r in method_rows),
                "mean_failure_penalty_usd": statistics.fmean(float(r["realized_failure_penalty_usd"]) for r in method_rows),
                "paired_delta_vs_no_inspection_usd": statistics.fmean(cluster_deltas) if cluster_deltas else 0.0,
                "paired_bootstrap_ci95_low_usd": boot[int(.025 * bootstrap_samples)] if boot else 0.0,
                "paired_bootstrap_ci95_high_usd": boot[min(bootstrap_samples - 1, int(.975 * bootstrap_samples))] if boot else 0.0,
                "paired_delta_vs_three_site_no_inspection_usd": 0.0,
                "paired_three_site_ci95_low_usd": 0.0,
                "paired_three_site_ci95_high_usd": 0.0,
                "mean_inspection_count": statistics.fmean(int(r["inspection_count"]) for r in method_rows),
                "mean_inspection_cost_usd": statistics.fmean(float(r["inspection_cost_usd"]) for r in method_rows),
                "realized_slo_violation_rate": statistics.fmean(int(r["realized_slo_violation"]) for r in method_rows),
                "paired_slo_violation_delta": statistics.fmean(cluster_misses) if cluster_misses else 0.0,
                "placement_switch_rate": statistics.fmean(switches) if switches else 0.0,
                "mean_predicted_slo_violation_rate": statistics.fmean(float(r["predicted_slo_violation_rate"]) for r in method_rows),
                "mean_policy_search_seconds": statistics.fmean(float(r["policy_search_seconds"]) for r in method_rows),
                "mean_net_voi_usd": statistics.fmean(
                    float(r.get("mean_accepted_net_expected_cost_voi_usd",
                                r["mean_accepted_net_voi_usd"])) for r in method_rows),
                "bootstrap_samples": bootstrap_samples,
                "bootstrap_seed": seed,
            })
    # Separate the benefit of adding placement alternatives from the incremental
    # value of observing links: every policy is also paired to the 3-site
    # no-inspection anchor on the identical workflow and random seed.
    lookup = {(int(r["site_count"]), r["topology"], float(r["service_scale"]), float(r["payload_scale"]),
               r["domain"], r["workflow_id"], r["seed"], r["policy"]): r for r in rows}
    for summary in output:
        count = summary["site_count"]
        topo = summary["topology"]
        service = summary["service_scale"]
        payload = summary["payload_scale"]
        policy = summary["policy"]
        paired_three = defaultdict(list)
        for row in grouped[(str(count), topo, str(service), str(payload))]:
            if row["policy"] != policy:
                continue
            anchor = lookup.get((3, topo, service, payload, row["domain"], row["workflow_id"],
                                 row["seed"], "no_inspection"))
            if anchor is not None:
                paired_three[(row["domain"], row["workflow_id"])].append(
                    float(row["total_cost_usd"]) - float(anchor["total_cost_usd"]))
        clusters = [statistics.fmean(v) for v in paired_three.values()]
        rng = random.Random(seed + sum(map(ord, f"three|{count}|{topo}|{policy}")))
        boot3 = sorted(statistics.fmean(clusters[rng.randrange(len(clusters))] for _ in clusters)
                       for _ in range(bootstrap_samples)) if clusters else []
        summary["paired_delta_vs_three_site_no_inspection_usd"] = statistics.fmean(clusters) if clusters else 0.0
        summary["paired_three_site_ci95_low_usd"] = boot3[int(.025 * bootstrap_samples)] if boot3 else 0.0
        summary["paired_three_site_ci95_high_usd"] = boot3[min(bootstrap_samples - 1, int(.975 * bootstrap_samples))] if boot3 else 0.0
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, default=Path("results/site_scaling/summary.csv"))
    parser.add_argument("--bootstrap-samples", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=7331)
    args = parser.parse_args()
    rows = read_rows([d / "episodes.csv" for d in args.directories])
    summary = summarize(rows, args.bootstrap_samples, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(f"wrote {len(summary)} paired scaling summaries to {args.output}")


if __name__ == "__main__":
    main()
