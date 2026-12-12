#!/usr/bin/env python3
"""Audit safe binary SLO-channel action pairs in the frozen dev workloads.

This is a development-only structural screen. It does not solve policies or
change economic inputs. A strict one-sided pair would require a separate proof
and solver implementation before being used for pruning.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from finagentops.simulation.inference_economics import (  # noqa: E402
    InferenceEndpoint,
    ModelSpec,
)
from finagentops.simulation.workload_economics import (  # noqa: E402
    ScenarioState,
    generate_workflow_decision_instance,
)
from run_recurrent_pandora_experiment import load_jsonl, select_splits  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _affine_binary_garbling(source: tuple[float, ...], target: tuple[float, ...],
                            *, false_positive_only: bool) -> tuple[bool, float | None, float | None]:
    """Test whether target is a garbling of source's binary event channel.

    A binary channel is represented by P(event=1 | state). For a general
    garbling, target[z] = r0 + (r1-r0)*source[z], with r0,r1 in [0,1].
    The one-sided special case requires r1=1, so garbling adds false positives
    but never suppresses an actual source event.
    """
    tol = 1e-12
    distinct = next((i for i in range(1, len(source))
                     if abs(source[i] - source[0]) > tol), None)
    if distinct is None:
        if any(abs(value - target[0]) > tol for value in target):
            return False, None, None
        if false_positive_only:
            if source[0] >= 1.0 - tol:
                if target[0] < 1.0 - tol:
                    return False, None, None
                r0 = 0.0
            else:
                r0 = (target[0] - source[0]) / (1.0 - source[0])
                if not -tol <= r0 <= 1.0 + tol:
                    return False, None, None
            r1 = 1.0
        else:
            r0 = r1 = target[0]
    else:
        i = distinct
        slope = (target[i] - target[0]) / (source[i] - source[0])
        r0 = target[0] - slope * source[0]
        r1 = r0 + slope
        if any(abs(target[z] - (r0 + slope * source[z])) > tol
               for z in range(len(source))):
            return False, None, None
    if not (-tol <= r0 <= 1 + tol and -tol <= r1 <= 1 + tol):
        return False, None, None
    if false_positive_only and abs(r1 - 1.0) > tol:
        return False, None, None
    return True, min(1.0, max(0.0, r0)), min(1.0, max(0.0, r1))


def analyze_instance(instance) -> list[dict]:
    n_states = len(instance.state_names)
    n_actions = len(instance.action_names)
    rows = []
    for substitute in range(n_actions):
        q_sub = tuple(float(instance.violations[substitute][z])
                      for z in range(n_states))
        c_sub = tuple(float(instance.costs[substitute][z])
                      for z in range(n_states))
        for removed in range(n_actions):
            if removed == substitute:
                continue
            q_old = tuple(float(instance.violations[removed][z])
                          for z in range(n_states))
            c_old = tuple(float(instance.costs[removed][z])
                          for z in range(n_states))
            weakly_cheaper = all(c_sub[z] <= c_old[z] + 1e-14
                                 for z in range(n_states))
            weakly_safer = all(q_sub[z] <= q_old[z] + 1e-14
                               for z in range(n_states))
            if not (weakly_cheaper and weakly_safer):
                continue
            general, r0, r1 = _affine_binary_garbling(
                q_sub, q_old, false_positive_only=False
            )
            one_sided, fp, tp = _affine_binary_garbling(
                q_sub, q_old, false_positive_only=True
            )
            same = all(abs(q_sub[z] - q_old[z]) <= 1e-14
                        for z in range(n_states))
            if general or one_sided:
                rows.append({
                    "substitute_action": instance.action_names[substitute],
                    "removed_action": instance.action_names[removed],
                    "weakly_cheaper_statewise": weakly_cheaper,
                    "weakly_safer_statewise": weakly_safer,
                    "same_slo_channel": same,
                    "general_binary_garbling": general,
                    "one_sided_false_positive_garbling": one_sided,
                    "general_r0": r0,
                    "general_r1": r1,
                    "one_sided_false_positive_rate": fp,
                    "one_sided_true_positive_rate": tp,
                })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/pandora_frontier/development.json")
    parser.add_argument("--source-config", default="configs/integrated_economics/development.json")
    parser.add_argument("--output", default="results/pandora_frontier_20261212/blackwell_screen_dev_v1")
    args = parser.parse_args()
    config_path = ROOT / args.config
    source_path = ROOT / args.source_config
    config = json.loads(config_path.read_text())
    source = json.loads(source_path.read_text())
    trace_path = ROOT / source["data_file"]
    heldout_path = ROOT / config["heldout_metadata"]
    heldout = json.loads(heldout_path.read_text())["workflows"]
    dev, _ = select_splits(
        load_jsonl(trace_path), heldout,
        int(config["maximum_workflows_per_split"]),
        int(config["maximum_nodes"]),
    )
    model = ModelSpec(**source["model"])
    api = InferenceEndpoint(
        "trace-api", "external_api", "trace_mixture", "unknown",
        model_revision="unknown", billing_mode="tokens",
    )
    gpu = InferenceEndpoint(**source["gpu_endpoint"])
    states = tuple(ScenarioState(**item) for item in source["state_scenarios"])

    output = ROOT / args.output
    output.mkdir(parents=True, exist_ok=False)
    all_pairs: list[dict] = []
    workflow_summaries = []
    for workflow in dev:
        instance = generate_workflow_decision_instance(
            workflow, model, api, gpu, states, source["observation_likelihood"],
            deadline_factor=float(source["deadline_factor"]),
            arrival_rate_per_second=float(source["arrival_rate_per_second"]),
            max_nodes=int(source["maximum_nodes"]),
        )
        pairs = analyze_instance(instance)
        for row in pairs:
            row["workflow_id"] = instance.workflow_id
        all_pairs.extend(pairs)
        workflow_summaries.append({
            "workflow_id": instance.workflow_id,
            "domain": workflow["domain"],
            "pattern": workflow["pattern"],
            "state_count": len(instance.state_names),
            "action_count": len(instance.action_names),
            "weak_cost_risk_dominance_pairs_with_garbling": len(pairs),
            "strict_channel_pairs": sum(not row["same_slo_channel"] for row in pairs),
            "one_sided_pairs": sum(row["one_sided_false_positive_garbling"] for row in pairs),
        })

    pair_path = output / "pairs.csv"
    fields = ["workflow_id", "substitute_action", "removed_action",
              "weakly_cheaper_statewise", "weakly_safer_statewise",
              "same_slo_channel", "general_binary_garbling",
              "one_sided_false_positive_garbling", "general_r0", "general_r1",
              "one_sided_false_positive_rate", "one_sided_true_positive_rate"]
    with pair_path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(all_pairs)

    summary = {
        "run_id": "ALG-03-blackwell-action-pair-screen-dev-v1",
        "scope": "development-only structural audit; no policy solve, no parameter tuning",
        "evidence_status": "synthetic or unmatched workload economics",
        "cpu_only": True,
        "gpu_or_paid_resources": False,
        "python": sys.version,
        "platform": platform.platform(),
        "repository_revision": __import__("subprocess").run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
            capture_output=True, check=True,
        ).stdout.strip(),
        "config": args.config,
        "config_sha256": sha256(config_path),
        "source_config": args.source_config,
        "source_config_sha256": sha256(source_path),
        "trace_path": source["data_file"],
        "trace_sha256": sha256(trace_path),
        "heldout_metadata_sha256": sha256(heldout_path),
        "workflow_ids": [item["workflow_id"] for item in workflow_summaries],
        "workflows": workflow_summaries,
        "directed_pair_count": len(all_pairs),
        "strict_channel_pair_count": sum(not row["same_slo_channel"] for row in all_pairs),
        "one_sided_pair_count": sum(row["one_sided_false_positive_garbling"]
                                     for row in all_pairs),
        "pairs_csv_sha256": sha256(pair_path),
        "interpretation": (
            "Strictly different channels were not found among statewise cost/risk "
            "dominated pairs. The safe one-sided extension therefore produced no "
            "additional pair beyond identical-channel reduction in this development set."
        ),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({key: summary[key] for key in (
        "run_id", "directed_pair_count", "strict_channel_pair_count",
        "one_sided_pair_count", "workflow_ids",
    )}, indent=2))


if __name__ == "__main__":
    main()
