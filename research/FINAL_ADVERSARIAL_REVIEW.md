# FinAgentOps adversarial review

13 December 2026 · Internal AI self-review of df9eefd and corrective revision. No external referee or independent laboratory participated. Antigravity was unavailable and was not retried.

## Decision

**Weak reject** for an algorithm-oriented optimization or systems conference, including after correction. Confidence is high about the small finite comparisons and moderate about novelty. The clearest contribution is a bound on what an observation model could achieve, with a sharpness construction under restricted input knowledge. A practical gain over strong solvers is missing. The result addresses a useful question, but the experimental design is too narrow to establish the significance of the particular relaxation.

| Dimension | Assessment | Reason |
|---|---|---|
| Originality | Limited, priority open | Pricing, garbling, ratio ordering and convexification are established. The joint all-budget interpretation is the best candidate. |
| Significance | Moderate for finite models | Tighter certificates and a risk audit matter, but the leading economic solver loses to simpler controls. |
| Mathematical rigor | Good under explicit assumptions | Finite-table proofs survive the attacks below. Binary telemetry need not achieve the universal bound. |
| Empirical evidence | Weak for generalization | Four combinations of task structure and deadline, one positive-depth case, no matched external system. |
| Reproducibility | Strong for finite objectives | Exact policy replay and full-depth references agree. Wall time and upstream simulation accuracy have different evidentiary status. |
| Clarity | Improved | Main text now contrasts the bound, the executable optimizer and the strongest simple comparator. |

## Major findings and corrections

1. **Exactness defect reproduced.** A one-world table has two zero-risk stops with costs Fraction(0.1) and floating 0.1 in that order. Python equates them during raw dominance, while decimal parsing prices the second at 1/10 and the first at 3602879701896397/36028797018963968. The old solver discarded the cheaper action and certified the wrong rational value. The same issue affected symmetry for identical channels with mixed fee types. It also checked exact normalization only for retained probes. The revised solver canonicalizes heterogeneous costs and all kernels and fees before reductions. Homogeneous Python floats retain their order under shortest decimal round-trip conversion. Exact checks now cover discarded kernels too. The error was small but contradicted an exactness claim. The 64 archived cases use homogeneous floats and retain their finite values. Regression cases are in tests/test_overlap.py.
2. **Comparison reversal.** The registered root-only comparison is real but depends on free observations and early feasibility rejection. The enhanced root control and the added post-selection challenger are materially faster in aggregate. The paper reports both. No claim of economic or general runtime superiority survives.
3. **Theoretical scope.** Recast the overlap rule as an idealized experiment and explicitly connected its ordering to classical Pandora search. The solver can certify a feasible real lottery using the ideal lower bound. It cannot execute the relaxed policy. The new abstract states the domain of sharpness and the faster comparison.
4. **External validity.** These are simulated slot decisions with arbitrary normalized economics. A provider recommendation or monetary saving would require telemetry, costs, budgets and an operational counterfactual absent here. Neither additional repeats nor narrower error bars on this generator fill that gap.

## Proof attacks and dispositions

| Statement | Attempt to falsify it and disposition |
|---|---|
| Shared ex-ante semantics and Proposition 1 | A safe (risk,cost)=(0,2) and risky (1,0) pair at budget 1/2 disproves pruning each unsafe component. The master correctly pays 1 by mixing. Minimum risk alone cannot improve through mixing. The all-answer argument relies on static, delay-free, one-use measurements and free disposal of answers. With damage or delay, forced acquisition could increase risk. |
| Inspection depth and savings | Two fair bits with parity loss yield risks 1/2,1/2,0. A flat step cannot certify termination. Equal operating costs allow arbitrarily valuable feasibility expansion and no savings on the common feasible set. Below the stop feasibility threshold there is no finite no-inspection cost comparison. |
| Proposition 2 and Appendix H | Simulate a real reading from the common column minimum on erasure and the normalized residual on revelation. Product kernels permit repeated simulation after arbitrary histories. Dropping a shared noise bit N from signals N and X xor N breaks this assumption. Erasures preserve the prior, so any deterministic relaxed policy reduces to a list before first revelation. Interchange costs have sign k_i δ_j−k_j δ_i. A prefix suffices only without a cap. At cap one the cheaper ratio can lose, as Appendix H demonstrates. Zero revelation and zero fee need no division. |
| Sharpness | Literal erasure channels with a distinct output for each revealed state realize the lower curve at every budget. Their output alphabet may exceed the binary sensor alphabet. Thus sharpness holds across models specified only by the overlaps, table, prior and fees. It gives no worst-case relative gap for binary telemetry. For singleton support the stop is exact. |
| Proposition 3 | A greedy ordering proof alone would miss adaptive requests. On any branch at most d requests have to be matched, and the d strongest channels dominate their sorted qualities coordinatewise. Matching the weakest adequate unused channel leaves a feasible matching by exchange. Conditional nuisance laws must agree jointly on the two sides. Truncation can add at most half a unit of failure on a truncated conflict path, because a fair mixture fails with probability half there and both actions coincide in risk elsewhere. This argument cannot be copied to three competing profiles without rederivation. |
| Proposition 4 and pruning | Checking the cheapest fee alone can miss complements. The code bounds the whole suffix by charging a first fee and granting clairvoyance. The overlap test requires all remaining fee inequalities, at a single risk price. Tied scalar choices can be skipped for pricing because the feasible master remains available. Subtract the risk allowance once at the root. Full-depth pricing without improvement supports the current feasible master. A strict improvement adds a new tree even if the primal value is unchanged. Finite tree count and nondecreasing expansion give finite termination in exact arithmetic. |
| Interruption and certificates | A timeout without a witness is unresolved. A lower score is retained only after a completed pass. Pool expansion preserves the previously feasible lottery. A valid absolute gap requires a finite feasible upper value. Counters and timestamps can exceed cooperative caps. The unrestricted randomized lower bound is usable for deterministic optimization, but a randomized incumbent need not be a feasible deterministic upper bound. |
| Independent block and uniform fee test, Propositions 5–6 | Marginal independence fails on parity. The code requires a joint independence factorization for blocks. For a single deletion condition on the other realized answers and a group of identical remaining kernels. The probability of reaching the sensor is then fixed, and a simulated response with common group law preserves subsequent expected fees. The groupwise maxima bound the expected change for each table. This transformation may require private randomization and must be recomputed after deletions. |
| Complexity | The 3^m bound counts partial binary assignments per price, since within one pass remaining depth is determined by the consumed set. It does not bound the number of price rounds. The relaxed prefix hull has O((m+1)(a+n)) candidate pairs for indicator risks and a given schedule table. Per-world chains have at most one edge. Rational bit lengths, generating schedules and solving the actual sensor problem remain outside this polynomial count. |

## Novelty assessment

[Weitzman](https://scholar.harvard.edu/files/weitzman/files/optimalsearchbestalternative.pdf) already gives the reservation rule. At a fixed price the erasure relaxation maximizes a common reward g on the first success minus inspection costs with outside option zero. For positive δ the reservation reward is g−k/δ. This makes the scalar order a special case. The [Butterworth testing model](https://doi.org/10.1287/opre.20.2.335) is further prior art. Its metadata were checked through Crossref and the parallel-testing rule through [the review, section 3.1](https://arxiv.org/abs/2511.15742). The proof in the paper is self-contained.

[Makur and Singh, equation 1](https://arxiv.org/pdf/2309.08475) give the erasure domination characterization. [Chen, Guntuboyina and Zhang](https://jmlr.org/papers/v17/16-185.html) study lower bounds on Bayes risk using f-informativity. [Walraven and Spaan](https://www.jair.org/index.php/jair/article/view/11216) already price policies by an unconstrained oracle inside a constrained master. [Incremental pruning](https://arxiv.org/abs/1302.1525) exploits convexity in exact planning. [RAO*](https://doi.org/10.1609/aaai.v30i1.10423) and [Threshold UCT](https://arxiv.org/abs/2412.13962) address related constrained planning, with different search and approximation mechanisms. [Recursive budgets](https://proceedings.mlr.press/v244/ho24a.html) would change the admissible policies. Cloud scheduling context from [LLMSched](https://doi.org/10.1109/ICDCS63083.2025.00058) does not establish that the information rule is new.

The precise candidate contribution is a single family of prefixes supporting every price, yielding a tight universal lower cost curve over overlap-compatible experiments with arbitrary finite alphabets and a corresponding mandatory acquisition expenditure curve. The proof uses a common terminal decision and full state revelation on success. Neither shared slots nor DAGs are necessary for the theorem. The methods constitute a combination of established techniques with a specific derived certificate. The focused primary-source search does not establish priority for this construction. An application label, a new acronym and a faster risk-only routine would be insufficient novelty claims.

## Experimental audit

The two hashes at local commit 88f92b3 match the FG-01 queue lock. The 64 tuples regenerate from seed 7202. The original lock covers FG versus the initial frontier. Overlap, conflict reduction, enhanced controls and this review reuse exposed outcomes. The original 95% interval [1.13939,7.65820] ms is reproduced by 10,000 paired resamples of the 64 differences with seed 7204. It targets a generator average including timing noise. There are no 320 independent workloads in five repeats. Timing intervals cannot establish superiority on another machine, task distribution or deployment. Protocol provenance is local Git history.

The audit enumerated 729 partial assignments per draw using a separate reverse cost-ordered integer chain, without action dominance or sensor screening after input deduplication. It verified all 448 minimum risks to 1e−12, all archived cost outcomes at the appropriate depth to 1e−8, and exact equality of the revised FG and overlap optima with the rational reference. Recursive execution of their returned lotteries verified the budget exactly in all 41 feasible draws. The other 23 were infeasible. Exact depth 0,1,2,3,4 lost 21,11,9,8,0 costs on respectively 40,40,40,41,41 common feasible cases. Infeasible rows do not enter mean cost or gain. Depth three restored one case. The all-price lower curve attained the optimum exactly in 12 cases and never exceeded it. All archived depth brackets, finite price traces and fee floors checked against the reference. Independent arithmetic here means separate code paths sharing inputs, not replication by another researcher.

| Reanalysis on the same cases | Summed case medians, ms | Interpretation |
|---|---:|---|
| REVIEW-01 revised FG / overlap | 501.44 / 482.79 | Lower aggregate cost of computation with overlap, weak evidence for practical advantage |
| REVIEW-01 enhanced root / direct pricing | 342.83 / 540.50 | Enhanced root faster than overlap in 52 cases, slower in 12 |
| REVIEW-01 depth three | 288.99 | Eight cost losses, all on free observations |
| REVIEW-02 shallow / enhanced root / overlap | 191.01 / 341.18 / 488.40 | Common external wall timer including replay. All match the same objectives on this sample |

REVIEW-02 was deliberately designed against the exposed failure pattern. Use enhanced root for 17 free cases. Reject 16 paid cases by the perfect-state risk floor. Accept 30 paid depth-three solutions and retry one empty result with enhanced root. The shallow comparator has median 2.84 ms versus 1.74 for enhanced root and 2.35 for overlap. Its aggregate advantage is concentrated in expensive cases. It cannot certify general optimality. A four-bit parity regression shows that a feasible cap can waste 0.3 units even with fallback. Do not interpret post-selection ties as confirmation. Arithmetic differs between exact integer pricing and floating frontier code. Both solve the same model to the stated tolerance on these cases. Panel A uses internal timers excluding replay. Panel B includes replay. Common table generation is excluded from both. Frontier calls run to completion under the batch cap. Pricing has a cooperative two-second limit. No review calls timed out. Earlier larger-panel timeouts remain bounded or unresolved in the supplement.

Two workflow topologies, two deadline levels and a small number of binary failure patterns constrain the evaluation. Both network sensors disappear in 48 draws. The all-depth audit and optimizer share the same schedule simulator. Inspection takes no time and has known conditional likelihoods. Activation and rent are paid once per occupied site and per reserved slot respectively. Busy time, transfer and late penalties are incremental. No API payment is included. There is no measured provider saving, calibrated sensor noise, GPU throughput or model-quality result. The risk indicator counts any late workflow. It differs from the sum of per-workflow penalty indicators.

## Reproduction and disposition

From the repository root with Python 3.14.10 and project dependencies, CPU only. The first audit attempt found float indicators in the reference script before emitting any row. The script now validates and converts those indicators to integers. Each new batch has 180 CPU seconds and 240 wall seconds. No old results were replaced.

    export PYTHONPATH=src
    out=$(mktemp -d)
    timeout 240 python scripts/review01.py audit "$out/exact.jsonl"
    timeout 240 python scripts/review01.py timing "$out/timed.jsonl"
    python scripts/review01.py summary "$out/timed.jsonl"
    timeout 240 python scripts/review02.py "$out/challenger.jsonl"
    python scripts/review02.py results/review02.jsonl summary
    MPLCONFIGDIR=/tmp/certplt python -m pytest -q
    python -m compileall -q scripts src tests
    (cd manuscripts/extended && latexmk -pdf -interaction=nonstopmode -halt-on-error extended-paper.tex)

Evidence is in results/review01_exact.jsonl, results/review01_paired.jsonl and results/review02.jsonl. Timing seeds are 9137 and 9138. The existing FG-01 timing data describe the original implementation. Use the source lock for historical software reproduction. The revised supplementary Appendix J gives separate results for the corrected solver.

162 tests passed. The compiled PDF has nine main pages, page 10 for references and pages 11–20 for the supplement. Visual inspection of all pages found no clipping or missing graphics. No LaTeX warnings. SHA-256 87a056e4405acea5d5d64cd7ef14d254b1b195e8be9c1343611774c5b018ab49. Retrieve the local delivery revision with git log -1 --format=%H -- research/FINAL_ADVERSARIAL_REVIEW.md.

The decision would change with a sharper result under realistic output restrictions or a well-supported practical contribution on separately locked workloads with measured counterfactuals. Existing evidence warrants a bounded optimization claim under the stated assumptions. It does not justify a general algorithmic breakthrough.
