"""Intention-to-evaluate scoring that keeps every assigned task.

Upstream ``evaluate.py`` skips result files containing an ``error`` key, so policy or
infrastructure failures vanish from the denominator. Here every assigned task id is scored:
a missing result, an error result, or an unparsable result is a failed completion (loss 1).
"""
from __future__ import annotations

from dataclasses import dataclass

FAIL_LOSS = 1.0


@dataclass(frozen=True)
class TaskScore:
    task_id: str
    kind: str          # success | wrong | defer | missing | error
    loss: float


def terminal_losses(stratum: str | None, defer_loss: float = 0.25) -> dict:
    """Per-stratum terminal loss. On an infeasible task deferring is the correct outcome (loss 0)
    and any executed action fails (loss 1); elsewhere defer costs ``defer_loss``."""
    if stratum == "infeasible":
        return {"defer": 0.0, "executed_success_flag_counts": False}
    return {"defer": defer_loss, "executed_success_flag_counts": True}


def score_results(assigned: list[str], results: dict[str, dict], *, defer_loss: float = 0.25,
                  question_cost: float = 0.05, strata: dict[str, str] | None = None) -> tuple[list[TaskScore], dict]:
    """``results[task_id]`` is a dict with optional keys: error, deferred, success, n_questions."""
    extra = set(results) - set(assigned)
    if extra:
        raise ValueError(f"results for unassigned tasks: {sorted(extra)[:3]}")
    out = []
    for t in assigned:
        r = results.get(t)
        nq = 0
        if r is None:
            kind, loss = "missing", FAIL_LOSS
        elif "error" in r:
            kind, loss = "error", FAIL_LOSS
        else:
            nq = int(r.get("n_questions", 0))
            tl = terminal_losses((strata or {}).get(t), defer_loss)
            if r.get("deferred"):
                kind, loss = "defer", tl["defer"]
            elif r.get("success") is True and tl["executed_success_flag_counts"]:
                kind, loss = "success", 0.0
            else:
                kind, loss = "wrong", FAIL_LOSS
        out.append(TaskScore(t, kind, loss + question_cost * nq))
    n = len(assigned)
    summary = {"n": n, **{k: sum(s.kind == k for s in out) / n for k in
                          ("success", "wrong", "defer", "missing", "error")},
               "loss": sum(s.loss for s in out) / n}
    # What the stock script would report: error and absent results never enter the denominator.
    kept = [s for s in out if s.kind not in ("error", "missing")]
    summary["always_defer_loss"] = sum(terminal_losses((strata or {}).get(t), defer_loss)["defer"]
                                       for t in assigned) / n          # trivial baseline to report beside every result
    summary["stock_view_n"] = len(kept)
    summary["stock_view_success"] = sum(s.kind == "success" for s in kept) / max(1, len(kept))
    return out, summary


def load_upstream_result(path) -> dict:
    """Map an upstream ``*_RESULT.json`` onto what ``score_results`` expects.
    ``error`` is a boolean upstream (``"error": True``); any present error key is an error.
    ``success`` is the agent's own all-requests flag, which spans follow-ups: it is NOT first-request
    scoped, so callers must not treat it as a controlled-track label."""
    import json
    from pathlib import Path
    try:
        j = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception as e:                      # unreadable output is a failure, never a skip
        return {"error": f"unreadable: {e}"}
    if "error" in j:
        return {"error": j.get("error_message", True)}
    return {"success": bool(j.get("success")), "n_questions": len(j.get("questions", []) or []),
            "scope": "all_requests"}
