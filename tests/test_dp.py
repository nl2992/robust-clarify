import numpy as np
import pytest

from rclarify.channels import (MixtureChannel, ReplyChannel, band, helpful, heterogeneous,
                               impatient, mistaken, oracle)
from rclarify.dp import Planner, evaluate, posterior
from rclarify.sandbox import binary_problem, skewed_prior

P = binary_problem(high_stakes=(3,), abstain_cost=15, cond_k=(2,))
B = skewed_prior(8, 0.5)


@pytest.mark.parametrize("ch", [oracle(), helpful(0.6), mistaken(0.6, 0.2), impatient(0.9, 0.5), heterogeneous()])
def test_channel_rows_are_distributions(ch):
    for t in range(3):
        K = ch.matrix(P.questions[0], t)
        assert np.allclose(K.sum(1), 1.0) and (K >= -1e-12).all()


def test_invalid_channel_rejected():
    with pytest.raises(ValueError):
        ReplyChannel(0.9, 0.2)


def test_posterior_is_rho_free_without_misleading_replies():
    q = P.questions[1]
    for y in range(3):
        a = posterior(B, helpful(0.3).matrix(q), y)
        b = posterior(B, helpful(0.95).matrix(q), y)
        assert np.allclose(a, b)


def test_planner_value_matches_exact_evaluation_under_own_model():
    for ch in [helpful(0.7), mistaken(0.7, 0.1)]:
        pl = Planner(P, ch)
        assert np.isclose(pl.value(B), evaluate(pl, B, ch).summary(B)["cost"])


def test_degenerate_band_equals_nominal():
    nom = Planner(P, helpful(0.6))
    rob = Planner(P, helpful(0.6), band(0.6, 0.6))
    assert np.isclose(nom.value(B), rob.value(B))


@pytest.mark.parametrize("true", [helpful(0.4), helpful(0.65), helpful(0.9),
                                  MixtureChannel((helpful(0.4), helpful(0.9)), (0.5, 0.5)),
                                  mistaken(0.5, 0.1)])
def test_robust_value_upper_bounds_cost_for_any_channel_in_the_box(true):
    rob = Planner(P, helpful(0.9), band(0.4, 0.9, 0.0, 0.1))
    assert evaluate(rob, B, true).summary(B)["cost"] <= rob.value(B) + 1e-9


def test_nominal_overasks_when_reliability_is_overestimated():
    nom = Planner(P, helpful(0.9))
    never = Planner(binary_problem(high_stakes=(3,), abstain_cost=15, cond_k=(2,), horizon=0), helpful(0.9))
    low = helpful(0.1)
    r_nom, r_never = evaluate(nom, B, low).summary(B), evaluate(never, B, low).summary(B)
    assert r_nom["questions"] > 2.5 and r_nom["cost"] > r_never["cost"]


def test_zero_horizon_never_asks():
    pl = Planner(binary_problem(horizon=0), oracle())
    assert pl.act(B, 0).kind != "ask"


def test_band_includes_vertices_on_the_simplex_edge():
    pts = {(round(K.rho, 6), round(K.mislead, 6)) for K in band(0.5, 0.9, 0.0, 0.3)}
    assert (0.7, 0.3) in pts and (0.9, 0.1) in pts and (0.9, 0.3) not in pts


def test_planner_is_bayes_optimal_against_mismatched_planners():
    # Regression: with belief-dependent conditional actions a mismatched planner beat the
    # "optimal" one under the true channel (10.36 vs 10.66 at rho=0.8, mu=0.1).
    from rclarify.channels import ReplyChannel
    for true in [ReplyChannel(0.8, 0.1), ReplyChannel(0.6, 0.2), helpful(0.5)]:
        opt = evaluate(Planner(P, true), B, true).summary(B)["cost"]
        for other in [ReplyChannel(0.4, 0.1), helpful(0.9), ReplyChannel(0.5, 0.3), helpful(0.2)]:
            assert evaluate(Planner(P, other), B, true).summary(B)["cost"] >= opt - 1e-9
