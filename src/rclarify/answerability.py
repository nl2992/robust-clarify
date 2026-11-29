"""Question-dependent answerability (tracker R031).

RA-VoI assumes one answer propensity s per user. Real users often answer some kinds of
questions and not others: they can confirm "is it for a file or a folder?" but cannot say
"what exact format do you need?". Here each question q belongs to a group g(q), and a user
has a propensity vector u = (s_1, ..., s_G) over groups. The agent keeps an exact belief over
(u, theta, eta) with u on a finite grid, so a non-answer to one kind of question lowers the
belief for that group (and, through the prior's correlation, for the others).

Lemma 1 applies per question: VoI(q) = E[s_{g(q)}] G_q, where G_q does not depend on the
belief over u (perfect reader). So after a non-answer to group g, asking q' in another group
is still worth it iff E[s_{g(q')}] G_{q'} > c(q'), and an agent with a shared s would stop
instead (Proposition 4 in notes/theory.md).

The reader is perfect here; reader noise is handled by ravoi.py for the shared-s model.
"""
from __future__ import annotations

import itertools

import numpy as np

from .channels import ReplyChannel
from .dp import Action, Planner, Problem
from .ravoi import Outcome, reply_kernel


def beta_grid_weights(grid, m0: float, lam: float) -> np.ndarray:
    """Discretised Beta(lam m0, lam (1 - m0)) on grid points (midpoint mass)."""
    from scipy.stats import beta

    g = np.asarray(grid, float)
    edges = np.concatenate([[0.0], (g[1:] + g[:-1]) / 2, [1.0]])
    a, b = lam * m0, lam * (1 - m0)
    w = np.diff(beta.cdf(edges, a, b))
    return w / w.sum()


class UserTypePrior:
    """Prior over propensity vectors u in grid^G, mixing a shared-s component and an independent one.

    rho = 1: every group has the same s (the RA-VoI user model).
    rho = 0: groups are independent.
    """

    def __init__(self, n_groups: int, grid=(0.1, 0.3, 0.5, 0.7, 0.9, 0.97), m0=0.75, lam=2.0, rho=0.5,
                 etas=(0.0, 0.05, 0.15, 0.3), eta_prior=None, point=None):
        self.etas = tuple(etas)
        self.eta_pi = (np.full(len(etas), 1 / len(etas)) if eta_prior is None
                       else np.asarray(eta_prior, float) / np.sum(eta_prior))
        if point is not None:                       # oracle / fixed channel: one known type
            self.types = np.array([point], float)
            self.w = np.ones(1)
            return
        grid = tuple(grid)
        w1 = beta_grid_weights(grid, m0, lam)
        types, w = [], []
        for idx in itertools.product(range(len(grid)), repeat=n_groups):
            u = tuple(grid[i] for i in idx)
            ind = float(np.prod([w1[i] for i in idx]))
            shared = float(w1[idx[0]]) if len(set(idx)) == 1 else 0.0
            p = rho * shared + (1 - rho) * ind
            if p > 0:
                types.append(u)
                w.append(p)
        self.types = np.array(types, float)          # (U, G)
        self.w = np.array(w) / np.sum(w)


def population_prior(u_types, n_groups: int, grid=(0.1, 0.3, 0.5, 0.7, 0.9, 0.97), smooth=0.1, shared=False,
                      etas=(0.0, 0.05, 0.15, 0.3), eta_prior=None) -> UserTypePrior:
    """Empirical-Bayes type prior from a labelled development population of (u, weight).

    Each type is snapped to the nearest grid point and the result is mixed with a uniform prior over
    the grid (weight ``smooth``). With ``shared=True`` every type is first collapsed to its mean
    propensity, so the prior can only represent one s per user (the RA-VoI user model).
    """
    g = np.asarray(grid, float)
    snap = lambda v: int(np.argmin(np.abs(g - v)))
    pri = UserTypePrior(n_groups, grid=grid, etas=etas, eta_prior=eta_prior, rho=0.0)
    if shared:
        types = [tuple([g[i]] * n_groups) for i in range(len(g))]
    else:
        types = [tuple(g[list(idx)]) for idx in itertools.product(range(len(g)), repeat=n_groups)]
    w = np.full(len(types), smooth / len(types))
    index = {tuple(np.round(u, 6)): k for k, u in enumerate(types)}
    for u, wu in u_types:
        if shared:
            key = tuple([g[snap(float(np.mean(u)))]] * n_groups)
        else:
            key = tuple(g[snap(v)] for v in u)
        w[index[tuple(np.round(key, 6))]] += (1 - smooth) * wu
    pri.types, pri.w = np.array(types, float), w / w.sum()
    return pri


class GroupedRAVoI:
    """Depth-limited Bayesian lookahead over (u, theta, eta) with group-specific answer propensity."""

    def __init__(self, problem: Problem, groups, prior: UserTypePrior, b0, depth: int = 2):
        self.p, self.groups, self.prior, self.depth = problem, tuple(groups), prior, depth
        assert len(self.groups) == len(problem.questions)
        self.b0 = np.asarray(b0, float)
        self._term = Planner(problem, ReplyChannel(1.0))
        self._K = [np.stack([reply_kernel(q, e) for e in prior.etas], axis=1) for q in problem.questions]  # (th, eta, m)
        self._memo: dict = {}

    def initial_state(self):
        W = self.prior.w[:, None, None] * self.b0[None, :, None] * self.prior.eta_pi[None, None, :]
        return W, 0

    def update(self, W, qi, r):
        """Posterior after reply r to question qi (r == m is NULL), and the predictive probability."""
        q = self.p.questions[qi]
        s = self.prior.types[:, self.groups[qi]]                         # (U,)
        if r == q.n_answers:
            new = W * (1 - s)[:, None, None]
        else:
            new = W * s[:, None, None] * self._K[qi][None, :, :, r]
        z = float(new.sum())
        return (new / z if z > 0 else W.copy()), z

    @staticmethod
    def marginal(W):
        return W.sum(axis=(0, 2))

    def mean_s(self, W):
        return W.sum(axis=(1, 2)) @ self.prior.types

    def _terminal_best(self, b):
        cands = self._term._terminal(b)
        vals = [float(b @ J) for _, J, _ in cands]
        i = int(np.argmin(np.round(vals, 12)))
        return cands[i][0], float(vals[i])

    def solve(self, W, t, d):
        key = (tuple(np.round(W, 9).ravel()), t, d)
        if key in self._memo:
            return self._memo[key]
        best = self._terminal_best(self.marginal(W))
        if d > 0 and t < self.p.horizon:
            for qi, q in enumerate(self.p.questions):
                v = float(q.cost)
                for r in range(q.n_answers + 1):
                    W2, pr = self.update(W, qi, r)
                    if pr > 1e-14:
                        v += pr * self.solve(W2, t + 1, d - 1)[1]
                if v < best[1] - 1e-12:
                    best = (Action("ask", qi), v)
        self._memo[key] = best
        return best

    def act(self, W, t):
        return self.solve(W, t, min(self.depth, self.p.horizon - t))[0]


def evaluate_grouped(agent: GroupedRAVoI, u_true, eta_true: float) -> Outcome:
    """Exact expected outcome over theta ~ b0 for a user with group propensities u_true."""
    p = agent.p
    total = Outcome(0, 0, 0, 0, 0, 0, 0)
    W0, t0 = agent.initial_state()
    for th, w_th in enumerate(agent.b0):
        if w_th == 0:
            continue
        memo = {}

        def rec(W, t):
            key = (tuple(np.round(W, 9).ravel()), t)
            if key in memo:
                return memo[key]
            a = agent.act(W, t)
            if a.kind != "ask":
                for act, J, sev in agent._term._terminal(agent.marginal(W)):
                    if act == a:
                        L = float(J[th])
                        o = Outcome(L, 0, float(sev[th]), float(a.kind == "conditional"),
                                    float(a.kind == "abstain"), float(a.kind == "answer"), L)
                        break
            else:
                q = p.questions[a.index]
                s = float(u_true[agent.groups[a.index]])
                Kt = reply_kernel(q, eta_true)[th]
                o = Outcome(float(q.cost), 1.0, 0, 0, 0, 0, 0)
                for r in range(q.n_answers + 1):
                    pr = (1 - s) if r == q.n_answers else s * float(Kt[r])
                    if pr > 1e-14:
                        W2, _ = agent.update(W, a.index, r)
                        o = o + rec(W2, t + 1).scale(pr)
            memo[key] = o
            return o

        total = total + rec(W0, t0).scale(float(w_th))
    return total


def evaluate_grouped_states(agent: GroupedRAVoI, u_true, eta_true: float):
    """Like evaluate_grouped, plus the distribution over end-of-session sufficient statistics.

    Returns (Outcome, {state: prob}). A state is (counts, correct, wrong): counts = ((answered_g, null_g) per
    group); correct = number of answers that matched the intent; wrong = tuple of wrong-answer counts per
    question arity m (sorted arities of the problem). With a perfect reader and outcome feedback that reveals
    the intent after the session, the posterior over (u, eta) depends only on this state.
    """
    p = agent.p
    G = int(agent.prior.types.shape[1])
    arities = sorted({q.n_answers for q in p.questions})
    total = Outcome(0, 0, 0, 0, 0, 0, 0)
    states: dict = {}
    W0, t0 = agent.initial_state()
    zero = (tuple((0, 0) for _ in range(G)), 0, tuple(0 for _ in arities))
    for th, w_th in enumerate(agent.b0):
        if w_th == 0:
            continue

        def rec(W, t, state, mass):
            a = agent.act(W, t)
            if a.kind != "ask":
                for act, J, sev in agent._term._terminal(agent.marginal(W)):
                    if act == a:
                        L = float(J[th])
                        states[state] = states.get(state, 0.0) + mass
                        return Outcome(L, 0, float(sev[th]), float(a.kind == "conditional"),
                                       float(a.kind == "abstain"), float(a.kind == "answer"), L)
            q = p.questions[a.index]
            g = agent.groups[a.index]
            s = float(u_true[g])
            Kt = reply_kernel(q, eta_true)[th]
            o = Outcome(float(q.cost), 1.0, 0, 0, 0, 0, 0)
            counts, corr, wrong = state
            for r in range(q.n_answers + 1):
                pr = (1 - s) if r == q.n_answers else s * float(Kt[r])
                if pr <= 1e-14:
                    continue
                c = list(counts)
                cr, wr = corr, list(wrong)
                if r == q.n_answers:
                    c[g] = (c[g][0], c[g][1] + 1)
                else:
                    c[g] = (c[g][0] + 1, c[g][1])
                    if r == q.labels[th]:
                        cr += 1
                    else:
                        wr[arities.index(q.n_answers)] += 1
                W2, _ = agent.update(W, a.index, r)
                o = o + rec(W2, t + 1, (tuple(c), cr, tuple(wr)), mass * pr).scale(pr)
            return o

        total = total + rec(W0, t0, zero, float(w_th)).scale(float(w_th))
    return total, states


def add_states(s1, s2):
    if s1 is None:
        return s2
    (c1, r1, w1), (c2, r2, w2) = s1, s2
    return (tuple((a + b, n + m) for (a, n), (b, m) in zip(c1, c2)), r1 + r2, tuple(x + y for x, y in zip(w1, w2)))


def carried_prior(prior: UserTypePrior, state, arities=(2, 4), carry_eta: bool = True) -> UserTypePrior:
    """Posterior over user types (and eta) after one or more sessions' sufficient statistics."""
    import copy

    counts, corr, wrong = state
    new = copy.copy(prior)
    lik = np.ones(len(prior.w))
    for g, (k_ans, k_null) in enumerate(counts):
        s = prior.types[:, g]
        lik = lik * s ** k_ans * (1 - s) ** k_null
    w = prior.w * lik
    new.w = w / w.sum()
    if carry_eta:
        e = np.asarray(prior.etas, float)
        le = prior.eta_pi * (1 - e) ** corr
        for m, k in zip(arities, wrong):
            le = le * (e / (m - 1)) ** k
        new.eta_pi = le / le.sum() if le.sum() > 0 else prior.eta_pi
    return new
