# Site-count scaling study: protocol and model scope

> **Correction notice (2026-12-11):** This protocol predates a simulator correctness audit. The initial pilot and confirmatory outputs are preserved but invalidated; see their `INVALIDATED.md` files and Iteration 3 in `research/RESEARCH_LOG.md`. The corrected run reuses the locked cohort/configuration with corrected precedence, failure expenditure, and CVaR semantics. Future reruns must use the updated output paths in `configs/site_scaling*.json`.

## Question and hypotheses

The study asks whether restricting placement to three sites is the principal reason inspection produced modest gains in the prior experiment. It separates (a) the benefit of adding placement alternatives without inspection from (b) the incremental benefit of paying to observe uncertain links at a fixed site count.

- **H1 (search-space benefit):** At least some larger site sets reduce paired no-inspection total cost relative to the nested 3-site infrastructure. This is evaluated separately from inspection.
- **H2 (information value):** Greedy one-step inspection yields at least a 1% paired mean-cost reduction versus no inspection at the same site count, with the upper 95% workflow-clustered interval below zero and no more than a +1 percentage-point increase in realized SLO violations, for at least two adjacent site counts in a topology. This is a strict success criterion; not meeting it is a valid negative result.
- **H3 (scalability):** Planning time grows with site count and topology density. Report empirically measured runtime and score calls, without extrapolating a complexity guarantee from approximate coordinate search.

This is a first scalable systems experiment, not provider validation. Any positive finding remains conditional on the stated generated catalog and scenario model.

## Controlled design

- **Nested site counts:** 3, 5, 8, 10, 15, 20, and 50. Catalog prefixes are nested so every earlier site remains available at higher counts.
- **Infrastructure:** The first three sites are a private data center, AWS region/AZ, and Azure region/AZ. The catalog then interleaves AWS, Azure, GCP, and private sites across North America, Europe, Asia-Pacific, and South America. Site IDs, approximate metro coordinates, CPU factors, hourly rates, availability, and egress parameters are in `configs/site_catalog.csv`.
- **Topology:** full mesh, hub-and-spoke (the first private site is the hub), and selective peering (geographic minimum spanning tree plus nearest cross-provider peer edges).
- **Paired workload cohort:** For confirmatory scaling, select 5 workflows of each OAT pattern from sorted within-pattern indices 10–14 (15 unique workflows), and evaluate the same workflows at every site count and topology under state seeds 6111 and 6112. A bootstrap resamples workflow clusters; repeated state seeds are averaged within workflow.
- **Risk and costs:** Preserve the existing mean/CVaR objective, alpha=.90, lambda=.5, chance limit=.10, $0.05 SLO/failure penalty, and $0.0005 per inspection. Base service durations and payloads are unscaled in the primary run.
- **Monte Carlo:** 32 common random scenarios per decision, with stable link/site-specific seeds. This approximates the original finite-model chance/CVaR computations; it is not exact enumeration.
- **Information actions:** The greedy policy can inspect up to two links from a fixed, deterministic hash-ranked pool of three candidates. `random_matched` selects the same number from that pool. `inspect_all_candidates` buys those three reveals; `inspect_all_physical` reveals every link and reports its potentially high fee. Candidate screening is a scalability device and means the VOI policy is not globally optimal over every physical link at larger N.
- **Placement optimization:** The original exhaustive M^|V| solver is exact only on the preserved three-site implementation. The scalable engine uses the same cost, posterior chance feasibility, nested CVaR score and least-violation fallback, but uses multi-start coordinate descent before information and warm-start one-pass coordinate descent after observations. All policy baselines share this same approximate placement solver, sampled scenarios and infrastructure.
- **Baselines:** no inspection, cheapest feasible placement, taskwise greedy placement, one-step adaptive VOI, random inspection matched to adaptive inspection count, inspect all candidates, and inspect all physical links.

## Development and held-out separation

`configs/site_scaling_pilot.json` is a development-only smoke design using the first workflow of each pattern and six scenarios. Pilot results showed near-identical placement decisions and no positive net VOI at the baseline inspection price. The confirmatory cohort is disjoint (offset 10) and was fixed before the primary run. No parameter should be tuned against that cohort. Payload and service-intensity multipliers are explicit stress-test controls and must be reported separately from base results.

## Measures

Per workflow/site count/topology/seed/policy, retain placement, posterior model score, posterior predicted violation rate, realized total cost including inspection fees, realized deadline/availability failure, inspection count/fee, link identities, optimizer score calls, and decision time. Report paired total-cost changes vs no-inspection at the same site count, and paired placement-space improvement vs the 3-site no-inspection anchor. Include 95% workflow-cluster bootstrap intervals, placement-switch rate, miss-rate difference, and runtime. Do not claim significance based on a single workflow or scenario sample.

## Sources and parameter interpretation

The catalog is an explicit synthetic scenario, not a list of deployed VMs. Representative public-price anchors are AWS t3.small at $0.0209/hour in US East, Google e2-small at $0.01675/hour, and a rounded Azure small general-purpose scenario anchor of $0.04/hour; CPU-speed bands and regional multipliers are assumptions. Egress anchors use public list-price examples around $0.09/GB (AWS), $0.087/GB (Azure North America/Europe after free tier), and $0.12/GiB (Google North America/Europe). Per-AZ, per-instance prices and free-tier/volume billing are not reconstructed. Approximate city centroids plus propagation delay and provider/topology penalties define pairwise latency/bandwidth; these are synthetic and are not measured links.

- [AWS T3 specifications and US East price](https://aws.amazon.com/ec2/instance-types/t3/)
- [Google general-purpose VM prices](https://cloud.google.com/products/compute/pricing/general-purpose?hl=en)
- [Azure Linux VM pricing](https://azure.microsoft.com/en-us/pricing/details/virtual-machines/linux/)
- [AWS data transfer pricing](https://aws.amazon.com/ec2/pricing/on-demand/)
- [Azure bandwidth pricing](https://azure.microsoft.com/en-us/pricing/details/bandwidth/)
- [Google Cloud network pricing](https://cloud.google.com/vpc/network-pricing)
- [CloudCast multi-cloud connectivity measurement study](https://arxiv.org/abs/2201.06989)
- [Azure measured inter-region RTT statistics](https://learn.microsoft.com/en-us/azure/networking/azure-network-latency)

The published price pages change over time; the values in the catalog are parameter snapshots/anchors and must not be presented as current procurement quotes.
# Post-review qualification (2026-12-11)

The initial scalable catalog is not a meaningful heterogeneous trade-off frontier for optimization: `s01` is fastest and has lowest hourly price per CPU factor for prefixes through 10 sites, and `s11` for 15–50, with availability tied at the best value. Because the simulator has unlimited site capacity and no queueing, placements co-locate at a dominant site. The observed zero network VOI and the 45 coordinate/exact matches therefore do not establish the effect of site count, candidate screening, or solver quality under distributed placements. The selected 15 workflows also span only one domain per pattern, and the 32 sampled worlds have poor resolution for 0.0005 availability events. Preserve this study as a conditional baseline; next scaling studies require a justified non-dominated catalog, finite capacity/queues, stratified held-out workloads, rare-event handling, and exact small-instance gap checks. See the Antigravity review and disposition in `research/collaboration/reviews/`.
