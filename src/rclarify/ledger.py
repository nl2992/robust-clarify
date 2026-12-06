"""Pilot call ledger: enumerate planned model calls from a config and fail if they exceed the cap.

Dry-run only; no model is called. Usage: python -m rclarify.ledger configs/pilot_v1.yaml
"""
from __future__ import annotations

import sys

import yaml


def plan(cfg: dict) -> dict:
    n = cfg["task_count_target"]
    m = cfg["model_families_target"]
    q = cfg["max_question_candidates"]
    y = cfg["max_semantic_replies_per_question"]
    inf = cfg["inference"]
    calls = {"initial": n * m, "forecast": n * m * q, "continuation": n * m * q * y,
             "verbalizer": n * q * y}           # one shared verbalization bank, not per model
    total = sum(calls.values())
    expected = {"initial": inf["shared_initial_calls"], "forecast": inf["shared_forecast_calls"],
                "continuation": inf["shared_continuation_calls"], "verbalizer": inf["shared_verbalizer_calls"]}
    if calls != expected:
        raise ValueError(f"config call counts {expected} disagree with formula {calls}")
    if total != inf["planned_call_upper_bound"]:
        raise ValueError(f"total {total} != planned_call_upper_bound {inf['planned_call_upper_bound']}")
    if total > inf["hard_total_call_cap"]:
        raise ValueError(f"planned {total} exceeds hard cap {inf['hard_total_call_cap']}")
    strata = sum(cfg["task_strata_targets"].values())
    if strata != n:
        raise ValueError(f"strata sum {strata} != task_count_target {n}")
    return {**calls, "total": total, "cap": inf["hard_total_call_cap"],
            "retry_headroom": inf["hard_total_call_cap"] - total}


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        print(plan(yaml.safe_load(f)))
