# Disposition: independent chance-constrained EVPI review

**Task:** `OVERNIGHT-CHANCE-EVPI-REVIEW-01`  
**Reviewer:** Google Antigravity CLI 1.5.28  
**Review completed:** 2026-12-11 11:47:55 UTC  
**Reviewed revision:** `c47c7b43bea429392ea5cb32495f5b8e1a72407a`, dirty working tree  
**Mode:** read-only plan/sandbox, authenticated, no permission bypass  
**Review artifact:** `agy_OVERNIGHT-CHANCE-EVPI-REVIEW-01_20261211T113625Z.md`

This is a static independent review, not an independent test run. Codex independently derived and implemented fixes, added regression tests, reran exact finite experiments, and records the disposition below.

## Findings and disposition

| Finding | Disposition | Evidence |
|---|---|---|
| Deterministic signal policy inclusion into deterministic PI fails for noisy channels under a shared chance constraint; observation noise can serve as a lottery. | **Accepted and verified.** Added a counterexample with noisy-policy cost 1.4/violation .10, deterministic PI cost 2, randomized PI cost 1. | `tests/test_chance_constrained_information.py`; pure-Python randomized chance LP |
| With randomized policies on both sides, `J_PI^rand <= J_Y^rand <= J_0^rand`. | **Accepted.** The proof simulates the noisy channel after observing latent state, preserving the state/action joint distribution. The finite LP implementation is checked against 150 seeded two-branch LP vertex enumerations. | Same test module; `research/FINITE_HORIZON_INFORMATION_MODEL.md` |
| Generic exact-policy input validation had sequence/numeric edge cases and chance-limit tolerance concerns. | **Fixed and tested.** Mixed tuple/list inputs are handled; fractional violation probabilities are validated and not boolean-coerced; zero chance uses exact zero risk; positive tolerance is relative. | `tests/test_chance_constrained_information.py` (9 targeted tests pass at disposition time) |
| Full-state cost certificate was too strict and omitted prior feasibility. | **Accepted, fixed, and rerun.** Certificate now requires prior-policy feasibility and aggregate feasibility of pointwise state-cost minima. Individual state failures do not invalidate it if the shared ex-ante budget holds. | `src/finagentops/evaluation/audit_scalable_model.py`; outputs `results/chance_certificate_v2_20261211/` |
| Zero-penalty EVPI should not be marked uncertified solely because some failure-producing actions are cheaper than safe actions. | **Previous claim withdrawn.** All 45 finite workflow/topology cases pass the corrected certificate at penalty zero. Mean EVPI is `$0.0000632994`, 95% workflow-cluster bootstrap CI [`$0.0000480329`, `$0.0000813357`] (2,000 draws, seed 7331). | `penalty_sensitivity.csv` and source-hashed per-penalty exact outputs under `results/chance_certificate_v2_20261211/` |
| Exact noisy single-link and all-link policy comparison under one shared chance budget was absent. | **Implemented and evaluated for deterministic link-state partitions.** All 105 single-link cases and 45 all-link cases have zero gross VOI, zero placement switches; inspection fee is `$0.0005`. This is not a result for noisy compute observations or randomized actions in the workflow placement model. | `results/shared_chance_voi_exact_20261211/`; runtime 45.598 s |
| Branchwise posterior score labels and prose overstated information value. | **Partially resolved.** README, mathematical note, extended paper, claim-evidence matrix, decision log, and overnight report are revised. Historical result artifacts remain immutable. A final repository-wide claim consistency check remains part of the session closeout. | Current working tree; no historical output overwritten |

## Remaining issues

- Randomized policy LP is a generic finite oracle; no randomized placement policy or workload-level noisy compute signal is integrated.
- Deterministic shared-chance signal frontier is exact for current small instances but can have exponential frontier growth; no large-instance guarantee is claimed.
- The chance-constrained audit remains a synthetic one-episode model with 15 selected workflow clusters and uncalibrated failure penalties.
- Coherent risk-aware/CVaR policy EVPI is unresolved.
- Review was not pinned to a clean commit because the overnight implementation tree was dirty; neither Antigravity nor Codex ran an independent reproduction of the other’s code.

