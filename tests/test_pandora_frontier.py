from itertools import product
import math
import random

import pytest

from finagentops.simulation.pandora_frontier import (
    InspectionSensor,
    PolicySignature,
    solve_pandora_frontier,
    solve_recurrent_pandora_frontier,
)
from finagentops.simulation.finite_horizon_information import solve_finite_horizon
from finagentops.simulation.pandora_price_search import (
    solve_lagrangian_policy, solve_risk_constrained_pandora,
)


def _exhaustive(prior, costs, risks, sensors):
    """Independent unpruned enumeration of every deterministic policy tree."""
    n_worlds = len(prior)

    def belief_after(observed):
        weight = list(prior)
        for sensor_index, outcome in observed:
            row = sensors[sensor_index].likelihood[outcome]
            weight = [weight[z] * row[z] for z in range(n_worlds)]
        total = math.fsum(weight)
        return [value / total for value in weight]

    def enumerate_at(observed, remaining):
        belief = belief_after(observed)
        policies = []
        for action in range(len(costs[0])):
            policies.append(PolicySignature(
                math.fsum(belief[z] * costs[z][action] for z in range(n_worlds)),
                math.fsum(belief[z] * risks[z][action] for z in range(n_worlds)),
                (0, action),
            ))
        for sensor_index in remaining:
            sensor = sensors[sensor_index]
            outcomes = []
            for y, row in enumerate(sensor.likelihood):
                probability = math.fsum(belief[z] * row[z] for z in range(n_worlds))
                if probability > 0:
                    outcomes.append((y, probability, enumerate_at(
                        (*observed, (sensor_index, y)),
                        tuple(q for q in remaining if q != sensor_index),
                    )))
            for branch_choices in product(*(branch[2] for branch in outcomes)):
                expected_cost = sensor.cost + math.fsum(
                    outcomes[i][1] * branch_choices[i].expected_cost
                    for i in range(len(outcomes))
                )
                violation = math.fsum(
                    outcomes[i][1] * branch_choices[i].violation_probability
                    for i in range(len(outcomes))
                )
                branch_policy = tuple((outcomes[i][0], branch_choices[i].policy)
                                      for i in range(len(outcomes)))
                policies.append(PolicySignature(
                    expected_cost, violation, (1, sensor_index, branch_policy)
                ))
        return policies

    return enumerate_at((), tuple(range(len(sensors))))


def _nondominated(policies):
    points = {(round(x.expected_cost, 10), round(x.violation_probability, 10))
              for x in policies}
    return {point for point in points
            if not any(
                other != point
                and (other[0] <= point[0] or math.isclose(
                    other[0], point[0], rel_tol=1e-12, abs_tol=1e-14))
                and (other[1] <= point[1] or math.isclose(
                    other[1], point[1], rel_tol=1e-12, abs_tol=1e-14))
                and (other[0] < point[0] and not math.isclose(
                    other[0], point[0], rel_tol=1e-12, abs_tol=1e-14)
                     or other[1] < point[1] and not math.isclose(
                         other[1], point[1], rel_tol=1e-12, abs_tol=1e-14))
                for other in points
            )}


def _randomized_reference(frontier, epsilon):
    candidates = [(x.expected_cost, x.violation_probability) for x in frontier
                  if x.violation_probability <= epsilon + 1e-12]
    for left, right in product(frontier, repeat=2):
        v0, v1 = left.violation_probability, right.violation_probability
        if (v0 - epsilon) * (v1 - epsilon) >= 0 or v0 == v1:
            continue
        weight = (v1 - epsilon) / (v1 - v0)
        if 0 <= weight <= 1:
            cost = weight * left.expected_cost + (1 - weight) * right.expected_cost
            risk = weight * v0 + (1 - weight) * v1
            if risk <= epsilon + 1e-12:
                candidates.append((cost, risk))
    return min(candidates, key=lambda item: (item[0], item[1]), default=None)


def _recurrent_exhaustive(prior, transition, costs, risks, sensors, horizon,
                          switching, previous_action=None):
    """Unpruned finite policy-tree enumeration for tiny recurrent cases."""
    n_states = len(prior)

    def visit(remaining, previous, failed_before=False):
        if remaining == 0:
            risk = ((1.0 if failed_before else 0.0),) * n_states
            return [((0.0,) * n_states, risk, (2,))]
        all_policies = []
        for sensor_index in (None, *range(len(sensors))):
            fee = 0.0 if sensor_index is None else sensors[sensor_index].cost
            obs_likelihoods = (((1.0,) * n_states,) if sensor_index is None
                               else sensors[sensor_index].likelihood)
            branches = []
            for y, likelihood in enumerate(obs_likelihoods):
                options = []
                for action in range(len(costs[0])):
                    switch = 0.0 if previous is None else switching[previous][action]
                    no_failure = visit(remaining - 1, action, failed_before)
                    failure = visit(remaining - 1, action, True)
                    for (cost0, risk0, policy0), (cost1, risk1, policy1) in product(
                            no_failure, failure):
                        branch_cost, branch_risk = [], []
                        for z in range(n_states):
                            c = costs[z][action] + switch
                            r = 0.0
                            for probability, future_cost, future_risk in (
                                (1.0 - risks[z][action], cost0, risk0),
                                (risks[z][action], cost1, risk1),
                            ):
                                c += probability * math.fsum(
                                    transition[z][zp] * future_cost[zp]
                                    for zp in range(n_states)
                                )
                                r += probability * math.fsum(
                                    transition[z][zp] * future_risk[zp]
                                    for zp in range(n_states)
                                )
                            branch_cost.append(c)
                            branch_risk.append(r)
                        options.append((tuple(branch_cost), tuple(branch_risk),
                                        (0, action, ((0, policy0), (1, policy1)))))
                branches.append((y, likelihood, options))
            for choices in product(*(branch[2] for branch in branches)):
                cost_vector = tuple(
                    fee + math.fsum(branches[i][1][z] * choices[i][0][z]
                                    for i in range(len(branches)))
                    for z in range(n_states)
                )
                risk_vector = tuple(
                    math.fsum(branches[i][1][z] * choices[i][1][z]
                              for i in range(len(branches)))
                    for z in range(n_states)
                )
                branch_policies = tuple((branches[i][0], choices[i][2])
                                        for i in range(len(branches)))
                policy = choices[0][2] if sensor_index is None else (
                    1, sensor_index, branch_policies
                )
                all_policies.append((cost_vector, risk_vector, policy))
        return all_policies

    return visit(horizon, previous_action, False)


def test_shared_ex_ante_risk_budget_allows_branch_contingent_recourse():
    sensor = InspectionSensor("availability", 0.1, ((1.0, 0.0), (0.0, 1.0)))
    result = solve_pandora_frontier(
        (0.5, 0.5), ("safe", "cheap"),
        ((2.0, 0.0), (2.0, 0.0)),
        ((0.0, 1.0), (0.0, 1.0)),
        (sensor,), chance_limit=0.5,
    )
    assert result.deterministic is not None
    assert result.deterministic.expected_cost == pytest.approx(1.1)
    assert result.deterministic.violation_probability == pytest.approx(0.5)
    assert result.deterministic.policy[0] == 1


def test_fee_stops_inspection_when_it_exceeds_full_recourse_value():
    sensor = InspectionSensor("state", 2.0, ((1.0, 0.0), (0.0, 1.0)))
    result = solve_pandora_frontier(
        (0.5, 0.5), ("left", "right"),
        ((0.0, 4.0), (4.0, 0.0)), ((0.0, 0.0), (0.0, 0.0)),
        (sensor,), chance_limit=0.0,
    )
    assert result.deterministic is not None
    assert result.deterministic.expected_cost == pytest.approx(2.0)
    assert result.deterministic.policy == (0, 0)


def test_randomized_root_policy_can_satisfy_shared_chance_limit():
    result = solve_pandora_frontier(
        (1.0,), ("safe", "risky"), ((1.0, 0.0),), ((0.0, 1.0),),
        (), chance_limit=0.5,
    )
    assert result.deterministic is not None
    assert result.deterministic.expected_cost == pytest.approx(1.0)
    assert result.randomized_cost == pytest.approx(0.5)
    assert result.randomized_violation_probability == pytest.approx(0.5)
    assert len(result.randomized_policy_mixture) == 2


def test_pareto_inspection_recovers_complementary_two_sensor_value():
    # State is two uniform bits; each sensor reveals only one bit. A deployment
    # action guesses both bits and incurs unit cost on any mismatch.
    states = tuple(product((0, 1), repeat=2))
    actions = tuple(product((0, 1), repeat=2))
    costs = tuple(tuple(float(z != a) for a in actions) for z in states)
    risks = tuple(tuple(0.0 for _ in actions) for _ in states)
    sensor_u = InspectionSensor("u", 0.3, tuple(
        tuple(float(z[0] == y) for z in states) for y in (0, 1)
    ))
    sensor_v = InspectionSensor("v", 0.3, tuple(
        tuple(float(z[1] == y) for z in states) for y in (0, 1)
    ))
    result = solve_pandora_frontier(
        (0.25,) * 4, actions, costs, risks, (sensor_u, sensor_v), 0.0
    )
    assert result.deterministic is not None
    assert result.deterministic.expected_cost == pytest.approx(0.6)
    assert result.deterministic.policy[0] == 1
    assert result.deterministic.policy[2][0][1][0] == 1


def test_frontier_matches_unpruned_policy_tree_enumeration_on_seeded_cases():
    rng = random.Random(6152026)
    for _ in range(20):
        n_worlds = 3
        prior = [rng.random() for _ in range(n_worlds)]
        prior = [x / sum(prior) for x in prior]
        costs = tuple(tuple(rng.randint(0, 8) for _ in range(2))
                      for _ in range(n_worlds))
        risks = tuple(tuple(rng.choice((0.0, 0.25, 0.5, 1.0)) for _ in range(2))
                      for _ in range(n_worlds))
        sensors = []
        for sensor_index in range(2):
            accuracy = rng.choice((0.55, 0.7, 0.9, 1.0))
            likelihood = tuple(
                tuple(accuracy if (z + sensor_index) % 2 == y else 1.0 - accuracy
                      for z in range(n_worlds))
                for y in range(2)
            )
            sensors.append(InspectionSensor(
                f"s{sensor_index}", rng.choice((0.0, 0.5, 1.5)), likelihood
            ))
        epsilon = rng.choice((0.25, 0.5, 0.75, 1.0))
        actual = solve_pandora_frontier(prior, ("a", "b"), costs, risks,
                                        sensors, epsilon)
        exhaustive = _exhaustive(prior, costs, risks, sensors)
        assert {
            (round(x.expected_cost, 10), round(x.violation_probability, 10))
            for x in actual.frontier
        } == _nondominated(exhaustive)
        exact_deterministic = min(
            (x for x in exhaustive if x.violation_probability <= epsilon + 1e-12),
            key=lambda x: (x.expected_cost, x.violation_probability),
            default=None,
        )
        if exact_deterministic is None:
            assert actual.deterministic is None
        else:
            assert actual.deterministic is not None
            assert actual.deterministic.expected_cost == pytest.approx(exact_deterministic.expected_cost)
            assert actual.deterministic.violation_probability == pytest.approx(exact_deterministic.violation_probability)
        random_reference = _randomized_reference(actual.frontier, epsilon)
        if random_reference is None:
            assert actual.randomized_cost is None
            assert actual.randomized_violation_probability is None
        else:
            assert actual.randomized_cost == pytest.approx(random_reference[0])
            assert actual.randomized_violation_probability == pytest.approx(random_reference[1])


def test_invalid_sensor_likelihood_is_rejected():
    with pytest.raises(ValueError, match="sum to 1"):
        solve_pandora_frontier(
            (1.0,), ("a",), ((1.0,),), ((0.0,),),
            (InspectionSensor("bad", 0.1, ((0.8,),)),), 0.1,
        )


def test_recurrent_horizon_one_matches_static_shared_chance_frontier():
    prior = (0.5, 0.5)
    actions = ("safe", "risky")
    costs = ((2.0, 0.0), (2.0, 0.0))
    risks = ((0.0, 1.0), (0.0, 1.0))
    sensor = InspectionSensor("state", 0.1, ((1.0, 0.0), (0.0, 1.0)))
    static = solve_pandora_frontier(prior, actions, costs, risks, (sensor,), 0.5)
    recurrent = solve_recurrent_pandora_frontier(
        prior, ((1.0, 0.0), (0.0, 1.0)), actions, costs, risks,
        (sensor,), horizon=1, chance_limit=0.5,
    )
    assert recurrent.deterministic_expected_cost == pytest.approx(
        static.deterministic.expected_cost
    )
    assert recurrent.deterministic_violation_probability == pytest.approx(
        static.deterministic.violation_probability
    )
    assert recurrent.randomized_expected_cost == pytest.approx(static.randomized_cost)
    assert recurrent.randomized_violation_probability == pytest.approx(
        static.randomized_violation_probability
    )


def test_recurrent_risk_neutral_dp_matches_independent_belief_tree_solver():
    prior = (0.5, 0.5)
    transition = ((0.95, 0.05), (0.05, 0.95))
    costs = ((0.0, 6.0), (10.0, 0.0))
    sensor = InspectionSensor("current-state", 0.5, ((0.8, 0.2), (0.2, 0.8)))
    switching = ((0.0, 1.0), (1.0, 0.0))
    reference = solve_finite_horizon(
        prior, transition, costs, (sensor,), horizon=3,
        switching_cost=switching,
    )
    frontier = solve_recurrent_pandora_frontier(
        prior, transition, ("a", "b"), costs,
        ((0.0, 0.0), (0.0, 0.0)), (sensor,), horizon=3,
        chance_limit=1.0, switching_cost=switching,
    )
    assert frontier.deterministic_expected_cost == pytest.approx(reference.value)


def test_recurrent_chance_limit_bounds_probability_of_any_violation():
    result = solve_recurrent_pandora_frontier(
        (1.0,), ((1.0,),), ("only",), ((1.0,),), ((0.1,),), (),
        horizon=2, chance_limit=0.15,
    )
    assert result.deterministic is None
    assert result.randomized_expected_cost is None


def test_recurrent_switching_cost_is_charged_when_placement_changes():
    result = solve_recurrent_pandora_frontier(
        (1.0, 0.0), ((0.0, 1.0), (1.0, 0.0)), ("a", "b"),
        ((0.0, 10.0), (10.0, 0.0)), ((0.0, 0.0), (0.0, 0.0)),
        (), horizon=2, chance_limit=0.0,
        switching_cost=((0.0, 0.4), (0.4, 0.0)), previous_action=0,
    )
    assert result.deterministic_expected_cost == pytest.approx(0.4)
    assert result.deterministic.policy[1] == 0
    no_failure_child = result.deterministic.policy[2][0][1]
    assert no_failure_child[1] == 1


def test_recurrent_shared_risk_frontier_matches_unpruned_tree_enumeration():
    prior = (0.55, 0.45)
    transition = ((0.9, 0.1), (0.2, 0.8))
    actions = ("cheap", "safe")
    costs = ((0.0, 2.0), (1.0, 3.0))
    risks = ((0.6, 0.0), (0.4, 0.0))
    sensor = InspectionSensor("noisy-state", 0.15, ((0.8, 0.2), (0.2, 0.8)))
    switching = ((0.0, 0.1), (0.1, 0.0))
    epsilon = 0.35
    actual = solve_recurrent_pandora_frontier(
        prior, transition, actions, costs, risks, (sensor,), 2, epsilon, switching
    )
    all_policies = _recurrent_exhaustive(
        prior, transition, costs, risks, (sensor,), 2, switching
    )
    projected = [(math.fsum(prior[z] * c[z] for z in range(2)),
                  math.fsum(prior[z] * v[z] for z in range(2)))
                 for c, v, _ in all_policies]
    feasible = [(c, v) for c, v in projected if v <= epsilon + 1e-12]
    expected_deterministic = min(feasible, key=lambda x: (x[0], x[1]))
    assert actual.deterministic_expected_cost == pytest.approx(expected_deterministic[0])
    assert actual.deterministic_violation_probability == pytest.approx(expected_deterministic[1])
    reference_randomized = _randomized_reference(
        tuple(PolicySignature(c, v, p) for (c, v), (_, _, p) in zip(projected, all_policies)),
        epsilon,
    )
    assert actual.randomized_expected_cost == pytest.approx(reference_randomized[0])
    assert actual.randomized_violation_probability == pytest.approx(reference_randomized[1])


def test_recurrent_frontier_matches_feedback_price_search_and_unpruned_tree():
    # Regression case found by independent seeded cross-check. The outcome of
    # each placement is observed, so the next sensor/placement decision may
    # differ after violation and nonviolation.
    prior = (0.23796462709189137, 0.7620353729081086)
    transition = (
        (0.5442292252959519, 0.45577077470404814),
        (0.36995516654807925, 0.6300448334519207),
    )
    costs = (
        (2.415680154384778, 2.502881216432216),
        (0.26211543695925243, 0.05267196621949655),
    )
    risks = (
        (0.83746908209646, 0.25935401432800764),
        (0.23433096104669637, 0.9956448355104628),
    )
    sensors = (
        InspectionSensor("s0", 0.14290596260980049,
                         ((0.47026350752244794, 0.8364614512743888),
                          (0.5297364924775521, 0.16353854872561124))),
        InspectionSensor("s1", 0.19045819748555654,
                         ((0.6390681405441619, 0.15061642402352393),
                          (0.36093185945583806, 0.8493835759764761))),
    )
    switching = ((0.0, 0.0), (0.0, 0.0))
    epsilon = 0.8680453071432968

    frontier = solve_recurrent_pandora_frontier(
        prior, transition, ("a", "b"), costs, risks, sensors, 2, epsilon,
        switching,
    )
    priced = solve_risk_constrained_pandora(
        prior, transition, ("a", "b"), costs, risks, sensors, 2, epsilon,
        switching, max_price_iterations=60, absolute_duality_gap=1e-10,
        relative_duality_gap=1e-10,
    )
    exhaustive = _recurrent_exhaustive(
        prior, transition, costs, risks, sensors, 2, switching,
    )
    projected = [
        (math.fsum(prior[z] * c[z] for z in range(2)),
         math.fsum(prior[z] * r[z] for z in range(2)), policy)
        for c, r, policy in exhaustive
    ]
    # Root randomization only needs the nondominated expected (cost, risk)
    # points. Reduce the exhaustive signatures before the pairwise lottery
    # check so the reference remains bounded despite enumerating every tree.
    nondominated = []
    best_cost = math.inf
    for cost, risk, policy in sorted(projected, key=lambda x: (x[1], x[0], repr(x[2]))):
        if cost < best_cost - 1e-12:
            nondominated.append((cost, risk, policy))
            best_cost = cost
    expected_randomized = _randomized_reference(
        tuple(PolicySignature(c, r, policy) for c, r, policy in nondominated),
        epsilon,
    )
    assert frontier.randomized_expected_cost == pytest.approx(
        expected_randomized[0], abs=1e-10
    )
    assert frontier.randomized_violation_probability == pytest.approx(
        expected_randomized[1], abs=1e-10
    )
    assert priced.expected_cost == pytest.approx(expected_randomized[0], abs=1e-9)
    assert priced.violation_probability == pytest.approx(expected_randomized[1], abs=1e-9)


def test_price_search_matches_exact_static_shared_chance_frontier():
    prior = (0.5, 0.5)
    actions = ("safe", "cheap")
    costs = ((2.0, 0.0), (2.0, 0.0))
    risks = ((0.0, 1.0), (0.0, 1.0))
    sensor = InspectionSensor("state", 0.1, ((1.0, 0.0), (0.0, 1.0)))
    expected = solve_pandora_frontier(prior, actions, costs, risks, (sensor,), 0.5)
    actual = solve_risk_constrained_pandora(
        prior, ((1.0, 0.0), (0.0, 1.0)), actions, costs, risks,
        (sensor,), horizon=1, chance_limit=0.5,
    )
    assert actual.feasible
    assert actual.expected_cost == pytest.approx(expected.randomized_cost)
    assert 0 <= actual.inspection_cost <= actual.expected_cost
    assert actual.violation_probability == pytest.approx(
        expected.randomized_violation_probability
    )
    assert actual.duality_gap <= 1e-6


def test_dominated_action_reduction_preserves_recurrent_policy_and_maps_indices():
    prior = (0.55, 0.45)
    transition = ((0.9, 0.1), (0.2, 0.8))
    actions = ("dominated", "safe", "cheap")
    costs = ((3.0, 2.0, 0.0), (4.0, 2.0, 1.0))
    risks = ((0.0, 0.0, 0.8), (0.0, 0.0, 0.7))
    sensor = InspectionSensor("noisy", 0.15, ((0.8, 0.2), (0.2, 0.8)))
    switching = ((0.0, 0.0, 0.0),) * 3
    exact = solve_risk_constrained_pandora(
        prior, transition, actions, costs, risks, (sensor,), 2, 0.35, switching
    )
    reduced = solve_risk_constrained_pandora(
        prior, transition, actions, costs, risks, (sensor,), 2, 0.35, switching,
        prune_dominated_actions=True,
    )
    assert reduced.expected_cost == pytest.approx(exact.expected_cost)
    assert reduced.violation_probability == pytest.approx(exact.violation_probability)
    assert reduced.inspection_cost == pytest.approx(exact.inspection_cost)
    assert reduced.duality_gap == pytest.approx(exact.duality_gap, abs=1e-10)
    assert reduced.original_action_count == 3
    assert reduced.retained_action_count == 2

    def check_indices(policy):
        if policy[0] == 0:
            assert 0 <= policy[1] < len(actions)
            for _, child in policy[2]:
                check_indices(child)
        elif policy[0] == 1:
            for _, child in policy[2]:
                check_indices(child)

    for _, policy in reduced.policy_mixture:
        check_indices(policy)


def test_statewise_safer_action_is_not_dominant_when_slo_outcome_is_observed():
    # The risky action is a perfect state probe. A cheaper/safer action has a
    # different outcome likelihood and cannot replace it in the recurrent DP.
    prior = (0.5, 0.5)
    transition = ((1.0, 0.0), (0.0, 1.0))
    actions = ("probe", "safe", "choose_state_0", "choose_state_1")
    costs = (
        (1.5, 1.0, 0.0, 10.0),
        (1.5, 1.0, 10.0, 0.0),
    )
    risks = (
        (0.0, 0.0, 0.0, 0.0),
        (1.0, 0.0, 0.0, 0.0),
    )
    exact = solve_risk_constrained_pandora(
        prior, transition, actions, costs, risks, (), 2, 1.0
    )
    screened = solve_risk_constrained_pandora(
        prior, transition, actions, costs, risks, (), 2, 1.0,
        prune_dominated_actions=True,
    )
    assert exact.expected_cost == pytest.approx(1.5)
    assert exact.violation_probability == pytest.approx(0.5)
    assert screened.expected_cost == pytest.approx(exact.expected_cost)
    assert screened.retained_action_count == 4


def test_dominated_action_reduction_rejects_nonzero_switching_costs():
    with pytest.raises(ValueError, match="requires zero switching costs"):
        solve_risk_constrained_pandora(
            (0.5, 0.5), ((1.0, 0.0), (0.0, 1.0)), ("a", "b"),
            ((0.0, 1.0), (0.0, 1.0)), ((0.0, 0.0), (0.0, 0.0)), (),
            1, 0.0, ((0.0, 0.1), (0.1, 0.0)), prune_dominated_actions=True,
        )


@pytest.mark.parametrize("seed", range(8))
def test_dominated_action_reduction_matches_unreduced_random_instances(seed):
    rng = random.Random(seed + 800)
    prior = (0.2, 0.5, 0.3)
    transition = ((0.8, 0.1, 0.1), (0.1, 0.8, 0.1), (0.1, 0.2, 0.7))
    actions = tuple(f"a{i}" for i in range(5))
    costs = tuple(tuple(float(rng.randrange(0, 8)) for _ in actions)
                  for _ in prior)
    risks = tuple(tuple(rng.choice((0.0, 0.2, 0.7)) for _ in actions)
                  for _ in prior)
    sensors = (InspectionSensor(
        "s", 0.1, ((0.8, 0.2, 0.4), (0.2, 0.8, 0.6))
    ),)
    switching = tuple(tuple(0.0 for _ in actions) for _ in actions)
    exact = solve_risk_constrained_pandora(
        prior, transition, actions, costs, risks, sensors, 2, 0.5, switching
    )
    reduced = solve_risk_constrained_pandora(
        prior, transition, actions, costs, risks, sensors, 2, 0.5, switching,
        prune_dominated_actions=True,
    )
    assert reduced.feasible == exact.feasible
    assert reduced.expected_cost == pytest.approx(exact.expected_cost, abs=1e-9)
    assert reduced.violation_probability == pytest.approx(
        exact.violation_probability, abs=1e-9
    )
    assert reduced.inspection_cost == pytest.approx(exact.inspection_cost, abs=1e-9)


def test_price_search_enforces_any_violation_risk_over_recurrent_horizon():
    sensor = InspectionSensor("current", 0.1, ((1.0, 0.0), (0.0, 1.0)))
    actual = solve_risk_constrained_pandora(
        (0.5, 0.5), ((0.9, 0.1), (0.1, 0.9)),
        ("safe", "cheap"), ((2.0, 0.0), (2.0, 0.0)),
        ((0.0, 0.6), (0.0, 0.6)), (sensor,), horizon=2,
        chance_limit=0.2,
    )
    assert actual.feasible
    assert actual.violation_probability <= 0.2 + 1e-10
    assert actual.duality_gap is not None and actual.duality_gap >= 0


def test_price_search_rejects_malformed_transition():
    with pytest.raises(ValueError, match="row-stochastic"):
        solve_risk_constrained_pandora(
            (1.0,), ((0.8,),), ("only",), ((1.0,),), ((0.0,),),
            (), horizon=1, chance_limit=0.0,
        )


def test_price_search_matches_frontier_on_seeded_one_epoch_instances():
    rng = random.Random(12062026)
    for case_index in range(24):
        n_states = 3
        prior = [rng.randint(1, 9) for _ in range(n_states)]
        prior = tuple(x / sum(prior) for x in prior)
        costs = tuple(tuple(float(rng.randint(0, 9)) for _ in range(2))
                      for _ in range(n_states))
        risks = tuple(tuple(rng.choice((0.0, 0.25, 0.5, 1.0)) for _ in range(2))
                      for _ in range(n_states))
        q = 0
        sensors = (InspectionSensor(
            "s0", rng.choice((0.0, 0.5, 2.0)), tuple(
                tuple((0.8 if (z + q) % 2 == y else 0.2) for z in range(n_states))
                for y in range(2)
            )
        ),)
        epsilon = rng.choice((0.2, 0.4, 0.6, 0.8, 1.0))
        exact = solve_pandora_frontier(
            prior, ("a", "b"), costs, risks, sensors, epsilon
        )
        priced = solve_risk_constrained_pandora(
            prior, tuple(tuple(float(i == j) for j in range(n_states))
                         for i in range(n_states)),
            ("a", "b"), costs, risks, sensors, 1, epsilon,
        )
        assert (priced.expected_cost is None) == (exact.randomized_cost is None)
        if priced.expected_cost is not None:
            assert priced.expected_cost == pytest.approx(
                exact.randomized_cost, abs=1e-8
            )
            assert priced.violation_probability == pytest.approx(
                exact.randomized_violation_probability, abs=1e-8
            )


def test_recurrent_price_dp_matches_independent_state_tree_enumeration():
    prior = (0.6, 0.4)
    transition = ((0.85, 0.15), (0.25, 0.75))
    costs = ((0.0, 2.0), (1.0, 3.0))
    risks = ((0.35, 0.0), (0.6, 0.0))
    switching = ((0.0, 0.2), (0.1, 0.0))
    sensor = InspectionSensor("noisy", 0.15, ((0.8, 0.2), (0.2, 0.8)))
    horizon, price = 2, 1.7

    def enumerate_state_vectors(remaining, previous, failed_before):
        if remaining == 0:
            return [((0.0, 0.0),
                     (float(failed_before), float(failed_before)))]
        results = []
        choices = ((0.0, ((1.0, 1.0),)),
                   (sensor.cost, sensor.likelihood))
        for fee, likelihoods in choices:
            by_outcome = []
            for likelihood in likelihoods:
                branch_options = []
                for action in range(2):
                    event_options = []
                    for failed_now in (False, True):
                        event_options.append(enumerate_state_vectors(
                            remaining - 1, action, failed_before or failed_now
                        ))
                    for future_success, future_failure in product(*event_options):
                        vector_cost, vector_risk = [], []
                        for z in range(2):
                            p_fail = risks[z][action]
                            futures = ((1.0 - p_fail, future_success),
                                       (p_fail, future_failure))
                            expected_cost = math.fsum(
                                pe * math.fsum(transition[z][zp] * fc[zp]
                                               for zp in range(2))
                                for pe, (fc, _) in futures
                            )
                            expected_risk = math.fsum(
                                pe * math.fsum(transition[z][zp] * fr[zp]
                                               for zp in range(2))
                                for pe, (_, fr) in futures
                            )
                            switch = (0.0 if previous is None
                                      else switching[previous][action])
                            vector_cost.append(costs[z][action] + switch + expected_cost)
                            vector_risk.append(expected_risk)
                        branch_options.append((tuple(vector_cost), tuple(vector_risk)))
                by_outcome.append(branch_options)
            for chosen in product(*by_outcome):
                state_cost = tuple(
                    fee + math.fsum(likelihoods[y][z] * chosen[y][0][z]
                                    for y in range(len(likelihoods)))
                    for z in range(2)
                )
                state_risk = tuple(
                    math.fsum(likelihoods[y][z] * chosen[y][1][z]
                              for y in range(len(likelihoods)))
                    for z in range(2)
                )
                results.append((state_cost, state_risk))
        return results

    exact = enumerate_state_vectors(horizon, None, False)
    expected_scalar = min(
        math.fsum(prior[z] * (c[z] + price * r[z]) for z in range(2))
        for c, r in exact
    )
    actual, _ = solve_lagrangian_policy(
        prior, transition, ("cheap", "safe"), costs, risks,
        (sensor,), horizon, price, switching,
    )
    assert actual.scalarized_value == pytest.approx(expected_scalar)
