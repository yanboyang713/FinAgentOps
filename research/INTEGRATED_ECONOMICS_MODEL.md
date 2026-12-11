# INTEG-01: trace-derived workflow economics and information matrices

**Status at 2026-12-11 10:56 ET:** bounded development prototype and exploratory CPU analysis, corrected once following Antigravity's static review. The bridge is not calibrated GPU serving, not a quality-controlled API/local comparison, and not a validated end-to-end orchestration system. No held-out workflow records were used.

## Question and falsifiable expectation

Can the repository generate cost and deadline-violation matrices from actual workflow DAGs, token/API ledgers, an explicit inference endpoint profile, and infrastructure states, then feed those matrices to the existing exact value-of-information solvers? Information has value only where conditional state outcomes alter an optimal action or its feasibility. If not, the exact value must be zero.

## Inputs and evidence classes

- **Trace-derived:** OAT workflow node roles, input/output token counts, observed per-node API charges and service times, dependency edges, and workflow timestamps in `results/open_agent_traces/workflows.jsonl`.
- **Locked exclusion:** the 15 `(domain, run_id)` holdouts listed in `results/site_scaling_corrected_20261211/metadata.json` were used only to exclude those rows. The 388 remaining traces are the development population.
- **Selected sample:** a deterministic round-robin selection over pattern/domain groups, capped at 12 workflows and five nodes each. It is exploratory and is not a random or statistically representative sample. Eighteen otherwise eligible development workflows containing at least one zero-output node were excluded because the inference request abstraction requires positive output-token count; such nodes may represent non-generation/tool operations and need a separate model.
- **Synthetic scenario:** Llama 3.1 8B FP8 identity with unpinned revision, L4 memory and hourly-price inputs, prefill/decode rates 6,000/40 tokens/s, a 1.15× service-critical-path deadline, nominal/congested/unavailable state prior `(0.80, 0.15, 0.05)`, and the declared noisy observation matrix in `configs/integrated_economics/development.json`. The throughput rates, state probabilities, observation likelihoods, deadline multiplier and inspection fee are not measured or calibrated. The API trace's GPT-4o/Claude mixture is not quality-equivalent to this local model.
- **Billing proxy:** the L4 hourly list-price input is divided by 3,600 and multiplied by modeled GPU request service time. This is an equivalent marginal GPU-second proxy, not a statement about actual provider billing. Matrices report API expenditure, GPU-second proxy expenditure, fixed provisioning (=0), network transfer (=0), information charge (=0 before policy fees), and SLO penalty (=0); violations enter the shared chance constraint separately. An unavailable/unstable GPU route fails over instantly to API and charges that request only. This ideal fallback makes the `unavailable` state economically indistinguishable across route actions; it does not model outage detection or establish availability-inspection value.
- **Not modeled in this iteration:** cross-workflow shared GPU capacity, network transfer/route prices, provisioning rent, measured GPU queue distributions, continuous batching/KV-cache behavior, GPU spot interruption, endpoint cold starts, and any cross-model quality constraint. Within a workflow, the local endpoint is one FCFS GPU server; API tasks have unlimited parallel capacity. Optional background waiting uses an M/G/1 approximation based on the finite selected-request service mix and Poisson arrivals; sibling DAG arrivals are handled by the event scheduler, but cross-workflow contention is not. The declared run sets background arrival rate to zero.

## Formulation implemented

For a workflow with nodes `V`, the action assigns each GPU-compatible node to API or GPU, so there are at most `2^5=32` route actions. A latent compute state `z` specifies GPU availability and a throughput multiplier. For local inference, compute service is `t_TTFT + x_i/p_z + (y_i-1)/d_z`; the optional M/G/1 background wait is added to latency but excluded from GPU-second proxy billing. API routes use observed node service duration and API charge. GPU-ineligible requests are pruned from the GPU action set.

The evaluator event-schedules API tasks in parallel and local tasks on one FCFS GPU server. Task readiness still requires all DAG parents to complete, including when parent and child are co-located. The API baseline critical path is `B = max_i C_i^API`, where each node uses its observed service time and the trace DAG dependencies. The scenario deadline is `D = deadline_factor * B`; this intentionally excludes trace inter-step gaps and omitted network/orchestration delays. Each matrix row contains cost components; the operational objective is their sum. The violation indicator is `R(a,z) = 1{makespan(a,z) > D}`. No network term is modeled, so actions are endpoint routes, not multi-site placements.

Risk-neutral no-information, perfect-state, and noisy-observation costs are computed exactly by `exact_information_values`. Risk-aware policies use one shared ex-ante limit \(\epsilon=0.10\), with both deterministic frontier and randomized finite-policy LP oracles applied to the generated matrices. The one-epoch belief-DP interface was cross-checked on a generated workload matrix with identity state transition; dynamic multi-epoch information persistence was not run on this workload bridge.

## Reproduction and artifacts

```bash
python3 scripts/generate_workload_economic_instances.py --output-dir results/integrated_economics_reproduction
python3 scripts/run_workload_economic_sensitivity.py --output-dir results/integrated_economics_sensitivity_reproduction
python3 scripts/check_integrated_dp_crosscheck.py --result-dir results/integrated_economics_reproduction
python3 scripts/analyze_generated_chance_policies.py --result-dir results/integrated_economics_reproduction
python3 scripts/analyze_matrix_switch_probability.py --result-dir results/integrated_economics_reproduction
PYTHONPATH=src python3 -m pytest -q
```

The corrected primary output is `results/integrated_economics_corrected_20261211T1055/`; the predeclared **cost-only** parameter grid is `results/integrated_economics_sensitivity_20261211T1045/`. Old T1040 matrices and their chance-constrained/SLO outputs are superseded because local GPU work was not serialized; their risk-neutral cost rows remain a historical proxy calculation. T1028 preserves an initial failed zero-output schema attempt; T1035 preserves an intermediate run with ambiguous identifiers. The corrected manifest records selected `(domain, run_id)` pairs, hashes and dirty-tree status. The initial commit was `337b2ace32dc2ceabed06e3ce41e75249f38e44b`.

## Exploratory results (no confidence intervals)

The corrected base run exhaustively evaluated 864 route/state combinations across 12 workflows. The previously completed nine-cell grid evaluated additive expected costs only for the same 12 workflows and three compute states, using 7,776 more route/state cases; it does not report SLO outcomes and remains valid for those summed service-time cost proxies at zero background arrival rate. The cumulative hard cap was amended to 11,500 only to permit this one <=864-case correctness replay after code review. These exact results are descriptive for a deterministic small development selection only.

- Unconstrained expected-cost EVPI averaged **$0.000706 per workflow** (range $0.000051–$0.001531); because the corrected event scheduler changes timing, not the zero-arrival sum of per-request GPU service costs, these expected-cost values match the old base. For the configured noisy signal, gross VOI averaged **$0.0000102** (range $0–$0.0000385); at the synthetic **$0.0005** fee, mean net value is **−$0.000490**. Risk-neutral route switching averages **0.102**; corrected deterministic shared-chance route switching averages **0.692**. The separate `risk_neutral_placement_switch_probability` and `shared_chance_deterministic_placement_switch_probability` fields avoid conflating these objectives.
- With the corrected single-GPU scheduler, deterministic shared-chance mean no-info / noisy-signal / deterministic full-state costs are **$0.012563 / $0.008716 / $0.007807** in proxy units. Mean noisy gross policy gain is $0.003847. The pointwise cost-minimum recourse violates the 0.10 chance limit in **2 of 12** cases (risk .15), so deterministic full-state recourse is **not** a universal upper bound for noisy deterministic policies on all these cases. The randomized shared-chance LP yields mean no-info / noisy-signal / randomized full-state costs **$0.009857 / $0.008587 / $0.007802**, mean noisy gross gain **$0.001271**, and maximum noisy-policy violation probability **0.10**. The randomized information ordering held on all 12 fixed matrices. These are exact oracle values on synthetic scenario matrices, not measured savings.
- In the corrected generated one-workflow horizon-one DP cross-check, the exact solver declined inspection even at zero fee because the configured noisy observation had zero expected-cost value for that workflow. A separate regression fixture with a state-dependent route switch matches exact noisy VOI and chooses inspection at zero fee.
- Across the nine predeclared **unconstrained expected-cost** sensitivity cells, mean noisy gross VOI ranged from zero to **$0.003174**. At the $0.0005 scenario fee, net VOI was negative in six cells and positive in three: only when the synthetic congestion probability/rate assumptions made state-dependent route switching sufficiently valuable. At throughput multiplier 0.60, all cells had zero gross VOI. This is evidence of strong dependence on uncalibrated uncertainty/performance assumptions, not evidence that compute inspection is economically beneficial.

No population confidence interval or significance test is appropriate: the 12 workflows are a deterministic small development selection and the main performance/state parameters are synthetic. Full per-workflow outputs and exact matrices are preserved in the result directories.

## Interpretation and next questions

This integration closes a software interface gap: workflow-level DAG/token/API records generate action/state economic and SLO matrices consumed by existing exact oracles. It does **not** establish deployment-quality inference economics, API/local equivalence, joint network/compute value, optimal repeated inspection, or general scalability. Under the modeled zero-cost instant failover, the unavailable state is action-independent and carries zero VOI; congestion drives the synthetic state-dependent decision effects. The chance-constrained result is also limited by two cases where pointwise minimum cost is infeasible. The current cost-only sensitivity suggests noisy VOI is often below the scenario fee, while shared-chance randomized decisions can value observations for violation-budget allocation. All these effects require calibrated state, observation and serving data before operational interpretation.

The scientific conclusion at this checkpoint is conditional: infrastructure information can matter mathematically when state-dependent execution costs or feasibility change decisions, but this trace-to-endpoint prototype cannot yet establish that such value exists in a real heterogeneous cloud. Continue only after matched model quality and serving profiles, valid inference-task treatment for zero-output/tool nodes, resource/queue/network costs, persistent-state model validation, and broader preregistered workload evaluation are available.


## Manuscript-phase exact class comparison (frozen artifact audit)

The following summaries were read from `results/integrated_economics_corrected_20261211T1055/workflow_voi.json` and `randomized_shared_chance_policies.json`; no simulation was rerun. They average the same 12 fixed development matrices. The gross and net values are relative to each policy class's own no-signal baseline (not a common baseline):

| Decision class | No-signal mean | Noisy-signal mean | Gross VOI | Fee | Net VOI | Positive net |
|---|---:|---:|---:|---:|---:|---:|
| Unconstrained risk-neutral expected cost | $0.0085047822 | $0.0084945671 | $0.0000102151 | $0.0005000 | -$0.0004897849 | 0/12 |
| Deterministic shared ex-ante chance policy | $0.0125629279 | $0.0087160521 | $0.0038468758 | $0.0005000 | $0.0033468758 | 11/12 |
| Randomized shared ex-ante chance policy | $0.0098574974 | $0.0085868525 | $0.0012706449 | $0.0005000 | $0.0007706449 | 11/12 |

These are exact means over generated synthetic matrices, not measured or calibrated cloud savings. The matrix class, SLO constraints, and randomization permissions differ, so the gross VOI rows are not a direct algorithm ranking. The contrast supports the methodological point that service constraints and admitted contingent policies change the economic value calculation. It does not establish real compute EVPI.
