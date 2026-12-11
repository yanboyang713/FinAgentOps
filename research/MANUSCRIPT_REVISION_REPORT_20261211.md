# Manuscript revision report — 2026-12-11

## Status

The noon ET research cutoff is fixed at local checkpoint `928737f01cf01d8e8a806d093ea4bdf5cd1965c5` (starting revision `337b2ace32dc2ceabed06e3ce41e75249f38e44b`). No experiment, algorithm, or simulation-model work is being performed after that point. This report records manuscript-only changes. The course source hash at transition is `5843a669c1a1e2e57c0cff8fc168f4f3107a959debfb6f7241a0876169908a86`. The user later authorized evidence-alignment edits to the course manuscript under D-035; retain the ten-page limit and record its final hash and compiled page count.

## Intended narrative and structural decisions

- Recast the extended paper as a research study of when infrastructure inspection can improve the economic placement of DAG-based agent workflows, with expected cost and shared ex-ante chance constraints explicit.
- State the scope accurately: the central empirical evidence is the synthetic network-only placement/inspection study and exact finite-state audit. The trace-to-inference economics bridge is a separately reported, software-tested but uncalibrated prototype.
- Treat the certified full-information cost gap, exact signal analysis, and limitations as the central finding. The result is a qualified negative finding for the tested network model, not evidence that FinAgentOps provides deployment savings.
- Keep standard Pandora's Box, POMDP/alpha-vector, Bellman, Blackwell, CVaR, and chance-constrained methods as foundations or benchmarks, not novelty claims.
- Remove or relocate research diary detail, incomplete proposals, solver microbenchmarks without relevance to the main question, and equations not used by evaluated methods. Retain mathematically useful counterexamples and proofs in a focused theory section/appendix.
- Preserve every historical result directory; cite only the latest validated result version and identify superseded files where necessary.
- The user's post-cutoff steering permits edits to the 10-page course manuscript. Its title, abstract, contribution statement, and conclusion are being aligned with the new title and the exact network/EVPI interpretation; the length constraint remains.

## Established findings to retain

1. Corrected simulator paths have regression coverage for DAG precedence, failure and cost paths, fractional-tail CVaR, exact finite enumeration, posterior conditioning, and information evaluation. This is path-level correctness evidence, not a proof of all simulator semantics.
2. In the audited finite network cohort, exact shared-budget expected-cost gross VOI is zero for all 105 link signals and all-link revelation; the default-penalty EVPI is below the modeled fee, conditional on the stated cost/violation table. Dominant-site/capacity assumptions constrain interpretation.
3. The 3–50-site experiment does not identify site-count causality; the catalog is co-location-favoring and the larger search uses approximate placement search.
4. Recurring-state DP and information-theoretic examples are exact only for their declared synthetic mathematical models; not workload or cloud findings.
5. INTEG-01 constructs workflow-level cost/violation matrices and feeds exact information oracles. Its GPU profile, state probabilities, likelihoods, deadline multiplier, GPU-second billing conversion and inspection fee are synthetic/unmatched; the OAT API traces are not quality-equivalent to Llama 3.1 8B. No workload-level empirical compute EVPI is established.

## Claims to remove or weaken

- Any claim of general economic savings, policy superiority, deployment validation, or global/approximation optimality.
- Any identification of branchwise posterior CVaR/score reduction with policy-level EVPI.
- Any causal assertion that API charges, the three-site limit, or inspection candidate screening alone caused low VOI.
- Any claim that public benchmark data calibrates or independently validates the integrated GPU simulator.
- Any novelty or priority statement based only on shared-state/DAG/chance-constraint differences; closest-work overlap with CICS, M-PoI, LLMSched and Herschel remains substantial.

## Literature verification

Bounded checks against primary SIAM, Springer, IEEE, MLCommons, MLSys, and arXiv records confirmed metadata/abstract scope for CICS (SODA 2026), Markovian Price of Information (IPCO 2019), LLMSched (ICDCS 2025), Herschel (2026 preprint), MLPerf Inference 5.1, and Vidur (MLSys 2024). LLMSched was corrected from preprint-only to peer-reviewed status in the manuscript/literature matrix. Other citations are retained only when already source-verified in project records; uncertain peripheral references were omitted or qualified.

## Substantive corrections made during manuscript review

- Reorganized the extended paper into the requested seven main sections, with proofs/auxiliary model details and artifact provenance in appendices. Its central claim is now a conditional negative finding and a reproducible integration artifact, not a deployed orchestration system or new general algorithm.
- Separated full-infrastructure EVPI from network-only link-signal value. The former reveals site availability as well as links; the latter reveals links only. The certified $0.0000191 result must not be described as link-inspection VOI.
- Recomputed the 12-workflow trace-to-cost table directly from the frozen corrected artifact. Corrected risk-neutral means are $0.008505 (no information), $0.008495 (noisy observation), and $0.007799 (full state). Shared-chance deterministic/randomized results remain separately labeled.
- Added the existing penalty sensitivity vector graphic, without generating new data.
- Updated the course paper's title/abstract/contributions/conclusion to incorporate the exact network result and preserve the distinction between link-only signals and full-state EVPI.

## Review and dispositions

- Antigravity's INTEG-01 review concerned the simulator/integration, not the manuscript. It identified one-GPU concurrency, action feasibility, switch labels, cost ledgers, chance-policy comparability, and provenance. Codex dispositions and the corrected run are recorded in `research/collaboration/reviews/INTEG-01_DISPOSITION.md`.
- A section-specific static manuscript review was submitted through `scripts/delegate_review.py` as task `MANUSCRIPT-01-SECTION-01` (Antigravity CLI 1.5.28; base commit `928737f01cf01d8e8a806d093ea4bdf5cd1965c5`; dirty manuscript working tree). The CLI produced no valid response and exited 143 after repeated errors writing conversation state under the sandbox's read-only `/home/yanboyang713/.gemini/antigravity-cli/` directory. This was not an authentication denial. The diagnostic and status are recorded in `research/collaboration/reviews/agy_MANUSCRIPT-01-SECTION-01_20261211T171745Z.md`; no workaround or second attempt was made. Thus, no Antigravity manuscript findings or dispositions are claimed. A whole-paper review remains outstanding.

## Verification and outstanding work

- Research checkpoint validation before cutoff: 91 tests passed; compileall and `git diff --check` passed.
- After manuscript revision: the extended paper compiles to 10 pages and the course paper to 10 pages. Citation/reference resolution and LaTeX box-warning scans pass. The extended PDF was visually inspected on title/abstract, theory, main results, inference economics, figure/discussion, and references pages. Visual inspection caught a printed `bottomrule` in Table 1; it was fixed and rechecked. Final source/PDF hashes and local checkpoint status are recorded at closeout below.
- Antigravity review is blocked by the CLI's inability to persist state in the read-only user-home directory. The author/research team should obtain independent human or CLI review in a writable authorized environment; until then the manuscript has no independent manuscript review. Deferred future work includes every experiment that would be needed to resolve the limitations above; no post-cutoff experiments were run.

## Final manuscript artifacts

- Extended paper: 10-page PDF at `manuscripts/extended/extended-paper.pdf`; source SHA-256 `20c545787f2173b9efb7fb61151e4bbea4320b3af118111c670bcc6295aa7ae3`; PDF SHA-256 `3fd83956d7d7b30c511e0758a3c1452973fbb3b906218fafbe6a9c6512638efd`.
- Course paper: 10-page PDF at `manuscripts/course/course-paper.pdf`; source SHA-256 `992e0d981ae674b8fa0382535ad084af31cd483bdeea5ac76855f5d97dd0aad4`; PDF SHA-256 `69064b8183d290e56fc0d1cf12631827d0a890073f75bfe77dfbf7d6fe987914`.
- Both PDFs were built with `latexmk -g -pdf -interaction=nonstopmode -halt-on-error` into `/tmp` and then copied to the manuscript tree. Extended output contains 31 bibliography entries and the existing penalty-sensitivity figure. The PDF review is a layout check, not evidence validation beyond the frozen artifacts.
- Evidence-to-table/figure paths are indexed in `research/CLAIM_EVIDENCE_MATRIX.md`. The scientific evidence freeze remains `928737f01cf01d8e8a806d093ea4bdf5cd1965c5`; the subsequent manuscript-only changes are checkpointed locally in commit `781ef49` and were not pushed.
- Deferred for future research: quality-matched serving calibration, workload-level compute EVPI, resource-constrained concurrent inference, network/compute joint inspection, recurrence with expiry on generated workload matrices, and held-out confirmation.


## Revision 2 — single-paper consolidation and algorithmic objective correction

This section supersedes Revision 1's status on an actively maintained course manuscript. At the author's direction, `manuscripts/extended/extended-paper.tex` is now the sole primary paper. The prior course source, compiled PDF, and LaTeX build artifacts were moved to `manuscripts/archive/course-submission-2026/`; the original remains recoverable through Git history. The archive is historical, not an actively maintained second version. The intended end contribution is a novel mathematical algorithm with demonstrated improvements; the current paper does not claim to deliver that algorithm.

### Research freeze and verified evidence

- All changes after the cutoff checkpoint `928737f` are manuscript, bibliography, figures, research-record, README, and archive operations. No experiments, algorithms, simulation models, parameters, or experimental outputs were changed. The roadmap explicitly remains blocked pending the owner's authorization to resume experiments.
- Re-read `results/chance_certificate_v4_20261211/penalty_0p05/instances.csv`: 45 rows, all 45 certificates pass; certified full-state EVPI minimum is `$0.000015600977`, maximum `$0.000022757271`. Every audited value is below the modeled `$0.0005` inspection fee.
- Re-read the 12 integrated development JSON records. Mean risk-neutral gross/net noisy VOI are `$0.0000102151/−$0.0004897849`, positive net in `0/12`; deterministic shared-chance means are `$0.0038468758/$0.0033468758`, positive net in `11/12`; randomized shared-chance means are `$0.0012706449/$0.0007706449`, positive net in `11/12`. Each row uses its own no-signal baseline. All are exact on synthetic/uncalibrated scenario matrices, not measured or calibrated cloud savings.
- Failure-penalty text is corrected: at `$0.50`, mean EVPI `$0.0002439726` is below the fee; only the `$5.00` sensitivity (`$0.0024928476`) exceeds it.
- The paper now labels the legacy posterior risk-score greedy/DP, the corrected scalable expected-operating-cost inspection gate with risk-based placement, and exact deterministic/randomized shared ex-ante chance-constrained cost oracles separately. It uses `C_0,C_PI` for unconstrained risk-neutral cost and `V_0^{ε,χ},V_s^{ε,χ}` for chance-constrained policy values.

### Manuscript and literature changes

- Reframed the narrative around three evidence-supported insights: uncertainty alone does not imply valuable information; posterior risk-score reduction is not expected monetary saving; shared service constraints and admitted contingent policies change information value. The results are motivation and validated foundation for the planned algorithm, not the final central algorithmic contribution.
- Added a conceptual scope diagram distinguishing evaluated finite components from proposed research; retained the existing penalty-sensitivity figure and scaling table; added a gross/net VOI table traced to the frozen JSON artifacts.
- Added a compact closest-work table and source-verified metadata/scope for CICS, M-PoI, LLMSched, Herschel, HCOC, CherryPick, and constrained POMDPs. Novelty remains unresolved, with CICS and constrained POMDPs principal risks. No standard DP/POMDP or Pandora's Box machinery is claimed as novel.
- Created `research/ALGORITHMIC_RESEARCH_ROADMAP.md`, prioritizing one candidate: shared-state, risk-budgeted, non-myopic receding-horizon placement and inspection, with decision-aware screening as a possible component. The exact risk-budget recurrence, safe screening result, novelty, and performance advantage remain hypotheses. Strong baselines, falsifiable hypotheses, gates, metrics, stop rules, and no-experiment-until-authorization status are specified.

### Review and validation

- Antigravity was not invoked because its CLI conversation-state location is known to be non-writable in this environment; a prior attempt failed to persist state. No permission workaround or retry was made. The blocker and review handoff are recorded in `research/collaboration/reviews/agy_MANUSCRIPT-02_REVIEW_BLOCKED_20261211.md` and `research/collaboration/handoffs/MANUSCRIPT-02_review_request.md`. Independent review remains outstanding.
- The primary PDF compiled successfully in three pdfLaTeX passes to 12 pages. Final log has resolved citations/references and no overfull or underfull box warnings in the final run. All pages were checked in a contact sheet and key scope, results, figure, and reference pages at readable scale. A page-break split in the VOI discussion was corrected and rechecked.
- The archived course PDF/source remain the historical revision-1 artifacts and were not rebuilt; their known duplicate sentence is retained only in the archive. Useful evidence and formulations have been consolidated into the primary manuscript.
- No full software/experiment suite was rerun because the research implementation is frozen; pre-cutoff verification remains the applicable software evidence. `git diff --check`, direct artifact audit, citation-key checks, and final PDF checks are part of revision-2 closeout.

Final primary artifacts: `manuscripts/extended/extended-paper.tex` SHA-256 `f87ec35f9875c0dfbbd4b3296db4e8f7819aa13eba77acea76828f05f39432d1`; `manuscripts/extended/extended-paper.pdf` SHA-256 `814445628c57d05c4f991e8828644e8c7877e425557a58f898424a76f87a406f`. The PDF is 12 letter pages. A local manuscript-only revision-2 Git checkpoint follows the validation recorded here; the evidence cutoff remains `928737f`.
