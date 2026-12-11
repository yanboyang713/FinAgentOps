"""Static-state arithmetic for amortizing the audited perfect-information bound."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import statistics
from pathlib import Path


def analyze(instances_path: Path, fee_usd: float, horizons: list[int],
            bootstrap_samples: int, bootstrap_seed: int) -> list[dict[str, float | int]]:
    with instances_path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("instance audit has no rows")
    if any(int(row["strict_feasibility_pi_is_cost_optimal_under_chance_limit"]) != 1
           for row in rows):
        raise ValueError("refusing amortization: some instances lack the EVPI certificate")
    by_cluster: dict[tuple[str, str], list[float]] = {}
    for row in rows:
        value = float(row["risk_neutral_cost_saving_vs_full_state_pi_usd"])
        if not math.isfinite(value) or value < -1e-12:
            raise ValueError("certified EVPI must be finite and nonnegative")
        by_cluster.setdefault((row["pattern"], row["workflow_id"]), []).append(max(0.0, value))
    clusters = sorted(by_cluster)
    cluster_evpi = [statistics.fmean(by_cluster[key]) for key in clusters]
    rng = random.Random(bootstrap_seed)
    output = []
    for horizon in horizons:
        if horizon < 1:
            raise ValueError("horizons must be positive integers")
        draws = []
        for _ in range(bootstrap_samples):
            sample = [rng.choice(cluster_evpi) for _ in cluster_evpi]
            draws.append(horizon * statistics.fmean(sample) - fee_usd)
        draws.sort()
        output.append({
            "horizon_executions": horizon,
            "workflow_clusters": len(clusters),
            "mean_single_execution_evpi_upper_bound_usd": statistics.fmean(cluster_evpi),
            "mean_gross_static_evpi_upper_bound_usd": horizon * statistics.fmean(cluster_evpi),
            "one_time_inspection_fee_usd": fee_usd,
            "mean_net_static_evpi_upper_bound_usd": horizon * statistics.fmean(cluster_evpi) - fee_usd,
            "net_ci95_low_usd": draws[int(.025 * len(draws))],
            "net_ci95_high_usd": draws[min(len(draws) - 1, int(.975 * len(draws)))],
            "bootstrap_samples": bootstrap_samples,
            "bootstrap_seed": bootstrap_seed,
        })
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instances", type=Path, required=True)
    parser.add_argument("--fee-usd", type=float, default=0.0005)
    parser.add_argument("--horizons", nargs="+", type=int, default=[1, 10, 25, 50, 100, 500, 1000])
    parser.add_argument("--bootstrap-samples", type=int, default=2000)
    parser.add_argument("--bootstrap-seed", type=int, default=7331)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.fee_usd) or args.fee_usd < 0 or args.bootstrap_samples < 1:
        parser.error("fee must be nonnegative/finite and bootstrap count positive")
    rows = analyze(args.instances, args.fee_usd, args.horizons,
                   args.bootstrap_samples, args.bootstrap_seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    source = Path(__file__).resolve()
    audit_metadata = args.instances.parent / "metadata.json"
    manifest = {
        "instances": str(args.instances),
        "instances_sha256": hashlib.sha256(args.instances.read_bytes()).hexdigest(),
        "audit_metadata_sha256": hashlib.sha256(audit_metadata.read_bytes()).hexdigest(),
        "script_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "fee_usd": args.fee_usd,
        "horizons": args.horizons,
        "bootstrap_samples": args.bootstrap_samples,
        "bootstrap_seed": args.bootstrap_seed,
        "output": str(args.output),
        "interpretation": (
            "exact H-times-EVPI arithmetic conditional on fixed latent state, repeated identical "
            "workflow/action costs, no feedback, switching, provisioning, discounting or expiry; "
            "perfect-information upper bound, not achievable value of any named noisy inspection"
        ),
    }
    args.output.with_suffix(".metadata.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output} ({len(rows)} horizons)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
