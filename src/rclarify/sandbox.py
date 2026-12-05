"""Phase-1 synthetic sandbox: 2**n_bits intents, yes/no attribute questions, asymmetric losses."""
from __future__ import annotations

import numpy as np

from .channels import Question
from .dp import Problem


def binary_problem(n_bits: int = 3, wrong_loss: float = 20.0, high_stakes: tuple[int, ...] = (),
                   high_loss: float = 60.0, ask_cost: float = 2.0, horizon: int = 3,
                   abstain_cost: float | None = None, cond_k: tuple[int, ...] = (),
                   cond_cost: float = 3.0, severe: float | None = None) -> Problem:
    n = 2**n_bits
    loss = np.full((n, n), wrong_loss)
    for th in high_stakes:          # getting a high-stakes intent wrong costs more
        loss[:, th] = high_loss
    np.fill_diagonal(loss, 0.0)
    qs = [Question(tuple((th >> i) & 1 for th in range(n)), ask_cost, f"bit{i}") for i in range(n_bits)]
    return Problem(loss, qs, horizon, abstain_cost, cond_k, cond_cost,
                   severe if severe is not None else (high_loss if high_stakes else np.inf))


def skewed_prior(n: int, top: float = 0.6) -> np.ndarray:
    b = np.full(n, (1.0 - top) / (n - 1))
    b[0] = top
    return b
