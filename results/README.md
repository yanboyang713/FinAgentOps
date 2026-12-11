# Experimental results catalog

Existing result directories are preserved as historical artifacts. CSV, JSON, and SVG files inside each run directory are the authoritative generated outputs; manuscript tables and poster summaries should be traced back to those files.

| Directory | Role |
|---|---|
| `open_agent_traces/` | Reconstructed 403-workflow dataset and conformance audit. |
| `exact_adaptive/`, `exact_adaptive_seed6112/` | Primary two-seed 15,717-row runs, paired comparison, and historical adaptive figure. |
| `reproduction_seed6111_20261210/` | Pre-reorganization seed-6111 reproduction and its comparison manifest. |
| `restructure_reproduction_seed6111_20261210/` | Seed-6111 reproduction through the reorganized package entry point; created during the repository cleanup. |
| `integrated_oat*` | Earlier OAT baseline, pilot, and payload stress runs. |
| `inspection_cost*` | Inspection-price pilot and balanced sensitivity conditions. |
| `multiseed_*` | Earlier risk-weight and inspection-condition experiments with different output schemas. |
| `chance_only/`, `risk_aware/` | Early separated objective-condition results. |
| `cloudsim_fullmesh/` | Standalone Java simulation prototype output. |
| `poster/` | Newly regenerated poster-specific tables and figure; the source poster assets remain under `docs/poster/`. |
| `site_scaling_development_pilot/` | Preserved development pilot; invalidated after 2026-12-11 timing, failed-task cost, and CVaR corrections. See its `INVALIDATED.md`. |
| `site_scaling_confirmatory/` | Preserved first 3/5/8/10/15/20/50-site run; invalidated after the same simulator corrections. See its `INVALIDATED.md`. |
| `site_scaling_corrected_20261211/` | Corrected 4,410-row site-count rerun with per-candidate gross/net VOI diagnostics, paired summaries, metadata, and figure. |
| `correctness_evpi_heldout_audit_20261211/` | Exact three-site finite-state and finite-placement audit: EVPI, 105 link candidates, and 15-workflow cluster bootstrap summary. |
| `correctness_evpi_audit/` | Preliminary three-workflow exact audit; superseded by the 15-workflow held-out audit. |
| `corrected_reference_smoke_20261211/` | Small post-fix regression run on the three-site reference across three topologies and two seeds. |
| `runs/` | Recommended destination for future uniquely named experiments. |

## Interpretation note from independent review

`site_scaling_corrected_20261211/` is corrected for the specific precedence, blocked-task node charging, and fractional-CVaR defects, but is not a fully validated economic model. Its synthetic site prefixes include a fastest/lowest-effective-compute-cost co-location site and have no capacity/queueing; the selected 15-workflow audit has one domain per pattern; and the 32-world Monte Carlo has poor resolution for 0.0005 site-outage probabilities. The exact EVPI audit's full-state risk-score figure is not cost savings: 82% is conditional-CVaR premium reduction, while expected-cost recourse saving is about $0.000019 per workflow. Read `research/collaboration/reviews/COLLAB-01_DISPOSITION.md` before interpreting these runs as evidence about a broader hybrid-cloud system.

Some directories have different CSV schemas because they belong to different project stages. Do not concatenate them without validating columns, objective definitions, and seeds. Each new run should have a unique directory and metadata recording parameters, seed, data revision, source revision, and environment. The earlier historical metadata may not contain all of those fields.
