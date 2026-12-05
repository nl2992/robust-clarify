import json
from pathlib import Path

from rclarify.audit import audit_task

TOOLS = {"DocumentPlugin": {"tools": ["count_pages", "rename"], "get_plugin_by_main_py_name": True},
         "VehicleControlAPI": {"tools": ["lockDoors"], "get_plugin_by_main_py_name": False}}


def task(api="DocumentPlugin", calls=({"tool_name": "rename"},), q="hi"):
    return {"user_query": q, "primary_api": api, "ground_truth_tool_calls": list(calls)}


def test_supported_and_unknown_tool():
    assert audit_task(task(), TOOLS)["supported"]
    a = audit_task(task(calls=({"tool_name": "nope"},)), TOOLS)
    assert not a["supported"] and "unknown_tool:nope" in a["flags"]


def test_annotated_tool_name_is_normalised_but_flagged():
    a = audit_task(task(calls=({"tool_name": "count_pages (no parameters)"},)), TOOLS)
    assert a["supported"] and "tool_name_annotated" in a["flags"]


def test_unknown_api_empty_gt_and_no_query_block():
    assert not audit_task(task(api="Other"), TOOLS)["supported"]
    assert not audit_task(task(calls=()), TOOLS)["supported"]
    assert not audit_task(task(q=""), TOOLS)["supported"]


def test_vehicle_config_init_flag_is_advisory():
    a = audit_task(task(api="VehicleControlAPI", calls=({"tool_name": "lockDoors"},)), TOOLS)
    assert a["supported"] and "upstream_config_init_skipped" in a["flags"]


def test_generated_pilot_dry_run_is_consistent():
    p = Path(__file__).parents[1] / "data/processed/pilot_dry_run.json"
    if not p.exists():
        return
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["agent_side_calls"] == 1728 and d["ledger"]["total"] == 2160
    assert d["paid_api_authorized"] is False


def test_first_request_boundary_and_state_flags():
    t = task()
    assert audit_task(t, TOOLS)["first_request_boundary"] == "single_request"
    t["potential_follow_ups"] = ["then do Y"]
    t["ground_truth_tool_calls"] = [{"tool_name": "rename"}, {"tool_name": "rename"}]
    assert audit_task(t, TOOLS)["first_request_boundary"] == "unresolved"       # nothing checkable: no positive evidence
    t["user_query"] = "rename the file report.pdf"
    t["ground_truth_tool_calls"] = [{"tool_name": "rename", "parameters": {"f": "report.pdf"}}, {"tool_name": "rename"}]
    assert audit_task(t, TOOLS)["first_request_boundary"] == "one_to_one"
    t["ground_truth_tool_calls"] = [{"tool_name": "rename"}, {"tool_name": "rename"}, {"tool_name": "rename"}]
    assert audit_task(t, TOOLS)["first_request_boundary"] == "unresolved"
    v = audit_task(task(api="VehicleControlAPI", calls=({"tool_name": "lockDoors"},)), TOOLS)
    assert v["execution_state_valid"] is False
    assert audit_task(task(), TOOLS)["execution_state_valid"] is True


def test_upstream_result_loader(tmp_path):
    from rclarify.scoring import load_upstream_result
    (tmp_path / "a.json").write_text('{"error": true, "error_message": "boom"}')
    (tmp_path / "b.json").write_text('{"success": true, "questions": ["q"]}')
    (tmp_path / "c.json").write_text("not json")
    assert "error" in load_upstream_result(tmp_path / "a.json")
    assert load_upstream_result(tmp_path / "b.json")["n_questions"] == 1
    assert "success" not in load_upstream_result(tmp_path / "b.json")
    assert "error" in load_upstream_result(tmp_path / "c.json")
    assert "error" in load_upstream_result(tmp_path / "missing.json")


def test_first_request_rules():
    from rclarify.first_request import derive_first_request as d
    call = lambda **p: {"tool_name": "x", "parameters": p}
    assert d({"user_query": "q", "ground_truth_tool_calls": [call(a="zzz1"), call(a="b")]})["status"] == "single_request"
    j = {"user_query": "rename report.pdf please", "potential_follow_ups": ["now delete notes.txt"],
         "ground_truth_tool_calls": [call(name="report.pdf"), call(name="notes.txt")]}
    r = d(j)
    assert r["status"] == "one_to_one" and r["calls"] == [j["ground_truth_tool_calls"][0]] and r["grounding"] == 1.0
    j2 = dict(j, ground_truth_tool_calls=[call(name="notes.txt"), call(name="report.pdf")])
    assert d(j2)["reason"] == "call0_grounded_in_later_request"
    assert d(dict(j, ground_truth_tool_calls=[call(a="x")] * 3))["reason"] == "calls_requests_mismatch"
    assert d(dict(j, ground_truth_tool_calls=[call(), call()]))["reason"] == "call0_has_no_checkable_values"
    weak = dict(j, ground_truth_tool_calls=[call(a="report.pdf", b="zzzq", c="yyyq"), call(a="notes.txt")])
    assert d(weak)["reason"] == "call0_weakly_grounded"
    marked = [call(a="b"), {"tool_name": "x", "parameters": {"turn": "2/2"}}]
    assert d(dict(j, ground_truth_tool_calls=marked))["reason"] == "turn_markers"
