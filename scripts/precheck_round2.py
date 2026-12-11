"""CPU factorial: does a TV uncertainty set beat generic optimism corrections? (no model calls, SYNTHETIC)

Controllers (all share belief b, loss, menu, fixed continuation mu, and the same n_train replies per row):
  plugin_raw   empirical Khat per (intent, question) row
  pooled_all   shared (rho, mislead) pooled over all rows and questions   [correct for homogeneous channels]
  pooled_q     (rho, mislead) pooled over the rows of each question
  penalty      raw plug-in ask-risk + lambda (stop-biased constant), lambda tuned on dev tasks
  robust_raw   TV ball of radius m/sqrt(n) around raw Khat, m tuned on dev tasks
  robust_pq    TV ball around the pooled_q channel
  oracle       true channel (ceiling within the fixed-mu policy class)
Factors: heterogeneity {homogeneous, question, row} x n_train x n_questions. Tasks split dev/test by family hash;
tuning (per condition) uses dev only, evaluation uses test only, bootstrap clustered by family.
Truthful noninferiority is evaluated by running the tuned parameters on a truthful channel.

    python scripts/precheck_round2.py [--mu-ref clean|mistaken] [--reps 3]
"""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from rclarify.adapters.regretbench import load
from rclarify.channels import Question, ReplyChannel
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk, robust_ask_risk_tv

ROOT = Path(__file__).resolve().parents[1]
M_GRID = (0.1, 0.25, 0.5, 1.0)
LAM_GRID = (0.0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3)


def true_channels(kind, qs, rng):
    if kind == "truthful":
        return [ReplyChannel(1.0).matrix(q) for q in qs]
    if kind == "homogeneous":
        return [ReplyChannel(0.6, 0.2).matrix(q) for q in qs]
    if kind == "question":                      # each question has its own reliability (generic vs contrastive)
        prof = [(0.9, 0.0), (0.4, 0.3), (0.7, 0.1), (0.5, 0.4)]
        order = rng.permutation(len(prof))
        return [ReplyChannel(*prof[order[i]]).matrix(q) for i, q in enumerate(qs)]
    out = []                                     # "row": which (intent, question) replies are wrong
    for q in qs:
        K = ReplyChannel(0.9, 0.0).matrix(q)
        for t in range(K.shape[0]):
            if rng.random() < 0.3:
                K[t] = ReplyChannel(0.3, 0.5).matrix(q)[t]
        out.append(K)
    return out


def estimate(K, n, rng):
    return np.array([rng.multinomial(n, r) / n for r in K])


def pooled(Kh, q):
    m = q.n_answers
    truth = float(np.mean([Kh[t, lab] for t, lab in enumerate(q.labels)]))
    null = float(np.mean(Kh[:, m]))
    mis = max(0.0, 1.0 - truth - null)
    return truth, mis


def pooled_matrix(rho, mis, q):
    return ReplyChannel(min(rho, 1.0 - mis), mis).matrix(q)


def family_bucket(fid):
    return int(hashlib.md5(fid.encode()).hexdigest(), 16) % 2        # 0 dev, 1 test


def evaluate(task, labels, kind, k, n_train, mu_ref, rng, grid=True):
    loss = task.loss_matrix(); n = len(task.hypotheses)
    b = rng.dirichlet(np.full(n, 2.0))
    qs = [Question(l, task.questions[i].cost, f"q{i}") for i, l in enumerate(labels[:k])]
    Kt = true_channels(kind, qs, rng)
    Kh = [estimate(K, n_train, rng) for K in Kt]
    ref = [ReplyChannel(*mu_ref).matrix(q) for q in qs]
    mu = [bayes_mu(b, K, loss) for K in ref]
    pq = [pooled(K, q) for K, q in zip(Kh, qs)]
    Kpq = [pooled_matrix(r, m, q) for (r, m), q in zip(pq, qs)]
    ra, ma = np.mean([p[0] for p in pq]), np.mean([p[1] for p in pq])
    Kpa = [pooled_matrix(ra, ma, q) for q in qs]
    real = lambda d: realized_risk(d, b, loss, qs, Kt, mu)
    out = {"plugin_raw": real(controller("plugin", b, loss, qs, Kh, mu)),
           "pooled_all": real(controller("plugin", b, loss, qs, Kpa, mu)),
           "pooled_q": real(controller("plugin", b, loss, qs, Kpq, mu)),
           "oracle": real(controller("oracle", b, loss, qs, Kh, mu, true_channels=Kt))}
    if grid:
        risks = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(len(qs))]
        for lam in LAM_GRID:
            out[f"penalty_{lam}"] = real(decide(b, loss, qs, [r + lam for r in risks]))
        for m in M_GRID:
            e = m / np.sqrt(n_train)
            out[f"robust_raw_{m}"] = real(controller("robust", b, loss, qs, Kh, mu, eps=e))
            out[f"robust_pq_{m}"] = real(controller("robust", b, loss, qs, Kpq, mu, eps=e))
    return out


def boot(diffs, fams, B=1000, seed=0):
    rng = np.random.default_rng(seed)
    u = sorted(set(fams)); idx = {f: [i for i, x in enumerate(fams) if x == f] for f in u}
    d = np.asarray(diffs); means = []
    for _ in range(B):
        pick = rng.choice(len(u), len(u))
        means.append(np.mean(np.concatenate([d[idx[u[p]]] for p in pick])))
    return float(np.mean(d)), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mu-ref", default="clean", choices=["clean", "mistaken"])
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--seed", type=int, default=20261203)
    a = ap.parse_args()
    mu_ref = (0.8, 0.0) if a.mu_ref == "clean" else (0.6, 0.2)
    tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test")
    results = {}
    for kind in ("homogeneous", "question", "row"):
        for n_train in (10, 50):
            for k in (1, 2, 3):
                rng = np.random.default_rng(a.seed + hash((kind, n_train, k)) % 10**6)
                rows = {0: [], 1: []}; fams = {0: [], 1: []}; tr = {0: [], 1: []}
                for task, labels in tasks:
                    if len(labels) < k:
                        continue
                    bkt = family_bucket(task.family_id)
                    for _ in range(a.reps):
                        rows[bkt].append(evaluate(task, labels, kind, k, n_train, mu_ref, rng)); fams[bkt].append(task.family_id)
                        tr[bkt].append(evaluate(task, labels, "truthful", k, n_train, mu_ref, rng))
                keys = [x for x in rows[0][0] if x not in ("oracle",)]
                dev = {x: np.mean([r[x] for r in rows[0]]) for x in keys}
                best_pen = min((x for x in keys if x.startswith("penalty")), key=dev.get)
                best_rr = min((x for x in keys if x.startswith("robust_raw")), key=dev.get)
                best_rp = min((x for x in keys if x.startswith("robust_pq")), key=dev.get)
                cell = {"n_test": len(rows[1]), "tuned": [best_pen, best_rr, best_rp]}
                base = [r["plugin_raw"] for r in rows[1]]
                for name, key in (("pooled_all", "pooled_all"), ("pooled_q", "pooled_q"), ("penalty", best_pen),
                                  ("robust_raw", best_rr), ("robust_pq", best_rp), ("oracle", "oracle")):
                    cell[name] = boot([r[key] - b0 for r, b0 in zip(rows[1], base)], fams[1])
                    cell[name + "_truthful"] = float(np.mean([r[key] - r["plugin_raw"] for r in tr[1]])) if key in tr[1][0] else None
                results[f"{kind}|n={n_train}|k={k}"] = cell
                print(f"{kind:11s} n={n_train:2d} k={k} N={cell['n_test']:4d} tuned={cell['tuned']}  "
                      + "  ".join(f"{nm}={cell[nm][0]:+.4f}[{cell[nm][1]:+.4f},{cell[nm][2]:+.4f}]"
                                  for nm in ("pooled_q", "penalty", "robust_raw", "oracle"))
                      + f"  TRUTHFUL(pen={cell['penalty_truthful']:+.4f},rob={cell['robust_raw_truthful']:+.4f})")
    Path(ROOT / f"data/processed/precheck_round2_{a.mu_ref}.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
