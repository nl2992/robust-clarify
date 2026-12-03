"""Round 9 (CPU, synthetic): confidently-wrong FORECASTS with positive headroom. Kh = a deterministic wrong-reply channel
(forecast says every intent answers with one wrong value, zero disagreement), Kt = evaluator channel (truthful or p70_20 or erasure_25).
Frozen controllers (penalty 0.02; TV radius m/sqrt(n) with m=0.1,0.25, n=50) are applied to Kh with NO label or signal access.
Reports oracle headroom and controller - plug-in with family-bootstrap CI. Expected: no controller can fix a confident wrong forecast."""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from precheck_round2 import boot, family_bucket  # noqa: E402
from precheck_round5 import chan  # noqa: E402
from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk  # noqa: E402

TRUE = {"truthful": (1.0, 0.0), "p70_20": (0.7, 0.2), "erasure_25": (0.75, 0.0)}
f = lambda t: f"{t[0]:+.4f}[{t[1]:+.4f},{t[2]:+.4f}]"

def wrong_forecast(q, mode):
    K = ReplyChannel(0.2, 0.0).matrix(q); m = q.n_answers
    for t, lab in enumerate(q.labels):
        K[t, :] = 0.0
        K[t, (lab + 1) % m if m > 1 else lab] = 1.0
    if mode == "partial":                      # forecast overstates reliability instead: truthful 1.0 (zero disagreement, no contradiction)
        for t, lab in enumerate(q.labels):
            K[t, :] = 0.0; K[t, lab] = 1.0
    return K

def one(task, labels, k, name, spec, mode, rng, n=50):
    loss = task.loss_matrix(); nh = len(task.hypotheses); b = rng.dirichlet(np.full(nh, 2.0))
    qs = [Question(l, task.questions[i].cost, f"q{i}") for i, l in enumerate(labels[:k])]
    Kt = [chan(name, spec, q) for q in qs]; Kh = [wrong_forecast(q, mode) for q in qs]
    mu = [bayes_mu(b, ReplyChannel(0.8, 0.0).matrix(q), loss) for q in qs]
    real = lambda d: realized_risk(d, b, loss, qs, Kt, mu)
    est = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(len(qs))]
    return {"plugin": real(controller("plugin", b, loss, qs, Kh, mu)),
            "oracle": real(controller("oracle", b, loss, qs, Kh, mu, true_channels=Kt)),
            "pen": real(decide(b, loss, qs, [r + 0.02 for r in est])),
            "tv01": real(controller("robust", b, loss, qs, Kh, mu, eps=0.1 / np.sqrt(n))),
            "tv025": real(controller("robust", b, loss, qs, Kh, mu, eps=0.25 / np.sqrt(n)))}

if __name__ == "__main__":
    tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test")
    res = {}
    for mode in ("wrong", "partial"):
        rng = np.random.default_rng(99)
        for tn, spec in TRUE.items():
            R, F = [], []
            for task, labels in tasks:
                if len(labels) < 2 or family_bucket(task.family_id) == 0: continue
                for _ in range(4):
                    R.append(one(task, labels, 2, tn, spec, mode, rng)); F.append(task.family_id)
            d = lambda a: boot([r[a] - r["plugin"] for r in R], F, B=600)
            row = {a: d(a) for a in ("oracle", "pen", "tv01", "tv025")}
            res[f"{mode}|{tn}"] = row
            print(f"{mode:8s} {tn:10s} " + "  ".join(f"{a} {f(v)}" for a, v in row.items()))
    (ROOT / "data/processed/precheck_round9.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
