# MODEL-01 independent-review disposition

- **Requested reviewer:** Google Antigravity CLI 1.5.28
- **Request artifact:** `research/collaboration/handoffs/compute_information_model_review.md`
- **CLI result:** Authentication check passed, but the invocation returned `Individual quota reached` with a four-hour reset wait before processing the review. Captured exactly in `agy_MODEL-01-REVIEW_20261211T063750Z.md`. No scientific review content was produced; this is a service blocker, not an endorsement.
- **Codex verification:** Manual derivation and source/test inspection below. This is not independent-agent validation; AGY review remains outstanding.

## Mathematical checks

1. **Expected-cost EVPI.** For finite states `s` with prior `p_s`, finite actions `a`, and cost `c(a,s)`, the implementation computes `min_a sum_s p_s c(a,s)` minus `sum_s p_s min_a c(a,s)`. Pointwise `min_a c(a,s) <= c(a',s)` for each fixed action `a'`; taking expectations and then minimizing the fixed-action expectation proves EVPI is nonnegative.
2. **Noisy-signal VOI.** Likelihood is stored as `L[y][s]=P(y|s)` and each state column is checked to sum to one. The posterior is `p(s|y)=p_s L[y][s]/sum_u p_u L[y][u]`. The routine computes the prior minimum less expected posterior minimum. Jensen's inequality for the concave minimum of linear functions gives nonnegative gross VOI; because a signal is a garbling of state revelation, conditional minimization cannot improve on full revelation, so gross VOI is at most EVPI. Zero-probability signals are omitted; zero-prior states remain valid.
3. **Zero state effect.** If `c(a,s)=c(a)` for every state, all prior/posterior/statewise optima equal `min_a c(a)`, so EVPI and every signal's gross VOI are exactly zero. This proves an information-value failure for cost matrices that do not connect measured throughput/availability to any cost, SLO, or action feasibility; it is not a measured compute-VOI result.
4. **Billing.** API token fees are request-level only. Usage-based GPU seconds are request-level only. Reserved instance-hours are a separate endpoint/horizon charge and the request-level function rejects this billing mode, preventing accidental multiplication of rent by requests. An API fallback is a distinct billed request and must be represented explicitly by a caller; no orchestration/fallback simulator is claimed here.
5. **Recurring validity.** For a constant per-execution gross VOI and state persistent over validity blocks of length `V`, the benchmark charges `ceil(N/V)` inspections. Switching cost is `expected_switches * c_switch`; it is a caller-supplied expectation, not an inferred policy property. The formula does not model transitions within blocks, measurement duration, or workload drift.
6. **Cost-screen arithmetic.** The 388-item development set is formed by excluding composite `(domain, run_id)` pairs from the 15-record metadata list; a regression covers duplicate run IDs across domains. The screen calculates API mean `$0.0121083273`, median `$0.010684`, and divides the configured instance-hour price `$0.706832276` by each: 58.4 and 66.16 workflows/hour. It omits GPU capacity and output quality; no confidence interval or causal inference is warranted.

## Remaining limitations / required review

- Model identity/revision/precision matching is only a declaration check (`same_declared_model_configuration`); it does not measure semantic quality parity. The profile revision is intentionally unpinned. Decode settings, tokenizer identity, engine versions, available rather than nominal VRAM, KV-cache occupancy, batch capacity, spot interruption, live queue, model loading, and provider/network costs are not integrated into the cost screen.
- The M/D/1 formula is valid for Poisson arrivals and deterministic service with `rho < 1`, but does not represent continuous-batching LLM serving. The implementation describes this limit.
- `recurring_information_value` assumes stationary expected per-run VOI within each validity block and independent state draws between blocks; it is an amortization bound/benchmark, not an optimal stopping policy.
- No compute-only EVPI on realistic workload states has been estimated. A pinned model and GPU serving measurements are the next scientific gate. Preserve API traces as non-equivalent cost reference.
