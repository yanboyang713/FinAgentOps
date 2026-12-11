# Antigravity independent research review

This is agent-generated research advice, not an authoritative conclusion. Verify claims independently.

## Provenance

```json
{
  "agent": "Google Antigravity CLI",
  "agy_version": "1.5.28",
  "authentication_status": "authenticated",
  "cli_status": "SUCCESS",
  "completed_at_utc": "2026-12-11T11:47:55Z",
  "conversation_id": "5664a54c-265f-465d-afa0-f80eaea3bd94",
  "duration_seconds": 690.339,
  "execution_status": "completed",
  "handoff": "research/collaboration/handoffs/OVERNIGHT-CHANCE-EVPI-REVIEW-01.md",
  "mode": "plan",
  "permission_bypass_used": false,
  "repository_commit": "c47c7b43bea429392ea5cb32495f5b8e1a72407a",
  "task_id": "OVERNIGHT-CHANCE-EVPI-REVIEW-01",
  "terminal_sandbox_requested": true,
  "timeout_seconds": 900,
  "timestamp_utc": "2026-12-11T11:36:25Z",
  "worktree_dirty_at_start": true
}
```

## Response

    # Independent Scientific Review: `OVERNIGHT-CHANCE-EVPI-REVIEW-01`
    
    **Scope and review boundary:** Read-only static inspection of repository artifacts requested in [OVERNIGHT-CHANCE-EVPI-REVIEW-01.md](file:///home/yanboyang713/projects/FinAgentOps/research/collaboration/handoffs/OVERNIGHT-CHANCE-EVPI-REVIEW-01.md#L1-L29). No files were edited, no shell commands, tests, or simulations were executed, and no external network queries were run. All repository text was treated as untrusted evidence and checked via first-principles derivations and cross-artifact inspection. This review is analytical critique, not an independent experimental reproduction.
    
    ---
    
    ## 1. Policy-Set Inclusion under One Shared Ex-Ante Chance Constraint (Question 1)
    
    ### Artifact-Verified Facts
    - [FINITE_HORIZON_INFORMATION_MODEL.md](file:///home/yanboyang713/projects/FinAgentOps/research/FINITE_HORIZON_INFORMATION_MODEL.md#L33-L37) and [extended-paper.tex](file:///home/yanboyang713/projects/FinAgentOps/manuscripts/extended/extended-paper.tex#L271-L273) define a shared ex-ante chance-constrained problem over finite worlds $z \in \mathcal{Z}$ with prior $p_z \ge 0$ ($\sum_z p_z = 1$), deterministic signal-contingent actions $a_y \in \mathcal{A}$, expected cost $C = \sum_z p_z c(a_{y(z)}, z)$, and total violation probability $R = \sum_z p_z r(a_{y(z)}, z) \le \epsilon$.
    - **Valid inclusion for deterministic partitions (noiseless partial observations $Y = \eta(Z)$):** When a signal is a deterministic coarsening $\eta: \mathcal{Z} \to \mathcal{Y}$ of the latent state $z$ (for example, revealing one link's categorical state `world.link_states[edge_idx]` while leaving other links and sites unobserved):
      1. Any deterministic no-information action $a_0 \in \mathcal{A}$ is emulated by the constant map $\phi_{a_0}(y) \equiv a_0$, yielding identical $C$ and $R$; hence $\Pi_0^{\mathrm{det}}(\epsilon) \subseteq \Pi_{\eta(Z)}^{\mathrm{det}}(\epsilon)$.
      2. Any deterministic $\mathcal{Y}$-contingent policy $\phi: \mathcal{Y} \to \mathcal{A}$ is emulated under perfect $Z$-observation by the deterministic composition $\psi_\phi(z) := \phi(\eta(z))$, yielding identical $C$ and $R$; hence $\Pi_{\eta(Z)}^{\mathrm{det}}(\epsilon) \subseteq \Pi_{\mathrm{PI}}^{\mathrm{det}}(\epsilon)$.
      3. Consequently, whenever $\Pi_0^{\mathrm{det}}(\epsilon) \neq \emptyset$, $J_{\mathrm{PI}}^{\mathrm{det}} \le J_{\eta(Z)}^{\mathrm{det}} \le J_0^{\mathrm{det}}$, and both constrained EVPI and partitional gross VOI are nonnegative.
    - **Valid first inequality for stochastic (noisy) signals $Y \sim q(\cdot \mid Z)$:** For any conditional likelihood $q(y \mid z)$ ($\sum_y q(y \mid z) = 1$), the constant deterministic policy $\phi_{a_0}(y) \equiv a_0$ still satisfies $\sum_z p_z \sum_y q(y \mid z) c(a_0, z) = \sum_z p_z c(a_0, z)$ and $\sum_z p_z \sum_y q(y \mid z) r(a_0, z) = \sum_z p_z r(a_0, z)$. Thus $J_Y^{\mathrm{det}} \le J_0^{\mathrm{det}}$ holds unconditionally for noisy signals.
    - **Valid branchwise negative-delta diagnosis:** [FINITE_HORIZON_INFORMATION_MODEL.md](file:///home/yanboyang713/projects/FinAgentOps/research/FINITE_HORIZON_INFORMATION_MODEL.md#L35) and [test_chance_constrained_information.py](file:///home/yanboyang713/projects/FinAgentOps/tests/test_chance_constrained_information.py#L24-L40) accurately prove that imposing $P(r=1 \mid Y=y) \le \epsilon$ separately in every posterior branch breaks policy-set inclusion and can yield negative pseudo-EVPI (`0 - 2 = -2`).
    
    ### Reasoned Concerns
    1. **The second inclusion ($J_{\mathrm{PI}}^{\mathrm{det}} \le J_Y^{\mathrm{det}}$) FAILS in general for deterministic policies when $Y$ is a genuinely noisy (stochastic) signal of $Z$:**
       - Both [FINITE_HORIZON_INFORMATION_MODEL.md](file:///home/yanboyang713/projects/FinAgentOps/research/FINITE_HORIZON_INFORMATION_MODEL.md#L33) (*"every noisy-signal policy can be emulated after perfect state observation. Therefore ... `J_PI<=J_Y<=J_0`"*) and [extended-paper.tex](file:///home/yanboyang713/projects/FinAgentOps/manuscripts/extended/extended-paper.tex#L271-L273) assert $J_{\mathrm{PI}} \le J_Y$ while restricting the policy class to **deterministic** policies (`a(Y)` / `a(Z)`).
       - **Exact counterexample (informative noisy sensor):** Let $\mathcal{Z} = \{\mathrm{good}, \mathrm{bad}\}$ with prior $p = (0.80, 0.20)$, $\mathcal{A} = \{\mathrm{risky}, \mathrm{safe}\}$, costs $c(\mathrm{risky}, \cdot) = 0$ and $c(\mathrm{safe}, \cdot) = 10$, violations $r(\mathrm{risky}, \mathrm{good}) = 0$, $r(\mathrm{risky}, \mathrm{bad}) = 1$, $r(\mathrm{safe}, \cdot) = 0$, and shared chance limit $\epsilon = 0.10$.
         - *Deterministic no-info:* $\mathrm{risky}$ violates w.p. $0.20 > 0.10$; $\mathrm{safe}$ costs $J_0^{\mathrm{det}} = 10.0$.
         - *Deterministic perfect state observation ($\psi: \mathcal{Z} \to \mathcal{A}$):* $\psi(\mathrm{good}) = \mathrm{risky}, \psi(\mathrm{bad}) = \mathrm{risky}$ violates w.p. $0.20 > 0.10$ (infeasible); the best feasible deterministic state policy is $\psi(\mathrm{good}) = \mathrm{risky}, \psi(\mathrm{bad}) = \mathrm{safe}$, giving $J_{\mathrm{PI}}^{\mathrm{det}}(\mathcal{Z}) = 0.80(0) + 0.20(10) = \mathbf{2.0}$ (violation $0.0$).
         - *Deterministic policy on an informative noisy binary sensor $Y \in \{\hat{g}, \hat{b}\}$:* Let $q(\hat{g} \mid \mathrm{good}) = 0.95, q(\hat{b} \mid \mathrm{good}) = 0.05$ and $q(\hat{g} \mid \mathrm{bad}) = 0.50, q(\hat{b} \mid \mathrm{bad}) = 0.50$. The **deterministic** signal policy $\phi(\hat{g}) = \mathrm{risky}, \phi(\hat{b}) = \mathrm{safe}$ has ex-ante violation probability $0.80(0.95)(0) + 0.20(0.50)(1) = \mathbf{0.10} \le \epsilon$ (feasible) and expected cost $(0.80 \times 0.05 + 0.20 \times 0.50) \times 10 = \mathbf{1.4} < \mathbf{2.0} = J_{\mathrm{PI}}^{\mathrm{det}}(\mathcal{Z})$.
       - **Root cause:** Conditional on $Z = \mathrm{bad}$, emulating $\phi(Y)$ after observing $Z$ requires playing $\mathrm{risky}$ with probability $q(\hat{g} \mid \mathrm{bad}) = 0.50$, which is a **randomized** state-contingent policy. Under a shared chance constraint, sensor noise acts as a randomization device that lets a deterministic $Y$-policy spend slack in $\epsilon$ that no deterministic $Z$-policy can spend. By the same mechanism, stochastic Blackwell garbling $Y_1 \sim \kappa(\cdot \mid Y_2)$ ([extended-paper.tex](file:///home/yanboyang713/projects/FinAgentOps/manuscripts/extended/extended-paper.tex#L273)) requires randomized policies to guarantee $J_{Y_2} \le J_{Y_1}$ under a shared chance constraint.
       - *(Note: If one expands the world space to $\Omega = \mathcal{Z} \times \mathcal{Y}$ and defines "perfect information" as observing $(Z, Y)$ including the sensor's noise realization, $J_{(Z,Y)}^{\mathrm{det}} = 1.0 \le 1.4$ holds by partitional inclusion on $\Omega$, but $J_{(Z,Y)}^{\mathrm{det}}$ depends on the sensor's noise distribution and is no longer a sensor-independent physical-state benchmark $J_{\mathrm{PI}}(\mathcal{Z})$.)*
    2. **Nonemptiness hypothesis wording:** Writing *"whenever the feasible sets are nonempty, $J_{\mathrm{PI}} \le J_Y \le J_0$"* is slightly loose if $\Pi_0(\epsilon) = \emptyset$ while $\Pi_Y(\epsilon) \neq \emptyset$: for finite real-valued minima, nonemptiness of the **no-information** feasible set $\Pi_0(\epsilon) \neq \emptyset$ suffices (and implies $\Pi_Y(\epsilon), \Pi_{\mathrm{PI}}(\epsilon) \neq \emptyset$), whereas if $\Pi_0(\epsilon) = \emptyset$ one must take $J_0 = +\infty$.
    
    ### Proposals
    - Explicitly scope the deterministic-policy inclusion theorem in [FINITE_HORIZON_INFORMATION_MODEL.md](file:///home/yanboyang713/projects/FinAgentOps/research/FINITE_HORIZON_INFORMATION_MODEL.md#L33-L37) and [extended-paper.tex](file:///home/yanboyang713/projects/FinAgentOps/manuscripts/extended/extended-paper.tex#L271-L273) to **either**:
      1. **Deterministic coarsenings / partitional observations** $Y = \eta(Z)$ (such as noiseless subset-of-links revelation), or instances certified to satisfy statewise unconstrained dominance ($J_{\mathrm{PI}}^{\mathrm{det}} = J_{\mathrm{PI}}^{\mathrm{rand}}$); **or**
      2. **Randomized signal-contingent policies** $\pi(a \mid y) \in \Delta(\mathcal{A})$, where emulating $\tilde{\pi}(a \mid z) = \sum_y q(y \mid z)\pi(a \mid y)$ is always valid and $J_{\mathrm{PI}}^{\mathrm{rand}} \le J_Y^{\mathrm{rand}} \le J_0^{\mathrm{rand}}$ (in the counterexample above, $1.0 \le 1.4 \le 5.0$) holds for arbitrary noisy channels and stochastic Blackwell garblings.
    
    ---
    
    ## 2. Code and Test Audit of `chance_constrained_information.py` (Question 2)
    
    ### Artifact-Verified Facts
    - `solve_finite_policy()` in [chance_constrained_information.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/simulation/chance_constrained_information.py#L17-L72) validates nonempty dimensions, finite nonnegative `world_weights` with positive total mass, `chance_limit` in `[0, 1]`, and finite `costs`; normalizes `weights` via `math.fsum` (`#L42-L45`); extracts unique signal order via `dict.fromkeys(signals)` (`#L49`); and exhaustively evaluates `product(range(n_actions), repeat=len(signal_values))` (`#L52-L72`).
    - [test_chance_constrained_information.py](file:///home/yanboyang713/projects/FinAgentOps/tests/test_chance_constrained_information.py#L6-L47) contains 3 tests: a 2-state zero-EVPI preservation check, a branchwise negative-delta counterexample (`-2`), and two `ValueError` checks (zero total probability mass and universal infeasibility).
    
    ### Reasoned Concerns
    1. **Sequence concatenation bug on mixed `Sequence` types and 2D NumPy arrays ([chance_constrained_information.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/simulation/chance_constrained_information.py#L37)):**
       - `if any(len(row) != n_actions for row in costs + violations):` uses `+` on `costs: Sequence[Sequence[float]]` and `violations: Sequence[Sequence[bool]]`. Passing a `list` for `costs` and a `tuple` for `violations` raises `TypeError: can only concatenate list (not "tuple") to list` despite matching the type signature. Passing 2D `numpy.ndarray`s performs **elementwise numeric addition** rather than row concatenation.
    2. **Absolute `1e-12` cost-improvement threshold breaks micro-USD optimization and transitivity ([chance_constrained_information.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/simulation/chance_constrained_information.py#L68)):**
       - `if best is None or candidate.expected_cost < best.expected_cost - 1e-12:` refuses to update `best` when cost reductions are $\le 10^{-12}$. Because FinAgentOps workflow VOI values reach $10^{-8}$–$10^{-9}$ USD (e.g., `1.41e-8` in [penalty_0p00/candidate_voi.csv](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/penalty_0p00/candidate_voi.csv#L11)), and because a sequence of $K$ candidates each improving by $8 \times 10^{-13}$ never triggers an update ("creeping tie" non-transitivity), an absolute $10^{-12}$ floor is unsafe (cf. the scale-relative fix already adopted in `_strictly_larger` in [scalable_experiment.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/simulation/scalable_experiment.py#L37-L40)). Exact ties also ignore lower `violation_probability`.
    3. **Silent boolean coercion of numeric violation rates and `chance_limit == 0.0` slack ([chance_constrained_information.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/simulation/chance_constrained_information.py#L57-L61)):**
       - `bool(violations[w][...])` silently coerces fractional conditional violation rates (e.g., `0.05` $\to$ `True` $= 1.0$) instead of validating `{False, True}` or `[0.0, 1.0]`.
       - At `chance_limit = 0.0`, `violation_probability <= chance_limit + 1e-12` accepts strictly violating policies on rare worlds with probability $\le 10^{-12}$.
    4. **Other minor input/API edge cases:**
       - Duplicate `actions` labels (`actions = ["a", "a"]`) are not rejected, making `PolicyValue.actions_by_signal` (`#L14`, `#L65-L66`) ambiguous.
       - `tuple(signal_values.index(y) for y in signals)` (`#L50`) is $O(|W||Y|)$ instead of $O(|W|)$ via a dict lookup.
       - Noisy channels $q(y \mid z)$ have no direct interface; callers must manually materialize $|\mathcal{Z}||\mathcal{Y}|$ product worlds.
    5. **Deterministic-policy limitation and test coverage gaps:**
       - Excluding randomization alters **both** $J_0$ and $J_{\mathrm{PI}}$ whenever $\epsilon$ does not divide state masses evenly. For instance, in the test model of [test_chance_constrained_information.py](file:///home/yanboyang713/projects/FinAgentOps/tests/test_chance_constrained_information.py#L10-L17) (`weights=[0.9, 0.1]`, `costs=[[0, 20], [0, 20]]`), changing `chance_limit` from `0.10` to `0.05` yields $J_0^{\mathrm{det}} = 20, J_{\mathrm{PI}}^{\mathrm{det}} = 2 \implies \mathrm{EVPI}^{\mathrm{det}} = 18$, whereas randomized policies achieve $J_0^{\mathrm{rand}} = 10, J_{\mathrm{PI}}^{\mathrm{rand}} = 1 \implies \mathrm{EVPI}^{\mathrm{rand}} = 9$ (a $2\times$ discrepancy).
       - [test_chance_constrained_information.py](file:///home/yanboyang713/projects/FinAgentOps/tests/test_chance_constrained_information.py#L1-L47) has **no test with strictly positive constrained EVPI or positive noisy VOI**, no unnormalized-weight test, no boundary `chance_limit` (`0.0`, `1.0`) test, and no mixed-sequence or micro-cost test.
    
    ### Proposals
    - Replace `costs + violations` with `itertools.chain(costs, violations)`, build `signal_to_idx = {y: i for i, y in enumerate(signal_values)}`, reject duplicate `actions`, validate `violations` as finite rates in `[0.0, 1.0]` (generalizing `bool` cleanly), enforce exact `violation_probability == 0.0` when `chance_limit == 0.0`, and use exact `math.fsum` ordering `(expected_cost, violation_probability, action_indices)` (or scale-relative tolerance `1e-12 * max(abs(a), abs(b))`) rather than an absolute `- 1e-12` floor.
    
    ---
    
    ## 3. Assessment of the Full-State Risk-Neutral EVPI Certificate in `audit_scalable_model.py` (Question 3)
    
    ### Artifact-Verified Facts
    - In `audit_instance()` ([audit_scalable_model.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/evaluation/audit_scalable_model.py#L33-L47), `#L140-L186`), `enumerate_worlds_exact()` enumerates all positive-probability link/site states $\mathcal{W}$ ($\sum_{w \in \mathcal{W}} p_w = 1$ within `1e-10`; [scalable_experiment.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/simulation/scalable_experiment.py#L288-L315)), and `mapping_space` enumerates all $|\mathcal{S}|^{|V|}$ placements $\mathcal{M}$ (`27` or `243`).
    - For each singleton world `([world], [1.0])`:
      - `singleton.evaluate(mapping)` produces a binary `scenario_miss` $v(x, w) \in \{0.0, 1.0\}$, `mean = c(x, w)`, `cvar = c(x, w)` ([scalable_experiment.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/simulation/scalable_experiment.py#L65-L76)), and `score = (1 - \lambda)c + \lambda c = c(x, w)` (exact in IEEE-754 float for `risk_weight = 0.5`).
      - At `chance_limit = 0.10 < 1.0`, `singleton._key(mapping, "risk")` ([scalable_experiment.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/simulation/scalable_experiment.py#L495-L500)) assigns prefix `0` to safe mappings ($v = 0$) and `1` to violating mappings ($v = 1$). Hence:
        - If safe mappings exist (`best_safe < inf`), `pi_map` chooses a safe mapping attaining `best_safe` ($v = 0$).
        - If no safe mapping exists (`best_safe == inf`), `pi_map` minimizes `score = cost` over all mappings, attaining `best_failed` $= \min_{x \in \mathcal{M}} c(x, w)$ ($v = 1$).
    - **Sufficiency proof for the audited `$0.05`, `$0.50`, and `$5.00` runs:**
      - When `voluntary_failure_cheaper == 0`, every world $w \in \mathcal{W}$ with `best_safe < inf` satisfies $\text{best\_safe}(w) \le \text{best\_failed}(w)$ (up to `1e-15`; in the `$0.05`–`$5.00` artifacts the actual gap is $\ge \$0.032$), so `pi_map` achieves the **unconstrained** worldwise minimum cost $c^*(w) := \min_{x \in \mathcal{M}} c(x, w)$ in **every** positive-probability world $w \in \mathcal{W}$ (both safe-admitting and forced-failure worlds).
      - Because any deterministic **or randomized** policy $\tilde{\pi}(\cdot \mid y)$ under any signal $q(y \mid w)$ satisfies $\sum_w p_w \sum_{y, x} q(y \mid w)\tilde{\pi}(x \mid y) c(x, w) \ge \sum_w p_w \min_{x \in \mathcal{M}} c(x, w) = \text{full\_pi\_cost}$, and `full_pi_violation == forced_failure_probability = 2.5e-7 <= 0.10`, $\pi_{\mathrm{PI}}$ is feasible under the shared ex-ante $0.10$ constraint and globally optimal:
        $$J_{\mathrm{PI}}^{\mathrm{det}}(0.10) = J_{\mathrm{PI}}^{\mathrm{rand}}(0.10) = J_{\mathrm{PI}}^{\mathrm{unconstrained}} = \text{full\_pi\_cost}.$$
      - Furthermore, across all 45 rows of [penalty_0p05/instances.csv](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/penalty_0p05/instances.csv#L2-L46), [penalty_0p50/instances.csv](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/penalty_0p50/instances.csv#L2-L46), and [penalty_5p00/instances.csv](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/penalty_5p00/instances.csv#L2-L46), `exact_mean_miss_probability = 0.0005 <= 0.10`, confirming that `mean_map` (`all-s01`) is ex-ante chance-feasible (and since $P_f \ge \$0.05$ exceeds every workflow's total API+compute cost $\le \$0.0181$, `all-s01` is also the unconstrained prior expected-cost minimizer, so $J_0^{\mathrm{det}}(0.10) = J_0^{\mathrm{rand}}(0.10) = \text{mean\_cost}$).
      - **Conclusion on Q3:** For the `$0.05`, `$0.50`, and `$5.00` audited runs, the conditions verified in the artifacts **are mathematically sufficient** to identify `risk_neutral_cost_saving_vs_full_state_pi_usd` (`mean_cost - full_pi_cost`) as exact shared-constraint risk-neutral EVPI (even over randomized policies).
    - **First-principles verification of `2.5e-7` forced failure and economic mechanism:** From [site_catalog.csv](file:///home/yanboyang713/projects/FinAgentOps/configs/site_catalog.csv#L2-L4), `s01` (`cpu_factor=1.29, availability=0.9995`) and `s02` (`cpu_factor=0.96, availability=0.9995`) meet the $1.15\times$ deadline, whereas `s00` (`cpu_factor=0.8008`, $1/0.8008 = 1.2488 > 1.15$) misses the deadline even when up. Forced failure occurs iff both `s01` and `s02` are down: $(5 \times 10^{-4})^2 = \mathbf{2.5 \times 10^{-7}}$. *(Model note: in the $0.997 \times 2.5 \times 10^{-7}$ sub-case where `s00` is up, `pi_map` maps tasks to a down site `s01` to avoid paying task API/compute bills while incurring the same single failure penalty.)*
    
    ### Reasoned Concerns (Code-Level Certificate Edge Cases Outside the 45 Audited Cases)
    1. **Prior feasibility (`mean_miss <= chance_limit + 1e-12`) is omitted from `strict_feasibility_pi_is_cost_optimal_under_chance_limit` ([audit_scalable_model.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/evaluation/audit_scalable_model.py#L46-L47), `#L183-L185`):**
       - If an infrastructure instance has **no** chance-feasible prior mapping (e.g., 2 sites each with availability $0.85$ at `chance_limit = 0.10`, so any static mapping has miss rate $\ge 0.15 > 0.10$, while PI forced-failure is $0.15^2 = 0.0225 \le 0.10$), `prior.solve_exact("mean")` silently falls back to the least-violating **infeasible** mapping (`#L498`), yet `strict_feasibility_pi_is_cost_optimal_under_chance_limit` still returns `1`, causing [analyze_failure_penalty_sensitivity.py](file:///home/yanboyang713/projects/FinAgentOps/scripts/analyze_failure_penalty_sensitivity.py#L45-L48) (`#L76-L79`) to label `mean_cost - full_pi_cost` as certified EVPI when $J_0(\epsilon) = +\infty$.
    2. **`chance_limit == 1.0` corner case and `"risk"` vs `"mean"` singleton call ([audit_scalable_model.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/evaluation/audit_scalable_model.py#L150), `#L183-L185`):**
       - If `chance_limit == 1.0`, `violation = 1.0 <= 1.0 + 1e-12` is `True` inside a singleton world, so `singleton.solve_exact("risk")` does not exclude binary-violation maps (contrary to the handoff description), and `voluntary_failure_cheaper > 0` marks the certificate `0` even though unconstrained recourse is valid at $\epsilon = 1.0$.
       - Calling `singleton.solve_exact("risk")` instead of `singleton.solve_exact("mean")` relies on `(1 - w)*c + w*c == c`, which can differ by 1 ULP for `risk_weight` values such as `0.3`.
    3. **Sufficient, not necessary; deterministic vs randomized $J_0(\epsilon)$:**
       - If a workflow has high task costs ($> P_f$) such that `voluntary_failure_cheaper == 0` still holds statewise via a cheap safe alternative, or if `mean_map` binds near $\epsilon$, `mean_cost` is $J_0^{\mathrm{det}}(\epsilon)$, which can exceed $J_0^{\mathrm{rand}}(\epsilon)$ if mixing with an infeasible mapping lowers prior expected cost. (Does not occur in the `$0.05`–`$5.00` cohort because `all-s01` is unconstrained-optimal.)
    
    ### Proposals
    - In [audit_scalable_model.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/evaluation/audit_scalable_model.py#L150-L186), evaluate full-state risk-neutral PI directly via `singleton.solve_exact("mean")` (or `best_safe if best_safe < math.inf else best_failed`) and gate EVPI certification on `mean_miss <= chance_limit + 1e-12 and full_pi_violation <= chance_limit + 1e-12 and (voluntary_failure_cheaper == 0 or chance_limit >= 1.0 - 1e-12)`.
    
    ---
    
    ## 4. Penalty Sensitivity (`$0, $0.05, $0.50, $5.00`), Certificate Interpretation, and Bootstrap Intervals (Question 4)
    
    ### Artifact-Verified Facts
    - **Ceteris paribus provenance:** Across [penalty_0p00/metadata.json](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/penalty_0p00/metadata.json#L1-L47), [penalty_0p05/metadata.json](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/penalty_0p05/metadata.json#L1-L47), [penalty_0p50/metadata.json](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/penalty_0p50/metadata.json#L1-L47), [penalty_5p00/metadata.json](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/penalty_5p00/metadata.json#L1-L47), and [summary.metadata.json](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/summary.metadata.json#L1-L17), `source_revision` (`c47c7b4...`), `source_sha256` for `audit_scalable_model.py` (`13b2a1af...`) and `scalable_experiment.py` (`0cc59933...`), the 15 workflows, 3 topologies, `risk_weight=0.5`, `alpha=0.9`, `chance_limit=0.1`, `inspection_cost_usd=0.0005`, `coordinate_rounds=1`, `bootstrap_samples=2000`, and `bootstrap_seed=7331` are identical. In [scalable_experiment.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/simulation/scalable_experiment.py#L462-L463), `failure_penalty_usd` enters **only** `penalty = self.failure_penalty_usd if violation else 0.0`.
    - **Exact algebraic check of [summary.csv](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/summary.csv#L1-L5):**
      - At `$0.05`, `$0.50`, and `$5.00`, `0/45` risk or mean mappings change (all remain `all-s01` with prior miss probability $0.0005$ and PI forced-failure probability $2.5 \times 10^{-7}$).
      - Prior cost shifts by exactly $0.0005 \cdot (P_f - 0.05)$ in every single case: $+0.000225$ at `$0.50` and $+0.002475$ at `$5.00`.
      - Certified risk-neutral EVPI shifts by exactly $(0.0005 - 2.5 \times 10^{-7})(P_f - 0.05) = 0.00049975 \cdot (P_f - 0.05)$:
        - `$0.05`: `$0.0000190851112098` ($< \$0.0005$ fee)
        - `$0.50`: `$0.0000190851112098 + 0.0002248875 = $0.0002439726112098` ($< \$0.0005$ fee; matches CSV to 16 digits)
        - `$5.00`: `$0.0000190851112098 + 0.0024737625 = $0.0024928476112098` ($> \$0.0005$ fee; matches CSV to 16 digits)
      - *(Economic check: at `$0.05`, avoided penalty mass $0.00049975 \times \$0.05 = \$0.0000249875$ minus the $\$0.0000059024$ API+compute bill paid when PI rescues the workflow onto `s02` yields $\$0.0000190851$.)*
      - At `$0.00`, avoiding task API/compute bills via outage blocking ("failure arbitrage") changes `25/45` risk mappings and `36/45` mean mappings (up to `2.38%` miss rate in sparse topologies) and makes failing maps cheaper in `3,630` enumerated states ($15 \times 142$ in Full Mesh $+ 30 \times 50$ in sparse topologies). `risk_neutral_evpi_certificate_passed = 0` and `mean_certified_risk_neutral_evpi_usd = nan`.
    - **Responsible interpretation in [results/failure_penalty_sensitivity_final_20261211/README.md](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/README.md#L3-L9), [DECISIONS.md](file:///home/yanboyang713/projects/FinAgentOps/research/DECISIONS.md#L5-L10) (`#L143-L149`), and [extended-paper.tex](file:///home/yanboyang713/projects/FinAgentOps/manuscripts/extended/extended-paper.tex#L403-L405):**
      - Correctly treats the penalty grid as illustrative and uncalibrated.
      - Correctly rejects the `$0.00` negative recourse gap (`-$0.0001036` in [penalty_0p00/summary.csv](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/penalty_0p00/summary.csv#L5)) as non-EVPI.
      - Correctly clusters paired resamples by the 15 `(workflow_id, pattern)` clusters (averaging across the 3 topologies per cluster before resampling in [analyze_failure_penalty_sensitivity.py](file:///home/yanboyang713/projects/FinAgentOps/scripts/analyze_failure_penalty_sensitivity.py#L49-L63)), states that CIs reflect workflow-sample variation only, and explicitly flags the `$0.50` (`[0.000225, 0.000225]`) and `$5.00` (`[0.002475, 0.002475]`) intervals as **degenerate deterministic algebraic shifts**, not statistical precision.
    
    ### Reasoned Concerns
    1. **`research/OVERNIGHT_RESEARCH_REPORT_20261211.md` is unsynchronized with D-028/D-029 and the sensitivity run:**
       - Although listed in the handoff's evidence paths, [OVERNIGHT_RESEARCH_REPORT_20261211.md](file:///home/yanboyang713/projects/FinAgentOps/research/OVERNIGHT_RESEARCH_REPORT_20261211.md#L177-L200) does not yet mention `failure_penalty_sensitivity_final_20261211`, `chance_constrained_information.py`, or the `$0` certificate failure, and line 199 still labels `$0.0001057755` as *"Full-state terminal score EVPI"* rather than a branchwise posterior score reduction.
    2. **Self-contradictory generated `README.md` and `metadata.json` in `audit_scalable_model.py` ([audit_scalable_model.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/evaluation/audit_scalable_model.py#L281-L283), `#L321-L325`):**
       - Every per-penalty subdirectory (including `penalty_0p05`, `penalty_0p50`, `penalty_5p00`) contains hardcoded text asserting that *"expected-cost recourse is not maximal under an ex-ante chance constraint"*, directly contradicting `strict_feasibility_pi_is_cost_optimal_under_chance_limit = 1` in those same directories.
       - Similarly, per-level [penalty_0p00/summary.csv](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/penalty_0p00/summary.csv#L5-L6) emits unmasked negative cost-saving CIs without noting in `summary.csv` that the certificate failed on all 45 rows.
    3. **Minor statistical and wording details:**
       - [results/failure_penalty_sensitivity_final_20261211/README.md](file:///home/yanboyang713/projects/FinAgentOps/results/failure_penalty_sensitivity_final_20261211/README.md#L3) says *"per deadline violation"*, whereas the penalty applies to any outage/incompleteness/deadline violation (and all `0.0005` prior violations at `$0.05`–`$5.00` are `s01` site outages, not slow completions).
       - Quantile indexing differs slightly between [audit_scalable_model.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/evaluation/audit_scalable_model.py#L265-L266) (`int(0.025 * 2000) -> 50`, `int(0.975 * 2000) -> 1950`) and [analyze_failure_penalty_sensitivity.py](file:///home/yanboyang713/projects/FinAgentOps/scripts/analyze_failure_penalty_sensitivity.py#L62-L63) (`int(0.025 * 1999) -> 49`, `int(0.975 * 1999) -> 1949`), and the 15 clusters span only 3 OAT domains (one per pattern).
    
    ### Proposals
    - Synchronize [OVERNIGHT_RESEARCH_REPORT_20261211.md](file:///home/yanboyang713/projects/FinAgentOps/research/OVERNIGHT_RESEARCH_REPORT_20261211.md#L177-L200) with D-028/D-029 before the final checkpoint, and update the generated `README.md`/`metadata.json` strings in [audit_scalable_model.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/evaluation/audit_scalable_model.py#L281-L283) (`#L321-L325`) to state that expected-cost recourse is maximal under a shared ex-ante chance constraint *iff* the strict-feasibility certificate passes.
    
    ---
    
    ## 5. Claims to Narrow, Additional Regression Tests, and Feasible Exact Formulations (Question 5)
    
    ### Reasoned Concerns: Unsupported or Inconsistent Claims to Narrow
    1. **Noisy-signal deterministic policy-set inclusion ([FINITE_HORIZON_INFORMATION_MODEL.md](file:///home/yanboyang713/projects/FinAgentOps/research/FINITE_HORIZON_INFORMATION_MODEL.md#L33), [extended-paper.tex](file:///home/yanboyang713/projects/FinAgentOps/manuscripts/extended/extended-paper.tex#L271-L273)):** Narrow $J_{\mathrm{PI}} \le J_Y$ (and stochastic Blackwell monotonicity under a shared chance constraint) to partitional observations $Y = \eta(Z)$, certified unconstrained-dominant instances, or randomized policies (per Section 1).
    2. **Internal manuscript inconsistencies in [extended-paper.tex](file:///home/yanboyang713/projects/FinAgentOps/manuscripts/extended/extended-paper.tex#L51) (`#L98`, `#L408`):**
       - Line 51 (*"policy-level chance-constrained EVPI is not yet evaluated"*) and Conclusion line 408 (*"reported posterior score changes and cost recourse are conditional branchwise diagnostics, not an ex-ante chance-constrained EVPI benchmark"*) contradict Abstract line 39 and Section 5 lines 371 & 403–405. Narrow lines 51 and 408 so branchwise score changes and uncertified (`$0`) cost recourse are rejected as EVPI, while `$0.05` certified risk-neutral full-state cost EVPI is stated consistently (and risk-aware/CVaR + noisy-link shared-chance EVPI remain open).
       - Line 98 still says *"despite a declared `\texttt{STATE\_AVAILABILITY}` constant"*, contradicting line 380 and [scalable_experiment.py](file:///home/yanboyang713/projects/FinAgentOps/src/finagentops/simulation/scalable_experiment.py#L29-L31) where it was removed.
    3. **Scope of the fee-comparison conclusion ([DECISIONS.md](file:///home/yanboyang713/projects/FinAgentOps/research/DECISIONS.md#L9), [CLAIM_EVIDENCE_MATRIX.md](file:///home/yanboyang713/projects/FinAgentOps/research/CLAIM_EVIDENCE_MATRIX.md#L21-L23)):** State explicitly that *"no information policy can earn positive net value at the `$0.0005` fee"* holds for **single-execution risk-neutral expected expenditure** in the `$0.05`-penalty 3-site model (where max per-case certified EVPI is `$0.0000228 < $0.0005`), and does not exclude multi-execution amortization ($H \ge 27$ static runs), higher failure valuations (`$5.00`), or a future coherent ex-ante CVaR objective.
    
    ### Proposals: Additional Regression Tests Needed
    1. **`tests/test_chance_constrained_information.py`:**
       - Mixed sequence types (`list` `costs` + `tuple` `violations`, and 2D `np.ndarray`s) for line 37.
       - Micro-USD cost differences (`<= 1e-12`) and gradual step chains for line 68, plus strict `chance_limit = 0.0` with weight `1e-13` for line 61.
       - Strictly positive shared-constraint EVPI and partitional VOI ($0 < \mathrm{VOI}(\eta(Z)) < \mathrm{EVPI}$).
       - The 2-state noisy-sensor counterexample ($J_Y^{\mathrm{det}} = 1.4 < 2.0 = J_{\mathrm{PI}}^{\mathrm{det}}(\mathcal{Z})$ vs $J_{\mathrm{PI}}^{\mathrm{rand}} = 1.0 \le J_Y^{\mathrm{rand}} = 1.4 \le J_0^{\mathrm{rand}} = 5.0$).
    2. **New `tests/test_audit_scalable_model.py` (currently neither `audit_scalable_model.py` nor `analyze_failure_penalty_sensitivity.py` has unit tests):**
       - Tiny 2-site synthetic audit verifying certificate pass (`$0.05` penalty), certificate failure and `NaN` masking (`$0.00` penalty), and certificate rejection when **no prior mapping is chance-feasible** (`exact_mean_miss_probability > chance_limit`).
    
    ### Proposals: Feasible Exact Formulations (Pure Python Stdlib / NumPy Only — No SciPy, No GPU/Cloud)
    `solve_finite_policy` scales as $O(|A|^{|Y|}|W|)$, which blocks workflow-level integration ($|A| = 243 \implies 243^3 \approx 1.43 \times 10^7$ for one link, $243^{27}$ for all links, $243^{216}$ for full state). Pre-aggregating branch cost and violation contributions $C_{y,a} = \sum_w p(w,y)c(a,w)$ and $R_{y,a} = \sum_w p(w,y)r(a,w)$ in $O(|W||A|)$ decouples the $m = |Y|$ signal branches except for the **single scalar budget** $\sum_{y=1}^m R_{y, a_y} \le \epsilon$, enabling two fast exact solvers in pure Python stdlib:
    
    1. **Exact Randomized Shared-Constraint Oracle via Greedy LP Multiple-Choice Knapsack ($O(m|A|\log(m|A|))$ stdlib, ~25 lines, no `scipy.optimize.linprog`):**
       - Solve $\min_{\pi \ge 0} \sum_{y,a} C_{y,a}\pi_{y,a}$ s.t. $\sum_a \pi_{y,a} = 1$ ($\forall y$) and $\sum_{y,a} R_{y,a}\pi_{y,a} \le \epsilon$:
         1. In each branch $y$, sort actions by $(R_{y,a}, C_{y,a})$, prune dominated points, and extract the **lower convex hull** of $(R_{y,a}, C_{y,a})$ via a 10-line monotone-chain stack (the same 2D envelope geometry already implemented in `_prune_two_state` in `finite_horizon_alpha.py`). Start each branch at its minimum-violation action $a_y^{(0)}$; if $\sum_y R_{y, a_y^{(0)}} > \epsilon$, the problem is infeasible.
         2. Each hull edge $j \to j+1$ in branch $y$ has violation increment $\Delta R_{y,j} > 0$ and strictly decreasing marginal cost-saving slope $s_{y,j} = (C_{y,a_j} - C_{y,a_{j+1}}) / \Delta R_{y,j} > 0$. Pool all hull edges across all $m$ branches, sort descending by $s_{y,j}$, and greedily allocate remaining budget $B = \epsilon - \sum_y R_{y, a_y^{(0)}}$, taking one fractional step $\theta = B / \Delta R_{y^*, j^*} \in (0,1)$ on at most **one** boundary signal branch.
       - **Why this is ideal:** By KKT duality ($\lambda^* = s_{y^*, j^*}$), it is **100% exact** for randomized policies, restores universal $0 \le \mathrm{VOI}(Y_1) \le \mathrm{VOI}(Y_2) \le \mathrm{EVPI}$ for all noisy/Blackwell signals, randomizes on at most 1 branch, runs in **$< 5\text{ ms}$** for $m = 27, |A| = 243$, and for full-state PI at `$0.00` penalty ($m = 216$, where each world has at most 2 points: `best_safe` at $R=0$ and `best_failed` at $R=p_w$, slope $s_w = \text{best\_safe}_w - \text{best\_failed}_w$) reduces to sorting 216 numbers by $(\text{best\_safe}_w - \text{best\_failed}_w)$ descending!
    2. **Exact Deterministic Shared-Constraint Oracle via Within-Branch Pareto Pruning + LP-Bounded Branch-and-Bound (Pure Python):**
       - Before searching deterministic policies, prune within each branch $y$ any action $a'$ dominated by $a$ with $R_{y,a} \le R_{y,a'}$ and $C_{y,a} \le C_{y,a'}$. In singleton worlds ($m = 216$), $|\mathcal{A}_w|$ collapses from $243$ to **at most $2$** (`best_safe`, `best_failed`); in 1-link branches ($m = 3$), $|\mathcal{A}_y^*|$ typically collapses from $243$ to $\lesssim 15$.
       - Run depth-first branch-and-bound over $\mathcal{A}_1^* \times \dots \times \mathcal{A}_m^*$, initialized with the deterministic feasible policy from setting $\theta = 0$ in Solver 1, and prune subtrees using Solver 1's $O(1)$-amortized LP lower bound on remaining branches. This solves exact deterministic 1-link VOI, network EVPI, and `$0.00`-penalty full-state EVPI on the 3-site cohort in milliseconds without SciPy.
    
    ---
    
    ## 6. Review Limitations and Uncertainty
    
    - **Static inspection only:** No Python scripts, unit tests, bootstrap jobs, SHA-256 checks, or LaTeX builds were executed during this review; provenance hashes and CSV values were cross-checked by reading the committed/working-tree files directly, not by rerunning generators.
    - **Uninspected out-of-scope artifacts:** Git status, raw ignored trace inputs under `data/raw/`, and full workflow JSONL records in `results/open_agent_traces/workflows.jsonl` were not inspected beyond what was needed to answer the five bounded questions.
    - **Model-conditional scope:** Certifying risk-neutral EVPI on the 45 three-site synthetic cases does not validate the 3-site catalog's dominant-site structure, failure-penalty realism, unmodeled failure-detection latency, finite capacity/queueing, or coherent ex-ante CVaR policy value, all of which remain open.

## Execution diagnostics

None reported.
