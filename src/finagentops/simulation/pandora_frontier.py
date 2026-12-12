"""Finite-state inspection and placement optimization under shared risk.

The module contains a single-episode signal/placement frontier and a recurrent
frontier for finite Markov infrastructure states. In the recurrent model, a
policy can observe both sensor outcomes and per-episode SLO events before
choosing future inspections and placements. The dynamic programs propagate
nondominated conditional cost/risk signatures; they are exact for their finite
policy classes in real arithmetic, not scalable guarantees or novelty claims.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import itertools
import math
from typing import Hashable, Sequence

import numpy as np


@dataclass(frozen=True)
class InspectionSensor:
    """Finite noisy inspection; ``likelihood[y][z] = P(y | z)``."""

    name: str
    cost: float
    likelihood: tuple[tuple[float, ...], ...]


@dataclass(frozen=True)
class PolicySignature:
    """Conditional value of one deterministic inspection/deployment tree."""

    expected_cost: float
    violation_probability: float
    # Encoded recursively as (0, action_index) or
    # (1, sensor_index, ((outcome_index, child_policy), ...)).
    policy: tuple


@dataclass(frozen=True)
class PandoraFrontierResult:
    """Exact policy frontiers and selected deterministic/randomized policies."""

    frontier: tuple[PolicySignature, ...]
    deterministic: PolicySignature | None
    randomized_cost: float | None
    randomized_violation_probability: float | None
    randomized_policy_mixture: tuple[tuple[float, tuple], ...]
    expanded_information_states: int
    max_frontier_size: int


@dataclass(frozen=True)
class RecurrentPolicySignature:
    """State-conditional cumulative cost/risk vectors for a finite policy tree."""

    cost_by_state: tuple[float, ...]
    violation_by_state: tuple[float, ...]
    policy: tuple


@dataclass(frozen=True)
class RecurrentPandoraResult:
    """Finite-horizon policy frontier and root shared-risk solutions."""

    frontier: tuple[RecurrentPolicySignature, ...]
    deterministic: RecurrentPolicySignature | None
    deterministic_expected_cost: float | None
    deterministic_violation_probability: float | None
    randomized_expected_cost: float | None
    randomized_violation_probability: float | None
    randomized_policy_mixture: tuple[tuple[float, tuple], ...]
    expanded_states: int
    max_frontier_size: int


def _validate(prior, actions, costs, violations, sensors, chance_limit):
    p = tuple(float(x) for x in prior)
    if not p or any(not math.isfinite(x) or x < 0 for x in p):
        raise ValueError("prior must be a nonempty finite nonnegative vector")
    mass = math.fsum(p)
    if mass <= 0:
        raise ValueError("prior must have positive total mass")
    p = tuple(x / mass for x in p)
    n_worlds = len(p)
    if not actions or len(set(actions)) != len(actions):
        raise ValueError("actions must be nonempty with unique labels")
    if len(costs) != n_worlds or len(violations) != n_worlds:
        raise ValueError("cost and violation matrices must have one row per world")
    if any(len(row) != len(actions) for row in costs):
        raise ValueError("cost matrix must have one column per action")
    if any(len(row) != len(actions) for row in violations):
        raise ValueError("violation matrix must have one column per action")
    c = tuple(tuple(float(x) for x in row) for row in costs)
    v = tuple(tuple(float(x) for x in row) for row in violations)
    if any(not math.isfinite(x) for row in c for x in row):
        raise ValueError("cost entries must be finite")
    if any(not math.isfinite(x) or x < 0 or x > 1 for row in v for x in row):
        raise ValueError("violation probabilities must lie in [0, 1]")
    if not math.isfinite(chance_limit) or not 0 <= chance_limit <= 1:
        raise ValueError("chance_limit must lie in [0, 1]")
    if len({sensor.name for sensor in sensors}) != len(sensors):
        raise ValueError("sensor names must be unique")
    q_matrices = []
    for sensor in sensors:
        q = tuple(tuple(float(x) for x in row) for row in sensor.likelihood)
        if (not sensor.name or not math.isfinite(sensor.cost) or sensor.cost < 0
                or not q or any(len(row) != n_worlds for row in q)):
            raise ValueError(f"invalid sensor {sensor.name!r}")
        if any(not math.isfinite(x) or x < 0 for row in q for x in row):
            raise ValueError(f"sensor {sensor.name!r} has invalid likelihood")
        if any(not math.isclose(math.fsum(q[y][z] for y in range(len(q))), 1.0,
                                rel_tol=1e-10, abs_tol=1e-12)
               for z in range(n_worlds)):
            raise ValueError(f"sensor {sensor.name!r} likelihood columns must sum to 1")
        q_matrices.append(q)
    return p, c, v, tuple(q_matrices)


def _pareto(signatures: Sequence[PolicySignature]) -> tuple[PolicySignature, ...]:
    """Keep one representative of each nondominated cost/risk signature."""
    def close(x: float, y: float) -> bool:
        return math.isclose(x, y, rel_tol=1e-12, abs_tol=1e-14)

    def no_worse(x: float, y: float) -> bool:
        return x <= y or close(x, y)

    def strictly_better(x: float, y: float) -> bool:
        return x < y and not close(x, y)

    ordered = sorted(signatures, key=lambda s: (s.expected_cost,
                                                s.violation_probability,
                                                repr(s.policy)))
    kept: list[PolicySignature] = []
    for candidate in ordered:
        if any(no_worse(other.expected_cost, candidate.expected_cost)
               and no_worse(other.violation_probability,
                            candidate.violation_probability)
               and (strictly_better(other.expected_cost, candidate.expected_cost)
                    or strictly_better(other.violation_probability,
                                       candidate.violation_probability)
                    or repr(other.policy) <= repr(candidate.policy))
               for other in kept):
            continue
        kept = [other for other in kept
                if not (no_worse(candidate.expected_cost, other.expected_cost)
                        and no_worse(candidate.violation_probability,
                                     other.violation_probability)
                        and (strictly_better(candidate.expected_cost,
                                            other.expected_cost)
                             or strictly_better(candidate.violation_probability,
                                                other.violation_probability)
                             or repr(candidate.policy) < repr(other.policy)))]
        kept.append(candidate)
    return tuple(sorted(kept, key=lambda s: (s.violation_probability,
                                             s.expected_cost,
                                             repr(s.policy))))


def solve_pandora_frontier(
    prior: Sequence[float],
    actions: Sequence[Hashable],
    operating_cost: Sequence[Sequence[float]],
    violation_probability: Sequence[Sequence[float]],
    sensors: Sequence[InspectionSensor],
    chance_limit: float,
) -> PandoraFrontierResult:
    """Optimize sequential inspections and terminal placement under shared risk.

    Matrices are indexed ``[world][action]``. Each sensor likelihood is indexed
    ``[outcome][world]``. Sensors are conditionally independent given the
    finite latent world, can be inspected at most once, and reveal an outcome
    before the terminal deployment. Costs include deployment expenditure and
    inspection fees; violation entries are conditional probabilities.

    The returned ``frontier`` contains all nondominated deterministic policy
    signatures. ``deterministic`` is the least-cost frontier policy satisfying
    the root chance limit, or ``None`` if no deterministic policy is feasible.
    ``randomized_*`` optimizes a root lottery over deterministic policies,
    which enforces the same single ex-ante risk constraint in expectation over
    the policy lottery. It is deliberately returned as a separate policy
    class; it is not mixed into the deterministic result.
    """
    p0, costs, risks, likelihoods = _validate(
        prior, actions, operating_cost, violation_probability, sensors, chance_limit
    )
    n_worlds = len(p0)
    n_sensors = len(sensors)
    expanded = 0
    max_frontier = 0

    def posterior(observed: tuple[tuple[int, int], ...]) -> tuple[float, ...]:
        joint = list(p0)
        for sensor_index, outcome_index in observed:
            row = likelihoods[sensor_index][outcome_index]
            joint = [joint[z] * row[z] for z in range(n_worlds)]
        total = math.fsum(joint)
        if total <= 0:
            return tuple(0.0 for _ in joint)
        return tuple(x / total for x in joint)

    @lru_cache(maxsize=None)
    def visit(observed: tuple[tuple[int, int], ...],
              remaining: tuple[int, ...]) -> tuple[PolicySignature, ...]:
        nonlocal expanded, max_frontier
        expanded += 1
        belief = posterior(observed)
        candidates: list[PolicySignature] = []
        for a in range(len(actions)):
            c = math.fsum(belief[z] * costs[z][a] for z in range(n_worlds))
            v = math.fsum(belief[z] * risks[z][a] for z in range(n_worlds))
            candidates.append(PolicySignature(c, v, (0, a)))

        for sensor_index in remaining:
            sensor = sensors[sensor_index]
            branch_options: list[tuple[int, float, tuple[PolicySignature, ...]]] = []
            for outcome_index, row in enumerate(likelihoods[sensor_index]):
                probability = math.fsum(belief[z] * row[z] for z in range(n_worlds))
                if probability <= 0:
                    continue
                child_observed = tuple(sorted((*observed, (sensor_index, outcome_index))))
                child_remaining = tuple(i for i in remaining if i != sensor_index)
                child_frontier = visit(child_observed, child_remaining)
                branch_options.append((outcome_index, probability, child_frontier))

            # Combine one continuation per observation branch. Pruning after
            # each branch is safe because all later branch weights are >= 0.
            partial = [(0.0, 0.0, ())]
            for outcome_index, probability, child_frontier in branch_options:
                expanded_partial = []
                for partial_cost, partial_risk, branch_policies in partial:
                    for child in child_frontier:
                        expanded_partial.append((
                            partial_cost + probability * child.expected_cost,
                            partial_risk + probability * child.violation_probability,
                            (*branch_policies, (outcome_index, child.policy)),
                        ))
                partial_signatures = [
                    PolicySignature(c, v, (1, sensor_index, policy_branches))
                    for c, v, policy_branches in expanded_partial
                ]
                pruned = _pareto(partial_signatures)
                partial = [(s.expected_cost, s.violation_probability, s.policy[2])
                           for s in pruned]
            for c, v, branch_policies in partial:
                candidates.append(PolicySignature(
                    sensor.cost + c,
                    v,
                    (1, sensor_index, branch_policies),
                ))

        result = _pareto(candidates)
        max_frontier = max(max_frontier, len(result))
        return result

    frontier = visit((), tuple(range(n_sensors)))
    feasible = [s for s in frontier
                if s.violation_probability <= chance_limit + 1e-12]
    deterministic = min(feasible, key=lambda s: (s.expected_cost,
                                                   s.violation_probability,
                                                   repr(s.policy)), default=None)

    # A randomized finite policy can be represented by a lottery over
    # deterministic policy trees (perfect recall). The optimum on the
    # one-dimensional cost/risk frontier uses at most two trees.
    random_candidates: list[tuple[float, float, tuple[tuple[float, tuple], ...]]] = []
    for signature in feasible:
        random_candidates.append((signature.expected_cost,
                                  signature.violation_probability,
                                  ((1.0, signature.policy),)))
    for i, left in enumerate(frontier):
        for right in frontier[i + 1:]:
            v0, v1 = left.violation_probability, right.violation_probability
            if (v0 - chance_limit) * (v1 - chance_limit) >= 0 or v0 == v1:
                continue
            weight_left = (v1 - chance_limit) / (v1 - v0)
            weight_right = 1.0 - weight_left
            if not 0.0 <= weight_left <= 1.0:
                continue
            c = weight_left * left.expected_cost + weight_right * right.expected_cost
            v = weight_left * v0 + weight_right * v1
            if v <= chance_limit + 1e-12:
                random_candidates.append((c, v, ((weight_left, left.policy),
                                                 (weight_right, right.policy))))
    randomized = min(random_candidates, key=lambda item: (item[0], item[1]), default=None)
    return PandoraFrontierResult(
        frontier=frontier,
        deterministic=deterministic,
        randomized_cost=None if randomized is None else randomized[0],
        randomized_violation_probability=None if randomized is None else randomized[1],
        randomized_policy_mixture=() if randomized is None else randomized[2],
        expanded_information_states=expanded,
        max_frontier_size=max_frontier,
    )


def solve_recurrent_pandora_frontier(
    prior: Sequence[float],
    transition: Sequence[Sequence[float]],
    actions: Sequence[Hashable],
    operating_cost: Sequence[Sequence[float]],
    violation_probability: Sequence[Sequence[float]],
    sensors: Sequence[InspectionSensor],
    horizon: int,
    chance_limit: float,
    switching_cost: Sequence[Sequence[float]] | None = None,
    previous_action: int | None = None,
) -> RecurrentPandoraResult:
    """Optimize recurrent inspection and deployment with one shared risk budget.

    One optional sensor may be purchased at each epoch; the same sensor may be
    purchased again later, paying its fee each time. Sensors observe the current
    latent state before placement, and the binary SLO event is observed after
    placement. Future decisions may condition on both observations (perfect
    recall). The exogenous infrastructure state then transitions according to
    ``transition``. The risk metric is the probability of at least one SLO
    violation during the horizon, assuming the current violation event and
    next-state transition are conditionally independent given current state and
    selected action.

    ``operating_cost`` and ``violation_probability`` are indexed
    ``[state][action]``. The chance constraint is imposed once under the root
    prior over the complete policy, not separately in each signal branch or
    period. Frontier pruning is componentwise in state-conditional cumulative
    cost and probability of any future violation. The recurrence is exact for
    the finite model in real arithmetic; its worst-case frontier is
    exponential.
    """
    p0, costs, risks, likelihoods = _validate(
        prior, actions, operating_cost, violation_probability, sensors, chance_limit
    )
    n_states, n_actions = len(p0), len(actions)
    trans = tuple(tuple(float(x) for x in row) for row in transition)
    if (len(trans) != n_states or any(len(row) != n_states for row in trans)
            or any(not math.isfinite(x) or x < 0 for row in trans for x in row)
            or any(not math.isclose(math.fsum(row), 1.0, rel_tol=1e-10, abs_tol=1e-12)
                   for row in trans)):
        raise ValueError("transition must be a row-stochastic state matrix")
    if (not isinstance(horizon, int) or isinstance(horizon, bool) or horizon < 1):
        raise ValueError("horizon must be a positive integer")
    switches = (tuple(tuple(0.0 for _ in range(n_actions)) for _ in range(n_actions))
                if switching_cost is None
                else tuple(tuple(float(x) for x in row) for row in switching_cost))
    if (len(switches) != n_actions or any(len(row) != n_actions for row in switches)
            or any(not math.isfinite(x) or x < 0 for row in switches for x in row)
            or any(not math.isclose(switches[a][a], 0.0, abs_tol=1e-12)
                   for a in range(n_actions))):
        raise ValueError("switching costs must be a finite nonnegative square action matrix with zero diagonal")
    if previous_action is not None and not 0 <= previous_action < n_actions:
        raise ValueError("previous_action is outside action range")
    switching_is_zero = not any(x > 0 for row in switches for x in row)
    if switching_is_zero:
        # Previous placement is not a sufficient-state variable when changing
        # actions has no cost; canonicalizing it avoids A identical subproblems.
        previous_action = None

    def pareto(items: Sequence[RecurrentPolicySignature]):
        if not items:
            return ()
        matrix = np.asarray([x.cost_by_state + x.violation_by_state for x in items],
                            dtype=np.float64)
        labels = [repr(x.policy) for x in items]
        keep = []
        order = sorted(range(len(items)), key=lambda index: labels[index])
        rank = np.empty(len(items), dtype=np.int64)
        rank[np.asarray(order, dtype=np.int64)] = np.arange(len(items), dtype=np.int64)
        # Compare one candidate against a contiguous numeric matrix at a time:
        # O(N^2 d) arithmetic, O(N d) working memory, without Python's nested
        # pairwise loop or an N-by-N-by-d allocation.
        for i in order:
            candidate = matrix[i]
            tolerance = 1e-14 + 1e-12 * np.maximum(np.abs(matrix), np.abs(candidate))
            no_worse = np.all(matrix <= candidate + tolerance, axis=1)
            strictly_better = np.any(matrix < candidate - tolerance, axis=1)
            equivalent = no_worse & np.all(matrix >= candidate - tolerance, axis=1)
            tie_better = equivalent & (rank < rank[i])
            dominated = no_worse & (strictly_better | (equivalent & tie_better))
            dominated[i] = False
            if not dominated.any():
                keep.append(items[i])
        return tuple(keep)

    expanded = 0
    max_frontier = 0

    @lru_cache(maxsize=None)
    def visit(remaining: int, previous: int | None, failed_before: bool):
        nonlocal expanded, max_frontier
        expanded += 1
        if remaining == 0:
            return (RecurrentPolicySignature((0.0,) * n_states,
                                             ((1.0 if failed_before else 0.0),) * n_states,
                                             (2,)),)
        candidates: list[RecurrentPolicySignature] = []
        # No-inspection option and each paid sensor are alternative first
        # actions. At each observation branch, the placement may depend on the
        # sensor result; its future continuation may separately depend on the
        # observed SLO outcome.
        for sensor_index in (None, *range(len(sensors))):
            if sensor_index is None:
                outcome_likelihoods = ((1.0,) * n_states,)
                fee = 0.0
            else:
                outcome_likelihoods = likelihoods[sensor_index]
                fee = sensors[sensor_index].cost

            options_by_outcome = []
            for outcome_index, obs_likelihood in enumerate(outcome_likelihoods):
                options: list[tuple[tuple[float, ...], tuple[float, ...], tuple]] = []
                if not any(x > 0 for x in obs_likelihood):
                    continue
                for action in range(n_actions):
                    switch_fee = 0.0 if previous is None else switches[previous][action]
                    next_previous = None if switching_is_zero else action
                    no_failure = visit(remaining - 1, next_previous, failed_before)
                    failure = visit(remaining - 1, next_previous, True)
                    for child_no, child_yes in itertools.product(no_failure, failure):
                        total_cost = []
                        total_risk = []
                        for z in range(n_states):
                            expected_cost = costs[z][action] + switch_fee
                            expected_risk = 0.0
                            for event_failed, probability in (
                                (False, 1.0 - risks[z][action]),
                                (True, risks[z][action]),
                            ):
                                child = child_yes if event_failed else child_no
                                expected_cost += probability * math.fsum(
                                    trans[z][zp] * child.cost_by_state[zp]
                                    for zp in range(n_states)
                                )
                                expected_risk += probability * math.fsum(
                                    trans[z][zp] * child.violation_by_state[zp]
                                    for zp in range(n_states)
                                )
                            total_cost.append(expected_cost)
                            total_risk.append(expected_risk)
                        # Each action is followed by an observable binary SLO
                        # event; distinct event branches may use distinct
                        # continuation trees.
                        policy = (0, action,
                                  ((0, child_no.policy), (1, child_yes.policy)))
                        options.append((tuple(total_cost), tuple(total_risk), policy))
                # Safe observation-weighted continuation dominance: for a
                # fixed outcome y, only states with L(y|z)>0 reach this branch.
                # Weight each branch signature by that likelihood and Pareto
                # prune before combining outcome trees. A dominated weighted
                # continuation can be replaced without increasing either
                # current-state cost or violation mass in any parent state.
                weighted_options = pareto([
                    RecurrentPolicySignature(
                        tuple(obs_likelihood[z] * option_cost[z]
                              for z in range(n_states)),
                        tuple(obs_likelihood[z] * option_risk[z]
                              for z in range(n_states)),
                        option_policy,
                    )
                    for option_cost, option_risk, option_policy in options
                ])
                options_by_outcome.append((outcome_index, tuple(obs_likelihood),
                                           tuple((x.cost_by_state, x.violation_by_state,
                                                  x.policy) for x in weighted_options)))

            partial = [((0.0,) * n_states, (0.0,) * n_states, ())]
            for outcome_index, obs_likelihood, options in options_by_outcome:
                expanded_partial = []
                for partial_cost, partial_risk, branches in partial:
                    for option_cost, option_risk, child_policy in options:
                        new_cost = tuple(partial_cost[z] + option_cost[z]
                                         for z in range(n_states))
                        new_risk = tuple(partial_risk[z] + option_risk[z]
                                         for z in range(n_states))
                        expanded_partial.append((new_cost, new_risk,
                                                 (*branches, (outcome_index, child_policy))))
                partial_signatures = [RecurrentPolicySignature(c, r, policy)
                                      for c, r, policy in expanded_partial]
                partial = [(x.cost_by_state, x.violation_by_state, x.policy)
                           for x in pareto(partial_signatures)]

            for c, r, branches in partial:
                if sensor_index is None:
                    # The no-signal case has one unit-likelihood branch, whose
                    # action and future policy directly define the policy tree.
                    branch_policy = branches[0][1]
                    policy = branch_policy
                else:
                    policy = (1, sensor_index, branches)
                candidates.append(RecurrentPolicySignature(
                    tuple(fee + x for x in c), r, policy
                ))

        result = pareto(candidates)
        max_frontier = max(max_frontier, len(result))
        return result

    frontier = visit(horizon, previous_action, False)
    cost_values = [math.fsum(p0[z] * x.cost_by_state[z] for z in range(n_states))
                   for x in frontier]
    risk_values = [math.fsum(p0[z] * x.violation_by_state[z] for z in range(n_states))
                   for x in frontier]
    feasible = [i for i, risk in enumerate(risk_values)
                if risk <= chance_limit + 1e-12]
    det_i = min(feasible, key=lambda i: (cost_values[i], risk_values[i]), default=None)

    randomized_candidates = []
    for i in feasible:
        randomized_candidates.append((cost_values[i], risk_values[i],
                                      ((1.0, frontier[i].policy),)))
    for i in range(len(frontier)):
        for j in range(i + 1, len(frontier)):
            r0, r1 = risk_values[i], risk_values[j]
            if (r0 - chance_limit) * (r1 - chance_limit) >= 0 or r0 == r1:
                continue
            w0 = (r1 - chance_limit) / (r1 - r0)
            w1 = 1.0 - w0
            if 0 <= w0 <= 1:
                risk = w0 * r0 + w1 * r1
                if risk <= chance_limit + 1e-12:
                    randomized_candidates.append((w0 * cost_values[i] + w1 * cost_values[j],
                                                  risk, ((w0, frontier[i].policy),
                                                         (w1, frontier[j].policy))))
    randomized = min(randomized_candidates,
                     key=lambda x: (x[0], x[1]), default=None)
    return RecurrentPandoraResult(
        frontier=frontier,
        deterministic=None if det_i is None else frontier[det_i],
        deterministic_expected_cost=None if det_i is None else cost_values[det_i],
        deterministic_violation_probability=None if det_i is None else risk_values[det_i],
        randomized_expected_cost=None if randomized is None else randomized[0],
        randomized_violation_probability=None if randomized is None else randomized[1],
        randomized_policy_mixture=() if randomized is None else randomized[2],
        expanded_states=expanded,
        max_frontier_size=max_frontier,
    )
