"""Round 5 (CPU, SYNTHETIC): reliability-conditioned correction, unseen-profile transfer, family-dependent power.

Correction lambda = a * max(0, mis_hat - tau), where mis_hat is the pooled mistaken-reply rate estimated from the SAME
n_train replies per row the plug-in uses (truthful mass and null mass pooled over all rows/questions; mis_hat = 1 - truth - null).
The conditioned TV radius is eps = a * max(0, mis_hat - tau). Frozen baselines: one lambda, one TV multiplier m.
All parameters tuned on DEV families only, objective = mean expected loss over the DEV profile mixture
{truthful, erasure_50, (.6,.2), (.8,.1)}. Evaluation on TEST families under UNSEEN profiles:
{(.7,.2), (.5,.3), (.9,.05), (.4,.4), erasure_25 (.75,0), concentrated (.6,.2)} plus truthful (constraint).
Power: families resampled to m in {12, 24, 48}; success = lower 95% (t-interval on family means) > benefit margin on the
primary unseen profile (.7,.2), AND upper 95% harm on truthful <= harm margin. Margins declared before running: benefit 0.01, harm 0.005.

    python scripts/precheck_round5.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from precheck_round2 import boot, estimate, family_bucket  # noqa: E402

from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk  # noqa: E402

DEV = {"truthful": (1.0, 0.0), "erasure_50": (0.5, 0.0), "A": (0.6, 0.2), "mild": (0.8, 0.1)}
TEST = {"truthful": (1.0, 0.0), "p70_20": (0.7, 0.2), "p50_30": (0.5, 0.3), "p90_05": (0.9, 0.05),
        "p40_40": (0.4, 0.4), "erasure_25": (0.75, 0.0), "concentrated": (0.6, 0.2)}
A_GRID = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0)
TAU_GRID = (0.0, 0.02, 0.05, 0.1, 0.15)
LAM_GRID = (0.0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3)
M_GRID = (0.1, 0.25, 0.5, 1.0)
BENEFIT, HARM = 0.01, 0.005


def chan(name, spec, q):
    if name != "concentrated":
        return ReplyChannel(*spec).matrix(q)
    K = ReplyChannel(0.6, 0.0).matrix(q)
    m = q.n_answers
    for t, lab in enumerate(q.labels):
        K[t, (lab + 1) % m if m > 1 else lab] += 0.2
        K[t, m] = 1.0 - K[t, :m].sum()
    return K


def mis_hat(Kh, qs):
    truth = np.mean([np.mean([K[t, lab] for t, lab in enumerate(q.labels)]) for K, q in zip(Kh, qs)])
    null = np.mean([np.mean(K[:, q.n_answers]) for K, q in zip(Kh, qs)])
    return max(0.0, 1.0 - truth - null)


def one(task, labels, k, n_train, name, spec, rng):
    loss = task.loss_matrix(); n = len(task.hypotheses)
    b = rng.dirichlet(np.full(n, 2.0))
    qs = [Question(l, task.questions[i].cost, f"q{i}") for i, l in enumerate(labels[:k])]
    Kt = [chan(name, spec, q) for q in qs]
    Kh = [estimate(K, n_train, rng) for K in Kt]
    mu = [bayes_mu(b, ReplyChannel(0.8, 0.0).matrix(q), loss) for q in qs]
    real = lambda d: realized_risk(d, b, loss, qs, Kt, mu)
    est = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(len(qs))]
    s = mis_hat(Kh, qs)
    out = {"plugin": real(controller("plugin", b, loss, qs, Kh, mu)),
           "oracle": real(controller("oracle", b, loss, qs, Kh, mu, true_channels=Kt))}
    for lam in LAM_GRID:
        out[f"fp_{lam}"] = real(decide(b, loss, qs, [r + lam for r in est]))
    for m in M_GRID:
        out[f"fr_{m}"] = real(controller("robust", b, loss, qs, Kh, mu, eps=m / np.sqrt(n_train)))
    for a in A_GRID:
        for tau in TAU_GRID:
            g = a * max(0.0, s - tau)
            out[f"cp_{a}_{tau}"] = real(decide(b, loss, qs, [r + g for r in est]))
            out[f"cr_{a}_{tau}"] = real(controller("robust", b, loss, qs, Kh, mu, eps=min(1.0, g)))
    return out


def tint(x):
    x = np.asarray(x, float); m = x.mean(); se = x.std(ddof=1) / np.sqrt(len(x)) + 1e-12
    h = stats.t.ppf(0.975, len(x) - 1) * se
    return m, m - h, m + h


if __name__ == "__main__":
    tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test")
    k = 2; res = {}; f = lambda t: f"{t[0]:+.4f}[{t[1]:+.4f},{t[2]:+.4f}]"
    for n_train in (10, 50):
        rng = np.random.default_rng(20261203 + 3 * n_train)
        dev = {p: [] for p in DEV}; test = {p: [] for p in TEST}; tf = {p: [] for p in TEST}
        for task, labels in tasks:
            if len(labels) < k:
                continue
            bk = family_bucket(task.family_id)
            for _ in range(4):
                if bk == 0:
                    for p, s in DEV.items():
                        dev[p].append(one(task, labels, k, n_train, p, s, rng))
                else:
                    for p, s in TEST.items():
                        test[p].append(one(task, labels, k, n_train, p, s, rng)); tf[p].append(task.family_id)
        keys = [x for x in dev["A"][0] if x not in ("plugin", "oracle")]
        score = {x: np.mean([np.mean([r[x] for r in dev[p]]) for p in DEV]) for x in keys}
        pick = lambda pre: min((x for x in keys if x.startswith(pre)), key=score.get)
        fp, fr, cp, cr = pick("fp_"), pick("fr_"), pick("cp_"), pick("cr_")
        print(f"\n== n_train={n_train}, k={k}; tuned on DEV mixture -> frozen penalty {fp}, frozen TV {fr}, conditioned penalty {cp}, conditioned TV {cr}")
        cell = {"tuned": [fp, fr, cp, cr]}
        for p in TEST:
            F = tf[p]; d = lambda key: boot([r[key] - r["plugin"] for r in test[p]], F, B=800)
            row = {"oracle": d("oracle"), "frozen_penalty": d(fp), "frozen_TV": d(fr), "cond_penalty": d(cp), "cond_TV": d(cr)}
            cell[p] = row
            print(f"  {p:12s} " + "  ".join(f"{nm} {f(v)}" for nm, v in row.items()))
        # family-dependent power for the conditioned penalty on p70_20 (benefit) and truthful (harm)
        def fam_means(p, key):
            by = {}
            for r, fid in zip(test[p], tf[p]):
                by.setdefault(fid, []).append(r[key] - r["plugin"])
            return {fid: float(np.mean(v)) for fid, v in by.items()}
        ben, harm = fam_means("p70_20", cp), fam_means("truthful", cp)
        fids = sorted(set(ben) & set(harm)); prng = np.random.default_rng(1); power = {}
        for m in (12, 24, 36, 48):
            for marg in (0.003, 0.005, 0.01):
                ok = 0
                for _ in range(2000):
                    pick_f = prng.choice(len(fids), m)
                    b_ = tint([-ben[fids[i]] for i in pick_f])      # gain = -dLoss
                    h_ = tint([harm[fids[i]] for i in pick_f])
                    ok += (b_[1] > marg) and (h_[2] <= HARM)
                power[f"fam{m}|benefit>{marg}"] = ok / 2000
        cell["power_cond_penalty_p70_20"] = {k_: float(v) for k_, v in power.items()}
        print("  power P[benefit lower CI > margin and truthful harm upper CI <= %.3f]:" % HARM, {k_: round(float(v), 3) for k_, v in power.items()})
        res[f"n={n_train}"] = cell
    (ROOT / "data/processed/precheck_round5.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
