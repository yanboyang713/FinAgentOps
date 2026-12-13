# Pricing information before searching policy trees

THEORY-01 and THEORY-02 · 13 December 2026 · exploratory mathematical study

## Scope and symbols

At any reachable history renormalize world weights to b. Fix a finite schedule table with operating cost C and failure probability R, including any shared slot and DAG effects. The experiments use binary R. The state stays fixed until one terminal dispatch. Each remaining probe has a finite answer, fixed nonnegative fee and one use. Answers are independent given the world. There is no delay, capacity effect or change of schedule menu from measuring. Feasibility means expected R at most ε over all histories and any private initial lottery. All optima below are relative to this menu. The depth limit is pathwise.

## 1. What can feasibility alone be worth?

Let J_d be least risk at depth d, V_d least expected cost including fees under the shared budget. The newly attainable budgets relative to no measurement are exactly [J_d,J_0), by the definition of minimum and optional stopping. In this interval subtracting the two values gives no finite savings estimate. On the common feasible region

\[
 0\le V_0-V_d\le E_b[\max_a C_a-\min_a C_a].
\]

The old policy remains available. Its operating cost is at most the expected maximum, whereas all policies pay at least the expected minimum. This includes all modeled penalties in C. Hence a vanishing spread controls cost gains independently of the change in feasibility.

Take a fair bit, two schedules with unit cost failing on opposite outcomes and a binary symmetric probe of accuracy q above half and fee k>0. On the fraction x inspected the minimum error is 1−q, otherwise 1/2. Thus J_1=1−q and on ε≥J_1 the randomized optimum is 1+k max(0,(1/2−ε)/(q−1/2)). At ε=3/8, q=3/4 and k=1/10 it is 21/20. Deterministic acquisition costs 11/10 in total. At ε≥1/2 there is zero savings. Conversely, set both risks to zero and pay unit loss for guessing wrong. For k<q−1/2 positive savings occur despite minimum depth zero. The direction of the constraint matters, as in [Blau's chance-constraint example](https://iiif.library.cmu.edu/file/Cooper_box00014_fld00012_bdl0001_doc0001/Cooper_box00014_fld00012_bdl0001_doc0001.pdf). Here the feasible sets are nested because information can be ignored and the budget stays ex ante.

## 2. How deep must a feasible policy go?

Write S(T)=min_a E_b T_a, F(T)=E_b min_a T_a and G=S−F. For probe i set

\[
 m_i(y)=\min_{z:b_z>0}L_i(y|z),\quad
 \tau_i=\sum_y m_i(y),\quad \delta_i=1-\tau_i .
\]

By the [Doeblin erasure characterization, Eq. 1](https://arxiv.org/pdf/2309.08475), replace probe i by an independent chance δ_i of seeing z exactly and otherwise an erasure. To simulate a true answer, sample from m_i/τ_i on erasure and from (L_i−m_i)/δ_i on revelation. Ignore null branches. Independent coins permit this simulation at each adaptive request, preserving cost and risk. The construction is an application of [Blackwell comparison](https://doi.org/10.1214/aoms/1177729032). The relaxed controller can stop on revelation. On erasure the posterior is unchanged. A deterministic strategy then needs only a list, and a randomized strategy mixes lists.

With fees ignored, choose the d smallest τ to minimize the probability of no revelation. Thus

\[
 F(R)+G(R)\prod_{j=1}^{d}\tau_{(j)}\le J_d\le
 E\min_a E[R_a\mid Y_{i_1},\ldots,Y_{i_d}].
\]

The upper bound uses any fixed d actual signals. Its direct evaluation can be exponential in d. First crossings of ε bound d* on either side, taking absent crossings as infinity. The lower curve takes one sort and cumulative products. With two or more supported states the lower curve is sharp given only these overlaps if arbitrary output alphabets are permitted, since literal erasure channels realize equality. This is no assertion of tightness for binary reports. The earlier conflict reduction can be stronger because it exploits the full binary likelihoods.

## 3. When can all further inspection stop?

Apply the same experiment to T=C+λR for a fixed nonnegative price. Drop δ=0. Order by increasing h_i=k_i/δ_i. Interchanging adjacent i,j before any suffix changes its expected cost by k_i δ_j−k_j δ_i, so sorting never hurts. This is the classical parallel-system ordering from [Butterworth](https://doi.org/10.1287/opre.20.2.335), also consistent with a common reward search in [Weitzman](https://doi.org/10.2307/1910412). With a depth cap use a subsequence DP. Initialize empty suffix or zero remaining depth at G. Reverse-scan

\[
 H_{i,d}=\min(H_{i+1,d}, k_i+\tau_i H_{i+1,d-1}).
\]

Without a cap the second index can be dropped. Put P_j=product of the first j overlaps and K_j=sum over i≤j of P_{i−1} k_i, starting at (1,0). The relaxed optimum without a cap is

\[
 B(\lambda)=\min_{0\le j\le m}\{K_j+P_j S(T)+(1-P_j)F(T)\}.
\]

Indeed a suffix with all ratios at least G is skipped by reverse induction. For each smaller ratio h the subsequent optimal excess is at least h because it is a convex combination of G and subsequent ratios (k_i+τ_i v=δ_i h_i+τ_i v). Buying is weakly optimal. Thus some prefix attains the minimum for every price in the same order. With a cap the prefix conjecture fails. For G=1, pairs (δ,k)=(.1,.01),(.9,.2), the best single probe is the second at loss .3 versus .91.

The scalar lower bound dominates min(S,F+min k) since every nonempty list pays at least its first fee. It equals S exactly when k_i≥δ_i G for every probe, including ties. This certifies a stop for pricing at this history. It cannot eliminate one independently expensive probe from every other history. At a partial search cutoff the bound replaces only the unseen continuation and is propagated by probability-weighted sums and minima. A support superset is conservative because smaller τ provides a more informative experiment. Use the unrestricted envelope at a computational cutoff, even when the explored tree is shallow.

## 4. One price family and a polynomial relaxed frontier

Every randomized feasible policy costs at least B(λ)−λε. Subtract λε once at the root. If this reaches a verified feasible U, no deeper policy improves U. If smaller, the residual U−L upper bounds loss for any valid L. A price that only proves a scalar stop need not certify a budget optimum. The exact randomized master uses a finite convex hull. A cheapest feasible unconstrained point has supporting price zero. Otherwise the lower chain at ε has a segment of slope −λ or a vertex with an adjacent supporting slope including at minimum feasible risk. Its supporting intercept minus λε attains the optimum. Interpolate the bracketing risks r<s with weight (ε−r)/(s−r) on s. This recovers a feasible real policy only from actual policy columns. A deterministic optimum need not equal this dual. See [Walraven and Spaan](https://doi.org/10.1613/jair.1.11216) for constrained policy pricing.

For each prefix let A be the hull of immediate schedule risk and cost, and D the prior-weighted Minkowski sum of world-specific hulls. Prefix j attains the pairs

\[
 (0,K_j)+P_j A+(1-P_j)D .
\]

Revelation time can be ignored because the state is known and revelation is independent of that state. Hull the union over prefixes. At every λ≥0 its minimum scalar value is B(λ). It therefore gives the exact relaxed randomized cost for every feasible budget by the supporting argument. At λ tending to infinity the smallest risk agrees as well. This compresses the *relaxation*. Any real policy can be emulated in it, and an arbitrary-alphabet erasure instance attains it simultaneously at every budget. Consequently no uniformly stronger randomized lower curve can depend only on the terminal table, prior, fees and overlaps over this class.

Setting C=0 gives the mandatory acquisition spending curve directly. Interpolate the points (F(R)+P_j G(R),K_j) on the lower chain. Successive marginal fees per unit risk reduction are h_j/G(R) when P_{j−1}G(R)>0. For G=0 feasibility is fixed and mandatory fees vanish if feasible. The full relaxed cost is at least the sum of the free perfect-information operating optimum and this fee floor, since each component of any feasible policy obeys its own lower bound.

## 5. Shared resources and dependence

Revealing a partition label for free before sensing relaxes any price problem. Within each cell recompute S,F and overlaps. Average cell bounds at the same λ and maximize over partitions including the trivial one. This is valid by conditioning the original policy and permitting it to ignore the label. Do not impose ε independently per cell. A capacity bottleneck can create opposing failure sets when two jobs compete for the same fast slot. The bound retains their common schedule menu. Summing separate job failure probabilities can exceed probability of any failure even when both always fail together. Relaxing capacity enlarges the menu and can only lower the full relaxed minimum with kernels fixed. We therefore retain capacity.

Counterexample to monotone partition refinement. Independent fair bits X,N, unit loss predicting X, probe N costing .01. Global overlap zero gives .01. Giving N first makes the probe constant and certifies .5. Giving X for free gives zero, as does full refinement. Coarsening states solely by optimal schedule is also unsafe. Add probe X xor N at .01. Together they attain .02. After dropping N both marginal probes look constant conditional on X, violating the required conditional independence. The same parity example disproves greedy deletion of zero standalone value. An exact sufficient aggregation rule is equality of every schedule's C and R and the joint law of remaining answers across merged worlds. Summing their weights then preserves each tree by conditioning on its path. [Bayes-ball](https://arxiv.org/abs/1301.7412) addresses graphical irrelevance, whereas the cell relaxation need not preserve decision value.

## 6. Complexity, numerical stability and adversarial checks

For n states, a schedules and m binary probes the scalar bound costs O(na+nm+m log m) and depth restriction adds O(md) after ordering. With indicator risks each world contributes at most one frontier edge. Merge these with the at most a−1 stop edges by decreasing price. Ties may be traversed serially since intermediate points lie on one segment. Each prefix contributes at most a+n points. Sorting and pruning O((m+1)(a+n)) candidates yields all relaxed budgets in polynomial arithmetic after table construction. This uses ordinary convex geometry. It differs from [incremental pruning](https://arxiv.org/abs/1302.1525) on the original policy space. Exact unrestricted sensor trees can still require exponentially many histories. The additive incumbent guarantee is available under interruption after any completed bound. No uniform relative accuracy follows, especially near zero costs.

The rational oracle uses decimal input strings, exact slope comparisons and no numeric search for λ. The binary solver precomputes ratios with integer fee ticks and uses unnormalized posterior masses. Unused likelihood denominators divide the masses, so a reverse scan can remove each denominator exactly once. Trace exports are floats. Comparisons to archived floating frontiers use 1e−8 objective tolerance and 1e−9 feasibility tolerance. Bit growth and the scale of the schedule table can dominate runtime.

## Evidence and rejected performance hypothesis

The six tests in tests/test_overlap.py include 40 seeded general tables (9101), direct recursive minimization at four depths, 25 seeded literal erasure families (9103) with exhaustive lists and contingent dispatch, and counterexamples above. Prefix recovery and DP are checked separately. A first-revelation stop suffices in the reference since no further signal can improve a known-state decision.

On all 64 previously examined FG-01 cases, risk bounds and a fixed order certify 40 immediate and 21 impossible cases. Perfect information alone also detects those 21. Two impossible cases remain unresolved. For case 55 the interval [2,4] contains the exact 3. The grouped bound improves 60 of 448 risk entries. The offline four-partition and fixed-answer audit costs a median 214 ms, so we reject it as mandatory preprocessing. At a stop-master price in 40 immediate cases, 8 old versus 12 overlap stop proofs close. Partitions improve 28 overlap bounds strictly but close no more stops. Five paired CPU rounds per case give 11,823 versus 10,923 accumulated pricing cache misses but only 472.52 versus 462.42 ms summed case medians. The threshold alone takes 487.18 ms. The exposed replays support no stable speed or economic superiority claim.

The all-price hull has one to three vertices and takes a median 8.02 ms in rational Python. Over the 41 feasible cases the mean additive lower-bound gap falls from 0.48610 for free clairvoyance to 0.21813. In case 55 mandatory fees are at least 125/114 against 1.73361 paid by the reference. The bound 3.70868 remains below the optimum 4.40681. Synthetic units only. The contribution under investigation is the joint sharp envelope and shared-budget interpretation. No claim of priority for its ingredients or their combination is warranted by a focused search.

## Replay from the repository root

    export PYTHONPATH=src
    out=$(mktemp -d)
    python -m pytest -q tests/test_overlap.py
    timeout 240 python scripts/theory01.py "$out/paired.jsonl"
    python scripts/summarize_theory01.py "$out/paired.jsonl"
    python scripts/theory02.py "$out/prices.jsonl"
    python scripts/theory02.py results/theory02.jsonl summarize

Use results/theory01.jsonl as input to the summary script for the reported CPU sample. Timing includes model replay after optimization and excludes scenario construction. No new holdout, no external review, no GPU measurements.
