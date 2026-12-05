"""Round 11 (CPU, synthetic): equal-harm frontier, TV vs constant penalty. For each harm budget h, each controller family picks, on DEV families,
the config with the largest mean gain on the dev mistaken mixture {p70_20, p50_30} subject to max(dev truthful, dev erasure_25) harm <= h.
The picked configs are then evaluated on TEST families with paired family-bootstrap CIs (TV - penalty on p70_20, p50_30; harm on truthful, erasure_25)."""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from precheck_round2 import boot, family_bucket  # noqa: E402
from precheck_round5 import TEST, chan, estimate  # noqa: E402
from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk  # noqa: E402

PROFILES = ["truthful", "erasure_25", "p70_20", "p50_30"]
MS = (0.05, 0.075, 0.1, 0.15, 0.2, 0.25, 0.35, 0.5, 0.75); LAMS = (0.0025, 0.005, 0.0075, 0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.075, 0.1)
HB = (0.0005, 0.001, 0.0025)
f = lambda t: f"{t[0]:+.4f}[{t[1]:+.4f},{t[2]:+.4f}]"

def collect(tasks, n, rng, want_dev):
    D = {}
    for task, labels in tasks:
        if len(labels) < 2 or (family_bucket(task.family_id) == 0) != want_dev: continue
        loss = task.loss_matrix(); nh = len(task.hypotheses)
        for _ in range(4):
            for p in PROFILES:
                b = rng.dirichlet(np.full(nh, 2.0))
                qs = [Question(l, task.questions[i].cost, f"q{i}") for i, l in enumerate(labels[:2])]
                Kt = [chan(p, TEST[p], q) for q in qs]; Kh = [estimate(K, n, rng) for K in Kt]
                mu = [bayes_mu(b, ReplyChannel(0.8, 0.0).matrix(q), loss) for q in qs]
                real = lambda d: realized_risk(d, b, loss, qs, Kt, mu)
                est = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(2)]
                base = real(controller("plugin", b, loss, qs, Kh, mu))
                row = {f"tv{m}": real(controller("robust", b, loss, qs, Kh, mu, eps=m / np.sqrt(n))) - base for m in MS}
                row.update({f"pen{l}": real(decide(b, loss, qs, [r + l for r in est])) - base for l in LAMS})
                D.setdefault(p, []).append((task.family_id, row))
    return D

if __name__ == "__main__":
    tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test")
    out = {}
    for n in (10, 50):
        dev = collect(tasks, n, np.random.default_rng(1100 + n), True); test = collect(tasks, n, np.random.default_rng(1200 + n), False)
        mean = lambda D, p, c: float(np.mean([r[c] for _, r in D[p]]))
        print(f"\n== n_train={n}")
        for h in HB:
            pick = {}
            for fam, cfgs in (("tv", [f"tv{m}" for m in MS]), ("pen", [f"pen{l}" for l in LAMS])):
                ok = [c for c in cfgs if max(mean(dev, "truthful", c), mean(dev, "erasure_25", c)) <= h]
                pick[fam] = min(ok, key=lambda c: mean(dev, "p70_20", c) + mean(dev, "p50_30", c)) if ok else None
            if None in pick.values():
                print(f" h<={h}: no feasible config", pick); continue
            row = {}
            for p in PROFILES:
                F = [fid for fid, _ in test[p]]
                g = lambda c: [r[c] for _, r in test[p]]
                row[p] = {"tv": boot(g(pick["tv"]), F, B=800), "pen": boot(g(pick["pen"]), F, B=800),
                          "tv-pen": boot([a - b for a, b in zip(g(pick["tv"]), g(pick["pen"]))], F, B=800)}
            print(f" h<={h} picks {pick}")
            for p in PROFILES:
                print(f"   {p:10s} tv {f(row[p]['tv'])}  pen {f(row[p]['pen'])}  tv-pen {f(row[p]['tv-pen'])}")
            out[f"n={n}|h={h}"] = {"picks": pick, "dev_harm": {fam: {pp: mean(dev, pp, pick[fam]) for pp in ("truthful", "erasure_25")} for fam in pick}, **{p: {k: list(v) for k, v in row[p].items()} for p in PROFILES}}
    (ROOT / "data/processed/precheck_round11.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
