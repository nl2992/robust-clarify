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


class ScaffoldStub(Stub):
    def __init__(self, case):
        super().__init__(case)
        self.prompts = []

    def generate_text(self, prompt, **kw):
        self.prompts.append(prompt)
        if prompt.startswith("You are an operations-research consultant reading"):
            self.calls += 1
            return json.dumps({"missing": ["weekly capacity", "storage rules"]})
        return super().generate_text(prompt, **kw)


@pytest.mark.parametrize("kind", ["baseline", "ravoi", "cap1", "persona"])
def test_scaffold_is_shared_and_feeds_the_agent_prompt(kind):
    llm = ScaffoldStub(CASE)
    user = OrClarifyUser(CASE, llm, ReplyChannelConfig())
    res = OrClarifyAgent(llm, kind, scaffold=True).run(CASE, user)
    assert res["plan"] == ["weekly capacity", "storage rules"]
    assert llm.prompts[0].startswith("You are an operations-research consultant reading")
    agent_prompts = [p for p in llm.prompts if p.startswith("You are an operations-research consultant.")]
    assert agent_prompts and all("- weekly capacity" in p for p in agent_prompts)


def test_no_scaffold_leaves_prompts_unchanged():
    llm = ScaffoldStub(CASE)
    OrClarifyAgent(llm, "baseline").run(CASE, OrClarifyUser(CASE, llm, ReplyChannelConfig()))
    assert not any(p.startswith("You are an operations-research consultant reading") for p in llm.prompts)
    assert not any("possibly missing" in p for p in llm.prompts)


def test_summary_hit_rate_and_resolved_per_question(tmp_path, monkeypatch):
    import subprocess, sys
    from pathlib import Path
    from rclarify.envs import orclarify as oc
    repo = Path(__file__).resolve().parents[1]
    case = oc.load_cases()[0] if oc.DATA.exists() else None
    if case is None:
        pytest.skip("OR-Clarify not fetched")
    sid = case["hidden_slots"][0]["slot_id"]
    for agent_dir in ("orclarify_baseline_t", "orclarify_ravoi_tau0.6_a1.5_b0.5_t",
                      "orclarify_cap1_t", "orclarify_persona_t"):
        for cond in ("clean", "noisy"):
            d = tmp_path / agent_dir / cond
            d.mkdir(parents=True)
            ev = [{"kind": "normal", "hits": [sid]}, {"kind": "no_slot", "hits": []}]
            (d / f"{case['case_id']}.json").write_text(json.dumps(
                {"row": {}, "dialogue": [{"q": "a", "a": "b"}, {"q": "c", "a": "d"}], "events": ev}))
    out = subprocess.run([sys.executable, str(repo / "scripts" / "orclarify_summary.py"), "--suffix", "_t",
                          "--raw-root", str(tmp_path)], capture_output=True, text=True, cwd=repo)
    assert out.returncode == 0, out.stderr
    first = eval(out.stdout.strip().splitlines()[0])
    assert first["question_hit_rate"] == 0.5 and first["resolved_per_question"] == 0.5
    import shutil
    shutil.rmtree(repo / "experiments" / "orclarify_summary_t", ignore_errors=True)


from rclarify.envs.orclarify import CLOSED_NOTE, is_closed_question  # noqa: E402


def test_closed_question_classifier():
    assert is_closed_question("Is storage allowed?")
    assert is_closed_question("Should overtime cost 1.5x or 2x the normal rate?")
    assert is_closed_question("Which applies: (a) fixed, (b) variable?")
    assert not is_closed_question("What is the weekly capacity?")
    assert not is_closed_question("How many trainees can each worker train?")


class SwitchStub:
    """Agent asks an open question first, then a closed one whenever the closed note is present."""

    def __init__(self, case):
        self.case, self.calls, self.prompts = case, 0, []

    def generate_text(self, prompt, **_):
        self.calls += 1
        self.prompts.append(prompt)
        if prompt.startswith("You are an operations-research consultant."):
            if "ask a CLOSED question" in prompt:
                return json.dumps({"action": "ask", "question": "Is the weekly capacity 40 or 60 hours?"})
            return json.dumps({"action": "ask", "question": "What is the weekly capacity?"})
        if prompt.startswith("You are grading"):
            return json.dumps({"hit": ["H1"]})
        return "x"


def test_ravoi_switch_moves_to_closed_after_open_null_then_stops():
    llm = SwitchStub(CASE)
    user = OrClarifyUser(CASE, llm, ReplyChannelConfig(s=0.0))      # every reply is a non-answer
    res = OrClarifyAgent(llm, "ravoi_switch").run(CASE, user)
    qs = [d["q"] for d in res["dialogue"]]
    # open NULL -> E[s_open] = 0.6 (closed gate still 0.75) -> one closed question -> NULL -> both gates shut
    assert qs == ["What is the weekly capacity?", "Is the weekly capacity 40 or 60 hours?"]
    assert res["stop_reason"] == "gate"
    agent_prompts = [p for p in llm.prompts if p.startswith("You are an operations-research consultant.")]
    assert all("persona" in p.lower() for p in agent_prompts)          # persona-style targeting note
    assert CLOSED_NOTE.strip() in agent_prompts[1] and CLOSED_NOTE.strip() not in agent_prompts[0]


def test_ravoi_switch_with_cooperative_client_matches_open_asking():
    llm = SwitchStub(CASE)
    res = OrClarifyAgent(llm, "ravoi_switch", max_questions=3).run(CASE, OrClarifyUser(CASE, llm, ReplyChannelConfig()))
    assert all(d["q"] == "What is the weekly capacity?" for d in res["dialogue"])


def test_open_hard_client_answers_closed_but_not_open_questions():
    ch = ReplyChannelConfig(s=0.0, eta=0.0, s_closed=1.0)
    assert not ch.is_clean
    user = OrClarifyUser(CASE, SwitchStub(CASE), ch)
    assert user.answer("What is the weekly capacity?") in NULL_REPLIES
    assert user.answer("Is the weekly capacity 40 or 60 hours?") == "Capacity is 40 hours."
    assert user.status["H1"] == "resolved"


def test_s_closed_none_keeps_old_behaviour():
    assert ReplyChannelConfig(1.0, 0.0).is_clean and ReplyChannelConfig(1.0, 0.0, s_closed=None).is_clean
    a = [OrClarifyUser(CASE, SwitchStub(CASE), ReplyChannelConfig(0.5, 0.1, seed=3)).answer("Is it open?")
         for _ in range(1)]
    b = [OrClarifyUser(CASE, SwitchStub(CASE), ReplyChannelConfig(0.5, 0.1, seed=3, s_closed=None)).answer("Is it open?")
         for _ in range(1)]
    assert a == b


def test_ravoi_switch_recovers_slot_from_open_hard_client():
    llm = SwitchStub(CASE)
    user = OrClarifyUser(CASE, llm, ReplyChannelConfig(s=0.0, eta=0.0, s_closed=1.0))
    OrClarifyAgent(llm, "ravoi_switch", max_questions=3).run(CASE, user)
    assert user.status["H1"] == "resolved"


class StopAfterNullStub(SwitchStub):
    """Asks one open question, then tries to stop; only the switch re-prompt makes it ask a closed question."""

    def generate_text(self, prompt, **kw):
        if prompt.startswith("You are an operations-research consultant.") and "Consultant:" in prompt:
            self.calls += 1
            self.prompts.append(prompt)
            if "Do not stop yet" in prompt:
                return json.dumps({"action": "ask", "question": "Is the weekly capacity 40 or 60 hours?"})
            return json.dumps({"action": "ready"})
        return super().generate_text(prompt, **kw)


def test_ravoi_switch_reprompts_once_after_a_non_answer():
    llm = StopAfterNullStub(CASE)
    user = OrClarifyUser(CASE, llm, ReplyChannelConfig(s=0.0, eta=0.0, s_closed=1.0))   # open-hard extreme
    agent = OrClarifyAgent(llm, "ravoi_switch")
    res = agent.run(CASE, user)
    assert [d["q"] for d in res["dialogue"]] == ["What is the weekly capacity?", "Is the weekly capacity 40 or 60 hours?"]
    assert user.status["H1"] == "resolved"
    assert sum(e["event"] == "switch_reprompt" for e in agent.log) == 1
    assert res["stop_reason"] == "ready"


def test_other_agents_do_not_reprompt():
    for kind in ("baseline", "ravoi", "persona"):
        llm = StopAfterNullStub(CASE)
        res = OrClarifyAgent(llm, kind).run(CASE, OrClarifyUser(CASE, llm, ReplyChannelConfig(s=0.0)))
        assert len(res["dialogue"]) == 1 and not any("Do not stop yet" in p for p in llm.prompts)


def test_switch_reasks_the_same_requirement_with_plan_values():
    from rclarify.envs.orclarify import reask_note
    llm = StopAfterNullStub(CASE)
    user = OrClarifyUser(CASE, llm, ReplyChannelConfig(s=0.0, eta=0.0, s_closed=1.0))
    OrClarifyAgent(llm, "ravoi_switch").run(CASE, user)
    reprompt = [p for p in llm.prompts if "Do not stop yet" in p][0]
    assert reask_note("What is the weekly capacity?", []).strip() in reprompt
    assert "Take the candidate values" in reask_note("q", ["x"]) and "Take the candidate values" not in reask_note("q", [])
