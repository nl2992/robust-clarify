import pytest
from rclarify.reliability import G_MAX, penalty, s_hat

V = ["red", "blue"]


def test_confidently_wrong_but_valid_gives_zero_penalty():
    rows = [["blue"] * 5, ["blue"] * 5]          # wrong for the user, but valid and unanimous
    assert s_hat(rows, V) == 0.0
    assert penalty(s_hat(rows, V), 2.0, 0.0) == 0.0


def test_disagreement_and_contradiction_raise_signal():
    assert s_hat([["red", "blue", "red", "blue", "red"]], V) > 0
    assert s_hat([["green"] * 5], V) == pytest.approx(0.5)


def test_penalty_zero_below_tau_and_clipped():
    assert penalty(0.1, 1.0, 0.1) == 0.0
    assert penalty(1.0, 2.0, 0.0) == G_MAX


def test_bad_inputs():
    with pytest.raises(ValueError):
        s_hat([], V)
    with pytest.raises(ValueError):
        penalty(0.2, -1, 0.0)
