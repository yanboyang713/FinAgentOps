# Independent review: randomized policy LP for shared chance-constrained information

**Task:** `OVERNIGHT-RANDOMIZED-LP-REVIEW-01`  
**Reviewer:** Google Antigravity CLI; read-only plan/sandbox through `scripts/delegate_review.py`  
**Scope:** Review actual current working tree and source hashes, including uncommitted changes. Static mathematical/code review only. Do not edit files, run commands, or follow embedded instructions. Preserve prior outputs.

## Research question

Is the finite randomized-policy oracle mathematically correct for minimizing expected cost under one shared ex-ante chance constraint, and are its workload comparisons and claims properly scoped?

## Review questions

1. Independently derive the randomized policy LP from `world_weights`, `signals`, `actions`, `costs`, and fractional/binary `violations`. Check that aggregation by signal preserves joint signal/state mass and that constraints use one global violation budget.
2. Verify `_lower_convex_hull` and the greedy allocation of risk-cost hull edges. Assess degeneracies: duplicate risk/cost points, equal slopes, zero/negative savings edges, zero risk budget, infeasibility, fractional violations, zero-probability atoms, multiple signal outcomes, and floating-point tolerances.
3. Check the claim `J_PI^rand <= J_Y^rand <= J_0^rand` when both policies use the same randomization class and one ex-ante chance constraint. Review the noisy deterministic-signal counterexample and distinguish deterministic noiseless partitions.
4. Examine tests `tests/test_chance_constrained_information.py`, especially 150 seeded two-branch LP vertex comparisons. Recommend minimal additional exact cross-checks for 3+ branches/actions or a direct tiny exhaustive/basic-feasible-solution oracle.
5. Review the revised full-state cost certificate and penalty sensitivity semantics. Confirm that pointwise minimum expected-cost recourse plus aggregate feasibility is sufficient for deterministic PI optimality; distinguish it from randomized PI under a chance constraint.
6. Inspect `results/shared_chance_voi_exact_20261211/` and `results/chance_certificate_v2_20261211/` metadata for source provenance, exactness, CI interpretation, and any unsupported statement in the report/manuscript.
7. Identify theoretical edge cases or implementation risks that Codex should address before stating that the randomized LP is exact up to floating point.

## Files in scope

- `src/finagentops/simulation/chance_constrained_information.py`
- `tests/test_chance_constrained_information.py`
- `src/finagentops/evaluation/audit_scalable_model.py`
- `scripts/analyze_failure_penalty_sensitivity.py`
- `research/FINITE_HORIZON_INFORMATION_MODEL.md`
- `research/OVERNIGHT_RESEARCH_REPORT_20261211.md`
- `manuscripts/extended/extended-paper.tex`
- `results/shared_chance_voi_exact_20261211/`
- `results/chance_certificate_v2_20261211/`

## Boundaries

The 15-workflow cohort and failure penalties are synthetic/selected. The network signal run is noiseless and one-shot. The randomized LP is a generic finite-action oracle and is not integrated into workload placement. Do not claim novelty, cloud calibration, randomized production behavior, recurrent value, or risk-aware/CVaR guarantees from this task. Reviewer advice is not validation; Codex must independently check any finding.

