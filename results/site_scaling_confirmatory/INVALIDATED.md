# Superseded scaling results

These files are preserved as the original 2026-12-10 site-scaling run. They are superseded by the corrected rerun in `../site_scaling_corrected_20261211/` after the simulator audit on 2026-12-11.

The original `PlacementSolver.evaluate()` skipped predecessor completion time when a task and its parent were co-located. It also continued charging compute and API expenditure for tasks whose prerequisites or assigned site had failed, and its empirical CVaR estimator rounded tail mass up to a whole number of samples. These defects affect makespans, SLO violations, chance feasibility, conditional costs, objective rankings, VOI, and runtime comparisons. Treat every numerical policy conclusion in this directory as historical and invalidated; do not delete or overwrite it.
