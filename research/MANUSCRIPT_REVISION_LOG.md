# Extended manuscript revision log

## 2026-12-11 — Revision 0: research cutoff and narrative plan

- Starting paper: `manuscripts/extended/extended-paper.tex` at research checkpoint `928737f`.
- Research and experiments frozen at 12:00 ET by D-034.
- At transition the course paper was to remain unchanged; the user later authorized alignment edits under D-035. Its transition SHA-256 is recorded in `research/MANUSCRIPT_REVISION_REPORT_20261211.md`.
- Planned structure follows abstract, introduction, related work, method, theory, evaluation, discussion/limitations, conclusion, and focused appendix. Main narrative centers on the precise economic value of information question, exact network-only negative results, and calibrated-scope boundary.
- No manuscript edits were part of the cutoff checkpoint.

## 2026-12-11 — Revision 1: consolidated evidence-aligned manuscripts

- Rebuilt the extended paper around the precise question of when infrastructure inspection changes feasible, cost-minimizing workflow placement. Kept the evaluated link-inspection reference, exact shared-budget economic audit, and INTEG-01 trace-to-cost prototype distinct.
- Added explicit assumptions and proofs for the finite-state zero-EVPI equivalence and sufficient pointwise-minimum certificate; retained the bit-guess complementarity counterexample as a counterexample, not an empirical finding. Clarified risk-neutral EVPI versus shared ex-ante chance-constrained policy value and posterior risk-score reduction.
- Replaced the abstract prototype table values with values read from the frozen corrected artifact. Clarified that the $0.0000191 full-state bound includes site availability and is not link-only VOI. Added the existing penalty-sensitivity figure and an artifact map.
- Revised the course paper's contribution/novelty language and stale future-work passages to align with results through 50 sites and the completed exact signal audit. It remains within 10 pages.
- Visual PDF inspection detected a `\\bottomrule` row-termination typo in the extended primary results table; corrected it, rebuilt, and visually rechecked the table. Compact bibliography formatting moved all 31 references onto the final page without unresolved citation/reference warnings.
- Builds: extended 10 pages; course 10 pages. No experiments, algorithms, simulator models, or new data were created after the cutoff.
- Section review task `MANUSCRIPT-01-SECTION-01` was submitted to Antigravity CLI 1.5.28 in read-only plan mode on the dirty working tree at base commit `928737f`. The CLI made repeated attempts to write its conversation state under the read-only `/home/yanboyang713/.gemini/antigravity-cli/` path, produced no valid review response, and exited 143. The blocked attempt is documented at `research/collaboration/reviews/agy_MANUSCRIPT-01-SECTION-01_20261211T171745Z.md`; no workaround or repeated retry was made.


## 2026-12-11 — Revision 2: objective correction and single-paper consolidation

- Starting manuscript checkpoint `dac4959`; evidence freeze `928737f`. No new experiments or source/algorithm changes.
- Made `manuscripts/extended/extended-paper.tex` the sole active paper and archived the course TeX/PDF/build artifacts at `manuscripts/archive/course-submission-2026/`.
- Reframed the narrative around three findings: infrastructure uncertainty need not repay inspection; posterior risk-score reduction differs from expected monetary savings; and a shared ex-ante service constraint can materially alter finite-model VOI. Added the separate no-information baselines, gross/net costs, and positive-net counts for all three policy classes.
- Corrected the fee sensitivity: `$0.50` mean EVPI `$0.0002440` is below `$0.0005`; only `$5.00` (`$0.0024928`) exceeds. Added direct 45-instance EVPI range `$0.00001560–$0.00002276`, all below fee.
- Replaced ambiguous `J_0` notation with `C_0,C_PI` for unconstrained risk-neutral cost and `V_0^{ε,χ},V_s^{ε,χ}` for deterministic/randomized shared-chance policy values. Explicitly labeled legacy score heuristic/DP, corrected scalable monetary gate, and exact shared-chance oracles.
- Added conceptual implemented-vs-proposed scope figure and closest-work comparison, verified bibliographic details for CICS, M-PoI, LLMSched, Herschel, HCOC, CherryPick, and constrained POMDPs. The algorithm roadmap now prioritizes one shared-state risk-budgeted receding-horizon direction and identifies novelty as unresolved.
- Reviewer request not run because the Antigravity conversation-state path is known to be read-only. No review response is represented. Final two-pass-plus stabilization build produced 12 pages; citation/reference checks, direct frozen-artifact checks, visual review of every page, and `git diff --check` passed. The manuscript-only local checkpoint is the final closeout action; no push is performed.

## 2026-12-11 — Revision 3: final course-submission page audit

- Recounted the current PDF before considering shortening. The 12-page PDF has the main narrative and conclusion through page 10; appendices A and B and the generative-AI disclosure also fit on page 10. References start on page 11 and occupy pages 11–12. Thus the submission has 10 pages excluding references; no substantive shortening was needed.
- Condensed the appendix artifact-map prose and AI-use disclosure so the disclosure remains with the 10-page submission body. The author is listed as Boyang Yan, Department of Computer Science, University of Virginia.
- Rebuilt from the extended manuscript directory, copied the PDF beside its source, checked citation/reference resolution and page dimensions, and visually inspected all 12 pages in a contact sheet plus full-size views of the related-work table (p. 4) and final body/appendix page (p. 10). Ragged-right table columns removed the underfull-box warnings; the final build has no overfull/underfull boxes or unresolved references/citations. No research code, algorithms, parameters, or experimental evidence changed; no experiments were run.
- Final source/PDF hashes and checkpoint are recorded in the latest verification-report section.

## 2026-12-11 — Revision 4: AI-use disclosure removed

- Removed the generative-AI disclosure paragraph from the active manuscript at the author's request. No other manuscript or research content was changed.
- Rebuilt the PDF successfully; the references still begin on page 11, so the non-reference submission remains 10 pages with appendices included. Confirmed the disclosure text is absent from the generated PDF and recorded updated hashes in `VERIFICATION_REPORT.md`.

## 2026-12-11 — Revision 5: appendix removal and site-count clarification

- Removed the appendix sections “Proof detail and auxiliary finite-model results” and “Reproducibility and artifact map” from the active manuscript. Their supporting records remain in the research repository and verification report.
- Clarified that three sites are retained only for historical comparability; Section 5.3 reports the separate nested site-count experiment at 3, 5, 8, 10, 15, 20, and 50 sites.
- Rebuilt the PDF to 11 pages. The main text still spans 10 pages through the conclusion; references begin on page 10 and continue on page 11. No experiments or research implementation changed.

## 2026-12-11 — Revision 6: standalone-PDF cleanup

- Removed internal repository-file references from the manuscript body, replacing the roadmap pointer with a self-contained future-work statement and the CSV path with a description of the audited cohort. Academic source citations remain.
- Rebuilt the PDF successfully; page count and evidence are unchanged. The final manuscript can be read without opening another repository document.

## 2026-12-11 — Revision 7: integrate and polish placement schematic

- Adapted the presentation's task-to-site mapping and combinatorial-size concept into the existing scope figure, redrawing it as a vector diagram. The figure labels $M^N$ as the number of unconstrained assignments for $N$ tasks and $M$ sites; it does not imply all assignments are feasible or report an experiment.
- Clarified in the paper that the three-site environment is the historical reference, while the separate site-count evaluation covers 3 through 50 sites. The schematic and paper build were visually checked; no presentation cost/savings charts were imported because those figures are not evidence in the frozen evaluation.

## 2026-12-11 — Revision 8: integrate audited workflow figures

- Replaced the scope-only diagram with a vector redraw combining the presentation's sequential/supervisor/parallel workflow visuals and task-to-site mapping formula. Cross-checked counts against the frozen OAT audit: 403 conformant runs from 500 generated traces (170 sequential, 113 supervisor, 120 parallel); audited task counts are 3, 5, and 5 respectively. Corrected the presentation's parallel-task label from six to five.
- Kept the general $M^N$ count explicitly labeled as unconstrained mappings and identified the historical $M=3$ case alongside the 3–50-site scaling set. Excluded the presentation's old cost/savings plots because those are not the validated evidence reported in the manuscript.
- Recompiled the single PDF to 11 pages and visually inspected the revised figure in context. No experiments, algorithm changes, or new results were introduced.

## 2026-12-11 — Revision 9: add VOI decision-flow figure

- Added a publication-style vector schematic showing the no-inspection and inspection-contingent decision paths, with gross/net risk-neutral VOI definitions and a note distinguishing the shared chance-constrained comparison. The figure is conceptual and contains no empirical values.
- Kept the workflow/site-search schematic and frozen penalty-sensitivity plot. Presentation charts with unsupported cost or savings values remain excluded.
- Rebuilt the sole active manuscript successfully as a 12-page PDF. The main narrative and conclusion occupy pages 1–10; references begin on page 10 and end on page 12. No appendix is present. The new figure was inspected in the compiled paper.
- No experiments, algorithms, parameters, or research claims changed. The current PDF is self-contained and contains no links to repository documents.

## 2026-12-12 — Overnight research update and manuscript QA

- Kept the extended paper as the sole active manuscript and added the partial H=4 recurrent sensitivity with explicit sample-size and timeout limitations. No results were pooled with the complete H<=3 grid.
- Corrected the recurrent-frontier description: the old frontier omitted feedback on observed SLO outcomes; the corrected implementation branches on that event. The paper now reports the tiny exhaustive check and the limited workload bridge, including timeouts, rather than treating the frontier as a scalable exact oracle.
- Preserved the existing negative result that RBRP does not beat best-single sensing. The paper does not claim the desired novel algorithm or economic superiority; observation-preserving action pruning is described as a finite-model runtime optimization with standard-POMDP novelty limitations.
- Improved equation page-break placement. Final build is 17 pages including references; all pages were rendered and inspected. Final PDF SHA-256 is recorded in `VERIFICATION_REPORT.md`.

## 2026-12-12 — EVAL-05 sensor-value clarification

- Added an exact H=1 forced-sensor table for compute and availability observations across risk-neutral, deterministic shared-chance, and randomized shared-chance decision classes. It reports development and internal held-aside cohorts, matching each value to its class-specific no-signal baseline.
- A fee-ledger audit found a diagnostic defect: the preliminary runner subtracted the inspection fee from operating cost and then mishandled it when reporting total/gross/net VOI. The earlier outputs are preserved but invalidated. Added a regression for the correct identity: net = no-signal operating cost - forced-signal operating cost - one inspection fee.
- Corrected accounting gives randomized compute-sensor mean net VOI `$0.00024222` (8/12 positive) on development and `$0.00006262` (7/12 positive) on the held-aside cohort. Descriptive workflow-bootstrap intervals include zero in both. Availability is net-negative in all 24 cases. The exact action-map enumeration matches the general one-sensor frontier on all 48 sensor/workflow pairs (max absolute error `1.39e-17`).

## 2026-12-12 — Revision 10: reproducible stratified uncertainty and algorithm exposition

- Replaced undocumented H=1 bootstrap intervals with STAT-01's fixed-seed (20261212), 50,000-replicate percentile bootstrap stratified by DAG pattern. Development randomized compute net VOI is `$0.0002422208` (8/12 positive; 95% interval `[0.0000693967,0.0004305890]`); internal held-aside is `$0.0000626209` (7/12; `[−0.0001367639,0.0002728586]`). The development interval excludes zero, while the internal held-aside interval includes zero. These are conditional descriptive intervals, not cloud savings or population-level confirmation.
- Added an explicit RBRP procedure box and clarified that exhausting the finite risk-price cap means feasibility was unresolved within the search budget, not proved infeasible. Added the stratification and seed to the manuscript's H=1 result.
- Revised the abstract and evidence wording to distinguish the development and held-aside intervals. The table's compact headers were reflowed and visually reviewed. No new workload experiment, model, or parameter was introduced; STAT-01 analyzes existing saved rows.
- PDF compilation and all-page review completed after these changes; the final closeout PDF is 17 pages including references.
- Added a standard policy-class inclusion proposition; it is not claimed as a novel result. The paper now avoids the earlier erroneous explanation that randomization, rather than fee accounting, explained the forced/optional mismatch.
- Final manuscript build and all-page visual inspection completed; the closeout PDF hash is recorded in `VERIFICATION_REPORT.md`.
- Paired randomized compute-minus-availability mean intervals are `[0.0005693967,0.0009305890]` for development and `[0.0003632361,0.0007728586]` for internal held-aside; this within-model comparison does not establish external validity.
- Exact reproduction command: `python3 scripts/analyze_forced_sensor_bootstrap.py --config configs/pandora_frontier/forced_sensor_bootstrap_20261212.json --output results/pandora_frontier_20261212/forced_sensor_bootstrap_v2/summary.json`. A second run to `/tmp/finagentops_bootstrap_reproduced.json` had the identical SHA-256.

## 2026-12-12 — Revision 11: priced provisioning under shared risk

- Added a risk-aware priced-provisioning subsection and compact table, reporting deterministic and root-randomized policy classes separately and matching each to its own no-information baseline. Gross VOI is distinguished from inspection expenditure and net VOI.
- Added exact 8-subset decomposition results. The text reports the compute-pair increment over best singleton and the small deterministic network contribution; it explicitly states that the randomized full bundle equals the compute pair only on the tested synthetic grid.
- Replaced the claim that shared-chance provisioning remained untested. The manuscript now bounds exactness to the finite route/slot/list-priority earliest-slot action class and makes no practical or global-scheduling optimality claim.
- Rebuilt the 22-page PDF twice and visually inspected the complete page montage plus the new results page/table at full resolution. No new algorithmic superiority or calibrated cloud savings are claimed.

## 2026-12-13 — Submission manuscript

- Editorial freeze at 8b075f1. Final paper 5026fb7. No application code, observations, configurations or regression records changed.
- Rewrote the main narrative around certification under a shared service budget. Promoted the all-budget envelope, clarified its output-alphabet qualification and separated the operational policy from the lower bound.
- Reorganized the evidence into five evaluation questions. Retained the timing reversal, the shallow fallback comparator, negative results, counterexamples and original reproduction protocols. Redrew three vector figures from existing records.
- Nine main pages, one reference page and ten supplementary pages. See [final review](FINAL_MANUSCRIPT_REVIEW.md) for the file fingerprint, evidence checks and unresolved submission-policy question.

## 2026-12-13 — Abstract refinement

Integrated the proposed framing and verified 55.1% decrease in the mean lower-bound gap on the 41 feasible cases. Clarified the distinction between ideal probes and executable decisions. The PDF remains 9 + 1 + 10 pages.

## 2026-12-13 · Introduction

Focused the three contributions on envelope sharpness, interruption after feasibility and the symmetric binary probe case. Checked the rebuilt first page and verified unchanged text on pages 2–20. No research runs or algorithm changes.
