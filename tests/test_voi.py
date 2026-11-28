import math

from rclarify.voi import OneStep, ask_threshold_rho


def test_memo_toy_example():
    m = OneStep(p_err=0.3, loss=20, ask_cost=2, rho=0.8)
    assert math.isclose(m.answer_cost(), 6.0)
    assert math.isclose(m.ask_value(), 3.2)
    assert m.nominal_action() == "ask"


def test_overestimated_helpfulness_flips_the_decision():
    m = OneStep(p_err=0.3, loss=20, ask_cost=2, rho=0.8)
    rho_star = ask_threshold_rho(0.3, 20, 2)  # = 1/3
    assert math.isclose(rho_star, 1 / 3)
    # If the true reliability is below rho*, asking is the wrong call: the robust policy answers.
    assert m.robust_action(rho_lo=0.2, rho_hi=0.8) == "answer"
    assert m.robust_action(rho_lo=0.5, rho_hi=0.8) == "ask"


def test_rho_plus_mislead_above_one_is_rejected():
    import pytest
    with pytest.raises(ValueError):
        OneStep(p_err=0.3, loss=20, ask_cost=2, rho=0.9, mislead=0.2)
    m = OneStep(p_err=0.3, loss=20, ask_cost=2, rho=0.5, mislead=0.2)
    with pytest.raises(ValueError):
        m.ask_value(rho=0.9)
