# Changelog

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
