"""Offline tests for the OR-Clarify adapter (no Codex calls; stub LLMs only)."""
import json
import re

import pytest

from rclarify.envs.clarifybench import NULL_REPLIES, ReplyChannelConfig
from rclarify.envs.orclarify import (DATA, NO_INFO_REPLY, SEVERITY_LOSS, OrClarifyAgent, OrClarifyUser,
                                     load_cases, score)

CASE = {
    "case_id": "toy_001",
    "public_brief": "Plan production for two products.",
    "hidden_slots": [
        {"slot_id": "H1", "severity": "P0", "semantic_hit_rule": "asks about capacity",
         "reference_acceptable_questions": ["What is the weekly capacity?"], "simulator_answer": "Capacity is 40 hours."},
        {"slot_id": "H2", "severity": "P2", "semantic_hit_rule": "asks about storage",
         "reference_acceptable_questions": ["Can we store inventory?"], "simulator_answer": "No storage is allowed."},
    ],
}


class Stub:
    """Agent: asks each reference question once, then 'ready'. Router: exact-match on reference questions."""

    def __init__(self, case, repeat_after_null=False):
        self.case, self.i, self.calls = case, 0, 0

    def generate_text(self, prompt, **_):
        self.calls += 1
        slots = self.case["hidden_slots"]
        if prompt.startswith("You are an operations-research consultant"):
            if self.i < len(slots):
                self.i += 1
                return json.dumps({"action": "ask", "question": slots[self.i - 1]["reference_acceptable_questions"][0]})
            return json.dumps({"action": "ready"})
        if prompt.startswith("You are grading"):
            q = re.search(r'Assistant\'s question:\n"(.*?)"\n\nA requirement', prompt, re.S).group(1)
            return json.dumps({"hit": [s["slot_id"] for s in slots if q in s["reference_acceptable_questions"]]})
        return "Capacity is 80 hours."


def run(channel, kind="baseline", case=CASE):
    llm = Stub(case)
    user = OrClarifyUser(case, llm, channel)
    res = OrClarifyAgent(llm, kind).run(case, user)
    return user, res, score(case, user, len(res["dialogue"]))


def test_clean_user_resolves_every_slot():
    user, res, sc = run(ReplyChannelConfig())
    assert [d["a"] for d in res["dialogue"]] == ["Capacity is 40 hours.", "No storage is allowed."]
    assert sc["resolved_all"] == 1 and sc["unresolved_loss"] == 0 and sc["decision_cost"] == 2


def test_null_user_resolves_nothing_and_costs_full_loss():
    user, res, sc = run(ReplyChannelConfig(s=0.0))
    assert all(d["a"] in NULL_REPLIES for d in res["dialogue"])
    assert set(user.status.values()) == {"asked_null"} and sc["asked_all"] == 1
    assert sc["unresolved_loss"] == SEVERITY_LOSS["P0"] + SEVERITY_LOSS["P2"]


def test_wrong_answers_corrupt_slots():
    user, res, sc = run(ReplyChannelConfig(s=1.0, eta=1.0))
    assert sc["corrupted"] == 2 and sc["resolved_rate"] == 0


def test_unrouted_question_gets_no_info_reply():
    llm = Stub(CASE)
    user = OrClarifyUser(CASE, llm, ReplyChannelConfig())
    assert user.answer("What colour is the logo?") == NO_INFO_REPLY and user.events[-1]["kind"] == "no_slot"


def test_ravoi_gate_stops_after_a_non_answer_and_cap1_after_one_question():
    _, res, _ = run(ReplyChannelConfig(s=0.0), "ravoi")
    assert len(res["dialogue"]) == 1 and res["stop_reason"] == "gate"
    _, res, _ = run(ReplyChannelConfig(), "ravoi")
    assert len(res["dialogue"]) == 2 and res["stop_reason"] == "ready"
    _, res, _ = run(ReplyChannelConfig(), "cap1")
    assert len(res["dialogue"]) == 1 and res["stop_reason"] == "cap"


@pytest.mark.skipif(not DATA.exists(), reason="OR-Clarify not fetched (scripts/fetch_data.py orclarify)")
def test_release_loads():
    cases = load_cases()
    assert len(cases) == 100 and sum(len(c["hidden_slots"]) for c in cases) == 178
    assert {s["severity"] for c in cases for s in c["hidden_slots"]} <= set(SEVERITY_LOSS)
