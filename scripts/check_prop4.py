"""Numerical check of Proposition 4 (switch, not stop) in notes/theory.md.

    python scripts/check_prop4.py  -> experiments/theory/p4_switch.csv

With group propensities u independent of (theta, eta) and a perfect reader:
 (a) one-step VoI(q) = E[s_{g(q)}] G_q, with G_q the same gain as in Lemma 1;
 (b) with independent groups (rho = 0) a NULL on group g leaves E[s_g'] unchanged for g' != g, so every
     question in another group that was worth asking stays worth asking;
 (c) a shared-s agent (rho = 1) facing the same NULL lowers E[s] for all groups, and stops whenever
     a/(a+b+1) <= tau, even when a question in another group is still worth asking for the grouped agent.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np

from rclarify.answerability import GroupedRAVoI, UserTypePrior
from rclarify.channels import Question
from rclarify.ravoi import reply_kernel
from rclarify.sandbox import binary_problem

OUT = ROOT / "experiments" / "theory"
OUT.mkdir(parents=True, exist_ok=True)


def gain(ag, W, qi):
    q = ag.p.questions[qi]
    Wt = W.sum(axis=0)                                   # (theta, eta)
    R0 = ag._terminal_best(Wt.sum(axis=1))[1]
    exp = 0.0
    for r in range(q.n_answers):
        Wr = Wt * ag._K[qi][:, :, r]
        pr = Wr.sum()
        if pr > 0:
            exp += pr * ag._terminal_best(Wr.sum(axis=1) / pr)[1]
    return R0 - exp


def one_step_voi(ag, W, qi):
    R0 = ag._terminal_best(ag.marginal(W))[1]
    q = ag.p.questions[qi]
    exp = 0.0
    for r in range(q.n_answers + 1):
        W2, pr = ag.update(W, qi, r)
        if pr > 1e-14:
            exp += pr * ag._terminal_best(ag.marginal(W2))[1]
    return R0 - exp


def main(n=200, seed=0):
    rng = np.random.default_rng(seed)
    rows, ok_a, ok_b, n_switch = [], 0, 0, 0
    for i in range(n):
        P = binary_problem(wrong_loss=float(rng.uniform(5, 30)), high_stakes=(int(rng.integers(8)),),
                           high_loss=float(rng.uniform(30, 80)), ask_cost=float(rng.uniform(0.5, 4)),
                           abstain_cost=float(rng.uniform(8, 20)), cond_k=(2,), cond_cost=float(rng.uniform(1, 5)))
        P.questions = [Question(tuple((th & 1) + 2 * ((th >> 1) & 1) for th in range(8)), float(rng.uniform(0.5, 4)), "open")] + list(P.questions)
        groups = (0, 1, 1, 1)
        b0 = rng.dirichlet(np.ones(8))
        m0, lam = float(rng.uniform(0.4, 0.95)), float(rng.uniform(1, 6))
        etas = (0.0, 0.1, 0.25)
        res = {}
        for rho in (0.0, 1.0):
            ag = GroupedRAVoI(P, groups, UserTypePrior(2, m0=m0, lam=lam, rho=rho, etas=etas), b0, depth=1)
            W, _ = ag.initial_state()
            Es = ag.mean_s(W)
            err = max(abs(one_step_voi(ag, W, qi) - Es[groups[qi]] * gain(ag, W, qi)) for qi in range(4))
            W1, _ = ag.update(W, 0, P.questions[0].n_answers)          # NULL to the open question
            Es1 = ag.mean_s(W1)
            worth0 = [qi for qi in (1, 2, 3) if Es[1] * gain(ag, W, qi) > P.questions[qi].cost + 1e-12]
            worth1 = [qi for qi in (1, 2, 3) if Es1[1] * gain(ag, W1, qi) > P.questions[qi].cost + 1e-12]
            res[rho] = dict(err=err, Es=Es, Es1=Es1, worth0=worth0, worth1=worth1,
                            act=str(ag.act(W, 0)), act1=str(ag.act(W1, 1)))
        a = max(res[0.0]["err"], res[1.0]["err"]) < 1e-9
        b = abs(res[0.0]["Es1"][1] - res[0.0]["Es"][1]) < 1e-9 and set(res[0.0]["worth0"]) <= set(res[0.0]["worth1"])
        ok_a += a; ok_b += b
        sw = res[0.0]["act"] == "ask[0]" and res[0.0]["act1"].startswith("ask") and not res[1.0]["act1"].startswith("ask") \
            and res[1.0]["act"] == "ask[0]"
        n_switch += sw
        rows.append(dict(i=i, err_grouped=res[0.0]["err"], err_shared=res[1.0]["err"], a_ok=a, b_ok=b,
                         grouped_first=res[0.0]["act"], grouped_after_null=res[0.0]["act1"],
                         shared_first=res[1.0]["act"], shared_after_null=res[1.0]["act1"], switch_vs_stop=sw))
    with open(OUT / "p4_switch.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"(a) per-question factorisation: {ok_a}/{n}; max err {max(max(r['err_grouped'], r['err_shared']) for r in rows):.1e}")
    print(f"(b) independent groups keep other-group questions worth asking after a NULL: {ok_b}/{n}")
    both_open = sum(r["grouped_first"] == "ask[0]" and r["shared_first"] == "ask[0]" for r in rows)
    print(f"(c) both agents open with the open question in {both_open}; grouped switches while shared stops in {n_switch}")


if __name__ == "__main__":
    main()
