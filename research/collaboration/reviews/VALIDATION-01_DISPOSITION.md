# VALIDATION-01 review disposition

- **Reviewer:** Google Antigravity CLI 1.5.28 (`VALIDATION-01-retry`)
- **Review artifact:** [captured response](agy_VALIDATION-01-retry_20261211T061044Z.md)
- **Provenance:** `HEAD=fb30a1f62493766caef8e72725cc50927248e8c1`, worktree dirty; read-only static review, no tests or empirical reproduction. The first invocation returned an empty response despite CLI `SUCCESS`; it is retained as a failed review attempt and is not treated as evidence.
- **Disposition:** Accept key measurement and objective-label findings after source inspection. AGY advice remains subject to independent verification.

## Findings resolved before checkpoint

1. Removed cross-policy `PlacementSolver` instance reuse from `run_episode`. Posterior world sets remain cached, but every solve now receives a fresh solver/evaluation cache and fresh counters. This makes per-policy timing and score-call counts interpretable going forward. Historical timing/call-count comparisons in `results/site_scaling_corrected_20261211/` are marked invalid; the cost/SLO outputs are unchanged by this cache issue.
2. Added separate expected-cost savings columns against full-state recourse for the risk-neutral mapping and risk-score-optimal mapping. They are distinct from terminal-score EVPI and do not claim ex-ante feasibility of state-wise perfect-information recourse.
3. Made bootstrap summaries ignore non-finite workflow-cluster values and return NaN intervals if no finite clusters exist.
4. Added `working_tree_dirty` to exact-audit metadata and marked the old metadata-free `results/correctness_evpi_audit/` output as superseded.

## Accepted but not fixed in this checkpoint

- Dead link-state availability probabilities, underlay/transit versus relay semantics, cost-aware routing, partial-transfer accounting, failed-run latency, and fallback billing require model decisions and separate tests. They remain in SIM-01 through SIM-03; do not present current outputs as validating those semantics.
- Nested posterior mean/CVaR score reduction is not automatically an ex-ante coherent policy risk objective and can have positive score value without recourse savings. Preserve score VOI as a distinct diagnostic. The user’s next stage prioritizes expected-cost compute EVPI; no new network VOI claim is authorized by this review.
- The existing small exact cohort confirms exactness only over its declared finite world and mapping sets. Catalog dominance, workload coverage, rare-event sample size, and bootstrap scope limit external validity.

## Validation status

The reviewer’s proposed code changes have been implemented but this disposition does not mark them validated. Required before checkpoint: unit tests; a small exact-audit smoke run verifying both cost-savings columns, finite bootstrap handling, and dirty-tree provenance; a small episode run checking nonzero fresh per-policy optimizer accounting; diff hygiene; manuscript compilation if audit claims are edited. Then record the resulting checkpoint hash and test outputs in the research log and task queue.
