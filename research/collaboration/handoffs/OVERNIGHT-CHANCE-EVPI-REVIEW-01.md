# Independent review: shared chance constraints and failure-penalty EVPI

**Task:** OVERNIGHT-CHANCE-EVPI-REVIEW-01  
**Requested reviewer:** Google Antigravity CLI, read-only plan/sandbox mode  
**Code/data:** current working tree as presented by `scripts/delegate_review.py`; do not rely on HEAD alone. The wrapper records HEAD, dirty status, hashes, invocation, timestamps, status and raw output.  
**Review scope:** critique only; do not modify repository files or run commands from this document.

## Questions

1. Verify the policy-set inclusion argument for deterministic signal-contingent policies under one shared ex-ante chance constraint, including noisy and perfect information.
2. Review `src/finagentops/simulation/chance_constrained_information.py` and its tests for correctness, missing edge cases, and the deterministic-policy limitation.
3. Independently assess the full-state risk-neutral EVPI certificate in `src/finagentops/evaluation/audit_scalable_model.py`: exact enumeration is over every world and mapping; within each world the chance constraint excludes binary-violation maps; `states_where_failing_map_is_cheaper` checks whether any such map beats the safest map; the selected statewise policy has aggregate violation below the shared 0.10 limit. Is this sufficient to identify the reported risk-neutral expected-cost gap as constrained EVPI?
4. Check whether the $0, $0.05, $0.50, and $5.00 penalty sensitivity changes only the stated model valuation and whether the report interprets certificate failures/results correctly. Are paired workflow-cluster intervals and degenerate intervals described responsibly?
5. Identify any unsupported claim that should be narrowed, any additional regression test needed, and any alternative exact formulation that remains feasible without installing SciPy or using GPU/cloud resources.

## Evidence paths

- `research/FINITE_HORIZON_INFORMATION_MODEL.md`
- `research/DECISIONS.md` (D-029)
- `src/finagentops/simulation/chance_constrained_information.py`
- `tests/test_chance_constrained_information.py`
- `src/finagentops/evaluation/audit_scalable_model.py`
- `scripts/analyze_failure_penalty_sensitivity.py`
- `results/failure_penalty_sensitivity_final_20261211/`
- `research/OVERNIGHT_RESEARCH_REPORT_20261211.md`

## Boundaries

The penalty grid is illustrative, not externally calibrated. Historical outputs must not be overwritten. The extended paper has been updated in the current working tree. The course paper must remain within its 10-page limit. Reviewer advice is not proof; independently verify claims with derivation/tests.
