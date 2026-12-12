# ALG-01 Handoff: Pandora-Inspired Shared-Risk Inspection

**Owner:** Codex (implementation and evaluation)  
**Independent reviewer:** Antigravity, if its documented read-only review environment becomes available; otherwise review is pending.  
**Authorized:** 2026-12-11 by explicit project-owner response reopening algorithm research and CPU experiments.  
**Starting revision:** `353a68deec388e7c680779b10a454ddbf65b9059`.  
**Experimental evidence freeze:** lifted prospectively only for the new ALG-01 artifacts; historical reports and results remain immutable.

## Research question

Can a Pandora-inspired sequential inspection policy that chooses measurements and workflow placements jointly under one shared ex-ante SLO constraint improve on practical one-step VOI policies without paying for economically worthless information?

## Candidate formulation

Let finite latent world `z` have prior `p(z)`. A finite set of inspection actions `q` has fee `d_q` and observation likelihood `P(y|z,q)`. At a terminal deployment, action `a` (a workflow placement/inference choice) has conditional expected operating expenditure `c(a,z)` and SLO violation probability `v(a,z)`. A policy is an adaptive finite tree of inspections and terminal deployment decisions. Its objective is minimize prior expected operating expenditure plus inspection fees, subject to one global prior-predictive violation probability at most `epsilon`.

At every partial observation history, represent a contingent continuation by a signature `(C,V)`: conditional expected remaining expenditure and conditional SLO-violation probability. Stopping produces a signature for every terminal action. Inspecting `q` combines one continuation per positive-probability observation branch by probability-weighted sums and adds `d_q` to cost. Retain only signatures that are not dominated in both coordinates. At the root, select the least-cost signature with `V <= epsilon`; optional root-level randomization is a separate policy class and must be evaluated explicitly rather than silently mixed into the deterministic result.

The candidate exact procedure is called **Risk-Budgeted Pandora Frontier (RBPF)** for convenience only. The name does not imply novelty. The recurrence is a finite policy-tree dynamic program; exactness and dominance-pruning correctness must be proved by induction and checked against a separately implemented exhaustive tree enumerator.

## Candidate safe pruning bound

At a history, a randomized full-state deployment oracle that sees all remaining latent state is a relaxation of any continuation policy if (i) state revelation occurs before deployment, (ii) it can simulate noisy sensor outputs and randomize terminal actions, (iii) it pays no additional measurement fee, and (iv) it shares the same ex-ante SLO budget. Its minimum cost is therefore a lower bound. A sensor branch may be pruned against an incumbent only when the inspection fee plus a correctly conditioned full-information lower bound is no better than the incumbent. Prove the bound with shared risk allocation across observation branches; do not use a deterministic perfect-information oracle to bound noisy randomized signal policies without an inclusion proof.

## Baselines and protocol

- No inspection; one-step expected-cost VOI; historical posterior risk-score heuristic (diagnostic only); matched random and uncertainty-guided selection.
- Classical Weitzman rule only on instances satisfying its independent-box/selection assumptions. On other instances, label adaptations as heuristic proxies, not as the classical algorithm.
- Exhaustive policy-tree enumeration and existing exact one-signal/shared-chance solvers for small cases; perfect information as an upper bound, not a practical competitor.
- Identical world distributions, action sets, observations, inspection fees, SLO limit, and execution budgets across methods.

## Budget and stop conditions

CPU only. Two hours wall clock; 30 CPU minutes for development configurations; no more than 12 development and 12 held-out configurations; exact sensor count capped at eight. One implementation iteration and one correction/review iteration. No paid cloud, GPU, CUDA, or package installation. Freeze algorithm and configs before any held-out evaluation. Stop cases whose frontier or exhaustive reference exceeds the declared budget and preserve partial artifacts. If no work-level value emerges under defensible workload-generated inputs, document a no-go rather than tuning costs or uncertainty.

## Novelty and validation risks

The Pareto frontier, belief-state recursion, constrained POMDP, value-of-information stopping, correlated Pandora variants, and adaptive inspection are established research areas. The potential distinction is a workload-generated joint decision where a purchased shared-component signal changes a DAG placement/inference action under one ex-ante service-risk budget, plus a proved screening bound that exploits this structure. This distinction is not established. Compare CICS, M-PoI, correlated/sequential Pandora, and chance-constrained POMDP algorithms at the level of decision variables, observation timing/noise/cost, constraint semantics, guarantees, and complexity. Agent agreement alone is not validation.
