"""RC-2 and minimax-regret policies for the sandbox.

* ``BayesAdaptivePlanner``: within-dialogue learning of user reliability. With
  truthful-or-NULL replies (mislead = 0) the intent posterior is rho-free, so the
  sufficient state is (b, #truthful, #null, t). rho ~ Beta(a, b0) a priori and the
  reply channel at each step is the posterior predictive. Exact DP over that state.
* ``calibrate_channel``: plug-in (rho, mu) from n labelled calibration replies
  (empirical Bayes RC-2 across users).
* ``minimax_regret_select``: pick, from a family of plug-in planners, the one whose
  worst-case regret against the channel-oracle over a channel grid is smallest.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .channels import ReplyChannel
from .dp import Action, Evaluation, Planner, Problem, _key, evaluate, posterior


class BayesAdaptivePlanner:
    def __init__(self, problem: Problem, a: float, b0: float):
        if a <= 0 or b0 <= 0:
            raise ValueError("Beta prior parameters must be positive")
        self.p, self.a, self.b0 = problem, a, b0
        self._base = Planner(problem, ReplyChannel(1.0))   # only for terminal actions
        self._memo: dict = {}

    def rho_pred(self, s: int, f: int) -> float:
        return (self.a + s) / (self.a + self.b0 + s + f)

    def solve(self, b, s=0, f=0, t=0):
        key = (_key(b), s, f, t)
        if key in self._memo:
            return self._memo[key]
        cands = [(a, J) for a, J, _ in self._base._terminal(b)]
        if t < self.p.horizon:
            r = self.rho_pred(s, f)
            for qi, q in enumerate(self.p.questions):
                K = ReplyChannel(1.0).matrix(q)            # truthful part; NULL handled separately
                m = q.n_answers
                J = np.full(self.p.n_theta, float(q.cost))
                for y in range(m):
                    J = J + r * K[:, y] * self.solve(posterior(b, K, y), s + 1, f, t + 1)[1]
                J = J + (1 - r) * self.solve(b, s, f + 1, t + 1)[1]
                cands.append((Action("ask", qi), J))
        vals = [float(b @ J) for _, J in cands]
        best = cands[int(np.argmin(np.round(vals, 12)))]
        self._memo[key] = best
        return best

    def evaluate(self, b0, rho_true: float) -> Evaluation:
        p = self.p

        def rec(b, s, f, t):
            a, _ = self.solve(b, s, f, t)
            if a.kind != "ask":
                for act, J, sev in self._base._terminal(b):
                    if act == a:
                        return Evaluation(J, np.zeros(p.n_theta), sev)
            q = p.questions[a.index]
            K = ReplyChannel(1.0).matrix(q)
            cost, nq, sev = np.full(p.n_theta, float(q.cost)), np.ones(p.n_theta), np.zeros(p.n_theta)
            for y in range(q.n_answers):
                ch = rec(posterior(b, K, y), s + 1, f, t + 1)
                w = rho_true * K[:, y]
                cost, nq, sev = cost + w * ch.cost, nq + w * ch.questions, sev + w * ch.severe
            ch = rec(b, s, f + 1, t + 1)
            w = 1 - rho_true
            return Evaluation(cost + w * ch.cost, nq + w * ch.questions, sev + w * ch.severe)

        return rec(np.asarray(b0, float), 0, 0, 0)


def calibrate_channel(rho: float, mu: float, n: int, rng: np.random.Generator,
                      prior: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> ReplyChannel:
    """Posterior-mean (rho, mu) from n labelled replies drawn from the true channel
    (Dirichlet prior over truthful / misleading / null)."""
    counts = rng.multinomial(n, [rho, mu, max(0.0, 1 - rho - mu)]) if n > 0 else np.zeros(3)
    post = np.asarray(prior) + counts
    post = post / post.sum()
    return ReplyChannel(float(post[0]), float(post[1]))


def minimax_regret_select(problem: Problem, b0, family: dict, grid: list) -> tuple[str, dict]:
    """family: name -> Planner. grid: channels the world might use.
    Returns the name minimising max_K [cost(pi, K) - cost(oracle_K, K)] and the regret table."""
    oracle = {i: Planner(problem, K).value(b0) for i, K in enumerate(grid)}
    table = {}
    for name, pl in family.items():
        regs = [evaluate(pl, b0, K).summary(b0)["cost"] - oracle[i] for i, K in enumerate(grid)]
        table[name] = max(regs)
    return min(table, key=table.get), table
