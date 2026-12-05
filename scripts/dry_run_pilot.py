"""Dry run of the 2,160-call pilot: enumerate every planned call, make no model call.

    python scripts/dry_run_pilot.py [--config configs/pilot_v1.yaml]
Fails (exit 1) if the plan exceeds the hard cap, a pilot file is unsupported, or a family
appears twice.  Writes data/processed/pilot_dry_run.json.
"""
import argparse
import json
from pathlib import Path

import yaml

from rclarify.audit import audit_task
from rclarify.ledger import plan
from rclarify.splits import load_records

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "configs" / "pilot_v1.yaml"))
    a = ap.parse_args()
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    totals = plan(cfg)                                       # raises if arithmetic or cap is violated
    man = json.loads((ROOT / "data/processed/clarifybench_split_manifest.json").read_text(encoding="utf-8"))
    tools = json.loads((ROOT / "data/processed/clarifybench_tools.json").read_text(encoding="utf-8"))
    recs = {r["file_id"]: r["data"] for r in load_records(ROOT / "external/ClarifyBench/ClarifyBench")[0]}
    pilot = {f: v for f, v in man["families"].items() if v.get("split") == "pilot"}
    assert man["seed"] == cfg["seed"], "manifest seed differs from config seed"
    assert len(pilot) == cfg["task_count_target"], "pilot size differs from task_count_target"
    audits = {v["pilot_file"]: audit_task(recs[v["pilot_file"]], tools) for v in pilot.values()}
    problems = {v["pilot_file"]: audit_task(recs[v["pilot_file"]], tools)["flags"] for v in pilot.values()
                if not audit_task(recs[v["pilot_file"]], tools)["supported"]}
    if problems:
        raise SystemExit(f"unsupported pilot files: {problems}")
    models = cfg["model_revisions"]
    inf = cfg["inference"]
    rows = []
    for fam, v in sorted(pilot.items()):
        for m in range(cfg["model_families_target"]):
            rows.append({"family": fam, "file": v["pilot_file"], "stratum": v["pilot_stratum"], "model_slot": m,
                         "initial": 1, "forecast": cfg["max_question_candidates"],
                         "continuation": cfg["max_question_candidates"] * cfg["max_semantic_replies_per_question"]})
    n_agent = sum(r["initial"] + r["forecast"] + r["continuation"] for r in rows)
    blockers = {
        "first_request_boundary_unresolved": sorted(f for f, a in audits.items() if a["first_request_boundary"] == "unresolved"),
        "upstream_state_init_skipped_vehicle": sorted(f for f, a in audits.items() if not a["execution_state_valid"]),
    }
    out = {"config": a.config, "seed": cfg["seed"], "ledger": totals, "agent_side_calls": n_agent,
           "output_ceilings": {k: inf[k] for k in inf if k.endswith("output_ceiling")},
           "max_retries": "infrastructure errors only; budget headroom " + str(totals["retry_headroom"]),
           "readiness": "NOT_READY",  # stays so while model_revisions, infeasible-task loss, parsing calls, channels and radius grid are unresolved
           "blockers": blockers,
           "decisions": {"terminal_loss": "uniform defer 0.25 in all strata; defer=0 for infeasible reverted 2026-12-03 because ClarifyBench-I ground truth is the corrected executed call"}, "rows": rows,
           "supported_means": "ground-truth tool names exist upstream; NOT that the task fits <=8 hypotheses/actions, <=3 questions, <=4 replies",
           "unresolved_before_freeze": {"model_revisions": models,
                                                                                "reply_parsing_calls": "not in ledger; add if parsing uses a model call", "question_dependent_channel":
                                        cfg["channels"]["question_dependent"],
                                        "independent_generator": cfg["channels"]["independent_generator"],
                                        "radius_multiplier_grid": cfg["uncertainty"]["radius_multiplier_grid"]},
           "pilot_by_stratum": {s: sum(r["stratum"] == s and r["model_slot"] == 0 for r in rows) for s in
                                ("explicit", "ambiguous", "infeasible")},
           "destination": "experiments/pilot_v1/", "paid_api_authorized": inf["paid_api_spend_authorized_by_this_config"]}
    (ROOT / "data/processed/pilot_dry_run.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("ledger", "agent_side_calls", "pilot_by_stratum", "paid_api_authorized", "readiness")}))
    print({k: len(v) for k, v in blockers.items()})
    print("UNRESOLVED:", list(out["unresolved_before_freeze"]))
