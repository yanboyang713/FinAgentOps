"""Exact small-instance audit of placement optimization and information value."""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
import platform
import random
from pathlib import Path
import subprocess
import sys
import time

from finagentops.simulation.scalable_experiment import (
    FAILURE_PENALTY_USD, Infrastructure, PlacementSolver, enumerate_worlds_exact, load_sites,
    selected_workflows,
)
from finagentops.simulation.chance_constrained_information import (
    solve_finite_policy_frontier,
)


def _solver(workflow, infra, worlds, weights, risk_weight, alpha, chance_limit,
            failure_penalty_usd):
    return PlacementSolver(workflow, infra, worlds, risk_weight, alpha,
                           chance_limit, world_weights=weights,
                           failure_penalty_usd=failure_penalty_usd)


def audit_instance(workflow, infra, risk_weight=.5, alpha=.9, chance_limit=.1,
                   inspection_cost=.0005, coordinate_rounds=1,
                   failure_penalty_usd=FAILURE_PENALTY_USD,
                   shared_chance_voi=False):
    payloads = tuple(sorted({round(float(edge["payload_bytes"]), 3)
                             for edge in workflow["edges"]}))
    weighted_worlds = enumerate_worlds_exact(infra, payloads)
    worlds = [world for world, _ in weighted_worlds]
    weights = [probability for _, probability in weighted_worlds]
    prior = _solver(workflow, infra, worlds, weights,
                    risk_weight, alpha, chance_limit, failure_penalty_usd)
    exact_map = prior.solve_exact("risk")
    exact_score, exact_mean_cost, exact_miss, _ = prior.evaluate(exact_map)
    approximate = _solver(workflow, infra, worlds, weights,
                          risk_weight, alpha, chance_limit, failure_penalty_usd)
    coordinate_map = approximate.solve("risk", rounds=coordinate_rounds)
    coordinate_score, coordinate_cost, coordinate_miss, _ = approximate.evaluate(coordinate_map)
    mean_map = prior.solve_exact("mean")
    mean_score, mean_cost, mean_miss, _ = prior.evaluate(mean_map)
    score_gap = (coordinate_score - exact_score
                 if coordinate_miss <= chance_limit + 1e-12
                 and exact_miss <= chance_limit + 1e-12 else math.nan)

    identity = {
        "workflow_id": workflow["run_id"], "pattern": workflow["pattern"],
        "site_count": len(infra.sites), "topology": infra.topology,
        "world_count": len(worlds), "mapping_count": len(infra.sites) ** len(workflow["nodes"]),
        "coordinate_rounds": coordinate_rounds,
        "failure_penalty_usd": failure_penalty_usd,
    }
    instance_row = {
        **identity,
        "exact_risk_mapping": ";".join(map(str, exact_map)),
        "coordinate_mapping": ";".join(map(str, coordinate_map)),
        "mapping_agreement": int(coordinate_map == exact_map),
        "exact_risk_score_usd": exact_score,
        "coordinate_risk_score_usd": coordinate_score,
        "coordinate_feasible_score_gap_usd": score_gap,
        "exact_risk_expected_cost_usd": exact_mean_cost,
        "coordinate_expected_cost_usd": coordinate_cost,
        "exact_risk_miss_probability": exact_miss,
        "coordinate_miss_probability": coordinate_miss,
        "exact_mean_mapping": ";".join(map(str, mean_map)),
        "exact_mean_expected_cost_usd": mean_cost,
        "risk_neutral_exact_expected_cost_usd": mean_cost,
        "exact_mean_miss_probability": mean_miss,
    }

    # Exact one-link VOI for every physical link. Conditional world sets and
    # their probabilities come from the full link/site prior, not sampled states.
    candidate_rows = []
    for edge_idx, link in enumerate(infra.links):
        expected_score = 0.0
        expected_cost = 0.0
        switch_probability = 0.0
        for state in range(3):
            indices = [i for i, world in enumerate(worlds)
                       if world.link_states[edge_idx] == state]
            state_probability = math.fsum(weights[i] for i in indices)
            if state_probability <= 0.0:
                continue
            child_worlds = [worlds[i] for i in indices]
            child_weights = [weights[i] / state_probability for i in indices]
            child = _solver(workflow, infra, child_worlds, child_weights,
                            risk_weight, alpha, chance_limit, failure_penalty_usd)
            child_map = child.solve_exact("risk")
            child_score, child_cost, _, _ = child.evaluate(child_map)
            expected_score += state_probability * child_score
            expected_cost += state_probability * child_cost
            if child_map != exact_map:
                switch_probability += state_probability
        gross = exact_score - expected_score
        if abs(gross) < 1e-14:
            gross = 0.0
        gross_expected_cost = exact_mean_cost - expected_cost
        if abs(gross_expected_cost) <= 1e-12 * max(
                abs(exact_mean_cost), abs(expected_cost), 1e-30):
            gross_expected_cost = 0.0
        candidate_rows.append({
            **identity, "edge_index": edge_idx, "link": link.name,
            "prior_state_probabilities": json.dumps(link.probabilities),
            "prior_terminal_score_usd": exact_score,
            "expected_posterior_score_usd": expected_score,
            "gross_risk_score_reduction_usd": gross,
            "inspection_cost_usd": inspection_cost,
            "net_risk_score_reduction_usd": gross - inspection_cost,
            "gross_voi_expected_cost_usd": gross_expected_cost,
            "net_voi_expected_cost_usd": gross_expected_cost - inspection_cost,
            "expected_posterior_cost_usd": expected_cost,
            "placement_switch_probability": switch_probability,
        })

    # Network EVPI: reveal every link, retain uncertainty about site availability.
    grouped: dict[tuple[int, ...], list[int]] = {}
    for i, world in enumerate(worlds):
        grouped.setdefault(world.link_states, []).append(i)
    network_pi_score = 0.0
    for indices in grouped.values():
        probability = math.fsum(weights[i] for i in indices)
        child = _solver(workflow, infra, [worlds[i] for i in indices],
                        [weights[i] / probability for i in indices],
                        risk_weight, alpha, chance_limit, failure_penalty_usd)
        child_map = child.solve_exact("risk")
        network_pi_score += probability * child.evaluate(child_map)[0]
    network_evpi = exact_score - network_pi_score
    if abs(network_evpi) < 1e-14:
        network_evpi = 0.0

    # Full-state pointwise cost lower bound. It is the ex-ante risk-neutral PI
    # optimum only when this statewise-minimum policy satisfies the global
    # chance constraint; this certificate also holds against randomized maps.
    branchwise_full_pi_score = 0.0
    branchwise_full_pi_cost = 0.0
    pointwise_min_cost = 0.0
    pointwise_min_violation = 0.0
    voluntary_failure_cheaper = 0
    forced_failure_probability = 0.0
    world_costs = []
    world_violations = []
    mapping_space = list(itertools.product(range(len(infra.sites)),
                                           repeat=len(workflow["nodes"])))
    for world, probability in weighted_worlds:
        singleton = _solver(workflow, infra, [world], [1.0],
                            risk_weight, alpha, chance_limit, failure_penalty_usd)
        pi_map = singleton.solve_exact("mean")
        score, cost, miss, _ = singleton.evaluate(pi_map)
        branchwise_full_pi_score += probability * score
        branchwise_full_pi_cost += probability * cost

        # Determine whether a deliberately failing placement could lower cost
        # despite the failure penalty. This checks whether the zero-failure
        # recourse policy is also optimal under the ex-ante chance allowance.
        best_safe = math.inf
        best_failed = math.inf
        state_costs = []
        state_violations = []
        for mapping in mapping_space:
            _, scenario_cost, scenario_miss, _ = singleton.evaluate(mapping)
            state_costs.append(scenario_cost)
            state_violations.append(scenario_miss)
            if scenario_miss <= 0.0:
                best_safe = min(best_safe, scenario_cost)
            else:
                best_failed = min(best_failed, scenario_cost)
        if best_safe == math.inf:
            forced_failure_probability += probability
        elif best_failed + 1e-15 < best_safe:
            voluntary_failure_cheaper += 1
        pointwise_index = min(range(len(mapping_space)),
                              key=lambda i: (state_costs[i], state_violations[i], i))
        pointwise_min_cost += probability * state_costs[pointwise_index]
        pointwise_min_violation += probability * state_violations[pointwise_index]
        world_costs.append(state_costs)
        world_violations.append(state_violations)

    pi_certificate = (
        (mean_miss <= chance_limit if chance_limit == 0.0
         else mean_miss <= chance_limit + 1e-12 * max(chance_limit, 1e-30))
        and (pointwise_min_violation <= chance_limit if chance_limit == 0.0
             else pointwise_min_violation <= chance_limit + 1e-12 * max(chance_limit, 1e-30))
    )

    instance_row.update({
        "network_posterior_reoptimized_score_usd": network_pi_score,
        "network_posterior_score_reduction_usd": network_evpi,
        "full_state_posterior_reoptimized_score_usd": branchwise_full_pi_score,
        "full_state_posterior_score_reduction_usd": exact_score - branchwise_full_pi_score,
        "full_state_branchwise_recourse_expected_cost_usd": branchwise_full_pi_cost,
        "full_state_pointwise_min_cost_usd": pointwise_min_cost,
        "full_state_pointwise_min_violation_probability": pointwise_min_violation,
        "full_state_pi_expected_cost_usd": pointwise_min_cost,
        "risk_neutral_cost_saving_vs_full_state_pi_usd": (
            mean_cost - pointwise_min_cost if pi_certificate else math.nan),
        "risk_mapping_cost_saving_vs_full_state_pi_usd": (
            exact_mean_cost - pointwise_min_cost if pi_certificate else math.nan),
        "full_state_pi_violation_probability": pointwise_min_violation,
        "no_information_mean_policy_feasible": int(
            (mean_miss <= chance_limit if chance_limit == 0.0
             else mean_miss <= chance_limit + 1e-12 * max(chance_limit, 1e-30))),
        "forced_failure_probability_under_full_pi": forced_failure_probability,
        "states_where_failing_map_is_cheaper": voluntary_failure_cheaper,
        "full_state_cost_certificate": int(pi_certificate),
        "strict_feasibility_pi_is_cost_optimal_under_chance_limit": int(pi_certificate),
    })
    if shared_chance_voi:
        # Exact deterministic signal policies under one ex-ante chance budget.
        # These are noiseless partitions of the already enumerated latent worlds.
        prior_policy = solve_finite_policy_frontier(
            weights, ["prior"] * len(worlds), mapping_space,
            world_costs, world_violations, chance_limit,
        )
        if not math.isclose(prior_policy.expected_cost, mean_cost,
                            rel_tol=1e-11, abs_tol=1e-13):
            raise ArithmeticError("shared-chance no-information oracle disagrees with exact mean placement")
        for edge_idx, row in enumerate(candidate_rows):
            signal = [world.link_states[edge_idx] for world in worlds]
            policy = solve_finite_policy_frontier(
                weights, signal, mapping_space, world_costs,
                world_violations, chance_limit,
            )
            gross = prior_policy.expected_cost - policy.expected_cost
            if abs(gross) <= 1e-12 * max(abs(mean_cost), abs(policy.expected_cost), 1e-30):
                gross = 0.0
            if gross < 0:
                raise ArithmeticError("information policy costs more than the feasible no-information policy")
            action_by_signal = dict(policy.actions_by_signal)
            switches = math.fsum(
                weight for world, weight in zip(worlds, weights)
                if action_by_signal[world.link_states[edge_idx]] != mean_map
            )
            row.update({
                "shared_chance_policy_expected_cost_usd": policy.expected_cost,
                "shared_chance_policy_violation_probability": policy.violation_probability,
                "shared_chance_gross_voi_expected_cost_usd": gross,
                "shared_chance_net_voi_expected_cost_usd": gross - inspection_cost,
                "shared_chance_placement_switch_probability": switches,
            })

        network_signal = [world.link_states for world in worlds]
        network_policy = solve_finite_policy_frontier(
            weights, network_signal, mapping_space,
            world_costs, world_violations, chance_limit,
        )
        network_gross = prior_policy.expected_cost - network_policy.expected_cost
        if abs(network_gross) <= 1e-12 * max(
                abs(mean_cost), abs(network_policy.expected_cost), 1e-30):
            network_gross = 0.0
        if network_gross < 0:
            raise ArithmeticError("network revelation costs more than the feasible no-information policy")
        instance_row.update({
            "shared_chance_network_policy_expected_cost_usd": network_policy.expected_cost,
            "shared_chance_network_policy_violation_probability": network_policy.violation_probability,
            "shared_chance_network_gross_voi_expected_cost_usd": network_gross,
        })
    return instance_row, candidate_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-file", type=Path, default=Path("results/open_agent_traces/workflows.jsonl"))
    parser.add_argument("--site-catalog", type=Path, default=Path("configs/site_catalog.csv"))
    parser.add_argument("--output-dir", type=Path, default=Path("results/correctness_evpi_audit"))
    parser.add_argument("--workflows-per-pattern", type=int, default=1)
    parser.add_argument("--workflow-offset", type=int, default=0)
    parser.add_argument("--topologies", default="full_mesh,hub_and_spoke,selective_peering")
    parser.add_argument("--inspection-cost", type=float, default=.0005)
    parser.add_argument("--failure-penalty-usd", type=float, default=FAILURE_PENALTY_USD,
                        help="per-workflow violation penalty (default preserves historical model)")
    parser.add_argument("--shared-chance-voi", action="store_true",
                        help="exactly optimize noiseless link-signal policies under one shared chance budget")
    parser.add_argument("--risk-weight", type=float, default=.5)
    parser.add_argument("--alpha", type=float, default=.9)
    parser.add_argument("--chance-limit", type=float, default=.1)
    parser.add_argument("--coordinate-rounds", type=int, default=1)
    parser.add_argument("--bootstrap-samples", type=int, default=2000)
    parser.add_argument("--bootstrap-seed", type=int, default=7331)
    args = parser.parse_args()
    with args.data_file.open(encoding="utf-8") as stream:
        workflows = [json.loads(line) for line in stream if line.strip()]
    workflows = selected_workflows(workflows, args.workflows_per_pattern, args.workflow_offset)
    infra_count = 3  # exact state and placement enumeration is intentionally small
    site_profiles = load_sites(args.site_catalog, infra_count)
    instance_rows, candidate_rows = [], []
    started = time.perf_counter()
    for topology in args.topologies.split(","):
        infra = Infrastructure(site_profiles, topology)
        for workflow in workflows:
            instance, candidates = audit_instance(
                workflow, infra, args.risk_weight, args.alpha,
                args.chance_limit, args.inspection_cost, args.coordinate_rounds,
                args.failure_penalty_usd, args.shared_chance_voi)
            instance_rows.append(instance)
            candidate_rows.extend(candidates)
            print(f"audited {workflow['pattern']} {workflow['run_id']} {topology}: "
                  f"{instance['world_count']} worlds, {instance['mapping_count']} placements")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for filename, rows in (("instances.csv", instance_rows),
                           ("candidate_voi.csv", candidate_rows)):
        with (args.output_dir / filename).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    metrics = (
        "coordinate_feasible_score_gap_usd",
        "network_posterior_score_reduction_usd",
        "full_state_posterior_score_reduction_usd",
        "risk_neutral_cost_saving_vs_full_state_pi_usd",
        "risk_mapping_cost_saving_vs_full_state_pi_usd",
        "full_state_pi_violation_probability",
    )
    if args.shared_chance_voi:
        metrics = (*metrics, "shared_chance_network_gross_voi_expected_cost_usd")
    cluster_ids = sorted({(row["pattern"], row["workflow_id"]) for row in instance_rows})
    cluster_metrics = {
        metric: {
            cluster: math.fsum(float(row[metric]) for row in instance_rows
                               if (row["pattern"], row["workflow_id"]) == cluster)
            / sum((row["pattern"], row["workflow_id"]) == cluster for row in instance_rows)
            for cluster in cluster_ids
        }
        for metric in metrics
    }
    rng = random.Random(args.bootstrap_seed)
    summary_rows = []
    for metric, values in cluster_metrics.items():
        valid_clusters = [cluster for cluster in cluster_ids
                          if math.isfinite(values[cluster])]
        draws = []
        for _ in range(args.bootstrap_samples if valid_clusters else 0):
            sample = [rng.choice(valid_clusters) for _ in valid_clusters]
            draws.append(math.fsum(values[cluster] for cluster in sample) / len(sample))
        draws.sort()
        summary_rows.append({
            "metric": metric,
            "mean": (math.fsum(values[cluster] for cluster in valid_clusters)
                     / len(valid_clusters) if valid_clusters else math.nan),
            "ci95_low": draws[int(.025 * len(draws))] if draws else math.nan,
            "ci95_high": draws[min(len(draws) - 1, int(.975 * len(draws)))] if draws else math.nan,
            "workflow_clusters": len(valid_clusters),
            "bootstrap_samples": args.bootstrap_samples,
            "bootstrap_seed": args.bootstrap_seed,
        })
    with (args.output_dir / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary_rows[0]))
        writer.writeheader()
        writer.writerows(summary_rows)
    (args.output_dir / "README.md").write_text(
        "# Exact three-site correctness and information audit\n\n"
        "This audit enumerates all independent link/site states and all 3-site placements "
        "for the listed workflows. Candidate rows report posterior risk-score reduction "
        "and expected-operating-cost reduction. Score reductions reapply the chance "
        "constraint within each posterior and are not ex-ante EVPI; they may be negative. "
        "The exact full-state expected-cost oracle is a valid ex-ante chance-constrained "
        "benchmark only for rows with full_state_cost_certificate=1: the pointwise "
        "unconstrained minimum-cost recourse policy is feasible, and the no-information "
        "policy is feasible. Rows without that certificate have no reported EVPI. The "
        "optional --shared-chance-voi mode exactly evaluates noiseless signal-contingent "
        "placement policies under one ex-ante chance budget. Values are exact for this "
        "finite synthetic model, not provider data.\n",
        encoding="utf-8")
    try:
        revision = subprocess.run(["git", "rev-parse", "HEAD"], check=True,
                                  capture_output=True, text=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], check=True,
                                    capture_output=True, text=True).stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        revision = None
        dirty = None
    source_files = {
        "audit_scalable_model.py": Path(__file__).resolve(),
        "scalable_experiment.py": Path(__file__).resolve().parents[1] / "simulation" / "scalable_experiment.py",
        "chance_constrained_information.py": Path(__file__).resolve().parents[1] / "simulation" / "chance_constrained_information.py",
    }
    (args.output_dir / "metadata.json").write_text(json.dumps({
        "command": ["python3", *sys.argv],
        "source_revision": revision,
        "working_tree_dirty": dirty,
        "source_sha256": {
            name: hashlib.sha256(path.read_bytes()).hexdigest()
            for name, path in source_files.items()
        },
        "input_paths": {
            "workflow_data": str(args.data_file),
            "site_catalog": str(args.site_catalog),
        },
        "input_sha256": {
            "workflow_data": hashlib.sha256(args.data_file.read_bytes()).hexdigest(),
            "site_catalog": hashlib.sha256(args.site_catalog.read_bytes()).hexdigest(),
        },
        "python_version": platform.python_version(),
        "runtime_seconds": round(time.perf_counter() - started, 3),
        "site_count": infra_count,
        "topologies": args.topologies.split(","),
        "workflows_per_pattern": args.workflows_per_pattern,
        "workflow_offset": args.workflow_offset,
        "risk_weight": args.risk_weight,
        "alpha": args.alpha,
        "chance_limit": args.chance_limit,
        "inspection_cost_usd": args.inspection_cost,
        "failure_penalty_usd": args.failure_penalty_usd,
        "shared_chance_voi": args.shared_chance_voi,
        "coordinate_rounds": args.coordinate_rounds,
        "bootstrap_samples": args.bootstrap_samples,
        "bootstrap_seed": args.bootstrap_seed,
        "world_enumeration": "exact independent categorical link and site availability prior",
        "placement_enumeration": "exact all mappings; coordinate search compared at configured rounds",
        "risk_information_semantics": (
            "posterior score reductions reapply chance constraints branchwise and are not "
            "ex-ante policy-level EVPI; full-state expected-cost savings are certified "
            "only when the pointwise unconstrained cost-minimum policy is ex-ante feasible; "
            "optional exact link-signal policies share one ex-ante chance budget"
        ),
        "full_state_cost_certificate": "no-information action and pointwise minimum-cost state recourse both satisfy the shared ex-ante chance limit",
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
