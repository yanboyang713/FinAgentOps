"""Transparent inference economics and exact finite-observation utilities.

This module is a first-stage model, not a calibrated serving simulator. It
keeps inference billing and resource compatibility explicit and provides exact
Bayesian VOI calculations for small discrete infrastructure-state models.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class ModelSpec:
    model_id: str
    model_revision: str
    quality_class: str
    precision: str
    minimum_vram_gb: float
    recommended_vram_gb: float
    max_context_tokens: int

    def __post_init__(self) -> None:
        requirements = (self.minimum_vram_gb, self.recommended_vram_gb)
        if (any(not math.isfinite(value) for value in requirements)
                or self.minimum_vram_gb <= 0
                or self.recommended_vram_gb < self.minimum_vram_gb
                or self.max_context_tokens < 1):
            raise ValueError("invalid model memory/context requirements")


@dataclass(frozen=True)
class Request:
    input_tokens: int
    output_tokens: int

    def __post_init__(self) -> None:
        if self.input_tokens < 0 or self.output_tokens < 1:
            raise ValueError("input_tokens must be nonnegative and output_tokens positive")


@dataclass(frozen=True)
class InferenceEndpoint:
    endpoint_id: str
    mode: str  # external_api or self_hosted
    model_id: str
    precision: str
    model_revision: str = "unknown"
    gpu_memory_gb: float = 0.0
    hourly_instance_usd: float = 0.0
    api_input_usd_per_million: float = 0.0
    api_output_usd_per_million: float = 0.0
    prefill_tokens_per_second: float = 1.0
    decode_tokens_per_second: float = 1.0
    ttft_overhead_seconds: float = 0.0
    queue_delay_seconds: float = 0.0
    cold_start_seconds: float = 0.0
    model_load_seconds: float = 0.0
    gpu_utilization: float = 1.0
    availability: float = 1.0
    spot_interruption_probability: float = 0.0
    billing_mode: str = "instance_hour"

    def __post_init__(self) -> None:
        probabilities = (self.gpu_utilization, self.availability,
                         self.spot_interruption_probability)
        if any(not 0.0 <= value <= 1.0 for value in probabilities):
            raise ValueError("utilization and endpoint probabilities must be in [0, 1]")
        nonnegative = (self.gpu_memory_gb, self.hourly_instance_usd,
                       self.api_input_usd_per_million, self.api_output_usd_per_million,
                       self.ttft_overhead_seconds, self.queue_delay_seconds,
                       self.cold_start_seconds, self.model_load_seconds)
        throughputs = (self.prefill_tokens_per_second, self.decode_tokens_per_second)
        if (any(value < 0 or not math.isfinite(value) for value in nonnegative)
                or any(value <= 0 or not math.isfinite(value) for value in throughputs)):
            raise ValueError("endpoint prices, memory, and times must be finite and nonnegative")


def model_eligible(model: ModelSpec, endpoint: InferenceEndpoint, *,
                   require_recommended_memory: bool = True,
                   request: Request | None = None) -> bool:
    """Return hardware/format eligibility; quality class is not inferred."""
    if (endpoint.mode != "self_hosted" or endpoint.model_id != model.model_id
            or endpoint.model_revision != model.model_revision):
        return False
    if endpoint.precision != model.precision:
        return False
    if request is not None and request.input_tokens + request.output_tokens > model.max_context_tokens:
        return False
    needed = model.recommended_vram_gb if require_recommended_memory else model.minimum_vram_gb
    return endpoint.gpu_memory_gb >= needed


def same_declared_model_configuration(left: InferenceEndpoint,
                                      right: InferenceEndpoint) -> bool:
    """Check declared model identity/revision/precision, not output quality.

    External APIs in the trace have unknown model/version/precision and should
    therefore fail this check. Matching declarations are necessary for a
    controlled comparison but do not prove output-quality equivalence.
    """
    return (left.model_id == right.model_id and left.model_revision == right.model_revision
            and left.precision == right.precision
            and left.model_id not in {"unknown", "trace_mixture"}
            and left.model_revision not in {"unknown", "not_pinned"})


def inference_latency_seconds(endpoint: InferenceEndpoint, request: Request, *,
                              cold: bool = False, queue_delay_seconds: float | None = None) -> float:
    """Decompose latency into queue, cold load, prefill/TTFT, and decode.

    `prefill_tokens_per_second` and `decode_tokens_per_second` are serving
    measurements or scenario inputs; throughput is not interchangeable with
    per-request latency under continuous batching.
    """
    if endpoint.prefill_tokens_per_second <= 0 or endpoint.decode_tokens_per_second <= 0:
        return math.inf
    queue = endpoint.queue_delay_seconds if queue_delay_seconds is None else queue_delay_seconds
    if queue < 0 or not math.isfinite(queue):
        raise ValueError("queue delay must be finite and nonnegative")
    cold_cost = endpoint.cold_start_seconds + endpoint.model_load_seconds if cold else 0.0
    ttft = endpoint.ttft_overhead_seconds + request.input_tokens / endpoint.prefill_tokens_per_second
    decode = max(0, request.output_tokens - 1) / endpoint.decode_tokens_per_second
    return queue + cold_cost + ttft + decode


def m_d_1_queue_wait_seconds(arrival_rate_per_second: float,
                             deterministic_service_seconds: float) -> float:
    """M/D/1 mean queue wait under Poisson arrivals and a single server.

    This is an analytic baseline, not a model of continuous batching. The
    queue is unstable when utilization reaches one.
    """
    arrival = arrival_rate_per_second
    service = deterministic_service_seconds
    if (arrival < 0 or service < 0
            or not math.isfinite(arrival) or not math.isfinite(service)):
        raise ValueError("arrival rate and service time must be finite and nonnegative")
    rho = arrival * service
    if rho >= 1.0:
        return math.inf
    return arrival * service * service / (2.0 * (1.0 - rho))


def request_charge(endpoint: InferenceEndpoint, request: Request, *,
                    request_service_seconds: float | None = None) -> float:
    """Return request-level API-token or GPU-second charge.

    Reserved instance-hours are deliberately excluded and must be charged once
    per endpoint validity/horizon using :func:`reserved_endpoint_charge`.
    A hybrid workflow routes each request to one endpoint and calls this for
    its request-level charge; an explicitly modeled fallback is a separate API
    request, while reserved GPU rent remains a separate endpoint cost.
    """
    if endpoint.mode == "external_api":
        if endpoint.billing_mode != "tokens":
            raise ValueError("external API endpoints must use token billing")
        return (request.input_tokens * endpoint.api_input_usd_per_million
                + request.output_tokens * endpoint.api_output_usd_per_million) / 1_000_000
    if endpoint.mode != "self_hosted":
        raise ValueError(f"unsupported endpoint mode: {endpoint.mode}")
    if endpoint.hourly_instance_usd < 0:
        raise ValueError("instance price cannot be negative")
    if endpoint.billing_mode == "instance_hour":
        raise ValueError("reserved instance rent is charged once with reserved_endpoint_charge")
    if endpoint.billing_mode == "gpu_second":
        if (request_service_seconds is None or request_service_seconds < 0
                or not math.isfinite(request_service_seconds)):
            raise ValueError("request_service_seconds is required for GPU-second billing")
        return endpoint.hourly_instance_usd * request_service_seconds / 3600
    raise ValueError(f"unsupported self-hosted billing mode: {endpoint.billing_mode}")


def reserved_endpoint_charge(endpoint: InferenceEndpoint, reserved_hours: float) -> float:
    """Charge reserved instance rent once for a provisioned endpoint horizon."""
    if endpoint.mode != "self_hosted" or endpoint.billing_mode != "instance_hour":
        raise ValueError("reserved endpoint billing requires a self-hosted instance-hour profile")
    if reserved_hours < 0 or not math.isfinite(reserved_hours):
        raise ValueError("reserved_hours must be finite and nonnegative")
    return endpoint.hourly_instance_usd * reserved_hours


@dataclass(frozen=True)
class InformationValues:
    prior_optimal_cost: float
    perfect_information_cost: float
    evpi: float
    noisy_observation_cost: float
    gross_voi: float
    posterior_by_observation: Mapping[str, Mapping[str, float]]


def exact_information_values(
    prior: Mapping[str, float],
    action_costs: Mapping[str, Mapping[str, float]],
    observation_likelihood: Mapping[str, Mapping[str, float]] | None = None,
) -> InformationValues:
    """Compute exact expected-cost EVPI and noisy-signal gross VOI.

    `observation_likelihood[y][state] = P(y | state)`. The action is selected
    after observing y by minimizing posterior expected total cost. Inspection
    fees are excluded from gross VOI and compared separately by callers.
    """
    states = tuple(prior)
    if not states or any(p < 0 or not math.isfinite(p) for p in prior.values()):
        raise ValueError("prior needs finite nonnegative state probabilities")
    total_prior = math.fsum(prior.values())
    if total_prior <= 0 or not math.isclose(total_prior, 1.0, abs_tol=1e-10):
        raise ValueError("prior probabilities must sum to one")
    if not action_costs:
        raise ValueError("at least one action is required")
    if any(set(costs) != set(states) for costs in action_costs.values()):
        raise ValueError("each action must have a cost for every state")
    if any(not math.isfinite(value) for costs in action_costs.values() for value in costs.values()):
        raise ValueError("action costs must be finite")
    prior_action_cost = {
        action: math.fsum(prior[state] * costs[state] for state in states)
        for action, costs in action_costs.items()
    }
    prior_optimal = min(prior_action_cost.values())
    pi_cost = math.fsum(prior[state] * min(costs[state] for costs in action_costs.values())
                        for state in states)

    if observation_likelihood is None:
        likelihood = {observation: {state: float(observation == state)
                                    for state in states}
                      for observation in states}
    else:
        likelihood = observation_likelihood
        if not likelihood:
            raise ValueError("observation likelihood cannot be empty")
        for observation, by_state in likelihood.items():
            if set(by_state) != set(states) or any(p < 0 or not math.isfinite(p)
                                                    for p in by_state.values()):
                raise ValueError(f"invalid likelihood row for observation {observation}")
        for state in states:
            if not math.isclose(math.fsum(likelihood[y][state] for y in likelihood),
                                1.0, abs_tol=1e-10):
                raise ValueError(f"likelihoods for state {state} must sum to one")

    posterior_by_obs: dict[str, dict[str, float]] = {}
    noisy_cost = 0.0
    for observation, by_state in likelihood.items():
        p_obs = math.fsum(prior[state] * by_state[state] for state in states)
        if p_obs <= 0:
            continue
        posterior = {state: prior[state] * by_state[state] / p_obs for state in states}
        posterior_by_obs[observation] = posterior
        best_posterior_cost = min(
            math.fsum(posterior[state] * costs[state] for state in states)
            for costs in action_costs.values())
        noisy_cost += p_obs * best_posterior_cost
    evpi = prior_optimal - pi_cost
    gross_voi = prior_optimal - noisy_cost
    scale = max(abs(prior_optimal), abs(pi_cost), abs(noisy_cost), 1e-12)
    tolerance = 1e-10 * scale
    if evpi < -tolerance or gross_voi < -tolerance or gross_voi > evpi + tolerance:
        raise ArithmeticError("information value violates EVPI/Blackwell bounds")
    return InformationValues(prior_optimal, pi_cost, max(0.0, evpi),
                             noisy_cost, max(0.0, gross_voi), posterior_by_obs)


def recurring_information_value(per_execution_gross_voi: float, executions: int,
                                validity_executions: int, inspection_fee: float,
                                switching_cost: float = 0.0,
                                expected_switches: float = 0.0) -> dict[str, float | int]:
    """Exact amortization for a state persistent within validity blocks.

    Assumes independent, identically distributed states across blocks and one
    inspection at each block start. It is a benchmark, not an optimal policy
    when states evolve inside a block or inspection itself changes the state.
    """
    if executions < 1 or validity_executions < 1:
        raise ValueError("execution counts and validity must be positive")
    blocks = math.ceil(executions / validity_executions)
    if (per_execution_gross_voi < 0 or inspection_fee < 0 or switching_cost < 0
            or expected_switches < 0 or expected_switches > max(0, blocks - 1)
            or any(not math.isfinite(value) for value in
                   (per_execution_gross_voi, inspection_fee, switching_cost, expected_switches))):
        raise ValueError("costs and values must be nonnegative; switches cannot exceed block transitions")
    gross = executions * per_execution_gross_voi
    inspection = blocks * inspection_fee
    switching = expected_switches * switching_cost
    return {
        "executions": executions,
        "validity_executions": validity_executions,
        "inspection_blocks": blocks,
        "gross_value_usd": gross,
        "inspection_cost_usd": inspection,
        "switching_cost_usd": switching,
        "net_value_usd": gross - inspection - switching,
    }
