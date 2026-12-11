# Proposal: quality-constrained inference placement and recurring information actions

**Status:** Alternative formulation proposed by the Antigravity review; not implemented, calibrated, or proven novel.

## Decision variables and quality constraints

For each agent DAG task (v), choose an agent/tool host (x_v) separately from an inference backend (y_v). A backend may be a managed API endpoint or a self-hosted model pool attached to a site. The admissible backend set for (v) should enforce model capability, context limits, structured-output/tool support, privacy residency, and a declared quality threshold. Compare architecture modes only over the common admissible quality set, or report a quality/cost frontier; avoid assigning arbitrary dollar values to model quality.

## Cost and timing accounts

Track agent-host CPU/memory, external API tokens/request charges, reserved accelerator pool costs or elastic GPU-seconds, network egress/RPC, and failure recovery as distinct accounts. For a given replica, use either reserved-pool amortization with a capacity/queue model or elastic active-time billing, not both. Separate local orchestration time from remote inference TTFT/decode latency; local CPU factor must not scale remote token generation. Charge only work and transfers whose initiation/completion semantics are explicitly defined. Failure must include actual retry/fallback cost or a defensible penalty model that precludes profitable intentional failure.

## Information acquisition over repeated runs

Represent uncertain compute, inference, queue, endpoint, and network conditions with a factored state/belief model. Specify whether observations are passive, paid, noisy, and/or delayed; how they update correlated states; and their validity/transition law across workflow arrivals. Optimize over a common ex-ante policy metric. Report posterior risk-score VOI, expected-cost VOI, realized policy cost/risk, switching probability, and EVPI separately. A switching-only VOI can be a useful diagnostic but is not universally equivalent to risk-averse economic value.

## Falsifiable hypotheses and evaluation gate

- **H1:** A finite, provisioned accelerator pool with queueing can create a price/latency trade-off that a per-episode unconstrained API-only model cannot represent.
- **H2:** Compute/inference information can be valuable when it changes feasible backend or recourse choices and remains valid across enough executions to amortize its cost.
- **H3:** A non-dominated site/backend frontier and coupled task compatibility can expose placement-solver gaps hidden by homogeneous co-location starts.

Before evaluating these hypotheses, define the arrival process (deterministic interval or stochastic), quality benchmark/threshold, backend calibration sources, capacity and queue discipline, observation noise/latency/expiry, and a locked development/held-out split. Compare a finite-state exact oracle on small cases with equal-budget scalable solvers. Stop if exact expected-cost EVPI is below the amortized inspection cost across credible regimes.

## Open mathematical issues

- Derive amortization from the chosen arrival model; a geometric horizon expression requires explicit timing assumptions.
- Choose a time-consistent ex-ante risk objective if inspection policies are risk-aware.
- Model correlations across colocated regions, provider outages, and shared inference pools without incorrectly conditioning by intervention.
- Specify whether network graph vertices are underlay transit domains or relay hosts, and match egress billing to that interpretation.
