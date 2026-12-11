# Disposition: randomized policy LP review

**Task:** `OVERNIGHT-RANDOMIZED-LP-REVIEW-01`  
**Reviewer:** Google Antigravity CLI 1.5.28  
**Started:** 2026-12-11 12:09:55 UTC  
**Completed:** wrapper ended 2026-12-11 12:24:58 UTC after 903.599 seconds  
**Reviewed revision:** `c47c7b43bea429392ea5cb32495f5b8e1a72407a`, dirty tree  
**Status:** partial structured response returned, CLI reported `ERROR` / `print timeout after 15m`; no full review or independent execution. Authenticated and requested sandbox; no permission bypass. The CLI log records failures writing its conversation/brain files because the user home was read-only. We did not escalate or retry.

## Findings independently checked and disposition

| Finding | Disposition | Codex evidence |
|---|---|---|
| The behavioral-policy LP reduction to per-signal cost/risk convex hulls and marginal-slope allocation is exact in real arithmetic under one shared scalar chance constraint. | Accepted, with finite coefficient and policy assumptions recorded. | `research/FINITE_HORIZON_INFORMATION_MODEL.md`; randomized policy derivation and regression comparisons |
| Binary64 cross-product hull tests and divided slope sorting can disagree for near-collinear 3-action points, producing invalid negative vertex mass; previous random tests used only two actions. | Accepted and fixed. The hull now compares slopes as exact rational ratios of the represented binary64 coefficients, removes collinear interior points, and sorts marginal slopes using those exact ratios. Added the review's near-collinear counterexample. | `src/finagentops/simulation/chance_constrained_information.py`; `test_randomized_solver_near_collinear_hull_preserves_simplex_mass` |
| A positive floating-point residual after a fractional edge can be allocated to a later edge in the same signal branch. | Accepted and fixed. A partial edge consumes all residual budget and exits; full edges update adjacent masses directly. Added a `1/64` budget / `49/64` first-edge regression. | `test_fractional_budget_roundoff_does_not_spill_into_a_second_hull_edge` |
| Solver output should validate nonnegative normalized action probabilities and expose more than two actions/signals in tests. | Accepted. Per-signal mass invariants are checked before return. Added 120 seeded 3-signal/3-action fractional-risk cases compared against all product-simplex vertices and chance-boundary edge intersections, with reconstructed output cost/risk checks. | `tests/test_chance_constrained_information.py` |
| Workload pointwise-minimum feasibility certificate supports more than deterministic PI. | Independently verified. For every state/action, `c(a,z) >= min_a c(a,z)`; if the pointwise argmin policy is feasible under the shared chance constraint, it attains a universal cost lower bound over any signal and randomization policy on the same state/action table. This sufficient certificate passes all 45 cases at each of four tested penalties. It does not transfer to a changed compute-state, action, or cost model. | `audit_scalable_model.py`; v3 exact penalty outputs; proof in `research/FINITE_HORIZON_INFORMATION_MODEL.md` |
| Shared chance experiment metadata omitted the finite-policy solver hash. | Fixed; audit metadata hashes the audit, scalable simulator, and chance-information module. Penalty analysis metadata also hashes its input scripts and model code. Experiments were rerun to unique v3/v2 directories. | `results/chance_certificate_v3_20261211/`, `results/shared_chance_voi_exact_v2_20261211/` |
| Penalty-sensitivity confidence intervals should use paired, common cluster-bootstrap draws across levels. | Fixed in the analysis script. One seeded set of workflow-cluster draws is reused at each penalty; manuscript/report/table values were synchronized to this output. | `scripts/analyze_failure_penalty_sensitivity.py`; `penalty_sensitivity.csv` and its metadata |
| Manuscript and result prose had stale claims. | Fixed: zero-penalty certificate failure withdrawn; shared-budget link frontier and scope added; the extended paper no longer says policy-level EVPI was wholly unevaluated. | Extended paper, README, report, verification, decision and evidence records |

## Remaining review limits

- Antigravity's response was truncated before its complete edge-case/proposal sections and was not a complete peer review.
- It ran no tests, hashes, commands, or experiments. Codex's tests and exact enumeration are not independent reproduction.
- Randomized action policies are a mathematical benchmark. They are not yet integrated into the operational workflow placement controller.
- CVaR-policy information value, noisy compute signals under a revised state/cost model, recurrent placement integration, and empirically calibrated failure costs remain open.

