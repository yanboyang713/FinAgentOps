# Research plan

## 2026-12-13 — Internal adversarial review

Treat the fee-dependent depth rule as a challenger for independent testing. Require fresh evidence before generalizing any speed or cost comparison. Prioritize a sharp binary-output result or operationally measured workload evidence over timing repeats on FG-01.

## 2026-12-13 — Inspection bounds from common output mass

Retain the envelope as an optional cost certificate. The principal theoretical limitation is that the ideal experiment can reveal an entire world in one reading. A stronger universal result would require more information about the physical output alphabet or the conflict structure. Evaluate on new models before claiming general speed gains.

## 2026-12-12 — Feasibility-guided CBRIA

The cost of exact all-depth risk auditing rules it out as mandatory preprocessing. Use a full-answer witness only if immediate deployment fails. The two-profile shortcut is a candidate for deployment families with competing failure sets. Validate against non-symmetric channels and new workload families before generalization. Do not reuse FG-01 as a fresh test.

## 2026-12-12 — Adaptive CBRIA

The next unresolved issue is whether useful pruning can be predicted from the number of distinct reachable histories rather than the number of branch cuts. The 48 locked draws are consumed. Replication needs new draws and external evidence on probe fees, validity and quality before operational recommendations.

## 2026-12-12 — Certified screening

The locked synthetic interpolation check is complete. Before generalizing, prioritize matched telemetry and a comparison against symmetry on distinct sensor families. A recurrent extension would need a bound on future belief changes. Avoid extending the one-episode certificate by assumption.

## Updated after JOINT-PROV-SUBSET-01 (2026-12-12)

The exact synthetic screen includes optional one/two-slot provisioning at a synthetic per-episode rent. At rent 0.20 and shared epsilon 0.10, all-sensor net value versus no information is positive in 128/288 deterministic and 130/288 randomized feasible cells; incremental mean gain over best single is 0.01147/0.00625 units. An exact subset decomposition attributes nearly all root-randomized value to the two compute sensors; the network sensor adds a mean 0.00170 deterministic units in 13/296 cases and no randomized value beyond numerical tolerance. This is a limited conditional opportunity, not a safe screening rule or algorithmic contribution. The model still has two sites/four tasks/eight states, simultaneous arrivals, a finite list-schedule action class, synthetic penalties/rents/likelihoods, and no independent workloads. No novel scalable successor is established.

### Next prioritized stages

1. **Validate the operating model:** represent nonzero arrivals/concurrency and shared finite inference capacity, preferably using source-compatible trace structure. Existing generated DAG traces are not production workload evidence. Keep generator choices independent of method outcomes.
2. **Source-compatible inference/economics:** connect only model/hardware/precision/engine-matched profiles and document whether observed prices cover reserved slots, marginal service, or both. Independently validate held-out predictions; until then keep all GPU performance simulations explicitly synthetic or calibrated.
3. **Safe screening theory:** determine whether a decision-signature, value upper bound, or shadow-price criterion can certify when a sensor is dispensable under the stated policy class. The current bundle data are motivation only; any screening claim needs proof and counterexamples.
4. **Novel algorithm gate:** only after exact opportunity persists under independent workloads and the same service-risk objective should we compare a resource-aware rollout/receding-horizon method against best single, repeated one-step VOI, random/uncertainty/periodic policies, and exact small oracles. A new method must be frozen and show either a valid guarantee or an empirical cost/quality/runtime advantage under fresh instances.
5. **Evaluation integrity:** all previous RBRP OAT held-out outcomes are exposed. JOINT and provisioning scenario grids are deterministic synthetic development evidence, not confirmatory samples. Lock new source/workloads/config before any confirmatory evaluation; if independent traces are unavailable, retain exploratory status.

The JOINT and JOINT-PROV outputs are deterministic factorial sensitivities, not probability samples; do not attach inferential confidence intervals or call normalized values monetary savings. The prior course submission remains archived in Git; the extended manuscript reports the distinct free-capacity and synthetic priced-provisioning models separately.

## Objective
Develop FinAgentOps as a mathematically rigorous framework for cost-efficient AI-agent orchestration under infrastructure uncertainty and costly information acquisition. The objective is to minimize end-to-end expenditure jointly over agent placement, inference architecture/placement, communication, and information actions subject to explicit quality, compatibility, resource, availability, and service-risk constraints. “Cost-optimal” names this objective and does not promise a global optimizer. Pandora's Box is the primary theoretical foundation, while methodological development may use other exact, approximation, stochastic-optimization, or learning-based methods when justified. Existing simulator outputs remain the evidence for the narrower validated link-inspection baseline; the broader joint framework is proposed work.

## Audit findings (2026-12-10)
- The active simulator is `integrated_experiment.py`; it enumerates all site mappings for three sites and DAGs of 3 or 5 tasks, routes handoffs over one of three physical topologies, and models independent three-state links.
- A workflow episode has fixed API charge, assignment-dependent compute charge, state-dependent egress/latency, a deadline miss penalty, a posterior chance constraint, and a nested posterior CVaR score. Inspections perfectly reveal current link state and incur a fixed USD charge, but inspection duration is absent.
- `exact_adaptive` is an exact DP only for expected inspection charge plus terminal *posterior* score under the finite independent-link model. It is not globally optimal for ex-ante CVaR of realized policy cost.
- The evaluated OAT collection is generated/synthetic, not production telemetry. Prices, compute normalization, link profiles, failure penalty, priors, and deadlines are scenario assumptions.
- Seed-6111 primary outputs and seed-6112 replication exist. The fresh seed-6111 rerun reproduced five core inspection-comparison policies (1,209 rows each) within 1e-12. A first rerun differed on 115/1,209 `greedy_taskwise` mappings. Sorting set-derived dependency edges fixed hash-seed nondeterminism; the final rerun differs from historical output on 82 mappings, and the saved result has no source revision. Paired workflow-clustered intervals include zero for adaptive policy cost differences; broad improvement is not supported.
- The preliminary TeX has unresolved TODOs about model details, DP, data/run counts, metrics, and references. It claims 806 runs per policy, which requires confirming whether this means 403 workflows x 2 state seeds.
- The root has user-modified and untracked inputs. Preserve them and all existing results.

## Ranked research gaps
| Rank | Gap | Scientific importance | Information gain | Cost |
|---|---|---:|---:|---:|
| 1 | Correctness of execution timing, failure-dependent costs, CVaR, and information benchmarks | Critical | Very high | Medium |
| 2 | Redesign placement-dependent inference economics (API, self-hosted GPU, hybrid) with quality constraints | Critical | High | High |
| 3 | Clarify objective mismatch: posterior nested CVaR vs ex-ante policy cost/risk; define what exact DP certifies | Critical | High | Medium |
| 4 | Novelty gate against stochastic optimization and information acquisition literature | High | High | Medium |
| 5 | Sensitivity regimes and break-even inspection prices, with locked cohort | High | High | Medium |
| 6 | Noisy/correlated/stale observations and inspection latency | Medium/high | High | High |
| 7 | Validate 50-site feasibility with exact small-instance gaps and broaden task/communication workload scale | High | High | Medium/high |
| 8 | CloudSim calibration validation and external price/network calibration | Medium | Medium | High; no paid cloud use |

## Hypotheses and success criteria
- H0 (reproduction): the primary implementation reproduces saved seed-6111 outputs to floating-point tolerance, with 15,717 episode rows and matching aggregate metrics.
- H1 (decision value): within stated assumptions, exact adaptive inspection weakly improves its *model expected inspection-charge plus terminal score* over stop-now; this is a Bellman invariant, not evidence of lower realized policy cost. Validate on exhaustive tiny instances and source logic.
- H2 (practical value): adaptive inspection produces a meaningful reduction in held-out total cost without unacceptable SLO degradation versus no-inspection and matched-count random. Predefine meaningful cost reduction as 1% of no-inspection mean and noninferiority margin for SLO rate as +1 percentage point; current two-seed evidence does not meet this bar.
- H3 (structure): value of inspection increases in regimes where uncertain links change the selected feasible placement, and decreases when inspection cost dominates gross VOI. Treat this as a development hypothesis; reserve held-out configurations.

## Protocol and budget
- First reproduce the existing primary run into a unique temporary directory and compare with the committed seed-6111 result. Do not overwrite raw outputs.
- Development cohort: existing synthetic OAT workflows, fixed explicitly logged seeds; do not repeatedly inspect the eventual held-out set for tuning.
- Held-out protocol for new work: preregister scenario/seed IDs before running a selected method; paired policy evaluation on identical workload and infrastructure state draws; cluster uncertainty by workflow.
- No paid cloud resources. Local simulation only. The initial scaling iteration is complete; do not add post-hoc tuned outcomes to its held-out cohort. Future parameter sweeps require a separately locked cohort and configuration.
- Relevant smoke checks and LaTeX compilation are permitted by the explicit handover request.

## First iteration sequence
1. Audit completed; preserve root inputs and user edits.
2. Seed-6111 rerun completed with core-policy match and a documented taskwise-baseline discrepancy.
3. DP objective audited and tiny complementarity instance exhaustively checked.
4. The targeted pool now has 40 academic publications/preprints and 9 dataset/software/benchmark/provider records, plus the focused RAO* source check from Dec. 12. IPCO 2019 Markovian Price of Information, SODA 2026 CICS, NeurIPS 2024 cost-aware Pandora-Gittins BO, RAO*'s chance-constrained POMDP search, LLMSched's uncertainty-aware compound-workflow scheduling, and Herschel's on-demand profiling are close information-acquisition/workflow comparators; classical finite-horizon POMDP alpha-vector methods provide an exact restricted solver baseline. Frontier and BLIS offer CPU inference simulation but not economic information acquisition. FreeInference and Chutes are workload sources, not validation of our economic model. Comprehensive screening, nearest-work synthesis, and novelty clearance remain open.
5. For information validity, use the exact finite-state DP as a small-instance oracle; the tested stale-signal `R B δ(P)^t` ceiling applies only to a single delayed decision with fixed one-period costs and no intermediate feedback or switching. Integrating this bound into the real workflow objective requires a separate derivation. Joint-signal inspection must also be evaluated for complementarity before using singleton screening.
5. Historical revision-1 record: both paper files compiled at that stage. Under D-037 the course artifact is now archived and the extended paper is the only active manuscript (12 pages in revision 2).
6. Next: resolve provenance, lock held-out scenarios, then assess switching/feasibility mechanisms. Report unfinished literature and visual inspection explicitly.

## Updated priorities after site-scaling result
1. Check coordinate-descent placement gaps against exhaustive search on every 3-site workload/selected small 5-site cases; add a large communication-intensive workload sample chosen independently of prior outcomes.
2. Expand and evaluate inspection candidates without tuning on the completed 15-workflow held-out cohort; log best gross VOI, net VOI, and placement/feasibility changes for each considered link.
3. Calibrate the synthetic site/link catalog against measured public-cloud prices and inter-region latency/bandwidth, with date-stamped provenance; retain uncertainty ranges and do not treat list prices as quotes.
4. Extend cluster/seed replication and include transfer-heavy cases where co-location is not automatically optimal. Preserve SLO and API/compute/egress cost decomposition.
5. Finish the systematic closest-work review and baseline source-provenance investigation before claiming novelty.

## Updated priorities after correctness and exact EVPI audit (2026-12-11)
1. The previous scalable site-count pilot and confirmatory outputs are invalidated for timing, SLO/chance, failure-cost, CVaR, VOI, and runtime interpretation. Preserve their files and use `results/site_scaling_corrected_20261211/` for corrected scaling evidence.
2. The one-link exact network EVPI and score VOI are zero on the current audited three-site cohort, where the screen includes every link. Antigravity review plus an independent catalog check found a fastest/lowest-effective-cost site in each synthetic site prefix, with no capacity or queue constraints; this dominance can explain the result even if API cost is removed. Do not attribute the null solely to fixed API charges, and do not treat the 45 coordinate-descent matches as informative gap validation.
3. Develop an explicit three-mode economic model: external API (existing reference), self-hosted inference, and hybrid. Require a quality/capability constraint, avoid API/GPU double-counting, account for heterogeneous accelerator throughput/cost, availability, and queueing. Keep all profiles labeled synthetic until supported by measured/procurement data.
4. Add compute/endpoint/queue information states and recurrent executions with validity horizons only after the new execution economics are separately unit-tested. Evaluate cost amortization and expiry as distinct mechanisms.
5. Then run candidate-pool sizes 3/5/10/20/50/all and compare hash, decision-aware dependency/critical-path screening, and exhaustive VOI. Use the new economics and independently selected workloads; include exact solver at small N and equal-budget placement methods.
6. Remaining urgent audit work: directed path billing semantics, Monte Carlo uncertainty for rare availability with 32 samples, and site capacity/queueing. The current model assumes unlimited parallelism on each site.

## Research direction and staged roadmap (2026-12-11)

**Title:** *FinAgentOps: Costly Information Acquisition for Cost-Optimal AI Agent Orchestration in Heterogeneous Hybrid Clouds*.

### Research questions
1. When does paid information about networks, computing, inference throughput/queues, endpoints, and availability change the feasible orchestration decision enough to repay its direct and delay costs?
2. How do external API, self-hosted, and hybrid inference architectures change placement-dependent end-to-end economics when model quality and capability are held equivalent or explicitly constrained?
3. Which exact and approximate combinatorial optimizers deliver useful solution quality and runtime as agent, model, site, and inspection choices grow?
4. How do recurring executions, information validity horizons, and staleness alter sequential inspection and amortization decisions?

### Evidence boundary
- **Validated baseline:** regression-tested corrections for co-located precedence, blocked node-level task charges, and fractional empirical CVaR; exact finite 3-site comparisons; and synthetic 3–50-site run outputs. Antigravity’s independent static review found model semantics still needing correction/specification (link-state availability, failure/transfer accounting edge cases, rare-event MC, and catalog dominance). Treat reported zero network EVPI as conditional on the catalog/workload and the 45 exact solver matches as uninformative about nontrivial search gaps.
- **Proposed extensions:** placement-dependent API/self-hosted/hybrid inference; heterogeneous CPU/GPU capacity, throughput, queueing and availability; joint compute/inference/network inspection; recurring runs and information expiry; new scalable optimization methods and guarantees. These are research hypotheses, not current results.

### Staged evaluation gates
1. Specify a common quality/capability eligibility rule and cost ledger for API, self-hosted and hybrid modes. Prevent duplicate API and local inference billing. Unit-test components and retain the API-only model as reference.
2. Add heterogeneous CPU/GPU resources, capacity, throughput, queueing and availability; validate timing/cost accounting against exact small instances. Keep uncalibrated profiles labeled synthetic.
3. Add compute, inference, endpoint and network information actions with explicit observation noise, cost, duration and validity. Compare each information type separately before combining them.
4. Add recurring workflow episodes and expiry/staleness. Compare amortized policy cost against no information and perfect-information bounds.
5. On paired development and held-out workloads, compare exact enumeration, multi-start coordinate descent, group-based local search and other justified methods under equal runtime/evaluation budgets. Report solver gaps and workflow-cluster uncertainty.
6. Only after action sensitivity exists, compare hash screens, dependency/critical-path/economic screens, and exhaustive candidate evaluation at pool sizes 3/5/10/20/50/all where feasible. Do not tune on held-out outcomes.
7. Reassess novelty against a systematic literature review before making publication or priority claims. If expected-cost EVPI remains negligible under empirically credible economics, reformulate the research question rather than tuning inspection policy parameters.

## Overnight iteration update (2026-12-11)

The public benchmark audit distinguishes Azure workload traces from MLPerf serving results and identifies BLIS, Vidur, and Frontier as CPU-capable simulation candidates. Frontier's precompiled profiles and agent-state support make it a promising next audit target, but exact profile compatibility remains unverified and the source was not run. LLMSched and Herschel are close related systems for uncertainty-aware workflow scheduling and overhead-aware profiling; neither currently validates FinAgentOps economics or clears its novelty. The source-qualified registry is reproducible, but there is still no matched external validation of a FinAgentOps inference model. A small finite-state Markov belief DP is implemented and cross-checked on tractable synthetic cases. Its exact sensitivity is a development result only. Next: obtain Antigravity review after quota reset; connect the DP to explicit placement-dependent inference costs; use a pinned external serving simulator only after held-out validation; and keep compute EVPI unclaimed until uncertainty changes a measured or externally validated cost/feasibility outcome.

### Integration of independent Antigravity review (2026-12-11)

The complete review and Codex disposition are in `research/collaboration/reviews/`. Static findings verified from code/data include the dominant-site prefixes, non-informative coordinate-descent starts, three-domain held-out cohort, rare-event blindness of 32 worlds, and a risk-score EVPI decomposition. Further simulator edge cases are queued as SIM-01/02/03; no major method/code redesign was made before the review was captured. The review's manuscript equation claim is qualified because the equation describes the legacy simulator; the paper must distinguish it from the scalable model instead of retroactively changing historical semantics.

### Inference iteration update (2026-12-11)

- MODEL-01 provides a formal, unit-tested API/GPU billing split, model-revision/precision/memory/context checks, queue/latency primitives, exact Bayesian noisy-signal expected-cost VOI/EVPI, and a validity-block amortization benchmark. These are components, not an integrated agent/GPU placement simulator.
- A 388-workflow development-only reserved-L4/API cost arithmetic screen excludes the 15 held-out `(domain, run_id)` pairs. It finds a 58.4/66.2 workflows-per-hour mean/median bill crossing point for one published L4 VM rate, but it does not evaluate quality, throughput, queues, capacity or SLOs. It cannot be used as a deployment or savings claim.
- No substantive compute-side EVPI is measured yet. The first theorem gate is that if compute state leaves every action cost/feasible set invariant, EVPI and VOI are exactly zero. Next gate: pin one open model revision and obtain a same-model GPU serving profile, then connect state to capacity/SLO/availability outcomes before evaluating compute-only EVPI.
- Antigravity review was requested but blocked by its authenticated CLI's per-account quota (`Individual quota reached`, reset reported in four hours). The captured artifact is a blocker, not a review. Manual Codex check and tests do not replace independent review; request it in a later iteration after quota reset.

### Shared-chance EVPI and randomized-policy update (2026-12-11)

The chance-policy audit corrected an overstrict full-state EVPI certificate: individual statewise failures do not invalidate it when pointwise minimum-cost recourse remains feasible in aggregate under the shared chance limit. The corrected certificate passes at all four audited penalties; upper bounds at `$0`, `$0.05`, and `$0.50` remain below the one-shot fee, while `$5` exceeds it and is an uncalibrated sensitivity. Exact network disclosure still has zero expected-cost value on the tested finite cohort. Because noisy signal randomness can outperform deterministic PI under a shared chance constraint, a randomized-policy oracle and numerical regressions were added. Before more inspection-policy work, integrate compute state into a realistic action cost/feasibility table and measure workload-level compute EVPI; recompute the pointwise-minimum certificate whenever states, costs, or actions change.


## Post-cutoff publication direction (revision 2, 2026-12-11)

The publication objective is algorithm-oriented: develop a novel mathematical optimizer for costly information acquisition jointly with economically efficient AI-agent workflow placement, and demonstrate genuine improvements over strong practical baselines. The current extended manuscript is the only actively maintained paper; course source/PDF/build artifacts are archived at `manuscripts/archive/course-submission-2026/`.

At manuscript revision 2, research and evidence were frozen at `928737f`; the owner subsequently lifted that freeze for the overnight iteration. Current finite negative results and synthetic policy-class contrasts motivate, but do not fulfill, the intended contribution. The prioritized candidate and gated path are in `research/ALGORITHMIC_RESEARCH_ROADMAP.md`: establish novelty against CICS, M-PoI, and constrained-POMDP literature; formulate one shared-state, risk-budgeted recurrent decision problem; verify an exact tiny oracle; prove any screening bounds; and compare fair baselines on locked held-out workloads. The ALG-02 runtime reduction is documented separately and is not claimed as a novel or economically superior inspection algorithm.

## Reauthorized overnight iteration (2026-12-12)

The owner reauthorized CPU-only research through 10:00 AM EST on 2026-12-12. ALG-02 investigated the prior joint-versus-single-sensor tie. The model's placement-action SLO feedback is an information channel, invalidating a broad statewise cost/risk pruning rule. A narrower sufficient reduction—zero switching cost and identical per-state outcome likelihoods—was implemented and validated. In a paired exact-solver comparison it preserved all reported cost, fee, and risk values within `1e-9`; mean joint-solver speedup was 10.34x on development workflows and 8.87x on a preregistered fresh internal generated-workflow set. Runtime excludes matrix generation. Since such POMDP action reduction is established and no policy-value change or economic gain occurred, this does not resolve the novel-algorithm objective. RBRP still ties its best single sensor on all 24 previously evaluated synthetic matrices. The manuscript must present this as a computational result and retain a no-go on economic superiority/novelty unless further authorized work establishes otherwise.

### Recurrent-frontier correctness and horizon extension (2026-12-12)

The corrected Pareto-frontier recursion now conditions future policies on both sensor observations and the observed SLO event. It matches an independent 80,200-tree enumerator on a tiny two-state case and the risk-price solver on 12 seeded tiny models. A workflow-derived bridge produced one match after reducing 32 actions to 4, then three per-case timeouts; a fifth case was unresolved and seven were unstarted. Thus the corrected frontier is validated as a tiny-instance reference but not as a practical workflow-scale oracle. The archived frontier outputs from the earlier no-SLO-feedback policy class are not full-feedback optima.

The H=4/5 extension at persistence .95 completed only two H=4 development workflows; both joint-policy incumbents tied best-single compute sensing at reported precision, and the third workflow timed out at 120 seconds. H=5 was not run. These two cases provide no cohort-level inference. They suggest that exact risk-price recurrence is costly at longer horizons. Recurrence-only tuning is therefore closed. The algorithmic paper contribution remains unestablished: current RBRP does not beat best-single sensing; action reduction changes runtime but not economic value; and the integrated inference profile is synthetic and quality-unmatched. The next scientifically justified gate is to model externally grounded shared-capacity/queueing or component-level observation structure, then prove a structure-specific result and compare against exact constrained-POMDP, RAO*, CICS/M-PoI-inspired, and practical rolling-horizon baselines before making a novelty claim.

### EVAL-05/07 — fee-corrected sensor value by policy class (2026-12-12)

An exact H=1 decomposition was added to distinguish forced-signal gross value from an optional inspection decision. The first enumeration mistakenly filtered the global Pareto frontier, and subsequent attempts mishandled the inspection fee in reported operating/total cost. These historical outputs are preserved but invalidated. The corrected runner computes operating cost before fees, total cost as operating plus exactly one fee, and net value as matched-class gross VOI less that fee. A regression tests this accounting identity, and direct maps agree with the exact single-sensor frontier within `1.39e-17` on 48 sensor/workflow pairs.

With the fixed uncalibrated model, compute sensing has positive randomized shared-chance net value in 8/12 development and 7/12 held-aside workflows; mean net values are `$0.00024222` and `$0.00006262`. The reproducible, pattern-stratified 95% interval excludes zero on development and includes zero on internal held-aside. Availability net value is negative in all 24. Risk-neutral values do not cover the `$0.0005` fee. This supports constraint-dependent information value on some generated cases, but not a robust average economic benefit. The held-aside cohort is internal to the same OAT generator and cannot establish external validity. Do not tune fee, accuracy, or cost matrices to increase the positive count. Next algorithmic work must target a distinct, justified state/action structure and compare matched objectives, including randomized no-information policies.
