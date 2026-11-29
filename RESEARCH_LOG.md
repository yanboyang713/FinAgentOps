# Research log: exact adaptive inspection

## Iteration 1 — replace one-step inspection with an exact finite oracle

**Date:** 2026-11-29  
**Question:** Is the current greedy one-step VOI policy missing useful continuation value in the primary trace-driven experiment?  
**Starting evidence:** `integrated_experiment.py` evaluates at most three uncertain links but implemented only greedy one-step VOI. Existing `RESULTS.md` shows small and inconsistent gains from inspection, with one network-state sample.

### Hypothesis and method

The inspection subproblem is small enough for exact dynamic programming. Define `F(O)` as the optimized terminal posterior placement score after observations `O`. The Bellman recursion minimizes between stopping at `F(O)` and inspecting an unobserved edge at cost `κ`, followed by the probability-weighted continuation value. The algorithm reuses `PlacementSolver.best`, so both policies use the same placement space, chance constraint, least-violation fallback, and nested CVaR score. Add a random inspection comparator matched to exact policy's realized test count.

### Theoretical result

Backward induction establishes optimality of the exact policy for the finite prior and the objective `E[inspection charges + terminal posterior placement score]`, with perfect observations and fixed infrastructure assumptions. The belief tree has at most `4^q` states for `q` independent three-state links; here `q <= 3`. Placement enumeration remains exponential in task count (`3^n`). This does not imply optimality for global CVaR of policy-level realized cost, noisy/correlated observations, or nonstationary links. No approximation guarantee is claimed for greedy VOI. A two-link complementarity example in `paper.md` demonstrates why adaptive diminishing returns cannot be presumed.

### Implementation and reproducibility

- Added `PlacementSolver.inspect_exactly` and `exact_adaptive`, plus `random_exact_matched`, to `integrated_experiment.py`.
- Added exact and random-exact methods to paired topology comparisons; made the comparison writer tolerate pilot subsets with absent patterns.
- Pilot: `python3 integrated_experiment.py --limit 30 --seed 6111 --output-dir results/exact_adaptive_pilot` (90 workflows × 13 policies = 1,170 rows; completed successfully).
- Primary: `python3 integrated_experiment.py --seed 6111 --output-dir results/exact_adaptive` (403 workflows × 3 topologies × 13 policies = 15,717 rows; completed successfully).
- Replication: `python3 integrated_experiment.py --seed 6112 --output-dir results/exact_adaptive_seed6112` (15,717 rows; completed successfully).

### Primary run findings (seed 6111)

| Topology | Policy | Mean realized cost | Mean inspections | SLO violation rate |
|---|---|---:|---:|---:|
| Full mesh | No inspection | $0.019550 | 0 | 0.50% |
| Full mesh | Greedy VOI | $0.019636 | 0.141 | 0.99% |
| Full mesh | Exact adaptive | $0.019618 | 0.149 | 0.99% |
| Hub-and-spoke | No inspection | $0.019799 | 0 | 0.50% |
| Hub-and-spoke | Greedy VOI | $0.019574 | 0.166 | 0.99% |
| Hub-and-spoke | Exact adaptive | $0.019576 | 0.169 | 0.99% |
| Selective peering | No inspection | $0.019799 | 0 | 0.50% |
| Selective peering | Greedy VOI | $0.019649 | 0.136 | 0.99% |
| Selective peering | Exact adaptive | $0.019637 | 0.141 | 0.99% |

Across two state seeds (806 paired workflow-state samples per topology), bootstrap intervals for realized-cost difference versus no-inspection still include zero. Full mesh is slightly worse on average for both adaptive policies; hub-and-spoke and selective peering are slightly better. Exact policy improved on greedy's average nested objective including inspection charge by a small amount (consistent with Bellman optimality), but did not yield uniform ex-post gains. Random matched policies were sometimes cheaper and had lower observed violation rates. Inspect-all is much more expensive. These data do not support a broad claim that adaptive inspection improves realized cost or SLO rate.


### Inspection-price sensitivity pilot

Added `--per-pattern-limit` to draw a balanced pilot instead of taking only the first traces. For seed 6111, we ran 10 workflows per pattern (30 total) at κ = $0.0001, $0.0005, and $0.001, keeping state draws and workload rows fixed. Exact and greedy means were identical in every observed pilot case, consistent with this small instance leaving no meaningful lookahead gap. The exact policy averaged about 0.33, 0.17, and 0.07 inspections per workflow across the three prices. Inspect-all incurred sharply increasing total cost as κ rose. Mean realized costs varied by topology and price; this pilot is descriptive only, with 10 workflows per pattern and no inferential claim. The initial `--limit 30` sensitivity outputs contained only sequential workflows and were excluded from interpretation.

### Engineering note

The first execution exposed a tuple/scalar error in the Bellman recurrence, fixed before the successful pilot. A pilot subset also exposed an existing assumption in topology-bootstrap code that all three patterns were present; the writer now skips empty pattern-policy comparisons. No original result files were overwritten.

### Two-seed results

| Topology | Policy | Mean realized cost | Mean inspections | SLO violation rate | Paired cost delta vs no-inspection (95% bootstrap CI) |
|---|---|---:|---:|---:|---:|
| Full mesh | No inspection | $0.019736 | 0 | 0.87% | — |
| Full mesh | Greedy VOI | $0.019760 | 0.143 | 1.24% | +$0.000024 [-$0.000158, $0.000257] |
| Full mesh | Exact adaptive | $0.019748 | 0.148 | 1.24% | +$0.000013 [-$0.000166, $0.000228] |
| Hub-and-spoke | No inspection | $0.019924 | 0 | 0.74% | — |
| Hub-and-spoke | Greedy VOI | $0.019694 | 0.165 | 1.24% | -$0.000230 [-$0.000449, $0.000045] |
| Hub-and-spoke | Exact adaptive | $0.019694 | 0.166 | 1.24% | -$0.000229 [-$0.000457, $0.000031] |
| Selective peering | No inspection | $0.019924 | 0 | 0.74% | — |
| Selective peering | Greedy VOI | $0.019733 | 0.136 | 1.12% | -$0.000191 [-$0.000382, $0.000050] |
| Selective peering | Exact adaptive | $0.019720 | 0.141 | 1.12% | -$0.000203 [-$0.000399, $0.000039] |

Intervals use a paired bootstrap clustered by workflow ID (403 clusters; both state-seed draws retained within each cluster; 2,000 resamples). Since all adaptive intervals include zero and only two state seeds were run, no significance or general superiority claim is warranted. Notably, observed SLO violation rates for inspection policies exceed no-inspection in this small sample, though the policy optimizes posterior feasibility rather than realized violations.

### Next step

Finish the second seed and compare paired policy deltas across seeds. Then prioritize inspection-cost sensitivity (break-even regions) and noisy/correlated link observations; do not present current simulator assumptions as real provider evidence.
