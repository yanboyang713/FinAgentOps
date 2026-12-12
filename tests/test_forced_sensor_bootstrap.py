"""Tests for reproducible, stratified bootstrap analysis of saved results."""

from scripts.analyze_forced_sensor_bootstrap import analyze_cohort


def _rows():
    rows = []
    for pattern_index, pattern in enumerate(("parallel", "sequential", "supervisor")):
        for run in range(4):
            value = float(pattern_index * 10 + run)
            rows.append({
                "workflow_id": f"{pattern}/{run}",
                "pattern": pattern,
                "sensors": {
                    "synthetic_compute_signal": {
                        "risk_neutral": {"net_voi_after_fee": value},
                        "deterministic_shared_chance": {"net_voi_after_fee": value + 1},
                        "randomized_shared_chance": {"net_voi_after_fee": value + 2},
                    },
                    "synthetic_gpu_availability_probe": {
                        "risk_neutral": {"net_voi_after_fee": -1.0},
                        "deterministic_shared_chance": {"net_voi_after_fee": -1.0},
                        "randomized_shared_chance": {"net_voi_after_fee": -1.0},
                    },
                },
            })
    return rows


def test_stratified_bootstrap_is_deterministic_and_balanced():
    first = analyze_cohort(_rows(), 200, 42, 0.95)
    second = analyze_cohort(_rows(), 200, 42, 0.95)
    assert first == second
    assert first["strata"] == {"parallel": 4, "sequential": 4, "supervisor": 4}
    result = first["results"]["synthetic_compute_signal"]["randomized_shared_chance"]
    assert result["n"] == 12
    assert result["mean"] == 13.5
    assert result["positive_count"] == 12


def test_stratified_bootstrap_rejects_unbalanced_pattern_sample():
    rows = _rows()[:-1]
    try:
        analyze_cohort(rows, 10, 7, 0.95)
    except ValueError as error:
        assert "four workflows" in str(error)
    else:
        raise AssertionError("expected the fixed 4-by-3 cohort design to be enforced")
