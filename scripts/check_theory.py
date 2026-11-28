"""Numerical checks of the propositions in notes/theory.md.

    python -I scripts/check_theory.py   -> experiments/theory/*.csv + summary on stdout

P1 (Lemma A): one-step VoI(q) = E[s] * G_q, with G_q independent of s.
P2 (NULL-streak count): a depth-1 RA-VoI agent facing a user who never answers asks exactly
    k* = min(T, max(0, ceil(a/tau - a - b))) questions; a fixed-s planner asks T or 0.
P3 (one-step over-asking bound): when nominal (s_nom) asks but the true-E[s] policy stops,
    the one-step excess cost is c(q*) - E[s] G_q* and is < c(q*) (1 - E[s]/s_nom).
"""
from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np

from rclarify.ravoi import RAVoI, UserPrior, reply_kernel
from rclarify.sandbox import binary_problem, skewed_prior

OUT = ROOT / "experiments" / "theory"
OUT.mkdir(parents=True, exist_ok=True)


def gains(ag, prior, W, b):
    R0 = ag._terminal_best(b)[1]
    G = []
    for q in ag.p.questions:
        exp = 0.0
        for r in range(q.n_answers):
            lik = np.stack([reply_kernel(q, e)[:, r] for e in prior.etas], axis=1)
            Wr = W.sum(axis=0) * lik
            pr = Wr.sum()
            if pr > 0:
                exp += pr * ag._terminal_best(Wr.sum(axis=1) / pr)[1]
        G.append(R0 - exp)
    return np.array(G), R0


def one_step_value(ag, W, t, qi):
    q = ag.p.questions[qi]
    v = float(q.cost)
    for r in range(q.n_answers + 1):
        W2, pr = ag.update(W, t, q, r)
        if pr > 1e-14:
            v += pr * ag._terminal_best(ag.marginal(W2))[1]
    return v


def case(rng):
    top = rng.uniform(0.3, 0.8); c = rng.uniform(0.5, 4.0); cc = rng.uniform(1.0, 6.0)
    a = rng.uniform(0.5, 6.0); bb = rng.uniform(0.5, 6.0); T = int(rng.integers(2, 6))
    P = binary_problem(high_stakes=(3,), abstain_cost=15.0, cond_k=(2,), cond_cost=cc, ask_cost=c)
    P.horizon = T
    prior = UserPrior(a, bb, (0.0, 0.15), (0.7, 0.3))
    return P, skewed_prior(8, top), prior, a, bb, T


def main(n=300, seed=1):
    rng = np.random.default_rng(seed)
    rows1, rows2, rows3 = [], [], []
    for i in range(n):
        P, b, prior, a, bb, T = case(rng)
        ag = RAVoI(P, prior, b, depth=1)
        W, t = ag.initial_state()
        G, R0 = gains(ag, prior, W, b)
        Es = a / (a + bb)
        # P1: Lemma A identity for every question
        err = max(abs((R0 - one_step_value(ag, W, t, qi) + P.questions[qi].cost) - Es * G[qi])
                  for qi in range(len(P.questions)))
        rows1.append({"case": i, "max_abs_err": err})
        # P2: NULL streak
        pos = [P.questions[k].cost / G[k] for k in range(len(G)) if G[k] > 1e-12]
        tau = min(pos) if pos else math.inf
        x = a / tau - a - bb if tau < math.inf else -1
        pred = min(T, max(0, math.ceil(x - 1e-12)))
        Wc, tc, asked = W, 0, 0
        while tc < T:
            act = ag.act(Wc, tc)
            if act.kind != "ask":
                break
            q = P.questions[act.index]
            Wc, _ = ag.update(Wc, tc, q, q.n_answers)
            tc += 1; asked += 1
        fixed = RAVoI(P, UserPrior(a, bb, prior.etas, prior.eta_prior, s_fixed=Es), b, depth=1)
        Wf, tf, asked_f = fixed.initial_state()[0], 0, 0
        while tf < T:
            act = fixed.act(Wf, tf)
            if act.kind != "ask":
                break
            q = P.questions[act.index]
            Wf, _ = fixed.update(Wf, tf, q, q.n_answers)
            tf += 1; asked_f += 1
        rows2.append({"case": i, "a": a, "b": bb, "T": T, "tau": tau, "pred_k": pred, "obs_k": asked,
                      "fixed_s_k": asked_f, "agree": pred == asked})
        # P3: over-asking bound, nominal s_nom in (Es, 1]
        s_nom = rng.uniform(Es, 1.0)
        nom = RAVoI(P, UserPrior(a, bb, prior.etas, prior.eta_prior, s_fixed=s_nom), b, depth=1)
        an = nom.act(*nom.initial_state())
        at = ag.act(W, 0)
        if an.kind == "ask" and at.kind != "ask":
            qi = an.index
            excess = one_step_value(ag, W, 0, qi) - R0
            bound = P.questions[qi].cost * (1 - Es / s_nom)
            rows3.append({"case": i, "Es": Es, "s_nom": s_nom, "excess": excess,
                          "closed_form": P.questions[qi].cost - Es * G[qi], "bound": bound,
                          "holds": excess <= bound + 1e-9})
    for name, rows in (("p1_lemma_a", rows1), ("p2_null_streak", rows2), ("p3_overask_bound", rows3)):
        with open(OUT / f"{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("P1 max |VoI - E[s]G| =", max(r["max_abs_err"] for r in rows1))
    print("P2 agree", sum(r["agree"] for r in rows2), "/", n,
          "| mean questions to an always-NULL user: RA-VoI", np.mean([r["obs_k"] for r in rows2]),
          "fixed-s", np.mean([r["fixed_s_k"] for r in rows2]))
    print("P3 over-ask cases", len(rows3), "bound holds", sum(r["holds"] for r in rows3),
          "| max |excess - closed form|", max((abs(r["excess"] - r["closed_form"]) for r in rows3), default=0))


if __name__ == "__main__":
    main()
