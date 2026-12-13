# Certified screening research session, 2026-12-12

## 2026-12-12 — Adaptive CBRIA

The current paper supersedes the static paper archived at 86afd46. One PDF contains eight main pages, one reference page and four supplementary pages. The historical record below applies to the previous version.

### Adaptive CBRIA and depth audit

Starting revision 86afd46, CPU only on Intel N100, Python 3.14.10. Solver and runner content hashes were recorded in TASK_QUEUE.md before the locked run. The lock was a local file record, without an external timestamp. Scripts and exact commands are listed in Appendix D. No GPU, paid service, independent reviewer or Antigravity retry. The lock and subsequent audits use new JSONL files with exclusive creation. No timed-out runs. The earlier evidence and all earlier implementation paths are preserved.

- Development crossed four pattern/deadline pairs, four fee levels and three nested quality tiers. A separate four-case validation charged 0.05, 0.20 and 1 by factor. The synthetic six-probe lock used 48 generator draws, seed 9473, method ordering 9472, paired resampling 9474. This is interpolation only. Execution coefficients are unchanged synthetic assumptions. Parameter order in cert03 outputs is pattern, deadline, compute marginal, correlation, network marginal, risk limit, fee and count. A null validation fee selects the explicit per-factor schedule.
- For the locked draws, full, static, root and adaptive search found 31 feasible and 17 infeasible cases. A two-probe policy found 29 feasible. On these 29, unrestricted search won once, tied 28 times and lost zero times. Mean total savings were 0.00002095 in normalized units. The only win used free probes. Neither economic superiority at positive fees nor measured cloud savings were demonstrated.
- Aggregate adaptive CPU of 465.859 ms improved on static at 537.619 but lost to the root-only 398.063. The 95% paired bootstrap interval for static minus adaptive crossed zero. Five additional shuffled rounds confirmed the root-only advantage. Timing includes preprocessing after table construction. The registered small timing study and subsequent controls had budgets of 300, 120 and 180 CPU seconds for each main split, risk audit and control respectively.
- A rational minimum-risk dynamic program checked feasibility at every depth on shared execution tables. Two cases with independent tasks and a tight deadline required depth three. Their optimum expected purchase counts were 1.0323 and 1.4939. This insight motivated a post-hoc depth-three comparison on all locked cases. It cannot be relabeled confirmatory.
- Adversarial review found that branch counts exaggerate savings under memoization. The common-risk requirement safely abstains when actions trade off service across worlds. The all-price proposition explains conservatism and does not imply a positive value when its sufficient condition fails. The smallest failure margin at depth two among the two newly feasible cases is 0.000275. Parameter misspecification could remove the effect. Neither theorem priority nor broad algorithmic superiority is established.
- Full validation and the archived hash are in VERIFICATION_REPORT.md. The final checkpoint is the commit containing this report and the PDF.

## Historical CERT-01 and CERT-02 record

The primary deliverable is the [paper](../manuscripts/extended/extended-paper.pdf). Start at a56c3d4. The locked solver, validation protocol and pre-validation development record are in f1d9e1c. The final commit adds the paper, results, analysis and timing control. Recover that revision with the Git command below. All prior studies remain historical evidence.

## Decision and result

The previous provisioning study identified little residual economic opportunity for network inspection. Reproducing that observation by solving every subset still requires exponential search. We tested a stronger proposition. Can a measurement be replaced before the search in every adaptive policy, up to weak improvements in expected cost and service risk? The two sufficient conditions and proofs are in Section 5. One conditions on all other probe kernels and bounds the operating loss of simulating a reading. The other removes an entire independent block after schedule pruning. Both require a randomized root policy, static finite worlds, conditionally independent outputs and observation-only adaptation. A changing state, action-dependent feedback or time consumed by inspection could invalidate the replacement. No claim extends to deterministic-only screening.

The solver in src/finagentops/simulation/cbria.py is a separate implementation. It leaves recurrent risk-price search and the Pareto benchmark intact. It prunes deployments statewise, screens sensors and solves the residual convex policy frontier. A shared ex-ante chance limit permits lottery components above the limit. An optimizer that imposed a posterior limit branch by branch would answer a different question. No resource-price decomposition was needed with only two sites and four tasks. General mixed-integer scheduling, recurrence and expiration remain outside this solution.

## Evidence and protocol

- Development uses the already examined 384 factorial cells from configs/joint_resource_voi/opportunity_screen_20261212.json with the priced provisioning overrides in scripts/run_cert01.py. All 16 routes, topological priorities and one or two slots per used site are eligible. Both synthetic two-task workflows arrive together. Section 6 specifies all rates, deadlines, fees and priors. Inputs contain no measured cloud parameters. The source of truth is the execution table generated by joint_resource_voi, with the prior rebuilt from rational decimal factors and checked against the generated probabilities.
- Results are JSON lines. Each CERT-01 row stores parameters in pattern, deadline, site probability, correlation, link probability, accuracy, fee order. Each solver records CPU milliseconds and histories, retained actions, removals and, when feasible, total, operating, risk, expected probe count, fee and rent. Rent is included in operating. Equal total does not imply equal decomposition. Null total denotes no returned feasible policy. No output was silently dropped.
- cert01_dev.jsonl is the failed 13-row prefix. A budget comparison at 0.10 caused a 2.74 versus 2.64 discrepancy at the next cell. The fixed solver uses a consistent 1e-12 tolerance. cert01_dev2.jsonl is the complete corrected replay. Scale and scale2 preserve earlier pilots. Use cert01_scale3.jsonl for the comparison with symmetry. Development was run before the freeze commit. The later exchangeability mode is inactive for three distinct probes.
- cert01_fresh.jsonl contains all 48 locked synthetic draws from f1d9e1c, seed 730921. No retuning. Confirmatory scope is interpolation under this generator only. The development grid is descriptive. For 22 feasible pairs, single minus CBRIA is 0.0015195 normalized units on average, 95% percentile interval 0 to 0.00419, 2/20/0 wins/ties/losses at 1e-8. Fees and risks are included in Table 1 or the fresh discussion. Risk is constrained separately from the penalty. No substantial economic advantage is established. Conditional reporting excludes infeasible pairs, including 26 fresh draws where unrestricted planning was infeasible.
- No feasibility mismatch or objective discrepancy above 1e-8 versus raw search in 384 development, 48 fresh and 16 scale cells. Existing Pareto oracle checked on development and fresh. Maximum replayed risk across returned solutions was 0.10000000000000003. No observed loss of the optimum. We did not label every discarded branch individually. Exact screening arithmetic uses fractions on the supplied values. Floating-point hull construction, probabilities and nearly tied schedules still require numerical care.
- Development removed the network probe in 288 cases. The singleton inequality also removed private compute in 28 of these, 14 feasible with positive bounds 0.0144–0.072. There were zero such compute deletions on fresh draws. The locked CPU hypothesis failed with 65.1 versus 52.43 ms on fresh draws despite 612 versus 1,296 histories.
- cert02.jsonl records 12 repeats of the two scale endpoints in four strata, shuffled seed 730922, using the same frozen solver and an additional block-only control. Timings include within-solver preprocessing. Excluded work includes common table generation and final replay. Median six-probe batch CPU was 11.422 ms versus 24.870 for symmetry and 128.409 for dominance. The stronger comparison yields 2.18x. Screening without symmetry needed 39.814 ms. Mean traced Python peak allocations were 48.78 versus 113.90 KiB for full versus symmetry in the separate scaling pass. Timing is machine dependent. Shuffled method ordering and repetition reduce noise. Small individual calls can read zero under the process clock.
- Intel N100, Arch Linux, Python 3.14.10, CPU only. Limits of 300 CPU seconds per CERT-01 split and 180 for timing audit. No benchmark timeouts. Plotting uses the noninteractive Agg backend after an interactive attempt stalled. No paid services, GPU or Antigravity attempts.

## Adversarial self-review

This was an internal review. Antigravity was unavailable due to quota. No independent external replication occurred.

1. A zero standalone score fails for parity and a correlated proxy may be useful even when its own resource is unused. The proof fixes all other potential responses within each group, preserving adaptive reach and later fees. The shared answer distribution is essential. An independent draw from an unknown world-specific conditional law would be inadmissible.
2. A deterministic policy can use a useless paid coin as randomization. The paper gives the explicit 1.1 versus 2 counterexample. Private root draws are essential to the proof. A bit with only future payoff relevance similarly defeats extrapolation to recurring workloads.
3. Comparing only to raw enumeration exaggerates acceleration. The strong control exploits interchangeable readings. The majority of the scale gain depends on an irrelevant link block and repeated probes. The primary three-probe timing hypothesis failed. No robust speed guarantee follows.
4. Single sensing permits lotteries across first probes. A fixed subset can adapt the schedule but cannot mix across subsets. RBRP at horizon one tests the restricted single-probe class. The unrestricted solver has more sensing options. Its cost edge measures an opportunity, not optimization superiority over an exact solver. One-step randomized heuristics cannot improve on the exact single-probe class. Multi-step greedy, beam, approximate constrained tree search and larger schedules remain unbenchmarked.
5. The tests include randomized tables, explicit tree enumeration, a risk-boundary regression, parity, correlated signals, redundancy and witness replay. The workload simulator is shared across solvers, so agreement cannot validate external economics. The uniform fee argument is a candidate theoretical contribution. Literature comparison has not established priority. Independent confirmation should use matched performance and observation data before a general systems claim.

## Reproduction from repository root

Use the repository Python environment with pytest and Matplotlib, plus latexmk and pdfLaTeX. The summary reads committed artifacts and regenerates Figure 1. Benchmarks use exclusive creation in a new temporary directory. The timing audit reads the committed scale3 design.

```sh
export PYTHONPATH=src
out=$(mktemp -d)
export MPLCONFIGDIR="$out/mpl"
python -m pytest -q
python -m compileall -q src scripts tests
python scripts/run_cert01.py dev "$out/dev.jsonl"
python scripts/run_cert01.py fresh "$out/fresh.jsonl"
python scripts/run_cert01.py scale "$out/scale.jsonl"
python scripts/time_cert02.py "$out/timing.jsonl"
python scripts/summarize_cert01.py
(cd manuscripts/extended && latexmk -pdf -interaction=nonstopmode -halt-on-error extended-paper.tex)
git log -1 --format=%H -- manuscripts/extended/extended-paper.pdf
sha256sum manuscripts/extended/extended-paper.pdf
```

The archived seven-page PDF has SHA-256 77bedf7e5a7b1ad90440d19d519ab7f88342e89f4252b97faf88fc50d511fa8b. Recompilation metadata may change the hash. All pages were rendered and visually checked. No unresolved references or layout warnings were present in the final log.
