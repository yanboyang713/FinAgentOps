# Exact two-state alpha-vector DP experiment

**Status:** validated exact algorithmic comparator for a restricted abstract model; not a cloud workload result, not connected to inference-cost profiles, and not a novel POMDP method.  
**Implementation:** src/finagentops/simulation/finite_horizon_alpha.py  
**Runner/output:** scripts/benchmark_finite_horizon_alpha.py; results/information_dp_development_20261211/alpha_comparison_checkpoint.json  
**Earlier failed attempt:** results/information_dp_development_20261211/alpha_comparison.json (naive all-pairs intersection pruning timed out by horizon 5); preserved as a failed implementation artifact.

## Model and exact recursion

The benchmark has two latent states, two deployment actions, one optional binary sensor per epoch, a finite horizon, known Markov transition matrix, state-dependent operating costs, sensor fees, and action-switching charges. At each epoch the sensor (or no inspection) is selected first, its current-state signal is observed, an action is selected, and then the state transitions. The test suite cross-checks the implementation against the reachable-belief recursion, randomized small instances, and the pruner's lower envelope.

For a fixed deterministic policy, its expected remaining cost conditional on current state is a vector alpha in R^2; for prior belief b, its expected cost is b dot alpha. Let Gamma_h^p be the set of such vectors for policies with h epochs remaining and previous action p. Gamma_0^p={(0,0)}. Given an inspection choice s (including a no-observation choice with one outcome) and, for every possible observation y, an action a_y and continuation vector alpha_y in Gamma_{h-1}^{a_y}, the candidate vector is

    alpha(z) = d_s + sum_y q_s(y|z) [ c(a_y,z) + k(p,a_y)
                 + sum_z' P(z,z') alpha_y(z') ], z in {0,1}.

The fee d_s is zero for no inspection; k is zero when p is absent. Enumerating these cross-sums represents all finite deterministic contingent policies. For any belief, minimizing b dot alpha over the generated vectors equals the optimal expected cost. Induction on h proves exactness: the base set is the zero-cost terminal policy; the displayed construction enumerates every allowed sensor, every observation-contingent action, and every allowed continuation policy, so it contains all and only finite-horizon policy costs. Removing a vector that never minimizes b dot alpha anywhere on the simplex preserves the value function.

In two states, write b=(x,1-x). Each candidate is a line on x in [0,1]. The implementation sorts lines by slope and constructs the lower envelope of policy-cost lines (a piecewise-linear concave cost value function); lines outside the interval's envelope are discarded. Partial observation-branch cross-sums are pruned because, for each fixed belief, the best partial sum is independent of the uncombined branch choices. This is an exact real-arithmetic argument; floating-point equality and ties use ordinary binary64 values. Tests compare lower-envelope values on 1,001 beliefs for 100 seeded random candidate sets, and compare solver values with the independent reachable-belief recursion on fixed cases and 25 seeded randomized models. This does not establish exact arithmetic or general-state pruning.

This is a standard finite-horizon POMDP value-function technique: finite-horizon value functions have a piecewise-linear representation and exact vector pruning/cross-sums are established methods. The contribution here is a narrow implementation comparator for the project's active-inspection timing, not a theoretical novelty claim. See Smallwood and Sondik (1973), and Cassandra, Littman, and Zhang (1997).

## Fixed synthetic runtime comparison

Before the run, the runner fixed horizons 1–12, a 10-second per-solver timeout (after child readiness), process isolation, two states/actions, one 80%-accurate binary sensor with fee 0.5, persistence 0.95, costs ((0,10),(6,0)), switching costs ((0,1),(1,0)), and prior (0.5,0.5). These are arbitrary units and not calibrated infrastructure costs. The primary source-hashed sweep was repeated twice for H=1–10 and twice for H=1–12; rows below show medians across three separate runs at H=8–12. Ranges are shown, not confidence intervals. Timeouts are right-censored. Raw rows, RSS, candidate/retained counts, source SHA-256 values, Python/platform, and base commit are in the JSON outputs. No held-out workload is applicable to this algorithm-only test.

| Horizon | Belief-tree seconds | Alpha-vector seconds | Belief-tree peak RSS | Alpha peak RSS | Outcome |
|---:|---:|---:|---:|---:|---|
| 1 | 0.00042 | 0.00079 | 36.2 MiB | 36.2 MiB | belief tree faster |
| 5 | 0.0152 | 0.0341 | 36.4 MiB | 36.5 MiB | belief tree faster |
| 7 | 0.126 | 0.144 | 37.1 MiB | 38.4 MiB | similar, belief tree faster |
| 8 | 0.385 (0.384–0.385) | 0.316 (0.316–0.318) | 39.4 MiB | 41.0 MiB | alpha 1.22x faster |
| 9 | 1.154 (1.147–1.158) | 0.621 (0.620–0.630) | 44.6 MiB | 45.3 MiB | alpha 1.86x faster |
| 10 | 3.523 (3.492–3.567) | 1.263 (1.263–1.342) | 61.4 MiB | 55.4 MiB | alpha 2.79x faster |
| 11 | >10 s | 2.408 (2.394–2.416) | censored | 71.0 MiB | belief-tree timeout; alpha completed 3/3 runs |
| 12 | >10 s | 4.959 (4.931–4.973) | censored | 113.2 MiB | belief-tree timeout; alpha completed 3/3 runs |

Both solvers time out at horizons 13 and 14 in the exploratory alpha_comparison_h14.json run (10-second cap). At horizons 1–10 the objective values agree within floating-point rounding (maximum absolute difference below 4e-15). Horizon 11–12 values lack a completed belief-tree comparison, so their validation rests on the induction argument and lower-horizon tests, not independent numerical agreement. The alpha candidate counts and memory rise rapidly; this is not a route to horizons 50–1,000. On this one instance, vector pruning loses at short horizons and gains at 8–12. Timing is machine- and implementation-specific.

The first implementation tried all pairwise intersections and evaluated all lines at each partition, yielding cubic pruning work and timeouts by horizon 5. It was replaced with a sorted-slope lower-envelope algorithm and partial cross-sum pruning. Retaining the failed output prevents concealing this unsuccessful attempt.

## Reproduction

    PYTHONPATH=src python3 -m pytest -q tests/test_finite_horizon_alpha.py
    PYTHONPATH=src python3 scripts/benchmark_finite_horizon_alpha.py --max-horizon 12 --timeout-seconds 10 --output results/information_dp_development_20261211/alpha_comparison_reproduced.json
    PYTHONPATH=src python3 scripts/benchmark_finite_horizon_alpha.py --max-horizon 10 --timeout-seconds 10 --output results/information_dp_development_20261211/alpha_repeat_2_reproduced.json
    PYTHONPATH=src python3 scripts/benchmark_finite_horizon_alpha.py --max-horizon 10 --timeout-seconds 10 --output results/information_dp_development_20261211/alpha_repeat_3_reproduced.json
    PYTHONPATH=src python3 scripts/benchmark_finite_horizon_alpha.py --max-horizon 12 --timeout-seconds 10 --output results/information_dp_development_20261211/alpha_repeat_2_h12_reproduced.json
    PYTHONPATH=src python3 scripts/benchmark_finite_horizon_alpha.py --max-horizon 12 --timeout-seconds 10 --output results/information_dp_development_20261211/alpha_repeat_3_h12_reproduced.json

## Limitations / next decision

The result is restricted to two latent states and one sensor per epoch. The implementation imports validation helpers from the existing solver, so tests provide independent value comparison but not complete implementation independence. Multiple sensors create cross-sum growth; in a prior exploratory two-sensor horizon-four test, the naive pruning routine consumed enough runtime to expose its cubic implementation, but after optimization no multi-sensor runtime sweep was preregistered. Higher-dimensional lower-envelope pruning requires LP/witness or other established pruning and can itself be expensive. No self-hosted inference/workflow coupling, finite capacity, trace calibration, hardware equivalence, or workload-level compute EVPI is present. Keep this solver as an exact small-model alternative; do not claim a scalable recurring-workflow method.
