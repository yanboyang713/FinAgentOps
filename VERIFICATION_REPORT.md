# Repository restructure verification report

**Status:** Complete for repository restructuring and the initial generalized site-count experiment; publication-level calibration and broader external validation remain open.

## Site-count scaling iteration

- Added `src/finagentops/simulation/scalable_experiment.py` and a root launcher, deterministic `configs/site_catalog.csv`, topology generators for Full Mesh/Hub-and-Spoke/Selective Peering, a locked config, and paired statistical analysis/plotting tools.
- Preserved the original exact three-site simulator and all historical outputs. The generalized engine uses deterministic coordinate descent and a fixed three-link adaptive inspection candidate pool; therefore larger-site placement and VOI are approximate and candidate-screened.
- Confirmatory command: `python3 scalable_experiment.py --config configs/site_scaling.json --output-dir results/site_scaling_confirmatory`. Completed in 498.159 s; 7 site counts x 3 topologies x 15 workflows x 2 state seeds = 630 episode conditions and 4,410 policy rows. 32 common scenario samples, fee $0.0005/link, max 2 inspections. All run choices and limits are captured in `results/site_scaling_confirmatory/metadata.json`.
- `python3 analyze_scaling.py results/site_scaling_confirmatory --output results/site_scaling_confirmatory/summary.csv --bootstrap-samples 2000 --seed 7331` generated 147 summaries. `python3 plot_scaling.py results/site_scaling_confirmatory/summary.csv --output results/site_scaling_confirmatory/site_scaling.svg` generated the figure.
- Rendered the SVG for visual inspection; axes, labels, three policy/topology panels, and large all-physical-inspection overhead are legible. The original course paper remains unchanged at its 10-page scope. The extended paper now includes a site-count table and analysis, compiles in two pdfLaTeX passes to 12 pages, and has no unresolved references; two pre-existing underfull boxes remain in its older configuration table.
- `python3 -m unittest discover -s tests -v`: all 6 tests passed, including heterogeneous catalog, nested prefixes, topology connectivity, matched baseline execution, and exact complementarity checks. `python3 -m compileall -q src tests *.py`, the three new `--help` entry points, and `git diff --check` passed.
- No-inspection cost was $0.01147093 at 3–10 sites and $0.01141597 at 15–50 sites (about 0.48% lower). For Full Mesh, the 15/20/50-site paired differences against the three-site anchor were -$0.00005496 with 95% workflow-cluster intervals [-$0.00007014,-$0.00004148], [-$0.00007018,-$0.00004072], and [-$0.00007151,-$0.00004020]. API charges represented 97.9–98.4% of total cost.
- Adaptive VOI selected zero observations across all counts/topologies, resulting in zero paired cost difference and zero placement switches. All realized SLO violation rates were 0 in the selected small cohort. This is no evidence for information value in this model/cohort, not proof that larger hybrid-cloud systems have no VOI.
- Full Mesh adaptive search time rose from 0.0768 s/episode at 3 sites to 3.1493 s at 50. At 50 sites there are 1,225 physical links; full physical-inspection fees are $0.6125 under the assumed price. Timing is one-machine descriptive evidence, not a formal complexity result.
- The site catalog uses provider list-price anchors and assumed regional/site multipliers; geography, latency, bandwidth, and failure rates are synthetic. It is not a provider-calibrated benchmark. The workflow-cluster intervals use only 15 clusters and two state seeds.

## Changes

- Core Python code is organized as an importable `finagentops` package under `src/` by simulation, workload, evaluation, visualization, and baseline responsibility.
- Root Python scripts remain as backward-compatible command launchers.
- Added `pyproject.toml`, optional `plots`/`dev` dependencies, JSON simulation configs, and a package CLI config loader. Explicit CLI values override JSON defaults.
- Moved the CloudSim project to `simulation/cloudsim/`, maintained the old path through a symlink, and retained the committed speed profile.
- Separated course, extended, source, and report manuscripts; poster source/assets; project documentation; and archived course PDFs. Existing experiment output folders were preserved.
- Updated `.gitignore`, README, results catalog, and changelog.

## Checks performed

- `python3 -m unittest discover -s tests -v`: 2 exact complementarity tests passed.
- `python3 integrated_experiment.py --help`, `python3 oat_reconstruct.py --help`, `python3 analyze_adaptive.py --help`, and `python3 plot_adaptive.py --help`: all launchers parsed successfully.
- `python3 -m compileall -q src tests *.py`: passed.
- Three-workflow primary smoke simulation: 117 rows written. Comparison with the pre-restructure smoke output showed exact row equality.
- `python3 poster_metrics.py`: regenerated poster summary outputs under `results/poster/`, leaving the preserved poster source SVG/CSVs unchanged.
- Legacy synthetic baseline smoke (`--episodes 2`) completed and wrote expected aggregate files.
- Adaptive analysis produced 18 summaries from the saved two-seed data; plotting wrote an SVG successfully.
- Both manuscript sources compiled from their new directories; course paper is 10 pages and extended paper is 11 pages. No unresolved citations or references. Two underfull table-cell warnings remain in the extended PDF.
- Maven and `javac` are unavailable in the environment, so the Java CloudSim project could not be compiled. The committed compute profile was used successfully by the full Python experiment.
- `pip check`: reports pre-existing environment conflicts (`python-dateutil` missing `tzdata`, `milc` missing `types-colorama`, `gitdb` incompatible installed `smmap`). These are unrelated to the standard-library core package; no dependencies were installed or changed.
- Full seed-6111 rerun completed with 15,717 rows. Against the saved historical run, every policy except `greedy_taskwise` matches within 1e-12; 82 rows differ in its selected mapping. The original pre-fix rerun differed in 115 rows. The remaining historical difference cannot be attributed without the source revision. The output manifest records the comparison.

## Known issues and limits

- The first rerun showed 115 taskwise-greedy mapping differences; a hash-order determinism fix narrowed the final difference to 82 of 1,209 mappings. The historical result lacks a source revision, so the remaining discrepancy is unresolved.
- Existing result folders use different schemas from different project stages. The README and results catalog caution against pooling them.
- Output paths in JSON configs are relative to the repository working directory. Commands should be run from the repository root.
- `poster_metrics.py` consumes the fixed historical two-seed inputs; it is not yet parameterized for arbitrary run folders.
- The OAT raw event directory is ignored by Git and must be reacquired using the pinned revision. The generated workflow artifact is retained in results.
- Full visual review of all manuscript/poster PDFs and independent author citation/policy verification remain publication-preparation tasks.
- Scaling conclusions are limited by 15 workflows, 2 state seeds, synthetic network/provider profiles, sampled scenarios, approximate coordinate descent, and only 3 screened candidate links. A communication-intensive independently selected cohort, exact-solver small-instance gap check, gross VOI reporting, and provider measurement calibration remain outstanding.
- The extended manuscript includes the scaling experiment; the 10-page course manuscript remains scoped to the preserved exact three-site reference study.
