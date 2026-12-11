# Iterative research log

## Iteration 6 — Self-hosted inference economics and compute-information gate

**Date:** 2026-12-11. **Starting checkpoint:** `e225be6699e886a634fa8157e15bcca20a2f221b`. **Budget:** 2 hours wall, 30 minutes local CPU, no paid GPU/cloud use, maximum 500 development workflows; previous held-out workload pairs excluded by `(domain, run_id)`. No model parameters were tuned against held-out output.

### Hypotheses and research design
- H1: A published GPU instance price can establish a cost-amortization threshold against trace API bills, but not self-hosted quality-equivalent economics.
- H2: Compute-state information has no expected-cost value when compute state does not alter any action's cost or feasibility. To obtain nonzero compute EVPI, measured throughput/queue/availability must affect a placement/SLO/resource decision.
- H3: API-token billing and self-hosted infrastructure billing need separate charge ledgers: a request is sent to one inference endpoint; reserved rent is charged once per endpoint horizon; GPU-second billing is charged per metered request. A failed-request API fallback is separately charged only if the model explicitly routes it.

### Literature/parameter audit
- Checked vendor and benchmark documentation for current parameters. NVIDIA's Llama 3.1 8B NIM system card reports FP8 GPU memory requirements of 8 GB minimum/16 GB recommended and BF16 16/33 GB; this is a deployment compatibility reference, not a cross-precision quality guarantee.
- Google's accelerator-optimized pricing page lists one L4 `g2-standard-4` configuration with a base USD 0.706832276/hour price. Regional/consumption pricing varies; external disk and network charges are not included. AWS specifications identify L4 devices as 24 GB (EC2 table represents 22 GiB), which requires careful unit labeling.
- vLLM docs separate queue time, TTFT, TPOT/ITL and describe benchmark-load settings. MLPerf Client distinguishes time before first token from subsequent output rate. An under-review L4 paper reports strongly batch/engine/model-dependent rates; it is not used to assign Llama-specific throughput. No GPU is present/available in this environment (`nvidia-smi` is absent), so no local performance calibration was attempted.
- Full parameter register: `research/INFERENCE_PARAMETER_REGISTER.md`. Exact model revision is deliberately `not_pinned`; no output-quality parity can be claimed. The 8,192-token scenario cap is synthetic, not the model's advertised maximum or a KV-cache capacity guarantee.

### Implementation and development-only result
- Added `inference_economics.py` with explicit model/revision/precision/memory/context eligibility, TTFT/prefill/decode/queue/cold-start components, an M/D/1 mean-wait baseline, separate API/GPU-second request charges and once-per-endpoint reserved rent, exact finite-state Bayesian posterior/expected-cost EVPI/noisy VOI, and validity-block amortization with an explicit expected-switch input.
- Added `analyze_inference_reference.py`, which excludes all 15 existing held-out `(domain, run_id)` pairs (run IDs collide across domains) and uses the remaining 388 OAT workloads. It emits 19,012 per-workflow frequency/horizon rows plus summaries for run counts/frequencies 1, 10, 25, 50, 100, 500, 1000 and provenance. This is deterministic price arithmetic, not a capacity simulation or inferential study.
- Mean observed API cost in development is $0.0121083 per workflow; median $0.010684. Dividing the one-instance-hour price by those amounts yields 58.4 / 66.2 workflows/hour. At 1 workflow/hour reserved GPU cost is $0.7068/workflow; at 100/hour it is $0.007068/workflow. The result omits whether the L4 can serve those rates and whether Llama 3.1 8B FP8 meets the trace tasks' capability. It cannot support a deployment recommendation.
- Exact structural proposition: if action costs are invariant to the inspected compute state, both EVPI and any signal's gross VOI are zero. The code tests a zero-VI instance plus a separate small noisy-signal example (`EVPI=$1.20`, noisy gross VOI `=$0.36` in arbitrary test units); these are algebra/unit tests, not research measurements.

### Review and validation status
- Requested Antigravity's independent review of billing, model compatibility, Bayesian conditioning/EVPI bounds, recurrence, held-out split, and evidence limits. The authenticated CLI returned `Individual quota reached` with a four-hour reset delay before processing any tokens. This is recorded at `research/collaboration/reviews/agy_MODEL-01-REVIEW_20261211T063750Z.md`; no review content was produced. A separate explicit post-repair simulator/EVPI review was then submitted against the `e225be6` checkpoint in handoff `postrepair_correctness_evpi_review.md`; that invocation also failed at quota (`agy_VALIDATION-02_20261211T065236Z.md`) before processing tokens. Neither is review evidence. Codex manually checked equations/source/tests, but both requested independent reviews remain outstanding.
- Tightened finite/nonnegative input validation for model memory, inference throughput, custom queue delay, M/D/1 inputs, and GPU-second metering; regression cases cover NaN/infinite inputs. `pytest -q` passes all 25 repository tests; `python3 -m compileall -q src tests` and `git diff --check` pass. The development analysis regenerated all 19,012 rows, excluded all 15 held-out composite keys, and regenerated its SVG. Extended paper compiled twice to 14 pages; course paper compiled twice to 10 pages and its source is unchanged. Both PDFs were built in `/tmp`; the tracked extended PDF is synchronized with the current TeX.
- Development output lives only in `results/inference_economics_development_20261211/`. The implementation does not estimate compute EVPI for the trace: a GPU run, pinned model revision, queue/capacity measurements, and an explicit performance-to-cost or SLO feasibility link are still missing. Generic finite-state EVPI unit tests verify the calculation, but are not workload findings. No GPU was available and no paid resource was used.

### Next scientifically useful step
- Before running compute EVPI experiments, pin the Llama revision and benchmark one fixed serving stack on a GPU profile with sufficient VRAM. Record prompt/output token shapes, warm/cold state, concurrency and arrivals, TTFT/TPOT and percentiles, queue, throughput, utilization, memory, and failure/interruption traces. A quality-capable external API endpoint for the same revision/precision or a quality evaluation protocol is needed for apples-to-apples architecture claims. Then encode throughput/availability observations into capacity/SLO feasibility and run compute-only exact EVPI on small cases. If the measured state does not change any action or feasible set, stop optimizing inspection and investigate a different operational decision mechanism.

## Iteration 5 — Independent correctness review and checkpoint hygiene

**Date:** 2026-12-11. **Question:** Do the corrected DAG/EVPI results and their reported computational comparisons survive an independent audit of the current working tree?

### Independent validation
- Submitted a bounded read-only task to Antigravity CLI 1.5.28 against `HEAD=fb30a1f62493766caef8e72725cc50927248e8c1`, `worktree_dirty_at_start=true`. The first invocation returned CLI `SUCCESS` with an empty body and is explicitly not counted as a review. A concise retry completed after 343 seconds; its full response and provenance are in `research/collaboration/reviews/agy_VALIDATION-01-retry_20261211T061044Z.md`.
- The reviewer verified the co-located precedence fix, task failure propagation under per-node API charges, fractional weighted upper CVaR, finite prior normalization, independent link conditioning, and separation between planning worlds and the realized world. This was static review only; it did not run tests or independently reproduce a simulation.
- Material finding accepted: `run_episode` reused `PlacementSolver` objects across policies, so shared memoization and score-call counters contaminated historical policy timing/call-count comparisons. Historical `policy_search_seconds` and `optimizer_score_calls` in the corrected scaling output are now marked invalid. Cost/SLO outcomes are not changed by that instrumentation issue.
- The reviewer also identified ambiguity between the risk-neutral mean-cost baseline and the risk-score-optimal mapping’s expected cost. The exact audit now emits separate expected-cost savings against full-state recourse for both baselines. Nested posterior CVaR score improvement remains distinct from expected-dollar savings; no claim of ex-ante dynamic consistency is made.
- Other model concerns (unused link-state availability, transit/routing and billing semantics, join partial transfers, failed-run latency, flat fallback billing, catalog dominance, and workload/statistical limits) remain qualified and owned by SIM-01/02/03, OBJ-01, EVAL-02, and MODEL tasks. They do not block a correctness-only baseline checkpoint, but no confirmatory economic claims should rely on them.

### Repairs and validation
- Removed cross-policy solver-instance reuse while retaining posterior-world reuse. Added an integration regression that counts fresh solver evaluators across one episode; it fails under prior shared-cache behavior.
- Added `working_tree_dirty` to exact-audit metadata; ignored non-finite workflow metrics in bootstrap resampling; separated risk-neutral and risk-score-mapping expected-cost savings; marked the metadata-free preliminary exact audit superseded.
- Small exact audit smoke: `PYTHONPATH=src python3 -m finagentops.evaluation.audit_scalable_model --output-dir results/checkpoint_validation_20261211 --workflows-per-pattern 1 --topologies full_mesh,hub_and_spoke,selective_peering --bootstrap-samples 200` completed 9 exact cases (72/216 worlds; 27/243 mappings). Direct checks confirmed both cost-baseline columns, six finite summaries, and dirty-tree provenance.
- `python3 -m pytest -q`: 18 passed, including the solver-cache isolation regression. `python3 -m compileall -q src tests *.py` and `git diff --check` passed. A bare `python -m` audit initially failed because the package is not installed; rerun with the documented `PYTHONPATH=src` passed. The small exact audit completed 9 topology/workflow cases, and direct checks verified both cost-baseline columns, finite summaries, and `working_tree_dirty=true`. The extended paper compiled twice with pdfLaTeX to 13 pages in `/tmp`; existing underfull-box warnings remain. A local Git checkpoint is the next action.

### Limitations and next stage
- A previously running reference reproduction completed 403 workflows and wrote 15,717 rows to `results/restructure_reproduction_seed6111_20261210`; no unnecessary rerun was made.
- Once this validation state is committed, proceed to MODEL-01: specify same-model quality constraints and a no-double-counting API/self-hosted/hybrid ledger. Use published benchmark and official pricing data as ranges, explicitly separating source measurements from synthetic scenario assumptions. Then add a small finite compute-state/noisy-observation model and compute-only EVPI before any advanced acquisition policy. Recurring-workflow DP is gated on measurable compute-side value and a tractable persistence model.

## Iteration 1 — Repository audit, baseline reproduction, and claim correction

**Date:** 2026-12-10
**Research question:** Does the current simulator support the manuscript's stated objective and empirical claims, and does its baseline rerun reproduce saved results?

### Hypotheses declared before the full rerun
- H0: seed 6111 reproduces 15,717 rows and the principal inspection policy outputs from the saved run.
- H1: exact DP minimizes expected accumulated inspection cost plus terminal posterior score, not ex-ante CVaR of realized policy cost.
- H2: saved two-seed results do not establish a meaningful realized-cost reduction versus no inspection; success would require at least a 1% cost reduction with no more than a 1 pp miss-rate increase on a fixed independent cohort.

### Actions and reproduction
- Read `CODEX_RESEARCH_HANDOVER.md`, repo status, README, results, `RESEARCH_LOG.md`, all of `integrated_experiment.py`, and the full preliminary TeX including its TODOs.
- Full reproduction command: `python3 integrated_experiment.py --seed 6111 --output-dir results/reproduction_seed6111_20261210`.
- Environment: Python 3.14.10, git HEAD `23c7116219cad3b972f34038df7d29e74e0778be`; 403 workflows, 3 topologies, 13 policies, 15,717 rows. Output preserved in a unique directory with `reproduction_manifest.json`.
- Compared output against `results/exact_adaptive/episodes.csv`, keyed by domain, run ID, topology, policy. Five principal policies (no inspection, one-step VOI, exact DP, random matched, inspect-all) match on all 1,209 rows per policy to relative/absolute tolerance 1e-12. `greedy_taskwise` differs in 115/1,209 selected mappings. The saved result lacks a source revision, so this discrepancy's cause is unresolved. Core inspection comparison reproduction passed; whole-output byte-identical reproducibility did not.
- A 3-workflow smoke run completed (117 rows). No paid resources used. The full-run wall time was not captured by the wrapper.

### Mathematical and code audit
- Each mapping is exhaustively scored over link-state scenarios; for 5-task workloads and 3 sites there are up to 243 mappings. Scenario routes are state-aware Dijkstra paths using propagation plus serialization; failed links remove edges. DAG finish times are evaluated in topological order, allowing branch overlap.
- Expected episode cost includes traced API cost, task compute cost at per-site hourly rates adjusted by CloudSim Plus relative speeds, origin-site egress charges per routed GB, and a $0.05 failure/deadline penalty. Chance feasibility uses posterior expected SLO violation probability, including both deadline overrun and sampled site/link availability failure. The manuscript's former chance equation omitted availability failures; corrected in working paper.
- The primary model uses lambda .5, CVaR alpha .90, chance limit .10, deadline factor 1.15, and inspection cost $0.0005 per link. Inspections perfectly reveal static independent categorical link states; inspection time is not modeled; compute is not inspected.
- If posterior chance-feasible placements are empty, the solver selects minimum violation probability, then risk score, then mean cost. An unconditional epsilon reliability statement therefore does not apply when fallback is used. Working paper now states this.
- Exact DP recurrence is Bellman-optimal for expected inspection charges plus terminal *posterior nested score*. It does not optimize ex-ante CVaR over total policy cost and cannot be used as such a guarantee. This distinction remains central.
- Ran `python3 -m unittest discover -s tests`: exactly enumerated binary worlds; single-step gross VOI is zero (net value -$1 for each action), greedy stops at $10, exact adaptive expected total cost is $6.68 over 9 observation states. An initial assertion incorrectly expected net VOI to equal zero; corrected it to gross VOI zero/net -1 before accepting the check.

### Existing two-seed empirical evidence
Source: `results/exact_adaptive/comparison.csv`; 806 episode draws per topology-policy (403 workflows x seeds 6111 and 6112), 403 workflow clusters, 2,000 paired bootstrap resamples.
- Full mesh: one-step delta +$0.000024 (95% CI [-.000150,.000238]); exact delta +$0.000013 ([-.000166,.000228]).
- Hub-and-spoke: one-step delta -$0.000230 ([-.000458,.000028]); exact delta -$0.000229 ([-.000457,.000031]).
- Selective peering: one-step delta -$0.000191 ([-.000381,.000039]); exact delta -$0.000203 ([-.000399,.000039]).
All adaptive intervals include zero. Inspect-all is more expensive than no-inspection in each topology. These results do not meet the preregistered 1% practical-benefit threshold or support a general savings claim. No confirmatory test is claimed.
- Existing balanced 30-workflow-per-setting inspection-cost pilots (single seed, descriptive only) show one-step/exact means of $0.019675, $0.020042, and $0.020324 per episode for inspection costs $0.0001, $0.0005, and $0.001; counts average .344, .167, .067 per workflow. No intervals or held-out validation; this is not confirmatory evidence.

### Literature and novelty review
Verified primary sources include Weitzman (1979), correlated Pandora FOCS 2020, Gergatsouli & Tzamos NeurIPS 2023, CherryPick NSDI 2017, adaptive submodularity JAIR 2011, HEFT/heterogeneous DAG scheduling, HCOC hybrid-cloud scheduling, Abrishami et al. deadline-constrained scheduling, CloudLab performance variability, Rockafellar-Uryasev CVaR, and the pinned synthetic OAT dataset. Metadata and relationships are recorded in `research/LITERATURE_MATRIX.md` and `manuscripts/references.bib`.

Novelty is not cleared. The inspection rule is standard one-step decision-focused VOI; exact recursion is standard DP. Correlated Pandora and combinatorial observations are prior art. Current defensible scope is a careful application/formulation and counterexample, not a new general Pandora algorithm. Full 30–50 paper review and recent LLM-agent placement comparison remain outstanding.

### Manuscript and deliverables updated
- Created `manuscripts/course/course-paper.tex` and PDF with exact paired results, implementation-aligned state/objective definitions, removed unsupported example, clarified that the chance bound fails under infeasible fallback, and updated AI disclosure.
- Course draft compiles to 10 pages including references. The full pinned revision string was removed from the narrow line and the current compile log has no overfull/underfull warnings. The extended draft now carries the current course text plus configuration and policy appendices; it compiles to 11 pages. Both TeX logs have no unresolved citation/reference warnings after two passes. The course PDF was inspected at page 7; the remaining pages still need full-page visual review before submission.
- Created plan, evidence matrix, literature matrix, and verified bibliography entries. Root preliminary draft and existing work were preserved.

### Reviewer perspectives
- **Cloud systems reviewer:** Good that synthetic OAT and assumed cloud prices are now explicit. No production validation, inspection latency, information expiry, queueing, or external calibration. Avoid claims of practical cloud effectiveness.
- **Optimization reviewer:** DP's objective and fallback need prominent definitions. The complementary observation example is valid under chance constraints and exhaustive enumeration. One-step VOI has no approximation guarantee here; do not infer adaptive submodularity.
- **Experimental methodology reviewer:** Paired common state draws and cluster bootstrap help, but only two state seeds and a synthetic scenario do not support broad inference. Report null intervals and exploratory sensitivity only. The baseline provenance gap for the greedy taskwise comparator needs resolution.

### Rejected or deferred ideas
- Do not add a multi-step heuristic to make inspection look better: exact DP already supplies the finite oracle and current evidence shows little realized benefit.
- Do not claim inspection is better than random or baseline placement from the existing two-seed set.
- Do not claim provider-calibrated cost, reliability, latency, or scale.

### Next iteration
1. Finish the 30–50 source literature review and closest-paper comparison, particularly nonobligatory/combinatorial inspection, active profiling, knowledge gradient, and current agent workflow placement. The first-pass review uncovered close 2026 competitors, so novelty remains explicitly uncleared.
2. Reconcile the `greedy_taskwise` saved-output difference from the historical source revision if provenance can be recovered; this is the only policy mismatch found in the full rerun.
3. Create and lock an independent held-out scenario cohort before tuning; measure placement-switch rates and feasibility changes alongside cost and miss-rate outcomes.
4. Review every rendered page in both PDFs, resolve table underfull boxes if layout warrants it, and verify appendix assumptions against metadata.

### Reproduction follow-up
The complete run yielded 15,717 rows. Five core policies match saved results within 1e-12. The mismatch is narrowed to 115/1,209 `greedy_taskwise` mappings. Do not claim full-output reproduction. The historical result lacks its source revision, preventing attribution. The manifest records `runtime_seconds: null`; wall time was not captured.

## Repository engineering iteration — Structure and determinism

**Date:** 2026-12-10
**Goal:** Make the repository modular and reproducible without altering the primary policy methods or overwriting historical evidence.

### Changes
- Moved Python implementations into `src/finagentops/` by simulation, workload reconstruction, evaluation, visualization, and baseline responsibility. Kept root launchers for backward compatibility.
- Added `pyproject.toml`, optional dependency groups, console scripts, JSON experiment configurations, and a primary simulator `--config` option; command-line values override file defaults.
- Moved CloudSim Plus under `simulation/cloudsim/`; preserved the old path via a symlink. Separated manuscripts, poster files, historical course documents, and added a result directory catalog.
- Rewrote README; updated ignore rules; added changelog and verification report. Historical result folders and original source manuscript were preserved.
- A new hash-seed check found that reconstruction iterated `observed_pairs` as a set when adding graph edges. Sorting those pairs and serializing edges by stable node order produced byte-identical reconstructed JSON across `PYTHONHASHSEED=1` and `2`. A 117-row simulation was also identical across those seeds.
- This deterministic ordering can change tie outcomes of `greedy_taskwise`; it does not affect the core inspection-policy outcomes in the measured reruns. This narrow baseline behavior change is intentional and documented.

### Validation
- `python3 -m unittest discover -s tests -v`: 2 exact checks passed.
- Root launchers' `--help` commands passed; `compileall` passed; config and pyproject parsed.
- A 117-row smoke output matched the pre-reorganization output exactly before edge-order stabilization; after stabilization it matched across two hash seeds.
- Full 15,717-row run completed at `results/restructure_reproduction_seed6111_20261210/`. Against saved `results/exact_adaptive/episodes.csv`, all policies except `greedy_taskwise` match; 82 taskwise mapping rows differ. The first rerun before deterministic ordering had 115 differences. The saved historical run has no source revision, so 82 remaining differences cannot be resolved confidently.
- Course and extended LaTeX versions compile in their new locations. Course version is 10 pages; extended version is 11 pages. No unresolved references/citations; extended table has two underfull-box layout warnings.
- Poster outputs regenerated to `results/poster/` with their own metadata, preserving prior poster inputs.
- `pip check` reports unrelated system-environment conflicts for `python-dateutil`/`tzdata`, `milc`/`types-colorama`, and `gitdb`/`smmap`; no dependencies were installed or modified.

### Reviewer perspectives
- **Systems:** The tree now makes core code, simulator, data acquisition, outputs, and manuscripts distinguishable. CloudSim remains only a relative-speed simulation; raw OAT stays downloadable and synthetic. The full-size run and exact paths are documented.
- **Optimization:** No objective or inspection-policy change was made. Stable DAG edge order only removes an unspecified taskwise tie order. Exact DP's scope remains finite-model posterior score plus inspection fees.
- **Experimental methods:** Full primary results are preserved and rerun. Main inspection outcomes are unchanged. The taskwise baseline should be reported with the remaining provenance mismatch and not treated as byte-identical historical reproduction.

## Iteration 2 — Does a larger site catalog unlock information value?

**Date:** 2026-12-10
**Question:** Is the original three-site search space the principal reason the Pandora-inspired inspection policy showed modest benefit?

### Hypotheses and protocol
- H1: expanding the nested site catalog can lower no-inspection placement cost.
- H2: at least two adjacent larger scales show at least 1% paired realized-cost savings from greedy inspection, with a workflow-clustered 95% interval excluding zero and no more than a one-point increase in SLO violations.
- H3: placement/inspection planning time increases with site count and full-mesh density.
- Before the primary run, locked `configs/site_scaling.json`: site counts 3/5/8/10/15/20/50; three topologies; 15 disjoint workflows (five per OAT pattern, sorted within-pattern offset 10); seeds 6111/6112; 32 shared Monte Carlo worlds; candidate pool 3; maximum 2 inspections; fee $0.0005; lambda .5, alpha .90, chance limit .10; no service/payload scaling.
- `research/SITE_SCALING_PLAN.md` states the objective, protocol, limitations, and source anchors. Development pilots were kept separate under `results/site_scaling_development_pilot/`.

### Implementation and execution
- Added a generalized site catalog for private sites and AWS/Azure/GCP region/AZ scenarios; the topology generator supports full mesh, private-site hub-and-spoke, and geographic MST plus cross-provider selective peering.
- Kept `integrated_experiment.py` and historical three-site data intact. The new simulator retains cost, chance, nested mean/CVaR and least-violation fallback but uses sampled scenarios and deterministic coordinate descent; exact `M^|V|` placement enumeration is not attempted at large N.
- Full command: `python3 scalable_experiment.py --config configs/site_scaling.json --output-dir results/site_scaling_confirmatory`. Wall time was 498.159 s on Python 3.14.10. Output: 630 episode settings and 4,410 policy rows. Metadata preserves revision and selected workflows. Analysis: 2,000 workflow-cluster bootstrap resamples, seed 7331, 147 site/topology/policy summaries.
- Every policy used the same generated infrastructure/scenarios and placement optimizer. Adaptive VOI examined three fixed hash-ranked candidate links, not all physical links. Hence measured zero inspection is a result for this bounded candidate policy, not a global all-link oracle.

### Results
- H1 receives limited support. No-inspection total cost was $0.01147093 at 3–10 sites and $0.01141597 at 15–50 sites, a paired reduction of $0.00005496 (about 0.48%). Full-mesh paired 95% workflow-bootstrap intervals versus the 3-site anchor: 15 sites [-$0.00007014,-$0.00004148], 20 [-$0.00007018,-$0.00004072], 50 [-$0.00007151,-$0.00004020]. The same reduced placement/cost was observed across all three topologies.
- H2 is not supported. Adaptive inspection selected zero links in all 630 applicable episode settings; mean inspections and inspection cost are zero, placement-switch rate is zero, and paired realized-cost delta versus no inspection is identically zero. There were zero realized deadline/availability violations in this small selected cohort. All cost is API plus compute in these co-located mappings; API is 97.9% of total at 3–10 sites and 98.4% at 15–50 sites. The added site changes the co-location choice from s01 to s11, reducing compute cost, but link observations cannot alter that decision.
- Inspecting all physical links has rapidly increasing fee under the fixed per-link price: full mesh $0.0015 (3 sites) to $0.6125 (50); hub-and-spoke $0.0245 at 50; selective peering $0.028 at 50 (56 links). Inspect-all-candidate pays $0.0015 per episode at all counts. This is inspection overhead, not gross VOI for untested links.
- H3 is supported descriptively. Full-mesh mean no-inspection planning rises from .0026 s at 3 sites to .1042 s at 50. Adaptive total search (including branch evaluations) rises from .0768 s to 3.1493 s. The full confirmatory job took 498.2 s. This measures one machine/model and does not establish asymptotic runtime.
- The strict 1% benefit criterion was not met at any scale. Hence expanded search space alone does not explain prior modest Pandora-inspired gains in this setting. New sites explain a small cost opportunity, not information value.

### Critical reassessment and next design
- This finding is conditional, not a falsification of inspection in hybrid-cloud systems. Trace API charges dwarf modeled compute expense, selected placements co-locate all tasks, and no network handoff affects the chosen map. A workload with meaningful cross-task data transfer may change the economics, but that must be selected through independent workload characterization, not post-hoc tuning on this held-out cohort.
- The adaptive screen of three links means the policy can miss high-value links; the coordinate solver may also miss globally optimal mappings. Future work should first add a preregistered communication-intensive cohort and compare the approximate solver with exhaustive mappings at small N. Record gross VOI distributions for every candidate considered and solver gaps. Expand candidates as a separate computational ablation; do not tune on the present confirmatory workflows.
- The profile mixes public list-price anchors with assumed price/speed multipliers, approximate city coordinates, and generated link distributions. It is a scenario catalog, not a calibrated cloud benchmark. The workflow-bootstrap CI has only 15 clusters and two state seeds; no broad population inference is warranted.
- Figure and paired summaries: `results/site_scaling_confirmatory/site_scaling.svg`, `summary.csv`; raw policy episodes and metadata in the same directory. The extended manuscript includes a concise scale subsection. The course manuscript retains its 10-page reference-study scope.

### Reviewer perspectives
- **Cloud systems:** 50 sites exercise graph and optimizer plumbing, but synthetic links and colocated mappings do not demonstrate WAN-aware placement performance.
- **Optimization:** exactness was intentionally preserved only at the original three-site reference. Coordinate descent plus candidate screening restricts conclusions about globally optimal placement and global VOI.
- **Experimental methods:** paired data and clustered intervals show a small compute-cost gain and exact null inspection delta in this cohort. Fifteen clusters and 2 state seeds imply limited external validity; no multiplicity-adjusted family of claims is made.

### Retraction note added 2026-12-11
The site-scaling results above were generated by a defective scalable evaluator and are superseded. Do not use its timing, SLO, chance-feasibility, cost-under-failure, CVaR, or VOI claims. The directories remain intact with an `INVALIDATED.md`; see Iteration 3 for corrected output and diagnosis. The matching aggregate no-failure cost figures in the corrected rerun do not rehabilitate affected measures from the original run.

## Iteration 3 — Correct timing/failure semantics and exact information benchmarks

**Date:** 2026-12-11
**Question:** Did the prior null inspection result reflect genuinely low network information value, the three-link hash screen, solver inaccuracy, inspection price, or an implementation error?

### Hypotheses locked before corrective rerun
- H1: co-located children must wait for predecessor completion; restoring precedence changes workflow makespans and potentially SLO feasibility/placement decisions.
- H2: charging only successfully executed task costs changes failure-state expected expenditure; the correction must not charge downstream tasks whose parents or sites failed.
- H3: fractional-tail CVaR changes risk scores when the tail mass is nonintegral.
- H4: exact three-site link EVPI may identify whether the earlier no-inspection outcome was caused by the three-link candidate screen or coordinate descent.
- The 15-workflow held-out cohort (offset 10) and seeds/sites/topologies from `configs/site_scaling.json` were retained. No profile, inspection fee, workload, or algorithm parameter was tuned to the outcomes. Corrected full-scale outputs went to a new directory.

### Correctness changes and regression evidence
- Fixed `PlacementSolver.evaluate()`: for a same-site predecessor, child start is updated to `max(start, finish[parent])`; only transfer delay and transfer cost are omitted.
- Reworked per-world execution to propagate site/link/parent failure. A task charges node-level API and compute only if it executes; a handoff incurs egress only if the target starts after all required parents and its route is available. One workflow failure penalty is charged once.
- Introduced weighted empirical upper-tail CVaR with fractional tail mass, avoiding the prior upward rounding; added normalized world probabilities for exact finite enumeration and validated risk/CVaR/chance parameters and mapping dimensions.
- Added `solve_exact()` with a configurable mapping-count guard and exact enumeration of all independent categorical link states and site availabilities for small infrastructure.
- Added 11 timing/model regression checks beyond the previous suite: sequential co-located and distributed, parallel roots, fork-join co-located/distributed, failed transfer and failed target-site propagation/charges, posterior clamping of only observed links, exact prior normalization/marginals, fractional/weighted CVaR, and exact placement comparison. Total suite: 17 passed.
- Audited remaining model semantics: the simulator assumes static independent site/link states, independent parallel task execution with unlimited site capacity, deterministic shortest-delay routing (egress billed over selected route edges), no queueing, no inspection duration, and task-level OAT API charges. These are explicit modeling assumptions, not deployment facts.

### Exact three-site solver and VOI audit
- Command: `python3 audit_scalable_model.py --workflows-per-pattern 5 --workflow-offset 10 --coordinate-rounds 1 --bootstrap-samples 2000 --bootstrap-seed 7331 --output-dir results/correctness_evpi_heldout_audit_20261211`.
- Exact enumeration included 15 held-out workflows x 3 topologies = 45 cases, each with 27 placements (3-task sequential) or 243 placements (5-task workflows), and 72/216 possible nonzero-probability infrastructure states. Coordinate descent at the same one-round setting matched exact placement/objective in all 45; objective gap 0. This is evidence for these small cases only.
- Exact one-link posterior evaluation covered every physical link: 105 link/workflow/topology candidates. Gross VOI on the current posterior risk-score objective was zero to numerical precision for all candidates; expected placement-switch probability was zero; net VOI was -$0.0005 each at the configured fee. The exact full-link network EVPI is zero for this cohort. Thus neither the fixed hash screen nor the coordinate heuristic caused the three-site network-information null result on these cases.
- Full-state information also reveals site availability. Exact mean risk-score EVPI was $0.00010578/workflow; 15-workflow cluster bootstrap 95% CI [$0.00009903,$0.00011274]. The expected-cost perfect-information recourse policy saves $0.00001909/workflow relative to the exact risk-aware baseline; CI [$0.00001787,$0.00002032]. This policy satisfies the ex-ante .10 chance limit, and no state had a lower-cost failing placement than its best safe placement, so it is the maximum feasible expected-cost saving under the enumerated finite prior. It remains roughly 26x below the $0.0005 price of one inspection. This is a finite model result; bootstrap uncertainty describes only sampled workflow variation, not infrastructure-prior uncertainty.
- This separates two conclusions: network inspection has no decision value in the tested co-location-dominated workflows; compute/site availability information has a small, nonzero but uneconomic bound. The original API-dominated economics are a fundamental research limitation.

### Corrected full scaling rerun
- Command: `python3 scalable_experiment.py --config configs/site_scaling.json --output-dir results/site_scaling_corrected_20261211`; same 630 episode settings and 4,410 policy rows as the earlier run, completed in 534.461 s. Analysis used 2,000 workflow-cluster bootstrap resamples, seed 7331.
- All 1,830 candidate evaluations had gross VOI at or below numerical zero, no positive net VOI, no accepted inspection, and no placement switch. Realized SLO misses were zero in the cohort. This is consistent with the exact three-site result, but remains limited by the existing workload and coordinate search at larger site counts.
- No-inspection costs remained $0.01147093 through 10 sites and $0.01141597 at 15–50 sites; API share was 97.91% and 98.38%, respectively. So the small cost decrease from adding a cheaper compute profile survives correction for this matched cohort. The old timing comparison is invalid: corrected full-mesh adaptive planning ranges from 0.084 s at 3 sites to 3.331 s at 50; hub-and-spoke and selective-peering 50-site means are 1.584 and 1.761 s.
- Preserved original outputs under `results/site_scaling_confirmatory/` and `results/site_scaling_development_pilot/`; added local invalidation notices. New machine-readable candidate outcomes are in `candidate_diagnostics.csv` and end-to-end rows in `episodes.csv`.

### Critical reassessment and next research direction
- Candidate-pool sweeps and a new heuristic screening algorithm are deferred. **Revised by iteration 4:** exact evaluation of all three links establishes the null only for the 3-site cases. It does not validate the 50-site hash screen. The wider site catalog's dominant co-location profile likely suppresses decisions even under exhaustive inspection; this must be checked after correcting the infrastructure frontier/capacity model.
- Next priority is a separate economic formulation with external API, self-hosted inference, and hybrid modes. It must encode equivalent quality/capability eligibility, accelerator profiles and throughput, queueing, availability, and nonduplicated costs. Keep external API tasks and their legitimate cost as a reference, and label self-hosted/GPU prices and throughput as scenario inputs until calibrated.
- Then measure information about GPU/endpoint availability, throughput/queueing, and links under recurrent workloads with finite information validity. Only after placement-dependent inference economics create plausible action sensitivity should we compare hash, decision-aware, and exhaustive link/cross-resource candidate pools. Keep the current corrected experiment as the baseline ablation.
- Outstanding correctness questions: validate directed/route-based transfer billing against a clearly specified cloud billing abstraction; quantify Monte Carlo error for rare availability under 32 worlds; add solver optimality audits at five sites and profile; model per-site concurrency/queues before claiming realistic parallel makespans; verify that the chance constraint is interpreted consistently under sequential observations and CVaR is not presented as dynamically consistent ex-ante risk.

### Remaining cleanup
- Historical results retain different schemas and need per-experiment metadata audits before any pooling.
- Poster metric generation is still coupled to the two historical run directories.
- Full visual inspection of all PDF pages and author verification of citations/policy statements remain open.
- System Python environment conflicts are external to this repository; a project virtual environment is recommended.
# Direction update — generalized FinAgentOps framework (2026-12-11)

Adopted the research title **FinAgentOps: Costly Information Acquisition for Cost-Optimal AI Agent Orchestration in Heterogeneous Hybrid Clouds**. This is a change in research scope, not a retroactive reinterpretation of results. The objective now covers joint AI-agent and LLM inference placement, external API/self-hosted/hybrid architectures, heterogeneous CPU/GPU resources, placement-dependent compute/inference/communication costs, costly observations across compute/inference/network state, sequential decisions, and recurring executions with information expiry.

Pandora's Box remains the primary theory for inspection economics, but it does not constrain method development to the classical index or current greedy VOI rule. Exact DP, stochastic programming, decision-focused Bayesian optimization, decomposition, and approximation methods are candidate tools, subject to structural fit and evidence. The objective is cost minimization under explicit constraints; no global optimality is implied absent a proof.

Evidence boundary: corrected timing/cost/CVaR audits, exact small-instance solver/EVPI comparisons, and the synthetic 3–50-site link-information study are validated baseline results. The multi-architecture inference economics, joint compute/inference inspections, recurrent amortization, queueing, and scalable method guarantees are proposed research, not implemented findings. The course paper and historic outputs remain unchanged. The next iteration should specify equivalent model-quality eligibility and a non-duplicative cost ledger before implementing execution modes.

## Iteration 4 — Cross-agent infrastructure and independent simulator review

**Date:** 2026-12-11. **Task:** Establish shared Codex/Antigravity coordination and obtain an independent technical review before substantial new methods.

### Integration validation
- Added `AGENTS.md`, task queue, decision log, handoff/review/proposal directories, and `scripts/delegate_review.py`; documented roles and commands in README.
- Local `agy` version is 1.5.28; `agy login --status` returned authenticated Google OAuth. Official headless print/JSON, plan-mode, and sandbox interfaces were verified from Google Antigravity CLI docs.
- Wrapper dry-run and `py_compile` succeeded. The first live run inside the Codex filesystem sandbox could not persist AGY's conversation state beneath `$HOME/.gemini`; this was not bypassed. After approval for the CLI process to write its required local session data, the bounded task completed successfully with AGY plan mode/terminal sandbox requested and permission bypass disabled.
- Full response: `research/collaboration/reviews/agy_COLLAB-01_20261211T053849Z.md`. Task ID COLLAB-01; CLI SUCCESS; commit `fb30a1f62493766caef8e72725cc50927248e8c1`; working tree dirty. Antigravity states it made no edits and ran no commands/tests, so this is static independent advice, not an experiment reproduction.

### Independent findings and Codex disposition
- Recalculated `hourly_usd / cpu_factor` across catalog prefixes: `s01` is both lowest effective compute cost and fastest through 10 sites; `s11` has these properties from 15 sites. Highest site availability is tied at 0.9995. With unlimited site capacity, the modeled cost/latency objective favors all-task co-location, structurally removing network sensitivity. This is a major alternative to the previous API-cost-only explanation.
- The 45 coordinate/exhaustive matches are numerically real but not informative solver-gap validation: the solver starts include the same dominant homogeneous site. At 50 sites, the policy evaluates three of 1,225 full-mesh links; the 3-site all-link audit alone cannot validate this screen. Dominance indicates the current catalog may make even exhaustive 50-site VOI irrelevant, but a non-dominated regime is needed to test that mechanism.
- Exact full-state risk-score EVPI is $0.00010578; expected-cost recourse saving is $0.00001909. Difference $0.00008669 (82.0%) is conditional-CVaR premium reduction when state uncertainty collapses, which may occur without a placement switch. The dollar-cost recourse bound, not the risk-score EVPI, is the comparable benchmark to the $0.0005 fee. Future work must select an ex-ante time-consistent risk criterion and report both score and economic VOI.
- The 15-workflow sample contains one domain per pattern, and the 32-world MC misses a 0.0005 site outage with probability `0.9995^32 = 0.9841`. Bootstrap intervals therefore do not establish domain-general workload effects or infrastructure-prior uncertainty.
- Static source review found further audit questions: unused scalable `STATE_AVAILABILITY`; ambiguous routing through failed hubs and per-hop egress semantics; transfer cost at partially completed joins; legacy aggregate API fallback with zero tasks executed; zero makespan for total nonexecution; and incomplete run provenance on exact-audit metadata. These are owned by SIM-01/02/03 and related queue tasks, not yet fixed.
- Codex independently checked catalog arithmetic, selected-domain counts, the risk-score/cost-score decomposition, and relevant implementation references. One review claim that the paper's all-task cost equation was simply stale is qualified: it matches the legacy three-site simulator, while the problem is that the manuscript did not label the legacy/scalable semantic difference. This distinction is recorded in the disposition.

### Research decision
- Keep the review as advice and preserve its complete text. Do not adopt every proposal as fact. The immediate next implementation is correctness/model semantics (SIM-01/02/03), then a genuine solver-gap and diverse-workload protocol (OPT-02/EVAL-02), followed by inference economics and decision-consistent VOI. Candidate-screen sweeps wait until placement decisions can depend on inspected infrastructure.
- The extended paper and verification report now qualify catalog dominance, risk-score EVPI, and legacy/scalable differences. The course-submission manuscript and historical experimental artifacts remain unchanged.
