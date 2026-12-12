# FinAgentOps Overnight Research Report — 2026-12-12

**Research title:** *FinAgentOps: Costly Information Acquisition for Cost-Optimal AI Agent Orchestration in Heterogeneous Hybrid Clouds*  
**Primary manuscript:** `manuscripts/extended/extended-paper.tex`  
**Compiled manuscript:** `manuscripts/extended/extended-paper.pdf`  
**Evidence class:** historical simulator results; synthetic finite-state policy calculations; tiny exact-policy checks; generated OAT workloads; no local GPU measurements.

## 1. Executive summary

The most important scientific outcome is negative: the current Risk-Budgeted Recurrent Pandora (RBRP) implementation has **not** demonstrated a novel or economically superior algorithm. On the complete H=1–3 development grid it matched the best-single compute-sensor policy, while the H=4/5 extension completed only two H=4 workflows before timing out and again showed a tie. The action-reduction optimization makes the exact finite-model solver faster on the measured synthetic workload set, but it preserves the same policy value and uses established POMDP action-elimination logic.

A separate audit found and corrected a correctness defect in the recurrent Pareto-frontier solver: its old recurrence did not branch future decisions on the observed SLO failure event. The corrected solver agrees with independent exhaustive enumeration on a tiny regression case and 12 seeded tiny models. A workflow-derived frontier cross-check completed one case and timed out on three others; it does not establish workload-scale exact-oracle practicality.

The manuscript now presents these findings without claiming novelty, global optimality, measured cloud savings, or general scaling. The final extended PDF is 17 pages including references. The desired publication contribution—a novel method with verified gains over strong practical baselines—remains an open research goal, not a result of this iteration.

## 2. Revisions, time, and computational resources

- Starting `HEAD`: `353a68deec388e7c680779b10a454ddbf65b9059`.
- The starting working tree was already dirty and contained earlier research changes. The user-provided untracked `Pandora’s Box.pdf` was left untouched and is excluded from the research changes.
- Ending revision: the local closeout commit containing this report and the final manuscript/evidence updates; no remote push was performed.
- Research was conducted in the supplied Linux environment on CPU only (Python 3.14.10; reported host CPU count 4). No GPU, CUDA, paid cloud, or paid service was used.
- Recorded CPU use for the H=4 extension was 254.35 user CPU seconds. The workflow-frontier bridge recorded approximately 363 CPU seconds for its one completed and three capped cases; the fourth configured case had no result and is unresolved. The 12-case tiny frontier reproduction used 2.47 user CPU seconds. The H<=3 sensitivity run reports 0.50 process user CPU seconds, although the values were produced earlier in this same overnight research window. Tests took about 15 seconds.
- Several initial H=4/5 runner invocations were stopped without producing data. They are retained as failed operational attempts, not counted as experimental results.
- Final closeout time and PDF SHA-256 are recorded at the end of this report. The commit ID is available from `git log -1`; the commit contains this report, so embedding its own ID here would require a self-invalidating amend.

## 3. Hypotheses and research questions examined

1. **Frontier correctness:** the risk-price solver appeared to be cheaper than the recurrent frontier despite a very small duality gap. Hypothesis: the solvers admitted different policy classes because only the price solver used the observed SLO event for future decisions. This was confirmed by exhaustive policy-tree enumeration; the frontier was corrected.
2. **Workflow-scale frontier feasibility:** action-equivalent pruning might make the corrected full-feedback frontier usable on workflow-derived matrices. This was supported for one four-action reduced case but not for several cases with 8–16 retained actions, which exceeded their caps.
3. **Horizon limitation:** the RBRP joint-versus-single tie at H<=3 might disappear at H=4/5. Two H=4 development cases still tied; the third timed out, and H=5 was not run. No broad conclusion is supported by this partial sample.
4. **Algorithmic objective:** a joint sensor policy could add value beyond the best admissible single sensor. The complete registered H<=3 grid found no positive joint increment, and two H=4 cases also tied within reported duality gaps. The available evidence does not justify further horizon-only tuning.

## 4. Public data, benchmarks, and parameter provenance

No new external dataset or GPU measurement was obtained during the recurrent-policy correction. The existing research registry contains:

- Generated Open Agent Traces (OAT) DAGs and token/API ledgers. These are benchmark-generated traces, not production cloud telemetry.
- Azure 2023 request arrival/token-length traces. They describe workload demand but do not identify the serving model, GPU, or queue/service decomposition.
- MLPerf Inference v5.1 configurations and two selected LoadGen detail logs. These report benchmark-specific aggregate latency information; they are not matched FinAgentOps service profiles or repeat-run estimates.
- A 500-request CPU BLIS trace replay on a synthetic H200 profile. This validates the replay adapter only; predicted GPU service performance was not measured locally or calibrated against an independent compatible run.
- MLPerf and public-system profiles, including Vidur/BLIS/Frontier-related sources, whose hardware, model, precision, engine, offered load, and metric compatibility must be checked before combining values.

For the economic matrices used here, workflow DAG/token/API fields are trace-derived; GPU throughput, availability priors, transition persistence, sensor likelihoods, inspection fees, model-quality equivalence, and several deadline/cost factors are synthetic or unmatched. The local Llama 3.1 8B FP8 proxy is not quality-equivalent to the traced GPT-4o/Claude API mixture. All values denominated in USD are scenario proxies, not measured provider savings.

## 5. Implementation changes

- Corrected `src/finagentops/simulation/pandora_frontier.py` so recurrent continuation policies branch on both the sensor outcome and the observed SLO failure/nonfailure outcome, and track whether a prior violation occurred.
- Corrected the recurrent policy evaluator in `scripts/run_recurrent_pandora_experiment.py` to evaluate the same feedback-dependent policy class.
- Added tiny exact-comparison and regression tests in `tests/test_pandora_frontier.py`.
- Added a workload-matrix frontier cross-check and partial-run finalizer: `scripts/crosscheck_recurrent_frontier_workload.py`, `scripts/crosscheck_recurrent_frontier_workloads.py`, and `scripts/finalize_recurrent_frontier_workload_batch.py`.
- Improved `scripts/run_recurrent_horizon_sensitivity.py` to emit workflow-start progress, checkpoint each completed workflow row, and preserve a partial cell when a cap is reached.
- Added a separate audit-view finalizer for the H=4/5 partial manifest, because its original generic provenance text incorrectly described the base H=2 configuration. The original manifest remains unchanged.
- Updated the extended paper and README to report the partial horizon and frontier evidence, clarify the policy-class correction, and retain the limitation that no novel economic improvement is established.
- Added/updated the task queue, decisions, research plan/log, algorithmic roadmap, evidence matrix, changelog, verification report, and manuscript revision log.

## 6. Mathematical findings and validation

### Recurrent policy-class correction

The price solver's declared state includes the current infrastructure belief, whether any past workflow violated its SLO, and the previous placement. It observes the per-episode SLO event and allows later placement/inspection to depend on that event. The old frontier aggregated failure probability without enumerating separate continuation choices after success and failure. The two solvers therefore did not optimize the same policy class.

The corrected frontier stores state-conditional cost/risk signatures and chooses continuations separately for each sensor outcome and observed SLO event. Componentwise cost/risk dominance is safe within a fixed information state because branch probabilities are nonnegative. Induction over the finite horizon gives the least-cost feasible deterministic policy represented by the frontier, and root randomization handles the shared ex-ante chance constraint. This finite-model argument does not imply a polynomial-size frontier; the history/signature space can grow exponentially.

### Exact checks

- One two-state, two-action, two-sensor, H=2 regression instance was exhaustively evaluated over 80,200 deterministic feedback policy trees. Corrected frontier and risk-price methods agree at cost `1.7419082056347026` and probability of any SLO violation `0.8680453071432968`; the price-solver residual duality gap is about `5.47e-11`.
- Twelve fixed-seed tiny models agreed on feasibility. The maximum absolute cost difference was `4.44e-16`; maximum risk difference was `1.11e-16`. Separate evaluator checks on seeds 3 and 7 reproduced price-solver cost, inspection fee, and risk.
- These are synthetic implementation cross-checks. They do not certify floating-point correctness generally, workload-scale optimality, simulator realism, or external validity.

### Economic interpretation

The risk-neutral value and shared chance-constrained policy value remain separate objectives. The finite pointwise-minimum certificate applies only when its feasibility assumptions hold. The previously verified network full-state EVPI range at the default synthetic penalty is about `$0.00001560`–`$0.00002276` across 45 cases, below the modeled `$0.0005` fee. In the integrated synthetic matrices, inspection value depends on whether the decision class is risk-neutral, deterministic shared-chance, or randomized shared-chance. These are conditional finite-model economic calculations, not measured or calibrated savings.

## 7. Experiments and quantitative results

### EVAL-03: H=1–3 and persistence sensitivity

The full development-only grid used H in `{1,2,3}`, state persistence in `{0,0.95,1}`, and the same 12 generated OAT workflow clusters. Costs, risk matrices, state priors, sensors, sensor fees, and chance limit were held fixed. The price-search solver compared no inspection, best single sensor, and joint two-sensor policy.

- In all 9 grid cells, the joint incumbent matched the best-single incumbent to reported precision for all 12 workflows; positive joint increments: 0/12 per cell. Differences smaller than the maximum residual duality gap `1.01e-8` are unresolved.
- The best-single candidate was the synthetic compute sensor in 12/12 workflows; it was actually acquired in 11/12. The availability sensor was never acquired.
- Mean best-single net value relative to no inspection was `$0.000553187` at H=1 (95% workflow-cluster intervals for rho 0, .95, 1: `[.000320800,.000794345]`, `[.000319765,.000796384]`, `[.000319142,.000792918]`). At H=2, means were `$0.002029621`, `$0.001450847`, and `$0.001358096` for rho 0, .95, and 1. At H=3 they were `$0.003490908`, `$0.002545060`, and `$0.002250435` respectively; the H=3/rho=0 interval was `[.002005007,.005054792]`.
- These workflow-cluster bootstrap intervals condition on fixed synthetic assumptions; they do not capture parameter or model uncertainty. No measured cloud savings are implied.

### EVAL-04: partial H=4/5 extension

The same 12 development workflows, cost/risk/action matrices, sensor likelihoods, `$0.0005` fee, and chance limit were evaluated at H in `{4,5}` with persistence fixed at `.95`. The run stopped at the first per-workflow timeout.

- Two H=4 workflows completed. Joint and best-single policy values matched at reported precision; both selected compute sensing only and met the `.10` risk limit. Residual gaps were `9.52e-9` and `7.76e-9`.
- Joint-solver runtimes were 18.69 s and 86.26 s, mean 52.47 s; no-inspection runtimes were 0.060 s and 0.162 s, mean 0.111 s.
- The third H=4 workflow reached the 120-second cap; H=5 and the remaining H=4 workflows were not run. Two observations are not an inferential sample. This documents a practical computational warning, not a general complexity law.

### CORR-04: workflow-derived frontier bridge

- One three-state workflow case (32 actions reduced to 4 under the proved identical-SLO-channel rule) completed in 17.94 s and matched the price solver: cost delta `-3.47e-18`, risk delta 0, price-solver duality gap `7.30e-10`.
- The next three cases reached 120-second caps with 8, 16, and 10 actions retained. The next case had a generated config but no saved result at interruption; seven further cases were unstarted.
- The parent batch stopped after the three consecutive timeouts. This adaptive stop makes the batch incomplete and the action counts are not a general threshold. The corrected frontier is demonstrated as a tiny exact reference, not a practical workflow-scale oracle.

### Prior solver-acceleration evaluation

The already completed paired action-reduction evaluation reports exact policy-value preservation within `1e-9`. On 12 development workflows, mean/median joint-solver speedups were 10.34x/4.90x (workflow-bootstrap 95% interval for the mean `[4.34x,19.00x]`); on 12 fresh internal generated workflows they were 8.87x/5.45x (`[5.33x,12.92x]`). Runtime excludes matrix generation. The fresh IDs are from the same generated OAT corpus, not external production workloads. This is compute-time improvement, not lower economic cost or policy improvement.

### EVAL-05: forced sensor value under matching policy classes

The registered optional-policy diagnostic used the same 12 development workflow matrices, fee, risk bound, and sensor models as EVAL-03. It completed H=1 for all 12 workflows and H=3 for two before the third H=3 case hit its 30-second cap. At H=1, the optional solver selected compute inspection in 11/12 and declined availability in all 12. H=3 is partial and does not support a cohort conclusion.

A post-hoc exploratory H=1 forced-sensor decomposition was added to distinguish each signal's gross value from the optional purchase decision. The first attempt (`forced_sensor_value_h1_dev_v1`) filtered a globally pruned frontier and could omit forced-sensor policies. Outputs v2–v5 and the first internal confirmation also mishandled the inspection fee; preserve those artifacts but do not use their economic values. Output v6 uses corrected fee accounting and is valid, but v7 is the authoritative development artifact because it also records complete fallback provenance. The corrected runner separates operating cost from the fee, computes gross value against the matching no-signal baseline, then subtracts exactly one fee. Direct observation-to-action enumeration matches the general one-sensor frontier on all 24 development and 24 held-aside sensor/workflow pairs; maximum absolute cost or risk difference is `1.39e-17`. An accounting regression was added.

Corrected development H=1 results at fee `$0.0005`:

- Risk-neutral compute gross VOI mean is `$0.000001064` (maximum `$0.000011294`); availability is numerically zero. Neither clears the fee.
- Deterministic shared-chance compute gross/net is `$0.00225327/$0.00175327` (11/12 positive), while availability is `$0.00023672/−$0.00026328` (0/12 positive).
- Randomized shared-chance compute gross/net is `$0.00074222/$0.00024222` (8/12 positive); availability is approximately `$0/−$0.0005` (0/12 positive). Optional exact policies select compute in 11/12 and availability in 0/12.

The EVAL-06 held-aside cohort is invalidated because its values used the fee-defective runner; its IDs are exposed and not reused. EVAL-07 selected a new pattern-balanced internal cohort before evaluation. On this corrected cohort, randomized compute net VOI mean is `$0.00006262` (7/12 positive), and availability net is `−$0.0005` in all 12. Deterministic compute net mean is `$0.00120793` (8/12 positive); availability mean is `−$0.00031904` (0/12 positive). The exact optional policy uses compute in 8/12 and availability in 0/12.

STAT-01 replaces the earlier bootstrap intervals, whose seed and resampling method were not saved. It uses 50,000 percentile replicates, seed `20261212`, resampling workflows with replacement within each of the three DAG-pattern strata (four rows per pattern, equal pattern weights). The randomized compute net-VOI interval is `[0.0000693967,0.0004305890]` on development and `[−0.0001367639,0.0002728586]` on the internal held-aside cohort. Paired compute-minus-availability intervals are `[0.0005693967,0.0009305890]` and `[0.0003632361,0.0007728586]`. Development excludes zero; held-aside includes zero. The runner, config, tests, and `forced_sensor_bootstrap_v2/summary.json` preserve the method and provenance; a second run to `/tmp` was byte-identical. These intervals are descriptive and conditional on pattern weighting and fixed synthetic matrices, not external generalization or uncertainty in the model assumptions.

The policy-class inclusion proposition in the manuscript is a standard finite-policy observation, not novel. All values are exact for these generated matrices but depend on synthetic, unmatched inference, state, observation, and fee assumptions; they are not measured savings. Corrected artifacts: development `results/pandora_frontier_20261212/forced_sensor_value_h1_dev_v7/results.json`; internal confirmation `results/pandora_frontier_20261212/sensor_value_confirmation_corrected_v1/results.json`.

## 8. Baselines and statistical method

The paper's comparisons include no inspection, best admissible single-sensor policy, joint two-sensor risk-price policy, historical posterior-risk score heuristic, exact finite shared-chance references, and imperfect-information/policy-value references where implemented. The action-reduction study pairs the same matrices and budgets with and without the safe preprocessing. The H<=3 study pairs each workflow across nine cells and uses workflow-cluster bootstrap intervals.

The paper does **not** implement or comprehensively compare every requested practical baseline (HEFT, RAO*, knowledge gradient, periodic/random/uncertainty-guided inspection, rolling horizon, and diverse budget-matched greedy policies) on one common resource-constrained problem. The exact frontier is a mathematical optimality reference on tiny cases; it times out on several workflow-derived instances. The previous RBRP “held-out” split had already been examined before method changes and is not fresh confirmation. The 12 fresh runtime IDs are internal to the same generated OAT corpus, not an independent external population.

## 9. Literature review and novelty assessment

The closest reviewed work includes classical Pandora's Box; generalized/correlated and nonobligatory inspection; Markovian Price of Information (M-PoI); Combinatorial Selection with Costly Information (CICS); constrained POMDP solvers including RAO*; standard belief-state and alpha-vector dynamic programming; LLMSched; Herschel; HEFT/CPOP; hybrid-cloud workflow scheduling; and cloud configuration/profiling systems such as CherryPick. Primary metadata and scope comparisons are in `research/LITERATURE_MATRIX.md` and the manuscript references.

The actual RBRP uses finite belief-state dynamic programming, a Lagrangian risk price, root randomization, and noisy paid observations. These are established mathematical tools. The workflow DAG/action cost connection is an application and integration distinction, not by itself a novelty proof. The observation-preserving action reduction has a proved sufficient condition but is a standard POMDP-style dominance technique. No independently verified novel algorithm, approximation guarantee, regret result, or superiority over strong practical baselines was established.

## 10. Negative results and unsuccessful approaches

- The joint sensor policy did not improve on the best single sensor in the complete H<=3 study; availability was not chosen.
- The longer-horizon extension timed out after two H=4 workflows and did not test H=5.
- The corrected exact frontier's workflow bridge completed only one case; subsequent cases timed out.
- A broad statewise “cheaper and safer” action pruning rule is invalid because the chosen action changes the observed SLO likelihood and can reveal state. It was replaced with a stricter identical-observation-kernel condition.
- Three early H=4/5 invocations were interrupted before producing data. No numerical conclusions are drawn from them.
- Several historical recurrent-frontier outputs were computed under a policy class that did not branch on observed SLO feedback. They are preserved but must not be interpreted as full-feedback recurrent optima.

## 11. Antigravity and independent review

No Antigravity review was obtained for the corrected current code or this manuscript revision. The known Antigravity CLI session-state path is read-only; no permission bypass or repeated retry was attempted. Earlier static Antigravity reviews apply to earlier revisions and do not independently validate the present frontier fix, EVAL-04, or the final manuscript. Current validation is Codex tests, enumerations, artifacts, and primary-source checks only. Agent agreement is not treated as proof.

## 12. Manuscript and simulated peer review

The extended manuscript was reorganized as an academic paper with abstract, introduction, related work, model/method, theoretical analysis, performance evaluation, discussion/limitations, conclusion, and references. It distinguishes the network simulator, inference-matrix prototype, RBRP, and exact finite oracles rather than claiming a fully integrated production system. The EVAL-04 partial result and CORR-04 timeout evidence are disclosed.

The simulated conference-review assessment is **major revision / weak reject in current form** for an algorithmic venue: originality is unresolved; the proposed method does not beat best-single sensing; public inference parameters are not matched/calibrated; the experiment set lacks several strong practical baselines and external workloads; the corrected frontier is expensive; and independent review is absent. Strengths are a coherent finite mathematical model, explicit shared-risk semantics, exact tiny checks, transparent negative results, and reproducible artifacts. No missing evidence was fabricated to address review risks.

## 13. Remaining limitations and future research priorities

1. Establish a quality/capability-matched external API/self-hosted inference comparison and compatible serving profile.
2. Validate finite shared GPU capacity, queueing, KV-cache, availability, provisioning rent, network and API costs using a compatible CPU simulator and independent benchmarks.
3. Define realistic, pre-deployment observation likelihoods, delays, fees, persistence and expiration from telemetry.
4. Identify whether shared component observations change feasible cost-risk workflow decisions before designing a more complex inspection policy.
5. Develop a structure-specific algorithm for shared-capacity, DAG-coupled placement and costly observations; prove its safe screening/decomposition properties and compare against CICS/M-PoI/RAO*/POMDP baselines.
6. Use a genuinely fresh evaluation source after freezing any successor; prior OAT splits are consumed and OAT is generated rather than production data.
7. Obtain independent mathematical and systems review of the corrected code and paper.

## 14. Reproduction commands

From the repository root:

```bash
PYTHONPATH=src python3 -m pytest -q
python3 -m compileall -q src scripts tests
git diff --check
PYTHONPATH=src python3 scripts/validate_recurrent_frontier.py \
  --config configs/pandora_frontier/recurrent_frontier_crosscheck_20261212.json \
  --output results/pandora_frontier_20261212/recurrent_frontier_crosscheck_reproduced/cases.json
PYTHONPATH=src python3 scripts/run_recurrent_horizon_sensitivity.py \
  --config configs/pandora_frontier/recurrent_sensitivity_dev_20261212.json \
  --output-dir results/pandora_frontier_20261212/recurrent_sensitivity_dev_reproduced
PYTHONPATH=src python3 scripts/run_recurrent_horizon_sensitivity.py \
  --config configs/pandora_frontier/recurrent_sensitivity_longer_dev_20261212.json \
  --output-dir results/pandora_frontier_20261212/recurrent_sensitivity_longer_dev_reproduced
latexmk -pdf -interaction=nonstopmode -halt-on-error extended-paper.tex
```

Run LaTeX commands from `manuscripts/extended/`. The sensitivity commands recompute scenarios and may stop at configured caps; use new, unique output directories. The partial CORR-04 batch can be rerun only as an explicitly incomplete exact-solver cross-check using `scripts/crosscheck_recurrent_frontier_workloads.py` and a fresh output directory. None of these commands should be described as GPU measurements.

## 15. Final validation and checkpoint

- Full tests: `PYTHONPATH=src python3 -m pytest -q` — **126 passed** after the frontier, runner, and bootstrap analysis changes.
- Compilation: `python3 -m compileall -q src scripts tests` — passed.
- Hygiene: `git diff --check` — passed.
- Tiny frontier reproduction: 12 cases validated; output is `results/pandora_frontier_20261212/recurrent_frontier_crosscheck_final_20261212/cases.json`.
- Extended manuscript: compiled successfully by `latexmk`; 17 PDF pages including references. All pages were rendered and visually reviewed; no unresolved citations or layout warnings were found.
- Final Git checkpoint: the closeout commit includes the paper, evidence analysis, results, and documentation. Changes remain local; no push was authorized.

### Closeout record

- Closeout time (EST): **2026-12-12 11:00, after the requested 10:00 deadline because the active environment resumed late**.
- Final `HEAD`: the closeout commit containing this report (see `git log -1`).
- PDF SHA-256: `40c7b6baf6ad533b659062c56a6f82c3c509d674feff81b0ce5b950c42cddadd`.
- Final page count: **17 pages including references**; letter size; 521,913 bytes.
- Visual inspection: **all 17 pages rendered and reviewed**, including the compact two-page reference list. Text extraction confirms the references section; build log has no unresolved-reference, overfull, or underfull warnings.
- Post-hoc STAT-01 analysis (no new workload experiment): 50,000 stratified bootstrap replicates, seed `20261212`, are reproducible byte-for-byte; output SHA-256 `b9f44a16f0138dc2396c302177711e1497247712e166cca6c0a2a65ef37b2482`. The internal held-aside randomized compute net-VOI interval includes zero; this remains synthetic evidence.
- CPU and integrity: no GPU, paid cloud, or external service used; Antigravity review unavailable and not retried. Novel algorithmic superiority remains unestablished. Final checkpoint details are recorded in Git after staging and validation.

## Continuation addendum: priced provisioning and sensor subsets (2026-12-12)

This addendum supersedes the earlier closeout PDF hash/page count above; it records bounded follow-up work performed after that manuscript checkpoint. The earlier research implementation findings and historical outputs remain unchanged.

- **JOINT-PROV-CHANCE-01:** A preregistered exact shared-chance evaluation of the same 384 synthetic cells, at per-slot rent 0.20 and ex-ante violation limit 0.10, completed all 384 cases in 40.68 CPU seconds. In 288 paired no-information-feasible cases, all-sensor net VOI was positive in 128 deterministic and 130 root-randomized policy cases. Mean incremental savings over best single were 0.01147 and 0.00625 normalized synthetic units on 296 comparable feasible cases. These are deterministic scenario-grid values, not measured savings or statistical estimates.
- **JOINT-PROV-SUBSET-01:** All eight sensor subsets and both policy classes were evaluated on the same 384 inputs, yielding 6,144 rows in 49.85 CPU seconds. The two compute signals explain nearly all of the randomized bundle value. Adding network to the compute pair yields a mean 0.00170 deterministic-unit gain in 13/296 feasible cases, while the randomized three-sensor policy matches the compute pair within `4.44e-16` on all 296 comparisons. Network-only deterministic net VOI is 0.00160 on average in 10/288 cases; randomized network-only value is zero to tolerance. These outcomes are specific to the synthetic action/cost/risk/observation model and do not establish a safe screening theorem.
- **Scientific interpretation:** The earlier network-only null finding remains correct for its original finite reference model. The expanded synthetic provisioning/chance model admits a small deterministic network contribution, so a general “network information has zero value” claim is unsupported. The randomized subset result motivates compute-aware screening, but gives neither a proof nor a scalable algorithm. The RBRP limitation and absence of practical superiority remain.
- **Artifacts:** Protocol commits `8e0802a` and `05778dd`; full run outputs and SHA-256 provenance are recorded in `research/RESEARCH_LOG.md`. Reproduction commands are in README. Failed/partial chance-run directories are preserved and explicitly superseded by the complete v3 output.
- **Validation:** Final suite passed 141 tests; Python compilation and `git diff --check` passed. The extended paper now has 22 pages, compiled twice with pdfLaTeX, and the full page montage and new table page were visually reviewed. Current PDF SHA-256 is `73e73893f9ea20fa2223fcf1a491902c19747e741677958e5e7b12614e71670e`. No new algorithm superiority, calibrated provider pricing, independent workload generalization, or statistical significance is established.
