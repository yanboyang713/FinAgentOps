# Codex disposition: OVERNIGHT-REVIEW-01

**Review artifact:** `agy_OVERNIGHT-REVIEW-01_20261211T103658Z.md`  
**Reviewer:** Google Antigravity CLI 1.5.28 (authenticated, read-only plan/sandbox run)  
**Repository base:** `c47c7b43bea429392ea5cb32495f5b8e1a72407a`; reviewer reports dirty working tree.  
**Disposition date:** 2026-12-11. This document records Codex verification; the AGY review itself did not execute tests or inspect ignored raw inputs.

## Verified mathematical finding: nested conditional-CVaR score is not monetary VOI

For a fixed placement with costs 0 and 10 equiprobably, mean cost is 5 and upper-tail CVaR at `alpha=.5` is 10, so the nested score with `lambda=.5` is 7.5. A perfect observation that never changes the placement yields posterior scores 0 and 10, whose expectation is 5. The reported score reduction is 2.5 despite zero expected-cost savings and zero placement switches. This follows from CVaR convexity/Jensen and is independently reproduced by `test_conditional_cvar_score_drop_is_not_expected_cost_voi`.

The AGY simulator arithmetic also checks: prior costs `.055` with probability `.96` and `.105` with probability `.04` give mean `.057`, CVaR90 `.075`, score `.066`. Conditioning the first link yields posterior score `.055` with probability `.8` and `.085` with probability `.2`, expected score `.061`; therefore score VOI is `.005`, but expected operating cost stays `.057` and monetary VOI is zero. At a `.0005` fee, score-only stopping would pay for no placement recourse. The adaptive scalable policy now gates on expected operating-cost reduction and separately records gross/net risk-score reduction. The exact audit similarly reports both.

Historical JSON/CSV outputs were not overwritten. Their score-VOI columns remain risk-score diagnostics, never economic savings. The corrected scalable development output must be rerun under its unique post-review path before using any new policy outcome. The prior held-out exact cohort had zero one-link score VOI as recorded, so this correction does not alter its arithmetic, but it narrows the interpretation of the adaptive policy in general.

## Implemented and regression-tested findings

- `solve_perfect_current_observation` now accepts and applies `previous_action`.
- Finite-horizon DP comparisons use scale-relative floating-point tolerance, including tiny USD-scale values. Nonzero switching-cost diagonals are rejected because they charge for retaining an action but are omitted from switch counts.
- FreeInference harness/day counters now count root sessions only, matching their output labels; the derived summary was regenerated from the locally available SHA-pinned compressed input.
- Routes cannot traverse unavailable sites; exact and sampled route matrices now receive site availability. Successful transfers at a fork-join are billed even if a later parent edge fails. Legacy aggregate API fallback is charged only when no task-level API ledger exists and at least one task executed; defined per-task fees are charged individually in mixed records.
- Removed unused `STATE_AVAILABILITY`; the implemented categorical link model has operational good/degraded states and a down state, without a second conditional availability draw.
- Corrected finite-history DP arithmetic upper bound and recurrent Bellman notation in the research note and extended paper.

Targeted checks after these changes: 37 tests passed before adding the final conditional-CVaR regression; the complete suite and manuscript builds are pending in the final validation pass.

## Findings not fully resolved; queued with explicit limits

- **Failure cost calibration / failure arbitrage:** The fixed `$0.05` failure/SLO penalty can be less than avoidable high task costs, so a cost-minimizing placement can prefer a failure-prone option when chance constraints permit. This is a consequence of the declared penalty model, not evidence of a solver bug. No replacement value is defensible from current sources. Keep the penalty visible and historical results conditional on it; add sensitivity or an externally supported lost-work/SLO valuation before economic claims.
- **Failed-run latency:** The evaluator now reports mean task-completion latency conditional on workflow completion, with completion probability separately exposed; it returns `None` when no world completes and does not put partial prefixes into this mean. Failure-detection/termination delay is still not modeled, so this metric is not an operational duration for failed requests.
- **Rare link/site risks:** Existing 32-world sampled scale runs poorly resolve rare outages; `STATE_AVAILABILITY` is not retroactively applied. Retain prior outputs and mark broad risk/SLO interpretations conditional. Exact worlds remain limited to small state spaces.
- **Remaining parser/benchmark robustness:** Validate non-finite CVaR input rejection, missing-pair/TTFT/tool-latency counters, MLPerf upstream nested run paths and result-id matching, and FreeInference metric sample counts in a separate follow-up.
- **Alpha-vector efficiency:** Avoid unreachable `previous_action=None` backup vectors below the root and pre-prune branch vectors before cross products; exact values are unaffected, but runtime can improve. Not required for the validated noisy-belief DP correctness.
- **Finite horizon complexity:** The corrected bound is an operation upper bound for this implementation, not intrinsic problem complexity or a scalability guarantee.

## Independent-review limits and checkpoint recommendation

The review was read-only static analysis; AGY did not run tests, compile manuscripts, fetch external sources, or inspect Git-ignored raw inputs. Codex independently reproduced the core counterexample, implemented the fixes above, and runs the full local validation next. Treat the review as peer-review advice, not independent runtime validation. Establish a local checkpoint only after the complete suite, exact small-instance checks, parser regeneration verification, manuscript compilation, and clean diff check pass. No push is authorized.
