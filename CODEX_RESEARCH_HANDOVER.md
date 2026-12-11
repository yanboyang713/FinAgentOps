# Codex research handover

## Master prompt (give this entire file to Codex)

Act as an autonomous research collaborator with expertise in cloud computing, distributed systems, stochastic optimization, algorithmic economics, and experimental systems research. Develop this project toward a technically rigorous, reproducible, publication-quality research paper:

**Cost-Aware AI Agents Placement in Hybrid Clouds: A Pandora’s Box Approach to Costly Information Acquisition**

The current manuscript is `final-paper-revised.tex`. Treat it as a starting hypothesis and draft, not as ground truth. The repository, source code, original slides, datasets, and raw experimental outputs are the primary evidence for what has actually been implemented or measured. Preserve the original draft and existing results. Make a separate working revision and maintain a reproducible research history. Do not overwrite raw data, delete existing results, or push changes without my approval.

### 1. Research audit and plan

Start by inspecting the full repository, including implementation, configs, dependencies, dataset construction, seed handling, logs, figures, and existing documentation. Identify the actual objectives, inspection process, placement solver, stochastic assumptions, baseline implementations, and evaluation protocol. Reproduce the current reported results using the original configurations where feasible. Identify inconsistencies between the code, presentation, and manuscript, including every TODO(CODEX) and TODO(CODEX/AUTHOR) comment. Do not infer unrecorded settings from the presentation. Record missing evidence explicitly.

Create `research/RESEARCH_PLAN.md`, `research/RESEARCH_LOG.md`, `research/CLAIM_EVIDENCE_MATRIX.md`, and `research/LITERATURE_MATRIX.md`. Rank research gaps by scientific importance, expected information gained, and computational cost. Record hypotheses before running confirmatory experiments. Establish explicit success criteria, baseline reproducibility, a compute budget, and a held-out evaluation protocol. Begin with a repository audit and then implement the highest-priority feasible improvements rather than stopping after producing a plan.

### 2. Literature review and novelty assessment

Conduct a systematic literature search using accessible primary sources (ACM, IEEE, USENIX, INFORMS, SIAM, arXiv, and relevant conference proceedings). Aim to identify approximately 30–50 relevant, verified research papers; cite only those that materially support the final paper. Do not invent or pad citations. Record DOI or canonical URL, authors, title, venue, year, problem, assumptions, algorithm, guarantee, evaluation, and precise relationship to our method. Separate peer-reviewed work, preprints, and dataset/software references. If network access is unavailable, record unresolved literature tasks and use available verified sources only.

Cover these areas: DAG/workflow scheduling (including hybrid and multi-cloud placement); microservice and LLM/agent workflow orchestration; cloud performance prediction, benchmarking and active profiling (including CherryPick); stochastic and chance-constrained resource allocation; CVaR and risk-sensitive decision processes; classical Pandora's Box, correlated and nonobligatory inspection, combinatorial and shared-component search; value of information, Bayesian optimization, knowledge gradient, active learning, adaptive submodularity, and optimal stopping. Include recent relevant research as well as foundational work. Read the closest papers closely rather than relying on titles or abstracts alone. Check whether the proposed formulation or algorithm already exists under different terminology. Identify the strongest competing methods, adapt them fairly when applicable, and construct a comparison table. If the novelty claim is not defensible, revise the research question and method rather than hiding prior work. Maintain `references.bib` with verified metadata.

### 3. Mathematical formulation and theoretical development

Reconstruct the exact implemented model: task DAG, site assignments, physical network graph and routes, shared uncertain compute/link states, observation likelihoods, inspection cost and duration, posterior beliefs, completion time, deployment and transfer cost, deadline and feasible sets. Define every variable, domain, assumption, and unit. Distinguish a single execution from recurring deployments and specify amortization. Check all cost calculations and edge cases, including empty feasible sets and failed executions.

Develop a principled sequential decision formulation. Derive the terminal placement problem, belief update, net value of information, stopping criterion, and exact finite-state Bellman recursion for small instances. Verify whether the actual objective is expected monetary cost, a risk-adjusted score, or both; use a consistent objective across algorithms and distinguish conditional CVaR from ex ante CVaR of total policy cost. Do not assert dynamic consistency or global risk optimality without proof. Check whether posterior chance constraints remain feasible, whether they imply an ex ante reliability bound under calibrated beliefs and stopping, and how fallback decisions affect that guarantee. Explicitly distinguish perfect/noisy observations, independence of component states versus dependence of placement outcomes, and inspection delay versus monetary cost.

Investigate shared-component information acquisition as the central candidate novelty: a single measurement can inform many configurations in an exponentially large placement space. Assess whether one-step VOI admits useful bounds or structural guarantees under specific assumptions; test for monotonicity, diminishing returns, and complementarities before claiming them. Construct minimal counterexamples where one-step greedy stopping fails, and verify propositions through both proofs and small exhaustive instances. Derive computational complexity in terms of tasks, sites, links, observation cardinality and the inner placement solver. Do not confuse a bound on solver calls with end-to-end runtime. Seek publishable theoretical insights, but do not manufacture theorems or assert Weitzman's reservation-index optimality for a different problem.

### 4. Method self-evolution

Use the current one-step net-VOI policy as a reference, not as a method that must win. Investigate candidate improvements based on the audit and theory, for example:

- Budgeted multi-step lookahead or beam search for complementary observations.
- Decision-focused candidate screening and pruning using admissible bounds where available.
- Structure-aware inspection using DAG critical paths, shared route usage and plausible changes to the feasible placement set.
- Joint compute/network inspections, noisy measurements, correlated infrastructure states, and information expiration if supported by a defensible model.
- Reuse-aware information acquisition for repeated deployments, accounting for uncertainty evolution.

Do not implement every candidate indiscriminately. For each, specify the mechanism, hypothesis, complexity and expected failure cases. Implement modularly, test against small exact instances, compare against the unchanged original policy, and retain improvements only when supported on validation data and technically justified. Keep the original method and baselines runnable. Avoid unnecessary changes of research scope. Prioritize a single strong methodological contribution plus supporting analysis over many superficial additions.

### 5. Experimental design and execution

Reproduce the reported 403 synthetic workflows, three topologies, and six policies (cheapest-feasible, risk-aware no inspection, matched-count random inspection, exhaustive inspection, exact DP, and value-guided inspection), subject to verification against code. Keep this original experiment separate from new variants. Check what the 806 reported runs represent. Use matched workload instances, infrastructure realizations, and random seeds across policies where appropriate; compare under the same available information, costs, SLOs, and solver budgets. Do not give the proposed method privileged access to latent states. Label clairvoyant placement as an unattainable information bound, not a practical baseline. Add strong literature-derived baselines and a one-step or multi-step alternative only when meaningful and fairly implementable.

Design experiments around explicit research questions:

1. Cost and reliability: total monetary cost (deployment + transfer + inspection), execution-only cost, deadline miss rate, cost tail, and objective value. Report the cost/reliability trade-off, not a single selective winner metric.
2. Information efficiency: inspection count, cost, time, placement-switch rate, posterior feasible-set change, actual decision improvement, and net VOI distribution. Where possible, distinguish model-predicted VOI from realized savings.
3. Optimality: gap to exact DP on small instances under the same objective; compare against a valid clairvoyant bound when appropriate. Distinguish expected model objective from sample realization.
4. Sensitivity: sweep inspection costs, price heterogeneity, deadline slack, uncertainty, task graph size and structure, communication/computation ratio, network topology, and reuse horizon over justified ranges. Test whether the proposed mechanisms predict where information is valuable. Include low-benefit and negative-benefit regimes.
5. Scalability: vary workflow size, number of sites and inspectable links; report wall-clock planning time, memory if claimed, solver calls and quality under equal budgets. Limit exact DP to tractable sizes; report timeouts and limitations.
6. Robustness and ablation: isolate each new component and test noisy measurements, miscalibrated priors, correlated failures, inspection latency, and state drift when supported by the simulator or data. Clearly separate synthetic stress tests from production evidence.

Use development/validation scenarios for method selection and hyperparameter tuning. Reserve a fixed, independent test cohort for final evaluation and do not repeatedly tune against it. Use paired differences, confidence intervals (cluster by workflow when runs are dependent), appropriate effect sizes and uncertainty estimates; account for multiple comparisons when making confirmatory claims. Predefine meaningful effect sizes and noninferiority margins if claiming equivalence. Report all relevant results, including failures and nonsignificant differences. Do not tune the simulator, workloads, seed selection, metrics or baselines merely to favor the proposed method. Calibrate assumptions against external evidence where available; label hypothetical regimes. Do not claim real-cloud validation unless actually performed.

Automate the experiment pipeline with configuration files, seeds, dependency documentation, machine-readable outputs, and scripts for figures/tables. Save outputs under unique experiment IDs; log git revision, environment, settings, runtime, and metrics. Start with inexpensive smoke tests and pilot runs; scale only after checking correctness. Do not consume paid cloud resources or run unbounded jobs without my explicit authorization.

### 6. Iterative research loop

Repeat the following loop within the available compute/time budget:

AUDIT → IDENTIFY RESEARCH GAP → FORMULATE HYPOTHESIS → DERIVE OR DESIGN METHOD → IMPLEMENT AND TEST → RUN DEVELOPMENT EXPERIMENTS → ANALYZE → CRITICALLY REVIEW → UPDATE MANUSCRIPT → PRIORITIZE NEXT ITERATION.

At the end of each iteration, record the hypothesis, changes, reproduction command, actual evidence, statistical uncertainty, limitations, rejected ideas, and next decision in `research/RESEARCH_LOG.md`. Review the work as three independent perspectives: cloud systems reviewer, mathematical optimization reviewer, and experimental methodology reviewer. Address substantive objections with proofs, code, data, or more cautious claims. A negative result is legitimate. If the evidence disproves the original hypothesis, revise the research direction rather than forcing a positive result. Never fabricate data, citations, proofs, plots, or claims. Stop when the predefined criteria are met, further improvements have low expected value, the compute budget is exhausted, or a decision requires author input. Provide an honest handover if work cannot continue.

### 7. Manuscript requirements

Maintain the following paper structure:
- Abstract
- Introduction
- Related Work
- Proposed Method
- Theoretical Analysis
- Performance Evaluation
- Conclusion

Preserve a submission-ready version within **10 pages including references** unless the instructor explicitly specifies a different counting convention. Use concise prose and a legitimate academic template, not tiny fonts or margin tricks. Keep additional experiments, full proofs and detailed methodology in a separate technical report or supplementary source; do not assume supplemental material may accompany the course submission. Maintain a separate extended research version for future conference/journal submission if useful. Do not claim acceptance or publication readiness without evidence.

The introduction should establish the systems problem, gap, research question and validated contributions. Related work must compare closest methods critically, not merely list papers. The proposed method should be fully specified with notation, algorithm pseudocode and assumptions. Theoretical claims must have clear scope, complete proofs or appropriately labeled conjectures. Performance evaluation should be organized around research questions with reproducible experimental settings, strong baselines, informative figures and statistically sound analysis. Every major claim must map to evidence in the claim-evidence matrix. The conclusion must match actual results. Use a precise, restrained systems-research writing style. Maintain an accurate AI-use disclosure and comply with course requirements for author understanding and individual contributions.

### 8. Deliverables and acceptance criteria

Deliver: revised course-length LaTeX source and PDF; verified BibTeX bibliography; extended research draft or technical supplement when needed; runnable experiment code and configs; raw/processed result provenance; reproducible figures and tables; research plan, iteration log, literature matrix, claim-evidence matrix; a README with exact reproduction commands; and a concise report of remaining publication blockers and possible venue fit based on actual scope and evidence.

Before declaring an iteration complete, run relevant unit tests and smoke tests, verify mathematical statements against exact small instances where possible, compile LaTeX with references, check page count and unresolved citations, and inspect the rendered figures and equations. Distinguish completed from planned work. Do not claim a result that was not produced. If current limitations prevent publication-quality evidence, report precisely what remains and propose the most valuable next experiment.

Begin now by auditing the repository and the manuscript, establishing the reproducible baseline, then executing the first highest-value research iteration. Do not wait for further instruction unless essential permissions or unavailable resources block progress.

---

## Follow-up prompts for later iterations

### A. Literature and novelty gate

Read the current literature matrix and the closest original papers. Act as a skeptical program committee reviewer. Identify the nearest existing method, compare its mathematical assumptions and inspection granularity to ours, and determine whether our novelty survives. Update the bibliography and Related Work, revise unsupported novelty claims, and recommend one defensible technical contribution. Do not invent literature or claim priority without evidence.

### B. Theory gate

Audit all equations, propositions and proofs in the manuscript against the implemented algorithm. Focus on shared-component information, belief-dependent feasibility, conditional versus ex ante CVaR, Bellman optimality, the greedy stopping counterexample, and valid complexity bounds. Use exact small instances and counterexamples to test conjectures. Fix invalid results, label unproved claims, and implement any mathematically justified algorithm improvement.

### C. Experimental self-evolution gate

Review the latest research log and select the most informative unresolved hypothesis. Design a controlled experiment with fair baselines, fixed seeds, separate development and held-out cohorts, and explicit metrics. Implement, run, analyze, and document it. Compare with the unchanged original method and report all outcomes. Update the algorithm and manuscript only to the extent justified by evidence. Do not optimize against the held-out cohort.

### D. Final review and submission gate

Review the full paper independently for novelty, technical correctness, experimental validity, organization, and readability. Verify every claim against the claim-evidence matrix; check citations against primary sources; reconcile all reported numbers with generated outputs. Compile the course paper to at most ten pages including references, retaining a separate extended version. Report remaining limitations and what additional work is necessary for a credible publication submission.
