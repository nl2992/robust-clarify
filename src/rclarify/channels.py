"""Controlled user-response channels K(y | theta, q) for the synthetic sandbox.

A question q partitions the intent set: ``q.labels[theta]`` is the truthful answer
index when the true intent is theta. A channel turns that into a reply distribution
over ``n_answers + 1`` symbols, where the last symbol is NULL (the reply carries no
usable information: "not sure", off-topic, declined).

Per question and turn the reply is
  * truthful with probability ``rho``,
  * misleading with probability ``mislead`` (uniform over the *other* answers),
  * NULL otherwise.

This label-level model is deliberately coarse. "Vague" users map to a low ``rho``
here; richer vagueness (coarse or partially correct replies) needs the LLM
environments. Synthetic channels are stress tests, not models of real people.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass(frozen=True)
class Question:
    labels: tuple[int, ...]   # truthful answer index for each intent
    cost: float = 1.0
    name: str = ""

    @property
    def n_answers(self) -> int:
        return max(self.labels) + 1


@dataclass(frozen=True)
class ReplyChannel:
    rho: float                 # P(truthful reply)
    mislead: float = 0.0       # P(wrong but confident reply)
    decay: float = 1.0         # impatience: rho_t = rho * decay**turn (lost mass goes to NULL)
    name: str = ""

    def __post_init__(self):
        if not (0.0 <= self.rho <= 1.0 and 0.0 <= self.mislead <= 1.0):
            raise ValueError("rho and mislead must lie in [0, 1]")
        if self.rho + self.mislead > 1.0 + 1e-12:
            raise ValueError(f"rho + mislead = {self.rho + self.mislead:.3f} > 1")
        if not 0.0 < self.decay <= 1.0:
            raise ValueError("decay must lie in (0, 1]")

    def matrix(self, q: Question, turn: int = 0) -> np.ndarray:
        """Row-stochastic matrix of shape (n_theta, n_answers + 1); last column is NULL."""
        n, m = len(q.labels), q.n_answers
        rho = self.rho * self.decay**turn
        mis = self.mislead * self.decay**turn
        K = np.zeros((n, m + 1))
        for th, lab in enumerate(q.labels):
            K[th, lab] += rho
            if m > 1:
                K[th, [a for a in range(m) if a != lab]] += mis / (m - 1)
            else:
                K[th, lab] += mis
            K[th, m] = 1.0 - rho - mis
        return K


@dataclass(frozen=True)
class MixtureChannel:
    """Per-TURN mixture: every reply independently comes from a random component.

    This is NOT a population of users who each keep one channel for the whole
    dialogue. For that, evaluate each component separately and average the costs
    (see ``scripts/run_stage_a.py`` A6), because per-user reliability is exactly what
    an adaptive policy can learn and a per-turn mixture hides it."""
    components: tuple[ReplyChannel, ...]
    weights: tuple[float, ...]
    name: str = "heterogeneous"

    def __post_init__(self):
        if len(self.components) != len(self.weights) or not np.isclose(sum(self.weights), 1.0):
            raise ValueError("weights must match components and sum to 1")

    def matrix(self, q: Question, turn: int = 0) -> np.ndarray:
        return sum(w * c.matrix(q, turn) for c, w in zip(self.components, self.weights))


def oracle() -> ReplyChannel:
    return ReplyChannel(1.0, name="oracle")


def helpful(rho: float = 0.85) -> ReplyChannel:
    return ReplyChannel(rho, name=f"helpful(rho={rho})")


def vague(rho: float = 0.4) -> ReplyChannel:
    return ReplyChannel(rho, name=f"vague(rho={rho})")


def mistaken(rho: float = 0.7, mislead: float = 0.15) -> ReplyChannel:
    return ReplyChannel(rho, mislead, name=f"mistaken(rho={rho},mu={mislead})")


def impatient(rho: float = 0.85, decay: float = 0.5) -> ReplyChannel:
    return ReplyChannel(rho, decay=decay, name=f"impatient(rho={rho},decay={decay})")


def heterogeneous() -> MixtureChannel:
    return MixtureChannel((helpful(0.9), vague(0.3), mistaken(0.6, 0.2)), (0.5, 0.3, 0.2))


def band(rho_lo: float, rho_hi: float, mislead_lo: float = 0.0, mislead_hi: float = 0.0) -> list[ReplyChannel]:
    """Extreme points of {(rho, mu) in the box} intersected with {rho + mu <= 1}.

    When the box crosses the simplex edge, the feasible region is a pentagon whose
    extra vertices lie on rho + mu = 1. For a (theta, q)-rectangular set a linear
    objective is maximised at an extreme point, so these suffice."""
    if rho_lo > rho_hi or mislead_lo > mislead_hi or rho_lo + mislead_lo > 1 + 1e-12:
        raise ValueError("empty or invalid band")
    pts = {(r, m) for r in (rho_lo, rho_hi) for m in (mislead_lo, mislead_hi) if r + m <= 1.0 + 1e-12}
    for m in (mislead_lo, mislead_hi):          # edge vertices on rho + mu = 1
        r = 1.0 - m
        if rho_lo - 1e-12 <= r <= rho_hi + 1e-12:
            pts.add((round(r, 12), m))
    for r in (rho_lo, rho_hi):
        m = 1.0 - r
        if mislead_lo - 1e-12 <= m <= mislead_hi + 1e-12:
            pts.add((r, round(m, 12)))
    return [ReplyChannel(r, m, name=f"band({r},{m})") for r, m in sorted(pts)]
