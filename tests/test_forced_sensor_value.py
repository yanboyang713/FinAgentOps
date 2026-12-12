"""Checks for the small-instance forced-observation diagnostic."""
import math

from scripts.evaluate_forced_sensor_value import best_policy, forced_sensor_signatures
from finagentops.simulation.pandora_frontier import (
    InspectionSensor,
    PolicySignature,
    solve_pandora_frontier,
)


def test_forced_sensor_enumeration_matches_optional_exact_solver():
    prior = (0.5, 0.5)
    actions = ("east", "west")
    costs = ((0.0, 4.0), (3.0, 0.0))
    risks = ((0.0, 0.3), (0.3, 0.0))
    sensor = InspectionSensor("noisy", 0.02, ((0.9, 0.2), (0.1, 0.8)))
    epsilon = 0.15

    no_signal = solve_pandora_frontier(prior, actions, costs, risks, (), epsilon)
    forced = forced_sensor_signatures(prior, actions, costs, risks, sensor)
    assert forced
    # A signal-ignoring map is feasible by construction, though it can be
    # dominated and therefore absent from the returned forced-policy frontier.
    assert no_signal.deterministic is not None
    forced_det = best_policy(forced, epsilon, randomized=False)
    assert forced_det is not None
    gross = no_signal.deterministic.expected_cost - forced_det[0]
    total_with_fee = forced_det[0] + sensor.cost
    net = gross - sensor.cost
    assert math.isclose(no_signal.deterministic.expected_cost - total_with_fee,
                        net, rel_tol=1e-12, abs_tol=1e-14)

    charged = tuple(PolicySignature(x.expected_cost + sensor.cost,
                                    x.violation_probability, x.policy)
                    for x in forced)
    exact = solve_pandora_frontier(prior, actions, costs, risks, (sensor,), epsilon)
    for randomized, oracle in (
        (False, (exact.deterministic.expected_cost, exact.deterministic.violation_probability)),
        (True, (exact.randomized_cost, exact.randomized_violation_probability)),
    ):
        enum = best_policy((*no_signal.frontier, *charged), epsilon,
                           randomized=randomized)
        assert enum is not None and oracle[0] is not None
        assert math.isclose(enum[0], oracle[0], rel_tol=1e-10, abs_tol=1e-12)
        assert math.isclose(enum[1], oracle[1], rel_tol=1e-10, abs_tol=1e-12)
