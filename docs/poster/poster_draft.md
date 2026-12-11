# Cost-Aware Agent Placement in Hybrid Clouds
## Pandora’s Box-Inspired Information Acquisition Across Three Network Topologies

**Boyang Yan · Yusen Wu**
CS 6111 — Cloud Computing · 24 × 36 in portrait research poster

> **Main result:** the Pandora’s-box-inspired inspection policy is implemented and compared, but these two-seed experiments do not establish a dependable cost or reliability benefit from inspection.

### Problem and objective

An **AI agent** is a software component that uses an AI model, sometimes with external tools, to complete a task. An **agent workflow** specifies how those tasks depend on one another: an arrow from task A to task B means B needs information produced by A. Workflows are represented as directed acyclic graphs (DAGs).

Three common patterns are illustrated in the poster:

- **Sequential:** tasks run one after another, each using the previous result. This is easy to coordinate, but delay accumulates along the chain.
- **Supervisor:** a coordinator delegates subtasks to specialist agents and combines their responses; it may decide which tasks to assign.
- **Parallel:** independent tasks run at the same time, and a final step merges their outputs. This can reduce elapsed time when the tasks are independent, but requires coordination and data transfer.

**Pandora’s Box idea:** treat each network link like a sealed box hiding its current condition. Inspecting (“opening”) it costs money but reveals whether the link is good, degraded, or failed. The placement policy weighs the value of that information against the inspection cost.

Each task is assigned to OnPrem, CloudA, or CloudB. Placement affects API, compute, egress, failure, and measurement costs, as well as end-to-end latency and SLO risk. The central research question is: **How should AI workflow tasks be placed across hybrid-cloud sites to balance cost and risk, and when is inspecting an uncertain network link worth its cost?** The experiment also asks how this decision changes with network topology.

### Workload and infrastructure

- Open Agent Traces (OAT) is a public, synthetically generated dataset recording AI-agent execution events. It contains 17,019 events across 500 workflow runs and 10 application areas; each event describes a task or agent message.
- 403 runs matched the expected event structure and were reconstructed into 170 sequential, 113 supervisor, and 120 parallel DAGs. We excluded 97 runs that did not match it.
- Timestamps and durations estimate task runtime; token counts and API-cost fields describe workload and task cost; agent messages reveal dependencies. A matching message was observed for 73.2% of expected dependency links. Some missing parallel joins are inferred and flagged.
- OAT is generated data, not production-cloud telemetry. Prompt and completion text is not used.
- Three sites are connected using full-mesh (3 links), hub-and-spoke (OnPrem as hub; 2 links), and selective-peering (CloudA as bridge; 2 links) graphs.
- Relative compute-speed factors are OnPrem 0.773, CloudA 1.000, and CloudB 1.364. Modeled task time is the CloudA reference time divided by the assigned site’s factor: OnPrem takes about 29% longer and CloudB about 27% less time for equal work. These are CloudSim Plus calibration outputs, not actual provider benchmarks.
- Each link has a hidden good, degraded, or failed state. A degraded link uses one-quarter bandwidth and 2.5× latency; a failed link is removed and shortest-delay routes are recomputed. State is fixed during a workflow; inspection is perfect.
- Two state seeds yield 806 paired workflow-state observations for each policy/topology cell.

### Research questions

1. **How do network topology and placement policy affect workflow cost and observed SLO violations?** Compare full mesh, hub-and-spoke, and selective peering.
2. **Does adaptive inspection lower realized cost?** Compare greedy VOI and exact DP with no inspection, matched-random inspection, and inspect-all.
3. **What trade-off appears among inspection burden, cost, and reliability?** Relate inspections per workflow to mean cost and observed SLO violations.

These questions are answered descriptively using 403 generated workflows and two network-state seeds under one assumed infrastructure profile; they are not provider-level guarantees.

### Cost, risk, and inspection method

The modeled cost is API + compute + egress + failure penalty + inspection. Placement uses a CVaR₀.₉₀ tail premium (λ = 0.5) and a predicted SLO-violation probability constraint of at most 10%. The deadline is 1.15× trace-observed service latency; the failure penalty is $0.05/workflow. Infrastructure prices, network profiles, state priors, and risk weights are scenario assumptions.

Each link is a Pandora’s-box-inspired information source: opening it reveals its hidden state for $0.0005. Greedy VOI evaluates the expected change in posterior placement value for a candidate inspection, then re-optimizes the complete DAG. An exact adaptive dynamic program is included as an optimal policy for the finite model’s nested expected inspection-charge plus terminal-score objective. Neither policy has a general guarantee of lower realized cost or lower global CVaR. This is an adaptation of the information-acquisition idea, not a claim that the classical independent-box theorem directly applies to the coupled, risk-aware placement problem.

### Results

Mean total cost in mUSD/workflow; each cell also shows observed SLO violations and mean inspections/workflow.

| Policy | Full mesh | Hub-and-spoke | Selective peering |
|---|---:|---:|---:|
| Cheapest feasible (risk-neutral) | 18.844 (2.11%; 0) | 19.716 (2.61%; 0) | 19.578 (2.36%; 0) |
| Risk-aware, no inspection | 19.736 (0.87%; 0) | 19.924 (0.74%; 0) | 19.924 (0.74%; 0) |
| Greedy adaptive VOI | 19.760 (1.24%; 0.143) | 19.694 (1.24%; 0.165) | 19.733 (1.12%; 0.136) |
| Exact adaptive DP | 19.748 (1.24%; 0.148) | 19.694 (1.24%; 0.166) | 19.720 (1.12%; 0.141) |
| Random, exact-count | 19.731 (0.87%; 0.148) | 19.711 (0.99%; 0.166) | 19.852 (0.99%; 0.141) |
| Inspect all links | 20.852 (1.36%; 3.000) | 20.274 (1.36%; 2.000) | 20.407 (1.36%; 2.000) |

Paired exact-adaptive cost differences versus risk-aware no-inspection are +0.013 mUSD (full mesh; 95% CI −0.166 to +0.228), −0.229 (hub-and-spoke; −0.457 to +0.031), and −0.203 (selective peering; −0.399 to +0.039). All intervals include zero. Observed SLO violation rates are 1.24%, 1.24%, and 1.12% for exact adaptive, compared with 0.87%, 0.74%, and 0.74% for no inspection. These small-sample realized rates do not estimate whether inspection improves expected reliability.

Topology effects depend on policy. Under no inspection, sparse topologies cost about +0.188 mUSD/workflow versus full mesh (paired workflow-cluster 95% intervals exclude zero). Under exact inspection, hub-and-spoke is about 0.054 mUSD/workflow cheaper than full mesh, while selective-peering differences are unresolved. These are simulator outcomes, not cloud-provider cost estimates.

### Interpretation and limitations

The experiment demonstrates that the Pandora’s-box-inspired policy and a finite exact adaptive benchmark can be implemented and evaluated on reconstructed DAGs. It does **not** demonstrate empirical superiority: no-inspection comparisons have intervals that include zero, realized SLO violations were slightly higher for inspected policies, and exact and greedy outcomes are close. Two network-state seeds, generated traces, inferred edges, assumed prices and profiles, independent fixed link states, perfect inspection, and omitted packet queues constrain the conclusions. No ILP or real-provider price baseline is included. Broader seed and parameter sweeps, noisy/correlated observations, an ILP comparator, and measured billing/network inputs are needed before claiming benefit.

### References

Weitzman (1979), “Optimal Search for the Best Alternative”; Rockafellar & Uryasev (2000), “Optimization of Conditional Value-at-Risk”; Open Agent Traces dataset card; CloudSim Plus 8.0.0 NetworkTopology API.
