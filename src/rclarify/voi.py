"""One-step value of information for clarification with an imperfect response channel.

Simplest model (from the project memo): the agent's current best answer is wrong
with probability p_err, costing `loss`. Asking costs `ask_cost`; with probability
`rho` the reply resolves the ambiguity (loss -> 0), otherwise the uncertainty is
unchanged. Optional `mislead` = probability the reply is wrong and makes the agent
confidently err (error prob becomes `mislead_err`).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OneStep:
    p_err: float      # P(misunderstanding intent) if answering now
    loss: float       # loss of a wrong decision
    ask_cost: float   # cost of one clarification turn
    rho: float        # P(reply resolves ambiguity)
    mislead: float = 0.0       # P(reply is misleading)
    mislead_err: float = 1.0   # error prob after a misleading reply

    def __post_init__(self):
        if self.mislead < 0 or self.mislead > 1:
            raise ValueError("mislead must lie in [0, 1]")
        if self.rho + self.mislead > 1 + 1e-12:
            raise ValueError("rho + mislead must not exceed 1")

    def answer_cost(self) -> float:
        return self.p_err * self.loss

    def ask_value(self, rho: float | None = None) -> float:
        r = self.rho if rho is None else rho
        if r + self.mislead > 1 + 1e-12:
            raise ValueError("rho + mislead must not exceed 1")
        uninformative = 1.0 - r - self.mislead
        return self.ask_cost + self.loss * (
            uninformative * self.p_err + self.mislead * self.mislead_err
        )

    def nominal_action(self) -> str:
        return "ask" if self.ask_value() < self.answer_cost() else "answer"

    def robust_ask_value(self, rho_lo: float, rho_hi: float) -> float:
        """Worst case over a reliability band. ask_value is affine (decreasing) in rho, so the
        maximum sits at an endpoint (rho_lo when mislead is fixed); both are checked."""
        return max(self.ask_value(rho_lo), self.ask_value(rho_hi))

    def robust_action(self, rho_lo: float, rho_hi: float) -> str:
        return "ask" if self.robust_ask_value(rho_lo, rho_hi) < self.answer_cost() else "answer"


def ask_threshold_rho(p_err: float, loss: float, ask_cost: float) -> float:
    """Smallest rho at which asking beats answering (no misleading replies): rho* = c / (p_err * L)."""
    return ask_cost / (p_err * loss)
