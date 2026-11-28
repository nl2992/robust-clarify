"""Finite-horizon belief-state DP for clarify / answer / conditional-answer / abstain.

The agent keeps a belief b over a small discrete intent set, updated by Bayes' rule
with its *update model* K_hat. Planning values each action through a theta-indexed
cost-to-go vector J[theta] (the expected future cost if the true intent is theta).

* Nominal planning (RC-1 analogue): the channel set is {K_hat}.
* Robust planning (RC-3/RC-4): for each theta and question, an adversary picks the
  reply channel from a finite set of extreme points (a (theta, q)-rectangular set):
      J_ask[theta] = c(q) + max_{K in set} sum_y K(y | theta, q) J_child(b_y)[theta]
  The action is still chosen to minimise b . J. This is a conservative *heuristic*:
  b . J upper-bounds the expected cost of the resulting policy under every channel
  sequence drawn from the set (see tests), but it is NOT the exact robust optimum,
  because the adversary may condition on theta while the agent cannot (an external
  review found a 5.86 vs 6.5 counterexample). Do not describe it as exact.

Structural fact used in the paper: when replies are only truthful or NULL
(mislead = 0), the posterior b_y does not depend on rho. The robust DP over a rho
band is then exact, and only the band's endpoints matter.

Horizon <= 3 with <= 16 intents is intended. Beliefs are memoised after rounding.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property
from typing import Sequence

import numpy as np

from .channels import Question


@dataclass
class Problem:
    loss: np.ndarray                     # (n_actions, n_theta) loss of each terminal answer
    questions: Sequence[Question]
    horizon: int                         # max number of clarification turns
    abstain_cost: float | None = None    # constant cost of deferring; None disables
    cond_k: tuple[int, ...] = ()         # allowed conditional-answer sizes (actions == intents)
    cond_cost: float = 0.0               # cost per *extra* intent covered by a conditional answer
    severe: float = np.inf               # a terminal loss >= this counts as a severe failure

    @property
    def n_theta(self) -> int:
        return self.loss.shape[1]


@dataclass(frozen=True)
class Action:
    kind: str          # "answer" | "ask" | "conditional" | "abstain"
    index: int = -1    # answer index, question index, or fallback answer for conditional
    cover: tuple = ()  # conditional answer: the intents it covers

    def __str__(self) -> str:
        if self.kind == "conditional":
            return f"conditional{list(self.cover)}->{self.index}"
        return self.kind if self.index < 0 else f"{self.kind}[{self.index}]"


def _key(b: np.ndarray) -> tuple:
    return tuple(np.round(b, 10))


def posterior(b: np.ndarray, K: np.ndarray, y: int) -> np.ndarray:
    """Bayes update; if the agent's model gives the reply probability 0, keep b."""
    w = b * K[:, y]
    s = w.sum()
    return b.copy() if s <= 1e-15 else w / s


class Planner:
    def __init__(self, problem: Problem, update_channel, channel_set=None):
        self.p = problem
        self.update_channel = update_channel
        self.channel_set = list(channel_set) if channel_set is not None else [update_channel]
        self._memo: dict = {}

    # ---- terminal actions -------------------------------------------------
    @cached_property
    def _conditional_table(self):
        """All conditional answers (cover set S of size k, fallback answer a for theta not in S).
        Belief-independent, so the action space is the same at every belief (required for the
        DP to be Bayes-optimal; a top-k-by-belief rule made the action set depend on b)."""
        from itertools import combinations
        p, acts, Js, sevs = self.p, [], [], []
        for k in p.cond_k:
            for S in combinations(range(p.n_theta), k):
                covered = np.zeros(p.n_theta, bool); covered[list(S)] = True
                for a in range(p.loss.shape[0]):
                    acts.append(Action("conditional", a, S))
                    Js.append(np.where(covered, p.cond_cost * (k - 1), p.loss[a]))
                    sevs.append(((~covered) & (p.loss[a] >= p.severe)).astype(float))
        return acts, np.array(Js), np.array(sevs)

    def _terminal(self, b: np.ndarray) -> list[tuple[Action, np.ndarray, np.ndarray]]:
        """(action, cost vector J[theta], severe indicator[theta])."""
        p, out = self.p, []
        for a in range(p.loss.shape[0]):
            J = p.loss[a].astype(float)
            out.append((Action("answer", a), J, (J >= p.severe).astype(float)))
        if p.abstain_cost is not None:
            out.append((Action("abstain"), np.full(p.n_theta, p.abstain_cost), np.zeros(p.n_theta)))
        if p.cond_k:
            acts, Js, sevs = self._conditional_table
            i = int(np.argmin(np.round(Js @ b, 12)))
            out.append((acts[i], Js[i].astype(float), sevs[i]))
        return out

    # ---- DP ---------------------------------------------------------------
    def solve(self, b: np.ndarray, t: int = 0) -> tuple[Action, np.ndarray]:
        """Best action at belief b after t questions, and its cost-to-go vector J[theta]."""
        key = (_key(b), t)
        if key in self._memo:
            return self._memo[key]
        cands = [(a, J) for a, J, _ in self._terminal(b)]
        if t < self.p.horizon:
            for qi, q in enumerate(self.p.questions):
                Kh = self.update_channel.matrix(q, t)
                Ks = [K.matrix(q, t) for K in self.channel_set]
                support = np.flatnonzero(np.max([K.max(0) for K in Ks + [Kh]], axis=0) > 0)
                child = {y: self.solve(posterior(b, Kh, y), t + 1)[1] for y in support}
                per_K = [sum(K[:, y] * child[y] for y in support) for K in Ks]
                cands.append((Action("ask", qi), float(q.cost) + np.max(per_K, axis=0)))
        # Ties are broken by list order (answer < abstain < conditional < ask): asking needs a strict gain.
        vals = [float(b @ J) for _, J in cands]
        i = int(np.argmin(np.round(vals, 12)))
        self._memo[key] = cands[i]
        return cands[i]

    def value(self, b: np.ndarray) -> float:
        return float(b @ self.solve(np.asarray(b, float))[1])

    def act(self, b: np.ndarray, t: int) -> Action:
        return self.solve(np.asarray(b, float), t)[0]


@dataclass
class Evaluation:
    cost: np.ndarray        # E[total cost | theta]
    questions: np.ndarray   # E[# questions | theta]
    severe: np.ndarray      # P(severe failure | theta)

    def summary(self, prior: np.ndarray) -> dict:
        return {"cost": float(prior @ self.cost), "questions": float(prior @ self.questions),
                "severe": float(prior @ self.severe)}


def evaluate(planner: Planner, b0: np.ndarray, true_channel) -> Evaluation:
    """Exact policy evaluation: the planner acts on its own beliefs, replies come from true_channel."""
    p, memo = planner.p, {}
    terminal_cache = {}

    def rec(b: np.ndarray, t: int) -> Evaluation:
        key = (_key(b), t)
        if key in memo:
            return memo[key]
        a = planner.act(b, t)
        if a.kind != "ask":
            for act, J, sev in planner._terminal(b):
                if act == a:
                    res = Evaluation(J, np.zeros(p.n_theta), sev)
                    break
        else:
            q = p.questions[a.index]
            Kt = true_channel.matrix(q, t)
            Kh = planner.update_channel.matrix(q, t)
            cost = np.full(p.n_theta, float(q.cost))
            nq = np.ones(p.n_theta)
            sev = np.zeros(p.n_theta)
            for y in np.flatnonzero(Kt.max(0) > 0):
                ch = rec(posterior(b, Kh, y), t + 1)
                cost += Kt[:, y] * ch.cost
                nq += Kt[:, y] * ch.questions
                sev += Kt[:, y] * ch.severe
            res = Evaluation(cost, nq, sev)
        memo[key] = res
        return res

    return rec(np.asarray(b0, float), 0)
