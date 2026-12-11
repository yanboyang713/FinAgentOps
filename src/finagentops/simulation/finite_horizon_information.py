"""Exact finite-horizon decision benchmark for noisy infrastructure inspection.

This is a small-instance belief-state dynamic program, not a scalable policy.
At each epoch the decision maker can operate without a new observation or pay
for one sensor, then select one deployment action. The latent state transitions
between epochs. A signal updates the current belief by Bayes' rule before the
action; the updated belief is propagated through the Markov transition for the
next epoch. Operating costs include switching costs and may represent any
placement-dependent cost/SLO penalty supplied by the caller.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Sequence

import numpy as np


def _strictly_better(candidate: float, incumbent: float) -> bool:
    """Compare values with relative roundoff tolerance at any cost scale."""
    if not candidate < incumbent:
        return False
    return incumbent - candidate > 1e-12 * max(abs(candidate), abs(incumbent))


@dataclass(frozen=True)
class Sensor:
    """Finite observation model; likelihood[y, state] = P(y | state)."""

    name: str
    cost: float
    likelihood: tuple[tuple[float, ...], ...]


@dataclass(frozen=True)
class Decision:
    """Optimal current choice and its Bellman value for one belief state."""

    value: float
    inspect: str | None
    action: int | None
    expected_inspections: float
    expected_switches: float
    probability_any_switch: float


def _validate(
    prior: Sequence[float], transition: Sequence[Sequence[float]],
    costs: Sequence[Sequence[float]], switching: Sequence[Sequence[float]],
    sensors: Sequence[Sensor], horizon: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    b, p, c, k = map(lambda x: np.asarray(x, dtype=float), (prior, transition, costs, switching))
    if b.ndim != 1 or p.shape != (len(b), len(b)):
        raise ValueError("transition must be square and match prior states")
    if c.ndim != 2 or c.shape[0] == 0 or c.shape[1] != len(b):
        raise ValueError("costs must have shape (actions, states)")
    if k.shape != (c.shape[0], c.shape[0]):
        raise ValueError("switching must be square and match actions")
    if (not isinstance(horizon, (int, np.integer))
            or isinstance(horizon, (bool, np.bool_)) or horizon < 1):
        raise ValueError("horizon must be a positive integer")
    if (b < 0).any() or not np.isclose(b.sum(), 1):
        raise ValueError("prior must be a probability vector")
    if (p < 0).any() or not np.allclose(p.sum(axis=1), 1):
        raise ValueError("transition rows must be probability vectors")
    if not np.isfinite(c).all() or not np.isfinite(k).all() or (k < 0).any():
        raise ValueError("costs must be finite and switching costs nonnegative")
    if not np.allclose(np.diag(k), 0.0):
        raise ValueError("switching cost diagonal must be zero")
    for sensor in sensors:
        q = np.asarray(sensor.likelihood, dtype=float)
        if (not np.isfinite(sensor.cost) or sensor.cost < 0
                or q.ndim != 2 or q.shape[0] == 0 or q.shape[1] != len(b)):
            raise ValueError(f"invalid sensor {sensor.name!r}")
        if (q < 0).any() or not np.allclose(q.sum(axis=0), 1):
            raise ValueError(f"sensor likelihood columns must sum to one: {sensor.name}")
    return b, p, c, k


def solve_finite_horizon(
    prior: Sequence[float],
    transition: Sequence[Sequence[float]],
    operating_cost: Sequence[Sequence[float]],
    sensors: Sequence[Sensor],
    horizon: int,
    switching_cost: Sequence[Sequence[float]] | None = None,
    previous_action: int | None = None,
) -> Decision:
    """Solve exactly by recursion over the reachable finite belief tree.

    ``operating_cost[a][z]`` is expected per-epoch cost conditional on latent
    state ``z`` and action ``a``. Sensor cost is charged when purchased. At
    each epoch at most one sensor may be acquired. An observation is current
    state information and cannot reveal the next transition noise.
    """
    n_actions = len(operating_cost)
    switch = switching_cost if switching_cost is not None else np.zeros((n_actions, n_actions))
    initial, trans, costs, switches = _validate(
        prior, transition, operating_cost, switch, sensors, horizon
    )
    if previous_action is not None and not 0 <= previous_action < n_actions:
        raise ValueError("previous_action is outside action range")

    def act(t: int, belief: np.ndarray, previous: int | None) -> tuple[float, int, float, float, float]:
        """Choose the current action accounting for the entire remaining horizon."""
        best: tuple[float, int, float, float, float] | None = None
        for action in range(costs.shape[0]):
            immediate = float(belief @ costs[action])
            changed = float(previous is not None and action != previous)
            if previous is not None:
                immediate += switches[previous, action]
            future = value(t + 1, tuple(_propagate(belief, trans)), action) if t < horizon else (0.0, None, 0, 0.0, 0.0, 0.0)
            candidate = (immediate + future[0], action, future[3], changed + future[4], 1.0 if changed else future[5])
            if best is None or _strictly_better(candidate[0], best[0]):
                best = candidate
        assert best is not None
        return best

    @lru_cache(maxsize=None)
    def value(t: int, belief_key: tuple[float, ...], previous: int | None) -> tuple[float, str | None, int | None, float, float, float]:
        belief = np.asarray(belief_key, dtype=float)
        no_info = act(t, belief, previous)
        best = no_info[0]
        best_sensor: str | None = None
        best_action = no_info[1]
        best_inspections = no_info[2]
        best_switches = no_info[3]
        best_any_switch = no_info[4]
        for sensor in sensors:
            likelihood = np.asarray(sensor.likelihood, dtype=float)
            expected = sensor.cost
            expected_inspections = 1.0
            expected_switches = 0.0
            probability_any_switch = 0.0
            signal_actions: list[tuple[float, int]] = []
            for column in likelihood:
                unnormalized = belief * column
                probability = float(unnormalized.sum())
                if probability <= 0:
                    continue
                posterior = unnormalized / probability
                branch = act(t, posterior, previous)
                expected += probability * branch[0]
                expected_inspections += probability * branch[2]
                expected_switches += probability * branch[3]
                probability_any_switch += probability * branch[4]
                signal_actions.append((probability, branch[1]))
            if _strictly_better(expected, best):
                distinct_actions = {action for _, action in signal_actions}
                best, best_sensor = expected, sensor.name
                best_action = next(iter(distinct_actions)) if len(distinct_actions) == 1 else None
                best_inspections, best_switches = expected_inspections, expected_switches
                best_any_switch = probability_any_switch
        return best, best_sensor, best_action, best_inspections, best_switches, best_any_switch

    objective = value(1, tuple(float(x) for x in initial), previous_action)
    return Decision(value=objective[0], inspect=objective[1], action=objective[2],
                    expected_inspections=objective[3], expected_switches=objective[4],
                    probability_any_switch=objective[5])


def solve_myopic_inspection(
    prior: Sequence[float],
    transition: Sequence[Sequence[float]],
    operating_cost: Sequence[Sequence[float]],
    sensors: Sequence[Sensor],
    horizon: int,
    switching_cost: Sequence[Sequence[float]] | None = None,
    previous_action: int | None = None,
    *,
    optimize_actions_for_continuation: bool = False,
) -> Decision:
    """Evaluate a deterministic receding-horizon, immediate-VOI inspection policy.

    At each belief, the policy compares each sensor's one-epoch gross expected
    cost reduction against its fee, ignoring continuation value. By default it
    also chooses the current-cost action myopically. If
    ``optimize_actions_for_continuation`` is true, it instead chooses the
    current action that minimizes immediate plus downstream cost under the
    same myopic-sensor policy. This ablation isolates sensor lookahead while
    retaining action lookahead. Both variants are exactly evaluated over the
    finite Markov horizon; neither is an optimality claim.
    """
    n_actions = len(operating_cost)
    switch = switching_cost if switching_cost is not None else np.zeros((n_actions, n_actions))
    initial, trans, costs, switches = _validate(
        prior, transition, operating_cost, switch, sensors, horizon
    )
    if previous_action is not None and not 0 <= previous_action < n_actions:
        raise ValueError("previous_action is outside action range")

    def immediate(belief: np.ndarray, previous: int | None) -> np.ndarray:
        values = belief @ costs.T
        if previous is not None:
            values = values + switches[previous]
        return values

    def sensor_choice(belief: np.ndarray, previous: int | None) -> int | None:
        base = float(np.min(immediate(belief, previous)))
        best_net = 0.0
        selected = None
        for index, sensor in enumerate(sensors):
            likelihood = np.asarray(sensor.likelihood, dtype=float)
            informed_cost = 0.0
            for row in likelihood:
                joint = belief * row
                probability = float(joint.sum())
                if probability <= 0:
                    continue
                posterior = joint / probability
                informed_cost += probability * float(np.min(immediate(posterior, previous)))
            net = base - informed_cost - sensor.cost
            if _strictly_better(best_net, net):
                best_net, selected = net, index
        return selected

    @lru_cache(maxsize=None)
    def evaluate(t: int, belief_key: tuple[float, ...], previous: int | None
                 ) -> tuple[float, str | None, int | None, float, float, float]:
        belief = np.asarray(belief_key, dtype=float)
        sensor_index = sensor_choice(belief, previous)
        if sensor_index is None:
            branches = [(1.0, belief)]
            fee, sensor_name = 0.0, None
        else:
            sensor = sensors[sensor_index]
            fee, sensor_name = sensor.cost, sensor.name
            branches = []
            for row in np.asarray(sensor.likelihood, dtype=float):
                joint = belief * row
                probability = float(joint.sum())
                if probability > 0:
                    branches.append((probability, joint / probability))

        total = fee
        root_actions: set[int] = set()
        expected_inspections = float(sensor_index is not None)
        expected_switches = 0.0
        probability_any_switch = 0.0
        for probability, posterior in branches:
            action_candidates = range(costs.shape[0]) if optimize_actions_for_continuation else (
                int(np.argmin(immediate(posterior, previous))),
            )
            candidates = []
            for candidate_action in action_candidates:
                candidate_immediate = float(posterior @ costs[candidate_action])
                if previous is not None:
                    candidate_immediate += switches[previous, candidate_action]
                candidate_future = None
                if t < horizon:
                    next_belief = _propagate(posterior, trans)
                    candidate_future = evaluate(t + 1, tuple(next_belief), candidate_action)
                candidate_total = candidate_immediate + (candidate_future[0] if candidate_future else 0.0)
                candidates.append((candidate_total, candidate_action, candidate_immediate, candidate_future))
            _, action, immediate_cost, future = min(candidates, key=lambda item: item[0])
            action = int(action)
            root_actions.add(action)
            changed = float(previous is not None and action != previous)
            branch_cost = immediate_cost
            branch_inspections = 0.0
            branch_switches = changed
            branch_any_switch = float(changed)
            if future is not None:
                branch_cost += future[0]
                branch_inspections += future[3]
                branch_switches += future[4]
                if not changed:
                    branch_any_switch = future[5]
            total += probability * branch_cost
            expected_inspections += probability * branch_inspections
            expected_switches += probability * branch_switches
            probability_any_switch += probability * branch_any_switch
        action = next(iter(root_actions)) if len(root_actions) == 1 else None
        return (total, sensor_name, action, expected_inspections,
                expected_switches, probability_any_switch)

    result = evaluate(1, tuple(float(x) for x in initial), previous_action)
    return Decision(value=result[0], inspect=result[1], action=result[2],
                    expected_inspections=result[3], expected_switches=result[4],
                    probability_any_switch=result[5])


def _propagate(belief: np.ndarray, transition: np.ndarray) -> np.ndarray:
    """Propagate and renormalize a belief through a row-stochastic kernel."""
    next_belief = belief @ transition
    mass = float(next_belief.sum())
    if mass <= 0:
        raise ValueError("transition produced zero probability mass")
    return next_belief / mass


def solve_no_inspection(
    prior: Sequence[float], transition: Sequence[Sequence[float]],
    operating_cost: Sequence[Sequence[float]], horizon: int,
    switching_cost: Sequence[Sequence[float]] | None = None,
    previous_action: int | None = None,
) -> float:
    """Exact no-observation baseline, retaining the same action/switching model."""
    return solve_finite_horizon(
        prior, transition, operating_cost, (), horizon, switching_cost, previous_action
    ).value


def solve_perfect_current_observation(
    prior: Sequence[float], transition: Sequence[Sequence[float]],
    operating_cost: Sequence[Sequence[float]], horizon: int,
    switching_cost: Sequence[Sequence[float]] | None = None,
    previous_action: int | None = None,
) -> float:
    """Value with free observation of current latent state before each action."""
    n_states = len(prior)
    perfect = Sensor("perfect", 0.0, tuple(tuple(float(y == z) for z in range(n_states)) for y in range(n_states)))
    return solve_finite_horizon(
        prior, transition, operating_cost, (perfect,), horizon, switching_cost,
        previous_action,
    ).value


def stale_information_voi_upper_bounds(
    prior: Sequence[float],
    transition: Sequence[Sequence[float]],
    operating_cost: Sequence[Sequence[float]],
    sensor: Sensor,
    epochs: int,
) -> tuple[float, ...]:
    """Bound the one-decision gross VOI of one old signal at future epochs.

    This is a mathematical bound for a restricted diagnostic: state evolution
    is exogenous, the same risk-neutral one-period action-cost table is used at
    each lag, and there are no intermediate observations, switching/
    provisioning charges, or execution feedback. For multiple uses, decisions
    must be separable and must not change later state evolution. If ``delta``
    is the Dobrushin contraction coefficient of the Markov kernel, the
    returned bound at lag t is ``R * B * delta**t``, where R is the largest
    within-action state-cost
    range and B is the signal's expected posterior total-variation distance
    from the prior. See the research note for the proof and limitations.
    """
    if (not isinstance(epochs, (int, np.integer))
            or isinstance(epochs, (bool, np.bool_)) or epochs < 1):
        raise ValueError("epochs must be a positive integer")
    n_actions = len(operating_cost)
    b, p, costs, _ = _validate(
        prior, transition, operating_cost,
        np.zeros((n_actions, n_actions)), (sensor,), 1,
    )
    likelihood = np.asarray(sensor.likelihood, dtype=float)
    expected_posterior_distance = 0.0
    for row in likelihood:
        joint = b * row
        probability = float(joint.sum())
        if probability > 0:
            posterior = joint / probability
            expected_posterior_distance += probability * 0.5 * float(
                np.abs(posterior - b).sum()
            )
    contraction = max(
        0.5 * float(np.abs(p[left] - p[right]).sum())
        for left in range(len(b)) for right in range(len(b))
    )
    cost_span = max(float(row.max() - row.min()) for row in costs)
    return tuple(
        cost_span * expected_posterior_distance * contraction**lag
        for lag in range(epochs)
    )
