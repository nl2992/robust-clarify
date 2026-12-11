"""RA-VoI: reply-history-aware clarification (refine-logs/FINAL_PROPOSAL.md).

User model (persistent per dialogue): answer propensity s ~ Beta(a0, b0), conditional
error eta on a small grid with prior pi(eta). For question q with m labels:
    K(NULL | theta)        = 1 - s
    K(g_q(theta) | theta)  = s (1 - eta)
    K(other label | theta) = s eta / (m - 1)
A reader maps the reply to r in labels + {NULL} with confusion C[r, y] (identity =
perfect reader). Belief: p_t(s, theta, eta) = sum_k W_k(theta, eta) Beta(s; a0+k, b0+t-k),
an exact (t+1)-component mixture; with a perfect reader it collapses to
Beta(a0 + #answers, b0 + #nulls) x p(theta, eta).

Planning: Bayesian lookahead of depth min(depth, T - t), receding horizon, over the same
terminal menu as dp.Planner (answer / conditional / abstain). ``s_fixed`` freezes the
answer propensity (update-off control or a fixed channel).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .channels import ReplyChannel
from .dp import Action, Planner, Problem


def reply_kernel(q, eta: float) -> np.ndarray:
    """K_eta(y | theta, q) over labels only, shape (n_theta, m), rows sum to 1."""
    m = q.n_answers
    K = np.zeros((len(q.labels), m))
    for th, lab in enumerate(q.labels):
        if m > 1:
            K[th, :] = eta / (m - 1)
            K[th, lab] = 1.0 - eta
        else:
            K[th, lab] = 1.0
    return K


def perfect_reader(m: int) -> np.ndarray:
    return np.eye(m + 1)


def noisy_reader(m: int, null_to_label: float = 0.05, label_to_null: float = 0.05) -> np.ndarray:
    """C[r, y]: columns are true classes (labels..., NULL), rows the reader's output."""
    C = np.zeros((m + 1, m + 1))
    for y in range(m):
        C[y, y] = 1 - label_to_null
        C[m, y] = label_to_null
    C[m, m] = 1 - null_to_label
    C[:m, m] = null_to_label / m
    return C


@dataclass
class UserPrior:
    a0: float
    b0: float
    etas: tuple = (0.0, 0.05, 0.15, 0.3)
    eta_prior: tuple | None = None
    s_fixed: float | None = None          # freeze s (update-off / fixed channel)

    def eta_pi(self) -> np.ndarray:
        if self.eta_prior is None:
            return np.full(len(self.etas), 1.0 / len(self.etas))
        p = np.asarray(self.eta_prior, float)
        return p / p.sum()

    @property
    def mean_s(self) -> float:
        return self.s_fixed if self.s_fixed is not None else self.a0 / (self.a0 + self.b0)


class RAVoI:
    def __init__(self, problem: Problem, prior: UserPrior, b0: np.ndarray, depth: int = 3, reader=None):
        self.p, self.prior, self.depth = problem, prior, depth
        self.b0 = np.asarray(b0, float)
        self._term = Planner(problem, ReplyChannel(1.0))     # shared terminal menu
        self.reader = reader                                 # function m -> C, default perfect
        self._memo: dict = {}

    # ----- belief ---------------------------------------------------------
    def initial_state(self):
        W = self.b0[None, :, None] * self.prior.eta_pi()[None, None, :]   # (K=1, theta, eta)
        return W, 0

    def _C(self, m):
        return perfect_reader(m) if self.reader is None else self.reader(m)

    def _mk(self, K: int, t: int) -> np.ndarray:
        if self.prior.s_fixed is not None:
            return np.full(K, self.prior.s_fixed)
        k = np.arange(K)
        return (self.prior.a0 + k) / (self.prior.a0 + self.prior.b0 + t)

    def update(self, W, t, q, r):
        """Return (new W unnormalised-then-normalised, predictive probability of r)."""
        m = q.n_answers
        C = self._C(m)
        A = np.stack([reply_kernel(q, e) @ C[r, :m] for e in self.prior.etas], axis=1)   # (theta, eta)
        N = C[r, m]
        mk = self._mk(W.shape[0], t)
        if self.prior.s_fixed is not None:
            new = W[0] * (mk[0] * A + (1 - mk[0]) * N)
            new = new[None]
        else:
            new = np.zeros((W.shape[0] + 1,) + W.shape[1:])
            new[1:] += W * (mk[:, None, None] * A[None])
            new[:-1] += W * ((1 - mk)[:, None, None] * N)
        z = new.sum()
        return (new / z if z > 0 else W.copy()), float(z)

    @staticmethod
    def marginal(W):
        return W.sum(axis=(0, 2))

    # ----- planning -------------------------------------------------------
    def _terminal_best(self, b):
        cands = self._term._terminal(b)
        vals = [float(b @ J) for _, J, _ in cands]
        i = int(np.argmin(np.round(vals, 12)))
        return cands[i][0], float(vals[i])

    def solve(self, W, t, d):
        """(action, expected cost) with lookahead depth d, under the agent's own belief."""
        key = (tuple(np.round(W, 10).ravel()), W.shape, t, d)
        if key in self._memo:
            return self._memo[key]
        b = self.marginal(W)
        best = self._terminal_best(b)
        if d > 0 and t < self.p.horizon:
            for qi, q in enumerate(self.p.questions):
                v = float(q.cost)
                for r in range(q.n_answers + 1):
                    W2, pr = self.update(W, t, q, r)
                    if pr > 1e-14:
                        v += pr * self.solve(W2, t + 1, d - 1)[1]
                if v < best[1] - 1e-12:
                    best = (Action("ask", qi), v)
        self._memo[key] = best
        return best

    def act(self, W, t):
        return self.solve(W, t, min(self.depth, self.p.horizon - t))[0]


@dataclass
class Outcome:
    cost: float
    questions: float
    severe: float
    p_conditional: float
    p_abstain: float
    p_answer: float
    terminal_loss: float

    def __add__(self, o):
        return Outcome(*[a + b for a, b in zip(self.__dict__.values(), o.__dict__.values())])

    def scale(self, w):
        return Outcome(*[w * a for a in self.__dict__.values()])


def evaluate_user(agent: RAVoI, s_true: float, eta_true: float, reader_true=None) -> Outcome:
    """Exact expected outcome over theta ~ agent prior b0, for a persistent user (s, eta).
    The agent's reader confusion is assumed equal to the true one unless reader_true is given."""
    p = agent.p
    Cfun = reader_true or (lambda m: perfect_reader(m) if agent.reader is None else agent.reader(m))
    total = Outcome(0, 0, 0, 0, 0, 0, 0)
    W0, t0 = agent.initial_state()
    for th, w_th in enumerate(agent.b0):
        if w_th == 0:
            continue
        memo = {}

        def rec(W, t):
            key = (tuple(np.round(W, 10).ravel()), W.shape, t)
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
                m = q.n_answers
                C = Cfun(m)
                Kt = reply_kernel(q, eta_true)[th]               # true label distribution
                o = Outcome(float(q.cost), 1.0, 0, 0, 0, 0, 0)
                for r in range(m + 1):
                    pr = s_true * float(Kt @ C[r, :m]) + (1 - s_true) * C[r, m]
                    if pr > 1e-14:
                        W2, _ = agent.update(W, t, q, r)
                        o = o + rec(W2, t + 1).scale(pr)
            memo[key] = o
            return o

        total = total + rec(W0, t0).scale(float(w_th))
    return total


def evaluate_population(agent: RAVoI, population) -> Outcome:
    """population: list of (weight, s, eta) persistent user types."""
    out = Outcome(0, 0, 0, 0, 0, 0, 0)
    for w, s, e in population:
        out = out + evaluate_user(agent, s, e).scale(w)
    return out
