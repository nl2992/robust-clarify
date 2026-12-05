"""Round 8 (CPU, synthetic): FROZEN controllers (penalty 0.02, TV m=0.1 / 0.25 from the round-5/7 dev-mixture tuning), fresh seeds.
Paired family-bootstrap CIs for controller - plug-in and TV - penalty, and power for the frozen controllers at margins 0.003/0.005.
Test families only; fresh RNG seed (families are shared with rounds 5-7, so this is not a new-family holdout)."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from precheck_round2 import boot, family_bucket  # noqa: E402
from precheck_round5 import TEST, one, tint  # noqa: E402

from rclarify.adapters.regretbench import load  # noqa: E402

KEYS = {"pen": "fp_0.02", "tv01": "fr_0.1", "tv025": "fr_0.25"}
PROFILES = ["truthful", "erasure_25", "p70_20", "p50_30", "p90_05", "p40_40"]
f = lambda t: f"{t[0]:+.4f}[{t[1]:+.4f},{t[2]:+.4f}]"

if __name__ == "__main__":
    tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test")
    k = 2; res = {}
    for n_train in (10, 50):
        rng = np.random.default_rng(777 + n_train)
        R = {p: [] for p in PROFILES}; F = {p: [] for p in PROFILES}
        for task, labels in tasks:
            if len(labels) < k or family_bucket(task.family_id) == 0:
                continue
            for _ in range(4):
                for p in PROFILES:
                    R[p].append(one(task, labels, k, n_train, p, TEST[p], rng)); F[p].append(task.family_id)
        print(f"\n== n_train={n_train}")
        cell = {}
        for p in PROFILES:
            d = lambda a, b: boot([r[a] - r[b] for r in R[p]], F[p], B=800)
            row = {nm: d(key, "plugin") for nm, key in KEYS.items()}
            row["tv01-pen"] = d(KEYS["tv01"], KEYS["pen"]); row["tv025-pen"] = d(KEYS["tv025"], KEYS["pen"])
            cell[p] = row
            print(f"  {p:10s} " + "  ".join(f"{nm} {f(v)}" for nm, v in row.items()))
        def fm(p, key):
            by = {}
            for r, fid in zip(R[p], F[p]):
                by.setdefault(fid, []).append(r[key] - r["plugin"])
            return {fid: float(np.mean(v)) for fid, v in by.items()}
        power = {}
        pr = np.random.default_rng(5)
        for nm, key in KEYS.items():
            ben, tru, ers = fm("p70_20", key), fm("truthful", key), fm("erasure_25", key)
            ids = sorted(set(ben) & set(tru) & set(ers))
            for m_ in (24, 36):
                for marg in (0.003, 0.005):
                    ok = 0
                    for _ in range(1500):
                        pick = pr.choice(len(ids), m_)
                        ok += (tint([-ben[ids[i]] for i in pick])[1] > marg) and (tint([tru[ids[i]] for i in pick])[2] <= 0.005) and (tint([ers[ids[i]] for i in pick])[2] <= 0.005)
                    power[f"{nm}|fam{m_}|benefit>{marg}"] = ok / 1500
        cell["power"] = power
        print("  power:", {a: round(v, 3) for a, v in power.items()})
        res[f"n={n_train}"] = cell
    (ROOT / "data/processed/precheck_round8.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
