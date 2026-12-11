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
| `site_scaling_development_pilot/` | Development-only pilot for generalized infrastructure; not part of held-out findings. |
| `site_scaling_confirmatory/` | Locked 3/5/8/10/15/20/50-site experiment: 4,410 policy rows, run metadata, paired bootstrap summary, and scaling figure. |
| `runs/` | Recommended destination for future uniquely named experiments. |

Some directories have different CSV schemas because they belong to different project stages. Do not concatenate them without validating columns, objective definitions, and seeds. Each new run should have a unique directory and metadata recording parameters, seed, data revision, source revision, and environment. The earlier historical metadata may not contain all of those fields.
