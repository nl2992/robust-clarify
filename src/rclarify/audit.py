"""Static support audit for ClarifyBench task files (no model calls)."""
from __future__ import annotations

import re

KNOWN_APIS = {"GorillaFileSystem", "TravelAPI", "TradingBot", "VehicleControlAPI", "DocumentPlugin"}


def audit_task(j: dict, tools: dict) -> dict:
    """``tools`` is data/processed/clarifybench_tools.json. Returns flags; ``supported`` means the
    ground-truth calls reference tools that the upstream plugin actually exposes."""
    api = j.get("primary_api")
    gt = j.get("ground_truth_tool_calls") or []
    raw = [c.get("tool_name") for c in gt if isinstance(c, dict)]
    names = [re.sub(r"\s*\(.*\)\s*$", "", n) if isinstance(n, str) else n for n in raw]
    flags = []
    if names != raw:
        flags.append("tool_name_annotated")                    # e.g. "count_pages (no parameters)"
    if not j.get("user_query"):
        flags.append("no_query")
    if api not in KNOWN_APIS:
        flags.append("unknown_api")
    elif not gt:
        flags.append("no_ground_truth_calls")
    else:
        unknown = sorted({n for n in names if n not in tools[api]["tools"]})
        if unknown:
            flags.append("unknown_tool:" + ",".join(unknown))
        if not tools[api]["get_plugin_by_main_py_name"]:
            flags.append("upstream_config_init_skipped")      # advisory, not blocking
    if any("turn" in c for c in gt if isinstance(c, dict)):
        flags.append("multi_turn_ground_truth")
    blocking = [f for f in flags if f in ("no_query", "unknown_api", "no_ground_truth_calls")
                or f.startswith("unknown_tool")]
    n_fu = len(j.get("potential_follow_ups") or [])
    # Ground-truth calls carry no per-request split, so with follow-ups the first-request calls
    # cannot be isolated from the data alone.
    from .first_request import derive_first_request
    fr = derive_first_request(j)
    boundary = fr["status"]
    execution_state_valid = api in KNOWN_APIS and tools.get(api, {}).get("get_plugin_by_main_py_name", False)
    return {"supported": not blocking, "first_request_boundary": boundary, "first_request_grounding": fr.get("grounding"),
            "execution_state_valid": bool(execution_state_valid), "flags": flags, "n_gt_calls": len(gt),
            "n_follow_ups": n_fu}
