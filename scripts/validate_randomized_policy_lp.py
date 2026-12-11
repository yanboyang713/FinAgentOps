#!/usr/bin/env python3
"""Cross-check the randomized shared-chance oracle against LP vertices.

The development stress domain uses three signals and four actions. The
product of signal-specific action simplexes has deterministic vertices; after
clipping by one linear chance constraint, every new vertex lies on an edge of
that product polytope. Enumerating all deterministic vertices and their
single-branch action substitutions therefore provides an independent small
LP oracle for this test family.

This is numerical validation over seeded finite cases, not a proof of
machine-arithmetic correctness for ill-conditioned inputs.
"""
from __future__ import annotations

import argparse
import itertools
import math
import random
import time

from finagentops.simulation.chance_constrained_information import (
    solve_finite_randomized_policy,
)


def _value(policy, signals, weights, costs, risks):
    cost = math.fsum(
        weights[w] * policy[signals[w]][a] * costs[w][a]
        for w in range(len(signals)) for a in range(len(costs[w]))
    )
    risk = math.fsum(
        weights[w] * policy[signals[w]][a] * risks[w][a]
        for w in range(len(signals)) for a in range(len(risks[w]))
    )
    return cost, risk


def _lp_vertex_minimum(signals, weights, costs, risks, chance_limit):
    n_signals, n_actions = len(set(signals)), len(costs[0])
    choices = list(itertools.product(range(n_actions), repeat=n_signals))
    bases = []
    for choice in choices:
        policy = {
            signal: [float(action == choice[signal]) for action in range(n_actions)]
            for signal in range(n_signals)
        }
        cost, risk = _value(policy, signals, weights, costs, risks)
        bases.append((policy, cost, risk))

    candidates = [cost for _, cost, risk in bases
                  if risk <= chance_limit + 1e-12 * max(chance_limit, 1e-30)]
    for policy, cost, risk in bases:
        for signal in range(n_signals):
            current = next(action for action, mass in enumerate(policy[signal]) if mass)
            for alternative in range(n_actions):
                if alternative == current:
                    continue
                endpoint = {key: masses.copy() for key, masses in policy.items()}
                endpoint[signal] = [float(action == alternative)
                                    for action in range(n_actions)]
                endpoint_cost, endpoint_risk = _value(
                    endpoint, signals, weights, costs, risks,
                )
                if (risk - chance_limit) * (endpoint_risk - chance_limit) >= 0:
                    continue
                fraction = (chance_limit - risk) / (endpoint_risk - risk)
                boundary = {key: masses.copy() for key, masses in policy.items()}
                boundary[signal] = [
                    (1 - fraction) * policy[signal][action]
                    + fraction * endpoint[signal][action]
                    for action in range(n_actions)
                ]
                boundary_cost, boundary_risk = _value(
                    boundary, signals, weights, costs, risks,
                )
                if 0 <= fraction <= 1 and boundary_risk <= chance_limit + 1e-12:
                    candidates.append(boundary_cost)
    if not candidates:
        raise ValueError("sampled chance limit has no feasible policy")
    return min(candidates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=int, default=500)
    parser.add_argument("--seed", type=int, default=20261211)
    args = parser.parse_args()
    if args.cases < 1:
        parser.error("--cases must be positive")

    rng = random.Random(args.seed)
    signals = [signal for signal in range(3) for _ in range(2)]
    actions = list(range(4))
    start = time.perf_counter()
    for case in range(args.cases):
        weights = [10.0 ** rng.uniform(-3, 3) for _ in signals]
        total = math.fsum(weights)
        weights = [weight / total for weight in weights]
        cost_scale = 10.0 ** rng.uniform(-6, 6)
        costs = [[cost_scale * rng.random() for _ in actions] for _ in signals]
        risks = [[rng.random() for _ in actions] for _ in signals]
        deterministic = []
        for choice in itertools.product(actions, repeat=3):
            policy = {
                signal: [float(action == choice[signal]) for action in actions]
                for signal in range(3)
            }
            deterministic.append(_value(policy, signals, weights, costs, risks))
        min_risk = min(risk for _, risk in deterministic)
        chance_limit = min_risk + (1 - min_risk) * rng.random()

        expected = _lp_vertex_minimum(signals, weights, costs, risks, chance_limit)
        actual = solve_finite_randomized_policy(
            weights, signals, actions, costs, risks, chance_limit,
        )
        tolerance = 1e-9 * max(abs(expected), cost_scale * 1e-12)
        if abs(actual.expected_cost - expected) > tolerance:
            raise AssertionError(
                f"case {case}: oracle={expected:.17g}, "
                f"solver={actual.expected_cost:.17g}, tol={tolerance:.3g}"
            )
        if actual.violation_probability > chance_limit + 1e-12:
            raise AssertionError(f"case {case}: returned policy violates chance limit")
        for signal, probabilities in actual.action_probabilities_by_signal:
            mass = math.fsum(probability for _, probability in probabilities)
            if any(probability < 0 for _, probability in probabilities):
                raise AssertionError(f"case {case}, signal {signal}: negative mass")
            if not math.isclose(mass, 1.0, rel_tol=0.0, abs_tol=1e-12):
                raise AssertionError(f"case {case}, signal {signal}: mass={mass}")

    elapsed = time.perf_counter() - start
    print(f"PASS cases={args.cases} seed={args.seed} signals=3 actions=4 "
          f"cost_scale=[1e-6,1e6] prior_weight_scale=[1e-3,1e3] "
          f"elapsed_s={elapsed:.3f}")


if __name__ == "__main__":
    main()
