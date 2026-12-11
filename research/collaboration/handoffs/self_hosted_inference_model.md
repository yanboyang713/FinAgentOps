# MODEL-01 handoff: inference economics and compute EVPI prototype

- **Owner:** Codex; **review partner:** Antigravity
- **Starting checkpoint:** `e225be6699e886a634fa8157e15bcca20a2f221b` (clean at start)
- **Wall-clock budget:** 2 hours for this research iteration; local CPU budget 30 minutes; no paid cloud/GPU jobs; at most 1 implementation/review round before reporting.
- **Experiment cap:** at most 500 development workflows and 10,000 exact state/action combinations per setting. No held-out performance tuning or use of held-out data to select parameters. No infrastructure expansion beyond existing 50-site cap.
- **Objective:** Build a transparent first-stage inference cost ledger and exact small compute-information benchmark. Do not claim API/local quality parity where the trace records use GPT-4o or Claude while the self-host model is Llama 3.1 8B. Keep API traces as a reference workload. Identify empirical parameters versus synthetic assumptions.
- **Review scope:** billing equations, model/hardware compatibility, uncertainty and observation timing, exact EVPI/VOI bounds, recurrence/validity assumptions, and whether any scenario is artificially favorable.
- **Exit criteria:** equations and units documented; public parameter source ledger with access date/limitations; tests for mutually exclusive API versus GPU billing, VRAM eligibility, noisy Bayes conditioning, EVPI nonnegativity/Blackwell ordering, and recurring validity arithmetic; development-only smoke result with all assumptions in metadata; holdout IDs untouched; research log/queue/README/verification report updated. If parameter evidence is insufficient, report the blocker instead of presenting synthetic outputs as validated economics.
