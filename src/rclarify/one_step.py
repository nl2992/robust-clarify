"""Controlled one-question controller (configs/pilot_v1.yaml, track controlled_one_question).

All controllers see the same belief b, loss matrix, stop actions, question menu and the SAME
fixed continuation map mu_q(y). They differ only in the reply channel used to score asking:

  plugin  : Khat (empirical centre)
  scalar  : a pooled (rho, mislead) channel built from Khat's truthful / misleading / NULL mass
  robust  : sup over a row-wise total-variation ball (or finite set) around Khat
  oracle  : the true channel (diagnostic only, never deployable)

Predicted risk of asking q:   R(q; K) = c(q) + sum_theta b(theta) sum_y K_q(y|theta) loss[mu_q(y), theta]
Stop risk:                    R_stop  = min_a sum_theta b(theta) loss[a, theta]  (deferral is a row of `loss`)
Ties go to stopping, then to the lower question index.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np

from .channels import Question, ReplyChannel
from .dp import posterior

TOL = 1e-12


def check_belief(b) -> np.ndarray:
    b = np.asarray(b, float)
    if b.ndim != 1 or np.any(b < 0) or not np.isclose(b.sum(), 1.0):
        raise ValueError("belief must be a nonnegative vector summing to 1")
    return b


def check_channel(K, n_theta: int | None = None) -> np.ndarray:
    K = np.asarray(K, float)
    if K.ndim != 2 or np.any(K < -TOL) or not np.allclose(K.sum(1), 1.0):
        raise ValueError("channel rows must be nonnegative and sum to 1")
    if n_theta is not None and K.shape[0] != n_theta:
        raise ValueError("channel rows must match number of intents")
    return K


def check_loss(loss) -> np.ndarray:
    loss = np.asarray(loss, float)
    if loss.ndim != 2 or not np.all(np.isfinite(loss)) or np.any(loss < 0):
        raise ValueError("loss must be a finite nonnegative (actions x intents) matrix")
    return loss


def stop_risk(b, loss) -> tuple[float, int]:
    """(risk, action index) of the best terminal action without asking; first index wins ties."""
    v = np.round(check_loss(loss) @ check_belief(b), 12)
    a = int(np.argmin(v))
    return float(v[a]), a


def bayes_mu(b, K_ref, loss) -> np.ndarray:
    """Fixed continuation map: after reply y take the Bayes action under the shared reference
    channel. Computed once and handed to every controller, so only question choice differs."""
    b, K_ref, loss = check_belief(b), check_channel(K_ref), check_loss(loss)
    return np.array([int(np.argmin(np.round(loss @ posterior(b, K_ref, y), 12)))
                     for y in range(K_ref.shape[1])])


def ask_risk(b, K, mu, loss, cost: float) -> float:
    """R(q, mu; K) for a single channel K (n_theta x n_reply)."""
    b, loss = check_belief(b), check_loss(loss)
    K = check_channel(K, len(b))
    if cost < 0 or not np.isfinite(cost):
        raise ValueError("cost must be finite and nonnegative")
    L = loss[np.asarray(mu), :].T            # L[theta, y] = loss[mu(y), theta]
    return float(cost + b @ (K * L).sum(1))


def tv_worst_row(khat_row: np.ndarray, L_row: np.ndarray, eps: float) -> float:
    """max_{K: TV(K, khat) <= eps} sum_y K(y) L(y): move up to eps mass from the cheapest replies
    to the most expensive reply (closed form for a linear objective on a TV ball)."""
    if eps < 0:
        raise ValueError("radius must be nonnegative")
    k = khat_row.astype(float).copy()
    top = int(np.argmax(L_row))
    move = min(eps, 1.0 - k[top])
    k[top] += move
    for y in np.argsort(L_row, kind="stable"):       # remove from lowest loss first
        if move <= 0:
            break
        if y == top:
            continue
        take = min(k[y], move)
        k[y] -= take
        move -= take
    return float(k @ L_row)


def robust_ask_risk_tv(b, Khat, mu, loss, cost: float, eps) -> float:
    """sup over row-wise TV balls (radius eps scalar or per-intent vector) of R(q, mu; K).
    With mu fixed the set is theta-rectangular, so the sup splits over rows."""
    b, loss = check_belief(b), check_loss(loss)
    Khat = check_channel(Khat, len(b))
    eps = np.broadcast_to(np.asarray(eps, float), (len(b),))
    L = loss[np.asarray(mu), :].T
    return float(cost + sum(b[t] * tv_worst_row(Khat[t], L[t], eps[t]) for t in range(len(b))))


def robust_ask_risk_set(b, channels: Sequence[np.ndarray], mu, loss, cost: float) -> float:
    """Worst case over an explicit finite set of plausible channel matrices."""
    return max(ask_risk(b, K, mu, loss, cost) for K in channels)


def scalar_channel(b, Khat, q: Question) -> np.ndarray:
    """Pool Khat into one (rho, mislead) pair, weighted by b, and expand with the question's labels."""
    b, Khat = check_belief(b), check_channel(Khat, len(q.labels))
    m = q.n_answers
    truthful = float(sum(b[t] * Khat[t, lab] for t, lab in enumerate(q.labels)))
    null = float(b @ Khat[:, m])
    rho, mis = truthful, max(0.0, 1.0 - truthful - null)
    return ReplyChannel(min(rho, 1.0 - mis), mis).matrix(q)


@dataclass(frozen=True)
class Decision:
    action: str            # "stop" or "ask"
    question: int          # chosen question index, -1 when stopping
    stop_action: int       # best terminal action without asking
    stop_risk: float
    ask_risk: float        # risk of the best question (inf if none)


def decide(b, loss, questions: Sequence[Question], risks: Sequence[float]) -> Decision:
    """Ask the best question only if its scored risk is strictly below the stop risk."""
    rs, a = stop_risk(b, loss)
    risks = list(risks)
    if len(risks) != len(questions):
        raise ValueError("one risk per question required")
    if not risks:
        return Decision("stop", -1, a, rs, float("inf"))
    qi = int(np.argmin(np.round(risks, 12)))
    if round(risks[qi], 12) < round(rs, 12):
        return Decision("ask", qi, a, rs, risks[qi])
    return Decision("stop", -1, a, rs, risks[qi])


def controller(kind: str, b, loss, questions, Khats, mu_list, *, eps=0.0, true_channels=None) -> Decision:
    """kind in {plugin, scalar, robust, oracle}. Khats/mu_list are per-question."""
    risks = []
    for i, q in enumerate(questions):
        if kind == "plugin":
            r = ask_risk(b, Khats[i], mu_list[i], loss, q.cost)
        elif kind == "scalar":
            r = ask_risk(b, scalar_channel(b, Khats[i], q), mu_list[i], loss, q.cost)
        elif kind == "robust":
            r = robust_ask_risk_tv(b, Khats[i], mu_list[i], loss, q.cost, eps)
        elif kind == "oracle":
            r = ask_risk(b, true_channels[i], mu_list[i], loss, q.cost)
        else:
            raise ValueError(f"unknown controller {kind!r}")
        risks.append(r)
    return decide(b, loss, questions, risks)


def realized_risk(d: Decision, b, loss, questions, true_channels, mu_list) -> float:
    """Expected loss of a decision when replies come from the true channels."""
    if d.action == "stop":
        return float(check_loss(loss)[d.stop_action] @ check_belief(b))
    return ask_risk(b, true_channels[d.question], mu_list[d.question], loss, questions[d.question].cost)
