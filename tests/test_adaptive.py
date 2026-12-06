import numpy as np

from rclarify.adaptive import BayesAdaptivePlanner, calibrate_channel
from rclarify.channels import helpful
from rclarify.dp import Planner, evaluate
from rclarify.sandbox import binary_problem, skewed_prior

P = binary_problem(high_stakes=(3,), abstain_cost=15, cond_k=(2,))
B = skewed_prior(8, 0.5)


def test_bayes_adaptive_with_point_mass_prior_matches_fixed_planner():
    ba = BayesAdaptivePlanner(P, 7000.0, 3000.0)        # Beta concentrated at rho = 0.7
    fixed = Planner(P, helpful(0.7))
    assert np.isclose(ba.evaluate(B, 0.7).summary(B)["cost"], fixed.value(B), atol=1e-2)


def test_bayes_adaptive_value_equals_its_bayes_risk():
    ba = BayesAdaptivePlanner(P, 2.0, 2.0)
    # Bayes risk under the Beta(2,2) prior = E_rho[cost | rho]; check by quadrature
    rs = np.linspace(0, 1, 401)
    w = rs * (1 - rs); w /= w.sum()
    risk = sum(wi * ba.evaluate(B, r).summary(B)["cost"] for r, wi in zip(rs, w))
    assert np.isclose(risk, float(B @ ba.solve(B)[1]), rtol=1e-3)


def test_calibration_converges():
    rng = np.random.default_rng(1)
    K = calibrate_channel(0.6, 0.1, 100000, rng)
    assert abs(K.rho - 0.6) < 0.01 and abs(K.mislead - 0.1) < 0.01


def test_integer_costs_do_not_break_evaluation():
    p = binary_problem(ask_cost=2, wrong_loss=20)
    pl = Planner(p, helpful(0.8))
    assert np.isfinite(evaluate(pl, B, helpful(0.3)).summary(B)["cost"])
