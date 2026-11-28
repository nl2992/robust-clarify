"""Returning users: carry the (s, eta) belief across sessions using outcome feedback (R025).

After each session the executed answer reveals theta (tool result, plan regret). Given theta,
every reply is classified as NULL, correct or wrong, and the user posterior factorises:
    s   ~ Beta(a0 + #answered, b0 + #null)
    eta ~ pi(eta) (1 - eta)^#correct (eta / (m - 1))^#wrong
The next session starts RA-VoI from that prior. Evaluation is exact: we propagate the
distribution over count states (#answered, #null, #correct, #wrong) session by session.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from .ravoi import RAVoI, UserPrior, reply_kernel


def eta_posterior(prior: UserPrior, n_correct: int, n_wrong: int, m: int = 2) -> tuple:
    pi = prior.eta_pi()
    e = np.asarray(prior.etas, float)
    with np.errstate(divide="ignore"):
        logw = np.log(pi) + n_correct * np.log1p(-e)
        if n_wrong:
            logw = logw + n_wrong * np.log(np.where(e > 0, e / (m - 1), 0.0))
    w = np.exp(logw - np.max(logw))
    return tuple(w / w.sum())


def episode_outcomes(agent: RAVoI, theta: int, s: float, eta: float):
    """Exact distribution of count increments for one episode with true (theta, s, eta).

    Returns {(d_answered, d_null, d_correct, d_wrong): [probability, expected-cost mass]}."""
    p = agent.p
    memo = {}

    def rec(W, t):
        key = (tuple(np.round(W, 10).ravel()), W.shape, t)
        if key in memo:
            return memo[key]
        a = agent.act(W, t)
        out = defaultdict(lambda: [0.0, 0.0])
        if a.kind != "ask":
            for act, J, _ in agent._term._terminal(agent.marginal(W)):
                if act == a:
                    out[(0, 0, 0, 0)] = [1.0, float(J[theta])]
                    break
        else:
            q = p.questions[a.index]
            m = q.n_answers
            assert m == 2, "count-state carry-over assumes binary questions"
            Kt = reply_kernel(q, eta)[theta]
            for r in range(m + 1):
                pr = (1 - s) if r == m else s * float(Kt[r])
                if pr <= 1e-14:
                    continue
                W2, _ = agent.update(W, t, q, r)
                d = (0, 1, 0, 0) if r == m else ((1, 0, 1, 0) if r == q.labels[theta] else (1, 0, 0, 1))
                for k, (pk, ck) in rec(W2, t + 1).items():
                    kk = tuple(x + y for x, y in zip(k, d))
                    out[kk][0] += pr * pk
                    out[kk][1] += pr * (ck + q.cost * pk)
        memo[key] = dict(out)
        return memo[key]

    return rec(*agent.initial_state())


class SessionAgent:
    """Builds the session-start RA-VoI agent from a count state; caches by state."""

    def __init__(self, problem, prior: UserPrior, b0, depth=2, carry_s=True, carry_eta=True):
        self.p, self.prior, self.b0, self.depth = problem, prior, np.asarray(b0, float), depth
        self.carry_s, self.carry_eta = carry_s, carry_eta
        self._cache = {}

    def key(self, state):
        na, nn, nc, nw = state
        return (na if self.carry_s else 0, nn if self.carry_s else 0,
                nc if self.carry_eta else 0, nw if self.carry_eta else 0)

    def agent(self, state):
        k = self.key(state)
        if k not in self._cache:
            na, nn, nc, nw = k
            pr = self.prior
            ep = eta_posterior(pr, nc, nw) if (nc or nw) else pr.eta_pi()
            self._cache[k] = RAVoI(self.p, UserPrior(pr.a0 + na, pr.b0 + nn, pr.etas, tuple(ep), pr.s_fixed),
                                   self.b0, self.depth)
        return self._cache[k]


def evaluate_sessions(sa: SessionAgent, s: float, eta: float, n_sessions: int):
    """Expected cost in each session 1..n for a returning user (s, eta); theta ~ b0 each session."""
    dist = {(0, 0, 0, 0): 1.0}
    costs = []
    for _ in range(n_sessions):
        new, c = defaultdict(float), 0.0
        for state, ps in dist.items():
            ag = sa.agent(state)
            for th, wt in enumerate(sa.b0):
                if wt == 0:
                    continue
                for d, (pk, ck) in episode_outcomes(ag, th, s, eta).items():
                    c += ps * wt * ck
                    new[tuple(x + y for x, y in zip(state, d))] += ps * wt * pk
        costs.append(c)
        # merge states that map to the same agent key (keeps the state space small)
        merged = defaultdict(float)
        for st, pr in new.items():
            merged[st] += pr
        dist = dict(merged)
    return costs
