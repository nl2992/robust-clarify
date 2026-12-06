"""Offline: compare ClarifyBench agents on paired tasks and add a decision-cost column.

decision cost per task = (1 - coverage_success) * L + c * questions,
with L = 10 (task-failure loss) and c = 1 (cost per clarification question);
c = 0.5 and 2 are reported for sensitivity. No LLM calls.

Tasks are restricted to those finished by *every* agent under both conditions, and
the mislabelled tasks noted in notes/clarifybench_pilot.md are excluded. Results are
split by the number of follow-up requests in the task.

    uv run python scripts/clarifybench_decision_cost.py
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
EXP = REPO / "experiments"
GT = REPO / "external" / "ClarifyBench" / "ClarifyBench" / "ClarifyBench_A"
OUT = EXP / "clarifybench_summary"
AGENTS = {"baseline": "clarifybench_pilot", "cap1": "clarifybench_cap1", "persona": "clarifybench_persona",
          "ravoi": "clarifybench_ravoi_tau0.6_a1.5_b0.5"}
# added once they have results (paired tasks are the intersection over all included agents)
OPTIONAL = {"ravoi_eta": "clarifybench_ravoi_eta_tau0.6_a1.5_b0.5", "voi": "clarifybench_voi",
            "ravoi_voi": "clarifybench_ravoi_voi_tau0.6_a1.5_b0.5",
            "ravoi_persona": "clarifybench_ravoi_persona_tau0.6_a1.5_b0.5"}
ALL_AGENTS = {**AGENTS, **OPTIONAL}
MISLABELLED = {"448fca88", "64abbd0e"}
L = 10.0
C_VALUES = (0.5, 1.0, 2.0)
METRICS = ("coverage_success", "coverage_rate", "questions", "turns")


def n_followups(task: str) -> int:
    d = json.loads((GT / f"{task}.json").read_text(encoding="utf-8"))
    return len(d.get("follow_ups", d.get("potential_follow_ups", [])) or [])


def main() -> None:
    import argparse
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--suffix", default="", help="output-dir suffix of a run family, e.g. _gpt-6-luna or _terse_gpt-6-luna")
    ap.add_argument("--agents", default="", help="comma-separated subset; default = every agent with results")
    args = ap.parse_args()
    want = args.agents.split(",") if args.agents else list(ALL_AGENTS)
    agents = {a: ALL_AGENTS[a] + args.suffix for a in want
              if (EXP / (ALL_AGENTS[a] + args.suffix) / "per_task.csv").exists()}
    OUT = EXP / f"clarifybench_summary{args.suffix}"
    data = {}
    for agent, d in agents.items():
        with open(EXP / d / "per_task.csv", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                data[(agent, r["condition"], r["task"])] = r
    conds = sorted({k[1] for k in data})
    tasks = sorted({k[2] for k in data})
    paired = [t for t in tasks if t not in MISLABELLED
              and all((a, c, t) in data for a in agents for c in conds)]
    fu = {t: n_followups(t) for t in paired}
    splits = {"all": paired}
    for k in sorted(set(fu.values())):
        splits[f"{k}_followups"] = [t for t in paired if fu[t] == k]

    rows, summary = [], {"L": L, "c_values": C_VALUES, "excluded": sorted(MISLABELLED),
                         "n_paired": len(paired), "splits": {k: len(v) for k, v in splits.items()}, "table": []}
    for split, ts in splits.items():
        if not ts:
            continue
        for agent in agents:
            for cond in conds:
                rs = [data[(agent, cond, t)] for t in ts]
                row = {"split": split, "n": len(ts), "agent": agent, "condition": cond}
                for m in METRICS:
                    row[m] = round(sum(float(r[m]) for r in rs) / len(rs), 4)
                for c in C_VALUES:
                    row[f"cost_c{c:g}"] = round(sum((1 - float(r["coverage_success"])) * L + c * float(r["questions"])
                                                    for r in rs) / len(rs), 4)
                rows.append(row)
    summary["table"] = rows
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "decision_cost.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (OUT / "decision_cost.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
