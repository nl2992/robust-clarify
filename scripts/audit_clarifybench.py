"""Audit task support for the whole benchmark and the pilot sample (CPU only)."""
import json
from collections import Counter
from pathlib import Path

from rclarify.audit import audit_task
from rclarify.splits import load_records

ROOT = Path(__file__).resolve().parents[1]
tools = json.loads((ROOT / "data/processed/clarifybench_tools.json").read_text(encoding="utf-8"))
man = json.loads((ROOT / "data/processed/clarifybench_split_manifest.json").read_text(encoding="utf-8"))
recs, empty = load_records(ROOT / "external/ClarifyBench/ClarifyBench")
res = {r["file_id"]: audit_task(r["data"], tools) for r in recs}
flag_counts = Counter(f.split(":")[0] for a in res.values() for f in a["flags"])
by_letter = Counter((fid[0], a["supported"]) for fid, a in res.items())
pilot = [v["pilot_file"] for v in man["families"].values() if v.get("split") == "pilot"]
bad = {f: res[f]["flags"] for f in pilot if not res[f]["supported"]}
print("flags:", dict(flag_counts)); print("supported by letter:", dict(by_letter))
print("pilot files:", len(pilot), "unsupported:", bad)
print("pilot follow-ups (min/max):", min(res[f]["n_follow_ups"] for f in pilot), max(res[f]["n_follow_ups"] for f in pilot))
print("pilot gt calls (min/max):", min(res[f]["n_gt_calls"] for f in pilot), max(res[f]["n_gt_calls"] for f in pilot))
(ROOT / "data/processed/clarifybench_audit.json").write_text(json.dumps(res, indent=1, sort_keys=True), encoding="utf-8")
