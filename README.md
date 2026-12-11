# FinAgentOps: Costly Information Acquisition for Cost-Optimal AI Agent Orchestration in Heterogeneous Hybrid Clouds

FinAgentOps is a research framework for cost-efficient AI agent orchestration under infrastructure uncertainty and costly information acquisition. Its objective is to minimize end-to-end expenditure over agent placement, inference placement/architecture, communication, and information actions subject to quality, resource, availability, and service constraints. “Cost-optimal” describes this objective; it does not imply that the current heuristics or the general problem have a global-optimality guarantee.

The workload source is Open Agent Traces (OAT), a generated benchmark rather than production telemetry. Cloud prices, availability, link capacities, latency distributions, and failure penalties are modeled scenario inputs. CloudSim Plus contributes relative compute speed factors only; this repository does not claim production-cloud calibration or validation.

## Research objectives and questions

The research direction jointly considers (i) placement of interdependent AI agents, (ii) external API, self-hosted, and hybrid LLM inference, and (iii) whether to acquire information about computing performance, GPU availability, inference throughput, queueing, endpoint availability, and networks. The intended economic model includes placement-dependent inference, compute, communication, and inspection costs, while enforcing equivalent model-quality/capability requirements when execution architectures are compared. Recurring executions and finite information-validity periods are part of the planned sequential-decision model.

The main research questions are: when does an inspection change an economically meaningful orchestration decision enough to repay its cost; how do API, self-hosted, and hybrid execution alter that value under quality constraints; which exact or approximate combinatorial methods preserve decision quality as the action space grows; and how do repeated runs amortize inspection cost before information becomes stale? Pandora’s Box remains the primary theoretical foundation for costly sequential inspection, but method selection is open to dynamic programming, stochastic programming, decision-focused Bayesian optimization/knowledge gradient, decomposition, and approximation methods when justified by the structure and scale.

### Validated baseline and proposed extensions

Validated repository evidence is narrower than the framework direction: the current simulator models synthetic trace-derived agent DAGs, a placement-independent external API charge, heterogeneous site compute prices/speeds, uncertain network links, and paid link-state inspection. The corrected 3–50-site study and exact small-instance EVPI audit are documented below. An independent review found that the synthetic catalog has a fastest/lowest-effective-compute-cost site in each prefix and no finite capacity/queueing, structurally favoring co-location. The zero network-VOI result is therefore conditional on this catalog and workload, not evidence that site count or API charges alone explain the result. This negative result is retained as the baseline.

The initial self-hosted inference iteration now has a separate billing/latency utility module and a development-only reserved-GPU cost screen. It does **not** yet implement calibrated inference serving, GPU capacity, compute-side EVPI, or a local-vs-API quality comparison. The OAT traces include GPT-4o and Claude API work, so their observed costs remain a non-equivalent reference for the Llama 3.1 8B FP8 profile.

Proposed, not yet validated, extensions include quality-constrained API/self-hosted/hybrid inference, heterogeneous CPU/GPU capacity and queueing, placement-dependent inference costs, compute/inference/network inspections, information validity over recurring executions, and scalable optimization with explicit optimality-gap reporting. See the [research plan](research/RESEARCH_PLAN.md) for staged hypotheses and evaluation gates.

## Existing mathematical formulation and results

The reference simulator assigns tasks among the original three sites, routes communication over three network topologies, and exhaustively evaluates placements. It is preserved for reproducing the original study. A separate scalable simulator accepts nested site catalogs of 3, 5, 8, 10, 15, 20, or 50 sites and Full Mesh, Hub-and-Spoke, or Selective Peering graphs. It retains the cost, nested posterior mean/CVaR score, and chance constraint, but uses approximate coordinate descent and sampled worlds at larger scales; do not conflate its results with exact enumeration.

Information acquisition is modeled as a paid, noiseless reveal of a link's categorical good/degraded/failed state. The one-step policy inspects a link only when its expected posterior score improvement exceeds the inspection price. The exact adaptive policy is a finite dynamic-programming oracle for expected accumulated inspection charges plus terminal posterior score on the small modeled topology. Neither policy is established as a general method for reducing realized cost or optimizing ex-ante CVaR of total policy cost.

The historical core empirical setting has 403 conformant generated traces, three topologies, and 13 policies. Existing paired comparisons do not establish a general realized-cost benefit from inspection. See the [results summary](docs/project/RESULTS.md), [research plan](research/RESEARCH_PLAN.md), [evidence matrix](research/CLAIM_EVIDENCE_MATRIX.md), and [research log](research/RESEARCH_LOG.md).

## Repository layout

```text
src/finagentops/
  simulation/       Integrated workflow placement, network simulation, and inference economics
  workloads/        Pinned OAT download and DAG reconstruction
  evaluation/       Paired summaries, exact EVPI audits, and inference cost screens
  visualization/    Adaptive and poster figure generation
  baselines/        Legacy synthetic Pandora-style experiment
simulation/cloudsim/ CloudSim Plus project and committed compute profile
configs/             Versioned JSON experiment configurations
configs/site_catalog.csv  Reproducible synthetic multi-provider site profiles
data/raw/             Downloaded source data (ignored); revision metadata retained
results/              Historical and new run outputs, metrics, audits, figures
research/              Research plan, iteration log, literature and evidence matrices
manuscripts/
  source/             Preserved preliminary manuscript
  course/             Course paper source and compiled PDF (10 pages)
  extended/           Extended research paper and compiled PDF
  reports/            Earlier technical report
 docs/project/         Earlier project reports and presentation
 docs/poster/          Poster source, assets, and generated poster metrics/figures
 docs/archive/         Preserved earlier PDFs and course deliverables
tests/                 Exact small-instance mathematical verification
```

Top-level Python launchers (`integrated_experiment.py`, `oat_reconstruct.py`, `experiment.py`, and analysis/plot scripts) remain as backward-compatible entry points. New implementation belongs under `src/finagentops/`. Run commands from the repository root because relative data/config/output paths are interpreted from the working directory.

Historical output folders under `results/` are retained. Their naming reflects earlier project iterations; see [results/README.md](results/README.md) for provenance and classification. No historical results were regenerated in place during restructuring.

## Environment setup

The original three-site simulator, reconstruction, and bootstrap analysis use Python's standard library. The generalized scalable simulator uses NumPy for vectorized network evaluation. Python 3.10 or newer is required. Matplotlib is optional for figures; JDK 17 and Maven 3.x are optional for rebuilding the CloudSim Plus profile.

```bash
# Optional isolated environment
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[plots]'

# Without package installation, root launchers work directly:
python3 integrated_experiment.py --help
```

Install the `plots` extra only when regenerating Python plots. No cloud credentials or paid cloud resources are used. Maven resolves CloudSim Plus 8.0.0 if you regenerate the committed profile.

## Dataset acquisition and preprocessing

The reconstruction script pins OAT revision `dff8ed6331f5abf9ec8ad825088eeb4caa6715a`. Source data is downloaded beneath `data/raw/open-agent-traces/`; raw files are ignored by Git. The generated workload and reconstruction audit are written to `results/open_agent_traces/`.

```bash
python3 oat_reconstruct.py
```

The source collection contains 500 generated runs and 17,019 events. The default conformance filter excludes 97 deviants and retains 403 workflows: 170 sequential, 113 supervisor, and 120 parallel. Reconstruction keeps task metadata and handoff-size proxies, not prompts, completions, or reasoning text. Use `--include-deviants` only for an explicitly separate sensitivity study. `--data-dir`, `--output`, and `--audit` allow alternate locations.

## Run the primary simulator and baselines

The configuration file records the primary scenario parameters. Explicit command-line options override values in the JSON configuration.

```bash
python3 integrated_experiment.py \
  --config configs/primary_oat.json \
  --seed 6111 \
  --output-dir results/runs/primary_seed6111

# Small smoke run, isolated from the historical result directories
python3 integrated_experiment.py --seed 6111 --limit 3 \
  --output-dir results/runs/smoke_seed6111
```

The primary run evaluates all 403 workflows × three topologies × 13 policies (15,717 episode rows). Relevant flags include `--risk-weight`, `--inspection-cost`, `--alpha`, `--max-violation`, `--deadline-factor`, `--payload-scale`, `--limit`, and `--per-pattern-limit`. Do not use both workflow limit flags together. Every output directory contains episode, summary, topology comparison, audit, and metadata files.

The standalone legacy synthetic 9-pair baseline remains available:

```bash
python3 experiment.py --episodes 60 --seed 6111 --output-dir results/runs/legacy
```

It is a separate toy model and its results must not be pooled with OAT experiments. The Java `WorkflowPlacementSimulation` is also an earlier standalone prototype, not the primary Python experiment. Maven and JDK 17 are needed to compile or regenerate its profile.

## Reproduce comparisons and figures

Run independent state seeds to new, uniquely named directories. This avoids overwriting preserved historical runs.

```bash
python3 integrated_experiment.py --config configs/primary_oat.json \
  --seed 6111 --output-dir results/runs/paired_seed6111
python3 integrated_experiment.py --config configs/primary_oat.json \
  --seed 6112 --output-dir results/runs/paired_seed6112

python3 analyze_adaptive.py \
  results/runs/paired_seed6111 results/runs/paired_seed6112 \
  --output results/runs/paired_comparison.csv --bootstrap-samples 2000 --seed 600
python3 plot_adaptive.py results/runs/paired_comparison.csv \
  --output results/runs/paired_comparison.svg
```

The analysis pairs policies on shared workflow/state draws and bootstraps by workflow cluster. For the exact previously reported two-seed output, see `results/exact_adaptive/` and `results/exact_adaptive_seed6112/`. Poster tables are generated from those fixed historical inputs with `python3 poster_metrics.py`; the script writes under `docs/poster/generated/`.

## Generalized site-count scaling study

The separate `scalable_experiment.py` engine preserves the reference experiment and supports arbitrary catalog prefixes up to 50 sites. Profiles span private datacenters and AWS, Azure, and Google Cloud region/AZ scenarios. Prices, performance, availability, latency, bandwidth, and transfer charges are scenario inputs; approximate locations and links are synthetic. The catalog is not provider benchmarking. The adaptive policy screens three candidate links at each scale, so its VOI is not globally optimized across all links. Large-site mapping uses deterministic coordinate descent, not exhaustive search.

The locked primary config runs a paired cohort (15 workflows, 2 seeds, 32 sampled worlds, 3 topologies, 7 site counts) and writes 4,410 policy rows. The initially published `results/site_scaling_confirmatory/` and `results/site_scaling_development_pilot/` are preserved but **superseded**: their evaluator omitted same-site predecessor completion times, charged compute/API for tasks blocked by failures, and used a rounded-tail CVaR estimator. Do not use those runs for timing, failure-cost, chance-feasibility, or VOI claims. Corrected outputs are in `results/site_scaling_corrected_20261211/`.

```bash
python3 scalable_experiment.py --config configs/site_scaling.json \
  --output-dir results/site_scaling_corrected_20261211
python3 analyze_scaling.py results/site_scaling_corrected_20261211 \
  --output results/site_scaling_corrected_20261211/summary.csv \
  --bootstrap-samples 2000 --seed 7331
python3 plot_scaling.py results/site_scaling_corrected_20261211/summary.csv \
  --output results/site_scaling_corrected_20261211/site_scaling.svg
python3 audit_scalable_model.py --workflows-per-pattern 5 --workflow-offset 10 \
  --coordinate-rounds 1 --output-dir results/correctness_evpi_heldout_audit_20261211
```

`audit_scalable_model.py` enumerates every link/site-availability state and every placement for the three-site model, then reports one-link VOI and network/full-state EVPI. It is exact for the finite synthetic prior and small workload instances. Each corrected scaling run writes per-candidate gross/net VOI and placement-switch diagnostics alongside episode rows. The corrected 50-site Full Mesh contains 1,225 edges; exhaustive VOI evaluation over all such edges is not included in the primary run.

### Initial inference cost and compute-information model

`research/INFERENCE_PARAMETER_REGISTER.md` records the current source evidence and its limits. `src/finagentops/simulation/inference_economics.py` defines GPU/model eligibility, TTFT/prefill/decode/cold-start latency components, an M/D/1 queue approximation, mutually exclusive API-token versus self-hosted-instance/GPU-second billing, exact noisy-observation Bayesian VOI/EVPI, and a finite validity-block amortization benchmark. These are model primitives, not evidence of calibrated GPU performance. The expected-cost information utility enforces `0 <= noisy VOI <= EVPI`; posterior risk-score EVPI remains a separate objective.

The development-only screen compares OAT observed API charges with one published GCP `g2-standard-4` L4 instance-hour, without claiming equal model quality or verifying workload capacity. It excludes the 15 workflows listed in the held-out site-scaling metadata and reports only cost break-even sensitivity:

```bash
PYTHONPATH=src python3 -m finagentops.evaluation.analyze_inference_reference \
  --output-dir results/inference_economics_development_20261211
PYTHONPATH=src python3 -m finagentops.visualization.plot_inference_reference \
  results/inference_economics_development_20261211/summary.csv
```

The result files include `per_workflow_sensitivity.csv`, frequency/horizon `summary.csv`, `cost_break_even.svg`, and provenance/assumptions in `metadata.json`. In the 388-workflow development set, the cost-only break-even is about 58.4 workflows/hour at mean trace API cost, or 66.2/hour at median cost, for this one listed instance-hour price. This ignores throughput, queues, cold starts, outages, SLO penalties, disks, network, and quality. It is a price-amortization threshold, not a self-hosting recommendation. No compute-side economic EVPI is claimed until uncertain performance is linked to measured feasibility or cost outcomes.

Additional checked-in scenario configurations include `configs/payload_stress.json` and `configs/inspection_cost_low.json`. Their default output paths correspond to historical experiments; override `--output-dir` before rerunning to protect those results.

## CloudSim compute profile

The committed `simulation/cloudsim/compute_profile.csv` is used by the primary simulator. To regenerate it:

```bash
mvn -f simulation/cloudsim/pom.xml package
mvn -f simulation/cloudsim/pom.xml exec:java \
  -Dexec.mainClass=edu.project.hybrid.CloudSimComputeProfile \
  -Dexec.args=simulation/cloudsim/compute_profile.csv
```

This is a simulated relative-speed calibration, not cloud-provider benchmarking. The old `cloudsim-fullmesh/` path remains a compatibility symlink.

## Manuscripts

The preliminary manuscript is preserved at `manuscripts/source/final-paper-revised.tex` (also reachable through the root compatibility symlink). Working versions are `manuscripts/course/course-paper.tex` and `manuscripts/extended/extended-paper.tex`. Both embed their bibliographies and compile with pdfLaTeX:

```bash
(cd manuscripts/course && pdflatex -interaction=nonstopmode -halt-on-error course-paper.tex && \
 pdflatex -interaction=nonstopmode -halt-on-error course-paper.tex)
(cd manuscripts/extended && pdflatex -interaction=nonstopmode -halt-on-error extended-paper.tex && \
 pdflatex -interaction=nonstopmode -halt-on-error extended-paper.tex)
```

The course paper is capped at 10 pages including references. The extended paper is not page-limited. The standalone `manuscripts/references.bib` is a working bibliography file; the papers currently use embedded `thebibliography` entries. Verify all references and course AI-use disclosure before submission.

## Tests and validation

```bash
python3 -m unittest discover -s tests -v
python3 integrated_experiment.py --help
python3 oat_reconstruct.py --help
python3 analyze_adaptive.py --help
python3 plot_adaptive.py --help
```

The exact small-instance test checks a two-link complementarity example against exhaustive Bellman recursion. A smoke simulation checks package imports, paths, and output writing. For a baseline reproduction report and known mismatch, see [verification report](VERIFICATION_REPORT.md).

## Research status and next steps

The package organization and configuration layer are infrastructure changes; they do not alter the placement algorithm. A seed-6111 rerun reproduced five core comparison policies within `1e-12`, while `greedy_taskwise` initially differed in 115 of 1,209 mappings. A follow-up removed hash-order nondeterminism; the final rerun differs from the historical result in 82 mappings. Its source revision is still missing, so the remaining discrepancy is unresolved. The initial literature review found close agent-workflow scheduling work; a systematic 30–50 paper review and novelty assessment remain open.

The corrected run reproduces the small paired placement-cost decrease at 15–50 sites, with API charges at 97.9–98.4% of total. It finds no adaptive inspections or placement switches. The exact three-site audit finds zero one-link gross VOI across 105 candidates and zero all-link network EVPI in 45 workflow/topology cases. Mean full-state terminal risk-score EVPI is about $0.000106 per workflow, but roughly $0.0000867 (82%) is conditional-CVaR premium reduction under perfect information and can occur without a placement switch. Perfect information saves about $0.000019 in expected cost versus the exact risk-aware baseline, below the $0.0005 cost of one inspection. The three-site audit evaluated every link, but the site catalog structurally favors co-location; it does not validate screening under a non-dominated/capacity-constrained regime or validate coordinate descent gaps. Evidence remains conditional on the synthetic profiles, 15 workflow clusters, two scenario seeds for the scale run, and current cost model. See [corrected scaling results](results/site_scaling_corrected_20261211/summary.csv), [candidate diagnostics](results/site_scaling_corrected_20261211/candidate_diagnostics.csv), [exact EVPI audit](results/correctness_evpi_heldout_audit_20261211/summary.csv), [figure](results/site_scaling_corrected_20261211/site_scaling.svg), and [verification report](VERIFICATION_REPORT.md).

An independent review found that the saved corrected-scale cost and SLO outcomes are unaffected by cross-policy optimizer-cache reuse, but historical `policy_search_seconds` and `optimizer_score_calls` are contaminated and must not be used for runtime comparisons. The cache isolation fix and a regression test are in the current checkpoint. New exact-audit output separates cost savings for risk-neutral and risk-score-optimal mappings and records dirty-tree provenance. See [the review disposition](research/collaboration/reviews/VALIDATION-01_DISPOSITION.md) and [checkpoint smoke output](results/checkpoint_validation_20261211/).

The immediate inference research gate is a reproducible same-model local benchmark that logs model revision/precision, GPU SKU/memory, serving stack/version, input/output shape, arrival trace, TTFT/TPOT percentiles, queue delay, utilization, startup, and failures. The current trace API models remain a separate reference until capability parity can be supported. Then connect measured compute state to SLA/capacity feasibility and evaluate compute-only exact EVPI before joint or scalable inspection. For recurrent workloads, compare state validity/expiration and switching costs against horizons 1/10/25/50/100/500/1000. In parallel, SIM-01/02/03 and EVAL-02 remain necessary before stronger network-side claims. Existing evidence does not establish provider-performance gains or general cost savings.

## Multi-agent research collaboration

The shared working title is **FinAgentOps: Costly Information Acquisition for Cost-Optimal AI Agent Orchestration in Heterogeneous Hybrid Clouds**. Codex initially leads simulator/code, experiments, architecture, reproducibility, and integration. Google Antigravity (AGY) initially provides independent mathematical, literature, statistical, protocol, and implementation review. Both may challenge any claim. These roles do not make either agent authoritative: validate mathematical statements with derivations/tests and literature with primary sources.

Collaboration records live in `AGENTS.md` (shared rules), `research/TASK_QUEUE.md` (owner, dependencies, status, completion criteria), `research/DECISIONS.md` (durable choices), and `research/collaboration/{handoffs,reviews,proposals}/`. Significant outcomes should also update the existing research log, evidence matrix, literature matrix, research plan, and verification report where appropriate; do not copy their contents wholesale into the new coordination files.

### Check AGY availability and run a bounded review

Install and authenticate the official Antigravity CLI separately. This repository does not install or authenticate AGY for you. Check its version/session:

```bash
agy --version
agy login --status
```

The headless integration uses the official [single-prompt/print interface](https://antigravity.google/docs/cli/headless/) and [CLI flags](https://antigravity.google/docs/cli/reference/). From the repository root, review the current initial handoff and save a provenance-stamped response:

```bash
python3 scripts/delegate_review.py --dry-run
python3 scripts/delegate_review.py --task-id COLLAB-01 --timeout 900
```

The wrapper invokes `agy --print` with `--mode plan --sandbox --output-format json`, records UTC time, CLI version, Git `HEAD`, and whether the checkout was dirty, and writes a report under `research/collaboration/reviews/`. It does not bypass permissions or apply recommendations. It intentionally omits CLI stderr from saved reports because diagnostics can contain local details. Review output is untrusted advice; inspect it before use. Do not ask an unauthenticated agent to reveal or modify credentials. Use manual Markdown handoffs if AGY is unavailable, the sandbox/permissions block a task, or headless mode fails.

### Concurrent changes and review cycle

Claim a queue item and list owned files before work. For review-only tasks, prefer the wrapper and avoid changing the files under review until the response is captured. For concurrent implementation, preserve/commit current work and create separate branches or worktrees from a clean, recorded commit; this checkout may contain pending local research changes, so do not branch from it until those changes are handled. Do not edit the same files or write into the same result directory concurrently. Review diffs and evidence before integration; run relevant checks, update provenance/evidence records, and merge only after independent validation. Never execute arbitrary commands copied from an agent response.

Record wall-clock and local compute caps, solver/experiment budgets, held-out access, and allowed review rounds in each handoff. The initial collaboration task had a 900-second Antigravity cap (596 seconds used). The next simulator audit is initially capped at four hours wall time, two local CPU hours, exact cases up to 10,000 mappings, no full scaling rerun, and two revision rounds; expansion requires a decision-log entry.

The first cross-agent task is COLLAB-01, a read-only audit of DAG timing, simulator accounting, EVPI/VOI, candidate selection, solver gaps, and the next inference economics. Its brief and response are retained in `research/collaboration/handoffs/` and `research/collaboration/reviews/`. The initial review completed under `agy 1.5.28` with an authenticated Google OAuth session. Its report is `research/collaboration/reviews/agy_COLLAB-01_20261211T053849Z.md`; Codex’s independent evidence check and disposition are in `COLLAB-01_DISPOSITION.md`. It found important simulator/evaluation gaps now tracked in the task queue. AGY version/authentication availability is environment-specific and should be rechecked when delegating.

## References and citation

Key background includes Weitzman's Pandora's Box search, correlated and nonobligatory inspection, adaptive submodularity, CVaR optimization, heterogeneous DAG scheduling, hybrid-cloud workflow scheduling, and the pinned OAT dataset. Verified records and source links are maintained in `research/LITERATURE_MATRIX.md`; bibliographic entries are in `manuscripts/references.bib`.

For software use, cite the repository as:

> FinAgentOps: *Costly Information Acquisition for Cost-Optimal AI Agent Orchestration in Heterogeneous Hybrid Clouds*, research software (no archival DOI assigned).
