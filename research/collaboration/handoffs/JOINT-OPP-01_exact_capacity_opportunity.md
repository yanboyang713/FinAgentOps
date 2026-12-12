# JOINT-OPP-01 — Exact shared-capacity opportunity screen

**Authorized:** 2026-12-12, 14:19 EST  
**Starting revision:** `3d515b618687113003445bce6097cc348be0f1d8`  
**Owner:** Codex  
**Status:** Full risk-neutral and shared-chance synthetic grids complete; independent review pending.

## Research question

Does finite shared capacity make the optimal joint workflow placement and the value of compute/network observations economically different from the single-workflow RBRP setting? First separate the benefit of coordinating multiple workflows from the benefit of learning infrastructure state.

## Falsifiable hypotheses

1. Joint placement can reduce modeled cost relative to choosing each workflow's route in isolation, because the latter ignores the other's load and shared provisioning/queueing.
2. Compute or network inspection has positive net value only when its observation can change a joint placement/schedule decision; full-state EVPI must upper-bound risk-neutral gross VOI.
3. Sequential inspection may improve over the strongest single sensor or a fixed sensor subset, but this is not assumed. All zero and negative cells are part of the registered evaluation.

## Exact model and comparison policies

For each static infrastructure state z, exhaustive actions are task-to-site assignments plus a topological list priority. Each site has a finite number of nonpreemptive server slots. Task start times respect DAG predecessors, cross-site transfer delay, and server availability. The episode cost includes per-server-time operating cost, once-per-episode activation costs for used sites, cross-site transfer charges, and per-workflow late penalties. The policy chooses among these state-dependent action outcomes after optional sensors. Site compute state and network state are distinct; sensor outcomes are noisy and each sensor can be bought at most once.

For belief b and remaining sensors R, the exact risk-neutral recurrence is:

    V(b,R) = min{ min_a b·c_a,
                  min_{s in R}[fee_s + sum_y p(y|b,s) V(b^{s,y}, R minus {s})] }.

The benchmark also enumerates the best optional single sensor, repeated one-step net-VOI inspection, fixed nonadaptive sensor subsets, perfect information, and independent-per-workflow route choice evaluated on the same joint scheduler. A decision-tree enumerator independently checks the adaptive Bellman value on tiny matrices. This is a finite exact reference for the stated scheduler and action space, not a scalable or provider-calibrated cloud optimizer.

## Completed exploratory findings (2026-12-12)

- The complete 384-cell risk-neutral run completed in 29.27 CPU seconds (`opportunity_screen_dev_v3/results.csv`). Mean EVPI is 0.26297 normalized cost units (range 0.09675–0.516). At the registered fee/accuracy levels, exact adaptive information has positive net value in 150/384 cells; best optional single-sensor information is positive in 132/384. Exact sequential sensing beats the best single sensor in 118/384 cells (maximum 0.19125 units) and the best nonadaptive sensor subset in 46/384 (maximum 0.088 units). It beats the repeated one-step greedy policy in only 18/384 (maximum 0.088); mean exact-vs-greedy improvement across all cells is 0.001026 units. These are grid counts and normalized synthetic cost differences, not sampled statistical estimates or money saved.
- Site probes are sometimes useful. The network probe has zero forced gross VOI to numerical precision in all cells and is never selected; it never changes the placement under the modeled objective. Yet for two-chain actions, network state changes some completion times by up to 2.4 seconds. At the deadlines in the grid, those latency differences do not improve the optimal cost/risk recourse enough to change the chosen placement. The model charges transfer independently of network condition and penalizes latency only through a binary deadline crossing; continuous latency cost and any-workflow risk channels may therefore be missing economic mechanisms.
- The cost-minimizing risk-neutral exact policies have mean probability 0.5795 of at least one workflow missing its deadline. Thus their cost reductions alone do not establish service-feasible gains.
- JOINT-CHANCE-01 evaluated the identical 384 matrices at a single ex-ante 0.10 risk limit. A feasible no-inspection policy exists in 96 cells; all-sensor information is feasible in 112, and free perfect-state information in 144. In 16 cells information changes the model from no feasible deterministic policy to feasible; all 192 deadline-1.25 cells remain infeasible even with perfect information. Among the 96 cells with a feasible no-information policy, all-sensor information has positive net value in 30; on the 112 cells where both all-sensor and best-single policies are feasible, all sensors improve over the best single sensor in 38 (maximum 0.075 units). Root randomization strictly reduces cost in only four comparable cells and does not alter these positive-count totals. This chance limit is inherited from the former synthetic RBRP model, not calibrated.
- Exact duplicate cost/risk profile removal reduces 96/384 raw schedule actions to 15 in one chain instance and 384/384 to 31 in one independent-task instance; the shared-chance frontier is numerically unchanged in regression tests. This is exact finite-model action equivalence, not a new general algorithm.

Full outputs and hashes are in `results/joint_resource_voi_20261212/opportunity_screen_dev_v3/metadata.json` and `results/joint_resource_voi_20261212/shared_chance_screen_v2/metadata.json`. The first risk-neutral and chance outputs are preserved as v1; v2/v3 add diagnostics without changing any registered parameters. The exact configuration and source hashes are in each metadata file. The one-cell chance pilot was a deterministic prefix only and is not pooled.

## Current interpretation

The constructed capacity-coupled instances do contain information opportunity, predominantly from compute-state measurements and only in selected synthetic cost/accuracy/fee regimes. The strongest safe conclusion is that joint capacity plus state-dependent placement can make costly information matter in this model class. The results do not establish realistic hybrid-cloud economics, a novel algorithm, or superiority over strongest practical algorithms. The network probe's zero value is explainable by the objective's binary latency penalty and fixed transfer charges. A next algorithm must be assessed under the chance-constrained objective and should be retained only if it improves on exact best-single/greedy policies or yields a useful scalability advantage.

## Registered synthetic design

`configs/joint_resource_voi/opportunity_screen_20261212.json` specifies the full 384-cell factorial before execution: two workload DAG structures, two deadlines, two site-degradation marginals, two site correlations, two network-degradation probabilities, three binary-sensor accuracies, and four inspection fees. Each case has two sites, two concurrent workflows, four tasks, eight factored states, three sensors, 16 route placements, and at most 24 topological priorities per placement. Cost units and all resource/latency/fee assumptions are synthetic. No OAT held-aside or prior result IDs are used; no confirmatory claim will be made.

**Budget:** 45 minutes wall, 10 CPU minutes, 2 sites, 2 workflows, 4 tasks, 8 states, 3 sensors. If the factorial exceeds the budget, retain a preregistered prefix by deterministic cell ID and mark all remaining cells incomplete; do not adaptively pick favorable cells.

## Closest literature and novelty caution

- Chawla et al., *Combinatorial Selection with Costly Information*, SODA 2026, pp. 664–717, DOI `10.1137/1.9781611978971.26`, models costly information as MDPs and develops approximations for matroid-constrained combinations. General sequential information acquisition is therefore not a novelty claim.
- Gupta, Nagarajan, and Singla, *The Markovian Price of Information*, arXiv:1902.07856, studies costly inspection of Markovian values inside combinatorial optimization; changing site states and adaptive inspection are established themes.
- Memarzadeh and Pozzi, *Value of information in sequential decision making*, Reliability Engineering & System Safety 152 (2016), 137–151, DOI `10.1016/j.ress.2016.05.014`, studies inspection scheduling under resource constraints and component POMDPs.

The prototype's scheduler is not itself novel. A later contribution would need to exploit a specific shared-factor/capacity structure and demonstrate a provable bound or strong scalable result against applicable CICS/POMDP/scheduling baselines.

## Independent review request

After generating the exact matrices (read-only review of current dirty-tree source and frozen output), assess: (i) whether capacity and cross-workflow contention are genuine constraints; (ii) fee and provision accounting; (iii) whether the claimed oracle comparisons are mathematically aligned; (iv) whether the independent-per-workflow baseline is well defined; (v) missing schedule policies/state factors; and (vi) overlap with CICS, M-PoI, and resource-constrained inspection literature. Do not run experiments or edit shared source.

### Requested review format

1. **Major correctness concerns:** point to source functions and artifacts.
2. **Mathematical formulation:** whether the exact sequential recurrence, perfect-information bound, shared chance-constraint policy class, and action-profile reduction are valid as used.
3. **Resource model:** whether list-priority enumeration and finite-slot event scheduling justify the words “exact” (and the limitations they require).
4. **Economic interpretation:** scrutinize unit consistency, one-time site activation costs, transfer charges, lateness penalties, and whether the synthetic ranges can support any general statement.
5. **Information structure:** explain why network state can affect some realized schedules yet still have zero computed VOI; identify any unmodeled sensor or decision channel.
6. **Baselines and novelty:** evaluate the independent placement baseline and compare precisely with CICS, M-PoI, constrained POMDP/inspection scheduling; do not infer novelty from application.
7. **Recommended next experiment or stop rule:** must be diagnostic and must not tune parameters based on the present 384-cell outcomes.

Key review targets are `src/finagentops/simulation/joint_resource_voi.py`, `scripts/run_joint_resource_opportunity_screen.py`, `scripts/run_joint_resource_chance_screen.py`, the two frozen result metadata/CSV directories named above, and `tests/test_joint_resource_voi.py`. All parameter values are explicitly synthetic; the review must not describe them as observed or calibrated cloud economics.
