# Corrected shared-chance EVPI and failure-penalty sensitivity

These are exact finite-world/placement audits on the selected three-site workload cohort. They are not provider measurements and do not calibrate the failure penalty. The pointwise-minimum certificate is valid only for the recorded latent states, actions, costs, and chance limit.

## Configuration

- Workflows: 5 per pattern, offset 10, 15 workflow clusters.
- Topologies: full mesh, hub-and-spoke, selective peering (45 paired workflow/topology cases per penalty).
- Sites: first three entries of `configs/site_catalog.csv`.
- State and placement optimization: exact enumeration; coordinate descent comparison uses one configured round.
- Risk weight 0.5, CVaR alpha 0.9, ex-ante chance limit 0.10, inspection fee `$0.0005`.
- Penalties: `$0`, `$0.05`, `$0.50`, `$5`; sensitivity values are synthetic except the `$0.05` historical model input, which itself lacks external calibration.
- Inspection fee: `$0.0005` per modeled inspection; this scenario parameter is also not an externally measured service price.
- Cluster bootstrap: 2,000 draws, seed 7331. `penalty_sensitivity.csv` reuses the same sampled workflow-cluster indices across all penalty levels for paired deltas and EVPI intervals.
- CPU-only; no GPU or cloud execution.

Each penalty directory contains exact instance and candidate CSVs plus metadata with command, source revision/dirty status, source hashes, workflow/catalog input hashes, configuration, and runtime. The sensitivity CSV and its metadata contain hashes of all instance files and analysis sources.

## Reproduction

```bash
for penalty in 0.00 0.05 0.50 5.00; do
  label=${penalty//./p}
  PYTHONPATH=src python3 src/finagentops/evaluation/audit_scalable_model.py \
    --workflows-per-pattern 5 --workflow-offset 10 --coordinate-rounds 1 \
    --bootstrap-samples 2000 --bootstrap-seed 7331 \
    --failure-penalty-usd "$penalty" \
    --output-dir "results/chance_certificate_v4_20261211/penalty_${label}"
done
PYTHONPATH=src python3 scripts/analyze_failure_penalty_sensitivity.py \
  --input-root results/chance_certificate_v4_20261211 \
  --output results/chance_certificate_v4_20261211/penalty_sensitivity.csv
PYTHONPATH=src python3 scripts/plot_evpi_penalty_sensitivity.py \
  --input results/chance_certificate_v4_20261211/penalty_sensitivity.csv \
  --output-prefix results/chance_certificate_v4_20261211/penalty_sensitivity_plot
```

The pointwise state-cost minimum satisfies the shared 0.10 chance limit in all 45 cases at each penalty, and the no-information mean-cost policy is feasible. Consequently, in these finite cost tables, the feasible pointwise lower bound is an all-information expected-cost bound, including noisy/randomized policies over the same state/action table. Recompute this certificate for any changed compute model, action set, or cost table. It does not establish risk-aware/CVaR policy EVPI or recurring-policy value.

`penalty_sensitivity_plot.pdf` and `.svg` visualize the cluster-bootstrap intervals against the single-execution inspection fee. The points at penalties $0, $0.50, and $5 are uncalibrated sensitivity scenarios; the $0.05 input is the historical simulator setting but is also not externally calibrated.

