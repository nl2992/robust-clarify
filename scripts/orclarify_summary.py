"""Offline: OR-Clarify per-agent table from saved transcripts (no LLM calls).

Replays each saved case's reply events to recover per-slot status, then reports per agent
and condition: questions, resolved / corrupted / unresolved slots by severity (P0, P1, P2),
severity-weighted unresolved loss and decision cost (c = 1). Only cases finished by every
agent under both conditions are used (paired).

    uv run python scripts/orclarify_summary.py
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from rclarify.envs.orclarify import SEVERITY_LOSS, load_cases  # noqa: E402

RAW = REPO / "experiments" / "results"
AGENTS = {"baseline": "orclarify_baseline", "ravoi": "orclarify_ravoi_tau0.6_a1.5_b0.5",
          "cap1": "orclarify_cap1", "persona": "orclarify_persona", "ravoi_switch": "orclarify_ravoi_switch"}
C = 1.0


def replay(events):
    status = {}
    for e in events:
        hits = e.get("hits", [])
        if e["kind"] == "null":
            for h in hits:
                status.setdefault(h, "asked_null")
        elif e["kind"] == "wrong" and hits:
            if status.get(hits[0]) != "resolved":
                status[hits[0]] = "corrupted"
        elif e["kind"] in ("normal", "terse"):
            for h in (hits[:1] if e["kind"] == "terse" else hits):
                status[h] = "resolved"
    return status


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--suffix", default="", help="e.g. _gpt-6-luna for runs with a non-default agent model")
    ap.add_argument("--raw-root", default=str(RAW), help=argparse.SUPPRESS)
    ap.add_argument("--agents", default=",".join(AGENTS), help="comma-separated subset (pairing is over these)")
    args = ap.parse_args()
    use = {a: AGENTS[a] + args.suffix for a in args.agents.split(",")}
    cases = {c["case_id"]: c for c in load_cases()}
    runs = {}
    for agent, d in use.items():
        base = Path(args.raw_root) / d
        if not base.exists():
            continue
        for cond_dir in base.iterdir():
            for f in cond_dir.glob("*.json"):
                runs[(agent, cond_dir.name, f.stem)] = json.loads(f.read_text(encoding="utf-8"))
    agents = sorted({k[0] for k in runs}, key=list(AGENTS).index)
    conds = sorted({k[1] for k in runs})
    paired = sorted(c for c in cases if all((a, k, c) in runs for a in agents for k in conds))
    rows = []
    for a in agents:
        for k in conds:
            tot = {"agent": a, "condition": k, "n_cases": len(paired), "questions": 0.0, "decision_cost": 0.0,
                   "unresolved_loss": 0.0, "question_hit_rate": 0.0, "resolved_per_question": 0.0}
            n_q, n_hit_q, n_resolved = 0, 0, 0
            for sev in SEVERITY_LOSS:
                for st in ("resolved", "corrupted", "unresolved"):
                    tot[f"{sev}_{st}"] = 0
            for cid in paired:
                r = runs[(a, k, cid)]
                status = replay(r["events"])
                q = len(r["dialogue"])
                loss = 0.0
                for s in cases[cid]["hidden_slots"]:
                    st = status.get(s["slot_id"], "open")
                    bucket = st if st in ("resolved", "corrupted") else "unresolved"
                    tot[f"{s['severity']}_{bucket}"] += 1
                    if st != "resolved":
                        loss += SEVERITY_LOSS[s["severity"]]
                tot["questions"] += q
                n_q += q
                n_hit_q += sum(1 for e in r["events"] if e.get("hits"))
                n_resolved += sum(st == "resolved" for st in status.values())
                tot["unresolved_loss"] += loss
                tot["decision_cost"] += loss + C * q
            n = max(len(paired), 1)
            # targeting vs robustness: share of questions that hit a withheld requirement, and slots resolved per question
            tot["question_hit_rate"] = round(n_hit_q / n_q, 3) if n_q else None
            tot["resolved_per_question"] = round(n_resolved / n_q, 3) if n_q else None
            for m in ("questions", "unresolved_loss", "decision_cost"):
                tot[m] = round(tot[m] / n, 3)
            rows.append(tot)
    out = REPO / "experiments" / f"orclarify_summary{args.suffix}"
    out.mkdir(parents=True, exist_ok=True)
    if rows:
        with open(out / "table.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    (out / "table.json").write_text(json.dumps({"paired_cases": paired, "rows": rows}, indent=1), encoding="utf-8")
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
