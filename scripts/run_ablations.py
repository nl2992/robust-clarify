"""Sandbox ablations for RA-VoI (tracker R024).

    python -I scripts/run_ablations.py   -> experiments/ablations/ablations.csv, ablations.png

The RA-VoI setting is the dev-selected one from R021 (m0 = 0.75, lambda = 2, kappa = 0.1, depth 2,
conditional menu on). Each axis changes one thing and re-evaluates RA-VoI against nominal VoI
(s = 0.9, eta = 0; also the dev-selected fixed channel), update-off (s frozen at the dev mean),
never-ask and the per-user oracle, on the held-out TEST population and on cooperative users.
"""
from __future__ import annotations

import csv
import itertools
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from rclarify.ravoi import RAVoI, UserPrior, evaluate_user, noisy_reader, perfect_reader
from rclarify.sandbox import binary_problem, skewed_prior

OUT = ROOT / "experiments" / "ablations"
OUT.mkdir(parents=True, exist_ok=True)
B = skewed_prior(8, 0.5)
ETAS = (0.0, 0.05, 0.15, 0.3)
M0, LAM, KAPPA, DEPTH = 0.75, 2.0, 0.1, 2


def pop(s_types, eta_types):
    return [(ws * we, s, e) for (s, ws), (e, we) in itertools.product(s_types, eta_types)]


DEV = pop([(0.95, .5), (0.6, .2), (0.15, .3)], [(0.0, .6), (0.1, .25), (0.25, .15)])
TEST = pop([(0.95, .4), (0.5, .3), (0.2, .3)], [(0.0, .5), (0.15, .3), (0.3, .2)])
COOP = [(1.0, 0.95, 0.0)]
DEV_MEAN = sum(w * s for w, s, _ in DEV)


def eta_prior(etas, kappa):
    w = np.zeros(len(etas))
    for wt, _, e in DEV:
        w[int(np.argmin([abs(e - g) for g in etas]))] += wt
    w = w / w.sum()
    return tuple(kappa * w + (1 - kappa) * np.eye(len(etas))[0])


def problem(T=3):
    P = binary_problem(high_stakes=(3,), abstain_cost=15.0, cond_k=(2,), cond_cost=3.0)
    P.horizon = T
    return P


def evaluate(agent, population, reader_true=None):
    tot = None
    for w, s, e in population:
        o = evaluate_user(agent, s, e, reader_true=reader_true).scale(w)
        tot = o if tot is None else tot + o
    return tot


def agents(P, m0=M0, lam=LAM, kappa=KAPPA, depth=DEPTH, etas=ETAS, reader=None):
    return {
        "RA-VoI": RAVoI(P, UserPrior(lam * m0, lam * (1 - m0), etas, eta_prior(etas, kappa)), B, depth, reader=reader),
        "nominal VoI": RAVoI(P, UserPrior(1, 1, etas=(0.0,), s_fixed=0.9), B, DEPTH),
        "update-off": RAVoI(P, UserPrior(1, 1, etas, eta_prior(etas, kappa), s_fixed=DEV_MEAN), B, depth, reader=reader),
        "never ask": RAVoI(P, UserPrior(1, 1, etas=(0.0,), s_fixed=0.9), B, depth=0),
    }


def oracle(P, population, reader=None):
    tot = None
    for w, s, e in population:
        ag = RAVoI(P, UserPrior(1, 1, etas=(e,), s_fixed=s), B, depth=P.horizon, reader=reader)
        o = evaluate_user(ag, s, e).scale(w)
        tot = o if tot is None else tot + o
    return tot


ROWS = []


def record(axis, value, P, ags, population=TEST, reader_true=None, oracle_reader=None, only=None):
    for name, ag in ags.items():
        if only and name not in only:
            continue
        t = evaluate(ag, population, reader_true)
        c = evaluate(ag, COOP, reader_true)
        ROWS.append({"axis": axis, "value": value, "policy": name, "C_test": t.cost, "C_coop": c.cost,
                     "questions": t.questions, "p_conditional": t.p_conditional, "severe": t.severe})
    o = oracle(P, population, oracle_reader)
    ROWS.append({"axis": axis, "value": value, "policy": "per-user oracle", "C_test": o.cost,
                 "C_coop": oracle(P, COOP, oracle_reader).cost, "questions": o.questions,
                 "p_conditional": o.p_conditional, "severe": o.severe})


def main():
    t0 = time.time()
    P = problem()
    for d in (1, 2, 3):                                            # lookahead depth
        record("depth", d, P, {"RA-VoI": agents(P, depth=d)["RA-VoI"], **{k: v for k, v in agents(P).items() if k != "RA-VoI"}})
    print("depth", round(time.time() - t0, 1))
    for lam in (0.5, 1, 2, 4, 8, 16):                              # prior strength
        record("prior strength lambda", lam, P, agents(P, lam=lam), only={"RA-VoI"})
    for m0 in (0.5, 0.64, 0.75, 0.85, 0.95):                       # prior mean
        record("prior mean m0", m0, P, agents(P, m0=m0), only={"RA-VoI"})
    print("prior", round(time.time() - t0, 1))
    for e in (0.0, 0.1, 0.2, 0.4, 0.5):                            # eta off the agent's grid
        popu = pop([(0.95, .4), (0.5, .3), (0.2, .3)], [(e, 1.0)])
        record("true eta (all users)", e, P, agents(P), population=popu)
    for name, grid in (("fine {0,.05,.15,.3}", ETAS), ("coarse {0,.3}", (0.0, 0.3)), ("eta=0 only", (0.0,)),
                       ("wide {0,.1,.2,.3,.4,.5}", (0.0, 0.1, 0.2, 0.3, 0.4, 0.5))):
        record("agent eta grid", name, P, agents(P, etas=grid), only={"RA-VoI"})
    print("eta", round(time.time() - t0, 1))
    for x in (0.0, 0.05, 0.1, 0.2):                                # noisy reader
        true_r = (lambda m, x=x: noisy_reader(m, x, x))
        record("reader noise (agent assumes perfect)", x, P, agents(P), reader_true=true_r, oracle_reader=None)
        aw = agents(P, reader=true_r)
        record("reader noise (agent knows it)", x, P, {"RA-VoI": aw["RA-VoI"], "update-off": aw["update-off"]},
               reader_true=true_r, oracle_reader=true_r)
    print("reader", round(time.time() - t0, 1))
    for T in (2, 3, 4, 5):                                         # question budget
        PT = problem(T)
        record("horizon T", T, PT, agents(PT))
    print("horizon", round(time.time() - t0, 1))
    for w in (0.2, 0.4, 0.6, 0.8):                                 # population shift in mean s
        popu = pop([(0.95, w), (0.2, 1 - w)], [(0.0, .5), (0.15, .3), (0.3, .2)])
        record("share of cooperative users", w, P, agents(P), population=popu)
    print("shift", round(time.time() - t0, 1))
    with open(OUT / "ablations.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(ROWS[0])); wr.writeheader(); wr.writerows(ROWS)
    plot()


def plot():
    axes = list(dict.fromkeys(r["axis"] for r in ROWS))
    fig, ax = plt.subplots(2, 5, figsize=(24, 8.5))
    cols = {"RA-VoI": "#c44e52", "nominal VoI": "#4c72b0", "update-off": "#dd8452", "never ask": "#55a868",
            "per-user oracle": "#8172b3"}
    for a, axis in zip(ax.ravel(), axes):
        rows = [r for r in ROWS if r["axis"] == axis]
        vals = list(dict.fromkeys(r["value"] for r in rows))
        for pol in cols:
            ys = [next((r["C_test"] for r in rows if r["value"] == v and r["policy"] == pol), np.nan) for v in vals]
            if not np.all(np.isnan(ys)):
                a.plot(range(len(vals)), ys, marker="o", color=cols[pol], label=pol)
        a.set_xticks(range(len(vals))); a.set_xticklabels([str(v) for v in vals], fontsize=7, rotation=20)
        a.set_title(axis, fontsize=9); a.grid(alpha=.3); a.set_ylabel("test cost", fontsize=8)
    ax.ravel()[0].legend(fontsize=7)
    for a in ax.ravel()[len(axes):]:
        a.axis("off")
    fig.tight_layout(); fig.savefig(OUT / "ablations.png", dpi=140)


if __name__ == "__main__":
    main()
