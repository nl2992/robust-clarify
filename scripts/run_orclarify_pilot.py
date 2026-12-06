"""OR-Clarify pilot: clarifying agents under a clean vs a noisy simulated client.

Same conventions as run_clarifybench_pilot.py: all LLM calls go through `codex exec`
(agent gpt-6.1-sol, simulator/router gpt-6-luna, low effort), cached on disk, with a hard
live-call budget that stops cleanly at the Codex usage limit. Conditions are interleaved
per case so a stop still leaves paired cases. `--dry-run` swaps in a stub LLM (no Codex
calls) to check the pipeline and count calls per case.

    uv run python scripts/run_orclarify_pilot.py --n 20 --max-calls 250 --agent ravoi
    uv run python scripts/run_orclarify_pilot.py --n 100 --dry-run
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from rclarify.envs.clarifybench import ReplyChannelConfig  # noqa: E402
from rclarify.envs.orclarify import OrClarifyAgent, OrClarifyUser, load_cases, score  # noqa: E402
from rclarify.llm.codex_provider import CodexBudget, CodexBudgetExceeded, CodexChat, CodexUsageLimit  # noqa: E402


class ChatText:
    """Minimal .generate_text adapter over CodexChat, counting calls."""

    def __init__(self, chat):
        self.chat, self.calls = chat, 0

    def generate_text(self, prompt: str, **_) -> str:
        self.calls += 1
        return self.chat.chat([{"role": "user", "content": prompt}])


class StubLLM:
    """Offline stand-in. As agent: asks one reference question per hidden slot, then 'ready'.
    As router: hits the slot whose reference question is quoted. As liar: a fixed wrong answer."""

    def __init__(self, case):
        self.case, self.calls, self.i = case, 0, 0

    def generate_text(self, prompt: str, **_) -> str:
        self.calls += 1
        slots = self.case["hidden_slots"]
        if prompt.startswith("You are an operations-research consultant reading"):
            return json.dumps({"missing": [s["name"] for s in slots]})
        if prompt.startswith("You are an operations-research consultant"):
            if self.i < len(slots):
                q = slots[self.i]["reference_acceptable_questions"][0]
                self.i += 1
                return json.dumps({"action": "ask", "question": q})
            return json.dumps({"action": "ready"})
        if prompt.startswith("You are grading"):
            q = re.search(r'Assistant\'s question:\n"(.*?)"\n\nA requirement', prompt, re.S).group(1)
            return json.dumps({"hit": [s["slot_id"] for s in slots if q in s["reference_acceptable_questions"]]})
        return "Actually the value is twice what you would expect."


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--max-calls", type=int, default=250)
    ap.add_argument("--agent", choices=["baseline", "ravoi", "cap1", "persona", "ravoi_switch"], default="baseline")
    ap.add_argument("--s", type=float, default=0.5)
    ap.add_argument("--eta", type=float, default=0.1)
    ap.add_argument("--s-closed", type=float, default=None,
                    help="answer propensity for closed questions (default: same as --s); e.g. open-hard = --s 0.3 --s-closed 0.9")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tau", type=float, default=0.6)
    ap.add_argument("--a0", type=float, default=1.5)
    ap.add_argument("--b0", type=float, default=0.5)
    ap.add_argument("--c", type=float, default=1.0)
    ap.add_argument("--agent-model", default="gpt-6.1-sol")
    ap.add_argument("--sim-model", default="gpt-6-luna")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--scaffold", action="store_true",
                    help="shared 'list the missing requirements first' planning step for every agent")
    args = ap.parse_args()

    tag = f"ravoi_tau{args.tau}_a{args.a0}_b{args.b0}" if args.agent == "ravoi" else args.agent
    # non-default models / channel get their own dirs so results never mix across backbones
    if args.s_closed is not None:
        tag += f"_sc{args.s_closed}"
    if (args.s, args.eta) != (0.5, 0.1):
        tag += f"_s{args.s}_eta{args.eta}"
    if args.agent_model != "gpt-6.1-sol":
        tag += f"_{args.agent_model}"
    if args.scaffold:
        tag += "_scaffold"
    out_dir = REPO / "experiments" / (f"orclarify_dryrun_{tag}" if args.dry_run else f"orclarify_{tag}")
    raw_dir = REPO / "experiments" / "results" / out_dir.name
    conditions = {"clean": ReplyChannelConfig(1.0, 0.0, args.seed),
                  f"s{args.s}_eta{args.eta}" + (f"_sc{args.s_closed}" if args.s_closed is not None else ""): ReplyChannelConfig(args.s, args.eta, args.seed, s_closed=args.s_closed)}

    budget = CodexBudget(args.max_calls)
    if not args.dry_run:
        agent_llm = ChatText(CodexChat(args.agent_model, args.effort, budget))
        sim_llm = ChatText(CodexChat(args.sim_model, args.effort, budget))

    cases = load_cases()[: args.n]
    rows, status, t0 = [], "completed", time.time()
    try:
        for i, case in enumerate(cases):
            for cond, ch in conditions.items():
                done = raw_dir / cond / f"{case['case_id']}.json"
                if done.exists():
                    rows.append(json.loads(done.read_text(encoding="utf-8"))["row"])
                    continue
                if args.dry_run:
                    agent_llm = sim_llm = StubLLM(case)
                a0, s0 = agent_llm.calls, sim_llm.calls
                user = OrClarifyUser(case, sim_llm, ch)
                agent = OrClarifyAgent(agent_llm, args.agent, a0=args.a0, b0=args.b0, tau=args.tau,
                                       scaffold=args.scaffold)
                res = agent.run(case, user)
                row = {"condition": cond, "case": case["case_id"], **score(case, user, len(res["dialogue"]), args.c),
                       "stop_reason": res["stop_reason"],
                       "n_null": sum(e["kind"] == "null" for e in user.events),
                       "n_wrong": sum(e["kind"] == "wrong" for e in user.events),
                       "llm_calls": (agent_llm.calls - a0) + (sim_llm.calls - s0 if sim_llm is not agent_llm else 0)}
                if not args.dry_run:
                    done.parent.mkdir(parents=True, exist_ok=True)
                    done.write_text(json.dumps({"row": row, "dialogue": res["dialogue"], "events": user.events,
                                                "plan": res.get("plan", [])},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
                rows.append(row)
                print(f"[{i+1}/{len(cases)}] {cond:14s} {case['case_id']} resolved={row['resolved_rate']:.2f} "
                      f"q={row['questions']} calls={budget.used}", flush=True)
    except CodexUsageLimit as e:
        status = f"stopped: Codex usage limit ({e})"
    except CodexBudgetExceeded as e:
        status = f"stopped: {e}"

    by = {}
    for r in rows:
        by.setdefault(r["case"], {})[r["condition"]] = r
    paired = [c for c, d in by.items() if len(d) == len(conditions)]
    out_dir.mkdir(parents=True, exist_ok=True)
    keep = [r for r in rows if r["case"] in paired]
    if keep:
        with open(out_dir / "per_case.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(keep[0].keys()))
            w.writeheader()
            w.writerows(keep)
    metrics = ["asked_all", "resolved_all", "resolved_rate", "corrupted", "questions", "unresolved_loss",
               "decision_cost", "n_null", "n_wrong", "llm_calls"]
    summary = {"status": status, "agent": args.agent, "dry_run": args.dry_run, "n_cases_paired": len(paired),
               "scaffold": args.scaffold, "models": {"agent": args.agent_model, "simulator": args.sim_model, "router": args.sim_model,
                          "reasoning_effort": args.effort},
               "conditions": {c: vars(ch) for c, ch in conditions.items()}, "c": args.c,
               "codex": budget.summary(), "wall_time_s": round(time.time() - t0, 1), "means": {}}
    for cond in conditions:
        rs = [by[c][cond] for c in paired]
        summary["means"][cond] = {m: (sum(r[m] for r in rs) / len(rs) if rs else None) for m in metrics}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("status", "n_cases_paired", "codex")} | {"means": summary["means"]},
                     indent=1))


if __name__ == "__main__":
    main()
