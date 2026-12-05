"""LLM reply-channel forecaster for the pilot (pilot v5). Implementation only; every model call goes through a hard-capped ledger.

For each public intent theta and shared question q the model is asked: "if the user's intent is theta, which reply would they give?".
m paraphrased, seeded samples give an empirical forecast row over (answer values + NULL), where NULL = unparseable output. The prompt
contains public information only (task query, intent descriptions, question text, answer values); it never sees labels, true channels,
personas or evaluator replies (checked by ``guard_policy_input`` on every input).
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from typing import Callable, Protocol, Sequence

import numpy as np

from .reliability import s_hat
from .schemas import PublicQuestion, PublicTask, guard_policy_input

TEMPLATES = (
    "A user asked an assistant: {query}\nSuppose the user's real intent is: {intent}\nThe assistant asks: {question}\nPossible replies: {values}\n"
    'Which reply would this user give? Answer ONLY with JSON like {{"reply": <number>}}.',
    "Request: {query}\nIf what the user really wants is: {intent}\nand the assistant then asks \"{question}\", the user answers with one of: {values}\n"
    'Give the number of the answer this user would choose. Output only {{"reply": <number>}}.',
    "Task: predict a user's answer.\nUser request: {query}\nTrue goal (known to the user): {intent}\nQuestion put to the user: {question}\nOptions: {values}\n"
    'Reply with only {{"reply": <number>}} for the option the user picks.',
    "You simulate a user. Their request was: {query}\nWhat they actually want: {intent}\nYou are asked: {question}\nChoices: {values}\n"
    'Answer in the form {{"reply": <number>}} and nothing else.',
    "Given the request \"{query}\" and the hidden goal \"{intent}\", the user is asked \"{question}\". Choices: {values}.\n"
    'Return JSON {{"reply": <number>}} with the choice they would make.',
)


class Backend(Protocol):
    name: str

    def generate(self, prompt: str, seed: int) -> str: ...


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class CallLedger:
    """Hard cap on live calls; every call is logged (role, split, task, model, prompt hash, seed, outcome)."""
    cap: int
    role: str
    split: str
    rows: list[dict] = field(default_factory=list)

    @property
    def used(self) -> int:
        return len(self.rows)

    def check(self) -> None:
        if self.used >= self.cap:
            raise BudgetExceeded(f"cap {self.cap} reached for role={self.role}")

    def log(self, **kw) -> None:
        self.rows.append({"role": self.role, "split": self.split, **kw})

    def dump(self, path) -> None:
        with open(path, "w", encoding="utf-8") as f:
            for r in self.rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")


def build_prompt(task: PublicTask, q: PublicQuestion, theta: int, template: int) -> str:
    guard_policy_input(task); guard_policy_input(q)
    vals = "; ".join(f"{i}: {v}" for i, v in enumerate(q.answer_values))
    return TEMPLATES[template % len(TEMPLATES)].format(query=task.query, intent=task.hypotheses[theta], question=q.text, values=vals)


def parse_reply(text: str, n_values: int) -> int | None:
    """Deterministic: the first JSON object with an integer 'reply' in range; otherwise None (counts as NULL)."""
    for m in re.finditer(r"\{[^{}]*\}", text or ""):
        try:
            v = json.loads(m.group(0)).get("reply")
        except (ValueError, AttributeError):
            continue
        if isinstance(v, bool):
            continue
        if isinstance(v, float) and v.is_integer():
            v = int(v)
        if isinstance(v, int) and 0 <= v < n_values:
            return v
    return None


def seed_for(task_id: str, q_index: int, theta: int, j: int, base: int = 0) -> int:
    return int(hashlib.md5(f"{base}|{task_id}|{q_index}|{theta}|{j}".encode()).hexdigest()[:8], 16)


@dataclass
class Forecast:
    K: np.ndarray                      # (n_theta x (n_values + 1)), last column = NULL
    samples: list[list[str]]           # per theta, per sample: value string or "__invalid__"
    s_hat: float
    n_invalid: int


def forecast_question(task: PublicTask, q_index: int, backend: Backend, ledger: CallLedger, m: int = 5, base_seed: int = 0) -> Forecast:
    q = task.questions[q_index]; nv = len(q.answer_values); nt = len(task.hypotheses)
    counts = np.zeros((nt, nv + 1)); samples: list[list[str]] = []
    for th in range(nt):
        row = []
        for j in range(m):
            ledger.check()
            prompt = build_prompt(task, q, th, j)
            sd = seed_for(task.task_id, q_index, th, j, base_seed)
            t0 = time.time()
            txt = backend.generate(prompt, sd)
            y = parse_reply(txt, nv)
            ledger.log(task=task.task_id, q=q_index, theta=th, sample=j, model=backend.name, seed=sd,
                       prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:12], parsed=y is not None, sec=round(time.time() - t0, 3))
            counts[th, nv if y is None else y] += 1
            row.append("__invalid__" if y is None else q.answer_values[y])
        samples.append(row)
    return Forecast(counts / m, samples, s_hat(samples, list(q.answer_values)), int(counts[:, nv].sum()))
