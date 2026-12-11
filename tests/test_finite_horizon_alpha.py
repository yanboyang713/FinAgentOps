"""Cross-checks for two-state lower-envelope finite-horizon DP."""

import numpy as np
import pytest

from finagentops.simulation.finite_horizon_alpha import (
    _prune_two_state,
    solve_finite_horizon_alpha,
)
from finagentops.simulation.finite_horizon_information import (
    Sensor,
    solve_finite_horizon,
)


def test_alpha_solver_matches_reachable_belief_tree_for_fixed_models():
    prior = (0.5, 0.5)
    costs = ((0.0, 10.0), (6.0, 0.0))
    switching = ((0.0, 1.0), (1.0, 0.0))
    sensors = (
        Sensor("noisy", 0.4, ((0.75, 0.25), (0.25, 0.75))),
        Sensor("cheap-blunt", 0.1, ((0.6, 0.4), (0.4, 0.6))),
    )
    for persistence in (0.5, 0.8, 0.95):
        transition = ((persistence, 1 - persistence), (1 - persistence, persistence))
        for horizon in (1, 2, 3, 4):
            recursive = solve_finite_horizon(
                prior, transition, costs, sensors, horizon, switching
            )
            alpha = solve_finite_horizon_alpha(
                prior, transition, costs, sensors, horizon, switching
            )
            assert alpha.value == pytest.approx(recursive.value, abs=1e-9)


def test_alpha_solver_matches_recursive_solver_for_seeded_random_models():
    rng = np.random.default_rng(20261211)
    for _ in range(25):
        prior = tuple(rng.dirichlet(np.ones(2)))
        transition = tuple(tuple(row) for row in (
            rng.dirichlet(np.ones(2)), rng.dirichlet(np.ones(2))
        ))
        costs = tuple(tuple(row) for row in rng.uniform(-2, 8, size=(2, 2)))
        fee = float(rng.uniform(0, 1.5))
        accuracy = float(rng.uniform(0.5, 1))
        sensor = Sensor(
            "binary", fee,
            ((accuracy, 1 - accuracy), (1 - accuracy, accuracy)),
        )
        switch_fee = float(rng.uniform(0, 2))
        switching = ((0.0, switch_fee), (switch_fee, 0.0))
        horizon = int(rng.integers(1, 5))
        previous = None if rng.random() < 0.5 else int(rng.integers(0, 2))
        recursive = solve_finite_horizon(
            prior, transition, costs, (sensor,), horizon, switching, previous
        )
        alpha = solve_finite_horizon_alpha(
            prior, transition, costs, (sensor,), horizon, switching, previous
        )
        assert alpha.value == pytest.approx(recursive.value, abs=2e-8)


def test_alpha_solver_rejects_more_than_two_states():
    with pytest.raises(ValueError, match="exactly two states"):
        solve_finite_horizon_alpha(
            (1 / 3, 1 / 3, 1 / 3),
            ((1 / 3, 1 / 3, 1 / 3),) * 3,
            ((0.0, 1.0, 2.0),),
            (),
            1,
        )


def test_lower_envelope_pruning_preserves_values_over_the_belief_simplex():
    rng = np.random.default_rng(20261212)
    beliefs = np.linspace(0, 1, 1001)
    for _ in range(100):
        candidates = [tuple(row) for row in rng.normal(size=(30, 2))]
        retained = _prune_two_state(candidates)
        before = np.min([
            [x * v[0] + (1 - x) * v[1] for v in candidates]
            for x in beliefs
        ], axis=1)
        after = np.min([
            [x * v[0] + (1 - x) * v[1] for v in retained]
            for x in beliefs
        ], axis=1)
        assert np.allclose(before, after, rtol=1e-10, atol=1e-10)


def test_lower_envelope_pruning_handles_parallel_and_endpoint_ties():
    candidates = [
        (0.0, 1.0), (1.0, 0.0), (0.5, 0.5),
        (0.0, 1.0), (0.2, 0.8), (0.2, 0.8),
    ]
    retained = _prune_two_state(candidates)
    for belief in (0.0, 0.25, 0.5, 0.75, 1.0):
        original = min(belief * x + (1 - belief) * y for x, y in candidates)
        pruned = min(belief * x + (1 - belief) * y for x, y in retained)
        assert pruned == pytest.approx(original)
