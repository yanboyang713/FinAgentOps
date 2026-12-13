"""Exact small-instance joint placement and costly-information benchmark.

This module is an exploratory, synthetic stress-test model. It exhaustively
enumerates task-to-site placements and topological list priorities, then
schedules jobs on finite-capacity site servers under each latent state. Its
exactness is relative to this declared event/list-scheduling model; it is not a
calibrated cloud simulator or an algorithmic novelty claim.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from typing import Sequence


TOL = 1e-12


@dataclass(frozen=True)
class Task:
    task_id: str
    workflow_id: str
    work: float


@dataclass(frozen=True)
class Site:
    name: str
    slots: int
    throughput: float
    operating_cost_per_second: float
    activation_cost: float
    provisioning_cost_per_slot: float = 0.0


@dataclass(frozen=True)
class World:
    name: str
    probability: float
    throughput_multipliers: tuple[float, ...]
    network_multiplier: float
    degraded_bits: tuple[int, ...]


@dataclass(frozen=True)
class Sensor:
    name: str
    fee: float
    # likelihood[outcome][world] = P(outcome | world)
    likelihood: tuple[tuple[float, ...], ...]


@dataclass(frozen=True)
class ResourceProblem:
    tasks: tuple[Task, ...]
    edges: tuple[tuple[str, str, float], ...]  # parent, child, transfer units
    deadlines: tuple[tuple[str, float], ...]
    late_penalties: tuple[tuple[str, float], ...]
    sites: tuple[Site, ...]
    worlds: tuple[World, ...]
    base_network_bandwidth: float
    base_network_latency: float
    transfer_cost_per_unit: float
    # When enabled, `Site.slots` is the maximum provisionable slot count and
    # each selected slot is charged once per episode. Disabled by default to
    # preserve the historical fixed-capacity reference model.
    choose_provisioning: bool = False


@dataclass(frozen=True)
class ActionMatrices:
    action_names: tuple[str, ...]
    placements: tuple[tuple[int, ...], ...]
    priorities: tuple[tuple[str, ...], ...]
    costs: tuple[tuple[float, ...], ...]  # action x world
    violations: tuple[tuple[float, ...], ...]  # action x world: any workflow late
    makespans: tuple[tuple[float, ...], ...]  # action x world: per-world max completion
    workflow_completion: tuple[tuple[tuple[float, ...], ...], ...]
    provisioned_slots: tuple[tuple[int, ...], ...] = ()  # action x site
    cost_component_names: tuple[str, ...] = ()
    # component x action x world; components exclude inspection fees.
    cost_components: tuple[tuple[tuple[float, ...], ...], ...] = ()


@dataclass(frozen=True)
class PolicyNode:
    sensor_index: int | None = None
    action_index: int | None = None
    branches: tuple[tuple[int, "PolicyNode"], ...] = ()


@dataclass(frozen=True)
class PolicyMetrics:
    operating_cost: float
    inspection_cost: float
    total_cost: float
    violation_probability: float
    expected_inspections: float
    placement_switch_probability: float
    terminal_action_probabilities: tuple[float, ...]
    policy: PolicyNode


@dataclass(frozen=True)
class OpportunitySummary:
    no_information: PolicyMetrics
    best_single: PolicyMetrics
    greedy_sequential: PolicyMetrics
    best_nonadaptive_subset: PolicyMetrics
    exact_adaptive: PolicyMetrics
    perfect_information_cost: float
    evpi: float


def objective_profile_representatives(costs: Sequence[Sequence[float]],
                                      risks: Sequence[Sequence[float]]) -> tuple[int, ...]:
    """Return first action index per bit-identical statewise cost/risk profile.

    If two actions have exactly the same cost and violation vectors in every
    world, every belief, observation branch, and shared-risk policy assigns
    them the same value. Keeping one representative is therefore exact for
    the cost/risk objective; it does not preserve secondary metrics such as
    makespan or physical placement identity.
    """
    if not costs or len(costs) != len(risks):
        raise ValueError("cost and risk tables must have the same nonzero action count")
    n_worlds = len(costs[0])
    if n_worlds == 0 or any(len(row) != n_worlds for row in (*costs, *risks)):
        raise ValueError("cost and risk rows must have equal nonzero world dimensions")
    seen: set[tuple[tuple[float, ...], tuple[float, ...]]] = set()
    representatives = []
    for action, (cost, risk) in enumerate(zip(costs, risks)):
        signature = (tuple(float(x) for x in cost), tuple(float(x) for x in risk))
        if signature not in seen:
            seen.add(signature)
            representatives.append(action)
    return tuple(representatives)


def _topological_orders(tasks: Sequence[Task], edges: Sequence[tuple[str, str, float]]) -> tuple[tuple[str, ...], ...]:
    ids = tuple(task.task_id for task in tasks)
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("tasks must be nonempty with unique IDs")
    known = set(ids)
    parents: dict[str, set[str]] = {task_id: set() for task_id in ids}
    for parent, child, transfer_units in edges:
        if parent not in known or child not in known or parent == child:
            raise ValueError("invalid DAG edge")
        if not math.isfinite(transfer_units) or transfer_units < 0:
            raise ValueError("transfer units must be finite and nonnegative")
        parents[child].add(parent)
    orders = tuple(order for order in itertools.permutations(ids)
                   if all(order.index(parent) < order.index(child)
                          for child, required in parents.items() for parent in required))
    if not orders:
        raise ValueError("workflow task graph contains a cycle")
    return orders


def _validate_problem(problem: ResourceProblem, max_tasks: int = 4) -> None:
    if len(problem.sites) < 1 or len(problem.sites) > 2:
        raise ValueError("the registered exact prototype supports one or two sites")
    if max_tasks not in (4, 6) or len(problem.tasks) > max_tasks or len(problem.worlds) > 8:
        raise ValueError("expected at most eight worlds and the selected four- or six-task bound")
    if len({site.name for site in problem.sites}) != len(problem.sites):
        raise ValueError("site names must be unique")
    if any(site.slots < 1 or site.throughput <= 0 or site.operating_cost_per_second < 0
           or site.activation_cost < 0 or site.provisioning_cost_per_slot < 0
           or not math.isfinite(site.provisioning_cost_per_slot) for site in problem.sites):
        raise ValueError("invalid site capacity or economics")
    if any(not math.isfinite(task.work) or task.work <= 0 for task in problem.tasks):
        raise ValueError("task work must be finite and positive")
    _topological_orders(problem.tasks, problem.edges)
    workflow_ids = {task.workflow_id for task in problem.tasks}
    if set(dict(problem.deadlines)) != workflow_ids or set(dict(problem.late_penalties)) != workflow_ids:
        raise ValueError("each workflow must have one deadline and late penalty")
    if any(deadline <= 0 or not math.isfinite(deadline) for _, deadline in problem.deadlines):
        raise ValueError("deadlines must be finite and positive")
    if any(penalty < 0 or not math.isfinite(penalty) for _, penalty in problem.late_penalties):
        raise ValueError("late penalties must be finite and nonnegative")
    if (problem.base_network_bandwidth <= 0 or problem.base_network_latency < 0
            or problem.transfer_cost_per_unit < 0):
        raise ValueError("invalid network parameters")
    if not problem.worlds or not math.isclose(math.fsum(w.probability for w in problem.worlds), 1.0, abs_tol=1e-10):
        raise ValueError("world probabilities must sum to one")
    if any(w.probability < 0 or len(w.throughput_multipliers) != len(problem.sites)
           or any(x <= 0 or not math.isfinite(x) for x in w.throughput_multipliers)
           or w.network_multiplier <= 0 for w in problem.worlds):
        raise ValueError("invalid infrastructure world")


def enumerate_actions(problem: ResourceProblem, *, max_tasks: int = 4) -> ActionMatrices:
    """Enumerate route assignments and topological list priorities exactly.

    Each site has ``slots`` nonpreemptive servers. For a fixed route and task
    priority, a task starts after all parents (including cross-site transfers)
    complete and after its earliest site server becomes free. The finite
    priority-list action class and all its members are explicit.
    """
    _validate_problem(problem, max_tasks)
    task_ids = tuple(task.task_id for task in problem.tasks)
    task_by_id = {task.task_id: task for task in problem.tasks}
    deadlines = dict(problem.deadlines)
    penalties = dict(problem.late_penalties)
    workflows = tuple(sorted({task.workflow_id for task in problem.tasks}))
    orders = _topological_orders(problem.tasks, problem.edges)
    actions: list[str] = []
    placements: list[tuple[int, ...]] = []
    priorities: list[tuple[str, ...]] = []
    provisioned_slots: list[tuple[int, ...]] = []
    costs: list[list[float]] = []
    risks: list[list[float]] = []
    makespans: list[list[float]] = []
    workflow_finishes: list[list[tuple[float, ...]]] = []
    component_names = ("activation", "provisioning", "service", "transfer", "late_penalty")
    component_rows: dict[str, list[list[float]]] = {name: [] for name in component_names}
    task_index = {task_id: i for i, task_id in enumerate(task_ids)}

    for placement in itertools.product(range(len(problem.sites)), repeat=len(task_ids)):
        route = dict(zip(task_ids, placement))
        used_sites = tuple(sorted(set(placement)))
        if problem.choose_provisioning:
            provision_options = itertools.product(*(
                range(1, problem.sites[i].slots + 1) if i in used_sites else (0,)
                for i in range(len(problem.sites))
            ))
            provision_vectors = tuple(tuple(q) for q in provision_options)
        else:
            # Historical model makes the configured fixed capacity available;
            # rent fields are intentionally ignored unless provisioning is on.
            provision_vectors = (tuple(site.slots for site in problem.sites),)
        for order, provision_vector in itertools.product(orders, provision_vectors):
            action_name = "route:" + ",".join(f"{task_id}={problem.sites[route[task_id]].name}" for task_id in task_ids)
            action_name += "|priority:" + ",".join(order)
            if problem.choose_provisioning:
                action_name += "|slots:" + ",".join(
                    f"{site.name}={provision_vector[i]}" for i, site in enumerate(problem.sites)
                )
            by_world_cost: list[float] = []
            by_world_risk: list[float] = []
            by_world_makespan: list[float] = []
            by_world_workflow_finishes: list[tuple[float, ...]] = []
            by_world_components = {component_name: [] for component_name in component_names}
            for world in problem.worlds:
                available = [[0.0] * provision_vector[i] for i in range(len(problem.sites))]
                finish: dict[str, float] = {}
                activation_cost = math.fsum(problem.sites[site_index].activation_cost
                                             for site_index in used_sites)
                action_cost = activation_cost
                provisioning_cost = 0.0
                if problem.choose_provisioning:
                    provisioning_cost = math.fsum(
                        provision_vector[i] * site.provisioning_cost_per_slot
                        for i, site in enumerate(problem.sites)
                    )
                    action_cost += provisioning_cost
                service_cost = 0.0
                transfer_cost = 0.0
                for task_id in order:
                    task = task_by_id[task_id]
                    site_index = route[task_id]
                    release = 0.0
                    for parent, child, amount in problem.edges:
                        if child != task_id:
                            continue
                        release = max(release, finish[parent])
                        if route[parent] != site_index:
                            release = max(
                                release,
                                finish[parent] + problem.base_network_latency
                                + amount / (problem.base_network_bandwidth * world.network_multiplier),
                            )
                            transfer_cost += amount * problem.transfer_cost_per_unit
                    free_slot = min(range(len(available[site_index])),
                                    key=lambda slot: (available[site_index][slot], slot))
                    start = max(release, available[site_index][free_slot])
                    service = task.work / (problem.sites[site_index].throughput
                                           * world.throughput_multipliers[site_index])
                    completion = start + service
                    available[site_index][free_slot] = completion
                    finish[task_id] = completion
                    task_service_cost = service * problem.sites[site_index].operating_cost_per_second
                    service_cost += task_service_cost
                    action_cost += task_service_cost
                ends = tuple(max(finish[task.task_id] for task in problem.tasks
                                 if task.workflow_id == workflow)
                             for workflow in workflows)
                violated = [end > deadlines[workflow]
                            for workflow, end in zip(workflows, ends)]
                late_penalty_cost = math.fsum(
                    penalties[workflow] for workflow, late in zip(workflows, violated) if late
                )
                action_cost += transfer_cost
                action_cost += late_penalty_cost
                by_world_cost.append(action_cost)
                by_world_risk.append(float(any(violated)))
                by_world_makespan.append(max(ends))
                by_world_workflow_finishes.append(ends)
                for component_name, value in zip(component_names, (activation_cost, provisioning_cost,
                                                                  service_cost, transfer_cost,
                                                                  late_penalty_cost)):
                    by_world_components[component_name].append(value)
            actions.append(action_name)
            placements.append(tuple(placement))
            priorities.append(tuple(order))
            provisioned_slots.append(provision_vector)
            costs.append(by_world_cost)
            risks.append(by_world_risk)
            makespans.append(by_world_makespan)
            workflow_finishes.append(by_world_workflow_finishes)
            for component in component_names:
                component_rows[component].append(by_world_components[component])
    return ActionMatrices(tuple(actions), tuple(placements), tuple(priorities),
                          tuple(tuple(row) for row in costs),
                          tuple(tuple(row) for row in risks),
                          tuple(tuple(row) for row in makespans),
                          tuple(tuple(row) for row in workflow_finishes),
                          tuple(provisioned_slots), component_names,
                          tuple(tuple(tuple(row) for row in component_rows[name])
                                for name in component_names))


def _validate_information(prior: Sequence[float], costs: Sequence[Sequence[float]],
                          sensors: Sequence[Sensor]) -> None:
    if not prior or any(p < 0 or not math.isfinite(p) for p in prior):
        raise ValueError("prior must be finite and nonnegative")
    if not math.isclose(math.fsum(prior), 1.0, abs_tol=1e-10):
        raise ValueError("prior probabilities must sum to one")
    if not costs or any(len(row) != len(prior) or any(not math.isfinite(x) for x in row)
                        for row in costs):
        raise ValueError("cost table must be finite and action by state")
    if len(sensors) > 3:
        raise ValueError("exact prototype supports at most three sensors")
    for sensor in sensors:
        if sensor.fee < 0 or not math.isfinite(sensor.fee) or not sensor.likelihood:
            raise ValueError(f"invalid fee/likelihood for {sensor.name}")
        if any(len(row) != len(prior) or any(p < 0 or not math.isfinite(p) for p in row)
               for row in sensor.likelihood):
            raise ValueError(f"invalid likelihood row for {sensor.name}")
        if any(not math.isclose(math.fsum(row[y] for row in sensor.likelihood), 1.0, abs_tol=1e-10)
               for y in range(len(prior))):
            raise ValueError(f"likelihood columns for {sensor.name} must sum to one")


def _terminal(belief: tuple[float, ...], costs: Sequence[Sequence[float]]) -> PolicyNode:
    action = min(range(len(costs)),
                 key=lambda a: (math.fsum(belief[z] * costs[a][z] for z in range(len(belief))), a))
    return PolicyNode(action_index=action)


def _posterior(belief: tuple[float, ...], sensor: Sensor, outcome: int) -> tuple[float, tuple[float, ...]]:
    joint = tuple(belief[z] * sensor.likelihood[outcome][z] for z in range(len(belief)))
    probability = math.fsum(joint)
    if probability <= 0:
        return 0.0, tuple(0.0 for _ in belief)
    return probability, tuple(x / probability for x in joint)


def solve_exact_adaptive(prior: Sequence[float], costs: Sequence[Sequence[float]],
                         sensors: Sequence[Sensor]) -> PolicyNode:
    """Exact Bellman solution; each sensor may be purchased at most once."""
    _validate_information(prior, costs, sensors)

    def value(belief: tuple[float, ...], remaining: tuple[int, ...]) -> tuple[float, PolicyNode]:
        stop = _terminal(belief, costs)
        best_value = math.fsum(belief[z] * costs[stop.action_index][z] for z in range(len(belief)))
        best_policy = stop
        for sensor_index in remaining:
            sensor = sensors[sensor_index]
            expected = sensor.fee
            branches: list[tuple[int, PolicyNode]] = []
            for outcome in range(len(sensor.likelihood)):
                probability, posterior = _posterior(belief, sensor, outcome)
                if probability <= 0:
                    continue
                branch_value, branch = value(posterior,
                                             tuple(i for i in remaining if i != sensor_index))
                expected += probability * branch_value
                branches.append((outcome, branch))
            if expected < best_value - TOL * max(1.0, abs(best_value)):
                best_value = expected
                best_policy = PolicyNode(sensor_index=sensor_index, branches=tuple(branches))
        return best_value, best_policy

    return value(tuple(float(x) for x in prior), tuple(range(len(sensors))))[1]


def solve_greedy_sequential(prior: Sequence[float], costs: Sequence[Sequence[float]],
                            sensors: Sequence[Sensor]) -> PolicyNode:
    """Repeated one-step net-VOI choice, with exact evaluation of its tree."""
    _validate_information(prior, costs, sensors)

    def greedy(belief: tuple[float, ...], remaining: tuple[int, ...]) -> PolicyNode:
        stop = _terminal(belief, costs)
        base = math.fsum(belief[z] * costs[stop.action_index][z] for z in range(len(belief)))
        selected: tuple[float, int, tuple[tuple[int, PolicyNode], ...]] | None = None
        for sensor_index in remaining:
            sensor = sensors[sensor_index]
            one_step = sensor.fee
            posteriors: list[tuple[int, tuple[float, ...], float]] = []
            for outcome in range(len(sensor.likelihood)):
                probability, posterior = _posterior(belief, sensor, outcome)
                if probability <= 0:
                    continue
                action = _terminal(posterior, costs).action_index
                one_step += probability * math.fsum(posterior[z] * costs[action][z]
                                                     for z in range(len(belief)))
                posteriors.append((outcome, posterior, probability))
            net = base - one_step
            if net > TOL * max(1.0, abs(base)) and (selected is None or net > selected[0] + TOL):
                branches = tuple((outcome, greedy(posterior,
                                                  tuple(i for i in remaining if i != sensor_index)))
                                 for outcome, posterior, _ in posteriors)
                selected = (net, sensor_index, branches)
        if selected is None:
            return stop
        return PolicyNode(sensor_index=selected[1], branches=selected[2])

    return greedy(tuple(float(x) for x in prior), tuple(range(len(sensors))))


def fixed_order_policy(order: Sequence[int], prior: Sequence[float], costs: Sequence[Sequence[float]],
                       sensors: Sequence[Sensor]) -> PolicyNode:
    """Inspect a fixed sensor sequence regardless of observations, then act."""
    _validate_information(prior, costs, sensors)
    if len(order) != len(set(order)) or any(i < 0 or i >= len(sensors) for i in order):
        raise ValueError("inspection order must contain distinct sensor indices")

    def build(belief: tuple[float, ...], depth: int) -> PolicyNode:
        if depth == len(order):
            return _terminal(belief, costs)
        sensor_index = order[depth]
        sensor = sensors[sensor_index]
        branches = []
        for outcome in range(len(sensor.likelihood)):
            probability, posterior = _posterior(belief, sensor, outcome)
            if probability > 0:
                branches.append((outcome, build(posterior, depth + 1)))
        return PolicyNode(sensor_index=sensor_index, branches=tuple(branches))

    return build(tuple(float(x) for x in prior), 0)


def solve_nonadaptive_subset(prior: Sequence[float], costs: Sequence[Sequence[float]],
                             sensors: Sequence[Sensor], *, max_sensors: int | None = None,
                             allow_empty: bool = True) -> PolicyNode:
    """Enumerate sensor subsets, acquire a chosen set before placement."""
    _validate_information(prior, costs, sensors)
    limit = len(sensors) if max_sensors is None else max_sensors
    candidates: list[tuple[float, PolicyNode]] = []
    start = 0 if allow_empty else 1
    for size in range(start, min(limit, len(sensors)) + 1):
        for order in itertools.permutations(range(len(sensors)), size):
            if not order:
                node = _terminal(tuple(prior), costs)
            else:
                node = fixed_order_policy(order, prior, costs, sensors)
            metrics = evaluate_policy(node, prior, costs, sensors)
            candidates.append((metrics.total_cost, node))
    if not candidates:
        raise ValueError("no admissible sensor subset")
    return min(candidates, key=lambda item: (item[0], repr(item[1])))[1]


def evaluate_policy(policy: PolicyNode, prior: Sequence[float], costs: Sequence[Sequence[float]],
                    sensors: Sequence[Sensor], risks: Sequence[Sequence[float]] | None = None,
                    no_info_action: int | None = None,
                    action_groups: Sequence[object] | None = None) -> PolicyMetrics:
    """Evaluate a deterministic policy tree under its actual joint outcomes."""
    _validate_information(prior, costs, sensors)
    n_actions = len(costs)
    n_states = len(prior)
    if risks is not None and (len(risks) != n_actions or any(len(row) != n_states for row in risks)):
        raise ValueError("risk table must be action by state")
    if action_groups is not None and len(action_groups) != n_actions:
        raise ValueError("action_groups must have one value per action")
    action_probs = [0.0] * n_actions

    def visit(node: PolicyNode, belief: tuple[float, ...]) -> tuple[float, float, float, float]:
        """Return operating cost, fee, expected risk, expected inspection count."""
        if node.sensor_index is None:
            if node.action_index is None:
                raise ValueError("terminal policy must select an action")
            action = node.action_index
            if not 0 <= action < n_actions:
                raise ValueError("policy action outside range")
            action_probs[action] += path_probability[0]
            operating = math.fsum(belief[z] * costs[action][z] for z in range(n_states))
            risk = (math.fsum(belief[z] * risks[action][z] for z in range(n_states))
                    if risks is not None else 0.0)
            return operating, 0.0, risk, 0.0
        sensor_index = node.sensor_index
        if not 0 <= sensor_index < len(sensors):
            raise ValueError("policy sensor outside range")
        sensor = sensors[sensor_index]
        branch_by_outcome = dict(node.branches)
        operating = fee = risk = inspections = 0.0
        fee = sensor.fee
        inspections = 1.0
        for outcome, child in branch_by_outcome.items():
            probability, posterior = _posterior(belief, sensor, outcome)
            if probability <= 0:
                continue
            path_probability[0] *= probability
            branch = visit(child, posterior)
            path_probability[0] /= probability
            operating += probability * branch[0]
            fee += probability * branch[1]
            risk += probability * branch[2]
            inspections += probability * branch[3]
        return operating, fee, risk, inspections

    path_probability = [1.0]
    operating, fee, risk, inspections = visit(policy, tuple(float(x) for x in prior))
    switch_prob = 0.0
    if no_info_action is not None:
        baseline_group = (action_groups[no_info_action] if action_groups is not None
                          else no_info_action)
        switch_prob = math.fsum(
            probability for action, probability in enumerate(action_probs)
            if (action_groups[action] if action_groups is not None else action) != baseline_group
        )
    return PolicyMetrics(operating, fee, operating + fee, risk, inspections,
                         switch_prob, tuple(action_probs), policy)


def expected_sensor_usage(policy: PolicyNode, prior: Sequence[float],
                          sensors: Sequence[Sensor]) -> tuple[float, ...]:
    """Return the probability that each sensor is acquired under a policy tree."""
    if not math.isclose(math.fsum(prior), 1.0, abs_tol=1e-10):
        raise ValueError("prior must sum to one")
    usage = [0.0] * len(sensors)

    def visit(node: PolicyNode, belief: tuple[float, ...], reach: float) -> None:
        if node.sensor_index is None:
            return
        sensor_index = node.sensor_index
        if not 0 <= sensor_index < len(sensors):
            raise ValueError("policy sensor outside range")
        sensor = sensors[sensor_index]
        usage[sensor_index] += reach
        for outcome, child in node.branches:
            probability, posterior = _posterior(belief, sensor, outcome)
            if probability > 0:
                visit(child, posterior, reach * probability)

    visit(policy, tuple(float(x) for x in prior), 1.0)
    return tuple(usage)


def summarize_opportunity(prior: Sequence[float], costs: Sequence[Sequence[float]],
                          sensors: Sequence[Sensor],
                          risks: Sequence[Sequence[float]] | None = None,
                          action_groups: Sequence[object] | None = None) -> OpportunitySummary:
    """Compute exact no-info, single, greedy, nonadaptive, adaptive and PI values."""
    _validate_information(prior, costs, sensors)
    no_info_policy = _terminal(tuple(prior), costs)
    no_info = evaluate_policy(no_info_policy, prior, costs, sensors, risks,
                              no_info_policy.action_index, action_groups)
    single_policy = solve_nonadaptive_subset(prior, costs, sensors, max_sensors=1)
    greedy_policy = solve_greedy_sequential(prior, costs, sensors)
    nonadaptive_policy = solve_nonadaptive_subset(prior, costs, sensors)
    adaptive_policy = solve_exact_adaptive(prior, costs, sensors)
    single = evaluate_policy(single_policy, prior, costs, sensors, risks,
                             no_info_policy.action_index, action_groups)
    greedy = evaluate_policy(greedy_policy, prior, costs, sensors, risks,
                             no_info_policy.action_index, action_groups)
    nonadaptive = evaluate_policy(nonadaptive_policy, prior, costs, sensors, risks,
                                  no_info_policy.action_index, action_groups)
    adaptive = evaluate_policy(adaptive_policy, prior, costs, sensors, risks,
                               no_info_policy.action_index, action_groups)
    pi = math.fsum(prior[z] * min(costs[a][z] for a in range(len(costs)))
                   for z in range(len(prior)))
    base = no_info.operating_cost
    evpi = base - pi
    for metric in (single, greedy, nonadaptive, adaptive):
        if metric.total_cost > no_info.total_cost + 1e-9:
            raise AssertionError("an exact optional-inspection policy cannot worsen no-info value")
        gross = base - metric.operating_cost
        if gross > evpi + 1e-9:
            raise AssertionError("risk-neutral gross VOI exceeds full-state EVPI")
    if adaptive.total_cost > single.total_cost + 1e-9:
        raise AssertionError("exact sequential inspection cannot lose to the best single sensor")
    return OpportunitySummary(no_info, single, greedy, nonadaptive, adaptive, pi, evpi)


def correlated_binary_site_prior(p_degraded: float, correlation: float,
                                 p_network_degraded: float,
                                 site_throughput: tuple[float, float] = (1.0, 0.5),
                                 network_multiplier: tuple[float, float] = (1.0, 0.25)
                                 ) -> tuple[World, ...]:
    """Construct a two-site + network 8-state prior with Bernoulli correlation.

    ``correlation`` is the Pearson correlation of equal-marginal binary
    degradation indicators. The supported range is checked by the induced
    four joint probabilities.
    """
    if not 0 < p_degraded < 1 or not 0 <= p_network_degraded <= 1:
        raise ValueError("degradation probabilities out of range")
    p11 = p_degraded * p_degraded + correlation * p_degraded * (1 - p_degraded)
    joint = {(1, 1): p11, (1, 0): p_degraded - p11,
             (0, 1): p_degraded - p11, (0, 0): 1 - 2 * p_degraded + p11}
    if any(p < -1e-12 for p in joint.values()):
        raise ValueError("correlation implies invalid joint probabilities")
    worlds = []
    for (d0, d1), p_sites in joint.items():
        for dn in (0, 1):
            p_net = p_network_degraded if dn else 1 - p_network_degraded
            probability = max(0.0, p_sites) * p_net
            worlds.append(World(f"c{d0}{d1}-n{dn}", probability,
                                (site_throughput[d0], site_throughput[d1]),
                                network_multiplier[dn], (d0, d1, dn)))
    total = math.fsum(w.probability for w in worlds)
    if total <= 0:
        raise ValueError("state prior has no probability mass")
    return tuple(World(w.name, w.probability / total, w.throughput_multipliers,
                       w.network_multiplier, w.degraded_bits) for w in worlds)


def binary_factor_sensors(worlds: Sequence[World], accuracy: float, fee: float) -> tuple[Sensor, ...]:
    """Create noisy site-throughput probes and a noisy network probe."""
    if not 0.5 <= accuracy <= 1.0:
        raise ValueError("binary sensor accuracy must lie in [0.5, 1]")
    sensors = []
    for factor_index, name in enumerate(("site0_compute", "site1_compute", "network")):
        likelihood = []
        for reported_degraded in (0, 1):
            likelihood.append(tuple(
                accuracy if reported_degraded == world.degraded_bits[factor_index]
                else 1.0 - accuracy
                for world in worlds
            ))
        sensors.append(Sensor(name, fee, tuple(likelihood)))
    return tuple(sensors)
