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


# Wider reader (opt-in, reader="wide"): also catches deferrals and refusals that LLM-written
# non-answers use ("I can't check that right now", "let's come back to this later"), and
# normalises curly apostrophes, which the narrow pattern misses.
WIDE_NON_ANSWER = re.compile(
    r"\b(can'?t check|cannot check|unable to (check|say|tell|confirm)|can'?t (say|tell|confirm|decide|get into)|"
    r"come back to (this|that|it)|get back to you|circle back|(leave|skip) (that|this|it|the [a-z\- ]+) for (now|later)|"
    r"for later|hold off|not ready to (decide|say)|another time|let'?s skip)\b", re.I)


def is_non_answer(reply: str | None, wide: bool = False) -> bool:
    if reply is None:
        return True
    if wide:
        norm = reply.replace("\u2019", "'").replace("\u2018", "'")
        if is_non_answer(norm, wide=False):
            return True
        text = norm.strip()
        return bool(WIDE_NON_ANSWER.search(text)) and not (re.search(r"\d", text) or len(text.split()) > 25)
    text = reply.strip()
    if len(text) == 0:
        return True
    if not NON_ANSWER.search(text):
        return False
    # A hedge followed by real content ("I'm not sure, but it's about 40 units a day") is an answer:
    # treat replies that carry a number or run long as answers (OR-Clarify cases 027 and 072).
    return not (re.search(r"\d", text) or len(text.split()) > 25)


ETAS = (0.0, 0.05, 0.15, 0.3)
ETA_PRIOR = (0.9, 0.04, 0.03, 0.03)        # the sandbox's kappa = 0.1 shrinkage towards eta = 0


def eta_mean(n_correct: int, n_wrong: int, etas=ETAS, prior=ETA_PRIOR) -> float:
    import math
    logw = []
    for e, p in zip(etas, prior):
        lw = math.log(p) + n_correct * math.log1p(-e)
        if n_wrong:
            lw = lw + n_wrong * math.log(e) if e > 0 else -math.inf
        logw.append(lw)
    m = max(logw)
    w = [math.exp(x - m) for x in logw]
    return sum(wi * e for wi, e in zip(w, etas)) / sum(w)


def make_gated_agent_class(base_cls, a0: float = 1.5, b0: float = 0.5, tau: float = 0.6,
                           log: List[Dict[str, Any]] | None = None, use_eta: bool = False,
                           reader: str = "narrow"):
    """Subclass ClarifyBench's ReactAgent with the RA-VoI NULL gate.

    Defaults: prior mean 0.75 with strength 2 (the sandbox dev selection) and tau = 0.6,
    so one non-answer closes the gate (0.75 -> 0.5) and one answer reopens it (0.5 -> 0.625).
    """
    log = log if log is not None else []

    class RAVoIGatedAgent(base_cls):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.n_answered, self.n_null = 0, 0
            self.n_correct, self.n_wrong = 0, 0
            self._pending_answer = False          # an answer whose correctness the next tool call will reveal
            self.gate_log = log
            if use_eta and hasattr(self, "tool_executor"):
                agent, ex = self, self.tool_executor

                class _Watch:
                    def __getattr__(self, k):
                        return getattr(ex, k)

                    def execute_tool_call(self, call):
                        res = ex.execute_tool_call(call)
                        agent._on_execution(bool(getattr(res, "success", True)))
                        return res
                self.tool_executor = _Watch()

        def _on_execution(self, ok: bool):
            """Execution feedback: a tool error right after an answer counts as evidence of a wrong answer."""
            if self._pending_answer:
                if ok:
                    self.n_correct += 1
                else:
                    self.n_wrong += 1
                self._pending_answer = False
                log.append({"event": "feedback", "ok": ok, "mean_eta": self.mean_eta})

        @property
        def mean_s(self) -> float:
            return (a0 + self.n_answered) / (a0 + b0 + self.n_answered + self.n_null)

        @property
        def mean_eta(self) -> float:
            return eta_mean(self.n_correct, self.n_wrong)

        @property
        def gate_value(self) -> float:
            """E[s], discounted by the chance that a binary answer is wrong when eta is tracked
            (a wrong answer cancels a right one: informativeness ~ 1 - 2 eta). Heuristic for LLM agents;
            the exact treatment is the sandbox planner."""
            return self.mean_s * (1 - 2 * self.mean_eta) if use_eta else self.mean_s

        def _reason(self, request, observations):
            reasoning, action, result = super()._reason(request, observations)
            if action != "ask_question" or self.gate_value > tau:
                if action == "ask_question":
                    log.append({"event": "ask", "mean_s": self.mean_s})
                return reasoning, action, result
            log.append({"event": "blocked", "mean_s": self.mean_s, "question": result})
            reasoning2, action2, result2 = super()._reason(request + COMMIT_NOTE, observations)
            if action2 == "ask_question":          # the LLM insists; let it ask rather than break the loop
                log.append({"event": "ask_after_block", "mean_s": self.mean_s})
            return reasoning2, action2, result2

        def process_clarification(self, original_request, clarification, question):
            if is_non_answer(clarification, wide=(reader == "wide")):
                self.n_null += 1
            else:
                self.n_answered += 1
                self._pending_answer = True
            log.append({"event": "reply", "null": is_non_answer(clarification, wide=(reader == "wide")),
                        "mean_s": self.mean_s})
            return super().process_clarification(original_request, clarification, question)

    return RAVoIGatedAgent
