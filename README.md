# FinAgentOps: Costly Information Acquisition for Cost-Optimal AI Agent Orchestration in Heterogeneous Hybrid Clouds

## 2026-12-13 — Internal adversarial review

The [current paper](manuscripts/extended/extended-paper.pdf) contains nine main pages, one reference page and ten supplementary pages. The [internal review](research/FINAL_ADVERSARIAL_REVIEW.md) gives a **weak reject** verdict. Exact arithmetic verified all 64 exposed cases after a mixed-number correction. Enhanced root search was faster overall than overlap pricing. An exploratory fee-dependent depth cap matched every tested optimum but fails a four-bit parity example. The defensible result concerns information bounds under a finite model.

## 2026-12-13 — Inspection bounds from common output mass

The historical paper at df9eefd contains nine main pages, one reference page and nine supplementary pages. A noisy probe can be bounded by an ideal measurement that either reveals the state or says nothing. A single order of these ideal probes bounds all shared service budgets. The [proofs, limitations and reproduction instructions](research/FEASIBILITY_GUIDED_THEORY.md) explain why this does not justify ranking real sensors by that order. The 64-case replay improves lower bounds without establishing a practical speed advantage.

## 2026-12-12 — Feasibility-guided CBRIA

The historical paper at ca2a9e5 covers feasibility-guided policy pricing, bounds on unfinished searches and the minimum inspection depth needed for a shared service limit. It includes eight main pages, one reference page and seven supplementary pages. FG-CBRIA agreed with the unrestricted reference on 64 synthetic cases. A strengthened root control ran faster overall. The separate two-profile shortcut calculated risk curves about four times faster than integer dynamic programming on this sample. See [results, restrictions and commands](research/FEASIBILITY_GUIDED_CBRIA_RESEARCH_REPORT.md).

## 2026-12-12 — Adaptive CBRIA

The historical manuscript at 41f7836 contains eight main pages, one reference page and four supplementary pages. Adaptive CBRIA tests whether even paid clairvoyance can justify a next probe without sacrificing service feasibility. Root-only screening was faster in the locked synthetic evaluation. Two cases required three probes on some paths. See [CERT-03](research/CERTIFIED_SCREENING_RESEARCH_REPORT.md) and Appendix D for reproduction.

## 2026-12-12 — Certified screening

The previous paper at 86afd46 studied CBRIA, a screening algorithm for randomized, shared-chance placement of concurrent workflows. The new benchmark uses small synthetic DAGs. Screening preserved the tested optima but added CPU overhead on three probes. Six probes with repeated readings showed a 2.18× solver speedup over symmetry reduction. See the [research record and reproduction commands](research/CERTIFIED_SCREENING_RESEARCH_REPORT.md).

FinAgentOps is a research framework for cost-efficient AI agent orchestration under infrastructure uncertainty and costly information acquisition. Its objective is to minimize end-to-end expenditure over agent placement, inference placement/architecture, communication, and information actions subject to quality, resource, availability, and service constraints. “Cost-optimal” describes this objective; it does not imply that the current heuristics or the general problem have a global-optimality guarantee.

The historical workload source is Open Agent Traces (OAT), a generated benchmark rather than production telemetry. Cloud prices, availability, link capacities, latency distributions, and failure penalties are modeled scenario inputs. CloudSim Plus contributes relative compute speed factors only; this repository does not claim production-cloud calibration or validation.

## Research objectives and questions

The research direction jointly considers (i) placement of interdependent AI agents, (ii) external API, self-hosted, and hybrid LLM inference, and (iii) whether to acquire information about computing performance, GPU availability, inference throughput, queueing, endpoint availability, and networks. The intended economic model includes placement-dependent inference, compute, communication, and inspection costs, while enforcing equivalent model-quality/capability requirements when execution architectures are compared. Recurring executions and finite information-validity periods are part of the planned sequential-decision model.

The main research questions are: when does an inspection change an economically meaningful orchestration decision enough to repay its cost; how do API, self-hosted, and hybrid execution alter that value under quality constraints; which exact or approximate combinatorial methods preserve decision quality as the action space grows; and how do repeated runs amortize inspection cost before information becomes stale? Pandora’s Box remains the primary theoretical foundation for costly sequential inspection, but method selection is open to dynamic programming, stochastic programming, decision-focused Bayesian optimization/knowledge gradient, decomposition, and approximation methods when justified by the structure and scale.

### Validated baseline and proposed extensions

Validated repository evidence is narrower than the framework direction: the current simulator models synthetic trace-derived agent DAGs, a placement-independent external API charge, heterogeneous site compute prices/speeds, uncertain network links, and paid link-state inspection. The corrected 3–50-site study and exact small-instance EVPI audit are documented below. An independent review found that the synthetic catalog has a fastest/lowest-effective-compute-cost site in each prefix and no finite capacity/queueing, structurally favoring co-location. The zero network-VOI result is therefore conditional on this catalog and workload, not evidence that site count or API charges alone explain the result. This negative result is retained as the baseline.

INTEG-01 connects 12 generated OAT workflows to synthetic API/GPU action-cost and SLO matrices and computes exact small-instance EVPI/VOI, including compute-side observations. This is a matrix-generation prototype, not a calibrated serving or resource-capacity model: the Llama 3.1 8B FP8 profile is synthetic/unpinned, differs in quality from the traced GPT-4o/Claude API mix, and omits shared GPU capacity and network costs. Its dollar values are scenario proxies, not cloud savings.

Proposed, not yet validated, extensions include quality-constrained API/self-hosted/hybrid inference, heterogeneous CPU/GPU capacity and queueing, placement-dependent inference costs, compute/inference/network inspections, information validity over recurring executions, and scalable optimization with explicit optimality-gap reporting. See the [research plan](research/RESEARCH_PLAN.md) for staged hypotheses and evaluation gates.

The recurrent risk-budgeted Pandora (RBRP) implementation is a finite-model constrained-POMDP solver, not a validated novel or superior policy. On the fixed 12-workflow development split it matched the best single compute sensor throughout H={1,2,3}, persistence={0,.95,1}; a longer H=4/5 extension stopped after two H=4 workflows and a timeout. Corrected H=1 forced-sensor accounting found compute-signal randomized net VOI in 8/12 development and 7/12 internal held-aside synthetic workflows. A reproducible pattern-stratified 95% bootstrap interval excludes zero in development but includes zero in the held-aside cohort; availability never clears the fee. The optional oracle selects compute in 11/12 development and 8/12 held-aside cases and availability in none. The corrected recurrent Pareto frontier matches independent exhaustive enumeration on tiny cases, but its workflow-scale cross-check also timed out on several reduced matrices. The implemented observation-preserving action reduction accelerates exact policy solving in the evaluated synthetic workflows without changing policy value; it does not reduce operating cost. Current evidence therefore does not establish the intended algorithmic novelty or economic superiority. The [extended manuscript](manuscripts/extended/extended-paper.pdf) and [overnight report](research/OVERNIGHT_RESEARCH_REPORT_20261212.md) give the evidence boundary and next research gates.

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

### Public inference and production agent traces

The benchmark registry keeps workload traces separate from measured serving profiles. Azure 2023 provides arrival times and input/output token counts but no model or serving measurements; MLPerf v5.1 provides system-specific benchmark results and the two selected LoadGen logs add only aggregate latency quantiles. A bounded FreeInference preview (CC-BY-4.0) was requested while Hub metadata reported revision `f65ece8f88f53e3d4e86766b565b8bc3f79344b1`; the dataset-server rows endpoint has no revision parameter, so only the raw preview SHA-256 identifies the analyzed bytes. Its compressed raw page is ignored by Git and is not bundled; exact parser-input reproduction from a fresh clone requires access to that raw artifact or a byte-identical response. The parser summarizes 100 returned session rows and nested sessions while omitting identifiers and model/provider label values from output. It is ordered/descriptive, not representative; reported provider latency is not GPU execution time or an isolated queue delay. The 6.12B-request Chutes dataset and separate FreeInference GPU telemetry were identified but not downloaded/joined. Provenance and limits are in the [benchmark audit](research/PUBLIC_INFERENCE_BENCHMARK_AUDIT.md), [parameter register](research/INFERENCE_PARAMETER_REGISTER.md), and derived [preview summary](results/public_benchmarks_development_20261211/freeinference_preview_summary.json).

To re-create the parser summary, fetch the same Hugging Face dataset-server query (`config=traces`, split `week_2026_05_17`, offset 0, length 100) and gzip the response to `data/raw/freeinference_agentic_trace/preview_week_2026-05-17_offset0_length100.json.gz`. The API does not support a dataset revision parameter, so this is a re-fetch, not a pinned query. Compare the downloaded bytes with the recorded content pin (`1ca6285f73ac9ce778c0925fa311b4993f9e5bae3786ddf051cec1e80aab5207`). Because raw files are Git-ignored, that exact historical input is not bundled in the repository; if the response differs, record a new versioned result rather than implying exact reproduction.

```bash
PYTHONPATH=src python3 -m finagentops.evaluation.public_dataset_trace_audit \
  --input data/raw/freeinference_agentic_trace/preview_week_2026-05-17_offset0_length100.json.gz \
  --output results/public_benchmarks_development_20261211/freeinference_preview_summary.json
PYTHONPATH=src python3 -m pytest -q tests/test_public_dataset_trace_audit.py
```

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

`audit_scalable_model.py` enumerates every link/site-availability state and every placement for the three-site model. It is exact for the finite synthetic prior and small workload instances. Posterior reoptimization reapplies the chance constraint separately inside each observation branch, so historical posterior score differences are diagnostics, not policy-level EVPI. The full-state expected-cost recourse is certified as risk-neutral EVPI when both the prior mean-cost action and pointwise statewise cost-minimum policy satisfy the shared 0.10 ex-ante chance limit. This certificate passes at tested penalties `$0`, `$0.05`, `$0.50`, and `$5`; the corrected zero-penalty EVPI is `$0.0000633` per workflow (95% workflow-cluster bootstrap CI `$0.0000480–$0.0000813`). Corrected point estimates and provenance are in [`results/chance_certificate_v4_20261211/`](results/chance_certificate_v4_20261211/). In general, deterministic perfect information does not upper-bound every deterministic noisy-signal policy under a shared chance constraint, because signal randomness can act as a lottery. In this audited model, the feasible pointwise-minimum policy is instead a lower bound for any signal/randomized policy on the same finite state/action cost table. Exact shared-budget evaluation of every link and all-link revelation reports zero expected-cost VOI and zero switches on this 15-workflow cohort ([results/shared_chance_voi_exact_v3_20261211/](results/shared_chance_voi_exact_v3_20261211/)). Against the modeled `$0.0005` one-inspection fee (an uncalibrated scenario input), the default-penalty EVPI bound is about 3.8% of the fee. The exact finite-policy helper and randomized-policy caveats are documented in [`research/FINITE_HORIZON_INFORMATION_MODEL.md`](research/FINITE_HORIZON_INFORMATION_MODEL.md). Workload-integrated noisy compute and coherent CVaR EVPI remain outstanding. Each corrected scaling run writes candidate diagnostics alongside episode rows. The corrected 50-site Full Mesh contains 1,225 edges; exhaustive VOI evaluation over all such edges is not included in the primary run.

The penalty sensitivity visualization is [`results/chance_certificate_v4_20261211/penalty_sensitivity_plot.pdf`](results/chance_certificate_v4_20261211/penalty_sensitivity_plot.pdf) (SVG also provided). Rebuild it with `PYTHONPATH=src python3 scripts/plot_evpi_penalty_sensitivity.py --input results/chance_certificate_v4_20261211/penalty_sensitivity.csv --output-prefix results/chance_certificate_v4_20261211/penalty_sensitivity_plot`.

To rerun an independent numerical check of the randomized shared-chance LP against explicit small-instance vertices and edges, use `PYTHONPATH=src python3 scripts/validate_randomized_policy_lp.py --cases 20000 --seed 20261213` (about 144 CPU seconds on the recorded machine; use `--cases 500 --seed 20261211` for a shorter check). This is solver validation on a seeded synthetic domain, not a workload result or a guarantee for all floating-point inputs.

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

### Exact shared-capacity information-value diagnostic

`src/finagentops/simulation/joint_resource_voi.py` is a small exact diagnostic model for two concurrent workflows, up to two sites, four tasks, eight latent states, and three binary observations. Its action oracle enumerates task routes and topological list priorities and applies earliest-available finite server slots. “Exact” means exact over that finite action/scheduling class, not over all possible resource-constrained schedules. All rates, prices, deadlines, fees, observation accuracies, rent, and priors are synthetic normalized assumptions; the workflows are generated rather than production traces. JOINT-CAP varies free fixed capacity. The optional JOINT-PROV extension adds a one/two-slot choice and per-episode slot rent, but does not model provider billing, provisioning delays, queueing arrivals, or rental amortization across episodes. The historical fixed-capacity behavior is preserved when `choose_provisioning=False`.

Reproduce the preregistered risk-neutral and shared ex-ante chance grids, pairwise sensor decomposition, and capacity sensitivity with new output directories:

```bash
PYTHONPATH=src python3 scripts/run_joint_resource_opportunity_screen.py \
  --config configs/joint_resource_voi/opportunity_screen_20261212.json \
  --output-dir results/joint_resource_voi_20261212/opportunity_screen_rerun
PYTHONPATH=src python3 scripts/run_joint_resource_chance_screen.py \
  --config configs/joint_resource_voi/shared_chance_policy_screen_20261212.json \
  --output-dir results/joint_resource_voi_20261212/chance_screen_rerun
PYTHONPATH=src python3 scripts/analyze_joint_resource_complementarity.py \
  --risk-neutral-reference results/joint_resource_voi_20261212/opportunity_screen_rerun/results.csv \
  --output-dir results/joint_resource_voi_20261212/complementarity_rerun
PYTHONPATH=src python3 scripts/run_joint_capacity_sensitivity.py \
  --config configs/joint_resource_voi/capacity_sensitivity_20261212.json \
  --output-dir results/joint_resource_voi_20261212/capacity_rerun
python3 scripts/plot_joint_capacity_sensitivity.py \
  --input results/joint_resource_voi_20261212/capacity_sensitivity_v1/results.csv \
  --output-prefix manuscripts/extended/figures/joint-capacity-sensitivity
python3 scripts/run_joint_provisioning_screen.py \
  --config configs/joint_resource_voi/provisioning_screen_20261212.json \
  --output-dir results/joint_resource_voi_20261212/provisioning_screen_rerun \
  --max-cpu-minutes 10
MPLCONFIGDIR=/tmp/finagentops-mpl python3 scripts/analyze_joint_provisioning_screen.py \
  --input-dir results/joint_resource_voi_20261212/provisioning_screen_rerun
```

In the earlier fixed-capacity JOINT-OPP grid, the two site-compute probes matched the three-sensor oracle; under its synthetic shared `P(any workflow late) <= 0.10` constraint, the two compute probes beat the best single sensor in 38/112 comparable feasible cells. That grid has average risk-neutral deadline violation 0.5795 and treats added slots as unpriced. The later priced-provisioning/chance subset study finds a small deterministic network contribution in 13/296 cases, while the randomized full bundle matches the compute pair. These are deterministic scenario results without confidence intervals, not measured cloud savings. See the dated research log and exact output manifests for model-specific interpretation.

The priced-provisioning screen evaluates 1,152 deterministic cells and reports costs by fixed activation, per-slot rent, service, transfer, and deadline penalty. At synthetic rents of 0.05/0.20/0.50 normalized units per slot/episode, exact adaptive inspection improves on the strongest optional single-sensor policy in 68/84/106 of 384 cells; mean incremental value is 0.00527/0.00524/0.01122 units. The follow-up shared-chance frontier at rent 0.20 finds all-sensor net value over no inspection in 128/288 deterministic and 130/288 randomized feasible cells, but all sensors improve on best single in 86/296 and 80/296 comparisons, with mean incremental gains 0.01147 and 0.00625 synthetic units. This is a small exact finite-model diagnostic, not measured cloud savings or evidence of a scalable method. The deterministic factorial is not a statistical sample, so no population confidence intervals apply.

Reproduce the frozen shared-chance run and its accounting summary with:

```bash
python scripts/run_joint_provisioning_chance_screen.py \
  --config configs/joint_resource_voi/provisioning_chance_screen_20261212.json \
  --output-dir results/joint_resource_voi_20261212/provisioning_chance_reproduced
python scripts/analyze_joint_provisioning_chance.py \
  --input results/joint_resource_voi_20261212/provisioning_chance_reproduced/results.csv \
  --output results/joint_resource_voi_20261212/provisioning_chance_reproduced/summary.json
```

The subsequent sensor-subset diagnostic evaluates all eight subsets on those same registered cells (no additional parameter tuning):

```bash
python scripts/run_joint_provisioning_sensor_subsets.py \
  --config configs/joint_resource_voi/provisioning_sensor_subsets_20261212.json \
  --output-dir results/joint_resource_voi_20261212/provisioning_sensor_subsets_reproduced
python scripts/analyze_joint_provisioning_sensor_subsets.py \
  --input results/joint_resource_voi_20261212/provisioning_sensor_subsets_reproduced/results.csv \
  --output results/joint_resource_voi_20261212/provisioning_sensor_subsets_reproduced/summary.json
```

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

## Manuscript and research direction

The sole active publication manuscript is [`manuscripts/extended/extended-paper.tex`](manuscripts/extended/extended-paper.tex). The prior course submission and its compiled PDF/build files are archived in [`manuscripts/archive/course-submission-2026/`](manuscripts/archive/course-submission-2026/) and remain recoverable from Git history. The preliminary source is retained at `manuscripts/source/final-paper-revised.tex`. The paper uses an embedded bibliography and compiles with pdfLaTeX:

```bash
cd manuscripts/extended
pdflatex -interaction=nonstopmode -halt-on-error extended-paper.tex
pdflatex -interaction=nonstopmode -halt-on-error extended-paper.tex
```

The extended paper has no course page limit. It separates the validated finite network inspection audit, the corrected scalable heuristic, synthetic workload-to-inference cost matrices, and the RBRP recurring-policy experiment. The Dec. 12 authorized follow-up adds an exact observation-preserving placement-action reduction and paired CPU solver timings; it does not establish lower operational cost, economic VOI, or a novel general algorithm. The full evidence and method limitations are in the active paper and `research/ALGORITHM_DIAGNOSIS_20261212.md`. The active source and generated PDF are `manuscripts/extended/extended-paper.tex` and `manuscripts/extended/extended-paper.pdf`.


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

The package organization and configuration layer are infrastructure changes; they do not alter the placement algorithm. A seed-6111 rerun reproduced five core comparison policies within `1e-12`, while `greedy_taskwise` initially differed in 115 of 1,209 mappings. A follow-up removed hash-order nondeterminism; the final rerun differs from the historical result in 82 mappings. Its source revision is still missing, so the remaining discrepancy is unresolved. The targeted literature matrix now contains 40 distinct academic publications/preprints plus dataset, simulator, benchmark, and provider records, including IPCO 2019 Markovian Price of Information, SODA 2026 CICS, NeurIPS 2024 cost-aware Pandora's Box Gittins index work, LLMSched's uncertainty-aware compound-workflow scheduling, Herschel's on-demand profiling, and the CPU-executable Frontier simulator. It is not yet systematic: comprehensive screening, full-text comparison of nearest agent-scheduling/inference works, and novelty assessment remain open.

The corrected run reproduces the small paired placement-cost decrease at 15–50 sites, with API charges at 97.9–98.4% of total. It finds no adaptive inspections or placement switches. In the exact three-site audit, all 105 link signals produce zero expected-cost improvement under the exact shared-budget economic policy oracle; the legacy branchwise posterior risk-score method is a separate objective. The historical `$0.000106` full-state score difference is a branchwise conditional-CVaR score change, not policy-level risk EVPI. Expected-cost EVPI is certified at penalty `$0.05` (`$0.0000191`, paired 95% cluster CI `$0.0000178–$0.0000203`) and, after correcting the certificate, at zero penalty (`$0.0000633`, paired 95% cluster CI `$0.0000480–$0.0000813`). At the historical `$0.05` setting, the feasible pointwise-minimum policy proves that no information policy over the same finite state/action cost table can repay one `$0.0005` fee in a single execution; the zero-penalty bound is also below that fee. This sufficient bound does not transfer to a revised compute-state/cost/action model, recurring executions, or a CVaR policy objective. The [penalty sensitivity outputs](results/chance_certificate_v4_20261211/penalty_sensitivity.csv) show dependence on the uncalibrated failure charge. The site catalog structurally favors co-location and does not validate candidate screening under a non-dominated/capacity-constrained regime or coordinate descent gaps. Evidence is conditional on the synthetic profiles and 15 workflow clusters. See the [historical audit](results/correctness_evpi_heldout_audit_20261211/summary.csv), [current audit interpretation](research/FINITE_HORIZON_INFORMATION_MODEL.md), and [verification report](VERIFICATION_REPORT.md).

**Review correction (2026-12-11):** A reduction in expected posterior conditional-CVaR can occur with a fixed placement and unchanged expected expenditure. Such a risk-score change is not monetary VOI. New scalable adaptive inspections are gated by expected operating-cost reduction net of the fee; candidate records separately expose expected-cost VOI and nested risk-score changes. Branchwise posterior chance constraints break the standard policy-inclusion argument for the posterior score deltas. A deterministic noisy signal may also randomize actions under a shared chance budget, so deterministic perfect-information recourse is not always an upper bound; a finite randomized LP oracle and counterexample are tested. The exact full-state expected-cost certificate passes at all four audited failure penalties after checking prior feasibility and aggregate feasibility of pointwise minimum-cost recourse. Exact shared-budget signal-policy optimization has been run for every deterministic link-state signal and joint network disclosure; the integrated synthetic 12-matrix workload prototype records risk-neutral net noisy VOI `−$0.0004898` (0/12 positive), deterministic shared-chance net VOI `$0.0033469` (11/12), and randomized shared-chance net VOI `$0.0007706` (11/12). Each uses its own no-information baseline; these are uncalibrated proxy calculations, not cloud savings. See [independent review disposition](research/collaboration/reviews/OVERNIGHT-CHANCE-EVPI-REVIEW-01_DISPOSITION.md), [chance-constraint note](research/FINITE_HORIZON_INFORMATION_MODEL.md), and D-027/D-029.

The corrected common-draw 95% workflow-cluster bootstrap estimates risk-neutral one-execution EVPI at the historical uncalibrated `$0.05` failure charge as `$0.0000191` (`$0.0000178–$0.0000203`), below the modeled uncalibrated `$0.0005` inspection fee. Across the 45 certified instances at that penalty, EVPI ranges from `$0.00001560` to `$0.00002276`, all below fee. At the `$0.50` penalty, mean EVPI `$0.0002440` remains below fee; only the `$5.00` sensitivity (`$0.0024928`) exceeds it. This is a bound for the audited synthetic state/action table only. Following a partial independent review, the randomized-policy LP passed 20,000 seeded three-signal/four-action comparisons against explicit vertex/edge enumeration under a scale-relative tolerance; this is finite numerical validation, not a proof for arbitrary floating-point inputs. Before the noon evidence freeze, the full software suite passed 91 tests and Python compilation succeeded. The current primary extended manuscript compiles to 12 pages; course source/PDF are archived, not actively maintained. No tests or experiments were rerun after the freeze. See [overnight report](research/OVERNIGHT_RESEARCH_REPORT_20261211.md) and [verification report](VERIFICATION_REPORT.md) for provenance and limitations.

Scalable-simulator `predicted_latency_ms` now denotes mean completion latency conditional on every task completing; `predicted_completion_probability` is reported separately, and latency is null when none of the modeled worlds completes. Failure detection/termination delay remains unmodeled. Do not interpret that field as end-to-end latency for failed workflows.

An independent review found that the saved corrected-scale cost and SLO outcomes are unaffected by cross-policy optimizer-cache reuse, but historical `policy_search_seconds` and `optimizer_score_calls` are contaminated and must not be used for runtime comparisons. The cache isolation fix and a regression test are in the current checkpoint. New exact-audit output separates cost savings for risk-neutral and risk-score-optimal mappings and records dirty-tree provenance. See [the review disposition](research/collaboration/reviews/VALIDATION-01_DISPOSITION.md) and [checkpoint smoke output](results/checkpoint_validation_20261211/).

The owner authorized CPU-only research through 10:00 AM EST on 2026-12-12. The source baseline for the overnight branch is `353a68d`; the earlier infrastructure/economic evidence checkpoint `928737f` remains the frozen reference for historical claims. The current follow-up investigates exact solver reduction; its results are in the dated algorithm diagnosis and overnight report. The next research gate is not to tune for information value: first establish that a workload/state model contains economically distinguishable sensor-dependent recourse, then compare against exact and strongest practical baselines. Further GPU serving measurements require authorized physical hardware; no paid cloud is used. Existing evidence still does not establish provider-performance gains or general cloud savings.

### CPU-only overnight iteration: public profiles and recurrent information DP

The 2026-12-11 development iteration adds a source-qualified public benchmark registry and an exact small finite-state belief DP for noisy infrastructure inspection over recurring workflow decisions. The DP is cross-checked against direct trajectory/policy enumeration on a fixed two-period case and 12 seeded randomized two-period cases; this validates the small solver only. The Azure 2023 traces supply request timestamps and token counts, not model performance. The MLPerf v5.1 Llama 3.1 8B Server summary includes heterogeneous aggregate throughput rows; linked LoadGen logs add aggregate E2E, TTFT, and per-output-token quantiles for two configurations. No log is transformed into individual request data, and the differing profiles are not treated as a controlled hardware comparison. BLIS v0.24.2 was built and run for a five-request CPU smoke scenario; this verifies the external simulator CLI only, not its GPU predictions. Vidur, LLMServingSim, LLMServingSim2.0, LLM-Emu, and Frontier were identified as alternatives but not installed/run. Frontier supports stateful-agent simulation and CPU execution with precompiled profiles; its current README lists full-feature profiles for H800 and RTX PRO 6000. Our MLPerf registry includes an 8x RTX PRO 6000 Blackwell result, but that entry uses FP4/TensorRT and has not been matched to Frontier's profiles, precision, software or workload. Frontier's reported 16-H800 validation remains author-reported and unverified here. Profile requirements and limitations are summarized in the benchmark audit and inference register. See [public benchmark audit](research/PUBLIC_INFERENCE_BENCHMARK_AUDIT.md) and [parameter register](research/INFERENCE_PARAMETER_REGISTER.md).

The recurrent DP correctly conditions a noisy signal on the current finite latent state, propagates the posterior through a Markov transition, includes switching costs in continuation value, and allows at most one paid sensor per execution. It is an exact small-instance method, not a scalable approximation or calibrated compute-EVPI result. The current 48-cell synthetic sensitivity output uses arbitrary cost units and assumptions; its positive information values are mathematical examples, not evidence of savings on deployed clouds. A separate break-even identity covers static perfect information to horizons through 1,000 executions. A preregistered CPU profile of the exact Markov DP completed only through horizon 9 under a 3-second per-solve cap; horizons 10–20 timed out in the tested synthetic model. This implementation-specific diagnostic motivates approximations but is not an asymptotic proof. A second 48-cell deterministic comparison found a positive exact-DP-over-myopic cost gap in 25 cases (maximum 8.4311 units); at persistence .99, fee 2, horizon 3, the myopic one-period rule stops at cost 9 while exact recurrent inspection costs 6.94304. The action-lookahead gap was zero on that fixed grid, but an additional synthetic counterexample showed 18.5331 versus 14.6645 cost under myopic versus continuation-optimal action selection. A separate exact two-bit example disproves general submodularity of joint gross VOI: each single sensor is worth 0.25, while the pair is worth 0.75; these are mathematical counterexamples, not infrastructure findings. Full protocols and result JSON are documented in [the finite-horizon model note](research/FINITE_HORIZON_INFORMATION_MODEL.md).

**ALG-02 overnight follow-up (2026-12-12):** Exact RBRP still ties the best single-sensor policy on every previously examined workflow; the availability observation does not change the decision under the current instant-API-fallback model. Broad placement pruning by statewise cost/risk dominance was rejected because placements also affect the likelihood of observed SLO outcomes. A stricter reduction is exact only when switching cost is zero and the competing placements have identical per-state SLO observation distributions. In paired exact-solver measurements, that reduction preserved expected operating cost, inspection fees, and violation risk within `1e-9` on all 12 development and all 12 fresh internal generated workflows. Joint-solver mean speedups were 10.34x and 8.87x, respectively; fresh internal median speedup was 5.45x (workflow bootstrap 95% CI for mean 5.33x–12.92x). This is inner solver runtime excluding matrix generation, not operating-cost savings, external production validation, or a novel general POMDP algorithm. See the primary paper's E5 section and the frozen paired artifacts under `results/pandora_frontier_20261212/`.

**CORR-04 correctness correction (2026-12-12):** An audit found that the earlier recurrent Pareto-frontier routine did not condition future decisions on the observed SLO event, unlike the recurrent risk-price solver. The frontier now branches on both sensor outcomes and SLO events. On a tiny two-sensor instance it matches unpruned enumeration of 80,200 deterministic policy trees; a separate 12-seed, two-state/two-action cross-check matches the risk-price solver to floating-point precision. Older `development_v1b` and `development_v2` frontier outputs are preserved as restricted no-SLO-feedback policy results and must not be read as full-feedback recurrent optima. The paper's E4–E6 results use the risk-price solver and are unaffected. This repairs an exact reference implementation; it does not add a novel method or workflow-performance evidence. See `research/RECURRENT_FRONTIER_CORRECTION_20261212.md` and `research/PANDORA_FRONTIER_METHOD.md`.

Recompute the saved paired summaries without rerunning optimization, and regenerate the vector plot:

```bash
python3 scripts/verify_action_pruning_results.py
MPLBACKEND=Agg python3 manuscripts/extended/figures/plot_action_pruning_runtime.py
```

The exact-solver benchmark implementation is `scripts/benchmark_dominated_action_pruning.py`; its configs, selected IDs, input hashes, and raw paired runtimes are stored in the dated results directory. Reruns should use a new output directory so historical timings are not overwritten.

Using the certified `$0.00001909` one-execution risk-neutral full-state EVPI from the 15-workflow audit, a static-state calculation gives a perfect-information upper-bound break-even of 26.2 identical executions for a one-time `$0.0005` fee; the transformed 95% cluster interval is about 25–28 executions. This assumes the infrastructure state and workflow cost/action table stay fixed, with no feedback, expiration, switching, provisioning, or discounting. At horizon 50 the upper bound is positive, but this does not establish that any noisy network inspection pays back. See the reproducible [static amortization output](results/failure_penalty_sensitivity_final_20261211/static_evpi_amortization.csv) and its [assumptions](results/failure_penalty_sensitivity_final_20261211/static_evpi_amortization_README.md).

The Chutes one-year production trace is cataloged as a future arrival/token/instance replay source, not yet downloaded or analyzed. Its public schema has normalized relative timestamps and request TTFT, but does not expose a per-request hardware label or queue-versus-service decomposition; see [benchmark audit](research/PUBLIC_INFERENCE_BENCHMARK_AUDIT.md) for coverage and size limits. Do not conflate these production workload traces, synthetic Markov DP results, simulator-generated predictions, and GPU measurements.

The finite-horizon note also derives and tests a restricted stale-information bound `R B δ(P)^t` using the Markov chain's Dobrushin contraction coefficient. It supplies a conservative inspection-fee ceiling for one old signal under fixed one-period costs and no intervening decisions or feedback; it does not cover the full placement simulator's switching, risk, or chance constraints.

Reproduce the source registry after placing the two Azure CSV traces, MLPerf `summary_results.json`, and the two linked LoadGen detail logs under the ignored `data/raw/` subdirectories (five files total):

```bash
PYTHONPATH=src python3 -m finagentops.evaluation.public_benchmark_registry \
  --raw-root data/raw \
  --mlperf-l40s-detail data/raw/mlperf_v5_1/details/l40s_server_run_1.txt \
  --mlperf-h100-detail data/raw/mlperf_v5_1/details/h100_server_run_1.txt \
  --output results/public_benchmarks_development_20261211/registry.json
```

```bash
PYTHONPATH=src python3 -m finagentops.evaluation.azure_to_blis_trace --source data/raw/azure_llm_2023/AzureLLMInferenceTrace_conv.csv --dataset conv --limit 500 --seed 6111 --output-prefix results/public_benchmarks_development_20261211/azure_conv_500

# From a BLIS v0.24.2 source checkout built with go build -buildvcs=false -o blis .
./blis replay --trace-header /path/to/FinAgentOps/results/public_benchmarks_development_20261211/azure_conv_500.yaml --trace-data /path/to/FinAgentOps/results/public_benchmarks_development_20261211/azure_conv_500.csv --scenario llama-3.1-70b-instruct-h200-tp4-4node.yaml --scenarios testdata/scenarios --seed 6111 --trace-level none --output /path/to/FinAgentOps/results/public_benchmarks_development_20261211/azure_conv_500_blis_result.json --format json
```

This is a development replay only. The Azure trace lacks model/hardware identity; the Llama 3.1 70B/H200 scenario is a synthetic pairing. Reported TTFT, TPOT, queue, and throughput are simulator predictions, not Azure or physical GPU measurements. Full input, source archive, scenario and output hashes plus caveats are in [the replay manifest](results/public_benchmarks_development_20261211/azure_conv_500_blis_manifest.json). The 2024 Azure traces were not downloaded, and this replay does not validate BLIS accuracy.

Reproduce the exact-DP horizon limit diagnostic (one synthetic model; 3-second solve cap):

```bash
PYTHONPATH=src python3 scripts/benchmark_finite_horizon_dp.py --max-horizon 20 --timeout-seconds 3 --output results/information_dp_development_20261211/scalability_solver_timeout.json
```

Reproduce the synthetic finite-horizon sensitivity grid:

```bash
PYTHONPATH=src python3 scripts/run_information_dp_sensitivity.py \
  --output results/information_dp_development_20261211/sensitivity.json
```

Reproduce the fixed exact-versus-myopic 48-cell policy comparison:

```bash
PYTHONPATH=src python3 scripts/compare_myopic_information.py \
  --output results/information_dp_development_20261211/myopic_comparison.json
```

Reproduce the exploratory fixed-seed action-lookahead counterexample (the search-selected example is not a performance estimate):

```bash
PYTHONPATH=src python3 scripts/search_myopic_action_counterexample.py
```

Exact assumptions, source hashes, outputs, and limits are recorded in `research/PUBLIC_INFERENCE_BENCHMARK_AUDIT.md` and `research/FINITE_HORIZON_INFORMATION_MODEL.md`. The 2024 Azure trace release (about 1.8 GB combined) was not downloaded, and no GPU hardware or paid cloud service was used.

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

### Exact recurrent-inspection solver comparison

The development repository contains two exact small-model finite-horizon solvers: reachable-belief recursion and a two-state alpha-vector implementation with lower-envelope pruning. The latter follows established finite-horizon POMDP methods and is included as an algorithmic comparator, not a novel contribution. On one synthetic two-state instance it was slower through horizon 7, faster at horizons 8–12, and both solvers exceeded a 10-second cap by horizon 13. This does not establish workload compute EVPI or cloud savings. See research/ALPHA_VECTOR_EXPERIMENT.md for assumptions and source hashes. Reproduce with:

    PYTHONPATH=src python3 -m pytest -q tests/test_finite_horizon_alpha.py
    PYTHONPATH=src python3 scripts/benchmark_finite_horizon_alpha.py --max-horizon 12 --timeout-seconds 10 --output results/information_dp_development_20261211/alpha_comparison_reproduced.json

## References and citation

Key background includes Weitzman's Pandora's Box search, correlated and nonobligatory inspection, adaptive submodularity, CVaR optimization, heterogeneous DAG scheduling, hybrid-cloud workflow scheduling, and the pinned OAT dataset. Verified records and source links are maintained in `research/LITERATURE_MATRIX.md`; bibliographic entries are in `manuscripts/references.bib`.

For software use, cite the repository as:

> FinAgentOps: *Costly Information Acquisition for Cost-Optimal AI Agent Orchestration in Heterogeneous Hybrid Clouds*, research software (no archival DOI assigned).

## Recurrent RBRP validation status and reproduction

The corrected Pareto frontier branches on both inspection observations and the observed per-workflow SLO event. Its exactness has been checked against 80,200 enumerated deterministic trees on one tiny case and 12 seeded tiny models. The workflow-derived frontier bridge is partial: one reduced case agrees, three later cases timed out at 120 seconds, one is unresolved, and seven were not started. Historical no-feedback frontier results remain archived and are not full-feedback optima. RBRP's joint two-sensor incumbent ties its best-single compute-sensor policy throughout the complete H<=3 development grid; an H=4 extension completed two cases with the same tie before timing out, and H=5 was not run. No novel algorithmic superiority or calibrated cloud savings is established.

Run the complete regression suite and reproduce the small finite frontier cross-check with:

```bash
PYTHONPATH=src python3 -m pytest -q
PYTHONPATH=src python3 scripts/validate_recurrent_frontier.py \
  --config configs/pandora_frontier/recurrent_frontier_crosscheck_20261212.json \
  --output results/pandora_frontier_20261212/recurrent_frontier_crosscheck_reproduced/cases.json
```

The development-only horizon extension is reproducible with:

```bash
PYTHONPATH=src python3 -u scripts/run_recurrent_horizon_sensitivity.py \
  --config configs/pandora_frontier/recurrent_sensitivity_longer_dev_20261212.json \
  --output-dir results/pandora_frontier_20261212/recurrent_sensitivity_longer_dev_reproduced
```

That command may stop at the registered per-workflow cap. Its partial output is exploratory, not a complete cohort result. Full configurations, parameter provenance, timeouts, and caveats are included in `research/OVERNIGHT_RESEARCH_REPORT_20261212.md`.

The forced-sensor H=1 development and held-aside runs can be reproduced with:

```bash
PYTHONPATH=src python3 scripts/evaluate_forced_sensor_value.py \
  --config configs/pandora_frontier/sensor_value_decomposition_dev_20261212.json \
  --output results/pandora_frontier_20261212/forced_sensor_value_h1_dev_reproduced/results.json
PYTHONPATH=src python3 scripts/evaluate_forced_sensor_value.py \
  --config configs/pandora_frontier/sensor_value_confirmation_corrected_20261212.json \
  --output results/pandora_frontier_20261212/sensor_value_confirmation_reproduced/results.json
PYTHONPATH=src python3 -m pytest -q tests/test_forced_sensor_value.py
```

It enumerates observation-to-placement maps, computes operating cost and the inspection fee separately, and checks optional one-sensor results against the exact finite frontier. The held-aside IDs are hash-locked in the configuration and are not external cloud workloads. The v1 output is invalid because of frontier pruning; v2–v5 and the first confirmation have fee-accounting defects. v6 has corrected fee accounting but is superseded by v7, which also records complete fallback provenance. Use the v7 development and corrected held-aside artifacts for recorded results.
