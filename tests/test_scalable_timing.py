"""Hand-calculated regression checks for DAG timing and failure accounting."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from finagentops.simulation.scalable_experiment import (  # noqa: E402
    Infrastructure, PlacementSolver, Site, World, _route_matrices,
    condition_worlds, empirical_upper_cvar, enumerate_worlds_exact,
)
import finagentops.simulation.scalable_experiment as scalable  # noqa: E402


def site(site_id: str, *, provider="p", region="r", zone="a", cpu=1.0,
         hourly=0.36, availability=1.0, egress=0.1):
    return Site(site_id, site_id, provider, region, zone, site_id, 0.0, 0.0,
                cpu, hourly, availability, egress)


def workflow(nodes, edges, observed=10_000.0):
    return {
        "run_id": "timing-test", "pattern": "test", "api_cost_usd": 999.0,
        "observed_service_latency_ms": observed,
        "nodes": [
            {"id": name, "step_id": name, "service_ms": service,
             "api_cost_usd": api}
            for name, service, api in nodes
        ],
        "edges": [
            {"source": src, "target": dst, "payload_bytes": 1000.0}
            for src, dst in edges
        ],
    }


def solver_for(wf, *, site_count=2, link_state=0):
    sites = [site(f"s{i}", provider=f"p{i}", region=f"r{i}")
             for i in range(site_count)]
    infra = Infrastructure(sites, "full_mesh")
    states = tuple(link_state for _ in infra.links)
    routes = {1000.0: _route_matrices(infra, states, 1000.0)}
    world = World(states, tuple(True for _ in sites), routes)
    return PlacementSolver(wf, infra, [world], .5, .9, .1)


class ScalableTimingRegressionTest(unittest.TestCase):
    def test_sequential_colocated_preserves_precedence(self):
        wf = workflow([("a", 10, .01), ("b", 20, .02)], [("a", "b")])
        solver = solver_for(wf)
        solver.evaluate((0, 0))
        self.assertAlmostEqual(solver.cache[(0, 0)][3], 30.0)
        self.assertAlmostEqual(solver.component_cache[(0, 0)]["api_cost_usd"], .03)

    def test_sequential_distributed_adds_network_delay_after_predecessor(self):
        wf = workflow([("a", 10, .01), ("b", 20, .02)], [("a", "b")])
        solver = solver_for(wf)
        solver.evaluate((0, 1))
        # Cross-provider, different-region sites are about 11 ms apart.
        self.assertGreater(solver.cache[(0, 1)][3], 38.0)
        self.assertLess(solver.cache[(0, 1)][3], 41.0)

    def test_parallel_roots_execute_concurrently_under_unlimited_capacity(self):
        wf = workflow([("a", 10, .01), ("b", 25, .02)], [])
        solver = solver_for(wf)
        solver.evaluate((0, 0))
        self.assertAlmostEqual(solver.cache[(0, 0)][3], 25.0)

    def test_fork_join_colocated_waits_for_both_predecessors(self):
        wf = workflow(
            [("root", 10, .01), ("left", 20, .02),
             ("right", 30, .03), ("join", 5, .04)],
            [("root", "left"), ("root", "right"),
             ("left", "join"), ("right", "join")],
        )
        solver = solver_for(wf)
        solver.evaluate((0, 0, 0, 0))
        self.assertAlmostEqual(solver.cache[(0, 0, 0, 0)][3], 45.0)

    def test_fork_join_distributed_respects_maximum_parent_arrival(self):
        wf = workflow(
            [("root", 10, .01), ("left", 20, .02),
             ("right", 30, .03), ("join", 5, .04)],
            [("root", "left"), ("root", "right"),
             ("left", "join"), ("right", "join")],
        )
        solver = solver_for(wf)
        solver.evaluate((0, 1, 0, 1))
        delay = solver.worlds[0].routes[1000.0][0][0, 1]
        self.assertAlmostEqual(solver.cache[(0, 1, 0, 1)][3], 45.0 + delay, delta=1e-9)

    def test_failed_transfer_blocks_descendants_and_unstarted_costs(self):
        wf = workflow([("a", 10, .01), ("b", 20, .02)], [("a", "b")])
        solver = solver_for(wf, link_state=2)
        solver.evaluate((0, 1))
        components = solver.component_cache[(0, 1)]
        self.assertEqual(solver.cache[(0, 1)][2], 1.0)
        self.assertAlmostEqual(components["api_cost_usd"], .01)
        self.assertAlmostEqual(components["compute_cost_usd"], .000001)
        self.assertAlmostEqual(components["egress_cost_usd"], 0.0)
        self.assertAlmostEqual(components["failure_penalty_usd"], .05)

    def test_latency_is_conditional_on_workflow_completion(self):
        wf = workflow([("a", 10, .01), ("b", 20, .02)], [("a", "b")])
        infra = Infrastructure([site("s0"), site("s1")], "full_mesh")
        route = {1000.0: _route_matrices(infra, (0,), 1000.0)}
        worlds = [World((0,), (False, True), route),
                  World((0,), (True, True), route)]
        solver = PlacementSolver(wf, infra, worlds, .5, .9, .9, [.5, .5])
        _, _, violation, completion_latency = solver.evaluate((0, 0))
        self.assertEqual(violation, .5)
        self.assertAlmostEqual(completion_latency, 30.0)
        self.assertAlmostEqual(solver.component_cache[(0, 0)]["completion_probability"], .5)

    def test_latency_is_undefined_when_no_world_completes(self):
        wf = workflow([("a", 10, .01)], [])
        infra = Infrastructure([site("s0"), site("s1")], "full_mesh")
        route = {1000.0: _route_matrices(infra, (0,), 1000.0)}
        solver = PlacementSolver(wf, infra, [World((0,), (False, True), route)],
                                 .5, .9, .9)
        self.assertIsNone(solver.evaluate((0,))[3])

    def test_site_outage_blocks_execution_and_task_specific_charges(self):
        wf = workflow([("a", 10, .01), ("b", 20, .02)], [("a", "b")])
        infra = Infrastructure([site("s0"), site("s1")], "full_mesh")
        states = (0,)
        world = World(states, (True, False),
                      {1000.0: _route_matrices(infra, states, 1000.0)})
        solver = PlacementSolver(wf, infra, [world], .5, .9, .1)
        solver.evaluate((0, 1))
        components = solver.component_cache[(0, 1)]
        self.assertEqual(solver.cache[(0, 1)][2], 1.0)
        self.assertAlmostEqual(components["api_cost_usd"], .01)
        self.assertAlmostEqual(components["compute_cost_usd"], .000001)

    def test_down_hub_cannot_be_used_as_transit(self):
        infra = Infrastructure([site("hub"), site("left"), site("right")], "hub_and_spoke")
        routes = _route_matrices(infra, (0, 0), 1000.0, (False, True, True))
        self.assertTrue(np.isinf(routes[0][1, 2]))
        self.assertTrue(np.isinf(routes[1][1, 2]))

    def test_legacy_api_fallback_is_not_charged_when_no_task_executes(self):
        wf = workflow([("a", 10, 0.01)], [])
        wf["nodes"] = [{"id": "a", "step_id": "a", "service_ms": 10}]
        infra = Infrastructure([site("s0"), site("s1")], "full_mesh")
        world = World((0,), (False, True),
                      {1000.0: _route_matrices(infra, (0,), 1000.0, (False, True))})
        solver = PlacementSolver(wf, infra, [world], .5, .9, .1)
        solver.evaluate((0,))
        self.assertEqual(solver.component_cache[(0,)]["api_cost_usd"], 0.0)

    def test_failure_penalty_is_explicit_and_preserves_historical_default(self):
        wf = workflow([("a", 10, .01)], [])
        infra = Infrastructure([site("s0"), site("s1")], "full_mesh")
        route = {1000.0: _route_matrices(infra, (0,), 1000.0)}
        world = World((0,), (False, True), route)
        historical = PlacementSolver(wf, infra, [world], .5, .9, .1)
        explicit = PlacementSolver(wf, infra, [world], .5, .9, .1,
                                    failure_penalty_usd=.5)
        self.assertAlmostEqual(historical.evaluate((0,))[1], .05)
        self.assertAlmostEqual(explicit.evaluate((0,))[1], .5)
        with self.assertRaisesRegex(ValueError, "finite and nonnegative"):
            PlacementSolver(wf, infra, [world], .5, .9, .1,
                            failure_penalty_usd=float("nan"))

    def test_partial_fork_join_transfer_is_still_billed(self):
        wf = workflow(
            [("root", 1, 0), ("left", 1, 0), ("right", 1, 0), ("join", 1, 0)],
            [("root", "left"), ("root", "right"),
             ("left", "join"), ("right", "join")],
        )
        wf["edges"][2]["payload_bytes"] = 1_000_000_000.0
        wf["edges"][3]["payload_bytes"] = 1_000_000_000.0
        sites = [site(f"s{i}", egress=1.0) for i in range(4)]
        infra = Infrastructure(sites, "full_mesh")
        states = tuple(2 if (link.a, link.b) == (2, 3) else 0 for link in infra.links)
        routes = {payload: _route_matrices(infra, states, payload)
                  for payload in (1000.0, 1_000_000_000.0)}
        world = World(states, (True,) * 4, routes)
        solver = PlacementSolver(wf, infra, [world], .5, .9, .1)
        solver.evaluate((0, 1, 2, 3))
        self.assertGreater(solver.component_cache[(0, 1, 2, 3)]["egress_cost_usd"], 0.0)

    def test_link_posterior_clamping_preserves_other_latent_states(self):
        infra = Infrastructure([site("s0", availability=.9),
                                site("s1", availability=.8),
                                site("s2", availability=.7)], "full_mesh")
        base_pairs = enumerate_worlds_exact(infra, (1000.0,))
        base = [world for world, _ in base_pairs]
        updated = condition_worlds(infra, base, {0: 2}, (1000.0,))
        self.assertEqual(len(updated), len(base))
        for original, posterior in zip(base, updated):
            self.assertEqual(posterior.link_states[0], 2)
            self.assertEqual(posterior.link_states[1:], original.link_states[1:])
            self.assertEqual(posterior.site_up, original.site_up)

    def test_fractional_empirical_cvar_tail_mass(self):
        # At alpha=.75 and N=10 the tail mass is 2.5: 9 + 8 + half of 7.
        self.assertAlmostEqual(empirical_upper_cvar(list(range(10)), .75), 8.2)
        self.assertAlmostEqual(empirical_upper_cvar([0.0, 10.0], .9, [.9, .1]), 10.0)
        self.assertAlmostEqual(empirical_upper_cvar([0.0, 10.0], .8, [.9, .1]), 5.0)
        with self.assertRaisesRegex(ValueError, "values must be finite"):
            empirical_upper_cvar([0.0, float("nan")], .9)
        with self.assertRaisesRegex(ValueError, "weights must be finite"):
            empirical_upper_cvar([0.0, 1.0], .9, [float("inf"), 1.0])

    def test_conditional_cvar_score_drop_is_not_expected_cost_voi(self):
        # One fixed deployment has losses 0/10 with equal probability. A
        # perfect state signal changes no action and cannot lower mean cost,
        # but posterior CVaR averages 5 instead of prior CVaR 10.
        prior_mean = 5.0
        prior_cvar = empirical_upper_cvar([0.0, 10.0], .5)
        prior_score = .5 * prior_mean + .5 * prior_cvar
        expected_posterior_score = .5 * 0.0 + .5 * 10.0
        self.assertEqual(prior_mean - prior_mean, 0.0)  # no placement recourse
        self.assertEqual(prior_score - expected_posterior_score, 2.5)

    def test_exact_world_prior_is_normalized_and_matches_state_marginals(self):
        infra = Infrastructure([site("s0", availability=.9),
                                site("s1", availability=.8)], "full_mesh")
        worlds = enumerate_worlds_exact(infra, (1000.0,))
        self.assertEqual(len(worlds), 12)  # 3 link states x 4 site-up states
        self.assertAlmostEqual(sum(probability for _, probability in worlds), 1.0)
        link = infra.links[0]
        for state, prior_probability in enumerate(link.probabilities):
            marginal = sum(p for world, p in worlds if world.link_states[0] == state)
            self.assertAlmostEqual(marginal, prior_probability)

    def test_exact_enumerator_matches_independent_mapping_minimum(self):
        wf = workflow([("a", 10, .01), ("b", 20, .02)], [("a", "b")])
        solver = solver_for(wf)
        expected = min(
            ((solver._key(mapping, "risk"), mapping)
             for mapping in ((0, 0), (0, 1), (1, 0), (1, 1))),
            key=lambda item: item,
        )[1]
        self.assertEqual(solver.solve_exact(), expected)
        self.assertLessEqual(solver.solve_exact(), (1, 1))

    def test_episode_does_not_reuse_solver_caches_across_policies(self):
        wf = workflow([("a", 10, .01), ("b", 20, .02)], [("a", "b")])
        wf.update(run_id="cache-isolation", domain="test", pattern="sequential")
        infra = Infrastructure([site("s0", provider="p0", region="r0"),
                                site("s1", provider="p1", region="r1")], "full_mesh")
        real_solver = scalable.PlacementSolver
        instances = []

        def make_solver(*args, **kwargs):
            instance = real_solver(*args, **kwargs)
            instances.append(instance)
            return instance

        # One prior solve, an adaptive current solve and three state branches,
        # seven policy solves, then one realized-world evaluator per policy.
        # A shared solver cache would reuse the prior solver for multiple policies.
        with patch.object(scalable, "PlacementSolver", side_effect=make_solver):
            rows = scalable.run_episode(
                wf, infra, seed=17, samples=12, inspect_cap=1,
                inspection_cost=1.0, max_inspections=1, risk_weight=.5,
                alpha=.9, chance_limit=.1, optimization_rounds=1)
        self.assertEqual(len(rows), 7)
        self.assertEqual(len(instances), 19)
        self.assertEqual(len({id(instance) for instance in instances}), len(instances))
        self.assertTrue(all(row["optimizer_score_calls"] > 0 for row in rows))


if __name__ == "__main__":
    unittest.main()
