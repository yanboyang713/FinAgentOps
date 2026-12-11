"""Exhaustively verify the manuscript's two-link myopic-stopping example."""
from functools import lru_cache
from itertools import product
import unittest

P_GOOD = 0.8
INSPECTION_COST = 1.0
SAFE_COST = 10.0
CHEAP_COST = 2.0
CHANCE_LIMIT = 0.1
WORLDS = list(product((0, 1), repeat=2))  # 1 means the link is favorable


def posterior_feasible(observed):
    unknown = [i for i in range(2) if i not in observed]
    p_both_good = 1.0
    for i in range(2):
        if i in observed:
            p_both_good *= float(observed[i] == 1)
        else:
            p_both_good *= P_GOOD
    return p_both_good >= 1.0 - CHANCE_LIMIT


def stop_value(observed):
    return CHEAP_COST if posterior_feasible(observed) else SAFE_COST


@lru_cache(None)
def exact_value(observed_items):
    observed = dict(observed_items)
    stop = stop_value(observed)
    best = stop
    for link in range(2):
        if link in observed:
            continue
        branch_values = 0.0
        for outcome, probability in ((0, 1 - P_GOOD), (1, P_GOOD)):
            child = tuple(sorted((*observed_items, (link, outcome))))
            branch_values += probability * exact_value(child)
        best = min(best, INSPECTION_COST + branch_values)
    return best


def greedy_first_step_net_voi(link):
    expected_stop_after = 0.0
    for outcome, probability in ((0, 1 - P_GOOD), (1, P_GOOD)):
        expected_stop_after += probability * stop_value({link: outcome})
    return stop_value({}) - expected_stop_after - INSPECTION_COST


class ComplementarityExactnessTest(unittest.TestCase):
    def test_individual_inspections_have_negative_net_voi(self):
        self.assertFalse(posterior_feasible({}))
        self.assertFalse(posterior_feasible({0: 1}))
        self.assertFalse(posterior_feasible({1: 1}))
        self.assertEqual(stop_value({}), SAFE_COST)
        for link in range(2):
            self.assertAlmostEqual(greedy_first_step_net_voi(link), -INSPECTION_COST)

    def test_exact_adaptive_recursion_enumerates_complementarity(self):
        self.assertAlmostEqual(exact_value(()), 6.68)
        self.assertEqual(exact_value.cache_info().currsize, 9)
        self.assertEqual(len(WORLDS), 4)


if __name__ == "__main__":
    unittest.main()
