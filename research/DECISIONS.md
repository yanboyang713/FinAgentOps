# FinAgentOps research and collaboration decisions

Durable choices are recorded here. New entries should include a date, rationale/evidence, alternatives considered, and consequences. This complements the evolving research plan and iteration log rather than copying them.

## D-034 — Freeze research evidence and transition to manuscript development (2026-12-11)

- **Decision:** Freeze experimental/code research at noon Eastern on 2026-12-11. Work thereafter is limited to writing, source verification, mathematical exposition, evidence consolidation, figures/tables derived from existing artifacts, and review. Do not launch experiments, algorithms, or models. A critical defect may be documented and claims withdrawn; an empirical correction requiring new evidence is deferred.
- **Checkpoint:** `928737f01cf01d8e8a806d093ea4bdf5cd1965c5`, based on `337b2ace32dc2ceabed06e3ce41e75249f38e44b`. Pre-cutoff suite: 91 passed; Python compilation and diff hygiene passed. Working tree was clean at checkpoint.
- **Manuscript scope:** Codex owns the extended manuscript and its bibliography/supporting presentation. Distinguish validated network-inspection results, exact finite-model analyses, and the software-tested trace-to-cost prototype from uncalibrated extensions. No unverified novelty, quality-equivalence, or deployment-benefit claim.

## D-035 — Allow evidence-alignment edits to the course manuscript (2026-12-11)

- **Decision:** In response to the user's updated instruction after the cutoff, the course manuscript may be revised where needed to remove conflicting scientific claims and align its title/summary with the extended paper. Keep it within its existing ten-page course constraint unless that requirement is changed. The extended paper remains the primary publication-oriented document.
- **Rationale:** The original instruction to leave the course paper untouched is superseded; retaining a material contradiction would be undesirable. Revision remains manuscript-only and introduces no new results.
- **Consequence:** The transition SHA-256 is a provenance record, not a requirement to keep the file unchanged. Record the final course-paper hash and compiled page count.

## D-029 — Separate branchwise score deltas from certified expected-cost EVPI (2026-12-11)

- **Decision:** For risk-neutral policy comparison, apply one chance constraint to total ex-ante violation probability across signal outcomes. Branchwise posterior score deltas are not EVPI. A full-state expected-cost recourse result may be identified with deterministic perfect-information EVPI only when the pointwise cost-minimum policy is feasible under the shared chance constraint and the prior action is feasible. The corrected certificate passes at all tested penalties, including zero. For genuinely noisy signals under chance constraints, deterministic PI is not necessarily an upper bound because signal noise can randomize the action; compare randomized policy classes or use the noiseless-partition special case. A finite randomized LP oracle is implemented and tested. Coherent CVaR/risk-score policy value remains open.
- **Reason:** Posterior-by-posterior constraints can exclude a prior-feasible action after a rare observation, violating policy-set inclusion. Separately, a finite counterexample shows a noisy deterministic signal policy with cost 1.4 and violation 0.10 while deterministic full-state recourse costs 2; the signal's randomness acts as a lottery. A randomized full-state policy can emulate it, restoring Blackwell inclusion.
- **Consequence:** Current-source reruns label branchwise outputs as `posterior_score_reduction`. On the 15-workflow/three-topology cohort, certified deterministic full-state EVPI is $0.00006330 at zero penalty (95% workflow-cluster CI [$0.00004803,$0.00008134]) and $0.00001909 at the historical $0.05 penalty (95% CI [$0.00001784,$0.00002034]); both lie below a one-shot $0.0005 fee. These are finite synthetic-cohort results, not claims about recurring or noisy compute information. The $0/$0.05/$0.50/$5 sensitivity remains uncalibrated. Exact shared-chance noisy link-policy analysis is recorded separately.

## D-030 — Separate noisy-signal policies from deterministic perfect-state recourse (2026-12-11)

- **Decision:** Under a shared ex-ante chance constraint, deterministic perfect-information recourse is not a universal upper bound for policies with stochastic observation channels: use randomized policy ordering or a noiseless partition. However, if statewise pointwise-minimum-cost recourse is itself feasible, it attains an unconstrained cost lower bound and therefore bounds every signal/randomized policy over the same state/action cost table. Keep stochastic observation likelihood and execution randomization semantically distinct.
- **Evidence:** Independent AGY review supplied a two-state noisy-signal counterexample. Codex independently encoded it and validated the LP against 150 two-branch and 120 three-branch/action vertex cases. A second partial AGY review found a three-action floating-point hull ordering bug and partial-budget residual risk; both were fixed and regression-tested. The corrected workload certificate checks prior feasibility and aggregate feasibility of pointwise cost-minimum recourse.
- **Consequence:** The previous zero-penalty statement “certificate fails” is invalidated. The corrected certificate passes at penalty 0 with EVPI $0.00006330 (95% paired workflow-cluster bootstrap CI [$0.00004803,$0.00008134]) and at $0.05 with EVPI $0.00001909 (CI [$0.00001784,$0.00002034]). Since the sufficient pointwise-minimum certificate passes on the evaluated cost tables, these bounds apply to any information policy on those same tables; compute extensions with changed costs/actions and CVaR policy EVPI require new analyses. The $0/$0.05/$0.50/$5 charges are uncalibrated sensitivity values.

## D-031 — Stabilize the randomized finite-policy oracle numerics (2026-12-11)

- **Decision:** Use exact rational comparisons of represented binary64 risk/cost coefficients for convex-hull bend tests and marginal-slope ordering, stop immediately after a fractional budget edge, and validate returned branch probability mass. Do not infer robustness from tests with only two actions.
- **Evidence:** Antigravity's partial static review produced a constructive near-collinear 3-action counterexample where rounded cross-products and slope divisions disagree, plus a division/multiplication residual example. Codex reproduced both through targeted regressions. The solver now compares slopes using `Fraction` and explicitly consumes the fractional residual. Tests additionally cover 120 seeded 3-signal/3-action fractional-risk models against product-simplex vertex/edge enumeration. Reproducible independent checks with 3 signals/4 actions are retained in `scripts/validate_randomized_policy_lp.py`; 500 cases (seed 20261211) and 20,000 (seed 20261213) passed under scale-relative tolerance `1e-9 max(|J|, cost_scale*1e-12)`. The intermediate 5,000-case run used a looser tolerance floor. Full AGY review timed out; disposition is partial.
- **Consequence:** The randomized LP is exact in real arithmetic and its current implementation is validated on the stated regression/randomized finite cases, not all floating-point inputs. The solver returns an arithmetic error if branch masses violate invariants. Cost/risk coefficients are still accumulated in binary64, so this is not a formal machine-arithmetic proof for arbitrarily ill-conditioned inputs.

## D-001 — Research title and objective (2026-12-11)

Adopt **FinAgentOps: Costly Information Acquisition for Cost-Optimal AI Agent Orchestration in Heterogeneous Hybrid Clouds**. “Cost-optimal” denotes the minimization objective and is not a claim of global optimality. Preserve historical results; the course manuscript may be revised for evidence consistency while maintaining its ten-page constraint (D-035). See the claim-evidence matrix for validated vs proposed scope.

## D-002 — Use an independent reviewer with explicit evidence boundaries (2026-12-11)

Codex coordinates implementation and experiments; Antigravity starts as independent mathematical/scientific reviewer. Review advice is not authority. Resolve disagreements through proof, tests, experimental evidence, and verified literature. This reduces shared-assumption risk but does not replace human scientific judgment.

## D-003 — Antigravity invocation is read-only by default (2026-12-11)

Use official `agy -p` headless mode with `--mode plan --sandbox --output-format json`; do not use `--dangerously-skip-permissions`. The integration wrapper saves response and provenance but does not apply agent suggestions. Any future implementation task must use an isolated branch/worktree after the starting tree is preserved and clean.

## D-004 — Do not delegate from an ambiguous dirty checkout (2026-12-11)

The initial review records Git `HEAD` and dirty status. Current research edits are uncommitted, so the review is advisory against the observed working tree and is not represented as a commit-pinned independent reproduction. Do not create or merge a worktree from this state. A clean commit/worktree is required for future concurrent code changes.

## D-005 — Treat the scalable zero-VOI finding as catalog-conditional (2026-12-11)

Independent source and CSV checks confirm that `s01` is fastest and lowest hourly cost per CPU factor in the 3/5/8/10-site prefixes, and `s11` is fastest and lowest in the 15/20/50 prefixes; availability is tied at the maximum for both. With no finite site capacity, co-location at the dominating site removes all modeled transfers. Thus the synthetic catalog structurally suppresses placement/network sensitivity. Preserve the measured zero VOI, but do not attribute it to API-dominated cost alone or use the 45 zero-gap cases as a meaningful optimizer benchmark. Next experiments need a documented, non-dominated resource frontier and capacity/queue constraints, selected without tuning held-out outcomes.

## D-006 — Separate risk-score VOI from monetary decision value (2026-12-11)

The exact full-state posterior risk-score EVPI (~$0.0001058/workflow) includes the disappearance of a conditional CVaR premium when uncertainty is fully revealed. The direct expected-cost recourse saving (~$0.0000191/workflow) is the relevant monetary benchmark for comparison with a $0.0005 inspection fee. On the audited cases the difference is ~$0.0000867 (about 82% of score EVPI) and can occur even with no placement switch. Future evaluations must report these objectives separately and state which risk criterion the actual policy is meant to optimize.

## D-007 — Preserve legacy and scalable simulator semantics as separate versions

The legacy three-site implementation and the scalable simulator differ in failure propagation, per-node versus workflow API charges, link availability, and finite-world estimation. Equations and claims must identify which implementation they describe. Do not silently retrofit historical results; add separately versioned corrected experiments when semantics change.

## D-008 — Bound the initial cross-agent research iteration (2026-12-11)

COLLAB-01 was one static AGY review invocation with a 900-second cap; measured duration was 596 seconds. The next simulator correctness iteration is initially capped at four wall-clock hours and two local CPU hours, with exact placements limited to 10,000 mappings per case, no full scale rerun, and at most two implementation/review rounds. The task queue records this budget. Expand only after logging the reason and held-out safeguards.

## D-009 — Isolate solver accounting across policies and label both cost baselines (2026-12-11)

The independent VALIDATION-01 retry identified shared `PlacementSolver` memoization/counters as a source of invalid historical runtime and score-call comparisons. Posterior world generation remains reusable, but solver/evaluation caches must be policy-local. The audit now reports expected-cost savings for both the risk-neutral mapping and risk-score-optimal mapping against state-wise full-information recourse, plus provenance for dirty working trees. Prior corrected-scale timing/count metrics are invalidated; cost/SLO outputs are unchanged by this instrumentation defect. The review is static advice only; the Codex regression and exact-audit smoke validate these repairs at small scale.

## D-010 — Gate compute-information claims on explicit model and evidence scope (2026-12-11)

MODEL-01 starts from checkpoint `e225be6699e886a634fa8157e15bcca20a2f221b` with a 2-hour wall / 30-minute CPU cap, no paid GPU/cloud execution, and a 500-development-workflow ceiling. The OAT reference mixes GPT-4o and Claude API tasks; local Llama 3.1 8B is not presumed quality-equivalent. Self-host comparisons use one fixed model/precision across eligible accelerators, while API trace costs remain a separate historical reference. Public price and hardware specs may anchor a profile; unmeasured throughput, queueing, availability, and private rates remain labeled assumptions. Holdout data cannot tune any parameters. This limits immediate claims but avoids implying unsupported quality parity or hardware calibration.

## D-011 — Treat reserved-GPU/API break-even as cost-only arithmetic (2026-12-11)

The development screen uses 388 traces after excluding the 15 locked held-out `(domain, run_id)` records. At the listed USD 0.706832276/hour `g2-standard-4` L4 price, the cost-only mean/median API bill implies ~58.4/~66.2 workflows per hour to equal one reserved instance-hour. This is deterministic arithmetic, not an experiment on a self-hosted deployment: model versions/quality differ, and throughput, queues, capacity, startup, SLA, fallback, and disk/network charges are absent. No capacity or cost recommendation follows. Compute-side EVPI remains unmeasured until uncertain compute states affect a measured cost or feasibility decision.

## D-012 — Overnight CPU-only research budget and evidence separation (2026-12-11)

Overnight work starts from clean `c47c7b4` at 07:04 UTC and stops by 14:00 UTC (09:00 EST), reserving the final 30 minutes for validation, report, manuscript build, and a local Git checkpoint. Maximum analysis budget is 5h30 local CPU wall time, no paid cloud, no GPU/CUDA attempts, and no held-out workload tuning. Public measurements are imported only with benchmark/model/hardware/workload metadata; Vidur or another simulator is adopted only after checking actual CPU-only dependencies and calibration requirements. Any finite-state workload-level EVPI experiment must label assumed parameters synthetic and use exact oracles on small cases. Do not push the final checkpoint absent a separate explicit request.

## D-013 — Keep public workloads, GPU benchmark points, and simulated serving separate (2026-12-11)

The Azure LLM traces are arrival/token-shape inputs only; MLPerf summary rows are externally reported aggregate throughput under benchmark-specific model, hardware, precision, software, and load settings. Do not combine the two into request-level GPU latency or infer per-request TTFT/TPOT from aggregate tokens/s. Treat Vidur and BLIS as candidate upstream serving simulators with fidelity scoped to their own validated domains; do not build another full serving DES until a pinned external engine has been evaluated. No public trace or simulator result currently establishes FinAgentOps compute-side EVPI.

## D-014 — Use Markov belief prediction for recurring inspection (2026-12-11)

The new exact finite-state DP is a development oracle for noisy current-state observations, Markov state drift, switching costs, and one optional inspection per execution. It optimizes action plus continuation value, not a myopic immediate placement. The static perfect-observation break-even identity (`H * EVPI_1`) is valid only for a fixed latent state, fixed repeated action, no informative execution feedback, no switching/provisioning/discounting, and a single perfect inspection; do not generalize linear amortization to drifting states. Current synthetic sweeps are exploratory and do not upgrade validated claims. Independent AGY review is pending quota reset.

### D-015 — Bounded trace replay with an explicit synthetic deployment mapping (2026-12-11)

The Azure 2023 trace contains arrivals and token lengths but no model or serving hardware. We will only use it as workload input to a pinned CPU simulator under a named synthetic deployment profile. The development check is limited to 500 chronological conversation requests, one fixed seed, and 120 seconds of simulator runtime. No held-out inference-performance claim, calibration, model-quality comparison, or Azure service reconstruction may be inferred from this run. Keep source trace and serving profile provenance separate.

### D-016 — Use MLPerf detail logs as aggregate performance evidence, not request traces (2026-12-11)

The official v5.1 result directories publish small LoadGen detail logs with aggregate query-latency and first-token/token-time percentiles, beyond the summary CSV/JSON. Extract those metrics for one L40S and one H100 result, preserving exact source hashes and run IDs. They do not expose request-level rows or queue decomposition and use different achieved loads/configurations. Treat each as a separate empirical profile; do not pool or use them to calibrate BLIS and then call the same profile held out. CPU budget for this source-only step: two logs under 250 KB total, standard-library parser/tests, no serving simulation or parameter tuning.

### D-017 — Bound the exact recurrent DP with a predeclared horizon scaling run

- **Decision:** Profile one fixed two-state/two-action/noisy-sensor Markov model at horizons 1–20, at most 3 seconds per horizon in an isolated child process. Record timeout, wall time, and peak resident memory; do not tune model parameters based on results.
- **Reason:** The exact belief tree can grow exponentially with horizon. A bounded diagnostic is needed before proposing a scalable approximation.
- **Limit:** This is implementation-level synthetic complexity evidence, not a general complexity proof, GPU workload result, or accuracy/quality claim.
- **Owner/files:** Codex; `scripts/benchmark_finite_horizon_dp.py`, `results/information_dp_development_20261211/scalability_solver_timeout.json`.

### D-018 — Prioritize public production traces but keep workload and infrastructure evidence separate

- **Decision:** Audit the newly released FreeInference agentic trace and Chutes LLM serving trace as candidate recurring workload sources. For an initial parser/schema check, request at most 100 session rows from one FreeInference week and preserve only that bounded preview and derived metadata. Do not download the multi-gigabyte full datasets in this iteration.
- **Reason:** The public traces report session structure, requests, tool calls, timestamps, model/provider labels, token counts, and some observed latency, which is closer to the workload than generated OAT. Chutes includes per-request TTFT; FreeInference includes agent-session structure. A separate FreeInference GPU telemetry dataset exists, but row-level joins to requests have not been established.
- **Limits:** Preview rows are not a random/representative sample; agent-trace TTFT/E2E do not expose GPU utilization, serving queue decomposition, or infrastructure state. Anonymized provider/model labels and dataset-version dependence remain. Do not combine the trace with separate telemetry or use latency as a GPU service profile absent a valid join.
- **Owner/files:** Codex; `src/finagentops/evaluation/public_dataset_trace_audit.py`, tests, `research/PUBLIC_INFERENCE_BENCHMARK_AUDIT.md`, and `results/public_benchmarks_development_20261211/freeinference_preview_summary.json`; raw sample is ignored under `data/raw/`.

### D-019 — Treat raw trace content hash as the actual dataset-slice pin (2026-12-11)

- **Decision:** Record the FreeInference Hub revision observed during acquisition, but identify the exact raw response SHA-256 as the analyzed-data pin. Do not describe the dataset-server query as revision-pinned.
- **Reason:** The official `/rows` API documents dataset, config, split, offset, and length parameters and does not expose `revision`. A revision field in metadata alone does not prove which snapshot served the row response.
- **Consequence:** Summary and docs explicitly distinguish Hub metadata commit from the content hash; reproduction means parsing the retained/refetched byte-identical response, not assuming the API returns the same rows later.

### D-020 — Use Blackwell garbling only as a gross-VOI ordering result (2026-12-11)

- **Decision:** Document and test that a one-period signal that Blackwell-dominates another has weakly greater gross expected-cost VOI when both face the same state/action-cost decision problem.
- **Reason:** The decision maker can garble the more informative signal and emulate any policy based on the coarser signal, so the richer signal's feasible policy set includes the coarser one.
- **Limit:** Sensor fees can reverse net-value ordering; this says nothing by itself about recurrent switching, dynamic constraints, or FinAgentOps novelty. The test is illustrative; generality follows from the stated policy-inclusion proof.

### D-021 — Treat CICS as the primary theoretical comparator (2026-12-11)

- **Decision:** Update the related-work and novelty boundary to include Chawla et al., *Combinatorial Selection with Costly Information* (SODA 2026, DOI 10.1137/1.9781611978971.26) as the closest general costly-information/combinatorial-selection framework identified to date.
- **Reason:** CICS directly models information-acquisition protocols as MDPs and proves approximation composition results under matroid feasibility. This substantially overlaps the broad FinAgentOps objective.
- **Candidate distinction, unproven:** FinAgentOps inspections reveal shared latent infrastructure components that affect multiple placement alternatives, and feasibility includes DAG, deadline/chance and risk structure. Establishing that this yields a nontrivial new formulation or guarantee remains future work; the current heuristic has no approximation bound.
- **Consequence:** No novelty claim is cleared by the repository's literature count or by agent agreement; direct mathematical comparison and a result beyond the current DP/greedy composition remain required.

### D-022 — Bound a recurrent myopic-versus-exact policy comparison (2026-12-11)

- **Question:** Does current-epoch gross VOI stopping miss value from persistent-state information over a recurrent horizon, and how large is the gap in the existing exact two-state prototype?
- **Preregistered model/budget:** Keep the already-declared two-state, two-action costs `((0,10),(6,0))`, unit switching cost, symmetric Markov persistence `{0.5,0.8,0.95,0.99}`, one binary signal accuracy `0.8`, fees `{0,0.5,2}`, and horizons `{1,3,5,7}` for 48 cells. CPU only; no Monte Carlo, held-out workload, or parameter tuning. Run exact belief DP and evaluate deterministic myopic inspection policy under the same latent Markov model. Stop at 60 CPU seconds.
- **Comparison rule:** Myopic policy inspects at an epoch iff the best immediate gross VOI exceeds its fee, then chooses the current posterior-minimum action; it ignores continuation value when selecting sensors/actions, but is evaluated over the full horizon with exact belief recursion. Exact DP is an oracle only for this synthetic model. A gap is descriptive of policy classes, not an empirical cloud effect or a general approximation bound.
- **Stop/interpretation:** If no reproducible gap appears, do not tune costs; record and move on. If a gap appears, show its construction and limitations and validate with unit tests; do not call it novel before comparison with the cited sequential/costly-information literature.

### D-023 — Do not assume singleton information value is submodular (2026-12-11)

- **Decision:** Keep exact joint-signal checks in the method-development plan; do not use singleton net-VOI as a universally safe screening rule for combinations of compute/network observations.
- **Evidence:** A finite four-state example with two independent uniform bits and four state-guess actions has gross VOI 0.25 for either one-bit perfect observation and 0.75 for the pair. The second signal's marginal value rises from 0.25 to 0.50 after the first. With fee 0.30 each, either signal alone has -0.05 net value, while the pair has +0.15. The derivation is in `research/FINITE_HORIZON_INFORMATION_MODEL.md`, with an executable exact test.
- **Scope:** This is a mathematical counterexample, not a novelty claim or an empirical assertion about infrastructure states. The current recurrent DP supports only one sensor per epoch and does not implement batch bundle acquisition.
- **Next check:** When multiple real observation types are integrated, measure interaction on exact small infrastructure/state instances before selecting greedy screening or a multi-sensor algorithm.

### D-024 — Use Markov mixing to bound stale one-shot information (2026-12-11)

- **Decision:** Add a conservative, model-conditional stale-information VOI upper bound to the exact-model toolkit.
- **Result:** For one noisy observation at time zero, a fixed finite risk-neutral cost table used at a later decision, no intervening actions/signals/feedback, and row-stochastic transition matrix `P`, lag-t gross VOI is bounded by `R B δ(P)^t`, where `R` is maximum within-action state-cost span, `B=E_Y[TV(b^Y,b)]`, and `δ(P)=max_{i,j}TV(P_i,P_j)`. The implementation computes these bounds; proof and symmetric-chain test are in the finite-horizon model note.
- **Reason:** This gives a direct fee break-even upper bound and models expiration without assuming an observation is valid indefinitely. It also becomes vacuous for a static state (`δ=1`), consistent with linear amortization.
- **Limits:** Does not apply as written with switching, intermediate observations/actions, feedback, nonstationary costs, CVaR, or chance constraints. The contraction inequality is standard; no novelty or infrastructure-calibration claim is made.

### D-025 — Prioritize Frontier for the next CPU replay simulator audit (2026-12-11)

- **Decision:** Do not replace the completed BLIS smoke/replay yet. Prioritize an audit of Frontier's released CPU execution and profile catalog for a future held-out comparison.
- **Reason:** Its primary paper and repository document stateful agent requests, co-located/disaggregated inference, CPU replay on precompiled profiles, and GPU-dependent creation of new profiles. The current repository README lists H800 and RTX PRO 6000 full-feature profiles; the 24-row MLPerf registry includes an 8x RTX PRO 6000 Blackwell/Llama 3.1 8B result, but the result uses FP4/TensorRT and has no parsed query-level details here. This is a potential device-family comparison only; matched model/precision/software/workload evidence must be found first.
- **Evidence boundary:** Frontier's reported H800 accuracy is author-reported and not independently checked. Frontier is a serving simulator, not a costly-information or workflow placement method. No code or result from it was run this iteration.
- **Exit criterion:** Pin source and profile hashes; first audit Frontier profile metadata against the MLPerf RTX PRO 6000 row, and proceed only if hardware/model/precision/software/workload semantics can be aligned. Compare on an untouched external measurement and publish discrepancies before using outputs in FinAgentOps economics.

### D-027 — Gate inspection on expected expenditure reduction (2026-12-11)

- **Decision:** For the scalable simulator's economic inspection gate, define gross monetary VOI as current expected operating expenditure minus the signal-probability-weighted posterior expected operating expenditure. Keep the reduction in nested conditional mean/CVaR score as a separate risk-score diagnostic.
- **Reason:** Conditional CVaR is convex in the loss distribution. Conditioning can reduce expected posterior CVaR for a fixed placement, even when expected monetary expenditure and placement are unchanged. A fee-funded score reduction is not necessarily cost saving and the current posterior-nested score is not an ex-ante coherent policy risk measure.
- **Compatibility:** Preserve all historical outputs. Existing `gross_voi_score_usd`/terminal-score metrics remain score diagnostics. Corrected adaptive-policy development runs need a new result directory and must report score VOI, expected-cost VOI, switches, inspection expenditure, and realized cost separately.
- **Limit:** This gate makes the inspection expenditure test monetary but does not resolve the simulator's risk preference, conditional chance-feasibility, solver approximation, or policy-level risk consistency. A future risk-aware acquisition policy needs an explicit ex-ante risk functional including the signal and fee.

### D-028 — Treat failure-penalty levels as sensitivity scenarios, not calibrated estimates (2026-12-11)

- **Question:** Do exact placement and information conclusions on the audited OAT cohort depend on the fixed `$0.05` per-workflow failure/SLO penalty?
- **Protocol:** Add an explicit exact-solver penalty parameter with historical default `$0.05`. Re-evaluate the same 15 selected workflows and three topologies under `$0.00`, `$0.05`, `$0.50`, and `$5.00`, preserving all other priors, costs, chance limits, observation rules, and seeds. Use exact worlds and all mappings. These values are an illustrative sensitivity grid, not external valuations; no level is selected as correct and no algorithm tuning or policy change is permitted.
- **Metrics:** Placement mapping, expected operating cost, violation probability, score/cost VOI, switch probability, and whether a failing placement is cheaper than a safe one. Keep bootstrap resampling paired by workflow; note that intervals capture only workflow-cluster variation, not uncertainty about the penalty valuation.
- **Interpretation:** The sensitivity diagnoses dependence on an unsupported model input. It cannot validate a failure penalty or be presented as calibrated economic evidence.

### D-026 — Treat LLMSched and Herschel as close novelty comparators (2026-12-11)

- **Decision:** Include LLMSched and Herschel in the nearest-work review before asserting novelty for information acquisition in AI workflow/inference orchestration.
- **Evidence:** LLMSched (arXiv:2504.03444) ranks compound-workflow stages partly by modeled uncertainty reduction and schedules to reduce job completion time. Herschel (arXiv:2609.40247) selectively performs costly-overhead production profiling and uses evidence for serving-stack optimization.
- **Distinction to test, not assume:** LLMSched's information arrives via workflow execution; Herschel targets diagnosis and engine/kernel optimization. FinAgentOps intends to purchase measurements before choosing hybrid placement using expected economic cost. These distinctions do not clear novelty: timing, shared latent state, decision recourse, measurement price, and objective need direct source-level comparison.
- **Consequence:** No novelty claim; require systematic closest-work comparison or reformulate if an equivalent decision problem is already covered.

### D-027 — Treat two-state alpha vectors as an exact small-model comparator, not a contribution claim (2026-12-11)

- **Decision:** Add a two-state finite-horizon alpha-vector solver as an alternative exact oracle for the abstract recurring-inspection model; do not replace the general belief-tree solver or claim new POMDP theory.
- **Evidence:** The sorted-slope lower-envelope implementation matches the belief-tree solver through horizon 10 on the fixed synthetic benchmark and 25 seeded cases through horizon 4. It completed horizons 11–12 within 10 seconds where the belief-tree implementation was censored; both were censored at 13–14. The initial cubic hull/pruning attempt failed by horizon 5 and is preserved.
- **Reason:** The vector form reuses finite-horizon POMDP structure and can reduce repeated reachable-belief computation at moderate horizons for this two-state instance. It loses at horizons 1–7, uses about 113 MiB at horizon 12, and does not make 50–1,000 epochs tractable.
- **Limits:** One arbitrary synthetic case, no workload/inference integration, no multi-state pruning, and no performance confidence intervals. Exact POMDP alpha-vector methods are established literature. Full derivation and per-horizon artifacts are in research/ALPHA_VECTOR_EXPERIMENT.md.

### D-032 — Integrate observed workflow ledgers with explicit inference profiles before VOI evaluation (2026-12-11)

- **Research question:** Can state/action costs, deadline violations, and inspection values be generated from workflow DAGs and endpoint/resource rules, rather than passed as manually chosen matrices?
- **Decision:** Implement a small, provenance-preserving bridge from trace-derived DAGs and token/API ledgers through enumerated endpoint placements and resource/uncertainty scenarios into the existing exact information solvers. First compare generated arrays against direct workflow/endpoint enumeration on small cases.
- **Evidence boundary:** MLPerf v5.1 L40S/H100 records expose only aggregate, single-run serving metrics under different target rates and contexts; they are not per-request service distributions and must not be pooled. The Azure trace has no model/GPU labels. The OAT trace has model-specific observed API charges but those models are not capability-equivalent to the self-hosted Llama 3.1 8B profile. Any cross-mode analysis is therefore a separately labeled scenario, not a quality-controlled deployment comparison.
- **Economic ledger:** Keep observed API request charges, GPU-second or reserved-instance rent, transfer expense, provisioned-resource fixed cost, information cost, fallback expense, and SLO/failure penalty as separate terms. An API request and self-host execution are mutually exclusive unless an explicit fallback event sends a second request. Convert fixed rent to per-workflow cost only under an explicitly declared arrival horizon/rate.
- **Uncertainty boundary:** Until joined telemetry exists, queue/performance state likelihoods, persistence and inspection accuracy are scenario inputs. Do not use the same benchmark record both to calibrate and validate; do not tune assumptions to make VOI positive. If state changes do not alter the argmin or feasibility, record the resulting zero EVPI and stop algorithm work on that profile.
- **Budget/ownership:** `INTEG-01` is capped at 2h wall / 45m CPU, <=12 development-only workflows, <=5 nodes, two endpoint choices per node (<=32 mappings/workflow), <=4 states, and <=10,000 total route/state evaluations; held-out workflow records remain excluded. Codex owns the generator/config/tests and unique result directories; AGY is asked for one read-only 15-minute review with no quota retry. Full handoff: `research/collaboration/handoffs/INTEG-01_workload_economics_integration.md`.
- **Observed result and disposition:** The prototype generated 864 base route/state outcomes and a preregistered 9-cell congestion probability × throughput sensitivity (7,776 additional route/state outcomes). It verifies a code path from trace DAG/token/API ledger through exact cost/violation matrices into expected-cost, deterministic/randomized shared-chance, and horizon-one DP oracles. Risk-neutral noisy VOI averaged $0.0000102 per selected workflow versus the uncalibrated $0.0005 fee; the fixed-grid sensitivity was positive net in 3/9 cells and zero at throughput multiplier 0.60. Corrected randomized shared-chance gross value averaged $0.0012706 only under the synthetic state/observation and violation matrices. These values are proxy calculations, not empirical cloud economics. API/local quality is not equivalent; no calibrated compute EVPI claim follows. A finite-horizon example declined inspection when the generated noisy signal had zero VOI, and a regression fixture verifies positive noisy VOI routes into the exact horizon-one solver. Full specifications, output limits, and no-go criteria are in `research/INTEGRATED_ECONOMICS_MODEL.md`.
- **Research conclusion:** This closes the matrix-integration software gap, not the underlying empirical research gap. Freeze this iteration's results at the noon cutoff; do not add unregistered state/cost scenarios or run held-out workloads. Follow-up work requires matched quality and performance measurements plus a calibrated observation model.

### D-033 — Correct single-GPU DAG contention before using SLO-constrained VOI outputs (2026-12-11)

- **Finding:** The first workload matrix allowed co-located parallel tasks to execute simultaneously at isolated single-request L4 rates, despite the profile representing one GPU. Its cost-only outputs used per-request GPU-second charges and remain a declared proxy; its deadline/SLO matrices and all downstream chance-constrained results are superseded because local concurrency was physically inconsistent.
- **Decision:** Before the noon research freeze, amend the evaluator to serialize local requests on one FCFS GPU server while retaining parallel API requests, compute deadlines from the trace-service DAG critical path (the model omits trace inter-step network/orchestration gaps), prune GPU-ineligible node routes, expose API/GPU cost components, and distinguish risk-neutral from chance-constrained switching. Use the identical OAT sample, configuration, state prior and observation matrix for one corrected base replay. The 3x3 sensitivity remains cost-only; under its zero-background-arrival assumptions, serialization changes makespans but not summed GPU-seconds, so do not rerun it or use it as an SLO sensitivity.
- **Budget amendment:** The initial 10,000 route/state cap covered 8,640 preregistered base-plus-grid outcomes, debugging runs and exact checks. AGY's read-only review identified a correctness issue requiring one base recomputation (at most 864 additional outcomes). Set a hard cumulative cap of 11,500 route/state outcomes for this correction only; no parameter/grid/held-out expansion. Keep the 2h wall / 45 CPU-minute limits and stop at noon. This amendment precedes the corrected replay.
- **Review disposition:** Accept AGY concerns C1-C6 selectively: address provenance, single-GPU contention, risk-free certificate, switch labeling, compatibility pruning, and missing regression cases. Retain instant API fallback for unavailable GPU as an explicit idealized assumption (thus unavailable-state inspection can have zero value); do not invent an uncalibrated failure-detection penalty. Retain GPU-second cost as a proxy only and separate its ledger column. Queue M/G/1 represents external background load only; internal DAG GPU service is serialized. Add no new model or algorithm beyond this correction.

### D-036 — Align manuscript claims and symbols with the frozen decision classes (2026-12-11)

- **Scope:** Manuscript and documentation only; scientific code, experiment parameters, and evidence remain frozen at `928737f`.
- **Decision:** Report the legacy posterior risk-score heuristic/DP, corrected scalable expected-operating-cost inspection gate with risk-based placement, and exact shared ex-ante chance-constrained cost-policy oracles as distinct decision rules. Use separate notation for unconstrained expected-cost benchmarks and chance-constrained policy values.
- **Verified evidence:** The 45 certified default-penalty instances have EVPI range `$0.00001560–$0.00002276`, each below the `$0.0005` modeled fee. In the fixed 12-matrix synthetic integration, risk-neutral noisy-signal gross/net VOI are `$0.00001022/−$0.00048978` (0/12 positive net); deterministic shared-chance are `$0.00384688/$0.00334688` (11/12); randomized shared-chance are `$0.00127064/$0.00077064` (11/12). Each VOI compares against its own no-information policy class. These are exact finite-table outputs under uncalibrated scenario inputs, not cloud savings.
- **Interpretation:** Infrastructure uncertainty alone does not imply valuable measurement; risk-score reduction is not monetary savings; a shared service constraint and the admitted contingent-policy class can materially change information value. Keep each claim bounded to its source artifact and avoid causal or population inference.
- **Review:** Do not invoke Antigravity if its CLI session-state directory fails the writable-permission precheck. Record the review as blocked rather than attempting permission workarounds or repeating a known failure.

### D-037 — Maintain one primary publication manuscript and archive the course artifact (2026-12-11)

- **Decision:** `manuscripts/extended/extended-paper.tex` is the sole actively developed paper. Move the course source/PDF/build artifacts under `manuscripts/archive/course-submission-2026/` to preserve them as historical materials; integrate only useful, verified content into the primary paper. No ten-page limit applies to the primary manuscript.
- **Research objective:** The ultimate contribution is a novel mathematical optimization algorithm with meaningful, reproducible gains against strong practical baselines. The current paper reports validated diagnostics and synthetic exact-oracle evidence as motivation; it must not present the planned algorithm or future gains as accomplished.
- **Freeze:** Research code and experimental evidence remain frozen at `928737f`; manuscript/documentation/archival changes only. No further experiments until explicit authorization.
- **Roadmap:** Prioritize a shared-state, risk-budgeted, non-myopic placement/inspection formulation and decision-aware screening as a candidate direction, contingent on a careful novelty comparison with CICS, M-PoI, and constrained POMDP work. See `research/ALGORITHMIC_RESEARCH_ROADMAP.md`.
