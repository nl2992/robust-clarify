"""Derive the first-request ground truth for ClarifyBench tasks (heuristic, conservative).

ClarifyBench ground truth is one flat call list for the whole multi-request conversation,
with no per-request split. We resolve the first request only when the data supports it:

  single_request : no follow-ups, so all calls belong to request 1.
  one_to_one     : #calls == #requests (1 + follow-ups), no turn markers; call 0 is taken as request 1
                   only with positive evidence: at least MIN_GROUNDING (0.5) of its checkable parameter
                   values appear in the first query and it is not better grounded in a later request.
                   Calls with no checkable values, or weak grounding, stay unresolved.
  unresolved     : everything else (more calls than requests, fewer, or embedded turn markers).

``grounding`` is the fraction of call 0's string/number parameter values (len >= 3) found in the
first query; None when it has no checkable values. One_to_one is an assumption validated by that
check, not a proof; a hand-audited sample is still needed before locked use.
"""
from __future__ import annotations


MIN_GROUNDING = 0.5


def _vals(call: dict) -> list[str]:
    out = []
    for k, v in (call.get("parameters") or {}).items():
        if k == "turn":
            continue
        for x in (v if isinstance(v, list) else [v]):
            if isinstance(x, (str, int, float)) and not isinstance(x, bool):
                s = str(x).strip().lower()
                if len(s) >= 3 and s not in ("true", "false"):
                    out.append(s)
    return out


def _ground(call: dict, text: str) -> float | None:
    v = _vals(call)
    return None if not v else sum(x in text.lower() for x in v) / len(v)


def _has_turn(call: dict) -> bool:
    return "turn" in call or "turn" in (call.get("parameters") or {})


def derive_first_request(j: dict) -> dict:
    gt = [c for c in (j.get("ground_truth_tool_calls") or []) if isinstance(c, dict)]
    fu = j.get("potential_follow_ups") or []
    if not gt:
        return {"status": "unresolved", "reason": "no_ground_truth", "calls": []}
    if not fu:
        return {"status": "single_request", "calls": gt, "grounding": None}
    if any(_has_turn(c) for c in gt):
        return {"status": "unresolved", "reason": "turn_markers", "calls": []}
    reqs = [j.get("user_query", "")] + list(fu)
    if len(gt) != len(reqs):
        return {"status": "unresolved", "reason": "calls_requests_mismatch", "calls": []}
    g = [_ground(gt[0], r) for r in reqs]
    if g[0] is None:
        return {"status": "unresolved", "reason": "call0_has_no_checkable_values", "calls": []}
    if max(g[1:]) > g[0]:
        return {"status": "unresolved", "reason": "call0_grounded_in_later_request", "calls": []}
    if g[0] < MIN_GROUNDING:
        return {"status": "unresolved", "reason": "call0_weakly_grounded", "calls": [], "grounding": g[0]}
    return {"status": "one_to_one", "calls": gt[:1], "grounding": g[0]}
