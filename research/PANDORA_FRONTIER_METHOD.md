# Risk-Budgeted Pandora Frontier (RBPF): Candidate Method

**Status:** implemented finite-model candidate; novelty and workload-level benefit are unresolved.  
**Authorization:** D-038, 2026-12-11.  
**Source:** `src/finagentops/simulation/pandora_frontier.py`.  
**Scope:** static finite latent infrastructure world, sequential noisy inspection without replacement, and a terminal workflow deployment action. This is not yet the recurrent/resource-dynamic method in the research objective.

## Problem

Let `Z` be a finite latent world with prior `p(z)`. There are terminal deployment actions `a ∈ A`; each has conditional expected operating expenditure `c(z,a)` and conditional SLO-violation probability `v(z,a) ∈ [0,1]`. There are inspection actions `q ∈ Q`; action `q` costs `d_q ≥ 0` and yields outcome `y ∈ Y_q` with likelihood `L_q(y|z)`. A policy adaptively inspects each sensor at most once, may stop at any history, and then chooses a deployment. Sensors do not change the latent state; outcomes are conditionally independent given `Z` in the implemented interface. Inspection fees are included in total expected cost. The service constraint is a single prior-predictive bound `P(violation) ≤ ε` across the complete policy tree.

At history `h`, let `p_h(z)` be the posterior and `ρ_q(y|h)=Σ_z p_h(z)L_q(y|z)`. Represent a deterministic continuation by `s=(C,V,π)`, where `C` and `V` are conditional expected remaining cost and violation probability and `π` is its policy tree.

The terminal signatures are

\[
\mathcal S(h)=\left\{\left(\sum_z p_h(z)c(z,a),\sum_z p_h(z)v(z,a),\operatorname{deploy}(a)\right):a\in A\right\}.
\]

For an unused sensor `q`, choose one child signature `s_y=(C_y,V_y,π_y)` for every positive-probability outcome. The inspection signatures are

\[
\mathcal I_q(h)=\left\{\left(d_q+\sum_y ρ_q(y|h)C_y,
\sum_y ρ_q(y|h)V_y,
\operatorname{inspect}(q,(π_y)_y)\right):s_y\in\mathcal F(h\oplus(q,y))\right\}.
\]

The dynamic program sets `F(h)` to the componentwise cost/violation nondominated subset of `S(h) ∪ ⋃_q I_q(h)`. At the initial history, the deterministic policy is the minimum-cost signature with `V≤ε`. This optimizes the shared ex-ante constraint; it does not impose `ε` separately in each signal branch. The code separately computes a root lottery over deterministic trees. Since cost and violation are linear in that lottery and there is one scalar constraint, an optimum uses at most two deterministic trees; this randomized policy class must not be conflated with deterministic deployment policies.

## Exactness and dominance proof

Assume finite worlds, actions, sensor outcomes and horizon (one inspection per sensor), nonnegative sensor fees, well-defined observation likelihoods, and no state transition or measurement effect other than information and fee. Induct on the number of unused sensors at a history. With no sensors remaining, every deterministic policy terminates with an action, so `S(h)` contains all possible signatures. For the induction step, any deterministic policy either stops, in which case its signature lies in `S(h)`, or selects some first sensor `q` and has one continuation policy for each outcome. By induction each continuation is represented in its child frontier or is weakly dominated there. Replacing a child by a dominating signature cannot increase either aggregate because every branch weight is nonnegative. The combined signature is therefore represented in `I_q(h)` or dominated by a retained one. Taking the nondominated union preserves every potentially optimal cost/violation pair. Thus the root frontier contains an optimal deterministic policy for every chance limit `ε` in exact arithmetic.

This is a correctness result for the stated finite model. It does not establish a polynomial runtime, approximation guarantee, model calibration, or novelty relative to multiobjective POMDP / constrained-MDP dynamic programming. Floating-point implementation uses a scale-aware `1e-12` relative and `1e-14` absolute tolerance when identifying near-equal frontier coordinates; finite regression tests and exhaustive comparisons check the implemented domain, but do not prove all machine-arithmetic cases.

For randomized policies, any finite behavioral policy can be represented by a lottery over deterministic policy trees under perfect recall. The root optimization is a linear program over these deterministic signatures with one chance constraint and a normalization constraint; an extreme optimal solution mixes at most two trees. This statement assumes randomization is permitted and the risk constraint averages over the policy lottery. It does not apply to an anytime/pathwise constraint.

## Algorithm and complexity

Memoize by the canonical inspected sensor/outcome history. At each history, enumerate terminal actions and each unused next sensor. Recursively obtain each positive-probability observation child's frontier; combine child signatures by weighted sum plus the sensor fee; prune dominated partial combinations and the union frontier. With `m` sensors and `r_q` outcomes each, the number of memoized histories is at most `∏_q(1+r_q)`. Frontier cross-products can still be exponential in the number of observation branches and nondominated signatures. The current implementation has no cap or asymptotic scalability guarantee; experiments must retain a wall-time/memory stop.

## Relationship to Pandora's Box

The inspection/stop structure is Pandora-inspired: pay to reveal uncertain infrastructure information only when an adaptive policy has sufficient decision value. Classical Weitzman reservation indices are not used because placement actions couple the value of components, signals can be noisy, and the service-risk budget is global. “Pandora Frontier” is a working algorithm name, not a novelty claim. CICS, correlated/sequential Pandora variants, and constrained POMDP methods remain direct novelty risks. The key research test is whether the state/action/signal structure induced by workload placement permits a decision-aware frontier or safe bound with practical value beyond standard constrained policy-tree optimization.

## Validation status

Initial single-episode unit tests compare nondominated frontiers and deterministic/randomized objective values against an independently written unpruned policy-tree enumeration on 20 seeded small cases. Additional checks cover global shared-risk semantics, inspection break-even, and complementary sensors. Workload integration, held-out validation, runtime scaling, Antigravity review and literature novelty clearance are pending.

## Recurrent SLO-feedback correction (2026-12-12)

An independent comparison found that the first `solve_recurrent_pandora_frontier` implementation did not match the declared feedback policy class: it carried an aggregate probability of any violation but failed to branch the next decision on the observed SLO event. The separate risk-price solver did observe that event. Consequently, `results/pandora_frontier_20261211/development_v1b/` and `development_v2/` are preserved historical runs of a restricted policy class and must not be described as full-feedback recurrent optima. The main manuscript's E4--E6 findings use `run_recurrent_pandora_price_search.py`, not those frontier outputs.

The corrected recurrent frontier now stores state-conditional cumulative cost and violation vectors at each remaining horizon, previous placement, and prior-violation flag. After sensor outcome `y` and placement `a`, it selects separate continuation signatures for observed SLO event `e∈{0,1}` and weights them by `L(y|z)P(e|z,a)T(z,z')`. When a violation has already occurred, the any-violation probability is one, but future operating costs and placement choices still matter. Componentwise Pareto pruning remains valid for each fixed information state because branch weights are nonnegative: replacing a continuation by one with no higher conditional cost and risk in every next state cannot worsen either aggregate. Induction over remaining horizon therefore retains an optimal policy signature for the finite model in real arithmetic. The policy class is now aligned with the scalar risk-price recursion under the same observation timing and transition assumptions.

Validation uses a regression instance with two states, two actions, two binary sensors, and horizon two. Its unpruned enumerator evaluates 80,200 deterministic feedback policy trees before root convexification; the corrected frontier and risk-price solver both return expected cost `1.7419082056347026` and violation probability `0.8680453071432968`, with price-search gap `5.47e-11`. A fixed 12-seed synthetic cross-check (2 states, 2 actions, 2 binary sensors, H=2) yields matching feasible/infeasible status in every case; maximum absolute cost difference is `4.44e-16` and maximum risk difference is `1.11e-16`. Half the cases have no policy feasible under their sampled chance limit. Details and hashes are in `results/pandora_frontier_20261212/recurrent_frontier_crosscheck_v2/cases.json` and configuration `configs/pandora_frontier/recurrent_frontier_crosscheck_20261212.json`.

These checks validate only tiny synthetic models and do not establish practical scalability: both the signature frontier and tree enumeration grow rapidly. Full workflow-level frontier results have not been rerun; the risk-price solver remains the evaluated recurrent method. The fix is a correctness repair to an existing exact reference implementation, not a new algorithmic contribution.
