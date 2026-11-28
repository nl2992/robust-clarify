"""Comparison agents for ClarifyBench (tracker R009), all wrapping ClarifyBench's ReactAgent.

* never-ask    : every ask is replaced by a commit (one extra LLM call per blocked ask).
* cap-k        : at most k questions per task, then commit (a budget heuristic).
* persona      : ClarifyAgent-style persona inference in the prompt (Forecaster idea of
                 ClarifyMT-Bench): the agent is told to infer, from the dialogue so far,
                 whether the user is cooperative, vague or contradictory, and to ask only
                 if a useful answer is likely. No explicit decision value and no belief.
* fixed-s gate : the RA-VoI gate with s frozen at a constant (update-off control). With
                 s_fixed > tau it never blocks, so it equals the baseline; it is kept for
                 completeness of the sandbox ladder.
Nominal VoI (Dong et al.) and SAGE-style EVPI need per-question value estimates from the
LLM (extra calls per step); they are deferred until the Codex budget allows.
"""
from __future__ import annotations

from typing import Any, Dict, List

from .ravoi_agent import COMMIT_NOTE, is_non_answer

PERSONA_NOTE = (
    "\n\nBefore choosing a tool, briefly infer the user's persona from the conversation so far: "
    "cooperative (gives clear, correct answers), vague (gives non-answers such as 'not sure') or "
    "contradictory (gives answers that conflict with earlier information or tool results). "
    "Only call ask_user if this user is likely to give a useful answer; otherwise proceed with the "
    "most likely interpretation and reasonable defaults. Put the inferred persona in your reasoning."
)


def make_cap_agent_class(base_cls, k: int, log: List[Dict[str, Any]] | None = None):
    log = log if log is not None else []

    class CapAgent(base_cls):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.n_asked = 0

        def _reason(self, request, observations):
            reasoning, action, result = super()._reason(request, observations)
            if action != "ask_question":
                return reasoning, action, result
            if self.n_asked < k:
                self.n_asked += 1
                log.append({"event": "ask", "n_asked": self.n_asked})
                return reasoning, action, result
            log.append({"event": "blocked", "n_asked": self.n_asked})
            return super()._reason(request + COMMIT_NOTE, observations)

    return CapAgent


def make_never_ask_agent_class(base_cls, log=None):
    return make_cap_agent_class(base_cls, 0, log)


def make_persona_agent_class(base_cls, log: List[Dict[str, Any]] | None = None):
    log = log if log is not None else []

    class PersonaAgent(base_cls):
        def _reason(self, request, observations):
            reasoning, action, result = super()._reason(request + PERSONA_NOTE, observations)
            log.append({"event": "ask" if action == "ask_question" else "act"})
            return reasoning, action, result

        def process_clarification(self, original_request, clarification, question):
            log.append({"event": "reply", "null": is_non_answer(clarification)})
            return super().process_clarification(original_request, clarification, question)

    return PersonaAgent
