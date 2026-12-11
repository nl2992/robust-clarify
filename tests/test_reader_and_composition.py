"""Offline tests: the opt-in wide non-answer reader and the ravoi_persona composition (no Codex calls)."""
from rclarify.envs.baseline_agents import PERSONA_NOTE, make_persona_agent_class
from rclarify.envs.ravoi_agent import is_non_answer, make_gated_agent_class

LLM_NULLS = ["I can’t check the ticker right now, so I’ll get back to you later.",
             "Could we come back to that later?", "Let’s hold off on the purchase for now.",
             "I can’t decide on the quantity right now.", "I’ll circle back to this another time."]
ANSWERS = ["The folder is Documents.", "Use 100 shares of AAPL.", "Leave it as is for now, the file is report.txt",
           "Yes, overtime costs 1.5x."]


def test_wide_reader_catches_llm_deferrals_and_narrow_default_is_unchanged():
    assert all(is_non_answer(r, wide=True) for r in LLM_NULLS)
    assert not any(is_non_answer(r) for r in LLM_NULLS)            # narrow default: earlier results unchanged
    assert not any(is_non_answer(r, wide=True) for r in ANSWERS)
    assert is_non_answer("Hmm, I'm not sure, sorry.") and is_non_answer("Hmm, I'm not sure, sorry.", wide=True)


class FakeReact:
    """Stand-in for ClarifyBench's ReactAgent: asks once, records the request it was given."""

    def __init__(self, *a, **k):
        self.requests = []

    def _reason(self, request, observations):
        self.requests.append(request)
        return "r", "ask_question", "Which file?"

    def process_clarification(self, original_request, clarification, question):
        return original_request


def test_ravoi_persona_adds_persona_note_and_gates_on_wide_reader():
    log = []
    cls = make_gated_agent_class(make_persona_agent_class(FakeReact, log), 1.5, 0.5, 0.6, log, reader="wide")
    agent = cls()
    agent._reason("book a flight", [])
    assert PERSONA_NOTE in agent.requests[0]
    agent.process_clarification("book a flight", LLM_NULLS[1], "Which date?")
    assert agent.n_null == 1 and agent.mean_s <= 0.6
    agent._reason("book a flight", [])
    assert any(e.get("event") == "blocked" for e in log)
