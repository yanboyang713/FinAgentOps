from scripts.audit_blackwell_action_pairs import _affine_binary_garbling
import pytest


def test_binary_garbling_detects_general_false_positive_and_false_negative_channel():
    # B has P(1)=0.2. A is formed with r0=.3,r1=.8, so P(A=1)=.4.
    general, r0, r1 = _affine_binary_garbling(
        (0.2, 0.6), (0.4, 0.6), false_positive_only=False
    )
    assert general
    assert r0 == pytest.approx(0.3)
    assert r1 == pytest.approx(0.8)


def test_one_sided_garbling_allows_only_added_false_positives():
    ok, r0, r1 = _affine_binary_garbling(
        (0.1, 0.5), (0.28, 0.6), false_positive_only=True
    )
    assert ok
    assert r0 == pytest.approx(0.2)
    assert r1 == pytest.approx(1.0)

    not_ok, _, _ = _affine_binary_garbling(
        (0.1, 0.5), (0.4, 0.6), false_positive_only=True
    )
    assert not not_ok


def test_constant_channel_can_be_preserved_by_identity_mapping():
    ok, r0, r1 = _affine_binary_garbling(
        (0.3, 0.3, 0.3), (0.3, 0.3, 0.3),
        false_positive_only=True,
    )
    assert ok
    assert r0 == pytest.approx(0.0)
    assert r1 == pytest.approx(1.0)


def test_nonconstant_channels_must_be_exactly_affine_up_to_tolerance():
    ok, _, _ = _affine_binary_garbling(
        (0.1, 0.5, 0.9), (0.2, 0.6, 0.8),
        false_positive_only=False,
    )
    assert not ok
