# Recurrent Pareto-Frontier Feedback Correction

## Finding

The recurrent price-search solver and recurrent Pareto-frontier solver initially optimized different policy classes. The price-search solver maintains whether an SLO failure has already occurred and permits later decisions to depend on the newly observed SLO event. The earlier frontier recurrence combined failure and nonfailure into one cumulative risk probability, so it could not select different future policies after the two observations.

A seeded two-state, two-action, two-sensor, two-period case appeared to show the price solver beating the frontier by `$0.0062506`, despite a price-search duality gap of `5.47e-11`. An independent unpruned policy-tree enumeration showed the price solver was correct for the declared feedback model; the earlier frontier had excluded feedback recourse. This was a comparator/model-class defect, not evidence that the price solver beat an exact optimum.

## Mathematical correction

At each time `t`, the recurrent frontier state is `(b, f, a_prev)`: current infrastructure belief (represented in the implementation by state-conditional signatures), whether an SLO violation has already occurred, and the previous placement. A policy may select an inspection from `b`, observe `y`, choose placement `a`, observe `e∈{0,1}`, then select a continuation that depends on both `y` and `e`.

For each fixed state, sensor outcome, and current placement, the continuation is selected separately for each SLO event. The child state is `z'` with probability `T(z,z')`, conditionally independent of the current event given `(z,a)`. The continuation risk is one after any prior or current violation; otherwise it is its conditional future risk. The signature includes sensor fee, placement and switching expense, and the transition-weighted continuation cost. This event-branch expansion aligns the frontier's admissible policies with the risk-price solver.

Componentwise Pareto pruning is valid within a fixed information state: if continuation `π` has no greater cost and no greater any-violation probability in every next state than continuation `π'`, substituting `π` in the corresponding `(inspection outcome, SLO event)` branch cannot increase the parent's expected cost or risk because all branch weights are nonnegative. Induction on remaining horizon establishes that the frontier retains a least-cost feasible deterministic policy for every root chance limit in exact arithmetic. Root randomization then optimizes over convex combinations of deterministic policy signatures. The state/history frontier can be exponential; no scalability guarantee is claimed.

## Validation

- Regression instance: two states, two actions, two binary sensors, two periods, nontrivial state transitions and action-dependent SLO event probabilities.
- Independent unpruned enumeration: 80,200 deterministic feedback policy trees.
- Corrected Pareto frontier and risk-price solver: both return expected cost `1.7419082056347026` and any-violation probability `0.8680453071432968`; the risk-price residual duality gap is `5.4669e-11`.
- Fixed small-case cross-check: 12 prelisted random seeds, each with two states, two actions, two binary sensors, horizon two. Both algorithms agree on feasibility for all 12; six are infeasible under the sampled chance bound. Across feasible cases, maximum absolute cost difference is `4.44e-16` and maximum absolute risk difference is `1.11e-16`.
- Additional action-policy evaluation check: the updated recurrent frontier policy evaluator reproduces risk-price reported total cost, inspection fee, and violation probability for seeds 3 and 7 within `1e-9`.
- Targeted tests: `PYTHONPATH=src python3 -m pytest tests/test_pandora_frontier.py -q` — 28 passed. Final repository suite: `PYTHONPATH=src python3 -m pytest -q` — 123 passed; `python3 -m compileall -q src scripts tests` and `git diff --check` passed.

The cross-check is synthetic implementation validation, not a workflow performance result, external validation, or a proof of floating-point correctness. Reproduce the 12 seeded cases with:

```bash
PYTHONPATH=src python3 scripts/validate_recurrent_frontier.py \
  --config configs/pandora_frontier/recurrent_frontier_crosscheck_20261212.json \
  --output results/pandora_frontier_20261212/recurrent_frontier_crosscheck_reproduced/cases.json
PYTHONPATH=src python3 -m pytest tests/test_pandora_frontier.py -q
```

The standalone artifact has a unique initial path at `results/pandora_frontier_20261212/recurrent_frontier_crosscheck_v2/cases.json`; inputs and code hashes are recorded there.

## Partial workflow-matrix bridge check

After the tiny validation, a preselected development-only batch attempted to compare the corrected frontier and risk-price solver on workflow-derived matrices. This was a correctness/integration check, not a policy-performance study. The batch manifest is `results/pandora_frontier_20261212/recurrent_frontier_workloads_crosscheck_v1/manifest.json`. Of 12 requested workflows, one completed after safe action reduction (32 original actions to 4 retained; 3 states, horizon 2; 17.94 s) and the solvers agreed to numerical precision. The next three cases timed out at 120 s with 8, 16, and 10 retained actions. A fifth case had a generated config but no result when the parent process was stopped, so it is classified unresolved; seven workflows were not started. The stop followed three consecutive timeouts and is an adaptive resource decision; it does not estimate a general timeout rate or an action-count threshold. No held-out instances were used. Reproduce the saved partial-run summary with:

```bash
python3 scripts/finalize_recurrent_frontier_workload_batch.py \
  --run-dir results/pandora_frontier_20261212/recurrent_frontier_workloads_crosscheck_v1 \
  --reason 'Reproduce the preserved interrupted-run manifest; do not rerun solves.'
```

This limited bridge check demonstrates agreement on one reduced workload matrix and rapidly rising runtime on several others. It does not establish workload-scale correctness or scalability. The exact event-feedback frontier is a tiny-instance oracle; the 12-seed synthetic checks and the single completed workload case are its supported validation envelope so far.

## Historical results and disposition

`results/pandora_frontier_20261211/development_v1b/` and `development_v2/` were generated by the earlier frontier recurrence. They remain preserved, but their recurrent values apply to a restricted class whose future decisions do not branch on observed SLO outcomes. They are not full-feedback recurrent optima and are excluded from the primary paper's RBRP claims. The paper's E4--E6 results use the distinct risk-price solver, which models observed SLO feedback; these results were not invalidated by this frontier-specific defect. The corrected frontier's workflow bridge check is partial as described above; its exact full-feedback validation is limited to tiny synthetic instances. The fix is a correctness correction to an existing comparator, not a novelty claim.
