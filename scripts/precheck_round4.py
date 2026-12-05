"""Round 4 (CPU, SYNTHETIC): (a) full 2x2 mechanism with interaction, (b) transfer of dev-tuned corrections to unseen channels.

Tuning: lambda (stop-bias penalty) and TV multiplier m chosen on DEV families under the TUNING profile A = mixed
(truthful .6, mistaken .2, null .2). Evaluation on TEST families only, for channels never used in tuning:
  A_same        the tuning profile
  truthful      (1, 0)                         -> truthful noninferiority
  erasure_50    (.5, 0)
  mild          (.8, .1)
  heavy         (.4, .5)
  concentrated  (.6, .2) but each intent's wrong replies all land on ONE fixed wrong value (systematic confusion;
                a different generating mechanism from the uniform-mistake family used in tuning)
Each cell reports paired family-clustered 95% CIs of (method - raw plug-in) in expected loss under the true channel.
Mechanism 2x2: stop decided by plug-in/true channel x question chosen by plug-in/true channel; interaction =
oracle - thr - sel (+ plugin), all relative to plug-in.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from precheck_round2 import LAM_GRID, M_GRID, boot, estimate, family_bucket  # noqa: E402

from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk  # noqa: E402

PROFILES = {"A_same": (0.6, 0.2), "truthful": (1.0, 0.0), "erasure_50": (0.5, 0.0), "mild": (0.8, 0.1), "heavy": (0.4, 0.5)}


def channel(name, q):
    if name != "concentrated":
        return ReplyChannel(*PROFILES[name]).matrix(q)
    K = ReplyChannel(0.6, 0.0).matrix(q)
    m = q.n_answers
    for t, lab in enumerate(q.labels):
        wrong = (lab + 1) % m if m > 1 else lab
        K[t, wrong] += 0.2
        K[t, m] = 1.0 - K[t, :m].sum()
    return K


def one(task, labels, k, n_train, prof, rng):
    loss = task.loss_matrix(); n = len(task.hypotheses)
    b = rng.dirichlet(np.full(n, 2.0))
    qs = [Question(l, task.questions[i].cost, f"q{i}") for i, l in enumerate(labels[:k])]
    Kt = [channel(prof, q) for q in qs]
    Kh = [estimate(K, n_train, rng) for K in Kt]
    mu = [bayes_mu(b, ReplyChannel(0.8, 0.0).matrix(q), loss) for q in qs]
    real = lambda d: realized_risk(d, b, loss, qs, Kt, mu)
    est = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(len(qs))]
    tru = [ask_risk(b, Kt[i], mu[i], loss, qs[i].cost) for i in range(len(qs))]
    out = {"plugin": real(controller("plugin", b, loss, qs, Kh, mu)),
           "oracle": real(controller("oracle", b, loss, qs, Kh, mu, true_channels=Kt))}
    qi, qo = int(np.argmin(np.round(est, 12))), int(np.argmin(np.round(tru, 12)))
    out["thr"] = real(decide(b, loss, qs, [tru[i] if i == qi else np.inf for i in range(len(qs))]))
    out["sel"] = real(decide(b, loss, qs, [est[i] if i == qo else np.inf for i in range(len(qs))]))
    for lam in LAM_GRID:
        out[f"penalty_{lam}"] = real(decide(b, loss, qs, [r + lam for r in est]))
    for m in M_GRID:
        out[f"robust_{m}"] = real(controller("robust", b, loss, qs, Kh, mu, eps=m / np.sqrt(n_train)))
    return out


if __name__ == "__main__":
    tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test")
    res = {}
    f = lambda t: f"{t[0]:+.4f}[{t[1]:+.4f},{t[2]:+.4f}]"
    for n_train in (10, 50):
        k = 2
        rng = np.random.default_rng(20261203 + n_train)
        data = {p: {0: [], 1: []} for p in list(PROFILES) + ["concentrated"]}; fam = {0: [], 1: []}
        for task, labels in tasks:
            if len(labels) < k:
                continue
            bk = family_bucket(task.family_id)
            for _ in range(6):
                for p in data:
                    data[p][bk].append(one(task, labels, k, n_train, p, rng))
                fam[bk].append(task.family_id)
        dev = data["A_same"][0]; keys = list(dev[0])
        dm = {x: np.mean([r[x] for r in dev]) for x in keys}
        pen = min((x for x in keys if x.startswith("penalty")), key=dm.get)
        rob = min((x for x in keys if x.startswith("robust")), key=dm.get)
        print(f"\n== n_train={n_train} k={k}: tuned on DEV under A_same -> {pen}, {rob}")
        cell = {"tuned": [pen, rob]}
        for p in data:
            T, F = data[p][1], fam[1]
            d = lambda a, b_: boot([r[a] - r[b_] for r in T], F, B=1000)
            row = {"oracle": d("oracle", "plugin"), "penalty": d(pen, "plugin"), "robust": d(rob, "plugin")}
            cell[p] = row
            print(f"  {p:12s} oracle {f(row['oracle'])}  penalty {f(row['penalty'])}  robust {f(row['robust'])}")
        T, F = data["A_same"][1], fam[1]
        thr, sel, orc = (np.array([r[x] - r["plugin"] for r in T]) for x in ("thr", "sel", "oracle"))
        inter = boot(list(orc - thr - sel), F, B=1000)
        cell["mechanism"] = {"threshold": boot(list(thr), F, B=1000), "selection": boot(list(sel), F, B=1000),
                             "both": boot(list(orc), F, B=1000), "interaction": inter}
        print("  2x2:", {k_: f(v) for k_, v in cell["mechanism"].items()})
        res[f"n={n_train}"] = cell
    (ROOT / "data/processed/precheck_round4.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
