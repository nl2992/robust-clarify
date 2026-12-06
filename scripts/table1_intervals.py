"""Paired family-bootstrap intervals for Table 1 (p70_20, sampling error alone). Reuses cell() and the seeds of sweep_sample_size.py,
so the means reproduce the stored sweep. Adds penalty-minus-always-stop and plug-in-minus-always-stop (B=2000)."""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "src"))
from precheck_round2 import boot  # noqa: E402
from precheck_round5 import TEST  # noqa: E402
from rclarify.adapters.regretbench import load  # noqa: E402
from sweep_sample_size import PROFILES, cell  # noqa: E402

tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test"); tasks = [(t, l) for t, l in tasks if len(l) >= 2]
stored = json.loads((ROOT / "data/processed/sweep_sample_size.json").read_text())
out = {}
for n in (5, 10, 50, 200, None):
    cname = "exact" if n is None else f"n={n}"
    rng = np.random.default_rng(4040 + (n or 0))
    for p in PROFILES:
        R, F = [], []
        for t, l in tasks:
            for _ in range(6): R.append(cell(t, l, p, TEST[p], n, 0.0, rng)); F.append(t.family_id)
        if p != "p70_20": continue
        chk = float(np.mean([r["plug"] for r in R])); assert abs(chk - stored[f"{cname}|p70_20"]["L_plug"]) < 1e-9, (cname, chk)
        d = lambda a, b: boot([r[a] - r[b] for r in R], F, B=2000)
        out[cname] = {"pen_minus_plug": d("pen", "plug"), "pen_minus_stop": d("pen", "stop"), "plug_minus_stop": d("plug", "stop"), "orc_minus_stop": d("orc", "stop"),
                      "L": {k: float(np.mean([r[k] for r in R])) for k in ("plug", "pen", "orc", "stop")}}
        print(cname, {k: [round(x, 4) for x in v] for k, v in out[cname].items() if k != "L"}, flush=True)
(ROOT / "data/processed/table1_intervals.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
