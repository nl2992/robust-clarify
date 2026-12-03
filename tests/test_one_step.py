import itertools
import math
import pathlib

import numpy as np
import pytest
import yaml

from rclarify.channels import Question, ReplyChannel
from rclarify.ledger import plan
from rclarify.one_step import (ask_risk, bayes_mu, check_belief, check_channel, controller, decide,
                               realized_risk, robust_ask_risk_set, robust_ask_risk_tv, stop_risk,
                               tv_worst_row)

# 4 intents, 4 actions (identity), loss 1 off-diagonal, plus defer row at 0.25
LOSS = np.vstack([1.0 - np.eye(4), np.full((1, 4), 0.25)])
B = np.array([0.4, 0.3, 0.2, 0.1])
Q = Question((0, 0, 1, 1), cost=0.05, name="pair")


def setup(rho=0.8, mis=0.0):
    K = ReplyChannel(rho, mis).matrix(Q)
    mu = bayes_mu(B, K, LOSS)
    return K, mu


def test_validation():
    with pytest.raises(ValueError):
        check_belief([0.5, 0.6])
    with pytest.raises(ValueError):
        check_channel([[0.5, 0.6]])
    with pytest.raises(ValueError):
        ask_risk(B, setup()[0], setup()[1], LOSS, -1.0)


def test_zero_radius_recovers_plugin():
    K, mu = setup(0.7, 0.1)
    assert math.isclose(robust_ask_risk_tv(B, K, mu, LOSS, 0.05, 0.0), ask_risk(B, K, mu, LOSS, 0.05))
    d1 = controller("plugin", B, LOSS, [Q], [K], [mu])
    d2 = controller("robust", B, LOSS, [Q], [K], [mu], eps=0.0)
    assert d1 == d2


def test_robust_risk_monotone_in_radius():
    K, mu = setup(0.7, 0.1)
    vals = [robust_ask_risk_tv(B, K, mu, LOSS, 0.05, e) for e in np.linspace(0, 1, 11)]
    assert all(a <= b + 1e-12 for a, b in zip(vals, vals[1:]))


def test_tv_closed_form_matches_vertex_enumeration():
    rng = np.random.default_rng(0)
    for _ in range(50):
        k = rng.dirichlet(np.ones(4)); L = rng.random(4); eps = rng.random() * 0.6
        best = -1
        # brute force over a fine simplex grid
        g = np.linspace(0, 1, 21)
        for a, b_, c in itertools.product(g, g, g):
            if a + b_ + c <= 1 + 1e-12:
                x = np.array([a, b_, c, 1 - a - b_ - c])
                if 0.5 * np.abs(x - k).sum() <= eps + 1e-12:
                    best = max(best, x @ L)
        assert tv_worst_row(k, L, eps) >= best - 1e-9
        assert tv_worst_row(k, L, eps) <= L.max() + 1e-12


def test_robust_dominates_true_channel_in_ball():
    K, mu = setup(0.7, 0.0)
    eps = 0.15
    Kt = K.copy(); Kt[:, :-1] *= 0.9; Kt[:, -1] = 1 - Kt[:, :-1].sum(1)   # TV = row NULL shift 0.1*... <= eps
    assert 0.5 * np.abs(Kt - K).sum(1).max() <= eps
    assert ask_risk(B, Kt, mu, LOSS, 0.05) <= robust_ask_risk_tv(B, K, mu, LOSS, 0.05, eps) + 1e-12


def test_set_robust_with_singleton_is_plugin():
    K, mu = setup()
    assert robust_ask_risk_set(B, [K], mu, LOSS, 0.05) == ask_risk(B, K, mu, LOSS, 0.05)


def test_uninformative_reply_does_not_resolve_intent():
    K = ReplyChannel(0.0, 0.0).matrix(Q)          # always NULL
    mu = bayes_mu(B, K, LOSS)
    assert ask_risk(B, K, mu, LOSS, 0.05) >= stop_risk(B, LOSS)[0] + 0.05 - 1e-12
    assert controller("plugin", B, LOSS, [Q], [K], [mu]).action == "stop"


def test_tie_prefers_stop_and_zero_cost_free_info():
    d = decide(B, LOSS, [Q], [stop_risk(B, LOSS)[0]])
    assert d.action == "stop"


def test_true_channel_optimal_vs_other_policies():
    """With Khat = truth and shared mu, the plugin decision is never beaten by any other
    fixed choice among {stop, ask q} in expected loss (it is exactly the argmin)."""
    rng = np.random.default_rng(1)
    qs = [Question((0, 0, 1, 1), 0.05), Question((0, 1, 0, 1), 0.05), Question((0, 1, 2, 3), 0.2)]
    for _ in range(30):
        b = rng.dirichlet(np.ones(4))
        Ks = [ReplyChannel(rng.random() * 0.9, rng.random() * 0.1).matrix(q) for q in qs]
        mus = [bayes_mu(b, K, LOSS) for K in Ks]
        d = controller("plugin", b, LOSS, qs, Ks, mus)
        got = realized_risk(d, b, LOSS, qs, Ks, mus)
        others = [stop_risk(b, LOSS)[0]] + [ask_risk(b, Ks[i], mus[i], LOSS, qs[i].cost) for i in range(3)]
        assert got <= min(others) + 1e-9


def test_misleading_channel_flips_plugin_but_not_robust():
    loss = 1.0 - np.eye(4)                      # no defer row: stopping costs 0.6
    qs = [Question((0, 1, 2, 3), 0.05)]
    Kh = ReplyChannel(0.9, 0.0).matrix(qs[0])
    mu = [bayes_mu(B, Kh, loss)]
    Kt = ReplyChannel(0.3, 0.7).matrix(qs[0])
    plug = controller("plugin", B, loss, qs, [Kh], mu)
    rob = controller("robust", B, loss, qs, [Kh], mu, eps=0.5)
    assert plug.action == "ask"
    assert realized_risk(plug, B, loss, qs, [Kt], mu) > stop_risk(B, loss)[0]
    assert rob.action == "stop"


def test_scalar_controller_runs():
    K, mu = setup(0.7, 0.1)
    assert controller("scalar", B, LOSS, [Q], [K], [mu]).action in ("ask", "stop")


def test_pilot_config_ledger_is_consistent():
    cfg = yaml.safe_load((pathlib.Path(__file__).parents[1] / "configs" / "pilot_v1.yaml").read_text(encoding="utf-8"))
    p = plan(cfg)
    assert p["total"] == 2160 and p["retry_headroom"] == 340
    assert cfg["inference"]["paid_api_spend_authorized_by_this_config"] is False
