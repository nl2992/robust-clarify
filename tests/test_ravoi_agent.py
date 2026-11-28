from rclarify.envs.clarifybench import NULL_REPLIES
from rclarify.envs.ravoi_agent import is_non_answer, make_gated_agent_class


def test_reader_catches_channel_nulls_and_passes_answers():
    assert all(is_non_answer(r) for r in NULL_REPLIES)
    for ans in ["The file is report_q3.csv", "Use the EUR account please", "Yes, send it to Alice."]:
        assert not is_non_answer(ans)


class FakeReact:
    """Stand-in for ClarifyBench's ReactAgent: always wants to ask unless told to commit."""

    def __init__(self, *a, **k):
        self.prompts = []

    def _reason(self, request, observations):
        self.prompts.append(request)
        if "Do NOT call ask_user" in request:
            return "commit", "tool_call", "CALL"
        return "ask", "ask_question", "Which file?"

    def process_clarification(self, original_request, clarification, question):
        return original_request + " | " + clarification


def test_gate_closes_after_one_null_and_reopens_after_answer():
    log = []
    ag = make_gated_agent_class(FakeReact, a0=1.5, b0=0.5, tau=0.6, log=log)()
    assert ag._reason("r", [])[1] == "ask_question"          # E[s] = 0.75 > 0.6
    ag.process_clarification("r", NULL_REPLIES[0], "Which file?")
    assert abs(ag.mean_s - 0.5) < 1e-12
    assert ag._reason("r", [])[1] == "tool_call"             # blocked -> commit
    ag.process_clarification("r", "report.csv", "Which file?")
    assert ag._reason("r", [])[1] == "ask_question"          # 2.5 / 4 = 0.625 > 0.6
    assert [e["event"] for e in log] == ["ask", "reply", "blocked", "reply", "ask"]
