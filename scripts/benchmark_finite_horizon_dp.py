"""Bounded CPU profile of the exact finite-horizon belief-tree solver."""

from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import platform
import subprocess
import sys
import time
from queue import Empty
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _worker(horizon: int, queue: mp.Queue, started: mp.Event) -> None:
    import resource
    from finagentops.simulation.finite_horizon_information import Sensor, solve_finite_horizon

    transition = ((0.95, 0.05), (0.05, 0.95))
    costs = ((0.0, 10.0), (6.0, 0.0))
    switching = ((0.0, 1.0), (1.0, 0.0))
    sensor = Sensor("binary_80pct", 0.5, ((0.8, 0.2), (0.2, 0.8)))
    started.set()
    started_at = time.perf_counter()
    result = solve_finite_horizon(
        (0.5, 0.5), transition, costs, (sensor,), horizon, switching
    )
    elapsed = time.perf_counter() - started_at
    queue.put({
        "status": "completed",
        "value": result.value,
        "first_inspection": result.inspect,
        "expected_inspections": result.expected_inspections,
        "solver_seconds": elapsed,
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    })


def _peak_rss_kib(pid: int) -> int | None:
    """Read Linux VmHWM before terminating a timed-out child, when available."""
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmHWM:"):
                return int(line.split()[1])
    except (FileNotFoundError, PermissionError, ProcessLookupError):
        return None
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-horizon", type=int, default=20)
    parser.add_argument("--timeout-seconds", type=float, default=3.0)
    parser.add_argument(
        "--output", type=Path,
        default=Path("results/information_dp_development_20261211/scalability.json"),
    )
    args = parser.parse_args()
    if args.max_horizon < 1 or args.timeout_seconds <= 0:
        parser.error("max horizon and timeout must be positive")

    context = mp.get_context("spawn")
    measurements = []
    for horizon in range(1, args.max_horizon + 1):
        queue = context.Queue()
        started = context.Event()
        process = context.Process(target=_worker, args=(horizon, queue, started))
        process.start()
        if not started.wait(30):
            process.terminate()
            process.join()
            measurements.append({"horizon": horizon, "status": "startup_timeout"})
            queue.close()
            queue.join_thread()
            print(json.dumps(measurements[-1], sort_keys=True), flush=True)
            continue
        process.join(args.timeout_seconds)
        if process.is_alive():
            peak_rss = _peak_rss_kib(process.pid)
            process.terminate()
            process.join()
            measurement = {"horizon": horizon, "status": "timeout"}
            if peak_rss is not None:
                measurement["observed_peak_rss_kib_before_termination"] = peak_rss
        else:
            try:
                measurement = {"horizon": horizon, **queue.get(timeout=1.0)}
            except Empty:
                measurement = {
                    "horizon": horizon,
                    "status": "worker_failed",
                    "exit_code": process.exitcode,
                }
        measurements.append(measurement)
        queue.close()
        queue.join_thread()
        print(json.dumps(measurement, sort_keys=True), flush=True)

    source = ROOT / "src/finagentops/simulation/finite_horizon_information.py"
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    output = {
        "schema_version": 1,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "repository_head": head,
        "worktree_dirty": bool(subprocess.run(
            ["git", "status", "--porcelain"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()),
        "solver_source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "runner_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "cpu_count_visible": os.cpu_count(),
            "process_isolation": "spawn child per horizon; startup excluded from solver timeout",
            "timeout_seconds_each": args.timeout_seconds,
            "peak_rss_unit": "KiB (resource.ru_maxrss on Linux)",
        },
        "model": {
            "states": 2,
            "actions": 2,
            "sensors": 1,
            "sensor_accuracy": 0.8,
            "persistence": 0.95,
            "inspection_fee": 0.5,
            "prior": [0.5, 0.5],
            "operating_costs_action_by_state": [[0.0, 10.0], [6.0, 0.0]],
            "switching_costs": [[0.0, 1.0], [1.0, 0.0]],
            "evidence_type": "synthetic arbitrary cost units",
        },
        "measurements": measurements,
        "interpretation": (
            "Implementation-specific runtime and memory diagnostic for one synthetic model. "
            "Timeouts are censored and are not estimates of completion time."
        ),
    }
    out_path = args.output if args.output.is_absolute() else ROOT / args.output
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
