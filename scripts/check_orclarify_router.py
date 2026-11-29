"""Check the OR-Clarify slot router on the dataset's own reference questions.

For a sample of hidden slots, send the slot's first `reference_acceptable_questions` entry
through OrClarifyUser.route (gpt-6-luna via Codex, cached) and record whether the target
slot is hit (recall) and whether any other slot of the same case is also hit (false hits).

    uv run python scripts/check_orclarify_router.py --k 30 --max-calls 40
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from rclarify.envs.orclarify import OrClarifyUser, load_cases  # noqa: E402
from rclarify.llm.codex_provider import CodexBudget, CodexBudgetExceeded, CodexChat, CodexUsageLimit  # noqa: E402

sys.path.insert(0, str(REPO / "scripts"))
from run_orclarify_pilot import ChatText  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=30)
    ap.add_argument("--max-calls", type=int, default=40)
    ap.add_argument("--model", default="gpt-6-luna")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    cases = load_cases()
    pairs = [(c, s) for c in cases for s in c["hidden_slots"]]
    random.Random(args.seed).shuffle(pairs)
    budget = CodexBudget(args.max_calls)
    llm = ChatText(CodexChat(args.model, "low", budget))
    rows, status = [], "completed"
    try:
        for case, slot in pairs[: args.k]:
            user = OrClarifyUser(case, llm)
            hits = user.route(slot["reference_acceptable_questions"][0])
            rows.append({"case": case["case_id"], "slot": slot["slot_id"], "n_slots": len(case["hidden_slots"]),
                         "hit": slot["slot_id"] in hits, "false_hits": len([h for h in hits if h != slot["slot_id"]])})
    except (CodexUsageLimit, CodexBudgetExceeded) as e:
        status = f"stopped: {e}"
    multi = [r for r in rows if r["n_slots"] > 1]
    out = {"status": status, "model": args.model, "n": len(rows),
           "recall": sum(r["hit"] for r in rows) / len(rows) if rows else None,
           "false_hit_rate_multi_slot_cases": (sum(r["false_hits"] > 0 for r in multi) / len(multi)) if multi else None,
           "n_multi_slot": len(multi), "codex": budget.summary(), "rows": rows}
    dest = REPO / "experiments" / "orclarify_router_check.json"
    dest.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
