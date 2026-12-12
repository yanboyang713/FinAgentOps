#!/usr/bin/env python3
"""Cross-check recurrent Pareto and risk-price solvers on seeded tiny models."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
import resource
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from finagentops.simulation.pandora_frontier import (  # noqa: E402
    InspectionSensor,
    solve_recurrent_pandora_frontier,
)
from finagentops.simulation.pandora_price_search import (  # noqa: E402
    solve_risk_constrained_pandora,
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_case(seed: int):
    rng = random.Random(seed)
    p0 = rng.random()
    prior = (p0, 1.0 - p0)
    t0, t1 = rng.random(), rng.random()
    transition = ((t0, 1.0 - t0), (t1, 1.0 - t1))
    costs = tuple(tuple(rng.random() * 4 for _ in range(2)) for _ in range(2))
    risks = tuple(tuple(rng.random() for _ in range(2)) for _ in range(2))
    sensors = []
    for index in range(2):
        l0, l1 = rng.random(), rng.random()
        sensors.append(InspectionSensor(
            f"sensor-{index}", rng.random() * 0.3,
            ((l0, l1), (1.0 - l0, 1.0 - l1)),
        ))
    return prior, transition, costs, risks, tuple(sensors), rng.random()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path,
                        default=ROOT / "configs/pandora_frontier/recurrent_frontier_crosscheck_20261212.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    output_path = args.output if args.output.is_absolute() else ROOT / args.output
    config = json.loads(config_path.read_text())
    start = time.perf_counter()
    cpu_start = resource.getrusage(resource.RUSAGE_SELF).ru_utime
    cases = []
    for seed in config["random_seeds"]:
        prior, transition, costs, risks, sensors, epsilon = make_case(int(seed))
        common = (prior, transition, ("a", "b"), costs, risks, sensors, 2, epsilon)
        frontier = solve_recurrent_pandora_frontier(
            prior, transition, ("a", "b"), costs, risks, sensors, 2, epsilon,
        )
        priced = solve_risk_constrained_pandora(
            *common,
            max_price_iterations=int(config["risk_price_iterations"]),
            absolute_duality_gap=float(config["absolute_duality_gap"]),
            relative_duality_gap=float(config["relative_duality_gap"]),
        )
        if (frontier.randomized_expected_cost is None) != (not priced.feasible):
            raise AssertionError(f"feasibility mismatch at seed {seed}")
        record = {
            "seed": seed,
            "prior": prior,
            "transition": transition,
            "costs": costs,
            "risks": risks,
            "sensors": [
                {"name": s.name, "cost": s.cost, "likelihood": s.likelihood}
                for s in sensors
            ],
            "chance_limit": epsilon,
            "frontier_size": len(frontier.frontier),
            "frontier_expanded_states": frontier.expanded_states,
            "price_search_feasible": priced.feasible,
        }
        if priced.feasible:
            cost_delta = priced.expected_cost - frontier.randomized_expected_cost
            risk_delta = priced.violation_probability - frontier.randomized_violation_probability
            if abs(cost_delta) > (priced.duality_gap or 0.0) + float(config["tolerances"]["cost_abs"]):
                raise AssertionError(f"cost disagreement at seed {seed}: {cost_delta}")
            if abs(risk_delta) > float(config["tolerances"]["risk_abs"]):
                raise AssertionError(f"risk disagreement at seed {seed}: {risk_delta}")
            record.update({
                "frontier_cost": frontier.randomized_expected_cost,
                "frontier_risk": frontier.randomized_violation_probability,
                "price_search_cost": priced.expected_cost,
                "price_search_risk": priced.violation_probability,
                "price_search_duality_gap": priced.duality_gap,
                "cost_delta": cost_delta,
                "risk_delta": risk_delta,
            })
        cases.append(record)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps({
        "run_id": config["run_id"],
        "status": "passed",
        "evaluation_status": "tiny synthetic solver cross-check; not workload performance",
        "config_path": str(config_path.relative_to(ROOT)),
        "config_sha256": digest(config_path),
        "frontier_sha256": digest(ROOT / "src/finagentops/simulation/pandora_frontier.py"),
        "price_search_sha256": digest(ROOT / "src/finagentops/simulation/pandora_price_search.py"),
        "runner_sha256": digest(Path(__file__).resolve()),
        "repository_revision": __import__("subprocess").run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip(),
        "python": sys.version,
        "platform": platform.platform(),
        "cpu_only": True,
        "gpu_or_paid_resources": False,
        "wall_seconds": time.perf_counter() - start,
        "user_cpu_seconds": resource.getrusage(resource.RUSAGE_SELF).ru_utime - cpu_start,
        "case_count": len(cases),
        "cases": cases,
    }, indent=2) + "\n")
    print(f"validated {len(cases)} cases; wrote {output_path}")


if __name__ == "__main__":
    main()
