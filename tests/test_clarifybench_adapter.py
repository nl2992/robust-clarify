"""Offline smoke tests for the Codex chat shim and the ClarifyBench reply-channel wrapper.

No real Codex calls: the shim's subprocess step is replaced by a stub, and the
simulator base class is a stand-in with the same interface as ClarifyBench's.
Live check (costs 2 Codex calls): RCLARIFY_LIVE_CODEX=1 uv run pytest -k live
"""
import os
from pathlib import Path

import pytest

from rclarify.envs.clarifybench import NULL_REPLIES, ReplyChannelConfig, make_channel_simulator_class
from rclarify.llm.codex_provider import CodexBudget, CodexBudgetExceeded, CodexChat


class StubChat(CodexChat):
    def _run(self, prompt: str) -> str:
        self.calls = getattr(self, "calls", 0) + 1
        return "pong" if "pong" in prompt else "ok"


def test_cache_and_budget(tmp_path: Path):
    b = CodexBudget(1)
    c = StubChat(model="m", budget=b, cache_dir=tmp_path)
    msgs = [{"role": "user", "content": "say pong"}]
    assert c.chat(msgs) == "pong"
    assert c.chat(msgs) == "pong"            # served from cache
    assert c.calls == 1 and b.used == 1 and b.cache_hits == 1
    with pytest.raises(CodexBudgetExceeded):
        c.chat([{"role": "user", "content": "something new"}])


class FakeSim:
    """Minimal stand-in for ClarifyBench's UserSimulator."""

    def __init__(self, llm_provider, ground_truth, user_intent=None):
        self.llm, self.original_query, self.user_intent = llm_provider, ground_truth["user_query"], user_intent

    def get_response_to_question(self, question):
        return "TRUE ANSWER"

    def _is_follow_up_question(self, message):
        return "anything else" in message.lower()

    def _get_current_turn_ground_truth(self):
        return "[]"


class FakeLLM:
    def generate_text(self, prompt, max_tokens=None, temperature=None):
        return "WRONG ANSWER"


def run(channel, n=400):
    events = []
    cls = make_channel_simulator_class(FakeSim, FakeLLM(), channel, events)
    sim = cls(None, {"user_query": "q"}, "intent")
    replies = [sim.get_response_to_question("Which file?") for _ in range(n)]
    return replies, events


def test_clean_channel_passes_through():
    replies, events = run(ReplyChannelConfig(1.0, 0.0))
    assert set(replies) == {"TRUE ANSWER"} and all(e["kind"] == "normal" for e in events)


def test_channel_rates_and_follow_up_passthrough():
    replies, events = run(ReplyChannelConfig(0.5, 0.2, seed=3))
    kinds = [e["kind"] for e in events]
    p_null = kinds.count("null") / len(kinds)
    p_wrong = kinds.count("wrong") / len(kinds)
    assert abs(p_null - 0.5) < 0.08 and abs(p_wrong - 0.1) < 0.05
    assert all(r in NULL_REPLIES for r, k in zip(replies, kinds) if k == "null")
    cls = make_channel_simulator_class(FakeSim, FakeLLM(), ReplyChannelConfig(0.0, 0.0), [])
    assert cls(None, {"user_query": "q"}).get_response_to_question("Anything else?") == "TRUE ANSWER"


def test_channel_is_persistent_per_task():
    a, _ = run(ReplyChannelConfig(0.5, 0.1, seed=7), n=20)
    b, _ = run(ReplyChannelConfig(0.5, 0.1, seed=7), n=20)
    assert a == b


class PromptLLM:
    def __init__(self):
        self.prompts = []

    def generate_text(self, prompt, max_tokens=None, temperature=None):
        self.prompts.append(prompt)
        return "LLM REPLY"


def test_terse_user_and_llm_non_answers():
    llm = PromptLLM()
    events = []
    cls = make_channel_simulator_class(FakeSim, llm, ReplyChannelConfig(1.0, 0.0, terse=True), events)
    sim = cls(None, {"user_query": "q"}, "intent")
    assert sim.get_response_to_question("Which file and which format?") == "LLM REPLY"
    assert events[-1]["kind"] == "terse" and "ONLY the first detail" in llm.prompts[-1]
    assert not ReplyChannelConfig(1.0, 0.0, terse=True).is_clean
    llm2, ev2 = PromptLLM(), []
    cls2 = make_channel_simulator_class(FakeSim, llm2, ReplyChannelConfig(0.0, 0.0, null_style="llm"), ev2)
    assert cls2(None, {"user_query": "q"}).get_response_to_question("Which file?") == "LLM REPLY"
    assert ev2[-1]["kind"] == "null" and "cannot answer" in llm2.prompts[-1]


@pytest.mark.skipif(os.environ.get("RCLARIFY_LIVE_CODEX") != "1", reason="live Codex call")
def test_live_codex(tmp_path: Path):
    c = CodexChat(model="gpt-6-luna", budget=CodexBudget(1), cache_dir=tmp_path)
    assert "pong" in c.chat([{"role": "user", "content": "Reply with exactly the word: pong"}]).lower()
