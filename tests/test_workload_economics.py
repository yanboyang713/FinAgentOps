"""Exact regression tests for trace-ledger workload decision matrices."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from finagentops.simulation.inference_economics import (
    InferenceEndpoint, ModelSpec, exact_information_values,
)
from finagentops.simulation.finite_horizon_information import Sensor, solve_finite_horizon
from finagentops.simulation.workload_economics import (
    ScenarioState, generate_workflow_decision_instance,
)


MODEL = ModelSpec("m", "r", "quality-unknown", "fp8", 8, 16, 8192)
API = InferenceEndpoint("api", "external_api", "trace-mixture", "unknown",
                        billing_mode="tokens")
GPU = InferenceEndpoint("gpu", "self_hosted", "m", "fp8", model_revision="r",
                        gpu_memory_gb=24, hourly_instance_usd=.72,
                        prefill_tokens_per_second=1000,
                        decode_tokens_per_second=100,
                        ttft_overhead_seconds=0,
                        billing_mode="gpu_second")
STATES = [ScenarioState("up", .8, True, 1),
          ScenarioState("down", .2, False, 1)]
SIGNAL = [[.9, .1], [.1, .9]]


def node(name, start, finish, cost=.01, service_ms=100):
    return {"id": name, "start_ms": start, "finish_ms": finish,
            "service_ms": service_ms, "input_tokens": 10,
            "output_tokens": 10, "api_cost_usd": cost}


def workflow(nodes, edges):
    return {"run_id": "test", "nodes": nodes, "edges": edges}


def test_sequential_co_located_gpu_routes_preserve_dag_precedence():
    wf = workflow([node("a", 0, 100), node("b", 100, 200)],
                  [{"source": "a", "target": "b"}])
    result = generate_workflow_decision_instance(wf, MODEL, API, GPU, STATES, SIGNAL,
                                                 deadline_factor=1.0)
    gpu_action = next(i for i, name in enumerate(result.action_names)
                      if name == "route:a=gpu,b=gpu")
    assert result.makespans_seconds[gpu_action][0] == pytest.approx(.2)
    assert result.makespans_seconds[gpu_action][0] > .1  # co-location keeps precedence
    assert result.costs[gpu_action][0] == pytest.approx(2 * .72 * .1 / 3600)
    assert (result.api_expenditures[gpu_action][0]
            + result.gpu_expenditures_proxy[gpu_action][0]) == pytest.approx(result.costs[gpu_action][0])
    assert result.violations[gpu_action][0] == 0


def test_mixed_api_to_gpu_dependency_preserves_predecessor_completion():
    wf = workflow([node("api-parent", 0, 100), node("gpu-child", 100, 200)],
                  [{"source": "api-parent", "target": "gpu-child"}])
    result = generate_workflow_decision_instance(wf, MODEL, API, GPU, STATES, SIGNAL,
                                                 deadline_factor=10.0)
    mixed_action = next(i for i, name in enumerate(result.action_names)
                        if name == "route:api-parent=api,gpu-child=gpu")
    assert result.makespans_seconds[mixed_action][0] == pytest.approx(.2)
    assert result.api_expenditures[mixed_action][0] == pytest.approx(.01)
    assert result.gpu_expenditures_proxy[mixed_action][0] == pytest.approx(.72 * .1 / 3600)


def test_parallel_nodes_overlap_and_api_ledger_is_not_double_charged():
    wf = workflow([node("a", 0, 100, .03), node("b", 0, 100, .04)], [])
    result = generate_workflow_decision_instance(wf, MODEL, API, GPU, STATES, SIGNAL,
                                                 deadline_factor=1.0)
    api_action = next(i for i, name in enumerate(result.action_names)
                      if name == "route:a=api,b=api")
    assert result.makespans_seconds[api_action][0] == pytest.approx(.1)
    assert result.costs[api_action] == pytest.approx((.07, .07))


def test_parallel_gpu_requests_serialize_on_one_server_and_can_miss_deadline():
    wf = workflow([node("a", 0, 100), node("b", 0, 100)], [])
    result = generate_workflow_decision_instance(wf, MODEL, API, GPU, STATES, SIGNAL,
                                                 deadline_factor=1.0)
    gpu_action = next(i for i, name in enumerate(result.action_names)
                      if name == "route:a=gpu,b=gpu")
    assert result.makespans_seconds[gpu_action][0] == pytest.approx(.2)
    assert result.violations[gpu_action][0] == 1.0


def test_fork_join_gpu_route_respects_dependencies_and_single_gpu_capacity():
    wf = workflow([node("root", 0, 100), node("left", 100, 200),
                   node("right", 100, 200), node("join", 200, 300)],
                  [{"source": "root", "target": "left"},
                   {"source": "root", "target": "right"},
                   {"source": "left", "target": "join"},
                   {"source": "right", "target": "join"}])
    result = generate_workflow_decision_instance(wf, MODEL, API, GPU, STATES, SIGNAL,
                                                 deadline_factor=1.0)
    gpu_action = next(i for i, name in enumerate(result.action_names)
                      if all("=gpu" in part for part in name.removeprefix("route:").split(",")))
    assert result.makespans_seconds[gpu_action][0] == pytest.approx(.4)
    assert result.violations[gpu_action][0] == 1.0


def test_unavailable_self_hosted_route_falls_back_to_api_once():
    wf = workflow([node("a", 0, 100, .03)], [])
    result = generate_workflow_decision_instance(wf, MODEL, API, GPU, STATES, SIGNAL)
    local_action = next(i for i, name in enumerate(result.action_names)
                        if name == "route:a=gpu")
    api_action = next(i for i, name in enumerate(result.action_names)
                      if name == "route:a=api")
    assert result.costs[local_action][1] == pytest.approx(.03)
    assert result.costs[local_action][1] == result.costs[api_action][1]
    assert result.makespans_seconds[local_action][1] == pytest.approx(.1)


def test_stable_m_g_1_background_queue_adds_wait_but_not_gpu_seconds():
    wf = workflow([node("a", 0, 100), node("b", 0, 100)], [])
    result = generate_workflow_decision_instance(
        wf, MODEL, API, GPU, STATES, SIGNAL, arrival_rate_per_second=.5,
        deadline_factor=10,
    )
    gpu_action = next(i for i, name in enumerate(result.action_names)
                      if name == "route:a=gpu,b=gpu")
    service = .1
    wait = .5 * service**2 / (2 * (1 - .5 * service))
    assert result.makespans_seconds[gpu_action][0] == pytest.approx(2 * (service + wait))
    assert result.gpu_expenditures_proxy[gpu_action][0] == pytest.approx(2 * .72 * service / 3600)


def test_unstable_m_g_1_endpoint_uses_explicit_api_fallback():
    wf = workflow([node("a", 0, 100, .03)], [])
    result = generate_workflow_decision_instance(
        wf, MODEL, API, GPU, STATES, SIGNAL, arrival_rate_per_second=20.0,
    )
    local_action = next(i for i, name in enumerate(result.action_names)
                        if name == "route:a=gpu")
    assert result.costs[local_action][0] == pytest.approx(.03)
    assert result.makespans_seconds[local_action][0] == pytest.approx(.1)


def test_request_ineligible_for_gpu_is_pruned_from_route_actions():
    wf = workflow([node("too-long", 0, 100)], [])
    wf["nodes"][0]["input_tokens"] = 8190
    wf["nodes"][0]["output_tokens"] = 10
    result = generate_workflow_decision_instance(wf, MODEL, API, GPU, STATES, SIGNAL)
    assert result.action_names == ("route:too-long=api",)


def test_dag_cycle_is_rejected_and_observation_columns_are_normalized():
    wf = workflow([node("a", 0, 100), node("b", 100, 200)],
                  [{"source": "a", "target": "b"}, {"source": "b", "target": "a"}])
    with pytest.raises(ValueError, match="cycle"):
        generate_workflow_decision_instance(wf, MODEL, API, GPU, STATES, SIGNAL)
    good = workflow([node("a", 0, 100)], [])
    with pytest.raises(ValueError, match="probability vectors"):
        generate_workflow_decision_instance(good, MODEL, API, GPU, STATES,
                                            [[.9, .1], [.2, .2]])


def test_generated_cost_matrix_matches_exact_information_and_horizon_one_dp():
    wf = workflow([node("a", 0, 100, .01)], [])
    expensive_gpu = InferenceEndpoint(
        "gpu-expensive", "self_hosted", "m", "fp8", model_revision="r",
        gpu_memory_gb=24, hourly_instance_usd=100,
        prefill_tokens_per_second=1000, decode_tokens_per_second=100,
        ttft_overhead_seconds=0, billing_mode="gpu_second",
    )
    states = [ScenarioState("nominal", .5, True, 1.0),
              ScenarioState("congested", .5, True, .01)]
    likelihood = [[.99, .01], [.01, .99]]
    instance = generate_workflow_decision_instance(wf, MODEL, API, expensive_gpu,
                                                   states, likelihood,
                                                   deadline_factor=1.0)
    action_costs = {a: dict(zip(instance.state_names, c))
                    for a, c in zip(instance.action_names, instance.costs)}
    exact = exact_information_values(dict(zip(instance.state_names, instance.prior)),
                                     action_costs,
                                     {f"y{i}": dict(zip(instance.state_names, row))
                                      for i, row in enumerate(likelihood)})
    dynamic = solve_finite_horizon(
        instance.prior, [[1.0, 0.0], [0.0, 1.0]], instance.costs,
        [Sensor("compute", 0.0, tuple(map(tuple, likelihood)))], horizon=1,
    )
    assert exact.gross_voi > 0
    assert dynamic.inspect == "compute"
    assert dynamic.value == pytest.approx(exact.noisy_observation_cost)

