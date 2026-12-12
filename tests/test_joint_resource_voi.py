"""Regression and exhaustive checks for the joint resource VOI prototype."""
from itertools import product
import math
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from finagentops.simulation.joint_resource_voi import (
    ResourceProblem, Sensor, Site, Task, World, binary_factor_sensors,
    correlated_binary_site_prior, enumerate_actions, evaluate_policy,
    expected_sensor_usage, objective_profile_representatives,
    PolicyNode, solve_exact_adaptive, solve_greedy_sequential, solve_nonadaptive_subset,
    summarize_opportunity,
)
from finagentops.simulation.pandora_frontier import InspectionSensor, solve_pandora_frontier


def tiny_problem(*, edges=(), tasks=None, sites=None):
    tasks = tasks or (Task("a", "A", 1.0), Task("b", "B", 1.0))
    sites = sites or (Site("s0", 1, 1.0, 1.0, 0.0),
                      Site("s1", 1, 1.0, 1.0, 0.0))
    return ResourceProblem(
        tasks=tuple(tasks), edges=tuple(edges),
        deadlines=tuple((wf, 10.0) for wf in sorted({t.workflow_id for t in tasks})),
        late_penalties=tuple((wf, 0.0) for wf in sorted({t.workflow_id for t in tasks})),
        sites=tuple(sites), worlds=(World("only", 1.0, tuple(1.0 for _ in sites), 1.0, (0, 0, 0)),),
        base_network_bandwidth=1.0, base_network_latency=0.5,
        transfer_cost_per_unit=0.25,
    )


def exhaustive_policy_tree_value(prior, costs, sensors):
    """Independent unpruned enumeration of deterministic sensor policy trees."""
    n_states = len(prior)

    def recurse(belief, remaining):
        policies = [math.fsum(belief[z] * costs[a][z] for z in range(n_states))
                    for a in range(len(costs))]
        for sensor_index in remaining:
            sensor = sensors[sensor_index]
            outcomes = []
            for likelihood_row in sensor.likelihood:
                joint = tuple(belief[z] * likelihood_row[z] for z in range(n_states))
                prob = math.fsum(joint)
                if prob > 0:
                    outcomes.append((prob, tuple(value / prob for value in joint)))
            branch_values = [recurse(posterior,
                                     tuple(i for i in remaining if i != sensor_index))
                             for _, posterior in outcomes]
            for chosen in product(*branch_values):
                policies.append(sensor.fee + math.fsum(
                    outcomes[i][0] * chosen[i] for i in range(len(outcomes))))
        return policies

    return min(recurse(tuple(prior), tuple(range(len(sensors)))))


def test_finite_capacity_serializes_jobs_and_split_placement_overlaps():
    matrices = enumerate_actions(tiny_problem())
    only_world = 0
    same_site = [i for i, placement in enumerate(matrices.placements)
                 if placement == (0, 0)]
    split = [i for i, placement in enumerate(matrices.placements)
             if placement == (0, 1)]
    assert same_site and split
    assert all(matrices.makespans[i][only_world] == pytest.approx(2.0) for i in same_site)
    assert all(matrices.makespans[i][only_world] == pytest.approx(1.0) for i in split)


def test_dag_precedence_and_cross_site_transfer_are_in_schedule_and_cost():
    task = (Task("root", "wf", 1.0), Task("child", "wf", 1.0))
    problem = tiny_problem(tasks=task, edges=(("root", "child", 1.0),),
                           sites=(Site("s0", 1, 1.0, 1.0, 0.0),
                                  Site("s1", 1, 1.0, 1.0, 0.0)))
    matrices = enumerate_actions(problem)
    local = next(i for i, p in enumerate(matrices.placements) if p == (0, 0))
    remote = next(i for i, p in enumerate(matrices.placements) if p == (0, 1))
    assert matrices.makespans[local][0] == pytest.approx(2.0)
    assert matrices.makespans[remote][0] == pytest.approx(3.5)
    assert matrices.costs[remote][0] - matrices.costs[local][0] == pytest.approx(0.25)


def test_site_activation_is_charged_once_per_joint_placement():
    problem = tiny_problem(tasks=(Task("a", "wf", 1.0),),
                           sites=(Site("s0", 1, 1.0, 1.0, 0.7),
                                  Site("s1", 1, 1.0, 1.0, 0.2)))
    matrices = enumerate_actions(problem)
    for index, placement in enumerate(matrices.placements):
        assert matrices.costs[index][0] == pytest.approx(1.0 + (0.7 if placement == (0,) else 0.2))


def test_exact_adaptive_solver_matches_unpruned_policy_tree_enumeration():
    prior = (0.25, 0.25, 0.25, 0.25)
    costs = ((0.0, 1.0, 1.0, 2.0), (2.0, 1.0, 1.0, 0.0),
             (0.7, 0.7, 0.7, 0.7))
    sensor_u = Sensor("u", 0.18, ((1.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 1.0)))
    sensor_v = Sensor("v", 0.18, ((1.0, 0.0, 1.0, 0.0), (0.0, 1.0, 0.0, 1.0)))
    sensor_noisy = Sensor("noisy", 0.02, ((0.7, 0.3, 0.7, 0.3), (0.3, 0.7, 0.3, 0.7)))
    sensors = (sensor_u, sensor_v, sensor_noisy)
    policy = solve_exact_adaptive(prior, costs, sensors)
    metrics = evaluate_policy(policy, prior, costs, sensors)
    assert metrics.total_cost == pytest.approx(exhaustive_policy_tree_value(prior, costs, sensors))
    no_info_cost = min(math.fsum(prior[z] * costs[a][z] for z in range(len(prior)))
                       for a in range(len(costs)))
    assert metrics.total_cost <= no_info_cost + 1e-12


def test_policy_ordering_and_full_information_bound_hold_on_small_fixture():
    prior = (0.25, 0.25, 0.25, 0.25)
    costs = ((0.0, 1.0, 1.0, 2.0), (2.0, 1.0, 1.0, 0.0),
             (0.7, 0.7, 0.7, 0.7))
    sensors = (Sensor("u", 0.1, ((1, 1, 0, 0), (0, 0, 1, 1))),
               Sensor("v", 0.1, ((1, 0, 1, 0), (0, 1, 0, 1))))
    summary = summarize_opportunity(prior, costs, sensors)
    assert summary.exact_adaptive.total_cost <= summary.best_single.total_cost + 1e-12
    assert summary.exact_adaptive.total_cost <= summary.best_nonadaptive_subset.total_cost + 1e-12
    assert summary.exact_adaptive.operating_cost >= summary.perfect_information_cost - 1e-12
    assert summary.evpi >= -1e-12


def test_expected_sensor_acquisition_probability_counts_adaptive_branches():
    prior = (0.5, 0.5)
    costs = ((0.0, 2.0), (2.0, 0.0))
    sensors = (Sensor("a", 0.0, ((1.0, 0.0), (0.0, 1.0))),
               Sensor("b", 10.0, ((1.0, 0.0), (0.0, 1.0))))
    policy = solve_exact_adaptive(prior, costs, sensors)
    assert expected_sensor_usage(policy, prior, sensors) == pytest.approx((1.0, 0.0))


def test_placement_switch_probability_uses_explicit_no_information_action():
    prior = (0.5, 0.5)
    costs = ((0.0, 2.0), (2.0, 0.0))
    sensor = Sensor("perfect", 0.0, ((1.0, 0.0), (0.0, 1.0)))
    policy = PolicyNode(sensor_index=0, branches=((
        0, PolicyNode(action_index=0)), (1, PolicyNode(action_index=1))))
    metrics = evaluate_policy(policy, prior, costs, (sensor,), no_info_action=0,
                              action_groups=(("site-a",), ("site-b",)))
    assert metrics.placement_switch_probability == pytest.approx(0.5)


def test_unpriced_slot_expansion_does_not_worsen_fixed_list_schedule():
    tasks = (Task("a0", "A", 2.0), Task("a1", "A", 1.0),
             Task("b0", "B", 1.0), Task("b1", "B", 2.0))
    sites = (Site("s0", 1, 1.0, 0.2, 0.1),
             Site("s1", 1, 1.5, 0.5, 0.2))
    worlds = (World("good", 0.5, (1.0, 1.0), 1.0, (0, 0, 0)),
              World("slow0", 0.5, (0.5, 1.0), 0.5, (1, 0, 1)))
    problem = ResourceProblem(
        tasks=tasks,
        edges=(("a0", "a1", 0.5), ("b0", "b1", 0.5)),
        deadlines=(("A", 2.5), ("B", 2.5)),
        late_penalties=(("A", 1.0), ("B", 1.0)),
        sites=sites, worlds=worlds,
        base_network_bandwidth=1.0, base_network_latency=0.2,
        transfer_cost_per_unit=0.1,
    )
    expanded = ResourceProblem(
        tasks=problem.tasks, edges=problem.edges, deadlines=problem.deadlines,
        late_penalties=problem.late_penalties,
        sites=tuple(Site(site.name, 2, site.throughput,
                         site.operating_cost_per_second, site.activation_cost)
                    for site in sites),
        worlds=problem.worlds, base_network_bandwidth=problem.base_network_bandwidth,
        base_network_latency=problem.base_network_latency,
        transfer_cost_per_unit=problem.transfer_cost_per_unit,
    )
    before = enumerate_actions(problem)
    after = enumerate_actions(expanded)
    before_by_decision = {(p, q): i for i, (p, q) in
                          enumerate(zip(before.placements, before.priorities))}
    after_by_decision = {(p, q): i for i, (p, q) in
                         enumerate(zip(after.placements, after.priorities))}
    assert before_by_decision.keys() == after_by_decision.keys()
    for decision, old in before_by_decision.items():
        new = after_by_decision[decision]
        for world in range(len(worlds)):
            assert after.makespans[new][world] <= before.makespans[old][world] + 1e-12
            assert after.costs[new][world] <= before.costs[old][world] + 1e-12
            assert after.violations[new][world] <= before.violations[old][world] + 1e-12


def test_disabled_provisioning_preserves_fixed_capacity_costs_and_ignores_rent():
    tasks = (Task("a", "A", 1.0), Task("b", "B", 1.0))
    sites = (Site("s0", 2, 1.0, 0.2, 0.1, 99.0),
             Site("s1", 2, 1.5, 0.5, 0.2, 77.0))
    problem = tiny_problem(tasks=tasks, sites=sites)
    matrices = enumerate_actions(problem)
    assert len(matrices.action_names) == 4 * 2
    assert len(set(matrices.action_names)) == len(matrices.action_names)
    assert all(name.startswith("route:") for name in matrices.action_names)
    assert "provisioning" in matrices.cost_component_names
    provisioning = matrices.cost_components[matrices.cost_component_names.index("provisioning")]
    assert all(value == 0.0 for action in provisioning for value in action)


def test_endogenous_provisioning_separates_activation_rent_service_and_late_penalty():
    tasks = (Task("a", "A", 1.0), Task("b", "B", 1.0))
    problem = tiny_problem(
        tasks=tasks,
        sites=(Site("s0", 2, 1.0, 1.0, 0.7, 0.4),
              Site("s1", 2, 1.0, 1.0, 0.2, 0.1)),
    )
    problem = ResourceProblem(
        tasks=problem.tasks, edges=problem.edges,
        deadlines=(("A", 1.0), ("B", 1.0)),
        late_penalties=(("A", 3.0), ("B", 3.0)), sites=problem.sites,
        worlds=problem.worlds, base_network_bandwidth=problem.base_network_bandwidth,
        base_network_latency=problem.base_network_latency,
        transfer_cost_per_unit=problem.transfer_cost_per_unit,
        choose_provisioning=True,
    )
    matrices = enumerate_actions(problem)
    assert len(set(matrices.action_names)) == len(matrices.action_names)
    assert all("|slots:" in name for name in matrices.action_names)
    one = next(i for i, (route, slots) in enumerate(zip(matrices.placements,
                                                         matrices.provisioned_slots))
               if route == (0, 0) and slots == (1, 0))
    two = next(i for i, (route, slots) in enumerate(zip(matrices.placements,
                                                         matrices.provisioned_slots))
               if route == (0, 0) and slots == (2, 0))
    assert matrices.costs[one][0] == pytest.approx(6.1)
    assert matrices.costs[two][0] == pytest.approx(3.5)
    components = {name: matrices.cost_components[i][two][0]
                  for i, name in enumerate(matrices.cost_component_names)}
    assert components == pytest.approx({
        "activation": 0.7, "provisioning": 0.8, "service": 2.0,
        "transfer": 0.0, "late_penalty": 0.0,
    })


def test_exact_information_policy_matches_exhaustive_tree_with_provisioned_actions():
    tasks = (Task("a", "A", 1.0), Task("b", "B", 1.0))
    base = tiny_problem(tasks=tasks,
                        sites=(Site("s0", 2, 1.0, 0.2, 0.1, 0.15),
                               Site("s1", 2, 1.5, 0.5, 0.2, 0.25)))
    problem = ResourceProblem(
        tasks=base.tasks, edges=base.edges, deadlines=base.deadlines,
        late_penalties=base.late_penalties, sites=base.sites,
        worlds=(World("normal", 0.5, (1.0, 1.0), 1.0, (0, 0, 0)),
                World("slow0", 0.5, (0.5, 1.0), 1.0, (1, 0, 0))),
        base_network_bandwidth=base.base_network_bandwidth,
        base_network_latency=base.base_network_latency,
        transfer_cost_per_unit=base.transfer_cost_per_unit,
        choose_provisioning=True,
    )
    matrices = enumerate_actions(problem)
    prior = tuple(world.probability for world in problem.worlds)
    sensors = (Sensor("site0", 0.1, ((0.9, 0.1), (0.1, 0.9))),)
    policy = solve_exact_adaptive(prior, matrices.costs, sensors)
    actual = evaluate_policy(policy, prior, matrices.costs, sensors).total_cost
    assert actual == pytest.approx(exhaustive_policy_tree_value(prior, matrices.costs, sensors))


def test_generated_binary_factor_prior_and_sensor_columns_are_valid():
    worlds = correlated_binary_site_prior(0.2, 0.5, 0.15)
    assert len(worlds) == 8
    assert math.fsum(world.probability for world in worlds) == pytest.approx(1.0)
    sensors = binary_factor_sensors(worlds, 0.85, 0.03)
    assert len(sensors) == 3
    assert all(math.fsum(sensor.likelihood[y][z] for y in range(2)) == pytest.approx(1.0)
               for sensor in sensors for z in range(len(worlds)))


def test_invalid_correlated_binary_prior_is_rejected():
    with pytest.raises(ValueError, match="invalid joint probabilities"):
        correlated_binary_site_prior(0.1, -0.5, 0.2)


def test_greedy_and_nonadaptive_policies_are_optional_and_fee_accounted_once():
    prior = (0.5, 0.5)
    costs = ((0.0, 2.0), (2.0, 0.0))
    sensors = (Sensor("a", 0.4, ((1.0, 0.0), (0.0, 1.0))),
               Sensor("b", 0.4, ((1.0, 0.0), (0.0, 1.0))))
    noinfo_action = 0
    greedy = evaluate_policy(solve_greedy_sequential(prior, costs, sensors),
                             prior, costs, sensors, no_info_action=noinfo_action)
    nonadaptive = evaluate_policy(solve_nonadaptive_subset(prior, costs, sensors),
                                  prior, costs, sensors, no_info_action=noinfo_action)
    assert greedy.total_cost <= 1.0 + 1e-12
    assert nonadaptive.total_cost == pytest.approx(0.4)
    assert nonadaptive.inspection_cost == pytest.approx(0.4)


def test_exact_objective_profile_reduction_preserves_shared_chance_frontier():
    prior = (0.5, 0.5)
    # Actions 0/1 are bit-identical in both worlds; action 2 adds a cost-risk tradeoff.
    costs = ((0.0, 2.0), (0.0, 2.0), (1.0, 1.0))
    risks = ((0.0, 1.0), (0.0, 1.0), (0.2, 0.2))
    sensors = (InspectionSensor("s", 0.05, ((0.9, 0.1), (0.1, 0.9))),)
    keep = objective_profile_representatives(costs, risks)
    assert keep == (0, 2)
    world_costs = tuple(tuple(costs[a][z] for a in range(len(costs)))
                        for z in range(len(prior)))
    world_risks = tuple(tuple(risks[a][z] for a in range(len(risks)))
                        for z in range(len(prior)))
    full = solve_pandora_frontier(prior, ("a0", "a1", "a2"), world_costs, world_risks,
                                  sensors, chance_limit=0.5)
    reduced = solve_pandora_frontier(prior, tuple(f"a{i}" for i in keep),
                                     tuple(tuple(costs[i][z] for i in keep)
                                           for z in range(len(prior))),
                                     tuple(tuple(risks[i][z] for i in keep)
                                           for z in range(len(prior))),
                                     sensors, chance_limit=0.5)
    assert sorted((round(p.expected_cost, 12), round(p.violation_probability, 12))
                  for p in full.frontier) == sorted(
        (round(p.expected_cost, 12), round(p.violation_probability, 12))
        for p in reduced.frontier)
    assert full.deterministic is not None and reduced.deterministic is not None
    assert full.deterministic.expected_cost == pytest.approx(reduced.deterministic.expected_cost)
    assert full.randomized_cost == pytest.approx(reduced.randomized_cost)
