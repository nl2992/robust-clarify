import json

import pytest

from rclarify.scoring import score_results
from rclarify.splits import assign_splits, build_families, check_no_leak, load_records, manifest


def write(root, letter, name, gt="g", q="q", cfg="c", fu=()):
    d = root / f"ClarifyBench_{letter}"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.json").write_text(json.dumps({
        "user_query": q, "ground_truth_tool_calls": [gt], "initial_config": {"x": cfg},
        "potential_follow_ups": list(fu)}), encoding="utf-8")


def toy(tmp_path, n=60):
    for i in range(n):
        for L in "EAI":
            write(tmp_path, L, f"{L}{i}", gt=f"g{L}{i}", q=f"q{L}{i}", cfg=f"c{L}{i}")
    return tmp_path


def test_linked_files_share_a_family(tmp_path):
    write(tmp_path, "E", "a", gt="same", q="q1", cfg="c1")
    write(tmp_path, "A", "b", gt="other", q="q2", cfg="c2", fu=["Do X"])
    write(tmp_path, "I", "c", gt="x", q="q3", cfg="c3", fu=["do   x"])   # shares follow-up with b
    write(tmp_path, "I", "d", gt="same", q="q4", cfg="c4")               # shares gt with a
    fams = build_families(load_records(tmp_path)[0])
    sizes = sorted(v["n_files"] for v in fams.values())
    assert sizes == [2, 2]
    assert all(v["mixed"] for v in fams.values())


def test_empty_files_reported(tmp_path):
    write(tmp_path, "E", "a")
    (tmp_path / "ClarifyBench_A").mkdir()
    (tmp_path / "ClarifyBench_A" / "z.json").write_text("{}")
    recs, empty = load_records(tmp_path)
    assert len(recs) == 1 and empty == ["A/z.json"]


def test_split_is_grouped_deterministic_and_pilot_sized(tmp_path):
    root = toy(tmp_path)
    m1, m2 = manifest(root, 7), manifest(root, 7)
    assert m1["file_split"] == m2["file_split"]
    check_no_leak(m1)
    assert m1["family_counts"]["pilot"] == 36
    pilot = [v for v in m1["families"].values() if v["split"] == "pilot"]
    assert {st: sum(v["pilot_stratum"] == st for v in pilot) for st in ("explicit", "ambiguous", "infeasible")}         == {"explicit": 12, "ambiguous": 12, "infeasible": 12}
    assert len({v["pilot_file"] for v in pilot}) == 36
    rest = sum(n for k, n in m1["family_counts"].items() if k != "pilot")
    assert m1["family_counts"]["test"] == pytest.approx(rest * 0.5, abs=1)
    assert manifest(root, 8)["file_split"] != m1["file_split"]


def test_leak_check_catches_split_spanning_family(tmp_path):
    m = manifest(toy(tmp_path, 20), 1)
    fam = next(iter(m["families"].values()))
    m["file_split"][fam["members"][0]] = "nonsense"
    m2 = {"families": {"f": {"members": ["a", "b"]}}, "file_split": {"a": "train", "b": "test"}}
    with pytest.raises(AssertionError):
        check_no_leak(m2)


def test_scoring_keeps_errors_and_missing_in_denominator():
    assigned = ["a", "b", "c", "d", "e"]
    results = {"a": {"success": True, "n_questions": 1}, "b": {"error": "timeout"},
               "c": {"deferred": True}, "d": {"success": False}}
    _, s = score_results(assigned, results)
    assert s["n"] == 5 and s["error"] == 0.2 and s["missing"] == 0.2
    assert s["success"] == 0.2 and s["defer"] == 0.2 and s["wrong"] == 0.2
    assert s["loss"] == pytest.approx((0.05 + 1 + 0.25 + 1 + 1) / 5)
    assert s["stock_view_n"] == 3                       # the stock script would see only a, c, d
    assert s["stock_view_success"] == pytest.approx(1 / 3)


def test_scoring_rejects_unassigned():
    with pytest.raises(ValueError):
        score_results(["a"], {"zzz": {}})


def test_infeasible_defer_is_free_and_execution_fails():
    strata = {"a": "infeasible", "b": "infeasible", "c": "ambiguous", "d": "ambiguous"}
    res = {"a": {"deferred": True}, "b": {"success": True, "n_questions": 1},   # executing an infeasible task fails
           "c": {"deferred": True}, "d": {"success": True}}
    scores, s = score_results(list(strata), res, strata=strata)
    by = {x.task_id: x for x in scores}
    assert by["a"].loss == 0.0 and by["a"].kind == "defer"
    assert by["b"].kind == "wrong" and by["b"].loss == pytest.approx(1.05)
    assert by["c"].loss == 0.25 and by["d"].loss == 0.0
    assert s["always_defer_loss"] == pytest.approx(0.125)
