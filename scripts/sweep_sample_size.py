"""Sample-size sweep (CPU, synthetic). Separates finite-sample estimation error from systematic forecast mismatch.
Estimate K-hat from n sampled replies per intent, n in 5,10,20,50,100,200 and EXACT (K-hat = K, no noise). Plus systematic bias: K-hat shifted by
beta: forecast overstating reliability by 0.1 or 0.2, or understating by 0.1 with exact and with n=50 sampling. All ProductRecommendation tasks, 6 draws each, family
bootstrap. Frozen: penalty 0.02, TV m=0.1 and 0.25 (radius m/sqrt(n); for exact K-hat radius 0). Profiles: truthful, p70_20, p50_30.
Reports per cell: ask rates; harmful asks (plug asks, true ask risk > stop risk); missed asks (plug stops, oracle asks); absolute losses (plug-in, penalty, oracle, always-stop)
and family-bootstrap CIs of penalty-minus-plug-in and TV-minus-plug-in."""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "src"))
from precheck_round2 import boot  # noqa: E402
from precheck_round5 import TEST, chan, estimate  # noqa: E402
from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk, stop_risk  # noqa: E402

PROFILES = ["truthful", "p70_20", "p50_30"]

def biased_shift(K, q, beta):
    """beta < 0: forecast OVERSTATES reliability (wrong mass moved to the truthful value); beta > 0: forecast UNDERSTATES it. No sampling noise."""
    K = K.copy(); m = q.n_answers
    for t, lab in enumerate(q.labels):
        wrong = [a for a in range(m) if a != lab]
        if not wrong or beta == 0: continue
        if beta > 0:
            d = min(beta, K[t, lab]); K[t, lab] -= d
            for a in wrong: K[t, a] += d / len(wrong)
        else:
            tot = sum(K[t, a] for a in wrong); d = min(-beta, tot)
            if tot > 0:
                for a in wrong: K[t, a] *= (1 - d / tot)
            K[t, lab] += d
    return K

CELLS = [("n=5", 5, 0.0), ("n=10", 10, 0.0), ("n=20", 20, 0.0), ("n=50", 50, 0.0), ("n=100", 100, 0.0), ("n=200", 200, 0.0), ("exact", None, 0.0),
         ("overstate0.1 exact", None, -0.1), ("overstate0.2 exact", None, -0.2), ("understate0.1 exact", None, 0.1), ("overstate0.1 n=50", 50, -0.1), ("overstate0.2 n=50", 50, -0.2)]
f = lambda t: f"{t[0]:+.4f}[{t[1]:+.4f},{t[2]:+.4f}]"

def cell(task, labels, name, spec, n, beta, rng):
    loss = task.loss_matrix(); nh = len(task.hypotheses); b = rng.dirichlet(np.full(nh, 2.0))
    qs = [Question(l, task.questions[i].cost, f"q{i}") for i, l in enumerate(labels[:2])]
    Kt = [chan(name, spec, q) for q in qs]
    Kh = [biased_shift(K, q, beta) for K, q in zip(Kt, qs)]
    if n is not None: Kh = [estimate(K, n, rng) for K in Kh]
    mu = [bayes_mu(b, ReplyChannel(0.8, 0.0).matrix(q), loss) for q in qs]
    real = lambda d: realized_risk(d, b, loss, qs, Kt, mu); rs, _ = stop_risk(b, loss)
    est = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(len(qs))]
    pl = controller("plugin", b, loss, qs, Kh, mu); orc = controller("oracle", b, loss, qs, Kh, mu, true_channels=Kt)
    pen = decide(b, loss, qs, [r + 0.02 for r in est]); out = {"plug": real(pl), "pen": real(pen), "orc": real(orc), "stop": rs}
    for m in (0.1, 0.25): out[f"tv{m}"] = real(controller("robust", b, loss, qs, Kh, mu, eps=(m / np.sqrt(n) if n else 0.0)))
    tr = ask_risk(b, Kt[pl.question], mu[pl.question], loss, qs[pl.question].cost) if pl.action == "ask" else None
    out["ask"] = pl.action == "ask"; out["harm_ask"] = pl.action == "ask" and tr > rs + 1e-12
    out["missed"] = pl.action == "stop" and orc.action == "ask"; out["ask_pen"] = pen.action == "ask"
    return out

if __name__ == "__main__":
    tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test"); tasks = [(t, l) for t, l in tasks if len(l) >= 2]
    res = {}
    for cname, n, beta in CELLS:
        rng = np.random.default_rng(4040 + (n or 0) + int(beta * 100)); print(f"\n== {cname}  ({len(tasks)} tasks x 6 draws)")
        for p in PROFILES:
            R, F = [], []
            for t, l in tasks:
                for _ in range(6): R.append(cell(t, l, p, TEST[p], n, beta, rng)); F.append(t.family_id)
            m = lambda k: float(np.mean([r[k] for r in R]))
            d = lambda a: boot([r[a] - r["plug"] for r in R], F, B=600)
            row = {"ask": m("ask"), "harm_ask": m("harm_ask"), "missed": m("missed"), "ask_pen": m("ask_pen"), "L_plug": m("plug"), "L_pen": m("pen"), "L_orc": m("orc"), "L_stop": m("stop"),
                   "d_pen": d("pen"), "d_tv0.1": d("tv0.1"), "d_tv0.25": d("tv0.25")}
            res[f"{cname}|{p}"] = row
            print(f" {p:8s} ask {row['ask']:.3f} harmful {row['harm_ask']:.3f} missed {row['missed']:.3f} pen-ask {row['ask_pen']:.3f} | loss plug {row['L_plug']:.4f} pen {row['L_pen']:.4f} orc {row['L_orc']:.4f} stop {row['L_stop']:.4f} | pen {f(row['d_pen'])} tv.1 {f(row['d_tv0.1'])} tv.25 {f(row['d_tv0.25'])}")
    (ROOT / "data/processed/sweep_sample_size.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
