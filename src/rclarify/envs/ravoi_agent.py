"""RA-VoI's reply-history gate as a drop-in ClarifyBench agent (tracker R009).

The gate is Corollary 1 (`notes/theory.md`) applied to an LLM agent: keep a Beta(a, b)
belief on the user's answer propensity s, update it from every clarification reply
(answered vs non-answer), and allow a question only while E[s] = a / (a + b) > tau.
When the base ReAct agent wants to ask but the gate is closed, the agent is re-prompted
once to commit (best tool call with the most likely values, or the defaults) instead of
asking. The belief persists across the task's follow-up requests, so a user who did not
answer in request 1 is asked less in request 2 (the session carry-over of R025).

LLM cost: the gate adds one call per blocked question and none otherwise. With a clean
user the gate never closes (unless the reader misfires), so every prompt matches the
baseline's and is served from the shared Codex cache.

Reader: a call-free pattern reader for non-answers. It is exact for our channel's NULL
replies but only approximate for free-form simulator replies; R011 measures it.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

NON_ANSWER = re.compile(
    r"\b(not sure|unsure|no idea|don'?t (really )?know|do not know|can'?t remember|cannot remember|"
    r"don'?t remember|don'?t recall|rather not|whatever makes sense|up to you|you (can )?decide|"
    r"just go with|doesn'?t matter|no preference|i forget|forgot)\b", re.I)

COMMIT_NOTE = ("\n\nNOTE: The user has not been able to answer clarifying questions. Do NOT call ask_user. "
               "Proceed with the most likely interpretation of the request and reasonable default values, "
               "or call final_answer if nothing more can be done.")


def is_non_answer(reply: str | None) -> bool:
    if reply is None:
        return True
    text = reply.strip()
    return len(text) == 0 or bool(NON_ANSWER.search(text))


def make_gated_agent_class(base_cls, a0: float = 1.5, b0: float = 0.5, tau: float = 0.6,
                           log: List[Dict[str, Any]] | None = None):
    """Subclass ClarifyBench's ReactAgent with the RA-VoI NULL gate.

    Defaults: prior mean 0.75 with strength 2 (the sandbox dev selection) and tau = 0.6,
    so one non-answer closes the gate (0.75 -> 0.5) and one answer reopens it (0.5 -> 0.625).
    """
    log = log if log is not None else []

    class RAVoIGatedAgent(base_cls):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.n_answered, self.n_null = 0, 0
            self.gate_log = log

        @property
        def mean_s(self) -> float:
            return (a0 + self.n_answered) / (a0 + b0 + self.n_answered + self.n_null)

        def _reason(self, request, observations):
            reasoning, action, result = super()._reason(request, observations)
            if action != "ask_question" or self.mean_s > tau:
                if action == "ask_question":
                    log.append({"event": "ask", "mean_s": self.mean_s})
                return reasoning, action, result
            log.append({"event": "blocked", "mean_s": self.mean_s, "question": result})
            reasoning2, action2, result2 = super()._reason(request + COMMIT_NOTE, observations)
            if action2 == "ask_question":          # the LLM insists; let it ask rather than break the loop
                log.append({"event": "ask_after_block", "mean_s": self.mean_s})
            return reasoning2, action2, result2

        def process_clarification(self, original_request, clarification, question):
            if is_non_answer(clarification):
                self.n_null += 1
            else:
                self.n_answered += 1
            log.append({"event": "reply", "null": is_non_answer(clarification), "mean_s": self.mean_s})
            return super().process_clarification(original_request, clarification, question)

    return RAVoIGatedAgent
