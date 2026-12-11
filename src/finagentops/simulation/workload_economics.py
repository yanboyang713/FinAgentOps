"""Trace-ledger integration for small exact workload information benchmarks.

OAT API charges, tokens, service times, and DAG edges are trace observations.
Self-hosted serving rates, availability states, and deadlines are scenario
inputs; this module does not claim model-quality equivalence or GPU calibration.
"""
from __future__ import annotations

import itertools
import heapq
import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from finagentops.simulation.inference_economics import (
    InferenceEndpoint,
    ModelSpec,
    Request,
    inference_latency_seconds,
    model_eligible,
    request_charge,
)


def _m_g_1_mean_wait_seconds(arrival_rate_per_second: float,
                             deterministic_service_samples: Sequence[float]) -> float:
    """Pollaczek–Khinchine mean wait for Poisson M/G/1 with empirical mix.

    Task service sizes vary with their trace token counts. This uses their
    finite empirical second moment as the service-time distribution; it is a
    queueing approximation, and assumes independent requests and FCFS service.
    """
    if (arrival_rate_per_second < 0 or not math.isfinite(arrival_rate_per_second)
            or any(s < 0 or not math.isfinite(s) for s in deterministic_service_samples)):
        raise ValueError("invalid M/G/1 arrival rate or service sample")
    if not deterministic_service_samples or arrival_rate_per_second == 0:
        return 0.0
    mean = math.fsum(deterministic_service_samples) / len(deterministic_service_samples)
    second_moment = math.fsum(s * s for s in deterministic_service_samples) / len(deterministic_service_samples)
    utilization = arrival_rate_per_second * mean
    if utilization >= 1.0:
        return math.inf
    return arrival_rate_per_second * second_moment / (2.0 * (1.0 - utilization))


def _schedule_dag(
    order: Sequence[str],
    parents: Mapping[str, Sequence[str]],
    service_seconds: Mapping[str, float],
    gpu_nodes: set[str],
    background_wait_seconds: float = 0.0,
) -> dict[str, float]:
    """Event-schedule a DAG with parallel APIs and one FCFS GPU server."""
    unscheduled = set(order)
    finished: dict[str, float] = {}
    api_events: list[tuple[float, str]] = []
    gpu_queue: list[tuple[float, str, str]] = []
    gpu_event: tuple[float, str] | None = None
    now = 0.0
    while len(finished) < len(order):
        ready = sorted(node for node in unscheduled
                       if all(parent in finished for parent in parents[node]))
        for node in ready:
            release = max((finished[parent] for parent in parents[node]), default=0.0)
            if node in gpu_nodes:
                heapq.heappush(gpu_queue, (release, node, node))
            else:
                heapq.heappush(api_events, (release + service_seconds[node], node))
            unscheduled.remove(node)
        if gpu_event is None and gpu_queue:
            release, _, node = heapq.heappop(gpu_queue)
            start = max(now, release) + background_wait_seconds
            gpu_event = (start + service_seconds[node], node)
        event_times = ([api_events[0][0]] if api_events else [])
        if gpu_event is not None:
            event_times.append(gpu_event[0])
        if not event_times:
            raise ValueError("workflow cannot make progress")
        now = min(event_times)
        while api_events and api_events[0][0] <= now:
            finish_time, node = heapq.heappop(api_events)
            finished[node] = finish_time
        if gpu_event is not None and gpu_event[0] <= now:
            finish_time, node = gpu_event
            finished[node] = finish_time
            gpu_event = None
    return finished


@dataclass(frozen=True)
class ScenarioState:
    name: str
    probability: float
    gpu_available: bool
    throughput_multiplier: float

    def __post_init__(self) -> None:
        if (not self.name or not math.isfinite(self.probability)
                or not 0 <= self.probability <= 1
                or not math.isfinite(self.throughput_multiplier)
                or self.throughput_multiplier <= 0):
            raise ValueError("invalid state probability or throughput multiplier")


@dataclass(frozen=True)
class WorkloadDecisionInstance:
    workflow_id: str
    action_names: tuple[str, ...]
    state_names: tuple[str, ...]
    prior: tuple[float, ...]
    costs: tuple[tuple[float, ...], ...]  # action x state
    api_expenditures: tuple[tuple[float, ...], ...]  # action x state
    gpu_expenditures_proxy: tuple[tuple[float, ...], ...]  # action x state
    violations: tuple[tuple[float, ...], ...]  # action x state
    makespans_seconds: tuple[tuple[float, ...], ...]
    observation_likelihood: tuple[tuple[float, ...], ...]  # observation x state
    quality_equivalent: bool
    evidence_labels: Mapping[str, str]


def _topological_order(nodes: Sequence[Mapping[str, Any]],
                       edges: Sequence[Mapping[str, Any]]) -> list[str]:
    ids = [str(n["id"]) for n in nodes]
    if len(ids) != len(set(ids)):
        raise ValueError("workflow node ids must be unique")
    parents = {node_id: set() for node_id in ids}
    for edge in edges:
        src, dst = str(edge["source"]), str(edge["target"])
        if src not in parents or dst not in parents or src == dst:
            raise ValueError("edge endpoint is invalid")
        parents[dst].add(src)
    order: list[str] = []
    remaining = {node_id: set(p) for node_id, p in parents.items()}
    while remaining:
        ready = [node_id for node_id in ids if node_id in remaining and not remaining[node_id]]
        if not ready:
            raise ValueError("workflow dependencies contain a cycle")
        for node_id in ready:
            order.append(node_id)
            del remaining[node_id]
            for deps in remaining.values():
                deps.discard(node_id)
    return order


def generate_workflow_decision_instance(
    workflow: Mapping[str, Any],
    model: ModelSpec,
    api_endpoint: InferenceEndpoint,
    gpu_endpoint: InferenceEndpoint,
    states: Sequence[ScenarioState],
    observation_likelihood: Sequence[Sequence[float]],
    *,
    deadline_factor: float = 1.15,
    arrival_rate_per_second: float = 0.0,
    max_nodes: int = 5,
) -> WorkloadDecisionInstance:
    """Enumerate every per-node API/self-host route and evaluate each state.

    Local requests are per-node charged GPU-seconds using the declared hourly
    price as an *equivalent marginal rate*. This is a scenario proxy, not a
    provider billing claim. Unavailable GPU requests fail over to API and pay
    only the API charge. No GPU rent is charged for an unavailable endpoint.
    DAG timing always respects predecessor completion and serializes local
    inference tasks on one FCFS GPU server. API service is modeled as parallel
    unlimited capacity. The M/G/1 wait is an external-background approximation.
    """
    nodes = list(workflow["nodes"])
    edges = list(workflow["edges"])
    if not nodes or len(nodes) > max_nodes:
        raise ValueError(f"workflow must have 1..{max_nodes} nodes")
    order = _topological_order(nodes, edges)
    if api_endpoint.mode != "external_api" or gpu_endpoint.mode != "self_hosted":
        raise ValueError("endpoints must be external API and self-hosted")
    if gpu_endpoint.billing_mode != "gpu_second":
        raise ValueError("integration uses request-level GPU-second proxy billing")
    if not math.isfinite(deadline_factor) or deadline_factor <= 0:
        raise ValueError("deadline_factor must be positive")
    node_by_id = {str(n["id"]): n for n in nodes}
    parents = {node_id: [] for node_id in order}
    for edge in edges:
        parents[str(edge["target"])].append(str(edge["source"]))
    api_service = {node_id: float(node_by_id[node_id]["service_ms"]) / 1000.0
                   for node_id in order}
    api_finish: dict[str, float] = {}
    for node_id in order:
        api_finish[node_id] = api_service[node_id] + max(
            (api_finish[parent] for parent in parents[node_id]), default=0.0
        )
    # Deadline is based on the trace-service DAG critical path, not wall-clock
    # inter-step gaps from orchestration/network activity that this model omits.
    deadline = max(api_finish.values()) * deadline_factor

    if not states or any(s.probability < 0 for s in states):
        raise ValueError("states need nonnegative prior mass")
    if not math.isclose(math.fsum(s.probability for s in states), 1.0, abs_tol=1e-10):
        raise ValueError("state probabilities must sum to one")
    likelihood = [list(map(float, row)) for row in observation_likelihood]
    if (not likelihood or any(len(row) != len(states) for row in likelihood)
            or any(x < 0 or not math.isfinite(x) for row in likelihood for x in row)
            or any(not math.isclose(math.fsum(row[j] for row in likelihood), 1.0, abs_tol=1e-10)
                   for j in range(len(states)))):
        raise ValueError("observation likelihood columns must be probability vectors")

    gpu_static_compatible = model_eligible(model, gpu_endpoint)
    node_options = []
    for node in nodes:
        request = Request(int(node["input_tokens"]), int(node["output_tokens"]))
        eligible = gpu_static_compatible and model_eligible(model, gpu_endpoint, request=request)
        node_options.append((0, 1) if eligible else (0,))

    action_names: list[str] = []
    action_costs: list[list[float]] = []
    action_api_costs: list[list[float]] = []
    action_gpu_costs: list[list[float]] = []
    action_violations: list[list[float]] = []
    action_makespans: list[list[float]] = []
    # Bit 1 routes a node to the self-hosted endpoint when it is available.
    for bits in itertools.product(*node_options):
        route = dict(zip((str(n["id"]) for n in nodes), bits))
        action_name = "route:" + ",".join(f"{node_id}={'gpu' if route[node_id] else 'api'}"
                                            for node_id in order)
        action_names.append(action_name)
        by_state_cost: list[float] = []
        by_state_api_cost: list[float] = []
        by_state_gpu_cost: list[float] = []
        by_state_violation: list[float] = []
        by_state_makespan: list[float] = []
        for state in states:
            costs: list[float] = []
            api_spend = 0.0
            gpu_spend = 0.0
            service_by_node: dict[str, float] = {}
            gpu_service: dict[str, tuple[InferenceEndpoint, Request, float]] = {}
            if state.gpu_available:
                for node_id in order:
                    if not route[node_id]:
                        continue
                    node = node_by_id[node_id]
                    request = Request(int(node["input_tokens"]), int(node["output_tokens"]))
                    endpoint = InferenceEndpoint(
                        **{**gpu_endpoint.__dict__,
                           "prefill_tokens_per_second": gpu_endpoint.prefill_tokens_per_second * state.throughput_multiplier,
                           "decode_tokens_per_second": gpu_endpoint.decode_tokens_per_second * state.throughput_multiplier}
                    )
                    service = inference_latency_seconds(endpoint, request)
                    if math.isfinite(service):
                        gpu_service[node_id] = (endpoint, request, service)
            queue_wait = _m_g_1_mean_wait_seconds(
                arrival_rate_per_second, [service for _, _, service in gpu_service.values()]
            )
            queue_stable = math.isfinite(queue_wait)
            gpu_nodes: set[str] = set()
            for node_id in order:
                node = node_by_id[node_id]
                local = node_id in gpu_service and queue_stable
                if local:
                    endpoint, request, compute_service = gpu_service[node_id]
                    service = compute_service
                    cost = request_charge(endpoint, request,
                                          request_service_seconds=compute_service)
                    gpu_spend += cost
                    gpu_nodes.add(node_id)
                if not local:
                    service = float(node["service_ms"]) / 1000.0
                    cost = float(node["api_cost_usd"])
                    api_spend += cost
                service_by_node[node_id] = service
                costs.append(cost)
            finish = _schedule_dag(order, parents, service_by_node, gpu_nodes,
                                   queue_wait if gpu_nodes else 0.0)
            makespan = max(finish.values())
            by_state_cost.append(math.fsum(costs))
            by_state_api_cost.append(api_spend)
            by_state_gpu_cost.append(gpu_spend)
            by_state_violation.append(float(makespan > deadline))
            by_state_makespan.append(makespan)
        action_costs.append(by_state_cost)
        action_api_costs.append(by_state_api_cost)
        action_gpu_costs.append(by_state_gpu_cost)
        action_violations.append(by_state_violation)
        action_makespans.append(by_state_makespan)
    return WorkloadDecisionInstance(
        workflow_id=f"{workflow.get('domain', 'unknown')}/{workflow['run_id']}",
        action_names=tuple(action_names),
        state_names=tuple(s.name for s in states),
        prior=tuple(s.probability for s in states),
        costs=tuple(tuple(x) for x in action_costs),
        api_expenditures=tuple(tuple(x) for x in action_api_costs),
        gpu_expenditures_proxy=tuple(tuple(x) for x in action_gpu_costs),
        violations=tuple(tuple(x) for x in action_violations),
        makespans_seconds=tuple(tuple(x) for x in action_makespans),
        observation_likelihood=tuple(tuple(x) for x in likelihood),
        quality_equivalent=False,
        evidence_labels={
            "workflow_dag_tokens_api_costs_api_latency": "observed OAT trace fields",
            "self_host_rates_gpu_availability_deadline_factor": "declared synthetic scenario inputs",
            "gpu_cost": "hourly list price converted to equivalent GPU-second proxy",
            "gpu_capacity": "one serialized GPU server per workflow; no continuous batching or cross-workflow schedule",
            "unavailable_gpu_fallback": "instant API failover; outage detection delay is omitted",
            "model_quality_comparison": "not established; API and local model differ",
        },
    )
