# INFO-DP-ALPHA-01 handoff

## Question and hypothesis
Can exact lower-envelope pruning of finite-horizon policy cost vectors reduce runtime versus enumerating reachable belief histories for a two-state active-inspection problem, while retaining exact values under the same finite model?

## Scope and budget
One CPU-only implementation/evaluation iteration, total runtime cap 10 minutes. Two latent states, two actions, zero/one binary sensor per epoch, horizon up to 10, no held-out infrastructure data and no tuning to real benchmark outcomes. Keep the existing belief-DP as an independent oracle. No GPU, paid cloud, or external dataset access. Record per-horizon vector counts and runtime; abort any individual case after 30 seconds.

## Owned files
`src/finagentops/simulation/finite_horizon_alpha.py`, `tests/test_finite_horizon_alpha.py`, `scripts/benchmark_finite_horizon_alpha.py`, and one unique results subdirectory. Shared research records are updated after validation. No manuscript novelty claim is authorized by this experiment.

## Mathematical model
Finite horizon; latent Markov state; one selected sensor (or none) per epoch; observation before action; finite operating cost table and previous-action switching costs. For two states a policy's conditional expected cost is affine in prior belief. Represent policies as cost vectors and prune vectors that are never on the lower envelope over the one-dimensional probability simplex. Confirm equivalence against the reachable-history recursion and direct exhaustive deterministic policies at small horizons. Floating-point tie handling and breakpoints must be stated.

## Decision criteria
Proceed only if equivalence tests pass and vector pruning provides a material runtime or memory advantage on at least part of the fixed horizon sweep. Otherwise record a negative result and keep the current solver. This is an algorithm engineering comparison, not a cloud-cost or research-novelty claim.
