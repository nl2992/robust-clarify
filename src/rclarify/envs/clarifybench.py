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

    @property
    def is_clean(self) -> bool:
        return self.s >= 1.0 and self.eta <= 0.0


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
                reply = self._rng.choice(NULL_REPLIES)
                events.append({"kind": "null", "question": question, "reply": reply})
                return reply
            if self._rng.random() < channel.eta:
                reply = self._misleading_reply(question)
                events.append({"kind": "wrong", "question": question, "reply": reply})
                return reply
            reply = super().get_response_to_question(question)
            events.append({"kind": "normal", "question": question, "reply": reply})
            return reply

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
