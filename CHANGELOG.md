# Changelog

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
