# Cost-Aware Agent Placement in Hybrid Clouds
## Pandora’s Box-Inspired Information Acquisition

**Poster format:** Arch E, portrait, 36 × 48 inches.

**Boyang Yan · Yusen Wu**  
CS 6111 — Cloud Computing

> **We should not benchmark every cloud option. Inspect only when the expected value of information exceeds the inspection cost.**

### Motivation

AI agents form workflows: tasks delegate, run in parallel, and exchange data. Deploying them across on-premises and public-cloud sites can reduce compute cost, but cross-cloud handoffs and uncertain links can increase transfer expense, latency, and SLO risk. Benchmarking links may improve a placement decision, but measurements have a price.

### Problem

Choose (1) which links to inspect before deployment and (2) where to place each agent after learning. Minimize API, compute, transfer, failure, and inspection costs while respecting a modeled SLO chance constraint of at most 10% failure probability.

### Pandora’s Box intuition

Think of each uncertain link as a closed box containing a good, degraded, or failed state. Opening a box reveals its state but costs money. Inspect only when the expected improvement in the placement decision is worth more than that price.

### Proposed method

**Inspect → update beliefs → re-optimize placement → repeat or stop**

The greedy VOI policy evaluates each possible link outcome, re-optimizes the full workflow placement, and buys the inspection with the largest positive net value. It stops when no inspection is worth its price. A separate exact adaptive dynamic program is optimal for the finite model’s expected inspection charges plus terminal posterior placement score; this guarantee does not imply lower realized cost in every run.

### Experimental setup

- 403 conformant workflows from Open Agent Traces, a generated dataset: 170 sequential, 113 supervisor, 120 parallel.
- Three sites: OnPrem, CloudA, CloudB; full-mesh, hub-and-spoke, and selective-peering topologies.
- Good/degraded/failed link states; inspections reveal states perfectly.
- Two network-state seeds; 806 workflow-state observations.
- Prices, link profiles, site availability, and failure penalty are simulation assumptions.

### Four-policy comparison: full mesh

| Policy | Mean total cost / workflow | Δ vs. cost-first baseline (95% CI) | Mean inspections | Observed SLO violations |
|---|---:|---:|---:|---:|
| No inspection + cheapest feasible | $0.018844 | Baseline | 0 | 2.11% |
| Random inspection, matched budget | $0.019700 | +$0.000857 [$0.000459, $0.001215] | 0.143 | 0.87% |
| Inspect every option | $0.020852 | +$0.002008 [$0.001694, $0.002289] | 3.000 | 1.36% |
| Proposed adaptive VOI inspection | $0.019760 | +$0.000916 [$0.000557, $0.001220] | 0.143 | 1.24% |

These are preliminary realized outcomes over two network-state seeds. The intervals above are workflow-cluster bootstrap intervals for cost differences versus the cost-first baseline. Under these assumptions, adaptive VOI did not beat no-inspection on mean realized cost in full mesh. Matched-random inspection also cost more on average, while inspect-all had the largest inspection burden.

**Comparison caveat:** the no-inspection baseline selects the cheapest expected-cost feasible placement. The inspection policies re-optimize with a CVaR-weighted risk objective (λ = 0.5) and the same modeled chance constraint. This is the requested implementation comparison, but not a fully criterion-matched ablation.

### Key takeaways

- Network information is valuable only when it can change a coupled placement decision enough to repay its cost.
- An exact finite dynamic program provides an optimal benchmark for the stated nested objective; greedy VOI has no approximation guarantee here.
- Current experiments do not show a reliable realized-cost or SLO improvement from inspection.

### Limitations and next steps

OAT is generated and some workflow dependencies are inferred. Infrastructure parameters are assumptions; links are independent and fixed per workflow; inspections are perfect. Only two state seeds are included. Next: run broader seed and price sweeps, add noisy and correlated observations, compare scalable policies with the exact DP, and calibrate against measured links and billing data.

**References:** Weitzman (1979), *Optimal Search for the Best Alternative*; Rockafellar & Uryasev (2000), *Optimization of Conditional Value-at-Risk*; Open Agent Traces dataset; CloudSim Plus 8.0.0.
