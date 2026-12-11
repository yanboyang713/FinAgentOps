# FinAgentOps: risk-aware multi-cloud agent workflow placement

FinAgentOps is a research simulator for assigning tasks in AI-agent workflow DAGs to private and public cloud sites. It studies whether paid, pre-execution observations of uncertain network links change the best chance-constrained placement enough to justify their inspection cost. The codebase supports trace reconstruction, topology-aware simulation, baseline and adaptive inspection policies, statistical analysis, figures, and two manuscript versions.

The workload source is Open Agent Traces (OAT), a generated benchmark rather than production telemetry. Cloud prices, availability, link capacities, latency distributions, and failure penalties are modeled scenario inputs. CloudSim Plus contributes relative compute speed factors only; this repository does not claim production-cloud calibration or validation.

## Research question and formulation

The reference simulator assigns tasks among the original three sites, routes communication over three network topologies, and exhaustively evaluates placements. It is preserved for reproducing the original study. A separate scalable simulator accepts nested site catalogs of 3, 5, 8, 10, 15, 20, or 50 sites and Full Mesh, Hub-and-Spoke, or Selective Peering graphs. It retains the cost, nested posterior mean/CVaR score, and chance constraint, but uses approximate coordinate descent and sampled worlds at larger scales; do not conflate its results with exact enumeration.

Information acquisition is modeled as a paid, noiseless reveal of a link's categorical good/degraded/failed state. The one-step policy inspects a link only when its expected posterior score improvement exceeds the inspection price. The exact adaptive policy is a finite dynamic-programming oracle for expected accumulated inspection charges plus terminal posterior score on the small modeled topology. Neither policy is established as a general method for reducing realized cost or optimizing ex-ante CVaR of total policy cost.

The core empirical setting has 403 conformant generated traces, three topologies, and 13 policies. Existing paired two-seed comparisons do not establish a general realized-cost benefit from inspection; their workflow-clustered intervals include zero. See the [results summary](docs/project/RESULTS.md), [research plan](research/RESEARCH_PLAN.md), [evidence matrix](research/CLAIM_EVIDENCE_MATRIX.md), and [research log](research/RESEARCH_LOG.md).

## Repository layout

```text
src/finagentops/
  simulation/       Integrated workflow placement and network simulator
  workloads/        Pinned OAT download and DAG reconstruction
  evaluation/       Paired summaries and bootstrap analysis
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

The locked primary config runs a paired cohort (15 workflows, 2 seeds, 32 sampled worlds, 3 topologies, 7 site counts) and writes 4,410 policy rows:

```bash
python3 scalable_experiment.py --config configs/site_scaling.json \
  --output-dir results/site_scaling_confirmatory
python3 analyze_scaling.py results/site_scaling_confirmatory \
  --output results/site_scaling_confirmatory/summary.csv \
  --bootstrap-samples 2000 --seed 7331
python3 plot_scaling.py results/site_scaling_confirmatory/summary.csv \
  --output results/site_scaling_confirmatory/site_scaling.svg
```

`configs/site_scaling_pilot.json` is development-only and uses an overlapping, smaller cohort. Keep its outputs separate from confirmatory results. Each run writes metadata including the command, revision, seeds, workflow IDs, model limits, and runtime. The checked-in `results/site_scaling_confirmatory/` directory contains the current run, paired bootstrap summary, and figure. Its 50-site result uses a 1,225-edge Full Mesh; the all-physical-inspection baseline charges for every link and is included as an overhead counterfactual.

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

The site-count study found a small paired placement-cost decrease from 15 to 50 sites, driven by a newly available lower-compute-cost site; API charges still account for 97.9–98.4% of total cost. Adaptive VOI selected no inspections in this cohort at the configured fee, so wider site choice alone did not reveal an information-acquisition benefit. This negative result is conditional on the synthetic catalog, three screened candidate links, two seeds, 15 workflows, and approximate solver. Planning time rose with site count, reaching about 3.15 s per adaptive decision at 50 sites in the Full Mesh. See [site-scaling protocol](research/SITE_SCALING_PLAN.md), [paired results](results/site_scaling_confirmatory/summary.csv), [figure](results/site_scaling_confirmatory/site_scaling.svg), and [verification report](VERIFICATION_REPORT.md).

Priority work includes replacing synthetic profiles with calibrated traces, expanding held-out workflows and scenario seeds, measuring gross VOI over candidate links, testing a richer communication-heavy workload mix, benchmarking coordinate descent against exact enumeration at small sizes, and resolving the historical `greedy_taskwise` provenance gap. The current evidence does not support provider-performance, general cost-saving, or global VOI scalability claims.

## References and citation

Key background includes Weitzman's Pandora's Box search, correlated and nonobligatory inspection, adaptive submodularity, CVaR optimization, heterogeneous DAG scheduling, hybrid-cloud workflow scheduling, and the pinned OAT dataset. Verified records and source links are maintained in `research/LITERATURE_MATRIX.md`; bibliographic entries are in `manuscripts/references.bib`.

For software use, cite the repository as:

> FinAgentOps research codebase, “Risk-Aware Multi-Cloud Agentic Workflow Mapping via Pandora's Box Optimization,” version 0.2.0 (research software; no archival DOI assigned).
