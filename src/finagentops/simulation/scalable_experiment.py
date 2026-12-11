"""Scalable synthetic multi-cloud placement and information acquisition study.

The legacy exact three-site simulator is intentionally unchanged. This module
uses a related per-episode expenditure and chance-constrained nested-CVaR
objective, with explicit scalable-model assumptions for link/site outages,
route transit, and API billing. It uses Monte Carlo evaluation and a
coordinate-descent placement solver for larger site sets.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
import random
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
FAILURE_PENALTY_USD = 0.05
# Link state 0/1 are operational good/degraded states; state 2 is down.
# The former STATE_AVAILABILITY tuple was unused and implied an unmodeled
# second availability draw, so it is intentionally removed.
STATE_BANDWIDTH_FACTOR = (1.0, 0.25, 0.0)
STATE_LATENCY_FACTOR = (1.0, 2.5, math.inf)
TOPOLOGIES = ("full_mesh", "hub_and_spoke", "selective_peering")


def _strictly_larger(candidate: float, incumbent: float) -> bool:
    """Strict cost/VOI comparison robust to USD scale without a $1 floor."""
    return (candidate > incumbent
            and candidate - incumbent > 1e-12 * max(abs(candidate), abs(incumbent)))


def empirical_upper_cvar(values: list[float], alpha: float,
                         weights: list[float] | None = None) -> float:
    """Upper-tail CVaR for a finite weighted empirical distribution.

    Uses fractional mass at the VaR boundary, matching the Rockafellar--
    Uryasev empirical expected-shortfall definition when N*(1-alpha) is not
    an integer.
    """
    if not values:
        raise ValueError("CVaR requires at least one observation")
    if any(not math.isfinite(float(value)) for value in values):
        raise ValueError("CVaR values must be finite")
    if not 0.0 <= alpha < 1.0:
        raise ValueError("alpha must be in [0, 1)")
    if weights is None:
        weights = [1.0 / len(values)] * len(values)
    if (len(weights) != len(values)
            or any(not math.isfinite(float(weight)) or weight < 0.0 for weight in weights)):
        raise ValueError("weights must be finite, nonnegative, and match values")
    weight_sum = math.fsum(weights)
    if weight_sum <= 0.0:
        raise ValueError("weights must have positive sum")
    ordered = sorted(((float(value), weight / weight_sum)
                      for value, weight in zip(values, weights)), reverse=True)
    tail_mass = 1.0 - alpha
    remaining = tail_mass
    numerator = 0.0
    for value, mass in ordered:
        taken = min(remaining, mass)
        numerator += taken * value
        remaining -= taken
        if remaining <= 1e-15:
            break
    return numerator / tail_mass


@dataclass(frozen=True)
class Site:
    site_id: str
    site_name: str
    provider: str
    region: str
    zone: str
    metro: str
    latitude: float
    longitude: float
    cpu_factor: float
    hourly_usd: float
    availability: float
    egress_usd_per_gb: float


@dataclass(frozen=True)
class Link:
    a: int
    b: int
    name: str
    bandwidth_mbps: float
    latency_ms: float
    probabilities: tuple[float, float, float]
    distance_km: float
    intra_egress_usd_per_gb: float


class Infrastructure:
    def __init__(self, sites: list[Site], topology: str):
        if topology not in TOPOLOGIES:
            raise ValueError(f"unknown topology {topology!r}")
        if not 2 <= len(sites) <= 50:
            raise ValueError("site count must be between 2 and 50")
        self.sites = sites
        self.topology = topology
        self.edges = topology_edges(sites, topology)
        self.links = [make_link(sites, a, b) for a, b in self.edges]
        self.edge_index = {edge: i for i, edge in enumerate(self.edges)}
        if not is_connected(len(sites), self.edges):
            raise ValueError(f"topology {topology} is disconnected for {len(sites)} sites")


def _haversine(a: Site, b: Site) -> float:
    rad = math.pi / 180
    lat1, lat2 = a.latitude * rad, b.latitude * rad
    dlat = lat2 - lat1
    dlon = (b.longitude - a.longitude) * rad
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(h))


def load_sites(path: Path, count: int) -> list[Site]:
    with path.open(newline="", encoding="utf-8") as stream:
        all_sites = list(csv.DictReader(stream))
    if count > len(all_sites):
        raise ValueError(f"catalog has {len(all_sites)} sites; requested {count}")
    return [Site(
        site_id=r["site_id"], site_name=r["site_name"], provider=r["provider"],
        region=r["region"], zone=r["zone"], metro=r["metro"],
        latitude=float(r["latitude"]), longitude=float(r["longitude"]),
        cpu_factor=float(r["cpu_factor"]), hourly_usd=float(r["hourly_usd"]),
        availability=float(r["availability"]), egress_usd_per_gb=float(r["egress_usd_per_gb"]),
    ) for r in all_sites[:count]]


def topology_edges(sites: list[Site], topology: str) -> list[tuple[int, int]]:
    n = len(sites)
    if topology == "full_mesh":
        return [(a, b) for a in range(n) for b in range(a + 1, n)]
    if topology == "hub_and_spoke":
        return [(0, i) for i in range(1, n)]
    if topology != "selective_peering":
        raise ValueError(f"unknown topology {topology!r}")

    # Selective peering is an MST over geographic distance plus one nearest
    # cross-provider peering per site. It is connected and O(n) sparse.
    edges: set[tuple[int, int]] = set()
    visited = {0}
    while len(visited) < n:
        options = [(_haversine(sites[i], sites[j]), i, j)
                   for i in visited for j in range(n) if j not in visited]
        _, a, b = min(options)
        edges.add((min(a, b), max(a, b)))
        visited.add(b)
    for i, site in enumerate(sites):
        options = [(_haversine(site, other), j) for j, other in enumerate(sites)
                   if j != i and other.provider != site.provider]
        if options:
            _, j = min(options)
            edges.add((min(i, j), max(i, j)))
    return sorted(edges)


def is_connected(n: int, edges: list[tuple[int, int]]) -> bool:
    if n == 0:
        return False
    seen = {0}
    stack = [0]
    adjacent = [[] for _ in range(n)]
    for a, b in edges:
        adjacent[a].append(b)
        adjacent[b].append(a)
    while stack:
        for nxt in adjacent[stack.pop()]:
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return len(seen) == n


def make_link(sites: list[Site], a: int, b: int) -> Link:
    left, right = sites[a], sites[b]
    distance = _haversine(left, right)
    same_provider, same_region, same_metro = (
        left.provider == right.provider, left.region == right.region, left.metro == right.metro)
    if same_region:
        latency = 2.0 if same_provider else 4.0
    else:
        latency = max(3.0, distance / 100.0 + 4.0 + (5.0 if not same_provider else 0.0))
    if same_provider and same_region:
        bandwidth = 10_000.0
        probabilities = (0.975, 0.022, 0.003)
    elif same_provider:
        bandwidth = 2_500.0 if distance < 4_000 else 1_000.0
        probabilities = (0.94, 0.05, 0.01) if distance < 4_000 else (0.90, 0.075, 0.025)
    elif same_metro:
        bandwidth = 1_000.0
        probabilities = (0.94, 0.05, 0.01)
    else:
        bandwidth = max(200.0, 2_000.0 / (1.0 + distance / 2_000.0))
        probabilities = (0.87, 0.09, 0.04) if distance < 8_000 else (0.82, 0.11, 0.07)
    # Deterministic bounded link-to-link variation; no random realization is
    # selected to favor a policy.
    digest = hashlib.sha256(f"{left.site_id}|{right.site_id}".encode()).digest()
    latency_factor = 0.90 + int.from_bytes(digest[:2], "big") / 65535 * 0.20
    bandwidth_factor = 0.75 + int.from_bytes(digest[2:4], "big") / 65535 * 0.50
    intra = 0.01 if same_provider and same_region else (0.02 if same_provider else 0.0)
    return Link(a, b, f"{left.site_id}--{right.site_id}", bandwidth * bandwidth_factor,
                latency * latency_factor, probabilities, distance, intra)


def _stable_rng(seed: int, workflow_id: str, key: str) -> random.Random:
    digest = hashlib.sha256(f"{seed}|{workflow_id}|{key}".encode()).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


@dataclass
class World:
    link_states: tuple[int, ...]
    site_up: tuple[bool, ...]
    routes: dict[float, tuple[np.ndarray, np.ndarray]]


def _route_matrices(infra: Infrastructure, states: tuple[int, ...], payload: float,
                    site_up: tuple[bool, ...] | None = None):
    n = len(infra.sites)
    distance = np.full((n, n), np.inf, dtype=np.float64)
    egress = np.full((n, n), np.inf, dtype=np.float64)
    np.fill_diagonal(distance, 0.0)
    np.fill_diagonal(egress, 0.0)
    if site_up is None:
        site_up = tuple(True for _ in infra.sites)
    for link, state in zip(infra.links, states):
        if state == 2 or not site_up[link.a] or not site_up[link.b]:
            continue
        factor = STATE_BANDWIDTH_FACTOR[state]
        latency = link.latency_ms * STATE_LATENCY_FACTOR[state]
        serialization = payload * 8 / (link.bandwidth_mbps * factor * 1_000_000) * 1000
        distance[link.a, link.b] = distance[link.b, link.a] = latency + serialization
        src, dst = infra.sites[link.a], infra.sites[link.b]
        if link.intra_egress_usd_per_gb:
            rate_ab = rate_ba = link.intra_egress_usd_per_gb
        else:
            rate_ab, rate_ba = src.egress_usd_per_gb, dst.egress_usd_per_gb
        egress[link.a, link.b], egress[link.b, link.a] = rate_ab, rate_ba
    # Vectorized Floyd-Warshall; updates are simultaneous and ties preserve the
    # existing route, making path selection deterministic.
    for k in range(n):
        if not site_up[k]:
            continue
        candidate = distance[:, k, None] + distance[None, k, :]
        better = candidate < distance
        if np.any(better):
            candidate_egress = egress[:, k, None] + egress[None, k, :]
            egress = np.where(better, candidate_egress, egress)
            distance = np.minimum(distance, candidate)
    return distance, egress


def generate_worlds(infra: Infrastructure, workflow_id: str, seed: int,
                    count: int, payloads: tuple[float, ...]) -> list[World]:
    worlds = []
    for sample in range(count):
        states = []
        for link in infra.links:
            rng = _stable_rng(seed, workflow_id, f"world-{sample}|link-{link.name}")
            u = rng.random()
            states.append(0 if u < link.probabilities[0]
                          else 1 if u < sum(link.probabilities[:2]) else 2)
        state_tuple = tuple(states)
        site_up = tuple(_stable_rng(seed, workflow_id, f"world-{sample}|site-{s.site_id}").random()
                        < s.availability for s in infra.sites)
        routes = {round(payload, 3): _route_matrices(infra, state_tuple, payload, site_up)
                  for payload in payloads}
        worlds.append(World(state_tuple, site_up, routes))
    return worlds


def enumerate_worlds_exact(infra: Infrastructure, payloads: tuple[float, ...],
                           max_worlds: int = 100_000) -> list[tuple[World, float]]:
    """Enumerate the independent link/site prior exactly for small systems."""
    world_count = 3 ** len(infra.links) * 2 ** len(infra.sites)
    if world_count > max_worlds:
        raise ValueError(f"exact infrastructure enumeration requires {world_count} worlds; limit is {max_worlds}")
    result = []
    for states in itertools.product(range(3), repeat=len(infra.links)):
        link_probability = math.prod(infra.links[i].probabilities[state]
                                     for i, state in enumerate(states))
        if link_probability == 0.0:
            continue
        for availability_bits in itertools.product((False, True), repeat=len(infra.sites)):
            site_probability = math.prod(
                site.availability if up else (1.0 - site.availability)
                for site, up in zip(infra.sites, availability_bits))
            probability = link_probability * site_probability
            if probability == 0.0:
                continue
            route_tables = {
                round(payload, 3): _route_matrices(infra, states, payload, availability_bits)
                for payload in set(payloads)
            }
            result.append((World(tuple(states), tuple(availability_bits), route_tables), probability))
    total = math.fsum(probability for _, probability in result)
    if not math.isclose(total, 1.0, rel_tol=1e-10, abs_tol=1e-12):
        raise ArithmeticError(f"enumerated prior probabilities sum to {total}, not one")
    return result


def condition_worlds(infra: Infrastructure, base: list[World], observations: dict[int, int],
                     payloads: tuple[float, ...]) -> list[World]:
    if not observations:
        return base
    result = []
    for world in base:
        states = list(world.link_states)
        for edge_idx, state in observations.items():
            states[edge_idx] = state
        state_tuple = tuple(states)
        result.append(World(state_tuple, world.site_up,
                            {round(p, 3): _route_matrices(infra, state_tuple, p, world.site_up) for p in payloads}))
    return result


class PlacementSolver:
    def __init__(self, workflow: dict, infra: Infrastructure, worlds: list[World],
                 risk_weight: float, alpha: float, chance_limit: float,
                 world_weights: list[float] | None = None,
                 failure_penalty_usd: float = FAILURE_PENALTY_USD):
        self.workflow, self.infra, self.worlds = workflow, infra, worlds
        self.risk_weight, self.alpha, self.chance_limit = risk_weight, alpha, chance_limit
        if not math.isfinite(failure_penalty_usd) or failure_penalty_usd < 0.0:
            raise ValueError("failure_penalty_usd must be finite and nonnegative")
        self.failure_penalty_usd = failure_penalty_usd
        if not 0.0 <= risk_weight <= 1.0:
            raise ValueError("risk_weight must be in [0, 1]")
        if not 0.0 <= alpha < 1.0:
            raise ValueError("alpha must be in [0, 1)")
        if not 0.0 <= chance_limit <= 1.0:
            raise ValueError("chance_limit must be in [0, 1]")
        self.nodes = workflow["nodes"]
        self.n = len(self.nodes)
        if not self.worlds:
            raise ValueError("at least one infrastructure world is required")
        if world_weights is None:
            self.world_weights = [1.0 / len(self.worlds)] * len(self.worlds)
        else:
            if len(world_weights) != len(self.worlds) or any(w < 0.0 for w in world_weights):
                raise ValueError("world_weights must be nonnegative and match worlds")
            total_weight = math.fsum(world_weights)
            if total_weight <= 0.0:
                raise ValueError("world_weights must have positive sum")
            self.world_weights = [w / total_weight for w in world_weights]
        self.edges = workflow["edges"]
        self.payloads = tuple(sorted({round(float(e["payload_bytes"]), 3) for e in self.edges}))
        self.order = self._topological_order()
        self.pred = [[] for _ in self.nodes]
        for edge in self.edges:
            self.pred[self._idx(edge["target"])].append((self._idx(edge["source"]), edge))
        self.cache: dict[tuple[int, ...], tuple[float, float, float, float]] = {}
        self.component_cache: dict[tuple[int, ...], dict[str, float]] = {}
        self.score_calls = 0

    def _idx(self, node_id: str) -> int:
        return next(i for i, n in enumerate(self.nodes) if n["id"] == node_id)

    def _topological_order(self) -> list[int]:
        indegree = [0] * self.n
        children = [[] for _ in self.nodes]
        for edge in self.edges:
            a, b = self._idx(edge["source"]), self._idx(edge["target"])
            indegree[b] += 1
            children[a].append(b)
        ready = [i for i, d in enumerate(indegree) if d == 0]
        order = []
        while ready:
            u = ready.pop(0)
            order.append(u)
            for v in sorted(children[u]):
                indegree[v] -= 1
                if indegree[v] == 0:
                    ready.append(v)
        if len(order) != self.n:
            raise ValueError("workflow DAG contains a cycle")
        return order

    def evaluate(self, mapping: tuple[int, ...]) -> tuple[float, float, float, float]:
        if mapping in self.cache:
            return self.cache[mapping]
        if len(mapping) != self.n or any(site < 0 or site >= len(self.infra.sites)
                                         for site in mapping):
            raise ValueError("mapping must assign every task to a valid site")
        self.score_calls += 1
        costs, violations, completion_latencies = [], [], []
        completion_weights = []
        api_costs, compute_costs, egress_costs, failure_costs = [], [], [], []
        workflow_api_cost = float(self.workflow.get("api_cost_usd", 0.0))
        deadline = max(1.0, float(self.workflow["observed_service_latency_ms"]) * 1.15)
        for world_index, world in enumerate(self.worlds):
            finish = [0.0] * self.n
            executed = [False] * self.n
            egress_cost = 0.0
            compute = 0.0
            api = 0.0
            failed = False
            any_executed = False
            for i in self.order:
                site = self.infra.sites[mapping[i]]
                if not world.site_up[mapping[i]]:
                    failed = True
                    continue
                start = 0.0
                blocked = False
                task_egress = 0.0
                for parent, edge in self.pred[i]:
                    if not executed[parent]:
                        blocked = True
                        break
                    src, dst = mapping[parent], mapping[i]
                    if src == dst:
                        # Co-location removes only network delay and transfer
                        # charge. DAG precedence still requires parent finish.
                        start = max(start, finish[parent])
                        continue
                    payload = round(float(edge["payload_bytes"]), 3)
                    delays, transfer = world.routes[payload]
                    if not math.isfinite(float(delays[src, dst])):
                        blocked = True
                        failed = True
                        break
                    start = max(start, finish[parent] + float(delays[src, dst]))
                    task_egress += (float(edge["payload_bytes"]) / 1_000_000_000
                                    * float(transfer[src, dst]))
                # Successful predecessor transfers are billable even if a
                # different predecessor later blocks this fork-join task.
                egress_cost += task_egress
                if blocked:
                    failed = True
                    continue
                service = float(self.nodes[i]["service_ms"])
                finish[i] = start + service / site.cpu_factor
                executed[i] = True
                any_executed = True
                compute += (service * site.hourly_usd
                            / (3_600_000 * site.cpu_factor))
                if "api_cost_usd" in self.nodes[i]:
                    api += float(self.nodes[i]["api_cost_usd"])
            makespan = max((finish[i] for i in range(self.n) if executed[i]), default=0.0)
            violation = failed or not all(executed) or makespan > deadline
            if not any("api_cost_usd" in node for node in self.nodes) and any_executed:
                # Compatibility for hand-built workflows predating per-task
                # OAT costs. Reconstructed OAT records always carry node costs.
                api = workflow_api_cost
            penalty = self.failure_penalty_usd if violation else 0.0
            costs.append(api + compute + egress_cost + penalty)
            api_costs.append(api)
            compute_costs.append(compute)
            egress_costs.append(egress_cost)
            failure_costs.append(penalty)
            violations.append(float(violation))
            completed = all(executed)
            completion_latencies.append(makespan if completed else 0.0)
            completion_weights.append(self.world_weights[world_index] if completed else 0.0)
        mean = math.fsum(weight * cost for weight, cost in zip(self.world_weights, costs))
        cvar = empirical_upper_cvar(costs, self.alpha, self.world_weights)
        score = (1.0 - self.risk_weight) * mean + self.risk_weight * cvar
        miss_prob = math.fsum(weight * miss for weight, miss in zip(self.world_weights, violations))
        completion_probability = math.fsum(completion_weights)
        mean_latency = (
            math.fsum(weight * latency for weight, latency in zip(completion_weights, completion_latencies))
            / completion_probability if completion_probability > 0.0 else None
        )
        result = (score, mean, miss_prob, mean_latency)
        self.cache[mapping] = result
        self.component_cache[mapping] = {
            "api_cost_usd": math.fsum(w * x for w, x in zip(self.world_weights, api_costs)),
            "compute_cost_usd": math.fsum(w * x for w, x in zip(self.world_weights, compute_costs)),
            "egress_cost_usd": math.fsum(w * x for w, x in zip(self.world_weights, egress_costs)),
            "failure_penalty_usd": math.fsum(w * x for w, x in zip(self.world_weights, failure_costs)),
            "completion_probability": completion_probability,
        }
        return result

    def _key(self, mapping: tuple[int, ...], objective: str):
        score, mean, violation, latency = self.evaluate(mapping)
        latency_tiebreak = latency if latency is not None else math.inf
        feasible = violation <= self.chance_limit + 1e-12
        if objective == "mean":
            return ((0, mean, score, latency_tiebreak) if feasible
                    else (1, violation, mean, score))
        return ((0, score, mean, latency_tiebreak) if feasible
                else (1, violation, score, mean))

    def solve(self, objective: str = "risk", warm: tuple[int, ...] | None = None,
              rounds: int = 2) -> tuple[int, ...]:
        m = len(self.infra.sites)
        if warm is not None:
            starts = [warm]
        else:
            cheapest = min(range(m), key=lambda i: self.infra.sites[i].hourly_usd /
                           self.infra.sites[i].cpu_factor)
            fastest = max(range(m), key=lambda i: self.infra.sites[i].cpu_factor)
            reliable = max(range(m), key=lambda i: self.infra.sites[i].availability)
            starts = [tuple([site] * self.n) for site in dict.fromkeys((cheapest, fastest, reliable))]
        best = None
        for initial in starts:
            mapping = list(initial)
            for _ in range(rounds):
                changed = False
                for task in self.order:
                    options = []
                    for site in range(m):
                        candidate = mapping.copy()
                        candidate[task] = site
                        candidate_tuple = tuple(candidate)
                        options.append((self._key(candidate_tuple, objective), candidate_tuple))
                    selected = min(options, key=lambda item: (item[0], item[1]))[1]
                    if selected[task] != mapping[task]:
                        mapping[task] = selected[task]
                        changed = True
                if not changed:
                    break
            candidate = tuple(mapping)
            if best is None or (self._key(candidate, objective), candidate) < (self._key(best, objective), best):
                best = candidate
        return best or tuple([0] * self.n)

    def solve_exact(self, objective: str = "risk", max_mappings: int = 100_000) -> tuple[int, ...]:
        """Exhaustively solve small placement instances for audit/benchmark use."""
        site_count = len(self.infra.sites)
        mapping_count = site_count ** self.n
        if mapping_count > max_mappings:
            raise ValueError(f"exact placement requires {mapping_count} mappings; limit is {max_mappings}")
        return min(itertools.product(range(site_count), repeat=self.n),
                   key=lambda mapping: (self._key(mapping, objective), mapping))

    def taskwise_greedy(self) -> tuple[int, ...]:
        m = len(self.infra.sites)
        provisional = min(range(m), key=lambda i: self.infra.sites[i].hourly_usd /
                          self.infra.sites[i].cpu_factor)
        mapping = [provisional] * self.n
        for task in self.order:
            choices = []
            for site in range(m):
                trial = mapping.copy()
                trial[task] = site
                value = tuple(trial)
                choices.append((self._key(value, "risk"), value))
            mapping = list(min(choices, key=lambda x: (x[0], x[1]))[1])
        return tuple(mapping)


def candidate_links(infra: Infrastructure, cap: int) -> list[int]:
    q = len(infra.links)
    k = min(q, max(1, cap))
    if q <= k:
        return list(range(q))
    # Stable hash-rank sample: nested site prefixes retain the same candidate
    # actions for links already present. It is a computational screen, not an
    # assertion that omitted links have zero value.
    ranked = sorted(range(q), key=lambda i: hashlib.sha256(infra.links[i].name.encode()).digest())
    return sorted(ranked[:k])


def mapping_string(mapping: tuple[int, ...], nodes: list[dict], sites: list[Site]) -> str:
    return ";".join(f"{node['step_id']}={sites[mapping[i]].site_id}" for i, node in enumerate(nodes))


def realized_world(infra: Infrastructure, workflow_id: str, seed: int, payloads: tuple[float, ...]):
    states = []
    for link in infra.links:
        rng = _stable_rng(seed, workflow_id, f"real|link-{link.name}")
        u = rng.random()
        states.append(0 if u < link.probabilities[0]
                      else 1 if u < sum(link.probabilities[:2]) else 2)
    sites_up = tuple(_stable_rng(seed, workflow_id, f"real|site-{site.site_id}").random()
                     < site.availability for site in infra.sites)
    state_tuple = tuple(states)
    return World(state_tuple, sites_up,
                 {round(p, 3): _route_matrices(infra, state_tuple, p, sites_up) for p in payloads})


def run_episode(workflow: dict, infra: Infrastructure, seed: int, samples: int,
                inspect_cap: int, inspection_cost: float, max_inspections: int,
                risk_weight: float, alpha: float, chance_limit: float,
                optimization_rounds: int, service_scale: float = 1.0,
                payload_scale: float = 1.0) -> list[dict]:
    workflow = json.loads(json.dumps(workflow))
    for node in workflow["nodes"]:
        node["service_ms"] *= service_scale
    workflow["observed_service_latency_ms"] *= service_scale
    for edge in workflow["edges"]:
        edge["payload_bytes"] *= payload_scale
    workflow_id = workflow["run_id"]
    payloads = tuple(sorted({round(float(e["payload_bytes"]), 3) for e in workflow["edges"]}))
    base_worlds = generate_worlds(infra, workflow_id, seed, samples, payloads)
    pool = candidate_links(infra, inspect_cap)
    true_world = realized_world(infra, workflow_id, seed, payloads)
    true_states = {idx: state for idx, state in enumerate(true_world.link_states)}
    context_cache: dict[tuple[tuple[int, int], ...], list[World]] = {(): base_worlds}

    def solve(observations, objective="risk", warm=None, rounds=optimization_rounds):
        key = tuple(sorted(observations.items()))
        if key not in context_cache:
            context_cache[key] = condition_worlds(infra, base_worlds, dict(key), payloads)
        # Reuse posterior worlds, but isolate each optimizer instance. Sharing
        # PlacementSolver also shares its evaluation cache and counters, which
        # contaminates per-policy runtime and score-call measurements.
        solver = PlacementSolver(workflow, infra, context_cache[key], risk_weight, alpha, chance_limit)
        mapping = solver.solve(objective=objective, warm=warm, rounds=rounds)
        return solver, mapping

    prior_started = time.perf_counter()
    prior_solver, prior_map = solve({})
    prior_metrics = prior_solver.evaluate(prior_map)
    prior_elapsed = time.perf_counter() - prior_started
    # Repeated one-step VOI. Each child placement uses the same coordinate
    # solver and the same Monte Carlo base worlds, with the candidate edge
    # state clamped to the branch value. No policy sees the realized state
    # before choosing to inspect.
    voi_obs: dict[int, int] = {}
    voi_mapping = prior_map
    voi_calls = 0
    inspection_seq = []
    accepted_nets = []
    voi_diagnostics: list[dict] = []
    voi_started = time.perf_counter()
    while len(inspection_seq) < max_inspections:
        current_solver, current_map = solve(voi_obs, warm=voi_mapping, rounds=1)
        voi_calls += current_solver.score_calls
        current_score, current_mean_cost, _, _ = current_solver.evaluate(current_map)
        best_action, best_net = None, 0.0
        decision_records = []
        for edge_idx in pool:
            if edge_idx in voi_obs:
                continue
            link = infra.links[edge_idx]
            expected_score = 0.0
            expected_cost = 0.0
            switch_probability = 0.0
            for state, probability in enumerate(link.probabilities):
                if probability <= 0:
                    continue
                branch = dict(voi_obs)
                branch[edge_idx] = state
                branch_solver, branch_map = solve(branch, warm=current_map, rounds=1)
                branch_score, branch_cost, _, _ = branch_solver.evaluate(branch_map)
                expected_score += probability * branch_score
                expected_cost += probability * branch_cost
                voi_calls += branch_solver.score_calls
                if branch_map != current_map:
                    switch_probability += probability
            # Inspection is an expenditure. Gate it on expected monetary
            # operating-cost reduction; averaging posterior conditional CVaR
            # can fall even with a fixed placement and is not dollar savings.
            gross = current_mean_cost - expected_cost
            if abs(gross) <= 1e-12 * max(abs(current_mean_cost), abs(expected_cost), 1e-30):
                gross = 0.0
            net = gross - inspection_cost
            score_voi = current_score - expected_score
            record = {
                "step": len(inspection_seq) + 1,
                "edge_index": edge_idx,
                "link": link.name,
                "conditioning_observations_json": json.dumps({
                    infra.links[idx].name: state for idx, state in sorted(voi_obs.items())
                }, sort_keys=True),
                "state_probabilities_json": json.dumps(link.probabilities),
                "current_terminal_score_usd": current_score,
                "expected_posterior_score_usd": expected_score,
                "current_expected_operating_cost_usd": current_mean_cost,
                "expected_posterior_operating_cost_usd": expected_cost,
                "gross_voi_usd": gross,
                "inspection_cost_usd": inspection_cost,
                "net_voi_usd": net,
                "gross_risk_score_voi_usd": score_voi,
                "net_risk_score_voi_usd": score_voi - inspection_cost,
                "placement_switch_probability": switch_probability,
                "selected": False,
            }
            decision_records.append(record)
            if _strictly_larger(net, best_net):
                best_action, best_net = edge_idx, net
        if best_action is not None:
            for record in decision_records:
                if record["edge_index"] == best_action:
                    record["selected"] = True
                    break
        voi_diagnostics.extend(decision_records)
        if best_action is None:
            break
        accepted_nets.append(best_net)
        voi_obs[best_action] = true_states[best_action]
        inspection_seq.append(best_action)
        update_solver, voi_mapping = solve(voi_obs, warm=current_map, rounds=1)
        voi_calls += update_solver.score_calls
    voi_elapsed = time.perf_counter() - voi_started

    # Policies share infrastructure, prior scenarios, candidate action pool,
    # and placement optimizer. Random inspection receives the same realized
    # action count as greedy VOI, but randomizes which candidate links it buys.
    random_rng = _stable_rng(seed, workflow_id, f"random-matched|{infra.topology}|{len(infra.sites)}")
    random_edges = sorted(random_rng.sample(pool, min(len(inspection_seq), len(pool)))) if pool else []
    random_obs = {idx: true_states[idx] for idx in random_edges}
    candidate_obs = {idx: true_states[idx] for idx in pool}
    all_obs = {idx: true_states[idx] for idx in range(len(infra.links))}

    policy_specs = [
        ("no_inspection", {}, "risk", None, optimization_rounds),
        ("cheapest_feasible", {}, "mean", None, optimization_rounds),
        ("taskwise_greedy", {}, "risk", None, 1),
        ("adaptive_voi", voi_obs, "risk", voi_mapping, 1),
        ("random_matched", random_obs, "risk", None, 1),
        ("inspect_all_candidates", candidate_obs, "risk", None, 1),
        ("inspect_all_physical", all_obs, "risk", None, 1),
    ]
    rows = []
    for policy, observations, objective, forced_map, rounds in policy_specs:
        policy_started = time.perf_counter()
        if forced_map is not None:
            final_map = forced_map
            posterior_solver, _ = solve(observations, warm=final_map, rounds=1)
        elif policy == "taskwise_greedy":
            posterior_solver, _ = solve({}, objective="risk", rounds=1)
            final_map = posterior_solver.taskwise_greedy()
        else:
            posterior_solver, final_map = solve(observations, objective=objective, rounds=rounds)
        expected_score, expected_cost, predicted_miss, predicted_latency = posterior_solver.evaluate(final_map)
        model_components = posterior_solver.component_cache[final_map]
        realized_solver = PlacementSolver(workflow, infra, [true_world], risk_weight, alpha, chance_limit)
        realized_score, realized_cost, realized_miss, realized_latency = realized_solver.evaluate(final_map)
        realized_components = realized_solver.component_cache[final_map]
        inspected = len(observations)
        actual_total = realized_cost + inspected * inspection_cost
        search_seconds = (prior_elapsed if policy == "no_inspection" else
                          prior_elapsed + voi_elapsed if policy == "adaptive_voi" else
                          time.perf_counter() - policy_started)
        rows.append({
            "workflow_id": workflow_id, "domain": workflow["domain"], "pattern": workflow["pattern"],
            "seed": seed, "site_count": len(infra.sites), "topology": infra.topology,
            "policy": policy, "mapping": mapping_string(final_map, workflow["nodes"], infra.sites),
            "model_score_usd": expected_score, "model_cost_usd": expected_cost,
            "model_api_cost_usd": model_components["api_cost_usd"],
            "model_compute_cost_usd": model_components["compute_cost_usd"],
            "model_egress_cost_usd": model_components["egress_cost_usd"],
            "model_failure_penalty_usd": model_components["failure_penalty_usd"],
            "predicted_slo_violation_rate": predicted_miss, "predicted_latency_ms": predicted_latency,
            "predicted_completion_probability": model_components["completion_probability"],
            "realized_cost_usd": realized_cost, "total_cost_usd": actual_total,
            "realized_api_cost_usd": realized_components["api_cost_usd"],
            "realized_compute_cost_usd": realized_components["compute_cost_usd"],
            "realized_egress_cost_usd": realized_components["egress_cost_usd"],
            "realized_failure_penalty_usd": realized_components["failure_penalty_usd"],
            "realized_slo_violation": int(realized_miss > 0), "realized_latency_ms": realized_latency,
            "realized_completion_probability": realized_components["completion_probability"],
            "inspection_count": inspected, "inspection_cost_usd": inspected * inspection_cost,
            "inspected_links": "|".join(infra.links[i].name for i in sorted(observations)),
            "candidate_link_count": len(pool), "physical_link_count": len(infra.links),
            "optimizer_score_calls": posterior_solver.score_calls,
            "voi_branch_score_calls": voi_calls if policy == "adaptive_voi" else 0,
            "adaptive_total_score_calls": (prior_solver.score_calls + voi_calls
                                           if policy == "adaptive_voi" else 0),
            "policy_search_seconds": search_seconds,
            "service_scale": service_scale, "payload_scale": payload_scale,
            "mean_accepted_net_expected_cost_voi_usd": statistics.fmean(accepted_nets) if accepted_nets else 0.0,
            # Kept as a compatibility alias for existing summary tools.
            "mean_accepted_net_voi_usd": statistics.fmean(accepted_nets) if accepted_nets else 0.0,
            "voi_candidate_diagnostics_json": json.dumps(voi_diagnostics, sort_keys=True),
        })
    return rows


def selected_workflows(workflows: list[dict], per_pattern: int, offset: int = 0) -> list[dict]:
    selected = []
    for pattern in ("sequential", "supervisor", "parallel"):
        group = sorted((w for w in workflows if w["pattern"] == pattern),
                       key=lambda w: (w["domain"], w["run_id"]))
        if offset + per_pattern > len(group):
            raise ValueError(f"requested indices {offset}:{offset + per_pattern} from {len(group)} {pattern} workflows")
        selected.extend(group[offset:offset + per_pattern])
    return selected


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--site-catalog", type=Path, default=Path("configs/site_catalog.csv"))
    parser.add_argument("--data-file", type=Path, default=Path("results/open_agent_traces/workflows.jsonl"))
    parser.add_argument("--output-dir", type=Path, default=Path("results/site_scaling_pilot"))
    parser.add_argument("--site-counts", default="3,5,8,10,15,20,50")
    parser.add_argument("--topologies", default=",".join(TOPOLOGIES))
    parser.add_argument("--workflows-per-pattern", type=int, default=2)
    parser.add_argument("--workflow-offset", type=int, default=0,
                        help="Offset within each sorted workflow pattern; lock a disjoint cohort for evaluation.")
    parser.add_argument("--seeds", default="6111")
    parser.add_argument("--scenario-samples", type=int, default=12)
    parser.add_argument("--inspection-candidates", type=int, default=4)
    parser.add_argument("--inspection-cost", type=float, default=0.0005)
    parser.add_argument("--max-inspections", type=int, default=2)
    parser.add_argument("--risk-weight", type=float, default=0.5)
    parser.add_argument("--alpha", type=float, default=0.90)
    parser.add_argument("--chance-limit", type=float, default=0.10)
    parser.add_argument("--optimization-rounds", type=int, default=2)
    parser.add_argument("--service-scale", type=float, default=1.0,
                        help="Scale service time and trace deadline together for a compute-intensity sensitivity.")
    parser.add_argument("--payload-scale", type=float, default=1.0,
                        help="Scale handoff bytes for a communication-intensity sensitivity.")
    config_args, _ = parser.parse_known_args()
    if config_args.config:
        parser.set_defaults(**json.loads(config_args.config.read_text(encoding="utf-8")))
    args = parser.parse_args()
    args.site_catalog = Path(args.site_catalog)
    args.data_file = Path(args.data_file)
    args.output_dir = Path(args.output_dir)
    counts = [int(x) for x in args.site_counts.split(",")]
    topologies = args.topologies.split(",")
    seeds = [int(x) for x in args.seeds.split(",")]
    for count in counts:
        if count < 3 or count > 50:
            parser.error("site counts must be in [3, 50]")
    if args.scenario_samples < 4 or args.workflows_per_pattern < 1:
        parser.error("scenario samples must be >=4 and workflows-per-pattern >=1")
    if args.workflow_offset < 0 or args.service_scale <= 0 or args.payload_scale <= 0:
        parser.error("workflow offset must be nonnegative and workload scales positive")
    with args.data_file.open(encoding="utf-8") as stream:
        workflows = [json.loads(line) for line in stream if line.strip()]
    workflows = selected_workflows(workflows, args.workflows_per_pattern, args.workflow_offset)
    rows = []
    run_started = time.perf_counter()
    total = len(counts) * len(topologies) * len(seeds) * len(workflows)
    completed = 0
    candidate_diagnostics = []
    for count in counts:
        sites = load_sites(args.site_catalog, count)
        for topology in topologies:
            infra = Infrastructure(sites, topology)
            for seed in seeds:
                for workflow in workflows:
                    episode_rows = run_episode(workflow, infra, seed, args.scenario_samples,
                        args.inspection_candidates, args.inspection_cost, args.max_inspections,
                        args.risk_weight, args.alpha, args.chance_limit, args.optimization_rounds,
                        args.service_scale, args.payload_scale)
                    rows.extend(episode_rows)
                    adaptive_row = next(row for row in episode_rows if row["policy"] == "adaptive_voi")
                    for diagnostic in json.loads(adaptive_row["voi_candidate_diagnostics_json"]):
                        candidate_diagnostics.append({
                            "workflow_id": workflow["run_id"], "domain": workflow["domain"],
                            "pattern": workflow["pattern"], "seed": seed,
                            "site_count": count, "topology": topology,
                            "service_scale": args.service_scale,
                            "payload_scale": args.payload_scale, **diagnostic,
                        })
                    completed += 1
                    print(f"completed {completed}/{total}: {count} sites, {topology}, {workflow['run_id']}, seed {seed}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / "episodes.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    diagnostic_fields = (list(candidate_diagnostics[0]) if candidate_diagnostics
                         else ["workflow_id", "seed", "site_count", "topology", "step",
                               "edge_index", "link", "gross_voi_usd", "inspection_cost_usd",
                               "net_voi_usd", "placement_switch_probability", "selected"])
    with (args.output_dir / "candidate_diagnostics.csv").open(
            "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=diagnostic_fields)
        writer.writeheader()
        writer.writerows(candidate_diagnostics)
    try:
        revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                  check=True, capture_output=True, text=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=ROOT,
                                    check=True, capture_output=True, text=True).stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        revision, dirty = None, None
    metadata = {
        "command": ["python3", *sys.argv], "source_revision": revision,
        "working_tree_dirty": dirty, "python_version": sys.version.split()[0],
        "runtime_seconds": round(time.perf_counter() - run_started, 3),
        "site_counts": counts, "topologies": topologies, "seeds": seeds,
        "workflows_per_pattern": args.workflows_per_pattern,
        "workflow_offset": args.workflow_offset,
        "workflows": [{"domain": w["domain"], "run_id": w["run_id"], "pattern": w["pattern"]} for w in workflows],
        "scenario_samples": args.scenario_samples, "inspection_candidates": args.inspection_candidates,
        "inspection_cost_usd_per_link": args.inspection_cost, "max_inspections": args.max_inspections,
        "risk_weight": args.risk_weight, "alpha": args.alpha, "chance_limit": args.chance_limit,
        "optimization_rounds": args.optimization_rounds,
        "service_scale": args.service_scale, "payload_scale": args.payload_scale,
        "optimizer": "deterministic multi-start coordinate descent for the prior placement; warm-start one-pass coordinate descent for posterior branches",
        "network_uncertainty": "independent categorical good/degraded/failed links; independent site availability draws",
        "limits": ["Scenario rates and site profiles are synthetic; catalog prices are reference anchors, not provider quotations.",
                   "Inspection is screened to a stable hash-ranked subset of physical links.",
                   "Large-site placement optimization is approximate; exact enumeration is infeasible for 50^5 mappings."],
    }
    (args.output_dir / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} policy rows from {total} paired infrastructure/workflow episodes to {args.output_dir}")


if __name__ == "__main__":
    main()
