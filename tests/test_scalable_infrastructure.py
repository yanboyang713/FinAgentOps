"""Structural checks for the heterogeneous infrastructure generator."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from finagentops.simulation.scalable_experiment import (
    Infrastructure, is_connected, load_sites, run_episode,
)


class ScalableInfrastructureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = ROOT / "configs/site_catalog.csv"

    def test_catalog_has_fifty_heterogeneous_sites(self):
        sites = load_sites(self.catalog, 50)
        self.assertEqual(len(sites), 50)
        self.assertGreaterEqual(len({s.provider for s in sites}), 4)
        self.assertGreaterEqual(len({s.region for s in sites}), 10)
        self.assertGreater(len({s.cpu_factor for s in sites}), 10)
        self.assertGreater(len({s.hourly_usd for s in sites}), 10)

    def test_topologies_scale_and_remain_connected(self):
        n = 20
        sites = load_sites(self.catalog, n)
        mesh = Infrastructure(sites, "full_mesh")
        hub = Infrastructure(sites, "hub_and_spoke")
        selective = Infrastructure(sites, "selective_peering")
        self.assertEqual(len(mesh.edges), n * (n - 1) // 2)
        self.assertEqual(len(hub.edges), n - 1)
        self.assertTrue(is_connected(n, selective.edges))
        self.assertLessEqual(len(selective.edges), 3 * n)
        self.assertEqual(len(set(selective.edges)), len(selective.edges))

    def test_nested_catalog_prefixes_preserve_site_ids(self):
        small = load_sites(self.catalog, 8)
        large = load_sites(self.catalog, 50)
        self.assertEqual([s.site_id for s in small], [s.site_id for s in large[:8]])

    def test_episode_runs_all_matched_baselines(self):
        workflow = {
            "run_id": "tiny-1", "domain": "tiny", "pattern": "sequential",
            "api_cost_usd": 0.001, "observed_service_latency_ms": 20.0,
            "nodes": [
                {"id": "a", "step_id": "a", "service_ms": 10.0},
                {"id": "b", "step_id": "b", "service_ms": 10.0},
            ],
            "edges": [{"source": "a", "target": "b", "payload_bytes": 1000.0}],
        }
        infra = Infrastructure(load_sites(self.catalog, 3), "full_mesh")
        rows = run_episode(workflow, infra, seed=17, samples=4, inspect_cap=2,
                           inspection_cost=0.0005, max_inspections=1,
                           risk_weight=.5, alpha=.9, chance_limit=.1,
                           optimization_rounds=1)
        self.assertEqual(len(rows), 7)
        self.assertIn("inspect_all_physical", {row["policy"] for row in rows})
        physical = next(row for row in rows if row["policy"] == "inspect_all_physical")
        self.assertEqual(physical["inspection_count"], 3)
        self.assertTrue(all(row["total_cost_usd"] >= row["realized_cost_usd"] for row in rows))


if __name__ == "__main__":
    unittest.main()
