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


# ---------------- LLM-scored value of information (Dong et al. style) ----------------
VOI_PROMPT = """You are deciding whether a clarifying question is worth asking.

REQUEST AND CONTEXT:
{request}

CANDIDATE QUESTION: {question}

Estimate two probabilities:
- p_now: the probability that you would complete the user's request correctly if you acted NOW on your best guess.
- p_after: the probability you would complete it correctly AFTER the user gives a clear answer to the question.

Respond in JSON: {{"p_now": number between 0 and 1, "p_after": number between 0 and 1}}"""


def make_voi_agent_class(base_cls, loss: float = 10.0, cost: float = 1.0, adaptive: bool = False,
                         a0: float = 1.5, b0: float = 0.5, log: List[Dict[str, Any]] | None = None):
    """Ask only if expected net value is positive: E[s] * (p_after - p_now) * loss > cost.

    adaptive=False is nominal VoI (Dong et al.: the user is assumed to answer, E[s] = 1).
    adaptive=True multiplies by the RA-VoI posterior mean answer rate (Lemma 1), so it is the
    LLM-scored version of RA-VoI. One extra LLM call per question the base agent wants to ask."""
    log = log if log is not None else []

    class VoIAgent(base_cls):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.n_answered, self.n_null = 0, 0

        @property
        def mean_s(self) -> float:
            return (a0 + self.n_answered) / (a0 + b0 + self.n_answered + self.n_null) if adaptive else 1.0

        def _voi(self, request, question):
            try:
                r = self._call_llm_with_tracking(prompt=VOI_PROMPT.format(request=request, question=question),
                                                 interaction_type="voi_estimate",
                                                 response_model={"p_now": "number", "p_after": "number"},
                                                 max_tokens=200)
                p_now = min(max(float(r.get("p_now", 0.5)), 0.0), 1.0)
                p_after = min(max(float(r.get("p_after", 0.5)), 0.0), 1.0)
            except Exception:
                p_now, p_after = 0.5, 0.5
            return p_now, p_after

        def _reason(self, request, observations):
            reasoning, action, result = super()._reason(request, observations)
            if action != "ask_question":
                return reasoning, action, result
            p_now, p_after = self._voi(request, result)
            net = self.mean_s * (p_after - p_now) * loss - cost
            log.append({"event": "voi", "p_now": p_now, "p_after": p_after, "mean_s": self.mean_s, "net": net})
            if net > 0:
                return reasoning, action, result
            log.append({"event": "blocked"})
            return super()._reason(request + COMMIT_NOTE, observations)

        def process_clarification(self, original_request, clarification, question):
            if is_non_answer(clarification):
                self.n_null += 1
            else:
                self.n_answered += 1
            return super().process_clarification(original_request, clarification, question)

    return VoIAgent
