"""Lagrangian price search for recurrent Pandora-style inspection policies.

The solver scalarizes expected expenditure and the probability of any
within-horizon SLO violation, solves the resulting finite partially observed
decision problem, and searches the risk price. A root lottery between two
deterministic policies can enforce one shared ex-ante risk budget. The method
avoids materializing the full cost/risk policy frontier, but still has
worst-case exponential belief-history complexity.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
from typing import Hashable, Sequence

from finagentops.simulation.pandora_frontier import InspectionSensor


@dataclass(frozen=True)
class ScalarPolicyValue:
    scalarized_value: float
    expected_cost: float
    inspection_cost: float
    violation_probability: float
    policy: tuple


@dataclass(frozen=True)
class PandoraPriceSearchResult:
    feasible: bool
    expected_cost: float | None
    inspection_cost: float | None
    violation_probability: float | None
    policy_mixture: tuple[tuple[float, tuple], ...]
    dual_lower_bound: float | None
    duality_gap: float | None
    risk_price: float | None
    iterations: int
    belief_states_evaluated: int
    scalar_policy_values: tuple[ScalarPolicyValue, ...]
    original_action_count: int = 0
    retained_action_count: int = 0


def _map_policy_actions(policy: tuple, action_map: tuple[int, ...]) -> tuple:
    """Translate a reduced solver policy back to the caller's action indices."""
    tag = policy[0]
    if tag == 2:
        return policy
    if tag == 1:
        _, sensor_index, branches = policy
        return (1, sensor_index,
                tuple((outcome, _map_policy_actions(child, action_map))
                      for outcome, child in branches))
    if tag == 0:
        _, action, event_branches = policy
        return (0, action_map[action],
                tuple((event, _map_policy_actions(child, action_map))
                      for event, child in event_branches))
    raise ValueError(f"unknown policy node {tag}")


def _nondominated_action_indices(costs, risks) -> tuple[int, ...]:
    """Return actions dominated in cost with an identical outcome channel.

    The observed per-epoch SLO event is itself an information channel. An action
    with a different state-conditional violation vector cannot generally be
    removed, even if it is both more expensive and riskier, because its outcome
    may reveal infrastructure state for future decisions. This narrower rule
    requires zero switching costs and exact equality of the violation vector.
    Under those conditions, replacing an action by a statewise cheaper action
    preserves both its observation likelihood and the exogenous transition.
    """
    count = len(costs[0])
    keep = []
    for candidate in range(count):
        dominated = False
        for other in range(count):
            if candidate == other:
                continue
            same_outcome_channel = all(
                risks[z][other] == risks[z][candidate]
                for z in range(len(costs))
            )
            no_more_expensive = all(
                costs[z][other] <= costs[z][candidate]
                for z in range(len(costs))
            )
            strict = any(costs[z][other] < costs[z][candidate]
                         for z in range(len(costs)))
            duplicate_predecessor = (
                other < candidate
                and same_outcome_channel
                and all(costs[z][other] == costs[z][candidate]
                        and risks[z][other] == risks[z][candidate]
                        for z in range(len(costs)))
            )
            if same_outcome_channel and no_more_expensive \
                    and (strict or duplicate_predecessor):
                dominated = True
                break
        if not dominated:
            keep.append(candidate)
    return tuple(keep)


def solve_lagrangian_policy(
    prior: Sequence[float],
    transition: Sequence[Sequence[float]],
    actions: Sequence[Hashable],
    operating_cost: Sequence[Sequence[float]],
    violation_probability: Sequence[Sequence[float]],
    sensors: Sequence[InspectionSensor],
    horizon: int,
    risk_price: float,
    switching_cost: Sequence[Sequence[float]] | None = None,
    previous_action: int | None = None,
) -> tuple[ScalarPolicyValue, int]:
    """Find a minimum ``E[cost] + risk_price * P(any SLO violation)`` policy.

    At each epoch, at most one sensor may be purchased; sensors can be
    reinspected in later epochs at the same fee. A per-workflow violation is
    observed after each placement. That observation updates the infrastructure
    belief and the controller remembers whether any previous violation has
    occurred. The infrastructure transition is exogenous and conditionally
    independent of the current violation given state/action.
    """
    n_actions = len(actions)
    switches_in = (switching_cost if switching_cost is not None
                   else tuple(tuple(0.0 for _ in range(n_actions))
                              for _ in range(n_actions)))
    prior_array = tuple(float(x) for x in prior)
    if (not prior_array or any(not math.isfinite(x) or x < 0 for x in prior_array)
            or math.fsum(prior_array) <= 0):
        raise ValueError("prior must be a nonempty finite nonnegative vector with positive mass")
    prior_mass = math.fsum(prior_array)
    prior_array = tuple(x / prior_mass for x in prior_array)
    n_states = len(prior_array)
    transition_array = tuple(tuple(float(x) for x in row) for row in transition)
    if (len(transition_array) != n_states
            or any(len(row) != n_states for row in transition_array)
            or any(not math.isfinite(x) or x < 0 for row in transition_array for x in row)
            or any(not math.isclose(math.fsum(row), 1.0, rel_tol=1e-10, abs_tol=1e-12)
                   for row in transition_array)):
        raise ValueError("transition must be a row-stochastic [state][next_state] matrix")
    if (not actions or len(set(actions)) != len(actions)
            or len(operating_cost) != n_states
            or any(len(row) != len(actions) for row in operating_cost)):
        raise ValueError("operating_cost must be [state][action] with nonempty unique actions")
    costs = tuple(tuple(float(x) for x in row) for row in operating_cost)
    if any(not math.isfinite(x) for row in costs for x in row):
        raise ValueError("operating costs must be finite")
    if (len(switches_in) != len(actions)
            or any(len(row) != len(actions) for row in switches_in)):
        raise ValueError("switching_cost must be [previous_action][action]")
    trans_costs = tuple(tuple(float(x) for x in row) for row in switches_in)
    if any(not math.isfinite(x) or x < 0 for row in trans_costs for x in row):
        raise ValueError("switching costs must be finite and nonnegative")
    sensors_likelihood = []
    if len({sensor.name for sensor in sensors}) != len(sensors):
        raise ValueError("sensor names must be unique")
    for sensor in sensors:
        likelihood = tuple(tuple(float(x) for x in row) for row in sensor.likelihood)
        if (not sensor.name or not math.isfinite(sensor.cost) or sensor.cost < 0
                or not likelihood or any(len(row) != n_states for row in likelihood)
                or any(not math.isfinite(x) or x < 0
                       for row in likelihood for x in row)
                or any(not math.isclose(math.fsum(likelihood[y][z]
                                                  for y in range(len(likelihood))),
                                        1.0, rel_tol=1e-10, abs_tol=1e-12)
                       for z in range(n_states))):
            raise ValueError(f"invalid likelihood model or cost for sensor {sensor.name!r}")
        sensors_likelihood.append(likelihood)
    sensors_likelihood = tuple(sensors_likelihood)
    risks = tuple(tuple(float(x) for x in row) for row in violation_probability)
    if (len(risks) != n_states or any(len(row) != n_actions for row in risks)
            or any(not math.isfinite(x) or x < 0 or x > 1
                   for row in risks for x in row)):
        raise ValueError("violation_probability must be a [state][action] matrix in [0,1]")
    if (not isinstance(horizon, int) or isinstance(horizon, bool) or horizon < 1
            or not math.isfinite(risk_price) or risk_price < 0):
        raise ValueError("horizon must be positive and risk_price finite/nonnegative")
    if previous_action is not None and not 0 <= previous_action < n_actions:
        raise ValueError("previous_action is outside action range")
    switches = trans_costs
    sensor_models = sensors_likelihood
    evaluated = 0

    def propagate_after_outcome(belief: tuple[float, ...], action: int,
                                failed: bool) -> tuple[float, tuple[float, ...]]:
        joint = [0.0] * n_states
        for z in range(n_states):
            outcome_prob = risks[z][action] if failed else 1.0 - risks[z][action]
            for zp in range(n_states):
                joint[zp] += (belief[z] * outcome_prob * transition_array[z][zp])
        probability = math.fsum(joint)
        if probability <= 0:
            return 0.0, (0.0,) * n_states
        return probability, tuple(x / probability for x in joint)

    def prefer(candidate: ScalarPolicyValue, incumbent: ScalarPolicyValue | None) -> bool:
        if incumbent is None:
            return True
        tol = 1e-12 * max(abs(candidate.scalarized_value),
                          abs(incumbent.scalarized_value), 1e-30)
        if candidate.scalarized_value < incumbent.scalarized_value - tol:
            return True
        if abs(candidate.scalarized_value - incumbent.scalarized_value) <= tol:
            return (candidate.violation_probability, candidate.expected_cost,
                    repr(candidate.policy)) < (
                        incumbent.violation_probability, incumbent.expected_cost,
                        repr(incumbent.policy))
        return False

    @lru_cache(maxsize=None)
    def value(remaining: int, belief: tuple[float, ...], failed_before: bool,
              previous: int | None) -> ScalarPolicyValue:
        nonlocal evaluated
        evaluated += 1
        if remaining == 0:
            risk = float(failed_before)
            return ScalarPolicyValue(risk_price * risk, 0.0, 0.0, risk, (2,))

        best: ScalarPolicyValue | None = None
        # The no-inspection action is a unit-likelihood signal. Paid sensors
        # compete under exactly the same action and continuation objective.
        for sensor_index in (None, *range(len(sensors))):
            if sensor_index is None:
                fee = 0.0
                outcomes = ((1.0,) * n_states,)
            else:
                fee = sensors[sensor_index].cost
                outcomes = sensor_models[sensor_index]

            branches = []
            for y, likelihood in enumerate(outcomes):
                joint = tuple(belief[z] * likelihood[z] for z in range(n_states))
                p_y = math.fsum(joint)
                if p_y <= 0:
                    continue
                posterior = tuple(x / p_y for x in joint)
                best_action: ScalarPolicyValue | None = None
                for action in range(n_actions):
                    switch_fee = 0.0 if previous is None else switches[previous][action]
                    immediate = math.fsum(posterior[z] * costs[z][action]
                                          for z in range(n_states)) + switch_fee
                    future_values = []
                    for event_failed in (False, True):
                        p_event, next_belief = propagate_after_outcome(
                            posterior, action, event_failed
                        )
                        if p_event <= 0:
                            continue
                        child = value(remaining - 1, next_belief,
                                      failed_before or event_failed, action)
                        future_values.append((p_event, child, event_failed))
                    future_scalar = math.fsum(p * child.scalarized_value
                                               for p, child, _ in future_values)
                    future_cost = math.fsum(p * child.expected_cost
                                            for p, child, _ in future_values)
                    future_inspection_cost = math.fsum(
                        p * child.inspection_cost for p, child, _ in future_values
                    )
                    future_risk = math.fsum(p * child.violation_probability
                                            for p, child, _ in future_values)
                    candidate = ScalarPolicyValue(
                        immediate + future_scalar,
                        immediate + future_cost,
                        future_inspection_cost,
                        future_risk,
                        (0, action, tuple((int(event_failed), child.policy)
                                          for _, child, event_failed in future_values)),
                    )
                    if prefer(candidate, best_action):
                        best_action = candidate
                assert best_action is not None
                branches.append((y, p_y, best_action))

            candidate = ScalarPolicyValue(
                fee + math.fsum(p_y * branch.scalarized_value
                                for _, p_y, branch in branches),
                fee + math.fsum(p_y * branch.expected_cost
                                for _, p_y, branch in branches),
                fee + math.fsum(p_y * branch.inspection_cost
                                for _, p_y, branch in branches),
                math.fsum(p_y * branch.violation_probability
                          for _, p_y, branch in branches),
                (branches[0][2].policy if sensor_index is None
                 else (1, sensor_index, tuple((y, branch.policy)
                                              for y, _, branch in branches))),
            )
            if prefer(candidate, best):
                best = candidate
        assert best is not None
        return best

    initial = tuple(float(x) for x in prior_array)
    return value(horizon, initial, False, previous_action), evaluated


def solve_risk_constrained_pandora(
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
    *,
    max_price_iterations: int = 40,
    absolute_duality_gap: float = 1e-9,
    relative_duality_gap: float = 1e-6,
    prune_dominated_actions: bool = False,
) -> PandoraPriceSearchResult:
    """Search the risk price and return a feasible randomized policy + gap.

    The randomized policy is a root lottery between at most two deterministic
    Lagrangian-optimal inspection trees. A dual lower bound and absolute gap
    are reported. Finite iteration/tolerance may leave a nonzero certified gap.
    """
    if (not math.isfinite(chance_limit) or not 0 <= chance_limit <= 1
            or max_price_iterations < 1
            or absolute_duality_gap < 0 or relative_duality_gap < 0):
        raise ValueError("invalid chance limit, iteration count, or gap tolerance")

    original_action_count = len(actions)
    if prune_dominated_actions:
        if (switching_cost is not None
                and (len(switching_cost) != original_action_count
                     or any(len(row) != original_action_count
                            for row in switching_cost))):
            raise ValueError("switching_cost must be [previous_action][action]")
        if switching_cost is not None and any(
            float(value) != 0.0 for row in switching_cost for value in row
        ):
            raise ValueError("statewise action pruning currently requires zero switching costs")
        if (not actions or len(operating_cost) != len(prior)
                or len(violation_probability) != len(prior)
                or any(len(row) != original_action_count
                       for row in (*operating_cost, *violation_probability))):
            raise ValueError("cost and violation matrices must match the state/action dimensions")
        keep = _nondominated_action_indices(operating_cost, violation_probability)
        if len(keep) < original_action_count:
            reduced = solve_risk_constrained_pandora(
                prior, transition, tuple(actions[i] for i in keep),
                tuple(tuple(row[i] for i in keep) for row in operating_cost),
                tuple(tuple(row[i] for i in keep) for row in violation_probability),
                sensors, horizon, chance_limit, None, None,
                max_price_iterations=max_price_iterations,
                absolute_duality_gap=absolute_duality_gap,
                relative_duality_gap=relative_duality_gap,
                prune_dominated_actions=False,
            )
            map_policy = lambda policy: _map_policy_actions(policy, keep)
            values = tuple(ScalarPolicyValue(
                value.scalarized_value, value.expected_cost, value.inspection_cost,
                value.violation_probability, map_policy(value.policy),
            ) for value in reduced.scalar_policy_values)
            return PandoraPriceSearchResult(
                reduced.feasible, reduced.expected_cost, reduced.inspection_cost,
                reduced.violation_probability,
                tuple((weight, map_policy(policy))
                      for weight, policy in reduced.policy_mixture),
                reduced.dual_lower_bound, reduced.duality_gap, reduced.risk_price,
                reduced.iterations, reduced.belief_states_evaluated, values,
                original_action_count, len(keep),
            )

    cache: dict[float, tuple[ScalarPolicyValue, int]] = {}

    def solve(price: float):
        if price not in cache:
            cache[price] = solve_lagrangian_policy(
                prior, transition, actions, operating_cost, violation_probability,
                sensors, horizon, price, switching_cost, previous_action,
            )
        return cache[price][0]

    low_price = 0.0
    low = solve(low_price)
    if low.violation_probability <= chance_limit + 1e-12:
        return PandoraPriceSearchResult(
            True, low.expected_cost, low.inspection_cost, low.violation_probability,
            ((1.0, low.policy),), low.expected_cost, 0.0, low_price,
            0, sum(count for _, count in cache.values()), (low,),
            original_action_count, original_action_count,
        )

    # Double the risk price until a feasible extreme policy is reached.
    cost_scale = max((abs(float(x)) for row in operating_cost for x in row), default=1e-12)
    fee_scale = max((sensor.cost for sensor in sensors), default=0.0)
    high_price = max(cost_scale * max(1, horizon), fee_scale, 1e-12)
    high = solve(high_price)
    while high.violation_probability > chance_limit + 1e-12 and high_price < 1e12 * max(cost_scale, fee_scale, 1e-12):
        low_price, low = high_price, high
        high_price *= 2.0
        high = solve(high_price)
    if high.violation_probability > chance_limit + 1e-12:
        return PandoraPriceSearchResult(
            False, None, None, None, (), None, None, high_price,
            len(cache) - 1, sum(count for _, count in cache.values()),
            tuple(value for value, _ in cache.values()),
            original_action_count, original_action_count,
        )

    # Bisection identifies scalarized policies around the target risk. The
    # current feasible root lottery is also an upper bound, so stop as soon as
    # it closes the Lagrangian duality gap to the requested tolerance.
    tolerance = absolute_duality_gap
    for _ in range(max_price_iterations):
        mid_price = (low_price + high_price) / 2.0
        mid = solve(mid_price)
        if mid.violation_probability > chance_limit + 1e-12:
            low_price, low = mid_price, mid
        else:
            high_price, high = mid_price, mid
        p_low_now = ((chance_limit - high.violation_probability)
                     / (low.violation_probability - high.violation_probability))
        upper_cost = (p_low_now * low.expected_cost
                      + (1.0 - p_low_now) * high.expected_cost)
        lower_cost = mid.scalarized_value - mid_price * chance_limit
        tolerance = absolute_duality_gap + relative_duality_gap * max(abs(upper_cost), 1e-12)
        if upper_cost - lower_cost <= tolerance:
            break

    if high.violation_probability == chance_limit:
        mix = ((1.0, high.policy),)
        mix_cost, mix_risk = high.expected_cost, high.violation_probability
    elif low.violation_probability > chance_limit >= high.violation_probability:
        p_low = ((chance_limit - high.violation_probability)
                 / (low.violation_probability - high.violation_probability))
        p_high = 1.0 - p_low
        mix = ((p_low, low.policy), (p_high, high.policy))
        mix_cost = p_low * low.expected_cost + p_high * high.expected_cost
        mix_risk = p_low * low.violation_probability + p_high * high.violation_probability
    else:
        # This can happen only through numerical tie/tolerance behavior.
        mix = ((1.0, high.policy),)
        mix_cost, mix_risk = high.expected_cost, high.violation_probability

    if mix_risk > chance_limit + 1e-10:
        return PandoraPriceSearchResult(
            False, None, None, None, (), None, None, high_price,
            len(cache) - 1, sum(count for _, count in cache.values()),
            tuple(value for value, _ in cache.values()),
            original_action_count, original_action_count,
        )

    # Every evaluated scalarized optimum gives a Lagrangian lower bound on
    # constrained expected cost: min_pi E[C+lambda R] - lambda*epsilon.
    # The strongest cached bound is at least as informative as the final
    # bracket midpoint, which need not maximize the dual function.
    lower_bound = max(
        value.scalarized_value - price * chance_limit
        for price, (value, _) in cache.items()
    )
    gap = max(0.0, mix_cost - lower_bound)
    # Keep the measured gap; callers decide whether it is acceptable.
    inspection_by_policy = {
        policy_value.policy: policy_value.inspection_cost
        for policy_value, _ in cache.values()
    }
    return PandoraPriceSearchResult(
        True,
        mix_cost,
        math.fsum(weight * inspection_by_policy[policy]
                  for weight, policy in mix),
        mix_risk, mix, lower_bound, gap, mid_price,
        len(cache) - 1, sum(count for _, count in cache.values()),
        tuple(value for value, _ in cache.values()),
        original_action_count, original_action_count,
    )
