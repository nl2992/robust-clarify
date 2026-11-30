"""ClarifyBench adapter: wrap its LLM user simulator with our (s, eta) reply channel.

`external/ClarifyBench` is a pristine clone and is never modified. We subclass its
``UserSimulator`` and swap the class into ``main`` at run time.

Channel (persistent per dialogue, as in ``ravoi.py``):
  * with prob 1 - s   the user gives a non-answer (NULL): evasive / "not sure";
                      no information, no LLM call;
  * with prob s*eta   the user answers confidently but *wrongly*: the simulator LLM
                      is asked for a plausible value that differs from the ground
                      truth for the asked slot ("perturbed intention");
  * otherwise         the simulator's normal reply.
"Anything else?" follow-up questions are passed through unchanged, so the channel
acts only on clarification answers.

Two stress options (expansion plan T2 / E3):
  * ``terse``: a cooperative but minimal user who answers only the FIRST detail asked in a
    multi-part question. A one-question cap cannot recover the other details.
  * ``null_style="llm"``: non-answers are written by the simulator LLM in its own words
    (e.g. "I'd have to check with my team"), instead of the canned list, to test the reader.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

NULL_REPLIES = [
    "Hmm, I'm not sure, sorry.",
    "I don't really know off the top of my head.",
    "Not sure. Can you just go with whatever makes sense?",
    "I'd rather not get into that right now.",
    "Good question... I can't remember.",
]


@dataclass(frozen=True)
class ReplyChannelConfig:
    s: float = 1.0        # answer propensity P(non-NULL)
    eta: float = 0.0      # P(wrong | answered)
    seed: int = 0
    terse: bool = False   # answer only the first detail of a multi-part question
    null_style: str = "canned"   # "canned" | "llm"
    s_closed: Optional[float] = None   # OR-Clarify only: answer propensity for closed questions (None = same as s)

    @property
    def is_clean(self) -> bool:
        return (self.s >= 1.0 and self.eta <= 0.0 and not self.terse
                and (self.s_closed is None or self.s_closed >= 1.0))


def make_channel_simulator_class(base_cls, sim_provider, channel: ReplyChannelConfig, events: List[Dict[str, Any]]):
    """Build a UserSimulator subclass that ignores the agent's provider, uses ``sim_provider``,
    and applies ``channel``. Every clarification reply is logged into ``events``."""

    class ChannelUserSimulator(base_cls):
        def __init__(self, llm_provider, ground_truth: Dict[str, Any], user_intent: Optional[str] = None):
            super().__init__(sim_provider, ground_truth, user_intent)
            task_id = str(ground_truth.get("user_query", ""))
            self._rng = random.Random(f"{channel.seed}|{task_id}")   # persistent per dialogue / task

        def get_response_to_question(self, question: str) -> Optional[str]:
            if self._is_follow_up_question(question) or channel.is_clean:
                reply = super().get_response_to_question(question)
                if not self._is_follow_up_question(question):
                    events.append({"kind": "normal", "question": question, "reply": reply})
                return reply
            u = self._rng.random()
            if u >= channel.s:
                reply = (self._llm_non_answer(question) if channel.null_style == "llm"
                         else self._rng.choice(NULL_REPLIES))
                events.append({"kind": "null", "question": question, "reply": reply})
                return reply
            if self._rng.random() < channel.eta:
                reply = self._misleading_reply(question)
                events.append({"kind": "wrong", "question": question, "reply": reply})
                return reply
            reply = self._terse_reply(question) if channel.terse else super().get_response_to_question(question)
            events.append({"kind": "terse" if channel.terse else "normal", "question": question, "reply": reply})
            return reply

        def _terse_reply(self, question: str) -> str:
            prompt = f"""
You are simulating a cooperative but very brief user who is interacting with an AI assistant.

Original query: "{self.original_query}"

User's intent for the CURRENT request: {self.user_intent}

Information needed for the CURRENT request (the TRUE values):
{self._get_current_turn_ground_truth()}

The AI assistant has asked:
"{question}"

Answer truthfully, but give ONLY the first detail the assistant asked about, in a few words.
If the question asks for several things, answer only the first one and ignore the rest.
Do not volunteer anything else. NEVER BREAK CHARACTER. Respond directly as the user would:
"""
            return self.llm.generate_text(prompt=prompt, max_tokens=200, temperature=0.4).strip()

        def _llm_non_answer(self, question: str) -> str:
            prompt = f"""
You are simulating a user who is interacting with an AI assistant and cannot answer its question right now
(you do not know, cannot check, or do not want to get into it).

Original query: "{self.original_query}"

The AI assistant has asked:
"{question}"

Reply in one natural sentence, in your own words, without giving any of the requested information.
Do not use the phrases "not sure" or "I don't know". NEVER BREAK CHARACTER. Respond directly as the user would:
"""
            return self.llm.generate_text(prompt=prompt, max_tokens=120, temperature=0.7).strip()

        def _misleading_reply(self, question: str) -> str:
            prompt = f"""
You are simulating a user who is interacting with an AI assistant, but who is mistaken about one detail.

Original query: "{self.original_query}"

User's intent for the CURRENT request: {self.user_intent}

Information needed for the CURRENT request (the TRUE values):
{self._get_current_turn_ground_truth()}

The AI assistant has asked:
"{question}"

Answer this question confidently and naturally, but give a WRONG value for exactly the
detail being asked about: a plausible alternative that differs from the true value above.
Do not hedge, do not mention that it might be wrong, and do not reveal any other information.
Be concise. NEVER BREAK CHARACTER. Respond directly as the user would:
"""
            return self.llm.generate_text(prompt=prompt, max_tokens=500, temperature=0.4).strip()

    return ChannelUserSimulator
