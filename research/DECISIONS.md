# FinAgentOps research and collaboration decisions

Durable choices are recorded here. New entries should include a date, rationale/evidence, alternatives considered, and consequences. This complements the evolving research plan and iteration log rather than copying them.

## D-001 — Research title and objective (2026-12-11)

Adopt **FinAgentOps: Costly Information Acquisition for Cost-Optimal AI Agent Orchestration in Heterogeneous Hybrid Clouds**. “Cost-optimal” denotes the minimization objective and is not a claim of global optimality. Preserve the narrower course paper and historical results. See the claim-evidence matrix for validated vs proposed scope.

## D-002 — Use an independent reviewer with explicit evidence boundaries (2026-12-11)

Codex coordinates implementation and experiments; Antigravity starts as independent mathematical/scientific reviewer. Review advice is not authority. Resolve disagreements through proof, tests, experimental evidence, and verified literature. This reduces shared-assumption risk but does not replace human scientific judgment.

## D-003 — Antigravity invocation is read-only by default (2026-12-11)

Use official `agy -p` headless mode with `--mode plan --sandbox --output-format json`; do not use `--dangerously-skip-permissions`. The integration wrapper saves response and provenance but does not apply agent suggestions. Any future implementation task must use an isolated branch/worktree after the starting tree is preserved and clean.

## D-004 — Do not delegate from an ambiguous dirty checkout (2026-12-11)

The initial review records Git `HEAD` and dirty status. Current research edits are uncommitted, so the review is advisory against the observed working tree and is not represented as a commit-pinned independent reproduction. Do not create or merge a worktree from this state. A clean commit/worktree is required for future concurrent code changes.

## D-005 — Treat the scalable zero-VOI finding as catalog-conditional (2026-12-11)

Independent source and CSV checks confirm that `s01` is fastest and lowest hourly cost per CPU factor in the 3/5/8/10-site prefixes, and `s11` is fastest and lowest in the 15/20/50 prefixes; availability is tied at the maximum for both. With no finite site capacity, co-location at the dominating site removes all modeled transfers. Thus the synthetic catalog structurally suppresses placement/network sensitivity. Preserve the measured zero VOI, but do not attribute it to API-dominated cost alone or use the 45 zero-gap cases as a meaningful optimizer benchmark. Next experiments need a documented, non-dominated resource frontier and capacity/queue constraints, selected without tuning held-out outcomes.

## D-006 — Separate risk-score VOI from monetary decision value (2026-12-11)

The exact full-state posterior risk-score EVPI (~$0.0001058/workflow) includes the disappearance of a conditional CVaR premium when uncertainty is fully revealed. The direct expected-cost recourse saving (~$0.0000191/workflow) is the relevant monetary benchmark for comparison with a $0.0005 inspection fee. On the audited cases the difference is ~$0.0000867 (about 82% of score EVPI) and can occur even with no placement switch. Future evaluations must report these objectives separately and state which risk criterion the actual policy is meant to optimize.

## D-007 — Preserve legacy and scalable simulator semantics as separate versions

The legacy three-site implementation and the scalable simulator differ in failure propagation, per-node versus workflow API charges, link availability, and finite-world estimation. Equations and claims must identify which implementation they describe. Do not silently retrofit historical results; add separately versioned corrected experiments when semantics change.

## D-008 — Bound the initial cross-agent research iteration (2026-12-11)

COLLAB-01 was one static AGY review invocation with a 900-second cap; measured duration was 596 seconds. The next simulator correctness iteration is initially capped at four wall-clock hours and two local CPU hours, with exact placements limited to 10,000 mappings per case, no full scale rerun, and at most two implementation/review rounds. The task queue records this budget. Expand only after logging the reason and held-out safeguards.

## D-009 — Isolate solver accounting across policies and label both cost baselines (2026-12-11)

The independent VALIDATION-01 retry identified shared `PlacementSolver` memoization/counters as a source of invalid historical runtime and score-call comparisons. Posterior world generation remains reusable, but solver/evaluation caches must be policy-local. The audit now reports expected-cost savings for both the risk-neutral mapping and risk-score-optimal mapping against state-wise full-information recourse, plus provenance for dirty working trees. Prior corrected-scale timing/count metrics are invalidated; cost/SLO outputs are unchanged by this instrumentation defect. The review is static advice only; the Codex regression and exact-audit smoke validate these repairs at small scale.

## D-010 — Gate compute-information claims on explicit model and evidence scope (2026-12-11)

MODEL-01 starts from checkpoint `e225be6699e886a634fa8157e15bcca20a2f221b` with a 2-hour wall / 30-minute CPU cap, no paid GPU/cloud execution, and a 500-development-workflow ceiling. The OAT reference mixes GPT-4o and Claude API tasks; local Llama 3.1 8B is not presumed quality-equivalent. Self-host comparisons use one fixed model/precision across eligible accelerators, while API trace costs remain a separate historical reference. Public price and hardware specs may anchor a profile; unmeasured throughput, queueing, availability, and private rates remain labeled assumptions. Holdout data cannot tune any parameters. This limits immediate claims but avoids implying unsupported quality parity or hardware calibration.

## D-011 — Treat reserved-GPU/API break-even as cost-only arithmetic (2026-12-11)

The development screen uses 388 traces after excluding the 15 locked held-out `(domain, run_id)` records. At the listed USD 0.706832276/hour `g2-standard-4` L4 price, the cost-only mean/median API bill implies ~58.4/~66.2 workflows per hour to equal one reserved instance-hour. This is deterministic arithmetic, not an experiment on a self-hosted deployment: model versions/quality differ, and throughput, queues, capacity, startup, SLA, fallback, and disk/network charges are absent. No capacity or cost recommendation follows. Compute-side EVPI remains unmeasured until uncertain compute states affect a measured cost or feasibility decision.
