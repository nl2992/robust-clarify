"""Strict public/private split for the controlled one-question track.

Policies receive only ``PublicTask`` (and ``PublicReply`` after asking). Everything the
evaluator knows and the agent must not (true intent, persona, true channel, whether a
reply was mistaken) lives in ``PrivateTruth`` / ``ReplyRecord``. ``guard_policy_input``
rejects any object that carries private types or private-looking field names.
"""
from __future__ import annotations

import dataclasses
import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import numpy as np

from .channels import Question
from .one_step import check_belief, check_loss

MAX_STATES = 8
MAX_ACTIONS = 8
MAX_QUESTIONS = 3
MAX_REPLIES = 4

FORBIDDEN_KEYS = frozenset({
    "true_theta", "theta_star", "user_intent", "intent", "persona", "persona_id", "true_channel",
    "channel_name", "noise_rate", "true_noise_rate", "ground_truth", "gold", "reply_status",
    "status", "mistaken", "private", "label", "labels_private", "simulator_probs",
})


class ReplyStatus(str, Enum):
    TRUTHFUL = "truthful"
    NONRESPONSE = "nonresponse"
    MISTAKEN = "mistaken"          # wrong value, emitted as an ordinary reply
    PARSE_FAILURE = "parse_failure"


@dataclass(frozen=True)
class PublicQuestion:
    text: str
    answer_values: tuple[str, ...]          # at most MAX_REPLIES semantic values
    cost: float = 0.05

    def __post_init__(self):
        if not 1 <= len(self.answer_values) <= MAX_REPLIES:
            raise ValueError(f"need 1..{MAX_REPLIES} reply values")
        if self.cost < 0 or not np.isfinite(self.cost):
            raise ValueError("cost must be finite and nonnegative")


@dataclass(frozen=True)
class PublicTask:
    task_id: str
    family_id: str                          # split unit; related variants share it
    stratum: str                            # explicit | ambiguous | infeasible
    query: str
    actions: tuple[str, ...]                # executable choices
    hypotheses: tuple[str, ...]             # public intent states
    prior: tuple[float, ...]
    loss: tuple[tuple[float, ...], ...]     # (actions + defer) x hypotheses; last row is defer
    questions: tuple[PublicQuestion, ...]

    def __post_init__(self):
        na, nh = len(self.actions), len(self.hypotheses)
        if not (1 <= na <= MAX_ACTIONS and 1 <= nh <= MAX_STATES):
            raise ValueError("too many actions or hypotheses")
        if len(self.questions) > MAX_QUESTIONS:
            raise ValueError("too many questions")
        if self.stratum not in {"explicit", "ambiguous", "infeasible"}:
            raise ValueError("unknown stratum")
        check_belief(self.prior)
        L = check_loss(self.loss)
        if L.shape != (na + 1, nh):
            raise ValueError("loss must be (actions + defer) x hypotheses")
        if np.any(L > 1.0 + 1e-12):
            raise ValueError("terminal loss must lie in [0, 1]")

    @property
    def defer_action(self) -> int:
        return len(self.actions)

    def loss_matrix(self) -> np.ndarray:
        return np.asarray(self.loss, float)

    def question_objects(self) -> list[Question]:
        """Label structure is hidden from policies in the real pipeline; this helper is for
        the evaluator/mock providers only and is therefore not part of PublicQuestion."""
        raise NotImplementedError("labels are evaluator-side; see PrivateTruth.question_labels")


@dataclass(frozen=True)
class PrivateTruth:
    task_id: str
    true_theta: int
    persona: str
    true_channels: tuple[Any, ...]          # per-question true K (n_theta x (n_values + 1))
    question_labels: tuple[tuple[int, ...], ...]   # truthful value index per hypothesis, per question


@dataclass(frozen=True)
class PublicReply:
    """What the policy sees: a value index, or None for nonresponse. No status tag."""
    question: int
    value: int | None


@dataclass(frozen=True)
class ReplyRecord:
    """Evaluator-side log of a reply, with the semantic status the agent never sees."""
    public: PublicReply
    status: ReplyStatus


@dataclass(frozen=True)
class Outcome:
    task_id: str
    policy: str
    action: int | None                      # terminal action index, None if the policy failed
    deferred: bool
    success: bool
    n_questions: int
    failure: str | None = None              # infrastructure/parse failure; counted as loss 1
    loss: float = field(default=0.0)


def draw_reply(task: PublicTask, truth: PrivateTruth, q: int, *, profile: str, repeat: int,
               seed: int = 20261203) -> ReplyRecord:
    """Common random numbers: the draw depends only on (seed, task, question, profile, repeat),
    never on policy order."""
    key = f"{seed}|{truth.task_id}|{q}|{profile}|{repeat}".encode()
    u = int.from_bytes(hashlib.sha256(key).digest()[:8], "big") / 2**64
    row = np.asarray(truth.true_channels[q], float)[truth.true_theta]
    y = int(np.searchsorted(np.cumsum(row), u, side="right").clip(0, len(row) - 1))
    null = len(row) - 1
    if y == null:
        return ReplyRecord(PublicReply(q, None), ReplyStatus.NONRESPONSE)
    truthful = truth.question_labels[q][truth.true_theta]
    return ReplyRecord(PublicReply(q, y), ReplyStatus.TRUTHFUL if y == truthful else ReplyStatus.MISTAKEN)


def terminal_loss(task: PublicTask, truth: PrivateTruth, action: int) -> float:
    return float(task.loss[action][truth.true_theta])


def guard_policy_input(obj: Any, _path: str = "root") -> None:
    """Raise if ``obj`` contains private types or private-looking field/key names."""
    if isinstance(obj, (PrivateTruth, ReplyRecord)):
        raise ValueError(f"private object reached policy input at {_path}")
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        for f in dataclasses.fields(obj):
            if f.name.lower() in FORBIDDEN_KEYS:
                raise ValueError(f"forbidden field {f.name!r} at {_path}")
            guard_policy_input(getattr(obj, f.name), f"{_path}.{f.name}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in FORBIDDEN_KEYS:
                raise ValueError(f"forbidden key {k!r} at {_path}")
            guard_policy_input(v, f"{_path}[{k!r}]")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            guard_policy_input(v, f"{_path}[{i}]")
