import pytest
import numpy as np
from itertools import product

from finagentops.simulation.finite_horizon_information import (
    Sensor,
    solve_finite_horizon,
    solve_myopic_inspection,
    solve_no_inspection,
    solve_perfect_current_observation,
    stale_information_voi_upper_bounds,
)


PRIOR = (0.5, 0.5)
COSTS = ((0.0, 10.0), (6.0, 0.0))
SWITCH = ((0.0, 1.0), (1.0, 0.0))
IDENTITY = ((1.0, 0.0), (0.0, 1.0))


def test_one_period_noisy_voi_and_inspection_fee_exactly():
    noisy = Sensor("noisy", 0.3, ((0.8, 0.2), (0.2, 0.8)))
    baseline = solve_no_inspection(PRIOR, IDENTITY, COSTS, horizon=1)
    observed = solve_finite_horizon(PRIOR, IDENTITY, COSTS, (noisy,), horizon=1)
    perfect = solve_perfect_current_observation(PRIOR, IDENTITY, COSTS, horizon=1)
    assert baseline == pytest.approx(3.0)
    assert observed.value == pytest.approx(1.9)
    assert observed.inspect == "noisy"
    assert observed.expected_inspections == pytest.approx(1.0)
    assert observed.expected_switches == pytest.approx(0.0)
    assert observed.probability_any_switch == pytest.approx(0.0)
    assert perfect == pytest.approx(0.0)
    assert 0 <= baseline - observed.value <= baseline - perfect


def test_relative_tolerance_does_not_suppress_small_usd_scale_voi():
    tiny_costs = ((0.0, 2e-13), (2e-13, 0.0))
    sensor = Sensor("exact", 0.0, IDENTITY)
    result = solve_finite_horizon(PRIOR, IDENTITY, tiny_costs, (sensor,), 1)
    assert result.inspect == "exact"
    assert result.value == pytest.approx(0.0, abs=1e-25)


def test_perfect_information_bound_accepts_previous_action_switch_charge():
    perfect_with_history = solve_perfect_current_observation(
        PRIOR, IDENTITY, COSTS, horizon=1, switching_cost=SWITCH, previous_action=0
    )
    assert perfect_with_history == pytest.approx(0.5)


def test_nonzero_switching_diagonal_is_rejected():
    with pytest.raises(ValueError, match="diagonal must be zero"):
        solve_finite_horizon(PRIOR, IDENTITY, COSTS, (), 1, ((0.1, 1), (1, 0)))


def test_expensive_inspection_is_rejected_and_perfect_information_is_lower_bound():
    expensive = Sensor("expensive", 100.0, ((0.8, 0.2), (0.2, 0.8)))
    baseline = solve_no_inspection(PRIOR, IDENTITY, COSTS, horizon=3, switching_cost=SWITCH)
    result = solve_finite_horizon(PRIOR, IDENTITY, COSTS, (expensive,), horizon=3, switching_cost=SWITCH)
    perfect = solve_perfect_current_observation(PRIOR, IDENTITY, COSTS, horizon=3, switching_cost=SWITCH)
    assert result.inspect is None
    assert result.value == pytest.approx(baseline)
    assert perfect <= baseline


def test_myopic_policy_matches_optimal_at_horizon_one():
    sensor = Sensor("noisy", 0.3, ((0.8, 0.2), (0.2, 0.8)))
    exact = solve_finite_horizon(PRIOR, IDENTITY, COSTS, (sensor,), horizon=1)
    myopic = solve_myopic_inspection(PRIOR, IDENTITY, COSTS, (sensor,), horizon=1)
    assert myopic == exact


def test_persistent_state_makes_myopic_fee_stop_suboptimal_over_recurrence():
    sticky = ((0.99, 0.01), (0.01, 0.99))
    sensor = Sensor("noisy", 2.0, ((0.8, 0.2), (0.2, 0.8)))
    exact = solve_finite_horizon(PRIOR, sticky, COSTS, (sensor,), horizon=3, switching_cost=SWITCH)
    myopic = solve_myopic_inspection(PRIOR, sticky, COSTS, (sensor,), horizon=3, switching_cost=SWITCH)
    sensor_myopic = solve_myopic_inspection(
        PRIOR, sticky, COSTS, (sensor,), horizon=3, switching_cost=SWITCH,
        optimize_actions_for_continuation=True,
    )
    # Immediate gross VOI is 1.4 < fee 2, so the myopic rule never inspects.
    # The exact policy pays once to reuse the signal under persistent state.
    assert myopic.inspect is None
    assert myopic.expected_inspections == pytest.approx(0)
    assert myopic.value == pytest.approx(9.0)
    assert sensor_myopic.value == pytest.approx(9.0)
    assert exact.inspect == "noisy"
    assert exact.value == pytest.approx(6.94304)
    assert exact.value < myopic.value


def test_action_lookahead_counterexample_with_switching_costs():
    """Immediate operating-cost choices can incur avoidable future switching."""
    prior = (0.804131592039674, 0.195868407960326)
    persistence = 0.6945155869161852
    transition = ((persistence, 1 - persistence),
                  (1 - persistence, persistence))
    operating = ((0.0, 11.42629321190308), (4.89903763732355, 0.0))
    switching = ((0.0, 3.237193219750708), (3.237193219750708, 0.0))
    sensor = Sensor(
        "s", 0.952236545844729,
        ((0.7030828439370225, 0.2969171560629775),
         (0.2969171560629775, 0.7030828439370225)),
    )
    exact = solve_finite_horizon(prior, transition, operating, (sensor,), 5, switching)
    myopic = solve_myopic_inspection(prior, transition, operating, (sensor,), 5, switching)
    sensor_myopic_with_action_lookahead = solve_myopic_inspection(
        prior, transition, operating, (sensor,), 5, switching,
        optimize_actions_for_continuation=True,
    )
    assert exact.value == pytest.approx(14.6645345735)
    assert myopic.value == pytest.approx(18.5330567413)
    assert sensor_myopic_with_action_lookahead.value == pytest.approx(exact.value)


def test_markov_state_decay_does_not_reuse_old_observation_as_current_truth():
    sensor = Sensor("measure", 0.0, ((0.99, 0.01), (0.01, 0.99)))
    sticky = ((0.95, 0.05), (0.05, 0.95))
    alternating = ((0.05, 0.95), (0.95, 0.05))
    sticky_value = solve_finite_horizon(PRIOR, sticky, COSTS, (sensor,), horizon=2, switching_cost=SWITCH).value
    alternating_value = solve_finite_horizon(PRIOR, alternating, COSTS, (sensor,), horizon=2, switching_cost=SWITCH).value
    assert sticky_value <= solve_no_inspection(PRIOR, sticky, COSTS, 2, SWITCH)
    assert alternating_value <= solve_no_inspection(PRIOR, alternating, COSTS, 2, SWITCH)
    assert sticky_value != pytest.approx(alternating_value)


def test_invalid_sensor_probability_is_rejected():
    invalid = Sensor("invalid", 1.0, ((0.7, 0.2), (0.1, 0.7)))
    with pytest.raises(ValueError, match="sum to one"):
        solve_finite_horizon(PRIOR, IDENTITY, COSTS, (invalid,), horizon=1)


def test_randomized_small_models_respect_no_info_and_perfect_info_bounds():
    """Seeded exact checks: optional signals are between no-info and free PI."""
    rng = np.random.default_rng(20261211)
    for _ in range(50):
        prior = rng.dirichlet(np.ones(2))
        transition = np.vstack([rng.dirichlet(np.ones(2)) for _ in range(2)])
        operating = rng.uniform(-1.0, 10.0, size=(2, 2))
        switch_fee = float(rng.uniform(0.0, 3.0))
        switching = ((0.0, switch_fee), (switch_fee, 0.0))
        accuracy = float(rng.uniform(0.5, 1.0))
        sensor_fee = float(rng.uniform(0.0, 2.0))
        sensor = Sensor("binary", sensor_fee,
                        ((accuracy, 1 - accuracy), (1 - accuracy, accuracy)))
        horizon = int(rng.integers(1, 5))

        exact = solve_finite_horizon(
            prior, transition, operating, (sensor,), horizon, switching
        ).value
        no_information = solve_no_inspection(
            prior, transition, operating, horizon, switching
        )
        free_perfect = solve_perfect_current_observation(
            prior, transition, operating, horizon, switching
        )
        assert free_perfect <= exact + 1e-9
        assert exact <= no_information + 1e-9


def test_stale_signal_voi_bound_decays_by_markov_contraction():
    perfect_sensor = Sensor("perfect", 7.0, IDENTITY)
    persistent = ((0.9, 0.1), (0.1, 0.9))
    mismatch_costs = ((0.0, 1.0), (1.0, 0.0))
    bounds = stale_information_voi_upper_bounds(
        PRIOR, persistent, mismatch_costs, perfect_sensor, epochs=4
    )
    assert bounds == pytest.approx((0.5, 0.4, 0.32, 0.256))


def test_stale_signal_bound_covers_random_single_decision_instances():
    rng = np.random.default_rng(271828)
    for _ in range(30):
        prior = rng.dirichlet(np.ones(3))
        transition = np.vstack([rng.dirichlet(np.ones(3)) for _ in range(3)])
        costs = rng.uniform(0.0, 10.0, size=(3, 3))
        likelihood = np.vstack([rng.dirichlet(np.ones(3)) for _ in range(3)]).T
        sensor = Sensor("noisy", 0.0, tuple(map(tuple, likelihood)))
        bounds = stale_information_voi_upper_bounds(
            prior, transition, costs, sensor, epochs=4
        )
        for lag, bound in enumerate(bounds):
            kernel = np.linalg.matrix_power(transition, lag)
            prior_now = prior @ kernel
            no_signal_cost = float(np.min(costs @ prior_now))
            with_signal_cost = 0.0
            for row in likelihood:
                joint = prior * row
                probability = float(joint.sum())
                if probability:
                    posterior_now = (joint @ kernel) / probability
                    with_signal_cost += probability * float(np.min(costs @ posterior_now))
            gross_voi = no_signal_cost - with_signal_cost
            assert -1e-10 <= gross_voi <= bound + 1e-9


def test_two_period_dynamic_program_matches_exhaustive_policy_tree():
    transition = ((0.8, 0.2), (0.2, 0.8))
    sensor = Sensor("noisy", 0.4, ((0.75, 0.25), (0.25, 0.75)))
    horizon = 2

    def exhaustive(belief, previous, period):
        best = float("inf")
        # Enumerate the two available inspection decisions at every reached
        # information node, then enumerate all current placement choices.
        for inspect in (False, True):
            branches = [(1.0, belief)]
            fee = 0.0
            if inspect:
                fee = sensor.cost
                branches = []
                for likelihood in sensor.likelihood:
                    joint = [belief[z] * likelihood[z] for z in range(len(belief))]
                    probability = sum(joint)
                    if probability:
                        branches.append((probability, [x / probability for x in joint]))
            branch_cost = 0.0
            for probability, posterior in branches:
                action_cost = float("inf")
                for action in range(len(COSTS)):
                    immediate = sum(posterior[z] * COSTS[action][z] for z in range(len(belief)))
                    if previous is not None:
                        immediate += SWITCH[previous][action]
                    if period < horizon:
                        next_belief = [
                            sum(posterior[z] * transition[z][z_next] for z in range(len(belief)))
                            for z_next in range(len(belief))
                        ]
                        future = exhaustive(next_belief, action, period + 1)
                    else:
                        future = 0.0
                    action_cost = min(action_cost, immediate + future)
                branch_cost += probability * action_cost
            best = min(best, fee + branch_cost)
        return best

    dp = solve_finite_horizon(PRIOR, transition, COSTS, (sensor,), horizon, SWITCH)
    assert dp.value == pytest.approx(exhaustive(list(PRIOR), None, 1))


def test_two_period_dp_matches_direct_latent_trajectory_policy_enumeration():
    """Independently enumerate deterministic observation-contingent policies."""
    transition = ((0.8, 0.2), (0.2, 0.8))
    sensor = Sensor("noisy", 0.4, ((0.75, 0.25), (0.25, 0.75)))
    # A local policy is either (inspect=False, action for no signal) or
    # (inspect=True, action for signal 0, action for signal 1).
    local_policies = [
        (False, (action,)) for action in range(2)
    ] + [
        (True, actions) for actions in product(range(2), repeat=2)
    ]

    def act(policy, signal):
        inspect, actions = policy
        return actions[signal] if inspect else actions[0]

    best = float("inf")
    for first in local_policies:
        inspect_first, first_actions = first
        first_histories = (0, 1) if inspect_first else (None,)
        for continuations in product(local_policies, repeat=len(first_histories)):
            by_history = dict(zip(first_histories, continuations))
            expected = 0.0
            for z1 in range(2):
                y1_values = range(2) if inspect_first else (None,)
                for y1 in y1_values:
                    p_y1 = (sensor.likelihood[y1][z1]
                            if inspect_first else 1.0)
                    history = y1 if inspect_first else None
                    action1 = act(first, y1 if inspect_first else 0)
                    next_policy = by_history[history]
                    inspect_second, _ = next_policy
                    y2_values = range(2) if inspect_second else (None,)
                    for z2 in range(2):
                        p_z2 = transition[z1][z2]
                        for y2 in y2_values:
                            p_y2 = (sensor.likelihood[y2][z2]
                                    if inspect_second else 1.0)
                            action2 = act(next_policy, y2 if inspect_second else 0)
                            path_probability = PRIOR[z1] * p_y1 * p_z2 * p_y2
                            inspection_cost = sensor.cost * (
                                int(inspect_first) + int(inspect_second)
                            )
                            switching_cost = SWITCH[action1][action2]
                            expected += path_probability * (
                                inspection_cost + COSTS[action1][z1]
                                + switching_cost + COSTS[action2][z2]
                            )
            best = min(best, expected)

    result = solve_finite_horizon(PRIOR, transition, COSTS, (sensor,), 2, SWITCH)
    assert result.value == pytest.approx(best)


def test_random_two_period_dps_match_exhaustive_deterministic_policies():
    """Cross-check belief recursion against a separate trajectory enumerator."""
    rng = np.random.default_rng(20261212)
    for _ in range(12):
        prior = rng.dirichlet(np.ones(2))
        transition = np.vstack([rng.dirichlet(np.ones(2)) for _ in range(2)])
        costs = rng.uniform(0.0, 12.0, size=(2, 2))
        switching_fee = float(rng.uniform(0.0, 4.0))
        switching = ((0.0, switching_fee), (switching_fee, 0.0))
        accuracy = float(rng.uniform(0.55, 1.0))
        inspection_fee = float(rng.uniform(0.0, 2.0))
        sensor = Sensor("binary", inspection_fee,
                        ((accuracy, 1.0 - accuracy),
                         (1.0 - accuracy, accuracy)))

        # Enumerate every deterministic local policy: skip and choose one
        # action, or inspect and choose an action for each binary signal.
        local_policies = [
            (False, (action,)) for action in range(2)
        ] + [
            (True, actions) for actions in product(range(2), repeat=2)
        ]

        def selected_action(policy, signal):
            inspect, actions = policy
            return actions[signal] if inspect else actions[0]

        best = float("inf")
        for first in local_policies:
            inspect_first, _ = first
            histories = (0, 1) if inspect_first else (None,)
            for continuations in product(local_policies, repeat=len(histories)):
                by_history = dict(zip(histories, continuations))
                expected = 0.0
                for z1 in range(2):
                    first_signals = range(2) if inspect_first else (None,)
                    for y1 in first_signals:
                        p_y1 = sensor.likelihood[y1][z1] if inspect_first else 1.0
                        history = y1 if inspect_first else None
                        action1 = selected_action(first, y1 if inspect_first else 0)
                        second = by_history[history]
                        inspect_second, _ = second
                        second_signals = range(2) if inspect_second else (None,)
                        for z2 in range(2):
                            for y2 in second_signals:
                                p_y2 = (sensor.likelihood[y2][z2]
                                        if inspect_second else 1.0)
                                action2 = selected_action(second, y2 if inspect_second else 0)
                                probability = prior[z1] * p_y1 * transition[z1][z2] * p_y2
                                episode_cost = (
                                    (inspection_fee if inspect_first else 0.0)
                                    + costs[action1][z1]
                                    + (inspection_fee if inspect_second else 0.0)
                                    + costs[action2][z2]
                                    + switching[action1][action2]
                                )
                                expected += probability * episode_cost
                best = min(best, expected)

        result = solve_finite_horizon(
            prior, transition, costs, (sensor,), horizon=2, switching_cost=switching
        )
        assert result.value == pytest.approx(best, abs=1e-10)


def test_switch_statistics_include_signal_conditioned_first_action():
    sensor = Sensor("state", 0.0, ((1.0, 0.0), (0.0, 1.0)))
    result = solve_finite_horizon(
        PRIOR, IDENTITY, COSTS, (sensor,), horizon=1,
        switching_cost=SWITCH, previous_action=0,
    )
    assert result.inspect == "state"
    assert result.action is None  # the optimal action depends on the signal
    assert result.expected_switches == pytest.approx(0.5)
    assert result.probability_any_switch == pytest.approx(0.5)


def test_nonfinite_sensor_fee_and_empty_action_set_are_rejected():
    bad_fee = Sensor("nan", float("nan"), ((0.8, 0.2), (0.2, 0.8)))
    with pytest.raises(ValueError, match="invalid sensor"):
        solve_finite_horizon(PRIOR, IDENTITY, COSTS, (bad_fee,), horizon=1)
    with pytest.raises(ValueError, match="costs"):
        solve_finite_horizon(PRIOR, IDENTITY, (), (), horizon=1)
    with pytest.raises(ValueError, match="positive integer"):
        solve_finite_horizon(PRIOR, IDENTITY, COSTS, (), horizon=1.5)
