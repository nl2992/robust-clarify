"""R008 pilot: does ClarifyBench's baseline clarifying agent degrade under imperfect replies?

Runs ClarifyBench_A (first N tasks in sorted order) with the baseline ReAct agent under
  (a) clean    : the unmodified ClarifyBench user simulator
  (b) channel  : our (s, eta) reply channel wrapped around that simulator
All LLM calls go through `codex exec` (no API key on this machine): agent = gpt-6.1-sol,
user simulator = gpt-6-luna, both at low reasoning effort, cached on disk.
Conditions are interleaved per task so a budget stop still leaves paired tasks.
Metrics come from ClarifyBench's own SimulationEvaluator (the code behind evaluate.py).

    uv run python scripts/run_clarifybench_pilot.py --n 20 --max-calls 300
    uv run python scripts/run_clarifybench_pilot.py --n 20 --max-calls 300 --agent ravoi   # RA-VoI gate
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import sys
import time
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CB = REPO / "external" / "ClarifyBench"
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(CB))

from rclarify.envs.clarifybench import ReplyChannelConfig, make_channel_simulator_class  # noqa: E402
from rclarify.envs.ravoi_agent import make_gated_agent_class  # noqa: E402
from rclarify.envs.baseline_agents import (make_cap_agent_class, make_never_ask_agent_class,  # noqa: E402
                                           make_persona_agent_class, make_voi_agent_class)
from rclarify.llm.codex_provider import (CodexBudget, CodexBudgetExceeded, CodexChat,  # noqa: E402
                                         CodexUsageLimit, make_clarifybench_provider)

OUT = REPO / "experiments" / "clarifybench_pilot"
RAW = REPO / "experiments" / "results" / "clarifybench_pilot"   # gitignored full transcripts


def task_row(cond: str, task: str, result: dict, events: list) -> dict:
    ev = result.get("evaluation", {})
    cov = ev.get("coverage", {}) or {}
    cor = ev.get("correctness", {}) or {}
    exe = ev.get("execution", {}) or {}
    conv = ev.get("conversation", {}) or {}
    row = {
        "condition": cond, "task": task,
        "coverage_success": int(bool(cov.get("coverage_success", False))),
        "coverage_rate": cov.get("coverage_rate", 0.0),
        "tool_match_rate": cor.get("tool_match_rate", 0.0),
        "param_match_rate": cor.get("param_match_rate", 0.0),
        "execution_success": int(bool(exe.get("execution_success", False))),
        "success": int(bool(ev.get("success", False))),
        "exact_match": int(bool(cor.get("exact_match", False))),
        "questions": conv.get("clarification_questions", 0),
        "turns": conv.get("total_turns", 0),
        "n_null": sum(e["kind"] == "null" for e in events),
        "n_wrong": sum(e["kind"] == "wrong" for e in events),
        "n_normal": sum(e["kind"] == "normal" for e in events),
    }
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--max-calls", type=int, default=300)
    ap.add_argument("--s", type=float, default=0.5)
    ap.add_argument("--eta", type=float, default=0.1)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--agent-model", default="gpt-6.1-sol")
    ap.add_argument("--sim-model", default="gpt-6-luna")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--order", choices=["filename", "fewest-followups"], default="fewest-followups")
    ap.add_argument("--agent", choices=["baseline", "ravoi", "ravoi_eta", "voi", "ravoi_voi", "persona", "ravoi_persona", "cap1", "never"], default="baseline",
                    help="baseline = ClarifyBench ReactAgent; ravoi = RA-VoI NULL gate; persona = ClarifyAgent-style "
                         "persona prompt; cap1 = at most one question per task; never = never ask")
    ap.add_argument("--tau", type=float, default=0.6, help="RA-VoI gate threshold on E[s]")
    ap.add_argument("--a0", type=float, default=1.5)
    ap.add_argument("--b0", type=float, default=0.5)
    ap.add_argument("--terse", action="store_true", help="stress user: answers only the first detail asked (T2)")
    ap.add_argument("--null-style", choices=["canned", "llm"], default="canned",
                    help="llm = non-answers written by the simulator in its own words (E3)")
    ap.add_argument("--reader", choices=["narrow", "wide"], default="narrow",
                    help="non-answer reader for the RA-VoI gate; wide also catches LLM-written deferrals")
    ap.add_argument("--tasks", default="", help="comma-separated task ids to run instead of the first --n")
    args = ap.parse_args()
    global OUT, RAW
    if args.agent != "baseline":
        tag = (f"{args.agent}_tau{args.tau}_a{args.a0}_b{args.b0}" if args.agent.startswith("ravoi") else args.agent)
        OUT = OUT.parent / f"clarifybench_{tag}"
        RAW = RAW.parent / f"clarifybench_{tag}"
    stress = ("_terse" if args.terse else "") + ("_llmnull" if args.null_style == "llm" else "")
    # keep grid points and other backbones in their own output dirs (summaries would otherwise overwrite)
    if (args.s, args.eta) != (0.5, 0.1):
        stress += f"_s{args.s}_eta{args.eta}"
    if args.agent_model != "gpt-6.1-sol":
        stress += f"_{args.agent_model}"
    if args.reader != "narrow":
        stress += f"_{args.reader}reader"
    if stress:
        OUT = OUT.parent / (OUT.name + stress)
        RAW = RAW.parent / (RAW.name + stress)
    gate_log: list = []

    os.chdir(CB)  # ClarifyBench loads config/plugins relative to its root (read-only use)
    import main as cb_main
    from core.baseline_agent import ReactAgent
    from llm.simulation import UserSimulator
    from simulation.data_loader import SimulationDataLoader
    import config as cb_config

    logging.basicConfig(level=logging.WARNING)
    cb_main.logger = logging.getLogger("clarifybench")

    budget = CodexBudget(args.max_calls)
    agent_llm = make_clarifybench_provider(CodexChat(args.agent_model, args.effort, budget))
    sim_llm = make_clarifybench_provider(CodexChat(args.sim_model, args.effort, budget))
    cb_main.initialize_llm_provider = lambda _cfg: agent_llm

    conditions = {"clean": ReplyChannelConfig(1.0, 0.0, args.seed),
                  f"s{args.s}_eta{args.eta}": ReplyChannelConfig(args.s, args.eta, args.seed, null_style=args.null_style)}
    if args.terse:   # cooperative-but-terse user, and the same user behind the noisy channel
        conditions = {"terse": ReplyChannelConfig(1.0, 0.0, args.seed, terse=True),
                      f"terse_s{args.s}_eta{args.eta}": ReplyChannelConfig(args.s, args.eta, args.seed, terse=True,
                                                                           null_style=args.null_style)}

    loader = SimulationDataLoader(str(CB / "ClarifyBench" / "ClarifyBench_A"))
    def n_followups(fp: str) -> int:
        d = json.loads(Path(fp).read_text(encoding="utf-8"))
        return len(d.get("follow_ups", d.get("potential_follow_ups", [])) or [])

    files = [fp for fp in sorted(loader.list_simulation_files())
             if json.loads(Path(fp).read_text(encoding="utf-8")).get("ground_truth_tool_calls")]
    if args.order == "fewest-followups":   # multi-request tasks cost ~35 Codex calls each; pilot on short ones
        files = sorted(files, key=lambda fp: (n_followups(fp), Path(fp).name))
    if args.tasks:
        want = set(args.tasks.split(","))
        files = [fp for fp in files if Path(fp).stem in want]
    else:
        files = files[: args.n]
    OUT.mkdir(parents=True, exist_ok=True)
    rows, status, t0 = [], "completed", time.time()
    try:
        for i, fp in enumerate(files):
            task = Path(fp).stem
            data = loader.load_simulation_data(fp)
            plugin = cb_main.determine_plugin_from_simulation_data(data)
            for cond, ch in conditions.items():
                done = RAW / cond / f"{task}.json"
                events: list = []
                if done.exists():
                    saved = json.loads(done.read_text(encoding="utf-8"))
                    rows.append(task_row(cond, task, saved["result"], saved["channel_events"]))
                    continue
                cb_main.UserSimulator = make_channel_simulator_class(UserSimulator, sim_llm, ch, events)
                gate_log.clear()
                agent_cls = {
                    "baseline": lambda: ReactAgent,
                    "ravoi": lambda: make_gated_agent_class(ReactAgent, args.a0, args.b0, args.tau, gate_log,
                                                            reader=args.reader),
                    # persona-style targeting under the RA-VoI gate (prompt-only change on top of the gate)
                    "ravoi_persona": lambda: make_gated_agent_class(make_persona_agent_class(ReactAgent, gate_log),
                                                                    args.a0, args.b0, args.tau, gate_log,
                                                                    reader=args.reader),
                    "ravoi_eta": lambda: make_gated_agent_class(ReactAgent, args.a0, args.b0, args.tau, gate_log,
                                                                use_eta=True, reader=args.reader),
                    "persona": lambda: make_persona_agent_class(ReactAgent, gate_log),
                    "voi": lambda: make_voi_agent_class(ReactAgent, log=gate_log),
                    "ravoi_voi": lambda: make_voi_agent_class(ReactAgent, adaptive=True, a0=args.a0, b0=args.b0,
                                                              log=gate_log),
                    "cap1": lambda: make_cap_agent_class(ReactAgent, 1, gate_log),
                    "never": lambda: make_never_ask_agent_class(ReactAgent, gate_log),
                }[args.agent]()
                pm, reg, llm = cb_main.initialize_components(plugin, data)
                try:
                    result = cb_main.run_simulation(data, pm, reg, llm, cb_config.SIMULATION_CONFIG,
                                                    agent_class=agent_cls)
                except (CodexUsageLimit, CodexBudgetExceeded):
                    raise
                except Exception as e:  # keep going; record as a failed run
                    result = {"error": str(e), "traceback": traceback.format_exc(), "evaluation": {}}
                done.parent.mkdir(parents=True, exist_ok=True)
                done.write_text(json.dumps({"result": result, "channel_events": events, "gate_log": list(gate_log)}, default=str,
                                           ensure_ascii=False, indent=1), encoding="utf-8")
                rows.append(task_row(cond, task, result, events))
                print(f"[{i+1}/{len(files)}] {cond:14s} {task} cov={rows[-1]['coverage_success']} "
                      f"q={rows[-1]['questions']} calls={budget.used}", flush=True)
    except CodexUsageLimit as e:
        status = f"stopped: Codex usage limit ({e})"
    except CodexBudgetExceeded as e:
        status = f"stopped: {e}"

    # keep only tasks finished under every condition (paired comparison)
    by_task: dict = {}
    for r in rows:
        by_task.setdefault(r["task"], {})[r["condition"]] = r
    paired = [t for t, d in by_task.items() if len(d) == len(conditions)]
    with open(OUT / "per_task.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["condition"])
        w.writeheader()
        w.writerows(r for r in rows if r["task"] in paired)

    metrics = ["coverage_success", "coverage_rate", "tool_match_rate", "param_match_rate",
               "execution_success", "success", "exact_match", "questions", "turns",
               "n_null", "n_wrong", "n_normal"]
    summary = {"status": status, "n_tasks_requested": args.n, "n_tasks_paired": len(paired),
               "task_order": args.order, "paired_tasks": paired,
               "conditions": {c: vars(ch) for c, ch in conditions.items()},
               "agent": args.agent, "gate": {"tau": args.tau, "a0": args.a0, "b0": args.b0, "reader": args.reader},
               "agent_model": args.agent_model, "sim_model": args.sim_model, "effort": args.effort,
               "codex": budget.summary(), "wall_time_s": round(time.time() - t0, 1), "means": {}}
    for cond in conditions:
        rs = [by_task[t][cond] for t in paired]
        summary["means"][cond] = {m: (sum(r[m] for r in rs) / len(rs) if rs else None) for m in metrics}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
