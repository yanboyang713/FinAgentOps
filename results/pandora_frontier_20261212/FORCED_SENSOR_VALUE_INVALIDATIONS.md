# Forced-sensor diagnostic artifact status

This note preserves the history of the H=1 forced-sensor analysis and identifies which outputs may be used.

## Invalid outputs

- `forced_sensor_value_h1_dev_v1/results.json`: invalid because forced policies were filtered from a global Pareto frontier, where no-inspection policies could dominate and remove them.
- `forced_sensor_value_h1_dev_v2/` through `forced_sensor_value_h1_dev_v5/`: direct enumeration was added, but the fee was subtracted from the operating cost and then mishandled when constructing reported total, gross, and net VOI. Do not use their economic summaries.
- `sensor_value_confirmation_v1/results.json`: same fee-accounting defect. Its workflow IDs are exposed and excluded from the corrected held-aside cohort.
- `forced_sensor_value_h1_dev_v6/`: uses the corrected fee ledger and its economic summaries are valid; it is retained but superseded by v7, which records complete fallback provenance and is the authoritative development artifact.
- `forced_sensor_value_exposed_reanalysis_v1/`: runner exited before writing results because the early config omitted optional interpretation metadata; no result was produced.

All files above are retained as historical execution evidence. They do not support claims or figures.

## Corrected outputs

- Development cohort: `forced_sensor_value_h1_dev_v7/results.json`.
- Corrected, previously exposed cohort reanalysis (not confirmatory): `forced_sensor_value_exposed_reanalysis_v2/results.json`.
- Internal held-aside cohort selected and configured before execution: `sensor_value_confirmation_corrected_v1/results.json`.

The corrected ledger defines `gross = same-class no-signal operating cost - forced-signal operating cost`, `total = forced-signal operating cost + one inspection fee`, and `net = gross - one inspection fee`. The optional no-inspection policy remains available separately. Exact action-map enumeration and the general one-sensor shared-chance frontier agree on all 48 corrected sensor/workflow pairs with maximum absolute cost/risk discrepancy `1.39e-17`. `tests/test_forced_sensor_value.py` checks solver equivalence and fee accounting.

The values remain synthetic scenario calculations on generated OAT workflow DAGs. The held-aside IDs are from the same source corpus and do not constitute external cloud confirmation.
