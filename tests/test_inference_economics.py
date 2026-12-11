"""Regression tests for first-stage inference cost and compute-information math."""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from finagentops.simulation.inference_economics import (  # noqa: E402
    InferenceEndpoint, ModelSpec, Request, exact_information_values,
    inference_latency_seconds, m_d_1_queue_wait_seconds, model_eligible,
    same_declared_model_configuration, recurring_information_value, request_charge,
    reserved_endpoint_charge,
)
from finagentops.evaluation.analyze_inference_reference import (  # noqa: E402
    split_development_workflows,
)


MODEL = ModelSpec("llama-3.1-8b-instruct", "revision-a", "llama-3.1-8b", "fp8", 8, 16, 8192)
REQ = Request(input_tokens=512, output_tokens=128)


def test_gpu_compatibility_and_precision_quality_scope():
    enough = InferenceEndpoint("l4", "self_hosted", MODEL.model_id, "fp8",
                               model_revision=MODEL.model_revision, gpu_memory_gb=24)
    too_small = InferenceEndpoint("fractional", "self_hosted", MODEL.model_id, "fp8",
                                  model_revision=MODEL.model_revision, gpu_memory_gb=8)
    other_precision = InferenceEndpoint("bf16", "self_hosted", MODEL.model_id, "bf16",
                                        model_revision=MODEL.model_revision, gpu_memory_gb=40)
    unknown_api = InferenceEndpoint("api", "external_api", "trace_mixture", "unknown")
    assert model_eligible(MODEL, enough)
    assert not model_eligible(MODEL, enough, request=Request(8000, 1000))
    assert not model_eligible(MODEL, too_small)
    assert not model_eligible(MODEL, other_precision)
    assert not model_eligible(MODEL, unknown_api)
    assert same_declared_model_configuration(enough, InferenceEndpoint(
        "l4b", "self_hosted", MODEL.model_id, "fp8",
        model_revision=MODEL.model_revision, gpu_memory_gb=24))
    assert not same_declared_model_configuration(enough, InferenceEndpoint(
        "l4c", "self_hosted", MODEL.model_id, "fp8",
        model_revision="revision-b", gpu_memory_gb=24))
    assert not same_declared_model_configuration(unknown_api, enough)
    with pytest.raises(ValueError):
        InferenceEndpoint("invalid", "self_hosted", MODEL.model_id, "fp8",
                          availability=1.1)


def test_api_and_self_host_billing_are_mutually_exclusive():
    api = InferenceEndpoint("api", "external_api", "trace_model", "unknown",
                            api_input_usd_per_million=1.0,
                            api_output_usd_per_million=2.0, billing_mode="tokens")
    gpu = InferenceEndpoint("gpu", "self_hosted", MODEL.model_id, "fp8",
                             model_revision=MODEL.model_revision,
                             hourly_instance_usd=.7, billing_mode="instance_hour")
    assert request_charge(api, REQ) == pytest.approx((512 + 2 * 128) / 1_000_000)
    assert reserved_endpoint_charge(gpu, reserved_hours=2.0) == pytest.approx(1.4)
    with pytest.raises(ValueError):
        request_charge(gpu, REQ)
    metered = InferenceEndpoint("metered", "self_hosted", MODEL.model_id, "fp8",
                                model_revision=MODEL.model_revision,
                                hourly_instance_usd=.7, billing_mode="gpu_second")
    assert request_charge(metered, REQ, request_service_seconds=18) == pytest.approx(.0035)


def test_latency_decomposition_and_m_d_1_queue():
    endpoint = InferenceEndpoint("gpu", "self_hosted", MODEL.model_id, "fp8",
                                 model_revision=MODEL.model_revision,
                                 prefill_tokens_per_second=512,
                                 decode_tokens_per_second=64,
                                 ttft_overhead_seconds=.1,
                                 queue_delay_seconds=.2,
                                 cold_start_seconds=3,
                                 model_load_seconds=4)
    warm = inference_latency_seconds(endpoint, REQ)
    cold = inference_latency_seconds(endpoint, REQ, cold=True)
    assert cold - warm == pytest.approx(7)
    assert warm == pytest.approx(.2 + .1 + 1 + 127 / 64)
    assert m_d_1_queue_wait_seconds(0, 1) == 0
    assert m_d_1_queue_wait_seconds(.25, 2) == pytest.approx(1.0)
    assert math.isinf(m_d_1_queue_wait_seconds(.5, 2))
    with pytest.raises(ValueError):
        m_d_1_queue_wait_seconds(float("nan"), 1)
    with pytest.raises(ValueError):
        inference_latency_seconds(endpoint, REQ, queue_delay_seconds=float("inf"))
    with pytest.raises(ValueError):
        InferenceEndpoint("invalid-rate", "self_hosted", MODEL.model_id, "fp8",
                          prefill_tokens_per_second=float("nan"))


def test_noisy_observation_is_bounded_by_perfect_information():
    prior = {"fast": .6, "slow": .4}
    costs = {
        "api": {"fast": 8.0, "slow": 8.0},
        "gpu": {"fast": 3.0, "slow": 11.0},
    }
    noisy = {"fast_signal": {"fast": .8, "slow": .2},
             "slow_signal": {"fast": .2, "slow": .8}}
    vals = exact_information_values(prior, costs, noisy)
    perfect = exact_information_values(prior, costs)
    assert vals.evpi == pytest.approx(1.2)
    assert 0 <= vals.gross_voi <= vals.evpi
    assert vals.gross_voi == pytest.approx(.36)
    assert perfect.gross_voi == pytest.approx(perfect.evpi)
    assert vals.posterior_by_observation["fast_signal"]["fast"] == pytest.approx(6 / 7)


def test_garbling_a_signal_cannot_increase_gross_voi():
    prior = {"fast": .6, "slow": .4}
    costs = {"api": {"fast": 8.0, "slow": 8.0},
             "gpu": {"fast": 3.0, "slow": 11.0}}
    informative = {"x0": {"fast": .8, "slow": .2},
                   "x1": {"fast": .2, "slow": .8}}
    # Independently flip the informative binary signal with probability .25.
    garbled = {"y0": {"fast": .75 * .8 + .25 * .2,
                      "slow": .75 * .2 + .25 * .8},
               "y1": {"fast": .25 * .8 + .75 * .2,
                      "slow": .25 * .2 + .75 * .8}}
    refined_value = exact_information_values(prior, costs, informative).gross_voi
    garbled_value = exact_information_values(prior, costs, garbled).gross_voi
    assert garbled_value <= refined_value


def test_joint_information_can_be_complementary_and_defeat_greedy_screening():
    """Two bits jointly reveal the optimal action although each has lower VOI."""
    states = ("00", "01", "10", "11")
    prior = {state: 0.25 for state in states}
    costs = {
        f"guess_{guess}": {state: float(guess != state) for state in states}
        for guess in states
    }
    sensor_a = {
        bit: {state: float(state[0] == bit) for state in states}
        for bit in "01"
    }
    sensor_b = {
        bit: {state: float(state[1] == bit) for state in states}
        for bit in "01"
    }
    joint = {
        f"{a}{b}": {state: float(state == f"{a}{b}") for state in states}
        for a in "01" for b in "01"
    }
    value_a = exact_information_values(prior, costs, sensor_a).gross_voi
    value_b = exact_information_values(prior, costs, sensor_b).gross_voi
    value_joint = exact_information_values(prior, costs, joint).gross_voi

    assert value_a == pytest.approx(0.25)
    assert value_b == pytest.approx(0.25)
    assert value_joint == pytest.approx(0.75)
    # The marginal value of B rises from 0.25 to 0.50 after observing A;
    # hence set-valued gross VOI is not submodular here. A fee of 0.30
    # makes either source alone unattractive but the two-source package
    # yields 0.75 - 2*0.30 = 0.15 net units.
    assert value_joint - value_a > value_b
    assert value_a < 0.30 and value_b < 0.30
    assert value_joint - 0.60 == pytest.approx(0.15)


def test_information_about_state_independent_cost_has_zero_value():
    vals = exact_information_values(
        {"fast": .2, "slow": .8},
        {"api": {"fast": 5, "slow": 5}, "gpu": {"fast": 3, "slow": 3}},
        {"signal_a": {"fast": .9, "slow": .1},
         "signal_b": {"fast": .1, "slow": .9}},
    )
    assert vals.evpi == pytest.approx(0)
    assert vals.gross_voi == pytest.approx(0)


def test_heldout_split_uses_domain_and_run_id_pair():
    data = [{"domain": "alpha", "run_id": "run-0001"},
            {"domain": "beta", "run_id": "run-0001"},
            {"domain": "alpha", "run_id": "run-0002"}]
    heldout = [{"domain": "alpha", "run_id": "run-0001"}]
    assert split_development_workflows(data, heldout) == data[1:]


def test_recurring_information_cost_expires_and_reinspection_is_charged():
    value = recurring_information_value(.02, executions=100, validity_executions=25,
                                        inspection_fee=.1, switching_cost=.05,
                                        expected_switches=2)
    assert value["inspection_blocks"] == 4
    assert value["gross_value_usd"] == pytest.approx(2.0)
    assert value["inspection_cost_usd"] == pytest.approx(.4)
    assert value["switching_cost_usd"] == pytest.approx(.1)
    assert value["net_value_usd"] == pytest.approx(1.5)
