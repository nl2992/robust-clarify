"""Round 10 (CPU, synthetic, EXPLORATORY): sensitivity map over profiles x radius/penalty, and decision-transition mechanism
for matched TV vs constant penalty relative to plug-in. All configurations are reported (no selection). Shared test families."""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from precheck_round2 import family_bucket  # noqa: E402
from precheck_round5 import TEST, chan, estimate  # noqa: E402
from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk  # noqa: E402

PROFILES = ["truthful", "erasure_25", "p90_05", "p70_20", "p50_30", "p40_40"]
MS = (0.05, 0.1, 0.25, 0.5, 1.0); LAMS = (0.005, 0.01, 0.02, 0.05)
MATCH = {10: 0.1, 50: 0.25}

def kind(d, ref):
    if d.action == ref.action == "stop": return "same_stop"
    if d.action == ref.action == "ask": return "same_ask" if d.question == ref.question else "switch_q"
    return "ask->stop" if ref.action == "ask" else "stop->ask"

if __name__ == "__main__":
    tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test")
    out = {}
    for n in (10, 50):
        rng = np.random.default_rng(1010 + n)
        gain = defaultdict(list); fam = defaultdict(list); trans = {"tv": defaultdict(list), "pen": defaultdict(list)}
        for task, labels in tasks:
            if len(labels) < 2 or family_bucket(task.family_id) == 0: continue
            loss = task.loss_matrix(); nh = len(task.hypotheses)
            for _ in range(4):
                for p in PROFILES:
                    b = rng.dirichlet(np.full(nh, 2.0))
                    qs = [Question(l, task.questions[i].cost, f"q{i}") for i, l in enumerate(labels[:2])]
                    Kt = [chan(p, TEST[p], q) for q in qs]; Kh = [estimate(K, n, rng) for K in Kt]
                    mu = [bayes_mu(b, ReplyChannel(0.8, 0.0).matrix(q), loss) for q in qs]
                    real = lambda d: realized_risk(d, b, loss, qs, Kt, mu)
                    est = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(2)]
                    pl = controller("plugin", b, loss, qs, Kh, mu); base = real(pl)
                    for m in MS:
                        d = controller("robust", b, loss, qs, Kh, mu, eps=m / np.sqrt(n)); gain[(p, f"tv{m}")].append(real(d) - base)
                        if p == "p70_20" and m == MATCH[n]: trans["tv"][kind(d, pl)].append(real(d) - base)
                    for lam in LAMS:
                        d = decide(b, loss, qs, [r + lam for r in est]); gain[(p, f"pen{lam}")].append(real(d) - base)
                        if p == "p70_20" and lam == 0.02: trans["pen"][kind(d, pl)].append(real(d) - base)
                    orc = controller("oracle", b, loss, qs, Kh, mu, true_channels=Kt); gain[(p, "oracle")].append(real(orc) - base)
        print(f"\n== n_train={n}: mean (controller - plug-in) per profile; rows = controllers")
        cfgs = [f"tv{m}" for m in MS] + [f"pen{l}" for l in LAMS] + ["oracle"]
        print("            " + " ".join(f"{p:>10s}" for p in PROFILES))
        for c in cfgs:
            print(f"{c:11s} " + " ".join(f"{np.mean(gain[(p, c)]):+10.4f}" for p in PROFILES))
        print("transitions on p70_20 vs plug-in (count, total loss change per 1000 draws):")
        N = len(gain[("p70_20", "oracle")])
        for k_, tr in trans.items():
            print(" ", k_, {t: (len(v), round(1000 * sum(v) / N, 2)) for t, v in sorted(tr.items())})
        out[f"n={n}"] = {"map": {f"{p}|{c}": float(np.mean(gain[(p, c)])) for p in PROFILES for c in cfgs},
                         "trans": {k_: {t: [len(v), float(sum(v))] for t, v in tr.items()} for k_, tr in trans.items()}, "N": N}
    (ROOT / "data/processed/precheck_round10.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
