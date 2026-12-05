from rclarify.envs.baseline_agents import (PERSONA_NOTE, make_cap_agent_class, make_never_ask_agent_class,
                                           make_persona_agent_class)


class FakeReact:
    def __init__(self, *a, **k):
        self.prompts = []

    def _reason(self, request, observations):
        self.prompts.append(request)
        if "Do NOT call ask_user" in request:
            return "commit", "tool_call", "CALL"
        return "ask", "ask_question", "Which file?"

    def process_clarification(self, original_request, clarification, question):
        return original_request


def test_cap_and_never():
    cap = make_cap_agent_class(FakeReact, 2)()
    assert [cap._reason("r", [])[1] for _ in range(3)] == ["ask_question", "ask_question", "tool_call"]
    assert make_never_ask_agent_class(FakeReact)()._reason("r", [])[1] == "tool_call"


def test_persona_prompt_is_added():
    ag = make_persona_agent_class(FakeReact)()
    ag._reason("r", [])
    assert ag.prompts[-1].endswith(PERSONA_NOTE)


def test_voi_agents_nominal_vs_adaptive():
    from rclarify.envs.baseline_agents import make_voi_agent_class

    class FakeVoI(FakeReact):
        def _call_llm_with_tracking(self, prompt, interaction_type, **kw):
            return {"p_now": 0.5, "p_after": 0.7}              # VoI = 0.2 * 10 = 2 > cost 1.2 at s = 1

    nom = make_voi_agent_class(FakeVoI, loss=10, cost=1.2)()
    ada = make_voi_agent_class(FakeVoI, loss=10, cost=1.2, adaptive=True)()
    for ag in (nom, ada):
        assert ag._reason("r", [])[1] == "ask_question"
        ag.process_clarification("r", "Not sure, sorry.", "q")
    assert nom._reason("r", [])[1] == "ask_question"          # nominal ignores the non-answer
    assert ada._reason("r", [])[1] == "tool_call"             # E[s] = 0.5 -> 1.0 < 1.2: commit
