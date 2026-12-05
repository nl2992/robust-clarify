"""Build the grouped ClarifyBench split manifest (CPU only, no model calls).

    python scripts/build_clarifybench_manifest.py [--seed 20261203]
"""
import argparse
import json
from pathlib import Path

from rclarify.audit import audit_task
from rclarify.splits import check_no_leak, load_records, manifest

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261203)
    ap.add_argument("--out", default=str(ROOT / "data" / "processed" / "clarifybench_split_manifest.json"))
    a = ap.parse_args()
    up = ROOT / "external" / "ClarifyBench" / "ClarifyBench"
    tools = json.loads((ROOT / "data" / "processed" / "clarifybench_tools.json").read_text(encoding="utf-8"))
    audits = {r["file_id"]: audit_task(r["data"], tools) for r in load_records(up)[0]}
    # Pilot files must be supported, first-request-resolved and runnable with valid initial state.
    eligible = {f for f, x in audits.items() if x["supported"] and x["execution_state_valid"]
                and x["first_request_boundary"] != "unresolved"}
    m = manifest(up, a.seed, eligible=eligible)
    m["pilot_eligible_files"] = len(eligible)
    check_no_leak(m)
    m["upstream_commit"] = "a85d4f9df1fc87d05c713fd408f8a57d72bcc348"
    Path(a.out).write_text(json.dumps(m, indent=1, sort_keys=True), encoding="utf-8")
    print({k: m[k] for k in ("n_files", "n_families", "mixed_families", "empty_files", "family_counts")})
