# Corrected 3–50-site experiment

This is the rerun of `configs/site_scaling.json` after the 2026-12-11 simulator audit. It uses the same held-out workflows, two seeds, 32 Monte Carlo scenarios, 3/5/8/10/15/20/50 site prefixes, three topologies, three hash-ranked inspection candidates, and $0.0005 per-link fee as the original run. The old output remains preserved at `../site_scaling_confirmatory/` and must not be used for correctness-sensitive claims.

## Files

- `episodes.csv`: 4,410 policy outcomes with model/realized expenditure decomposition, predicted/realized SLO outcomes, timing, optimizer counts, and inspection decisions.
- `candidate_diagnostics.csv`: 1,830 candidate-step records with current and expected posterior scores, gross/net VOI, placement-switch probability, and acceptance status. No action was accepted, so each record is a first-step evaluation with no conditioning observation.
- `summary.csv`: 147 paired summaries, including 2,000 workflow-cluster bootstrap replicates per summary (seed 7331).
- `site_scaling.svg`: cost and planning-time figure generated from the summary.
- `metadata.json`: command, revision, environment, workload cohort, parameters, and runtime.

## Reproduction

```bash
python3 scalable_experiment.py --config configs/site_scaling.json
python3 analyze_scaling.py results/site_scaling_corrected_20261211 \
  --output results/site_scaling_corrected_20261211/summary.csv \
  --bootstrap-samples 2000 --seed 7331
python3 plot_scaling.py results/site_scaling_corrected_20261211/summary.csv \
  --output results/site_scaling_corrected_20261211/site_scaling.svg
```

All inputs remain synthetic; this is not a provider benchmark. The placement optimizer is approximate above small exact cases, and adaptive VOI inspects only three candidate links.

## Interpretation limitations added after independent review

The site prefixes contain a fastest and lowest-effective-compute-cost site (`s01` through 10 sites, `s11` thereafter), with tied-best availability. With unlimited site capacity, that makes co-location dominant and suppresses modeled network use; the null VOI is not a clean test of site-count scaling or the candidate screen. The 15-workflow sample includes one domain per pattern, and 32 unweighted worlds have only about a 1.6% chance of observing a site with availability 0.9995 down in any given sample. In addition, `STATE_AVAILABILITY` is declared but unused by this simulator. Do not use these outputs to claim solver-quality or general infrastructure conclusions. See [the independent review disposition](../../research/collaboration/reviews/COLLAB-01_DISPOSITION.md) and [the full Antigravity response](../../research/collaboration/reviews/agy_COLLAB-01_20261211T053849Z.md).

**Measurement caveat:** A fresh review found that placement solver instances and their memoized evaluations were shared across policies in this historical run. Therefore `policy_search_seconds` and `optimizer_score_calls` are not valid for cross-policy computational comparisons. Cost, SLO, and placement outcomes are unaffected by this cache contamination; regenerate timing results before making runtime claims.
