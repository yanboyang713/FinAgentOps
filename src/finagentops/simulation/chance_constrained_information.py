"""Exact finite-state policy oracle with one shared ex-ante chance constraint."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import product
import math
from typing import Hashable, Sequence


@dataclass(frozen=True)
class PolicyValue:
    expected_cost: float
    violation_probability: float
    actions_by_signal: tuple[tuple[Hashable, Hashable], ...]


@dataclass(frozen=True)
class RandomizedPolicyValue:
    expected_cost: float
    violation_probability: float
    action_probabilities_by_signal: tuple[
        tuple[Hashable, tuple[tuple[Hashable, float], ...]], ...
    ]


def solve_finite_policy(
    world_weights: Sequence[float],
    signals: Sequence[Hashable],
    actions: Sequence[Hashable],
    costs: Sequence[Sequence[float]],
    violations: Sequence[Sequence[float | bool]],
    chance_limit: float,
) -> PolicyValue:
    """Minimize expected cost over signal-contingent actions.

    `costs[w][a]` and `violations[w][a]` describe world/action outcomes. Rows
    may be joint latent-world/observation outcomes, so repeated signal labels
    represent stochastic observation likelihoods via their joint weights.
    A single ex-ante constraint sums violation probability across all signals;
    it does not impose a separate conditional constraint in every branch.
    Exhaustive complexity is ``O(|A|**|Y| * |W|)``.
    """
    n_worlds, n_actions = len(world_weights), len(actions)
    if n_worlds == 0 or n_actions == 0 or len(signals) != n_worlds:
        raise ValueError("worlds, signals, and actions must be nonempty and aligned")
    if len(costs) != n_worlds or len(violations) != n_worlds:
        raise ValueError("cost and violation rows must match worlds")
    if any(len(row) != n_actions
           for matrix in (costs, violations) for row in matrix):
        raise ValueError("each world row must have one value per action")
    if len(set(actions)) != n_actions:
        raise ValueError("action labels must be unique")
    weights = tuple(float(x) for x in world_weights)
    if any(not math.isfinite(x) or x < 0 for x in weights):
        raise ValueError("world weights must be finite and nonnegative")
    total = math.fsum(weights)
    if total <= 0 or not math.isfinite(chance_limit) or not 0 <= chance_limit <= 1:
        raise ValueError("positive total mass and chance_limit in [0, 1] required")
    weights = tuple(x / total for x in weights)
    if any(not math.isfinite(float(v)) for row in costs for v in row):
        raise ValueError("costs must be finite")
    if any(not math.isfinite(float(v)) or not 0.0 <= float(v) <= 1.0
           for row in violations for v in row):
        raise ValueError("violation probabilities must be finite and in [0, 1]")

    signal_values = tuple(dict.fromkeys(signals))
    signal_to_index = {signal: index for index, signal in enumerate(signal_values)}
    world_signal_index = tuple(signal_to_index[y] for y in signals)
    best: PolicyValue | None = None
    for action_indices in product(range(n_actions), repeat=len(signal_values)):
        expected_cost = math.fsum(
            weights[w] * float(costs[w][action_indices[world_signal_index[w]]])
            for w in range(n_worlds)
        )
        violation_probability = math.fsum(
            weights[w] * float(violations[w][action_indices[world_signal_index[w]]])
            for w in range(n_worlds)
        )
        if _chance_feasible(violation_probability, chance_limit):
            candidate = PolicyValue(
                expected_cost,
                violation_probability,
                tuple((signal_values[i], actions[action_indices[i]])
                      for i in range(len(signal_values))),
            )
            if best is None or (
                candidate.expected_cost, candidate.violation_probability, action_indices
            ) < (
                best.expected_cost, best.violation_probability,
                tuple(actions.index(action) for _, action in best.actions_by_signal),
            ):
                best = candidate
    if best is None:
        raise ValueError("no signal-contingent policy satisfies the chance limit")
    return best


def solve_finite_policy_frontier(
    world_weights: Sequence[float],
    signals: Sequence[Hashable],
    actions: Sequence[Hashable],
    costs: Sequence[Sequence[float]],
    violations: Sequence[Sequence[float | bool]],
    chance_limit: float,
) -> PolicyValue:
    """Exact shared-budget policy solver using a Pareto frontier.

    This avoids enumerating all ``|A|**|Y|`` policies when dominated
    (violation-mass, expected-cost) combinations can be pruned. Worst-case
    frontier growth remains exponential; comparisons use floating-point
    probabilities/costs and the chance-feasibility tolerance is 1e-12.
    """
    n_worlds, n_actions = len(world_weights), len(actions)
    if n_worlds == 0 or n_actions == 0 or len(signals) != n_worlds:
        raise ValueError("worlds, signals, and actions must be nonempty and aligned")
    if len(costs) != n_worlds or len(violations) != n_worlds:
        raise ValueError("cost and violation rows must match worlds")
    if any(len(row) != n_actions
           for matrix in (costs, violations) for row in matrix):
        raise ValueError("each world row must have one value per action")
    if len(set(actions)) != n_actions:
        raise ValueError("action labels must be unique")
    weights = tuple(float(x) for x in world_weights)
    if any(not math.isfinite(x) or x < 0 for x in weights):
        raise ValueError("world weights must be finite and nonnegative")
    total = math.fsum(weights)
    if total <= 0 or not math.isfinite(chance_limit) or not 0 <= chance_limit <= 1:
        raise ValueError("positive total mass and chance_limit in [0, 1] required")
    weights = tuple(x / total for x in weights)
    if any(not math.isfinite(float(v)) for row in costs for v in row):
        raise ValueError("costs must be finite")
    if any(not math.isfinite(float(v)) or not 0.0 <= float(v) <= 1.0
           for row in violations for v in row):
        raise ValueError("violation probabilities must be finite and in [0, 1]")

    signal_values = tuple(dict.fromkeys(signals))
    branch_options: list[list[tuple[float, float, int]]] = []
    for signal in signal_values:
        indices = [w for w, y in enumerate(signals) if y == signal]
        raw = []
        for a in range(n_actions):
            branch_cost = math.fsum(weights[w] * float(costs[w][a]) for w in indices)
            branch_risk = math.fsum(weights[w] * float(violations[w][a]) for w in indices)
            raw.append((branch_risk, branch_cost, a))
        branch_options.append(_pareto(raw, chance_limit))

    # Frontier rows hold (total violation mass, total expected cost, action indices).
    frontier: list[tuple[float, float, tuple[int, ...]]] = [(0.0, 0.0, ())]
    for options in branch_options:
        combined = [
            (risk + add_risk, cost + add_cost, choices + (action_index,))
            for risk, cost, choices in frontier
            for add_risk, add_cost, action_index in options
            if _chance_feasible(risk + add_risk, chance_limit)
        ]
        frontier = _pareto(combined, chance_limit)
        if not frontier:
            raise ValueError("no signal-contingent policy satisfies the chance limit")
    risk, cost, choice = min(frontier, key=lambda item: (item[1], item[0]))
    return PolicyValue(
        expected_cost=cost,
        violation_probability=risk,
        actions_by_signal=tuple((signal_values[i], actions[choice[i]])
                                for i in range(len(signal_values))),
    )


def _pareto(rows: Sequence[tuple[float, float, object]],
            chance_limit: float) -> list[tuple]:
    """Keep cost-risk nondominated rows in increasing risk order."""
    feasible = [row for row in rows if _chance_feasible(row[0], chance_limit)]
    feasible.sort(key=lambda row: (row[0], row[1]))
    frontier = []
    best_cost = math.inf
    for row in feasible:
        if row[1] < best_cost:
            frontier.append(row)
            best_cost = row[1]
    return frontier


def solve_finite_randomized_policy(
    world_weights: Sequence[float],
    signals: Sequence[Hashable],
    actions: Sequence[Hashable],
    costs: Sequence[Sequence[float]],
    violations: Sequence[Sequence[float | bool]],
    chance_limit: float,
) -> RandomizedPolicyValue:
    """Solve the finite shared-chance policy LP exactly up to floating point.

    The policy may randomize over actions conditional on the observed signal.
    Per-signal action choices form a simplex; a single ex-ante violation budget
    couples them. The LP reduces to lower convex hulls of (risk mass, cost
    mass) points. A greedy merge of hull-edge cost-saving slopes is optimal
    because there is one shared scalar budget (continuous multiple-choice
    knapsack). At most one hull edge is fractionally allocated, apart from
    equal-slope ties. Hull construction uses sorting and a monotone chain,
    O(A log A) arithmetic comparisons per branch; exact rational comparison
    cost also depends on coefficient bit lengths.
    """
    n_worlds, n_actions = len(world_weights), len(actions)
    if n_worlds == 0 or n_actions == 0 or len(signals) != n_worlds:
        raise ValueError("worlds, signals, and actions must be nonempty and aligned")
    if len(costs) != n_worlds or len(violations) != n_worlds:
        raise ValueError("cost and violation rows must match worlds")
    if any(len(row) != n_actions
           for matrix in (costs, violations) for row in matrix):
        raise ValueError("each world row must have one value per action")
    if len(set(actions)) != n_actions:
        raise ValueError("action labels must be unique")
    weights = tuple(float(x) for x in world_weights)
    if any(not math.isfinite(x) or x < 0 for x in weights):
        raise ValueError("world weights must be finite and nonnegative")
    total = math.fsum(weights)
    if total <= 0 or not math.isfinite(chance_limit) or not 0 <= chance_limit <= 1:
        raise ValueError("positive total mass and chance_limit in [0, 1] required")
    weights = tuple(x / total for x in weights)
    if any(not math.isfinite(float(x)) for matrix in (costs, violations)
           for row in matrix for x in row):
        raise ValueError("costs and violation probabilities must be finite")
    if any(not 0 <= float(x) <= 1 for row in violations for x in row):
        raise ValueError("violation probabilities must lie in [0, 1]")

    signal_values = tuple(dict.fromkeys(signals))
    signal_worlds = {
        signal: [w for w, observed in enumerate(signals) if observed == signal]
        for signal in signal_values
    }
    # Hull rows hold (risk mass, cost mass, action index).
    hulls: list[list[tuple[float, float, int]]] = []
    for signal in signal_values:
        world_indices = signal_worlds[signal]
        points = []
        for a in range(n_actions):
            risk_mass = math.fsum(
                weights[w] * float(violations[w][a]) for w in world_indices
            )
            cost_mass = math.fsum(
                weights[w] * float(costs[w][a]) for w in world_indices
            )
            points.append((risk_mass, cost_mass, a))
        hulls.append(_lower_convex_hull(points))

    base_risk = math.fsum(hull[0][0] for hull in hulls)
    if not _chance_feasible(base_risk, chance_limit):
        raise ValueError("no randomized signal-contingent policy satisfies the chance limit")
    remaining = max(0.0, chance_limit - base_risk)
    edges = []
    for branch, hull in enumerate(hulls):
        for edge in range(len(hull) - 1):
            risk_increment = (Fraction.from_float(hull[edge + 1][0])
                              - Fraction.from_float(hull[edge][0]))
            cost_saving = (Fraction.from_float(hull[edge][1])
                           - Fraction.from_float(hull[edge + 1][1]))
            delta_risk = float(risk_increment)
            if risk_increment > 0 and cost_saving > 0:
                # Compare the exact rational values represented by these
                # binary64 LP coefficients. Division rounding can invert
                # nearly tied adjacent slopes and break per-branch precedence.
                exact_slope = cost_saving / risk_increment
                edges.append((exact_slope, branch, edge, delta_risk))
    edges.sort(key=lambda item: (-item[0], item[1], item[2]))

    vertex_mass = [[0.0] * len(hull) for hull in hulls]
    for mass in vertex_mass:
        mass[0] = 1.0
    for _, branch, edge, delta_risk in edges:
        if remaining <= 0:
            break
        if remaining < delta_risk:
            fraction = remaining / delta_risk
            vertex_mass[branch][edge] -= fraction
            vertex_mass[branch][edge + 1] += fraction
            # The fractional edge exactly exhausts the modeled slack. Do not
            # let a division/multiplication residual allocate another edge.
            remaining = 0.0
            break
        vertex_mass[branch][edge] = 0.0
        vertex_mass[branch][edge + 1] = 1.0
        remaining = max(0.0, remaining - delta_risk)

    expected_cost = math.fsum(
        vertex_mass[branch][vertex] * hulls[branch][vertex][1]
        for branch in range(len(hulls)) for vertex in range(len(hulls[branch]))
    )
    violation_probability = math.fsum(
        vertex_mass[branch][vertex] * hulls[branch][vertex][0]
        for branch in range(len(hulls)) for vertex in range(len(hulls[branch]))
    )
    action_probabilities = []
    for branch, signal in enumerate(signal_values):
        masses = vertex_mass[branch]
        if any(probability < -1e-12 for probability in masses):
            raise ArithmeticError("randomized policy contains negative vertex mass")
        if not math.isclose(math.fsum(masses), 1.0, rel_tol=0.0, abs_tol=1e-12):
            raise ArithmeticError("randomized policy vertex masses do not sum to one")
        accumulated: dict[Hashable, float] = {}
        for vertex, probability in enumerate(masses):
            action = actions[hulls[branch][vertex][2]]
            accumulated[action] = accumulated.get(action, 0.0) + probability
        action_probabilities.append((signal, tuple(
            (action, probability) for action, probability in accumulated.items()
            if probability > 0
        )))
    if not _chance_feasible(violation_probability, chance_limit):
        raise ArithmeticError("randomized frontier returned an infeasible policy")
    return RandomizedPolicyValue(expected_cost, violation_probability,
                                 tuple(action_probabilities))


def _lower_convex_hull(points: Sequence[tuple[float, float, int]]) -> list[tuple[float, float, int]]:
    """Lower convex frontier after removing dominated risk-cost points."""
    best_by_risk: dict[float, tuple[float, float, int]] = {}
    for risk, cost, action in points:
        previous = best_by_risk.get(risk)
        if previous is None or cost < previous[1]:
            best_by_risk[risk] = (risk, cost, action)
    nondominated = []
    best_cost = math.inf
    for point in sorted(best_by_risk.values(), key=lambda p: (p[0], p[1], p[2])):
        if point[1] < best_cost:
            nondominated.append(point)
            best_cost = point[1]
    hull: list[tuple[float, float, int]] = []
    for point in nondominated:
        while len(hull) >= 2:
            left, middle = hull[-2], hull[-1]
            # Compare savings-per-risk slopes as exact rationals of the
            # represented floats. Rounded cross products can turn a strict
            # bend into a false collinearity and conflict with edge ordering.
            left_saving = (Fraction.from_float(left[1])
                           - Fraction.from_float(middle[1]))
            left_risk = (Fraction.from_float(middle[0])
                         - Fraction.from_float(left[0]))
            right_saving = (Fraction.from_float(middle[1])
                            - Fraction.from_float(point[1]))
            right_risk = (Fraction.from_float(point[0])
                          - Fraction.from_float(middle[0]))
            if left_saving * right_risk <= right_saving * left_risk:
                hull.pop()
            else:
                break
        hull.append(point)
    return hull


def _chance_feasible(violation_probability: float, chance_limit: float) -> bool:
    if chance_limit == 0.0:
        return violation_probability == 0.0
    return violation_probability <= chance_limit + 1e-12 * max(chance_limit, 1e-30)
