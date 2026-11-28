import itertools

import numpy as np
import pytest

from rclarify.channels import ReplyChannel, helpful
from rclarify.dp import Planner, evaluate
from rclarify.ravoi import RAVoI, UserPrior, evaluate_user, noisy_reader, reply_kernel
from rclarify.sandbox import binary_problem, skewed_prior

P = binary_problem(high_stakes=(3,), abstain_cost=15.0)
B = skewed_prior(8, 0.5)


def brute_posterior(prior, q_r_seq, reader=None, grid=4001):
    """Enumerate s on a fine grid x theta x eta and apply the likelihood directly."""
    s = np.linspace(0, 1, grid)[1:-1]
    from scipy.stats import beta
    ps = beta.pdf(s, prior.a0, prior.b0)
    joint = ps[:, None, None] * B[None, :, None] * prior.eta_pi()[None, None, :]
    for q, r in q_r_seq:
        m = q.n_answers
        C = np.eye(m + 1) if reader is None else reader(m)
        A = np.stack([reply_kernel(q, e) @ C[r, :m] for e in prior.etas], axis=1)
        joint = joint * (s[:, None, None] * A[None] + (1 - s)[:, None, None] * C[r, m])
    joint /= joint.sum()
    return joint.sum(axis=(0, 2)), (joint.sum(axis=(1, 2)) * s).sum()


@pytest.mark.parametrize("reader", [None, lambda m: noisy_reader(m, 0.1, 0.07)])
def test_mixture_posterior_matches_enumeration(reader):
    prior = UserPrior(2.0, 1.5, eta_prior=(0.4, 0.3, 0.2, 0.1))
    ag = RAVoI(P, prior, B, reader=reader)
    W, t = ag.initial_state()
    seq = [(P.questions[0], 1), (P.questions[1], 2), (P.questions[2], 0), (P.questions[0], 0)]
    for i, (q, r) in enumerate(seq):
        W, _ = ag.update(W, t + i, q, r)
    b_brute, Es_brute = brute_posterior(prior, seq, reader)
    assert np.allclose(ag.marginal(W), b_brute, atol=1e-4)
    k = np.arange(W.shape[0])
    Es = float((W.sum(axis=(1, 2)) * (prior.a0 + k) / (prior.a0 + prior.b0 + len(seq))).sum())
    assert np.isclose(Es, Es_brute, atol=1e-4)


def test_fixed_channel_ravoi_matches_dp_planner():
    # s fixed, eta point mass at 0.1  <=>  ReplyChannel(rho=s*(1-eta), mu=s*eta) for binary questions
    s, eta = 0.8, 0.1
    ag = RAVoI(P, UserPrior(1, 1, etas=(eta,), s_fixed=s), B, depth=3)
    K = ReplyChannel(s * (1 - eta), s * eta)
    assert np.isclose(evaluate_user(ag, s, eta).cost, Planner(P, K).value(B), atol=1e-9)


def test_adaptive_value_equals_bayes_risk_over_users():
    prior = UserPrior(2.0, 2.0, etas=(0.0, 0.2), eta_prior=(0.5, 0.5))
    ag = RAVoI(P, prior, B, depth=3)
    W, t = ag.initial_state()
    v = ag.solve(W, t, 3)[1]
    from scipy.stats import beta
    s = np.linspace(0.0005, 0.9995, 1000); w = beta.pdf(s, 2, 2); w /= w.sum()
    risk = sum(wi * 0.5 * (evaluate_user(ag, si, 0.0).cost + evaluate_user(ag, si, 0.2).cost) for si, wi in zip(s[::10], w[::10] / w[::10].sum()))
    assert np.isclose(v, risk, rtol=5e-3)
