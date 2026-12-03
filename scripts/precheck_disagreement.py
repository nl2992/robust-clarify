"""CPU pre-check: do plugin / scalar / robust controllers ever choose differently? (no model calls)

A pilot is only informative if the controllers disagree on a meaningful share of tasks AND the disagreement
changes realized loss under the TRUE channel. Estimated channels Khat are empirical frequencies from
``--n-train`` simulated replies per (theta, question) row, so plugin sees sampling error. SYNTHETIC STRESS TEST.

    python scripts/precheck_disagreement.py [--n-train 10] [--reps 20]
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from rclarify.adapters.regretbench import load
from rclarify.channels import Question, ReplyChannel
from rclarify.one_step import bayes_mu, controller, realized_risk, scalar_channel, stop_risk

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {"truthful": (1.0, 0.0), "erasure_25": (0.75, 0.0), "erasure_50": (0.5, 0.0), "mixed": (0.6, 0.2)}


def estimate(K, n, rng):
    """Empirical row frequencies from n replies per row (no smoothing: the plain empirical plug-in)."""
    out = np.zeros_like(K)
    for t in range(K.shape[0]):
        out[t] = rng.multinomial(n, K[t]) / n
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-train", type=int, default=10)
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--shrink", type=float, default=5.0, help="pseudo-replies pulling Khat toward the pooled scalar channel")
    ap.add_argument("--seed", type=int, default=20261203)
    ap.add_argument("--data", default=str(ROOT / "external/RegretBench/data/ProductRecommendation/test"))
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    tasks, why = load(Path(a.data))
    eps_grid = {f"x{m}": m / np.sqrt(a.n_train) for m in (0.1, 0.25, 0.5)}
    agg = defaultdict(Counter); gap = defaultdict(list); ask_rate = defaultdict(Counter)
    for task, labels in tasks:
        loss = task.loss_matrix(); n = len(task.hypotheses)
        for rep in range(a.reps):
            b = rng.dirichlet(np.full(n, 2.0))                        # public prior with task-level noise
            qs = [Question(l, task.questions[i].cost, f"q{i}") for i, l in enumerate(labels)]
            for prof, (rho, mis) in PROFILES.items():
                Kt = [ReplyChannel(rho, mis).matrix(q) for q in qs]
                Kh = [estimate(K, a.n_train, rng) for K in Kt]
                ref = [ReplyChannel(0.8, 0.0).matrix(q) for q in qs]  # shared fixed continuation reference
                mu = [bayes_mu(b, K, loss) for K in ref]
                Ksh = [(a.n_train * K + a.shrink * scalar_channel(b, K, q)) / (a.n_train + a.shrink) for K, q in zip(Kh, qs)]
                ds = {"plugin": controller("plugin", b, loss, qs, Kh, mu),
                      "plugin_shrunk": controller("plugin", b, loss, qs, Ksh, mu),
                      "scalar": controller("scalar", b, loss, qs, Kh, mu),
                      "oracle": controller("oracle", b, loss, qs, Kh, mu, true_channels=Kt)}
                for name, e in eps_grid.items():
                    ds[f"robust_{name}"] = controller("robust", b, loss, qs, Kh, mu, eps=e)
                real = {k: realized_risk(d, b, loss, qs, Kt, mu) for k, d in ds.items()}
                for k, d in ds.items():
                    ask_rate[prof][k] += d.action == "ask"
                    if k != "plugin":
                        diff = (d.action, d.question) != (ds["plugin"].action, ds["plugin"].question)
                        agg[prof][k] += diff
                        gap[(prof, k)].append(real[k] - real["plugin"])
                agg[prof]["n"] += 1
    n_tasks = len(tasks)
    print(f"tasks {n_tasks}, excluded {dict(Counter(why.values()))}, n_train={a.n_train}, reps={a.reps}")
    rows = {}
    for prof in PROFILES:
        N = agg[prof]["n"]
        rows[prof] = {k: {"disagree_vs_plugin": agg[prof][k] / N, "mean_realized_minus_plugin": float(np.mean(gap[(prof, k)])),
                          "ask_rate": ask_rate[prof][k] / N} for k in ["plugin_shrunk", "scalar", "oracle"] + [f"robust_{n}" for n in eps_grid]}
        rows[prof]["plugin"] = {"ask_rate": ask_rate[prof]["plugin"] / N}
        print(f"\n[{prof}] N={N}")
        for k, v in rows[prof].items():
            print(f"  {k:12s}" + "  ".join(f"{kk}={vv:+.4f}" for kk, vv in v.items()))
    Path(ROOT / "data/processed/precheck_disagreement.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
