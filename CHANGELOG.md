# Changelog

## 2026-12-13 — Internal adversarial review

Corrected mixed decimal and rational comparisons before FG reductions. Enforced exact binary kernel checks before deletion. Added a separate integer frontier, exact lottery replay, stronger baseline challenge and Appendix J. Preserved all prior outputs.

## 2026-12-13 — Inspection bounds from common output mass

Added optional gate and overlap pricing modes, a rational all-budget relaxation, counterexamples, exposed-case replay and a vector comparison. The default FG solver and historical artifacts are retained.

## 2026-12-12 — Feasibility-guided CBRIA

Added the FG-CBRIA solver, exact binary conflict depth audit, paired benchmarks and a six-task opt-in for small schedule enumeration. Preserved the default four-task limit, the failed stress prefix and historical controls. Rebuilt the paper and two vector figures.

## 2026-12-12 — Adaptive CBRIA

Added optional adaptive and root-only branch tests, an independent minimum-risk recursion and a depth-three control. The single PDF now separates references and supplementary materials. The previous static solver remains the default.

## 2026-12-12 — Certified screening

Added CBRIA, exact-reference comparisons, locked synthetic replay, timing ablations and a reproducible vector figure. Replaced the active manuscript with a focused paper on screening. The earlier 22-page version remains at a56c3d4.

## 2026-12-12 — Exact synthetic priced-provisioning extension

- Added an opt-in endogenous per-site slot decision to the finite joint-resource model, with per-episode rent separated from site activation, service, transfer, and deadline penalty costs. The default-off mode exactly reproduces all non-runtime outputs in the prior 384-cell JOINT-OPP run.
- Registered and completed a 1,152-cell rent sensitivity. Exact adaptive inspection beats best single sensing in 68/84/106 of 384 paired cells at three synthetic rent levels, while the larger no-information cost change comes from buying extra capacity under the synthetic deadline model.
- Added a statewise cost ledger, exact policy-tree regression, source-config-provenance outputs, summary audit, and vector figure. Results are deterministic synthetic scenarios, not calibrated provider economics or a new algorithm.
- Updated the primary manuscript and research evidence for the risk-neutral provisioning stage; the later shared-chance update below supersedes this milestone status.
- Validation at the provisioning milestone: 141 tests passed, source compilation and diff checks passed, and the 21-page extended manuscript compiled and was visually inspected. Antigravity review remains unavailable due its recorded quota blocker.

## 2026-12-12 — Shared-chance priced-provisioning analysis

- Completed the preregistered 384-cell deterministic/randomized shared-chance evaluation for the priced one/two-slot action set at the registered middle rent. Preserved failed and superseded run directories; `provisioning_chance_dev_v3` is the authoritative output with gross VOI separated from fees.
- Fixed a duplicate action-label defect caused by variable shadowing; numerical cost/risk arrays were not affected. Added regression checks for unique labels. Fixed runner handling for infeasible randomized single-sensor policies.
- Added paired gross/fee/net results and an explicit discussion/table to the primary manuscript. Exact all-sensor policies have positive net value versus no inspection in 128/288 deterministic and 130/288 randomized feasible cells; the incremental mean gain over best single is 0.01147 and 0.00625 units on 296 comparable cells. Values are normalized synthetic scenario costs, not empirical cloud savings.
- Updated the research plan, queue, decisions, roadmap, evidence matrix, README, and verification report. No scalable novel algorithm or practical superiority is established.
- Final full-suite and manuscript validation status is recorded in the verification report after closeout. No remote push was made.

## 2026-12-12 — Exact sensor-subset decomposition

- Registered and evaluated all eight sensor subsets on the same 384 synthetic shared-chance provisioning scenarios, preserving both deterministic and root-randomized policy classes (6,144 rows total).
- Exact subset results attribute most randomized-policy improvement to the two compute sensors. The network sensor adds a small deterministic gain in 13/296 feasible cases and no randomized gain beyond numerical tolerance. These are descriptive model-specific results, not a screening guarantee.
- Added replay and audit scripts, preserved CSV/JSONL/metadata/summary, and updated the manuscript and research records. No independent workload generalization or practical algorithm superiority is established.

## 2026-12-12 — Reproducible sensor-value uncertainty analysis

- Recomputed descriptive intervals from existing corrected H=1 row-level artifacts with a registered 50,000-replicate stratified workflow bootstrap (seed `20261212`); no workload experiment or input changed.
- The randomized compute net-VOI interval excludes zero on development and includes zero on internal held-aside. The earlier undocumented intervals are superseded; results remain conditional on synthetic generated workflows and are not measured cloud savings.
- Added a reproducible analysis script/config/output and seeded/strata-size regression tests. Added explicit RBRP algorithm steps to the manuscript and clarified the finite risk-price-cap status.

## 2026-12-12 — Fee-corrected sensor-value decomposition

- Added an exploratory H=1 forced-sensor evaluation on development and internal held-aside RBRP workflow cohorts. Direct observation-to-action enumeration cross-checks the exact one-sensor shared-risk solver; the manuscript reports gross/net value by risk-neutral, deterministic shared-chance, and randomized shared-chance policy class.
- Corrected a fee-accounting defect in the diagnostic and added a regression for one-time inspection-fee accounting. Prior forced-sensor outputs are preserved but invalidated; corrected randomized compute net value is positive in 8/12 development and 7/12 held-aside workflows. Availability does not clear its fee in either cohort.
- Marked the held-aside cohort as internal to the same synthetic OAT corpus, not external confirmation. No calibrated savings or novel algorithm claim is made.

## 2026-12-12 — Recurrent policy audit and longer-horizon research

- Corrected the recurrent Pareto frontier to branch future decisions on observed SLO failures as well as sensor outcomes; added exact small-instance enumeration regressions and reclassified historical no-feedback frontier outputs.
- Added a bounded workflow-matrix frontier cross-check. It matched one reduced case and timed out on three; the run is explicitly partial, with unresolved/unstarted cases preserved.
- Preregistered and ran an H=4/5 recurrence extension. Two H=4 workflows tied compute-only sensing, the third timed out, and H=5 was not run. Added workflow-level partial checkpoints to the runner.
- Updated the primary manuscript, research records, and evidence limits. No novel or economically superior RBRP algorithm is claimed; exact-frontier workflow scalability remains unresolved.

## 2026-12-12 — Recurrent frontier correctness and horizon sensitivity

- Corrected the recurrent Pareto-frontier solver to branch continuation policies on the observed SLO event, matching the full-feedback policy class of the risk-price solver.
- Updated policy-tree evaluation and added a seeded exhaustive-enumeration regression, a 12-case tiny-model cross-check, and a reproducible verification artifact.
- Reclassified archived recurrent frontier outputs as restricted no-SLO-feedback policies; the primary manuscript's E4–E6 findings use the separate risk-price solver and remain unaffected.
- Completed a preregistered nine-cell development sensitivity over recurrence horizon and state persistence. The best-single compute sensor gains synthetic USD-proxy value over no inspection as horizon grows; joint sensing shows no resolved incremental gain over the best single sensor under these assumptions.
- Added the E6 manuscript section and vector figure, with workflow-cluster intervals and uncalibrated-model caveats.
- No GPU, paid cloud resource, or external service was used. No algorithmic novelty or real-cloud savings are claimed.

## 2026-12-11 — Shared-chance EVPI certificate and LP numerical audit

- Corrected the finite-model all-information certificate: feasibility of pointwise statewise minimum-cost recourse, together with an ex-ante feasible no-information policy, suffices to bound every information/randomization policy over the same cost table. It passes 45 cases at each of four penalty levels.
- Added paired common-draw cluster-bootstrap sensitivity outputs and exact shared-budget link/all-link signal optimization. For this finite network cohort, all 105 physical-link candidates and 45 all-link cases have zero expected-cost gross VOI and zero placement switches.
- Added randomized shared-chance policy optimization and strengthened numerical validation after Antigravity's partial static review identified near-collinear hull and fractional-budget residual risks. The review timed out; findings were checked with regression tests, not represented as independent experimental validation.
- Added an independent LP vertex/edge stress harness; 20,000 seeded three-signal/four-action cases passed. Added a log-scale EVPI and inspection-fee figure with cluster-bootstrap intervals to the extended paper.
- Added a finite-state proposition and inspection-fee no-go corollary to the extended theory section, with assumptions and proof; no novelty claim is made for this elementary bound.
- Preserved historical outputs; latest provenance-complete artifacts are `results/chance_certificate_v4_20261211/` and `results/shared_chance_voi_exact_v3_20261211/`.
- Final validation: 80 tests pass, Python source compilation and diff checks pass, the extended paper compiles to 21 pages, and the preserved course paper compiles to 10 pages. Added a reproducible fee-sensitivity plot to the extended paper. A local Git checkpoint remains subject to the final permissions check; no push is authorized.

## 2026-12-11 — Ex-ante chance-constrained benchmark and penalty sensitivity

- Added a finite deterministic signal-policy oracle with one shared ex-ante chance constraint and tests for policy-set inclusion and a branchwise negative-EVPI counterexample.
- Corrected interpretation of the prior risk-score deltas: posterior conditional-CVaR reductions are score changes under branchwise feasibility, not policy-level risk EVPI.
- Certified the historical `$0.05` full-state expected-cost recourse as exact risk-neutral EVPI for the finite audited cohort using exhaustive per-world/per-placement safe-versus-failing checks and aggregate feasibility. Its mean is `$0.00001909/workflow`, with a 95% workflow-cluster interval below the `$0.0005` single-inspection fee.
- Added a four-level ($0, $0.05, $0.50, $5) source-hashed failure-penalty sensitivity. The certificate fails at zero; non-default levels remain explicitly synthetic and uncalibrated.
- Updated the extended paper, research log, evidence matrix, verification report and README. The course paper and historical results remain preserved.
- Validation: 71 tests pass; compileall and diff checks pass. Final manuscript compilation and Antigravity review disposition remain pending.

## 2026-12-11 — Independent review corrections and VOI accounting

- Completed one authenticated Antigravity read-only review of the current dirty tree after a quota-blocked first attempt; saved response and Codex disposition separately. The review did not execute tests or builds.
- Corrected scalable adaptive inspection economics: expected-cost VOI is the monetary gate, while conditional mean/CVaR score reduction remains a separate diagnostic. Added cost-VOI candidate columns without overwriting historical results.
- Repaired site-down transit routing, partial fork-join transfer billing, and legacy API fallback when no task executes; removed unused conditional link availability constant and documented categorical operational/down states.
- Corrected finite-horizon perfect-information handling of prior placement, relative comparison tolerance at small USD scales, diagonal switching-fee validation, DP operation upper bound and Bellman posterior notation.
- Corrected top-level FreeInference day/harness counts and regenerated the derived JSON from the local raw input. The old 119 recursive-session count was mislabeled as a top-level count; root count is 100.
- Added regression coverage and reran an exact three-site, 15-workflow post-review audit with source hashes. It reproduces zero single-link score/cost VOI and switches in this cohort, zero network EVPI, and the previous finite-model perfect-information benchmarks. This does not resolve failure-cost calibration, failed-workflow latency, rare-event accuracy, or compute EVPI.
- Extended paper now compiles to 19 pages; the preserved course paper remains 10 pages. Final local test suite reports 67 passing tests; compileall and diff checks pass. A local checkpoint remains pending.

## 2026-12-11 — Exact recurring-inspection solver comparison

- Added a CPU-only, two-state alpha-vector finite-horizon solver with sorted-slope lower-envelope pruning and partial cross-sum pruning.
- Added randomized lower-envelope preservation tests, fixed and seeded solver comparisons, and a process-isolated runtime/memory benchmark with raw per-horizon records and source hashes.
- Preserved the initial cubic-pruner timeout output as an unsuccessful attempt; the optimized comparator is faster only at horizons 8–12 on one synthetic model and does not validate workload economics or scale to long horizons.
- Added standard POMDP references and explicitly made no novelty claim for alpha-vector methods.

## 2026-12-11 — CPU-only production-trace and information-theory audit

- Added a hash-identified, privacy-preserving recursive parser and focused regression tests for a bounded FreeInference production agent-trace preview. Derived outputs report nested sessions, tool calls, provider-reported latency, token counts, interval overlap and malformed fields while omitting IDs and model/provider label values; the raw preview remains ignored and exact-input reproduction requires that local artifact.
- Audited Chutes year-long request traces and separate FreeInference GPU telemetry as future data sources. Kept workload and infrastructure telemetry separate because no request-level join was verified; no large dataset was downloaded.
- Inspected the Chutes dataset card's schema, license, timestamp normalization, metadata coverage and file-size description. Marked it as a strong replay candidate but not a performance calibration source because hardware identity and queue/service decomposition are absent.
- Updated public benchmark and inference parameter audits, literature matrix, claim-evidence matrix, research plan/log, README and extended-paper related work with source-qualified findings. The course manuscript and historical results were preserved.
- Added a Blackwell garbling monotonicity argument for one-period gross VOI and a regression example. The result compares gross information quality, not net value after sensor prices, and is standard decision theory rather than a novelty claim.
- Identified Chawla et al.'s SODA 2026 CICS framework and Xie et al.'s NeurIPS 2024 Pandora-Gittins BO method as close theoretical competitors; updated the literature/evidence matrices and extended paper to distinguish shared-state infrastructure information and DAG/chance/risk constraints without claiming novelty or approximation guarantees.
- Added IPCO 2019 Markovian Price of Information as a further close recurring-state/combinatorial-recourse competitor; updated the novelty boundary and extended related work accordingly.
- Corrected the research task queue rows for the completed bounded trace audit and DP scaling profile.
- Added exact policy evaluators for a myopic current-epoch VOI inspection rule and its sensor-myopic/action-lookahead ablation. In the preregistered 48-cell synthetic grid, the action-lookahead gap is zero throughout; exact recurrent inspection wins strictly in 25 cases (max 8.4311 arbitrary units). This model-specific result is not cloud evidence or a general guarantee.
- Added two exact counterexamples: continuation-aware action choice can lower synthetic five-period cost from 18.5331 to 14.6645 in a seeded-discovery case; and two independent one-bit information sources have gross VOI 0.25 each but 0.75 jointly, violating submodularity and making singleton net-VOI screening miss a profitable bundle at fee 0.30 each. Neither result is cloud evidence or a novelty claim.
- Retained the fixed-seed exploratory parameter search for the action-lookahead counterexample in `scripts/search_myopic_action_counterexample.py`; its search-selected nature is labeled and the specific case is also fixed in regression tests.
- Added 50-case seeded DP bound stress checks; an exploratory run of 100 varied finite models satisfied free-perfect/no-information value bounds.
- Derived a Dobrushin-contraction upper bound `R B δ(P)^t` on the gross value of one stale signal under a fixed-cost, no-intervening-feedback model; added a helper, tight two-state example, and 30 seeded direct-enumeration checks. This standard contraction result is a restricted diagnostic, not a claim for the full risk-aware simulator.
- Validation at 09:51 UTC: full `PYTHONPATH=src python3 -m pytest -q` passed 53 tests; `python3 -m compileall -q src scripts tests` and `git diff --check` passed. The extended paper compiled twice at 18 pages after all current additions, with no undefined citations after the second pass. Final full validation and the unchanged course-paper rebuild remain scheduled for the closing window.
- Added a literature and simulator audit for Frontier (arXiv:2605.21312 and its official repository): a Vidur-based DES with stateful workloads, disaggregated modes, and CPU execution on precompiled profiles. Author-reported 16-H800 validation is explicitly unverified here. Updated the simulator follow-up priority, targeted literature count (36), README, and extended related work; no Frontier results are claimed.
- Expanded the closest-work review with LLMSched (arXiv:2504.03444) on uncertainty-reducing compound-workflow scheduling and Herschel (arXiv:2609.40247) on overhead-aware on-demand LLM profiling. Added source-verified preprint references, a focused related-work paragraph, and explicit novelty qualifications. The targeted paper pool is now 38; no claims that these systems solve FinAgentOps' exact objective are made.
- Added exact two-state alpha-vector DP, a sorted-slope lower-envelope pruner, five regression/property tests, and a paired finite-horizon runtime profile against the belief-tree implementation. The optimized method wins only at horizons 8–12 on the fixed synthetic instance; both hit the cap at 13–14. Added Smallwood–Sondik and Cassandra–Littman–Zhang references, and state explicitly that this is standard POMDP machinery rather than a novelty claim. Targeted literature pool: 40 academic works/preprints plus nine other source records.
- Current validation after the alpha-vector tests: 58 tests pass; compileall and diff hygiene passed; extended manuscript is 18 pages and course paper is 10 pages. Final post-review validation remains pending.

## 2026-12-11 — CPU-only public benchmark registry and recurrent information DP

- Added a provenance-preserving registry builder for Azure LLM request traces, MLPerf Inference v5.1 summary records, and two official LoadGen detail logs with aggregate E2E/TTFT/per-output-token percentiles. Downloaded raw data remains ignored; derived output includes source hashes, filters, conditions, coverage and limitations.
- Audited public serving simulators Vidur, BLIS, LLMServingSim, LLMServingSim2.0, and LLM-Emu. Built pinned BLIS v0.24.2, added a stdlib Azure-to-TraceV4 adapter, and replayed a 500-request public workload sample on CPU; preserved full result and provenance while explicitly making no Azure model reconstruction, GPU measurement, or calibration claim. The other four were not installed/run; no second serving DES was implemented.
- Implemented an exact small finite-state Markov belief DP for noisy current-state inspections, continuation-aware actions, switching costs, and repeated executions. Added hand-calculated, belief-tree, and direct latent-trajectory/deterministic-policy enumeration checks, a one-period EVPI zero-value condition, and a 48-cell synthetic development sweep.
- Generalized the static-state break-even identity to one noisy signal: `H * VOI_1(Y)` for a fixed action/state and no feedback, with `H * EVPI_1` as the perfect-signal case. Added a bounded exact-DP horizon profile; H=10–20 timed out at 3 seconds in one synthetic setting. Added new simulator and knowledge-gradient literature records, evidence limitations, README instructions, and extended-manuscript discussion. Synthetic positive VOI results are clearly separated from the still-unmeasured workload-level compute EVPI.
- Preserved 2023 raw downloads under ignored paths, avoided downloading the ~1.8 GB 2024 trace files, and left held-out OAT workloads untouched.

## 2026-12-11 — Self-hosted inference economics prototype

- Added a separate model/billing/latency utility layer, exact noisy-signal expected-cost VOI/EVPI calculation, M/D/1 queue baseline, and finite information-validity amortization utility.
- Added a development-only 388-workflow cost screen that excludes the 15 locked held-out `(domain, run_id)` pairs, alongside a reproducible SVG price-amortization chart. The ~58.4/66.2 workflows/hour break-even values are explicitly cost-only; model quality and GPU capacity are not established.
- Added a date-stamped source/assumption register for NVIDIA model memory guidance, Google Cloud L4 pricing, and serving-benchmark definitions. The model revision is unpinned and throughput/queue/availability remain uncalibrated; no realistic compute EVPI is claimed.
- Requested independent AGY mathematical/protocol review; the authenticated CLI was blocked by its account quota before processing tokens. The blocker is preserved, and Codex’s derivation checks/tests are not represented as independent validation.

## 2026-12-11 — Independent correctness review and solver-accounting repair

- Captured a second Antigravity review of the current dirty simulator/EVPI working tree; explicitly retained the first empty-body CLI response as a failed attempt, not an approval.
- Removed solver/evaluation-cache sharing across policies while keeping posterior-world reuse, added an integration regression, and invalidated historical cross-policy runtime and solver-call comparisons.
- Added separate risk-neutral and risk-score-optimal expected-cost savings fields in the exact audit, dirty-tree metadata, and robust handling of non-finite bootstrap clusters.
- Marked the earlier metadata-free exact audit as superseded and recorded a small exact smoke run in `results/checkpoint_validation_20261211/`.
- Logged unresolved physical-model and statistical concerns as follow-up work. No self-hosted inference claims or new economic results are included in this checkpoint.

## 2026-12-11 — Multi-agent research workflow

- Added shared `AGENTS.md`, prioritized ownership/dependency queue, durable research decisions, handoff/review/proposal directories, and a provenance-recording Antigravity review wrapper.
- Checked Google Antigravity CLI 1.5.28 and its official headless interface. The initial COLLAB-01 read-only review completed under plan mode and sandbox; report and Codex disposition are archived in `research/collaboration/reviews/`.
- Independent review and source/data cross-check identified the dominant-site catalog, non-informative solver-gap audit, limited domain coverage, rare-event sampling risk, and the distinction between terminal risk-score EVPI and expected-cost savings. Added follow-up tasks and corrected framework/evidence documentation; no model algorithm or historical result was changed in this collaboration integration.

## 2026-12-11 — Research direction and title

- Adopted the title “FinAgentOps: Costly Information Acquisition for Cost-Optimal AI Agent Orchestration in Heterogeneous Hybrid Clouds” for the extended research direction and software citation.
- Reframed the extended manuscript and README around a joint orchestration objective covering agent placement, external API/self-hosted/hybrid inference, heterogeneous resources, communication, and costly sequential information acquisition.
- Added explicit research objectives, questions, and staged evaluation gates. Distinguished corrected link-inspection/EVPI evidence from proposed inference, GPU/queueing, compute-information, recurring-execution, and scalable-optimization extensions.
- Clarified that “cost-optimal” names the objective and does not imply a global-optimality guarantee. Preserved the course-submission manuscript and historical results.

## 2026-12-11 — Simulator correctness and exact EVPI audit

- Fixed same-site DAG precedence: co-location removes network delay only; every successor still waits for its predecessor completion.
- Corrected failure propagation and execution expenditure: failed/down prerequisites block descendants, and node-level API and compute charges plus transfer costs accrue only for tasks/transfers that execute. The workflow-level API fallback remains for synthetic records without per-node charges.
- Replaced rounded whole-sample CVaR with weighted empirical upper-tail CVaR including fractional tail mass; added distribution weights and parameter validation to placement scoring.
- Added exact finite link/site-state enumeration, exhaustive placement solving for small cases, exact network/full-state EVPI diagnostics, and per-candidate gross/net VOI, switch probability, and solver-call outputs.
- Added regression coverage for sequential, parallel, fork-join, co-located/distributed timing, failed transfers and sites, partial API/compute accounting, posterior clamping, weighted CVaR, exact priors, and exhaustive placement.
- Reproduced the complete 4,410-row 3–50-site experiment under corrected semantics in `results/site_scaling_corrected_20261211/`. The earlier pilot and confirmatory directories are preserved with explicit invalidation notices. Updated the README, verification report, research log, evidence matrix, and extended paper; the 10-page course paper remains unchanged.

## 2026-12-10 — Generalized infrastructure scaling study

- Added a deterministic 50-site scenario catalog covering private datacenters and AWS/Azure/GCP provider-region/AZ profiles; all nested prefixes (3/5/8/10/15/20/50) are supported.
- Added Full Mesh, Hub-and-Spoke, and Selective Peering topology construction for arbitrary supported catalog sizes, plus sampled-world evaluation and coordinate-descent placement for the separate scalable simulator. The original exact three-site simulator and historical outputs remain preserved.
- Added a locked scaling configuration, development pilot configuration, execution metadata, paired workflow-cluster bootstrap analysis, and a cost/runtime figure. The confirmatory run contains 4,410 policy rows and 630 infrastructure/workflow/seed conditions.
- Added site-scaling findings, scope limitations, and follow-up experiments to the research log, evidence matrix, README, and extended manuscript. The current evidence shows a small no-inspection compute-cost reduction from 15 sites, but zero adaptive inspections in the held-out cohort; synthetic profiles and the screened-link approximation prevent broad cloud or global-VOI claims.

## 2026-12-10 — Research repository organization

- Moved the primary simulator and workload reconstruction into `src/finagentops/simulation/` and `src/finagentops/workloads/`; moved analysis, plotting, poster metrics, and the legacy synthetic baseline into responsibility-specific modules.
- Kept root-level Python launchers as compatibility entry points and added an executable JSON configuration option to the primary simulator. Existing CLI arguments continue to override configuration values.
- Grouped CloudSim Plus under `simulation/cloudsim/`, added a package manifest and optional plotting/dev dependencies, and retained a `cloudsim-fullmesh` compatibility symlink.
- Separated source, course, extended, and technical-report manuscripts. Preserved the preliminary source manuscript and a root compatibility symlink.
- Grouped poster source/assets/generated outputs, archived earlier course PDFs, and preserved historical result directories. Added a results catalog rather than deleting or renaming raw experiment outputs.
- Added reproducible configs, a formal exact small-instance unittest, repository verification report, and research codebase documentation. Poster regeneration now writes new results under `results/poster/`; preserved poster inputs remain unchanged.
- Expanded `.gitignore` for caches, LaTeX auxiliaries, Maven output, and downloaded OAT event data. Kept result artifacts and manuscript PDFs available.
- Stabilized reconstructed dependency-edge ordering after a hash-seed check found nondeterministic workflow JSON. The fix changes tie ordering for the legacy taskwise greedy baseline but leaves the core inspection policies unchanged; both reconstruction and 117-row simulation now match across hash seeds. The full run confirms all policies except `greedy_taskwise` match the saved seed-6111 outputs; 82 historical taskwise mappings still differ. The earlier 115-row mismatch is retained in the research log as the pre-fix observation.

## 2026-12-11 — INTEG-01 workload economics integration

- Added a trace-to-economics bridge that converts OAT workflow DAGs, token/API ledgers, and explicitly synthetic GPU states into enumerated route/state cost and deadline-violation matrices for the existing exact information-value solvers.
- Added one-FCFS-GPU DAG scheduling, API parallelism, GPU compatibility pruning, component cost ledgers, and regression tests for co-location, sequential, parallel, fork-join, mixed API/GPU, and failure-fallback behavior.
- Added exact randomized shared-chance policy analysis, placement-switch diagnostics, a horizon-one DP cross-check, and a preregistered nine-cell cost-only sensitivity.
- Preserved superseded and failed intermediate results. The corrected base output and its evidence boundary are documented in `research/INTEGRATED_ECONOMICS_MODEL.md`; synthetic values are not claims of measured cloud savings or API/local quality equivalence.
- Recorded Antigravity's static review and dispositions. Full validation passed: 91 tests, Python compilation, and `git diff --check`.
- Installed and documented selected Orchestra Research Skills for bounded research management and manuscript writing; persistent autonomous loops were not enabled.


## 2026-12-11 — Primary manuscript and algorithm roadmap

- Consolidated project writing around one active publication manuscript, `manuscripts/extended/extended-paper.tex`; archived prior course source, PDF, and build artifacts under `manuscripts/archive/course-submission-2026/`.
- Corrected failure-fee interpretation and recorded the verified 45-instance EVPI range and 12-matrix objective-specific gross/net VOI values.
- Distinguished legacy posterior-score policies, the scalable monetary inspection gate, and exact shared-chance policy oracles; introduced separate risk-neutral and chance-constrained value notation.
- Added a conceptual scope figure, source-verified related-work comparison, and `research/ALGORITHMIC_RESEARCH_ROADMAP.md` for the intended future algorithmic contribution.
- No scientific code, algorithms, experiments, or experimental evidence changed; research remains frozen at `928737f` pending explicit authorization. Antigravity manuscript review remains blocked by non-writable CLI session state.

## 2026-12-12 — Recurrent policy action reduction

- Corrected risk-price search termination so it does not stop before testing the reported duality-gap tolerance; lower-bound reporting now uses the strongest valid evaluated-price bound.
- Added an exact finite-model placement-action reduction guarded by zero switching cost and equality of per-state SLO observation kernels; broader statewise cost/risk pruning was rejected after an exact counterexample.
- Added paired development and pre-registered fresh-internal solver runtime comparisons and a reproducible vector figure. Policy cost, fee, and risk are preserved on all paired cases. Results are solver-time improvements only; they do not establish economic savings or novelty relative to general POMDP action reduction.
- Updated the extended manuscript, research diagnosis, decision log, task queue, evidence matrix, README, and verification report. No cloud or GPU resources were used.
