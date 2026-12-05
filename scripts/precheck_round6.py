"""Round 6 (CPU, SYNTHETIC): conditioned correction under SYSTEMATIC, family-correlated channel-estimation error.

Codex r4: multinomial noise may misrepresent LLM forecast errors. Here Khat = the true channel with a per-FAMILY shared bias beta ~ N(0, sigma)
that moves mass between the truthful value and the wrong values for every row and question (beta > 0 over-states mistakes, beta < 0 under-states them),
plus small multinomial noise (n_train=50). sigma in {0, 0.05, 0.1, 0.2}. Correction parameters are FIXED from round 5 (tuned on a multinomial dev mixture,
a=1.0, tau=0.1; frozen penalty lambda=0.02; frozen TV m=0.1) and applied unchanged, so this tests robustness to the estimation-error TYPE.
Reports gain vs raw plug-in (same biased Khat) on unseen channels, truthful harm, and power at benefit margins 0.005/0.003 with truthful harm <= 0.005.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from precheck_round2 import boot, family_bucket  # noqa: E402
from precheck_round5 import chan, mis_hat  # noqa: E402

from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk  # noqa: E402

TEST = {"truthful": (1.0, 0.0), "p70_20": (0.7, 0.2), "p50_30": (0.5, 0.3), "erasure_25": (0.75, 0.0)}
A, TAU, LAM, M, N_TRAIN = 1.0, 0.1, 0.02, 0.1, 50


def biased(K, q, beta, rng):
    """Shift |beta| of truthful mass to (beta > 0) or from (beta < 0) the wrong values, then multinomial noise."""
    K = K.copy(); m = q.n_answers
    for t, lab in enumerate(q.labels):
        wrong = [a for a in range(m) if a != lab]
        if not wrong:
            continue
        if beta > 0:
            d = min(beta, K[t, lab]); K[t, lab] -= d
            for a in wrong: K[t, a] += d / len(wrong)
        elif beta < 0:
            d = min(-beta, sum(K[t, a] for a in wrong)); sc = d / max(1e-12, sum(K[t, a] for a in wrong))
            for a in wrong: K[t, a] *= (1 - sc)
            K[t, lab] += d
    return np.array([rng.multinomial(N_TRAIN, r / r.sum()) / N_TRAIN for r in K])


def one(task, labels, k, name, spec, beta, rng):
    loss = task.loss_matrix(); n = len(task.hypotheses)
    b = rng.dirichlet(np.full(n, 2.0))
    qs = [Question(l, task.questions[i].cost, f"q{i}") for i, l in enumerate(labels[:k])]
    Kt = [chan(name, spec, q) for q in qs]
    Kh = [biased(K, q, beta, rng) for K, q in zip(Kt, qs)]
    mu = [bayes_mu(b, ReplyChannel(0.8, 0.0).matrix(q), loss) for q in qs]
    real = lambda d: realized_risk(d, b, loss, qs, Kt, mu)
    est = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(len(qs))]
    g = A * max(0.0, mis_hat(Kh, qs) - TAU)
    return {"plugin": real(controller("plugin", b, loss, qs, Kh, mu)),
            "oracle": real(controller("oracle", b, loss, qs, Kh, mu, true_channels=Kt)),
            "frozen_pen": real(decide(b, loss, qs, [r + LAM for r in est])),
            "frozen_TV": real(controller("robust", b, loss, qs, Kh, mu, eps=M / np.sqrt(N_TRAIN))),
            "cond_pen": real(decide(b, loss, qs, [r + g for r in est])),
            "cond_TV": real(controller("robust", b, loss, qs, Kh, mu, eps=min(1.0, g)))}


def tint(x):
    x = np.asarray(x, float); m = x.mean(); h = stats.t.ppf(0.975, len(x) - 1) * (x.std(ddof=1) / np.sqrt(len(x)) + 1e-12)
    return m, m - h, m + h


if __name__ == "__main__":
    tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test")
    k = 2; res = {}; f = lambda t: f"{t[0]:+.4f}[{t[1]:+.4f},{t[2]:+.4f}]"
    for sigma in (0.0, 0.05, 0.1, 0.2):
        rng = np.random.default_rng(20261203 + int(sigma * 1000))
        rows = {p: [] for p in TEST}; fams = {p: [] for p in TEST}
        for task, labels in tasks:
            if len(labels) < k or family_bucket(task.family_id) == 0:
                continue                                    # test families only: parameters are fixed, nothing is tuned here
            for _ in range(4):
                beta = rng.normal(0, sigma)                 # one shared bias per (family, draw), same for every row and question
                for p, s in TEST.items():
                    rows[p].append(one(task, labels, k, p, s, beta, rng)); fams[p].append(task.family_id)
        print(f"\n== systematic sigma={sigma}")
        cell = {}
        for p in TEST:
            d = lambda key: boot([r[key] - r["plugin"] for r in rows[p]], fams[p], B=600)
            cell[p] = {key: d(key) for key in ("oracle", "frozen_pen", "frozen_TV", "cond_pen", "cond_TV")}
            print(f"  {p:10s} " + "  ".join(f"{key} {f(v)}" for key, v in cell[p].items()))
        def fm(p, key):
            by = {}
            for r, fid in zip(rows[p], fams[p]):
                by.setdefault(fid, []).append(r[key] - r["plugin"])
            return {fid: float(np.mean(v)) for fid, v in by.items()}
        ben, harm = fm("p70_20", "cond_pen"), fm("truthful", "cond_pen")
        ids = sorted(set(ben) & set(harm)); pr = np.random.default_rng(2); power = {}
        for m_ in (24, 36):
            for marg in (0.003, 0.005):
                ok = 0
                for _ in range(1500):
                    pick = pr.choice(len(ids), m_)
                    ok += (tint([-ben[ids[i]] for i in pick])[1] > marg) and (tint([harm[ids[i]] for i in pick])[2] <= 0.005)
                power[f"fam{m_}|benefit>{marg}"] = ok / 1500
        cell["power"] = power
        print("  power:", power)
        res[f"sigma={sigma}"] = cell
    (ROOT / "data/processed/precheck_round6.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
