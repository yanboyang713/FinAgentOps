# Iterative research log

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

### Remaining cleanup
- Historical results retain different schemas and need per-experiment metadata audits before any pooling.
- Poster metric generation is still coupled to the two historical run directories.
- Full visual inspection of all PDF pages and author verification of citations/policy statements remain open.
- System Python environment conflicts are external to this repository; a project virtual environment is recommended.
