"""Offline end-to-end smoke test of the RA-VoI gate inside ClarifyBench's real run loop.

No LLM calls: a scripted provider always wants to ask unless told to commit, and the
reply channel is set to s = 0 (every clarification reply is a non-answer).
Expected: the baseline asks until ClarifyBench's 5-clarification cap; the gated agent asks once.

    python -I scripts/smoke_clarifybench_gate.py
"""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CB = REPO / "external" / "ClarifyBench"
sys.path.insert(0, str(REPO / "src")); sys.path.insert(0, str(CB))
os.chdir(CB)
logging.disable(logging.CRITICAL)

import config as cb_config  # noqa: E402
import main as cb_main  # noqa: E402
from core.baseline_agent import ReactAgent  # noqa: E402
from llm.provider import LLMProvider  # noqa: E402
from llm.simulation import UserSimulator  # noqa: E402
from simulation.data_loader import SimulationDataLoader  # noqa: E402

from rclarify.envs.clarifybench import ReplyChannelConfig, make_channel_simulator_class  # noqa: E402
from rclarify.envs.ravoi_agent import make_gated_agent_class  # noqa: E402
from rclarify.envs.baseline_agents import (make_cap_agent_class, make_never_ask_agent_class,  # noqa: E402
                                           make_persona_agent_class)


class Scripted(LLMProvider):
    def generate_text(self, prompt, max_tokens=1000, temperature=0.7):
        return "No, that's all."

    def generate_json(self, prompt, response_model=None, max_tokens=1000, temperature=0.2):
        if "Do NOT call ask_user" in prompt:
            return {"reasoning": "commit", "tool_call": {"tool_name": "final_answer", "arguments": {"answer": "done"}}}
        if "question" in (response_model or {}) and "tool_call" not in (response_model or {}):
            return {"question": "Which one?"}
        return {"reasoning": "need info", "tool_call": {"tool_name": "ask_user", "arguments": {"question": "Which one?"}}}


def main():
    loader = SimulationDataLoader(str(CB / "ClarifyBench" / "ClarifyBench_A"))
    fp = sorted(loader.list_simulation_files())[1]
    data = loader.load_simulation_data(fp)
    plugin = cb_main.determine_plugin_from_simulation_data(data)
    cb_main.logger = logging.getLogger("clarifybench")
    llm = Scripted()
    cb_main.initialize_llm_provider = lambda _cfg: llm
    out = {}
    for name in ("baseline", "ravoi", "persona", "cap1", "never"):
        events, gate = [], []
        cb_main.UserSimulator = make_channel_simulator_class(UserSimulator, llm, ReplyChannelConfig(0.0, 0.0, 0), events)
        cls = {"baseline": ReactAgent, "ravoi": make_gated_agent_class(ReactAgent, 1.5, 0.5, 0.6, gate),
               "persona": make_persona_agent_class(ReactAgent, gate), "cap1": make_cap_agent_class(ReactAgent, 1, gate),
               "never": make_never_ask_agent_class(ReactAgent, gate)}[name]
        pm, reg, _ = cb_main.initialize_components(plugin, data)
        res = cb_main.run_simulation(data, pm, reg, llm, cb_config.SIMULATION_CONFIG, agent_class=cls)
        n_req = 1 + len(data.get("follow_ups", data.get("potential_follow_ups", [])) or [])
        out[name] = {"questions": len(res["questions"]), "requests": n_req, "nulls": sum(e["kind"] == "null" for e in events),
                     "gate": [g["event"] for g in gate]}
        print(name, out[name])
    assert out["ravoi"]["questions"] < out["baseline"]["questions"]
    assert out["ravoi"]["questions"] == 1, "one non-answer should close the gate for the whole task"
    assert out["cap1"]["questions"] == 1 and out["never"]["questions"] == 0
    print("OK")


if __name__ == "__main__":
    main()
