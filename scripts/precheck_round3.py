"""Round 3 (CPU, SYNTHETIC): paired equivalence and mechanism split, as asked by Codex r2.

Pre-declared BEFORE running: equivalence margin delta = 0.002 absolute expected loss; a difference counts as
'equivalent' only if its 95% family-clustered paired CI lies inside [-delta, +delta]. Homogeneous mistaken-reply
channel (rho .6, mislead .2), clean shared mu. Parameters (lambda, TV m) tuned on DEV tasks only; grids as in round 2.

Mechanism split (all relative to the raw plug-in, expected loss under the true channel, fixed mu):
  threshold_only  : plug-in chooses the question, the TRUE channel decides ask-vs-stop for that question
  selection_only  : TRUE channel chooses the question, the plug-in estimate decides ask-vs-stop
  oracle          : true channel for both
Large threshold_only gain with small selection_only gain => boundary (ask/stop) noise; the reverse => selection optimism.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from precheck_round2 import LAM_GRID, M_GRID, boot, estimate, family_bucket, true_channels  # noqa: E402

from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk, stop_risk  # noqa: E402

DELTA = 0.002


def one(task, labels, k, n_train, rng):
    loss = task.loss_matrix(); n = len(task.hypotheses)
    b = rng.dirichlet(np.full(n, 2.0))
    qs = [Question(l, task.questions[i].cost, f"q{i}") for i, l in enumerate(labels[:k])]
    Kt = true_channels("homogeneous", qs, rng)
    Kh = [estimate(K, n_train, rng) for K in Kt]
    mu = [bayes_mu(b, ReplyChannel(0.8, 0.0).matrix(q), loss) for q in qs]
    real = lambda d: realized_risk(d, b, loss, qs, Kt, mu)
    est = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(len(qs))]
    tru = [ask_risk(b, Kt[i], mu[i], loss, qs[i].cost) for i in range(len(qs))]
    rs = stop_risk(b, loss)[0]
    out = {"plugin": real(controller("plugin", b, loss, qs, Kh, mu)),
           "oracle": real(controller("oracle", b, loss, qs, Kh, mu, true_channels=Kt))}
    qi = int(np.argmin(np.round(est, 12)))                                   # plug-in's question
    out["threshold_only"] = real(decide(b, loss, qs, [tru[i] if i == qi else np.inf for i in range(len(qs))]))
    qo = int(np.argmin(np.round(tru, 12)))                                   # true best question
    out["selection_only"] = real(decide(b, loss, qs, [est[i] if i == qo else np.inf for i in range(len(qs))]))
    for lam in LAM_GRID:
        out[f"penalty_{lam}"] = real(decide(b, loss, qs, [r + lam for r in est]))
    for m in M_GRID:
        out[f"robust_{m}"] = real(controller("robust", b, loss, qs, Kh, mu, eps=m / np.sqrt(n_train)))
    return out


if __name__ == "__main__":
    tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test")
    res = {}
    for n_train in (10, 50):
        for k in (1, 2, 3):
            rng = np.random.default_rng(20261203 + 7 * n_train + k)
            rows = {0: [], 1: []}; fams = {0: [], 1: []}
            for task, labels in tasks:
                if len(labels) < k:
                    continue
                bk = family_bucket(task.family_id)
                for _ in range(6):
                    rows[bk].append(one(task, labels, k, n_train, rng)); fams[bk].append(task.family_id)
            keys = list(rows[0][0])
            dev = {x: np.mean([r[x] for r in rows[0]]) for x in keys}
            pen = min((x for x in keys if x.startswith("penalty")), key=dev.get)
            rob = min((x for x in keys if x.startswith("robust")), key=dev.get)
            T, F = rows[1], fams[1]
            d = lambda a, b_: boot([r[a] - r[b_] for r in T], F, B=1000)
            cell = {"N": len(T), "tuned": [pen, rob], "pen_minus_rob": d(pen, rob), "rob_minus_oracle": d(rob, "oracle"),
                    "pen_minus_oracle": d(pen, "oracle"), "threshold_only_vs_plugin": d("threshold_only", "plugin"),
                    "selection_only_vs_plugin": d("selection_only", "plugin"), "oracle_vs_plugin": d("oracle", "plugin")}
            eq = lambda t: bool(-DELTA <= t[1] and t[2] <= DELTA)
            cell["equiv_pen_rob"], cell["equiv_rob_oracle"], cell["equiv_pen_oracle"] = eq(cell["pen_minus_rob"]), eq(cell["rob_minus_oracle"]), eq(cell["pen_minus_oracle"])
            res[f"n={n_train}|k={k}"] = cell
            f = lambda t: f"{t[0]:+.4f}[{t[1]:+.4f},{t[2]:+.4f}]"
            print(f"n={n_train:2d} k={k} N={len(T)} {pen} {rob} | pen-rob {f(cell['pen_minus_rob'])} eq={cell['equiv_pen_rob']} | rob-orc {f(cell['rob_minus_oracle'])} eq={cell['equiv_rob_oracle']}"
                  f" | oracle {f(cell['oracle_vs_plugin'])} threshold_only {f(cell['threshold_only_vs_plugin'])} selection_only {f(cell['selection_only_vs_plugin'])}")
    (ROOT / "data/processed/precheck_round3.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
