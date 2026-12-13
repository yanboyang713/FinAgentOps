# FinAgentOps Algorithmic Research Roadmap

## 2026-12-13 — Internal adversarial review

The [review](FINAL_ADVERSARIAL_REVIEW.md) identifies the strongest remaining benchmark challenge. A post-hoc three-probe rule with free-signal handling matched every exposed optimum. Future claims require a fresh comparison with enhanced root and that rule, separating typical runtime from aggregate time and service feasibility from savings.

## 2026-12-13 — Inspection bounds from common output mass

The [all-budget relaxation](FEASIBILITY_GUIDED_THEORY.md) gives a sharp bound over arbitrary finite output alphabets at fixed overlaps. Priority questions concern fixed binary reports and dependencies that survive conditioning. Avoid repeated tuning on FG-01, which has been examined.

## 2026-12-12 — Feasibility-guided CBRIA

FG-CBRIA now exposes a feasible lottery, lower bound and cooperative timeout status. The pressure point is cheap informative sensing on large nonexchangeable panels. Test against the enhanced root frontier and direct pricing before claiming improvement. Structural risk analysis applies only after verifying the conflict-channel assumptions. Fresh data and a proof of broader applicability are still needed.

## 2026-12-12 — Adaptive CBRIA

A history-level stopping rule is now available. The stronger all-price test is proved for a clairvoyant relaxation and remains unimplemented. Any further runtime work should include root-only screening and optimized shallow policies. The latter may sacrifice feasibility. Claims of novelty require a broader comparison with acquisition and constrained planning literature.

## 2026-12-12 — Certified screening

The static CBRIA implementation establishes a restricted reduction. Its most important open question is whether informative, nonexchangeable channels admit useful risk-preserving simulation bounds. Benchmark against action dominance and symmetry including preprocessing. Strong economic superiority remains unestablished.

**Status (updated 2026-12-12 after sensor-subset decomposition):** JOINT-PROV-CHANCE-01 finds all-sensor net VOI positive versus no information in 128/288 deterministic and 130/288 randomized feasible cells; incremental gain over best single is 0.01147/0.00625 mean normalized units. JOINT-PROV-SUBSET-01 finds the compute pair explains nearly all randomized bundle value; adding network improves deterministic policies in 13/296 cases (mean 0.00170) and changes no randomized outcome beyond `4.44e-16`. This is a limited exact opportunity signal, not an algorithmic result. The study remains a tiny finite model (two sites/workflows, up to four tasks/eight worlds) with simultaneous arrivals, list scheduling, synthetic prices/risk/observation models, and no calibrated inference or independent workload source. It offers no novel scalable algorithm or measured cloud benefit. Prior RBRP still ties best-single on its evaluated OAT matrices. Antigravity review remains quota-blocked.

## 1. Target and current gap

The intended publication contribution is a novel, scalable algorithm for costly information acquisition jointly with economically efficient placement of interdependent AI-agent work. The current validated work is a finite-model diagnostic and integration prototype. It is not that algorithm and has not established an end-to-end workload benefit.

The most useful current findings motivate, but do not solve, the algorithmic problem:

- Larger catalogs (3–50 sites) did not create inspection in a nested environment with a dominant co-location option and no finite capacity.
- In 45 exact network cases, every default-penalty full-state EVPI is `$0.00001560–$0.00002276`, below the assumed `$0.0005` fee. Network signals do not switch the tested economic placement.
- The legacy posterior-risk-score heuristic can value score changes that are not expected monetary savings. The scalable heuristic gates on expected operating-cost reduction but uses approximate world/placement evaluation. Exact shared-chance oracles optimize a different, ex-ante policy objective.
- In 12 synthetic workflow-to-inference matrices, noisy risk-neutral net VOI is negative in all 12; deterministic and randomized shared-chance policy classes each have positive net value in 11/12. Values depend on synthetic, unmatched model/performance assumptions and cannot be described as cloud savings.
- The EVAL-05 forced-sensor follow-up on the recurrent 12-matrix development set makes the policy-class effect explicit: compute inspection is net-positive in 11/12 under randomized shared chance, while availability's forced deterministic gain is subsumed by randomized no-signal action mixing. Candidate ranking must compare against the strongest feasible no-information policy class, including permitted randomization.
- Abstract recurrent belief-DP results, shared-component complementarity examples, and information-expiration bounds are not integrated into the workload economics matrices.
- The JOINT-OPP capacity diagnostic establishes a synthetic mechanism where joint compute probes can beat the strongest single probe (118/384 risk-neutral cells, 38/112 comparable shared-chance cells). Exact adaptive policy beats repeated one-step greedy in only 18/384 risk-neutral cells (mean gap .001026 normalized units), so this result alone did not justify a new sophisticated policy.
- JOINT-PROV-01 uses a priced two-slot option and finds exact adaptive multi-sensor gains over best single in 68/84/106 of 384 cells across three synthetic rent values, with mean incremental gain 0.00527/0.00524/0.01122 normalized units. Under the shared chance constraint at rent 0.20, all sensors improve on best single in 86/296 deterministic and 80/296 randomized feasible comparisons; mean gains are 0.01147/0.00625. These are exact finite-oracle values in a deterministic scenario grid, not a novel algorithm or calibrated procurement result.
- Sensor-subset decomposition at the same rent/risk point finds mean compute-pair improvement over best singleton of 0.00977 deterministic / 0.00625 root-randomized. Network adds a small deterministic improvement in 13/296 cases; it adds no value to the randomized compute pair in the tested grid. This is not a general screening theorem.
- The finite-capacity screen has simultaneous zero-time arrivals, at most two sites/four tasks/eight worlds, state-independent transfer prices, binary deadline penalties, no API/inference-quality alternatives, and uncalibrated binary sensors. Only JOINT-PROV represents rent, and that price is synthetic. Do not represent these prototypes as a calibrated resource-constrained execution economics framework.

These results say the next method must represent the *economic decision and feasible policy class* accurately. Merely adding sites, increasing uncertainty, or inspecting more candidates is not a justified algorithmic direction.

## 2. Candidate directions and selection

| Candidate | Mechanism and mathematical basis | Main risk / disposition |
|---|---|---|
| A. Shared-state, risk-budgeted receding-horizon control (priority) | Belief over persistent exogenous compute/network modes plus observed endogenous queue/capacity state; action jointly provisions, places DAG tasks, chooses inference endpoint, and chooses inspections. Track remaining horizon and shared SLO-risk budget. Use exact belief/risk-budget DP as a small oracle, then a receding-horizon approximation with feasible incumbent and bounds. | Constrained POMDPs and CICS already cover important pieces. Novelty is unresolved; proceed only if the shared-component observation model and workflow/resource coupling yield a provable structural result or a demonstrated algorithmic advantage over these methods. |
| B. Decision-aware sensor screening | Compress deployment actions into state-wise cost/violation signatures; screen sensors by achievable policy improvement, fee, observation noise, and constraint slack rather than entropy/hash rank. Preserve joint sensor bundles when complementarity is possible. | A screening score alone may be a heuristic. Require a safe value upper bound or quantify regret against exhaustive screening on exact cases. |
| C. Shared-component observation factoring | Represent each sensor as observing a subset or noisy function of shared infrastructure factors; avoid treating links/GPUs as independent boxes when they share a provider, AZ, cluster, or bottleneck. | Factorization may be wrong and posterior inference can be expensive. Validate dependencies and observation likelihoods from sourced data before relying on independence. |
| D. Expiry-aware recurrent inspection | Use transition kernels and validity/expiration states to decide reuse, reinspection, or abandon stale information; account for migrations and switching. | Static-state amortization is not sufficient. Transition calibration and queue dynamics are currently absent. |
| E. Joint provisioning/placement and information | Couple fixed capacity rent, marginal service cost, queueing/SLO, and inspection so that information may affect a provisioning threshold, not only task assignment. | Requires quality-matched serving profiles and finite shared capacity; current API/GPU comparison is not quality-equivalent. Defer until data/model adequacy is established. |

**Selected coherent direction:** The exact model now includes finite priced provisioning under a shared chance constraint, but rent, arrivals, sensing, and operations remain synthetic. The subset decomposition points to compute information as the main randomized-policy driver, with small deterministic network gains. Next validate arrivals/queueing and profile compatibility; then determine whether a decision-signature or shadow-price-based screening rule can be proved safe in a restricted model. Only if value persists under independent workloads and strong practical baselines should Candidate A (receding-horizon risk-budgeted joint control) proceed. B remains conditional on a valid bound; C/D remain conditional on sourced state dependence and temporal evidence. Do not combine mechanisms before exact tests isolate effects.

**Updated algorithmic gate:** The shared-chance comparison is complete and reveals modest incremental multi-sensor value in a subset of the synthetic grid. Next isolate which sensor subsets create that gain and determine whether a policy-independent or decision-aware screening bound can exclude low-value sensors without regret. Afterward add independently sourced pricing, arrival/queue state, trace-derived concurrent DAGs or a declared generator, and compatible performance/observation inputs. A scalable successor is justified only if opportunity survives stronger models/baselines. It must preserve a feasible incumbent, expose an auditable bound/abstention rule, match exact solutions on tractable instances, and beat greedy one-step, rolling-horizon and best-single practical policies at equal budgets on locked workloads. No such algorithm is established yet.

## 3. Proposed formal structure (not yet implemented)

For epoch `t`, let `G_t=(V_t,E_t)` be one or more concurrent workflow DAGs. Let `X_t` be the observed resource state (capacity, queue occupancy, model residency) and `Z_t` the latent infrastructure mode (availability, throughput/congestion, network state). A belief `b_t(z)` summarizes persistent-state uncertainty. Candidate inspection `s_t` incurs fee `d(s_t)` and observation `Y_t` follows a sourced likelihood `P(Y_t|Z_t,X_t)`; information validity/expiration and mode transition are explicit.

A deployment/provisioning action `a_t` jointly assigns tasks to compatible API or self-hosted inference endpoints and provisions/releases resources. It produces operating expenditure `c_t(a_t,Z_t,X_t)`, workflow completion/SLO loss, and next observable resource state. A horizon policy minimizes expected total operating, inspection, provisioning, migration, and switching costs subject to an explicitly chosen service-risk constraint (per-workflow, per-epoch, or cumulative). These alternatives are different optimization problems and must not be mixed.

For the small-instance reference, construct an exact constrained belief-state dynamic program. A suitable state is `(t,b_t,x_t,r_t,e_t)`, where `r_t` is remaining allowable risk under the chosen shared constraint and `e_t` encodes information expiration/age. Enumerate action and sensor choices; compare against exact static placement/inspection enumeration. The recurrence and feasible-set semantics must be derived from the actual chance-constraint definition before implementation. If a Lagrangian relaxation is used, report primal feasibility and duality gap; do not assume a multiplier produces an exactly feasible policy.

A scalable candidate is receding-horizon search over *decision signatures*: each candidate deployment is summarized by state-indexed operating-cost, violation, capacity-use, and transition vectors. An inspection candidate is retained only if its observation can improve a lower/upper bound on the risk-budgeted policy value or alter a feasible nondominated signature. This creates a falsifiable design—not a claimed guarantee. Any screening bound must be proved against the exact finite oracle before it is used to prune. Sensor bundles must be retained or bounded where complementarities arise.

## 4. Closest competing work and novelty test

The literature review currently verifies adjacent, nonidentical formulations:

- **Weitzman / Pandora's Box and generalized variants:** costly inspection and selection; classical index optimality relies on its model assumptions. Correlated, non-obligatory, and Pandora-Gittins variants broaden the theory.
- **Markovian Price of Information (M-PoI):** pays for Markov transitions that reveal combinatorial input information; directly relevant to sequential information actions.
- **CICS:** information acquisition as an MDP for combinatorial selection, with approximation results for matroid-constrained classes. This is the closest broad algorithmic comparator and is a serious novelty risk.
- **Constrained POMDP / finite-horizon POMDP:** belief-state and risk-budget DP are established tools; FinAgentOps cannot claim these solvers as novel primitives.
- **RAO* (Santana et al., AAAI 2016):** heuristic AO* belief-space search with admissible execution-risk bounds; returns optimal deterministic finite-horizon chance-constrained policies and handles nonterminal violations. It is a direct solver comparator. A fair future baseline must adapt the exact same cost, paid-inspection actions, observation timing, and risk semantics; RBRP's root-randomized policy class must be reported separately.
- **LLMSched:** uncertainty-aware scheduling of compound LLM applications with stage profiling and JCT objective; profiling is coupled to workflow execution.
- **Herschel:** overhead-aware adaptive serving-stack profiling and optimization.
- **HEFT/HCOC and heterogeneous workflow schedulers:** DAG assignment, communication, makespan, and/or cloud provisioning economics.
- **CherryPick and cloud profiling:** paid configuration trials for recurring analytics performance/cost objectives.

Before any novelty statement, prepare a source-verified comparison of: (i) decision variables (task placement, provisioning, sensors), (ii) whether information is shared across alternatives/workflows, (iii) observation timing/noise/price, (iv) resource and queue state, (v) SLO constraints and whether risk budgets are shared across branches/epochs, (vi) state persistence and expiry, (vii) objective, and (viii) guarantees/complexity. An application label or terminology difference is not a gap. If CICS or constrained-POMDP formulations subsume the proposed model without a new structural property, position the work as an application/empirical systems paper or reformulate; do not claim a new class.

The 2026-12-12 ALG-03 audit found that a generic Blackwell garbling does not immediately preserve cumulative chance-risk policy signatures when the observation is itself the violation event. A one-sided false-positive-only garbling is a sufficient coupling condition, but the current development matrices have no strictly different channel pairs satisfying statewise cost/risk dominance; no implementation or novelty claim is warranted.

## 5. Potential theoretical contributions (hypotheses, not claims)

1. **Feasible information-value bounds:** derive state/action- and risk-budget-aware upper bounds that safely screen an observation before solving the full signal-contingent policy. The existing pointwise cost-minimum certificate is a special sufficient test and is recomputed per matrix; generalization to capacity, switching, or randomization needs a proof.
2. **Shared-sensor complementarity characterization:** characterize when observations of different components are substitutes, additive, or complementary for a workflow placement problem. Existing exact counterexamples show that generic submodularity cannot be assumed; they do not characterize realistic cases.
3. **Expiry and persistence bound:** extend the existing total-variation/Dobrushin stale-information bound to an explicitly defined recurrent risk-budget model, if switching and endogenous capacity can be handled. Otherwise retain the existing narrow theorem and do not overextend it.
4. **Algorithm guarantee:** prove approximation/regret/constraint guarantees for the proposed receding-horizon or screening method under restricted assumptions (e.g. finite actions, bounded costs, specified transition mixing or decomposable workflows). No guarantee is presently available.

Each result must include assumptions, proof, counterexample search, and comparison to existing constrained POMDP/M-PoI/CICS results. If no nontrivial theorem survives these comparisons, algorithmic novelty must come from a clearly measured empirical advantage and the paper must state that boundary.

## 6. Implementation and experiment plan after explicit authorization

### Gate 0: evidence adequacy
- Pin compatible model, revision, precision, inference engine, GPU profile, workload, and price source.
- Keep externally measured, derived, interpolated, calibrated, and synthetic values in separate fields.
- Require independent held-out validation for predicted latency/goodput; no local GPU measurement is available.
- Establish API/self-host capability or quality constraints; otherwise keep cross-mode results as labeled scenarios.

### Gate 1: integrated exact oracle
- Implement one resource-constrained concurrent DAG case with finite GPU/KV memory, queueing/capacity, provisioning rent vs marginal cost, network cost, availability, and explicit API fallback.
- Generate cost, SLO, state transition, and observation-likelihood tensors from the simulator, not hand-assigned VOI matrices.
- Cross-check a tiny instance by direct enumeration and independently coded arithmetic. Preserve API-only historical reference.

### Gate 2: algorithm and baseline comparison
Use identical action sets, observations, risk semantics, runtime/memory budgets, and hardware model. Baselines:
- Cheapest feasible placement; risk-aware placement without inspection.
- Random, periodic, and uncertainty/entropy-guided inspection.
- Classical Pandora-style reservation/gain heuristic where its assumptions can be stated; greedy one-step monetary VOI.
- Rolling-horizon / receding-horizon optimization.
- Proposed method.
- Exact finite-horizon constrained DP and exhaustive inspection/placement on small cases.
- Full-information oracle as an upper-bound reference, not a competing practical method.
- Add CICS/M-PoI/LLMSched-style baselines only where their source formulation can be faithfully adapted; otherwise compare structural assumptions and do not mislabel a proxy as the original algorithm.

### Gate 3: preregistered evaluation
- Development and held-out workloads are disjoint and locked before tuning; use paired workload/configuration seeds.
- Stress workload DAG size/shape, provider/AZ factors, GPU and memory capacity, arrival concurrency, uncertainty, persistence, sensor accuracy/fee, risk budget, and workload recurrence without selecting conditions based on favorable VOI.
- Metrics: total cost components, SLO violation probability, inspection spend/count, switch/migration/provisioning events, policy regret or exact gap, runtime/peak memory, and calibration error.
- Report paired confidence intervals, effect sizes, workload and scenario variation, solver gaps, and full negative results. Predefine a practically meaningful cost/SLO threshold and correction for multiple primary comparisons.

## 7. Falsifiable hypotheses and success criteria

- **H1:** Under an audited action set, the proposed method's inspection decisions have nonpositive regret relative to exact constrained DP on tractable cases within a declared tolerance. Falsified by material unexplained gaps or infeasible returned policies.
- **H2:** Decision-aware screening reduces runtime relative to exhaustive sensor evaluation while preserving a proved bound or empirically small exact-oracle gap on held-out small cases. Falsified if pruning removes valuable bundles or provides no compute advantage.
- **H3:** With recurring workflows and empirically supported persistent shared states, the method reduces total cost versus strong practical baselines while maintaining equal or better SLO compliance. Falsified if EVPI remains below fees or savings vanish under held-out profiles.
- **H4:** Any gains persist across non-dominated resource/cost profiles and are not explained by unequal information, action spaces, or optimization budgets. Falsified by a narrow single-profile effect.

Publication success requires a genuinely differentiated algorithmic contribution, fair strong baselines, statistically supported practical cost improvement with comparable SLOs, small exact-instance gaps, superior scalability to exact sequential optimization, and correct abstention when information has no value. A theorem or novelty claim alone is insufficient; a synthetic positive case alone is insufficient.

## 8. Failure modes and stop rules

Stop or reformulate if the pointwise/shared-chance upper bound stays below all reasonable sourced inspection fees, observations rarely change feasible actions, the objective is dominated by placement-independent API charges, model quality cannot be matched, capacity/queueing cannot be validated, the algorithm is subsumed by CICS/constrained POMDP without a useful structural gain, or improvement disappears under equal-budget held-out tests. Do not raise uncertainty, fees, failure penalties, or workload difficulty solely to make information valuable. In zero-value cases, correct non-inspection is a desired behavior.

## 9. Prioritized next tasks

1. **Within the current authorized window:** source-verify the constrained-POMDP and CICS/M-PoI comparisons and prepare a manual independent-review handoff; do not claim novelty from the current action reduction.
2. Freeze one realistic, quality- and profile-compatible workload/resource instance class; document what empirical parameters are still unavailable.
3. Derive the precise shared-risk-budget state transition and exact constrained-DP oracle; prove its recurrence from the chosen objective.
4. Build the smallest integrated capacity/queue/placement/inspection economics instance and test against exhaustive enumeration.
5. Develop and prove a decision-signature screening bound; retain exhaustive sensor search until proof and exact-case checks pass.
6. Implement baselines under a common action and compute budget; run development only.
7. Lock held-out workloads and preregister metrics/seeds before confirmatory evaluation.
8. Obtain independent math, implementation, and statistics review; integrate only verified results into the paper.

The current authorization covers CPU-based mathematical development, implementation, and experiments through 10:00 AM EST on Dec 12. The observation-preserving action reduction is now supported as an exact finite-model preprocessing result, but ordinary POMDP action reduction is established and therefore does not satisfy the novelty gate by itself. RBRP still matches its best single-sensor policy in every previously evaluated matrix. The next research step must first inspect whether the available workload/state model contains any economically distinguishable sensor-dependent recourse; do not tune assumptions to make it so. If not, document the no-go and avoid claiming a novel or superior inspection policy. Any later work after this authorization window requires owner direction.

## 10. Overnight disposition and next algorithmic gate (2026-12-12)

The additional work closed two implementation questions, not the publication novelty gate:

- The recurrent frontier previously omitted continuation decisions conditional on the observed SLO event. It now has the correct event branch for its declared policy class and matches an unpruned deterministic-tree enumerator on the regression case and 12 tiny seeded models.
- The corrected full-feedback frontier is expensive on workload matrices: one three-state case with four retained actions completed in 17.94 seconds, while three later cases with 8, 16, and 10 retained actions hit 120-second caps. This makes it a useful tiny exact reference, not a scalable baseline in its current form.
- RBRP's joint-sensor incumbent tied compute-only sensing through the complete H<=3 grid. At H=4, two workflows again tied within residual duality gaps, while the third timed out; H=5 was not evaluated. The evidence does not justify more horizon-only sweeps.
- The action reduction yields exact policy-value preservation and a runtime gain on the recorded workload set, but identical-observation-channel action elimination is standard POMDP practice. It is not presented as a novel FinAgentOps method.

### Prioritized successor (hypothesis, not a result)

The next viable algorithmic direction is a **shared-component, resource-constrained information-and-placement decomposition**. Infrastructure factors should represent empirically identifiable shared GPU/cluster/AZ/network conditions; workflow subproblems choose DAG placements and inference routes; a master coordinates finite capacity, recurring-state belief, inspection fees, and one global SLO-risk budget. Exact enumeration/LP/DP remains the oracle on small factored cases. A candidate scalable method may use dual prices for shared capacity/risk plus a decision-aware sensor bound, but this is a design hypothesis and uses familiar decomposition/POMDP machinery. Novelty would require a proved result specific to the induced factor/observation structure, not just assembling standard components.

Before implementation, complete these gates in order:

1. Obtain model/engine/precision/hardware-compatible inference profiles and define a quality/capability eligibility rule. Until then, do not treat API and self-hosted alternatives as interchangeable.
2. Validate shared GPU capacity, queueing and KV memory semantics against an existing CPU simulator or held-out published benchmark profile. If not possible, isolate a clearly synthetic stress-test track.
3. Specify which pre-deployment measurement observes each latent component, with imperfect likelihoods, cost, delay and validity. Check identifiability and whether the signal changes a feasible cost-risk decision on real workflow matrices.
4. Derive a factorized exact small-instance objective and prove any decomposition or safe screening condition. Include counterexamples when shared factors or action-dependent SLO feedback break separability.
5. Compare the fixed candidate against no inspection, best-single sensing, greedy one-step VOI, random/periodic/uncertainty-guided inspection, rolling horizon, RAO* where applicable, and exact constrained DP under matched information, action, risk and compute budgets.
6. Freeze the method before a fresh evaluation source; the existing OAT IDs are generated traces and the previously used splits are not untouched confirmation.

**Falsifiable hypothesis:** with calibrated non-dominated shared-capacity profiles and recurring workflows, jointly priced component observations plus capacity coordination can reduce total operating-plus-inspection cost relative to best-single and rolling-horizon policies without worsening the same ex-ante SLO budget; on tractable cases it stays within a predeclared exact-oracle gap while solving larger cases where the exact frontier times out. Falsify if feasible operating decisions rarely change, VOI upper bounds remain below fees, the candidate collapses to a known RAO*/CICS/POMDP method without an advantage, or any gain disappears under matched-quality profiles and fresh workloads.

This candidate is not implemented or evaluated. The 2026-12-12 manuscript must describe the current RBRP and pruning experiments as diagnostic evidence and keep this direction in the roadmap, not as a contribution.
