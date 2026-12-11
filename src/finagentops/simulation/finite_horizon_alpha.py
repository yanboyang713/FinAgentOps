"""Exact two-state finite-horizon active-inspection DP using cost vectors.

This is an algorithmic alternative for small categorical models, not a
workload-level or scalable infrastructure optimizer. A deterministic policy's
conditional expected cost is affine in the prior; vectors outside the lower
envelope on the two-state probability simplex can be discarded.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from time import perf_counter
from typing import Sequence

import numpy as np

from finagentops.simulation.finite_horizon_information import Sensor, _validate


@dataclass(frozen=True)
class AlphaResult:
    """Exact prior value and retained vector counts by remaining horizon."""

    value: float
    retained_vectors: tuple[int, ...]
    candidate_vectors: tuple[int, ...]
    runtime_seconds: float


def _prune_two_state(vectors: Sequence[tuple[float, float]]) -> list[tuple[float, float]]:
    """Retain vectors minimizing cost for at least one belief in [0, 1].

    The objective of vector ``(v0, v1)`` at belief ``b=(x, 1-x)`` is a line.
    The sorted-slope lower hull retains exactly the lines active on the
    interval in real arithmetic. Ties at endpoints are retained when useful;
    equal-slope lines keep only the lower intercept.
    """
    # Equal slopes are parallel lines: retain only the one with the lowest
    # intercept (state-1 cost). Sorting slopes descending makes breakpoints
    # increase along the lower envelope as x increases.
    best_by_slope: dict[float, tuple[float, float]] = {}
    for raw in vectors:
        v = (float(raw[0]), float(raw[1]))
        if not all(np.isfinite(v)):
            raise ValueError("alpha vectors must be finite")
        slope = v[0] - v[1]
        incumbent = best_by_slope.get(slope)
        if incumbent is None or v[1] < incumbent[1]:
            best_by_slope[slope] = v
    unique = list(best_by_slope.values())
    if len(unique) <= 1:
        return unique

    lines = sorted(unique, key=lambda v: (-(v[0] - v[1]), v[1]))
    hull: list[tuple[float, float]] = []
    starts: list[float] = []
    for line in lines:
        slope, intercept = line[0] - line[1], line[1]
        start = -float("inf")
        while hull:
            previous = hull[-1]
            previous_slope, previous_intercept = previous[0] - previous[1], previous[1]
            start = (intercept - previous_intercept) / (previous_slope - slope)
            if start > starts[-1]:
                break
            hull.pop()
            starts.pop()
        if not hull:
            start = -float("inf")
        hull.append(line)
        starts.append(start)

    retained = []
    for index, line in enumerate(hull):
        start = starts[index]
        end = starts[index + 1] if index + 1 < len(starts) else float("inf")
        # A vector active only at a single tie point is unnecessary to retain;
        # its value is represented by the adjacent envelope lines.
        if max(start, 0.0) < min(end, 1.0) or (start <= 0.0 <= end) or (start <= 1.0 <= end):
            retained.append(line)
    return retained


def solve_finite_horizon_alpha(
    prior: Sequence[float],
    transition: Sequence[Sequence[float]],
    operating_cost: Sequence[Sequence[float]],
    sensors: Sequence[Sensor],
    horizon: int,
    switching_cost: Sequence[Sequence[float]] | None = None,
    previous_action: int | None = None,
) -> AlphaResult:
    """Solve exactly for two states by finite-horizon cost-vector pruning.

    Like ``solve_finite_horizon``, at most one sensor can be acquired at the
    start of each epoch. The observation concerns the current state, action is
    selected after observing it, and the Markov transition follows operation.
    Costs and sensor likelihoods follow the same conventions as that solver.

    This routine is specialized to two states because exact lower-envelope
    pruning over a one-dimensional simplex is simple and auditable. Candidate
    cross-sums can still grow exponentially; there is no polynomial-time claim.
    """
    costs_input = np.asarray(operating_cost, dtype=float)
    n_actions = len(costs_input)
    switch = switching_cost if switching_cost is not None else np.zeros((n_actions, n_actions))
    b, trans, costs, switches = _validate(
        prior, transition, operating_cost, switch, sensors, horizon
    )
    if len(b) != 2:
        raise ValueError("alpha-vector lower-envelope solver currently requires exactly two states")
    if previous_action is not None and not 0 <= previous_action < n_actions:
        raise ValueError("previous_action is outside action range")

    started = perf_counter()
    # gamma[p][j] is a set of vectors for j remaining periods conditional on
    # previous action p. The None key is used only for the initial decision.
    prevs: tuple[int | None, ...] = (None, *range(n_actions))
    next_gamma: dict[int | None, list[tuple[float, float]]] = {
        p: [(0.0, 0.0)] for p in prevs
    }
    retained_by_h: list[int] = []
    candidates_by_h: list[int] = []

    for _remaining in range(1, horizon + 1):
        current: dict[int | None, list[tuple[float, float]]] = {}
        candidates_this_horizon = 0
        for prev in prevs:
            best_candidates: list[tuple[float, float]] = []
            # None denotes no observation, represented as a one-outcome sensor.
            options: list[tuple[float, np.ndarray]] = [
                (0.0, np.ones((1, 2), dtype=float))
            ]
            options.extend(
                (float(sensor.cost), np.asarray(sensor.likelihood, dtype=float))
                for sensor in sensors
            )
            for fee, likelihood in options:
                branches: list[list[tuple[float, float]]] = []
                for y in range(likelihood.shape[0]):
                    branch_vectors: list[tuple[float, float]] = []
                    for action in range(n_actions):
                        switch_fee = (
                            float(switches[prev, action]) if prev is not None else 0.0
                        )
                        for continuation in next_gamma[action]:
                            expected_future = trans @ np.asarray(continuation)
                            branch_vectors.append(tuple(
                                likelihood[y, z]
                                * (costs[action, z] + switch_fee + expected_future[z])
                                for z in range(2)
                            ))
                    branches.append(branch_vectors)

                partials = [(fee, fee)]
                for branch_vectors in branches:
                    partials = _prune_two_state([
                        (left[0] + right[0], left[1] + right[1])
                        for left, right in product(partials, branch_vectors)
                    ])
                best_candidates.extend(partials)

            candidates_this_horizon += len(best_candidates)
            current[prev] = _prune_two_state(best_candidates)
        next_gamma = current
        candidates_by_h.append(candidates_this_horizon)
        retained_by_h.append(sum(len(v) for v in current.values()))

    initial_previous = previous_action
    vectors = next_gamma[initial_previous]
    value = min(float(b @ np.asarray(vector)) for vector in vectors)
    return AlphaResult(
        value=value,
        retained_vectors=tuple(retained_by_h),
        candidate_vectors=tuple(candidates_by_h),
        runtime_seconds=perf_counter() - started,
    )
