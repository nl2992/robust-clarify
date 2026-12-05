"""Task-level bootstrap intervals for the human-pack forecaster comparison (Section 6.3). Resamples the 48 tasks (B=2000, seed 0), keeping each task's items together.
Usage: python scripts/analyse_pack_intervals.py Qwen2.5-3B-Instruct"""
import csv, json, sys
from pathlib import Path
import numpy as np
from scipy import stats
ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "experiments/human_reply_pack"; model = sys.argv[1]; B = 2000
F = json.loads((ROOT / f"experiments/llm_dev/pack_forecast_{model}.json").read_text(encoding="utf-8"))["items"]
H = json.loads((D / "human_channel.json").read_text(encoding="utf-8")); key = json.loads((D / "key.json").read_text(encoding="utf-8"))
unsure = {}
for p in (D / "ratings").glob("*.csv"):
    for r in csv.DictReader(open(p, encoding="utf-8")): unsure.setdefault(r["item_id"], []).append(int(r["unsure"]))
rows = []
for iid, f in F.items():
    h = H[iid]; hum = h["replies"]; s = f["samples"]
    rows.append({"task": key[iid]["task"], "mode": f["mode"], "truthful": h["truthful"], "hum": hum, "agree": len(set(hum)) == 1,
                 "dis": 1 - max(s.count(x) for x in set(s)) / len(s), "unsure": float(np.mean(unsure[iid]))})
tasks = sorted({r["task"] for r in rows}); by = {t: [r for r in rows if r["task"] == t] for t in tasks}

def metrics(R):
    A = [r for r in R if r["agree"]]
    m = {"frac_human_equal_mode": np.mean([np.mean([x == r["mode"] for x in r["hum"]]) for r in R]),
         "frac_human_equal_option0": np.mean([np.mean([x == 0 for x in r["hum"]]) for r in R]),
         "mode_eq_consensus": np.mean([r["mode"] == r["hum"][0] for r in A]),
         "consensus_eq_truthful": np.mean([r["hum"][0] == r["truthful"] for r in A]),
         "mode_eq_truthful": np.mean([r["mode"] == r["truthful"] for r in R])}
    m["mode_minus_option0"] = m["frac_human_equal_mode"] - m["frac_human_equal_option0"]
    m["mode_eq_consensus_minus_consensus_eq_truthful"] = m["mode_eq_consensus"] - m["consensus_eq_truthful"]
    for name, y in (("rho_unsure", [r["unsure"] for r in R]), ("rho_raters_disagree", [0 if r["agree"] else 1 for r in R]),
                    ("rho_human_ne_label", [float(np.mean([x != r["truthful"] for x in r["hum"]])) for r in R])):
        m[name] = stats.spearmanr([r["dis"] for r in R], y)[0]
    return {k: float(v) for k, v in m.items()}

point = metrics(rows); rng = np.random.default_rng(0); draws = []
for _ in range(B):
    pick = rng.choice(len(tasks), len(tasks)); R = [r for p in pick for r in by[tasks[p]]]
    draws.append(metrics(R))
print(model, "items", len(rows), "tasks", len(tasks), "agreed items", sum(r["agree"] for r in rows))
out = {}
for k, v in point.items():
    vals = np.array([d[k] for d in draws]); vals = vals[~np.isnan(vals)]
    lo, hi = np.percentile(vals, [2.5, 97.5]); out[k] = [v, float(lo), float(hi)]
    print(f"  {k:48s} {v:+.3f} [{lo:+.3f}, {hi:+.3f}]")
(ROOT / f"data/processed/pack_intervals_{model}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
