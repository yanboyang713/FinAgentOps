"""Bounded CPU comparison of exact belief-tree and alpha-vector solvers."""

from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from queue import Empty

ROOT = Path(__file__).resolve().parents[1]


def _worker(solver: str, horizon: int, output: mp.Queue, ready: mp.Event) -> None:
    import resource
    from finagentops.simulation.finite_horizon_alpha import solve_finite_horizon_alpha
    from finagentops.simulation.finite_horizon_information import (
        Sensor, solve_finite_horizon,
    )

    transition = ((0.95, 0.05), (0.05, 0.95))
    costs = ((0.0, 10.0), (6.0, 0.0))
    switching = ((0.0, 1.0), (1.0, 0.0))
    sensor = Sensor("binary_80pct", 0.5, ((0.8, 0.2), (0.2, 0.8)))
    ready.set()
    started = time.perf_counter()
    if solver == "alpha":
        result = solve_finite_horizon_alpha(
            (0.5, 0.5), transition, costs, (sensor,), horizon, switching
        )
        payload = {
            "value": result.value,
            "candidate_vectors": result.candidate_vectors,
            "retained_vectors": result.retained_vectors,
        }
    else:
        result = solve_finite_horizon(
            (0.5, 0.5), transition, costs, (sensor,), horizon, switching
        )
        payload = {"value": result.value}
    payload.update({
        "status": "completed",
        "solver_seconds": time.perf_counter() - started,
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    })
    output.put(payload)


def run_one(context, solver: str, horizon: int, timeout: float) -> dict:
    queue = context.Queue()
    ready = context.Event()
    process = context.Process(target=_worker, args=(solver, horizon, queue, ready))
    process.start()
    if not ready.wait(30):
        process.terminate()
        process.join()
        result = {"status": "startup_timeout"}
    else:
        process.join(timeout)
        if process.is_alive():
            process.terminate()
            process.join()
            result = {"status": "timeout_censored"}
        else:
            try:
                result = queue.get(timeout=1)
            except Empty:
                result = {"status": "worker_failed", "exit_code": process.exitcode}
    queue.close()
    queue.join_thread()
    return {"solver": solver, "horizon": horizon, **result}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-horizon", type=int, default=12)
    parser.add_argument("--timeout-seconds", type=float, default=5.0)
    parser.add_argument(
        "--output", type=Path,
        default=Path("results/information_dp_development_20261211/alpha_comparison_reproduced.json"),
    )
    args = parser.parse_args()
    if args.max_horizon < 1 or args.timeout_seconds <= 0:
        parser.error("max horizon and timeout must be positive")

    context = mp.get_context("spawn")
    rows = []
    for horizon in range(1, args.max_horizon + 1):
        for solver in ("belief_tree", "alpha"):
            row = run_one(context, solver, horizon, args.timeout_seconds)
            rows.append(row)
            print(json.dumps(row, sort_keys=True), flush=True)
    output = {
        "schema_version": 1,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "repository_head": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip(),
        "worktree_dirty": bool(subprocess.run(
            ["git", "status", "--porcelain"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()),
        "source_sha256": {
            relative: hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
            for relative in (
                "src/finagentops/simulation/finite_horizon_alpha.py",
                "src/finagentops/simulation/finite_horizon_information.py",
                "scripts/benchmark_finite_horizon_alpha.py",
            )
        },
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "timeout_seconds_each": args.timeout_seconds,
            "process_startup_excluded": True,
            "timeout_interpretation": "right-censored solver duration, not completion-time estimate",
        },
        "model": {
            "states": 2,
            "actions": 2,
            "sensors": 1,
            "prior": [0.5, 0.5],
            "transition": [[0.95, 0.05], [0.05, 0.95]],
            "operating_costs": [[0.0, 10.0], [6.0, 0.0]],
            "switching_costs": [[0.0, 1.0], [1.0, 0.0]],
            "sensor_fee": 0.5,
            "sensor_likelihood": [[0.8, 0.2], [0.2, 0.8]],
            "evidence_type": "synthetic arbitrary units; exact algorithm comparison only",
        },
        "measurements": rows,
        "interpretation": (
            "Single fixed synthetic instance. Exactness is checked separately by tests. "
            "Timing is environment-specific and no infrastructure economic claim follows."
        ),
    }
    path = args.output if args.output.is_absolute() else ROOT / args.output
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
