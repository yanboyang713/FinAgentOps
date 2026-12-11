import itertools
import math
import pytest
import random

from finagentops.simulation.chance_constrained_information import (
    solve_finite_policy, solve_finite_policy_frontier,
    solve_finite_randomized_policy,
)


def test_shared_ex_ante_chance_constraint_preserves_no_information_policy():
    # The risky action violates only in a 10% state. It is feasible ex ante at
    # epsilon=.1, including after observing the state, when violations are
    # budgeted across signal branches rather than constrained branch by branch.
    common = solve_finite_policy(
        [0.9, 0.1], ["none", "none"], ["risky", "safe"],
        [[0, 20], [0, 20]], [[False, False], [True, False]], 0.1,
    )
    perfect = solve_finite_policy(
        [0.9, 0.1], ["good", "bad"], ["risky", "safe"],
        [[0, 20], [0, 20]], [[False, False], [True, False]], 0.1,
    )
    assert common.expected_cost == pytest.approx(0)
    assert perfect.expected_cost == pytest.approx(0)
    assert perfect.violation_probability == pytest.approx(0.1)
    assert common.expected_cost - perfect.expected_cost >= -1e-12


def test_branchwise_chance_constraints_can_create_spurious_negative_evpi():
    weights = [0.9, 0.1]
    costs = [[0, 20], [0, 20]]
    violations = [[False, False], [True, False]]
    no_information = solve_finite_policy(
        weights, ["all", "all"], ["risky", "safe"], costs, violations, 0.1,
    )
    # Deliberately reproduce the legacy branchwise semantics. In the 10%
    # posterior, risky is rejected because conditional violation is 100%.
    posterior_bad = solve_finite_policy(
        [1.0], ["bad"], ["risky", "safe"], [[0, 20]], [[True, False]], 0.1,
    )
    pseudo_perfect_cost = 0.9 * 0 + 0.1 * posterior_bad.expected_cost
    assert no_information.expected_cost == pytest.approx(0)
    assert pseudo_perfect_cost == pytest.approx(2)
    assert no_information.expected_cost - pseudo_perfect_cost == pytest.approx(-2)


def test_invalid_probability_mass_and_infeasible_policy_are_rejected():
    with pytest.raises(ValueError):
        solve_finite_policy([0, 0], ["x", "y"], ["a"], [[1], [1]],
                            [[False], [False]], 0.1)
    with pytest.raises(ValueError):
        solve_finite_policy([1], ["x"], ["a"], [[1]], [[True]], 0.1)


def test_mixed_sequence_implementations_and_noisy_signal_atoms_are_supported():
    # Duplicate signal labels represent two joint world/observation atoms.
    # One reported signal remains uncertain about which action is cheaper.
    result = solve_finite_policy(
        (0.4, 0.1, 0.1, 0.4),
        ("left", "left", "right", "right"),
        ("A", "B"),
        ((0, 4), (4, 0), (0, 4), (4, 0)),
        [[False, False], [False, False], [False, False], [False, False]],
        0.0,
    )
    assert result.expected_cost == pytest.approx(0.8)
    assert result.violation_probability == 0.0


def test_pareto_frontier_matches_exhaustive_policy_enumeration():
    rng = random.Random(9042026)
    for _ in range(60):
        weights = [rng.random() for _ in range(4)]
        signals = ["x", "x", "y", "y"]
        costs = [[rng.random() * 10 for _ in range(3)] for _ in range(4)]
        violations = [[rng.random() < .35 for _ in range(3)] for _ in range(4)]
        epsilon = rng.choice([0.0, .1, .25, .5, 1.0])
        try:
            brute = solve_finite_policy(weights, signals, [0, 1, 2],
                                        costs, violations, epsilon)
        except ValueError:
            with pytest.raises(ValueError):
                solve_finite_policy_frontier(weights, signals, [0, 1, 2],
                                             costs, violations, epsilon)
        else:
            frontier = solve_finite_policy_frontier(
                weights, signals, [0, 1, 2], costs, violations, epsilon)
            assert frontier.expected_cost == pytest.approx(brute.expected_cost, abs=1e-12)
            assert frontier.violation_probability <= epsilon + 1e-12


def test_noisy_signal_deterministic_policy_can_beat_deterministic_perfect_information():
    # A noisy signal is a randomization device under a shared chance budget.
    weights = [0.76, 0.04, 0.10, 0.10]
    signals = ["guess_good", "guess_bad", "guess_good", "guess_bad"]
    costs = [[0, 10]] * 4
    violations = [[False, False], [False, False], [True, False], [True, False]]
    noisy = solve_finite_policy_frontier(
        weights, signals, ["risky", "safe"], costs, violations, 0.10,
    )
    deterministic_pi = solve_finite_policy_frontier(
        weights, ["good", "good", "bad", "bad"],
        ["risky", "safe"], costs, violations, 0.10,
    )
    randomized_pi = solve_finite_randomized_policy(
        weights, ["good", "good", "bad", "bad"],
        ["risky", "safe"], costs, violations, 0.10,
    )
    assert noisy.expected_cost == pytest.approx(1.4)
    assert deterministic_pi.expected_cost == pytest.approx(2.0)
    assert randomized_pi.expected_cost == pytest.approx(1.0)


def test_randomized_shared_chance_solver_matches_two_branch_lp_vertices():
    rng = random.Random(733104)
    for _ in range(150):
        weights = [rng.random() for _ in range(4)]
        total = sum(weights)
        weights = [w / total for w in weights]
        signals = ["x", "x", "y", "y"]
        costs = [[rng.random() * 5 for _ in range(2)] for _ in range(4)]
        violations = [[rng.random() < .4 for _ in range(2)] for _ in range(4)]
        epsilon = rng.choice([0.0, .1, .25, .5, 1.0])
        # LP variables are P(action 1 | x) and P(action 1 | y). Its optimum
        # lies at a square corner or where the shared chance boundary meets an edge.
        risk0 = sum(weights[w] * float(violations[w][0]) for w in range(4))
        risk_delta = [
            sum(weights[w] * (float(violations[w][1]) - float(violations[w][0]))
                for w in range(start, start + 2))
            for start in (0, 2)
        ]
        cost0 = sum(weights[w] * costs[w][0] for w in range(4))
        cost_delta = [
            sum(weights[w] * (costs[w][1] - costs[w][0])
                for w in range(start, start + 2))
            for start in (0, 2)
        ]
        candidates = [(0, 0), (0, 1), (1, 0), (1, 1)]
        for fixed_x in (0, 1):
            if risk_delta[1] != 0:
                y = (epsilon - risk0 - risk_delta[0] * fixed_x) / risk_delta[1]
                if 0 <= y <= 1:
                    candidates.append((fixed_x, y))
        for fixed_y in (0, 1):
            if risk_delta[0] != 0:
                x = (epsilon - risk0 - risk_delta[1] * fixed_y) / risk_delta[0]
                if 0 <= x <= 1:
                    candidates.append((x, fixed_y))
        feasible = [cost0 + cost_delta[0] * x + cost_delta[1] * y
                    for x, y in candidates
                    if (risk0 + risk_delta[0] * x + risk_delta[1] * y == 0.0
                        if epsilon == 0.0
                        else risk0 + risk_delta[0] * x + risk_delta[1] * y
                        <= epsilon + 1e-12 * epsilon)]
        try:
            actual = solve_finite_randomized_policy(
                weights, signals, [0, 1], costs, violations, epsilon,
            )
        except ValueError:
            assert not feasible
        else:
            assert feasible
            assert actual.expected_cost == pytest.approx(min(feasible), abs=1e-11)


def test_randomized_solver_near_collinear_hull_preserves_simplex_mass():
    result = solve_finite_randomized_policy(
        [1.0], ["y"], ["A0", "A1", "A2"],
        [[0.75, 0.4375, 0.0]],
        [[0.0, 0.3125 + 2.0 ** -54, 0.75 + 2.0 ** -53]],
        0.25,
    )
    probs = dict(result.action_probabilities_by_signal)["y"]
    assert all(probability >= 0.0 for _, probability in probs)
    assert math.fsum(probability for _, probability in probs) == pytest.approx(1.0)
    assert result.expected_cost == pytest.approx(0.5)
    assert result.violation_probability == pytest.approx(0.25)


def test_fractional_budget_roundoff_does_not_spill_into_a_second_hull_edge():
    result = solve_finite_randomized_policy(
        [1.0], ["y"], ["A0", "A1", "A2"],
        [[10.0, 9.0, 8.9990234375]],
        [[0.0, 49.0 / 64.0, 50.0 / 64.0]],
        1.0 / 64.0,
    )
    probs = dict(result.action_probabilities_by_signal)["y"]
    assert all(probability >= 0.0 for _, probability in probs)
    assert math.fsum(probability for _, probability in probs) == pytest.approx(1.0)
    assert dict(probs) == pytest.approx({"A0": 48.0 / 49.0, "A1": 1.0 / 49.0})
    assert result.violation_probability == pytest.approx(1.0 / 64.0)


def test_randomized_three_signal_three_action_solver_matches_product_simplex_edges():
    rng = random.Random(88112026)
    labels = ("x", "y", "z")

    for _ in range(120):
        signals = ["x", "x", "y", "y", "z", "z"]
        weights = [rng.random() for _ in signals]
        total = sum(weights)
        weights = [weight / total for weight in weights]
        costs = [[rng.random() * 20 for _ in range(3)] for _ in signals]
        violations = [[rng.random() for _ in range(3)] for _ in signals]

        def evaluate(policy):
            expected_cost = 0.0
            violation_probability = 0.0
            for world, signal in enumerate(signals):
                for action, probability in enumerate(policy[signal]):
                    expected_cost += weights[world] * probability * costs[world][action]
                    violation_probability += (
                        weights[world] * probability * violations[world][action]
                    )
            return expected_cost, violation_probability

        deterministic = list(itertools.product(range(3), repeat=3))
        min_risk = min(
            evaluate({signal: [float(action == choice[index]) for action in range(3)]
                      for index, signal in enumerate(labels)})[1]
            for choice in deterministic
        )
        epsilon = min_risk + (1.0 - min_risk) * rng.random()
        feasible_vertex_costs = []

        # Vertices of the product of three simplexes clipped by one halfspace
        # are original vertices or intersections on one of its edges.
        for choice in deterministic:
            base = {
                signal: [float(action == choice[index]) for action in range(3)]
                for index, signal in enumerate(labels)
            }
            base_cost, base_risk = evaluate(base)
            if base_risk <= epsilon + 1e-12:
                feasible_vertex_costs.append(base_cost)
            for index, signal in enumerate(labels):
                for alternative in range(3):
                    if alternative == choice[index]:
                        continue
                    endpoint = {key: values.copy() for key, values in base.items()}
                    endpoint[signal][choice[index]] = 0.0
                    endpoint[signal][alternative] = 1.0
                    end_cost, end_risk = evaluate(endpoint)
                    if (base_risk - epsilon) * (end_risk - epsilon) >= 0:
                        continue
                    fraction = (epsilon - base_risk) / (end_risk - base_risk)
                    boundary = {key: values.copy() for key, values in base.items()}
                    boundary[signal] = [
                        (1.0 - fraction) * base[signal][action]
                        + fraction * endpoint[signal][action]
                        for action in range(3)
                    ]
                    boundary_cost, boundary_risk = evaluate(boundary)
                    if 0.0 <= fraction <= 1.0 and boundary_risk <= epsilon + 1e-12:
                        feasible_vertex_costs.append(boundary_cost)

        actual = solve_finite_randomized_policy(
            weights, signals, [0, 1, 2], costs, violations, epsilon,
        )
        assert feasible_vertex_costs
        assert actual.expected_cost == pytest.approx(min(feasible_vertex_costs), abs=1e-10)
        for signal, probabilities in actual.action_probabilities_by_signal:
            assert all(probability >= 0.0 for _, probability in probabilities)
            assert math.fsum(probability for _, probability in probabilities) == pytest.approx(1.0)
        recovered = {
            signal: {action: probability for action, probability in probabilities}
            for signal, probabilities in actual.action_probabilities_by_signal
        }
        expected_cost = math.fsum(
            weights[world] * recovered[signal].get(action, 0.0) * costs[world][action]
            for world, signal in enumerate(signals) for action in range(3)
        )
        recovered_risk = math.fsum(
            weights[world] * recovered[signal].get(action, 0.0) * violations[world][action]
            for world, signal in enumerate(signals) for action in range(3)
        )
        assert actual.expected_cost == pytest.approx(expected_cost, abs=1e-10)
        assert actual.violation_probability == pytest.approx(recovered_risk, abs=1e-10)
        assert recovered_risk <= epsilon + 1e-12


def test_micro_cost_ordering_and_zero_chance_limit_have_no_absolute_slack():
    result = solve_finite_policy(
        [1.0], ["x"], ["expensive", "cheap"], [[1e-13, 0.0]], [[False, False]], 0.0,
    )
    assert result.expected_cost == 0.0
    with pytest.raises(ValueError):
        solve_finite_policy([1.0 - 1e-13, 1e-13], ["common", "rare"],
                            ["violating"], [[0.0], [0.0]], [[False], [True]], 0.0)


def test_fractional_violation_probabilities_are_not_boolean_coerced():
    result = solve_finite_policy(
        [1.0], ["x"], ["a"], [[3.0]], [[0.05]], 0.05,
    )
    assert result.violation_probability == pytest.approx(0.05)
    with pytest.raises(ValueError):
        solve_finite_policy([1.0], ["x"], ["a"], [[3.0]], [[1.01]], 0.5)
