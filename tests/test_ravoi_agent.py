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


def test_eta_feedback_closes_gate_after_tool_errors():
    from rclarify.envs.ravoi_agent import eta_mean

    class Res:
        def __init__(self, ok):
            self.success = ok

    class Exec:
        def __init__(self):
            self.ok = False

        def execute_tool_call(self, call):
            return Res(self.ok)

    class FakeWithExec(FakeReact):
        def __init__(self, *a, **k):
            super().__init__()
            self.tool_executor = Exec()

    assert eta_mean(0, 0) < 0.05 and eta_mean(0, 2) > eta_mean(0, 1) > eta_mean(0, 0)
    ag = make_gated_agent_class(FakeWithExec, a0=1.5, b0=0.5, tau=0.6, use_eta=True)()
    ag.process_clarification("r", "report.csv", "Which file?")     # answered: E[s] = 0.833
    assert ag._reason("r", [])[1] == "ask_question"
    ag.tool_executor.execute_tool_call("x")                        # tool error after the answer
    ag.process_clarification("r", "other.csv", "Which file?")
    ag.tool_executor.execute_tool_call("x")
    assert ag.n_wrong == 2 and ag.gate_value < 0.6
    assert ag._reason("r", [])[1] == "tool_call"                   # blocked by eta, not by s


def test_hedged_answer_with_content_is_an_answer():
    from rclarify.envs.ravoi_agent import is_non_answer
    assert is_non_answer("Hmm, I'm not sure, sorry.")
    assert not is_non_answer("I'm not sure exactly, but roughly 40 units per day should be fine.")
    assert not is_non_answer("I don't remember the exact policy wording, but every warehouse has to ship from its own region first and "
                             "overtime is allowed only on weekdays, with the planning horizon covering the whole quarter.")
