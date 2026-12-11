# INTEG-01 Antigravity review disposition

- **Review:** `agy_INTEG-01_20261211T153903Z.md`
- **Agent / provenance:** Google Antigravity CLI 1.5.28; authenticated; 2026-12-11 15:39:03–15:47:59 UTC; reviewed dirty working tree based on `337b2ace32dc2ceabed06e3ce41e75249f38e44b`; read-only, plan mode, no commands/tests, no independent reproduction.
- **Disposition date:** 2026-12-11 before the noon ET experimental cutoff.

## Accepted findings and disposition

1. **C1, frozen manifest/provenance:** Accepted. T1040's manifest had run-only IDs and did not capture dirty-tree source hashes. The T1055 corrected run was generated after the new manifest fields were added: it contains unambiguous domain/run pairs, input/config hashes, `working_tree_dirty=true`, and implementation/generator hashes. Its downstream randomized-chance, switch-probability, and horizon-one files are in the same directory. T1040 remains preserved and explicitly superseded for risk/SLO outputs.
2. **C2, infinite single-GPU concurrency:** Accepted as a material correctness defect. The initial event timing let parallel DAG tasks consume isolated single-GPU throughput simultaneously. The corrected evaluator uses an event scheduler, an FCFS single-GPU server for all locally routed tasks, parallel API service, DAG readiness after all parents, and a trace-service-DAG critical-path deadline. Regression tests now cover co-located sequential tasks, parallel GPU serialization/deadline violation, fork-join GPU serialization, and mixed API-to-GPU precedence. The corrected 864-outcome base replay is T1055; old SLO/chance outputs must not be cited.
3. **C3, outage/congestion semantics:** Accepted as a limitation, not patched with a fabricated penalty. Unavailable GPU routes instantly fail over to API, so all route actions coincide in that state and outage information has zero modeled decision value. Congestion is represented as slower local service without automatic failover. This is an idealized policy assumption; no operational availability-inspection conclusion follows.
4. **C4, billing, deadline, and cost decomposition:** Accepted. The L4 hourly-price-to-GPU-second mapping remains only an uncalibrated marginal-cost proxy, and congestion changes this proxy. The output now separates API charges, GPU proxy expenditure, fixed provisioning, network, inspection, and SLO-penalty columns (the latter three are explicitly zero/unmodeled in this iteration). Deadline is now derived from the API service critical path rather than wall-clock inter-step gaps. These changes clarify, but do not empirically validate, the economic model.
5. **C5, risk-aware baselines and switch labels:** Accepted. Risk-neutral and deterministic shared-chance route-switch probabilities now have separate fields. The generator reports whether pointwise cost-minimum recourse is chance-feasible. Exact randomized no-information/noisy/full-state LP values were computed from corrected matrices in `randomized_shared_chance_policies.json`; information ordering held on all 12 fixed cases. Pointwise minimum recourse is infeasible in 2/12 cases, so deterministic full-state values are not universal bounds there; randomized full-state policy provides the comparable upper-information class.
6. **C6, eligibility and coverage:** Accepted. The inaccurate “evenly spaced ranks” description was replaced with the actual deterministic round-robin selector. GPU-ineligible requests now have API-only route choices instead of crashing or silently using an incompatible endpoint. Tests cover context pruning, cost decomposition, stable/unstable M/G/1 background queue, deadline misses, mixed routing and DAG shapes. The full suite passes 91 tests.

## Verified disposition checks

- Base generation: `python3 scripts/generate_workload_economic_instances.py` -> 12 workflows, 864 route/state evaluations.
- Derived exact checks: `python3 scripts/analyze_generated_chance_policies.py --result-dir results/integrated_economics_corrected_20261211T1055` -> 12 randomized LP information-order cases passed; max noisy-policy violation = 0.10. `check_integrated_dp_crosscheck.py` and `analyze_matrix_switch_probability.py` ran on the same corrected directory.
- Regression suite: `PYTHONPATH=src python3 -m pytest -q` -> 91 passed; `python3 -m compileall -q src scripts tests` and `git diff --check` passed.
- Reproduced by Codex after the review; these are not Antigravity-run checks. The predeclared cost-only nine-cell sensitivity was not rerun because its cost objective uses a zero-arrival summed GPU-service proxy unchanged by internal service ordering. Its deadline/SLO metrics are not used.

## Remaining concerns

- The API and local model are not quality-equivalent; the local revision, throughput rates, state prior, observation likelihood, deadline factor and inspection fee are synthetic or unpinned.
- GPU-hour cost is converted to a per-request GPU-second proxy; it does not represent actual reserved-instance billing or co-tenant cost allocation. Positive EVPI is driven by the synthetic throughput-dependent proxy costs and does not establish real savings.
- Outage detection/fallback delay, network transfer costs, cross-workflow capacity, GPU batching/KV-cache, model cold starts, provisioning decisions, recurring state transitions, and calibrated risk costs remain unmodeled.
- The 12 workflows are a deterministic small development selection; no confidence intervals, statistical generalization, or held-out confirmation are supported.
- AGY's review was static and explicitly did not execute or reproduce results. The fixes were independently checked by Codex source review, regression tests, finite exact oracle calls, and generated artifacts; a second AGY invocation was not made.

**Conclusion:** Accept the findings and the corrective code/test changes within the registered pre-noon budget amendment. Treat the first base chance/SLO results as superseded. The integrated prototype is a verified small mathematical/software bridge under its explicit scenario semantics, not a calibrated economic result or a novelty claim.
