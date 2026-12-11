# Research plan

## Objective
Determine whether paid infrastructure-state inspection improves hybrid-cloud DAG placement enough to justify its cost, and identify a defensible contribution beyond a Pandora's Box analogy. The saved simulator, trace reconstruction, and generated outputs are the evidence; the manuscript is a draft.

## Audit findings (2026-12-10)
- The active simulator is `integrated_experiment.py`; it enumerates all site mappings for three sites and DAGs of 3 or 5 tasks, routes handoffs over one of three physical topologies, and models independent three-state links.
- A workflow episode has fixed API charge, assignment-dependent compute charge, state-dependent egress/latency, a deadline miss penalty, a posterior chance constraint, and a nested posterior CVaR score. Inspections perfectly reveal current link state and incur a fixed USD charge, but inspection duration is absent.
- `exact_adaptive` is an exact DP only for expected inspection charge plus terminal *posterior* score under the finite independent-link model. It is not globally optimal for ex-ante CVaR of realized policy cost.
- The evaluated OAT collection is generated/synthetic, not production telemetry. Prices, compute normalization, link profiles, failure penalty, priors, and deadlines are scenario assumptions.
- Seed-6111 primary outputs and seed-6112 replication exist. The fresh seed-6111 rerun reproduced five core inspection-comparison policies (1,209 rows each) within 1e-12. A first rerun differed on 115/1,209 `greedy_taskwise` mappings. Sorting set-derived dependency edges fixed hash-seed nondeterminism; the final rerun differs from historical output on 82 mappings, and the saved result has no source revision. Paired workflow-clustered intervals include zero for adaptive policy cost differences; broad improvement is not supported.
- The preliminary TeX has unresolved TODOs about model details, DP, data/run counts, metrics, and references. It claims 806 runs per policy, which requires confirming whether this means 403 workflows x 2 state seeds.
- The root has user-modified and untracked inputs. Preserve them and all existing results.

## Ranked research gaps
| Rank | Gap | Scientific importance | Information gain | Cost |
|---|---|---:|---:|---:|
| 1 | Reproduction and manuscript/code/evidence reconciliation | Critical | Very high | Low/medium |
| 2 | Clarify objective mismatch: posterior nested CVaR vs ex-ante policy cost/risk; define what exact DP certifies | Critical | High | Medium |
| 3 | Proper held-out scenario and paired multi-seed test; distinguish model objective from realized sample outcomes | High | High | Medium |
| 4 | Novelty gate against stochastic optimization and information acquisition literature | High | High | Medium |
| 5 | Sensitivity regimes and break-even inspection prices, with locked cohort | High | High | Medium |
| 6 | Noisy/correlated/stale observations and inspection latency | Medium/high | High | High |
| 7 | Validate 50-site feasibility with exact small-instance gaps and broaden task/communication workload scale | High | High | Medium/high |
| 8 | CloudSim calibration validation and external price/network calibration | Medium | Medium | High; no paid cloud use |

## Hypotheses and success criteria
- H0 (reproduction): the primary implementation reproduces saved seed-6111 outputs to floating-point tolerance, with 15,717 episode rows and matching aggregate metrics.
- H1 (decision value): within stated assumptions, exact adaptive inspection weakly improves its *model expected inspection-charge plus terminal score* over stop-now; this is a Bellman invariant, not evidence of lower realized policy cost. Validate on exhaustive tiny instances and source logic.
- H2 (practical value): adaptive inspection produces a meaningful reduction in held-out total cost without unacceptable SLO degradation versus no-inspection and matched-count random. Predefine meaningful cost reduction as 1% of no-inspection mean and noninferiority margin for SLO rate as +1 percentage point; current two-seed evidence does not meet this bar.
- H3 (structure): value of inspection increases in regimes where uncertain links change the selected feasible placement, and decreases when inspection cost dominates gross VOI. Treat this as a development hypothesis; reserve held-out configurations.

## Protocol and budget
- First reproduce the existing primary run into a unique temporary directory and compare with the committed seed-6111 result. Do not overwrite raw outputs.
- Development cohort: existing synthetic OAT workflows, fixed explicitly logged seeds; do not repeatedly inspect the eventual held-out set for tuning.
- Held-out protocol for new work: preregister scenario/seed IDs before running a selected method; paired policy evaluation on identical workload and infrastructure state draws; cluster uncertainty by workflow.
- No paid cloud resources. Local simulation only. The initial scaling iteration is complete; do not add post-hoc tuned outcomes to its held-out cohort. Future parameter sweeps require a separately locked cohort and configuration.
- Relevant smoke checks and LaTeX compilation are permitted by the explicit handover request.

## First iteration sequence
1. Audit completed; preserve root inputs and user edits.
2. Seed-6111 rerun completed with core-policy match and a documented taskwise-baseline discrepancy.
3. DP objective audited and tiny complementarity instance exhaustively checked.
4. Initial closest-literature assessment completed; systematic 30–50 source review remains open and novelty uncleared.
5. Evidence/research records and both manuscript versions created; course version is 10 pages and extended version compiles to 11.
6. Next: resolve provenance, lock held-out scenarios, then assess switching/feasibility mechanisms. Report unfinished literature and visual inspection explicitly.

## Updated priorities after site-scaling result
1. Check coordinate-descent placement gaps against exhaustive search on every 3-site workload/selected small 5-site cases; add a large communication-intensive workload sample chosen independently of prior outcomes.
2. Expand and evaluate inspection candidates without tuning on the completed 15-workflow held-out cohort; log best gross VOI, net VOI, and placement/feasibility changes for each considered link.
3. Calibrate the synthetic site/link catalog against measured public-cloud prices and inter-region latency/bandwidth, with date-stamped provenance; retain uncertainty ranges and do not treat list prices as quotes.
4. Extend cluster/seed replication and include transfer-heavy cases where co-location is not automatically optimal. Preserve SLO and API/compute/egress cost decomposition.
5. Finish the systematic closest-work review and baseline source-provenance investigation before claiming novelty.
