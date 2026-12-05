"""Question-dependent answerability in the sandbox (tracker R031).

    python scripts/run_answerability.py  -> experiments/answerability/answerability.csv

The sandbox adds one open question ("which of these four do you want?", 4 labels, covering bits 0 and 1)
to the three yes/no questions. The open question is in group 0, the yes/no questions in group 1.
Some users can answer yes/no questions but not open ones. RA-VoI's settings (m0 = 0.75, lambda = 2,
kappa = 0.1, depth 2, T = 3) are kept from R021; only the user-type correlation rho is chosen on DEV.
"""
from __future__ import annotations

import csv
import itertools
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np

from rclarify.answerability import GroupedRAVoI, UserTypePrior, evaluate_grouped, population_prior
from rclarify.channels import Question
from rclarify.sandbox import binary_problem, skewed_prior

OUT = ROOT / "experiments" / "answerability"
OUT.mkdir(parents=True, exist_ok=True)
B = skewed_prior(8, 0.5)
ETAS = (0.0, 0.05, 0.15, 0.3)
M0, LAM, KAPPA, DEPTH = 0.75, 2.0, 0.1, int(__import__("os").environ.get("DEPTH", 2))


def problem(T=3):
    P = binary_problem(high_stakes=(3,), abstain_cost=15.0, cond_k=(2,), cond_cost=3.0)
    open_q = Question(tuple((th & 1) + 2 * ((th >> 1) & 1) for th in range(8)), 2.0, "open")
    P.questions = [open_q] + list(P.questions)
    P.horizon = T
    return P


GROUPS = (0, 1, 1, 1)


def pop(u_types, eta_types):
    return [(wu * we, u, e) for (u, wu), (e, we) in itertools.product(u_types, eta_types)]


ETA_DEV = [(0.0, .6), (0.1, .25), (0.25, .15)]
ETA_TEST = [(0.0, .5), (0.15, .3), (0.3, .2)]
DEV_U = [((0.95, 0.95), .5), ((0.2, 0.85), .2), ((0.15, 0.15), .3)]
DEV = pop([((0.95, 0.95), .5), ((0.2, 0.85), .2), ((0.15, 0.15), .3)], ETA_DEV)
TEST = pop([((0.95, 0.95), .4), ((0.15, 0.9), .3), ((0.2, 0.2), .3)], ETA_TEST)
TEST_SHARED = pop([((0.95, 0.95), .4), ((0.5, 0.5), .3), ((0.2, 0.2), .3)], ETA_TEST)   # groups never differ
CLOSED_ONLY = pop([((0.15, 0.9), 1.0)], ETA_TEST)                                       # answers yes/no only
COOP = [(1.0, (0.95, 0.95), 0.0)]


def eta_prior(kappa):
    w = np.zeros(len(ETAS))
    for e, we in ETA_DEV:
        w[int(np.argmin([abs(e - g) for g in ETAS]))] += we
    return tuple(kappa * w / w.sum() + (1 - kappa) * np.eye(len(ETAS))[0])


def ravoi(P, rho):
    return GroupedRAVoI(P, GROUPS, UserTypePrior(2, m0=M0, lam=LAM, rho=rho, etas=ETAS, eta_prior=eta_prior(KAPPA)), B, DEPTH)


def pop_agent(P, shared):
    return GroupedRAVoI(P, GROUPS, population_prior(DEV_U, 2, smooth=SMOOTH, shared=shared, etas=ETAS,
                                                    eta_prior=eta_prior(KAPPA)), B, DEPTH)


SMOOTH = 0.2


def evaluate(agent, population):
    tot = None
    for w, u, e in population:
        o = evaluate_grouped(agent, u, e).scale(w)
        tot = o if tot is None else tot + o
    return tot


def oracle(P, population):
    tot = None
    for w, u, e in population:
        a = GroupedRAVoI(P, GROUPS, UserTypePrior(2, etas=(e,), point=u), B, depth=3)
        o = evaluate_grouped(a, u, e).scale(w)
        tot = o if tot is None else tot + o
    return tot


def main():
    t0 = time.time()
    P = problem(int(__import__("os").environ.get("T", 3)))
    nominal = GroupedRAVoI(P, GROUPS, UserTypePrior(2, etas=(0.0,), point=(0.9, 0.9)), B, DEPTH)
    never = GroupedRAVoI(P, GROUPS, UserTypePrior(2, etas=(0.0,), point=(0.9, 0.9)), B, depth=0)
    rows = []
    # select rho on DEV under the cooperative budget (<= 1.02 x nominal)
    coop_nom = evaluate(nominal, COOP).cost
    sel = None
    for rho in (1.0, 0.75, 0.5, 0.25, 0.0):
        a = ravoi(P, rho)
        d, c = evaluate(a, DEV).cost, evaluate(a, COOP).cost
        rows.append(dict(population="DEV", policy=f"RA-VoI rho={rho}", cost=d, coop=c, questions=""))
        print(f"rho={rho}: dev {d:.3f} coop {c:.3f} ({time.time()-t0:.0f}s)", flush=True)
        if rho < 1.0 and c <= 1.02 * coop_nom and (sel is None or d < sel[1]):
            sel = (rho, d)
    rho_sel = sel[0] if sel else 0.5
    print("selected rho", rho_sel)
    pols = {"nominal VoI": nominal, "never ask": never, "RA-VoI (shared s)": ravoi(P, 1.0),
            f"RA-VoI (grouped, rho={rho_sel})": ravoi(P, rho_sel),
            "RA-VoI (shared s, dev-calibrated prior)": pop_agent(P, True),
            "RA-VoI (grouped, dev-calibrated prior)": pop_agent(P, False)}
    for pname, popn in (("TEST", TEST), ("closed-only users", CLOSED_ONLY), ("TEST, shared s", TEST_SHARED), ("cooperative", COOP)):
        for name, a in pols.items():
            o = evaluate(a, popn)
            rows.append(dict(population=pname, policy=name, cost=o.cost, coop="", questions=o.questions,
                             p_conditional=o.p_conditional, severe=o.severe))
            print(f"{pname:20s} {name:40s} cost {o.cost:7.3f} q {o.questions:.2f}", flush=True)
        o = oracle(P, popn)
        rows.append(dict(population=pname, policy="per-user oracle", cost=o.cost, coop="", questions=o.questions,
                         p_conditional=o.p_conditional, severe=o.severe))
        print(f"{pname:20s} {'per-user oracle':40s} cost {o.cost:7.3f} q {o.questions:.2f}", flush=True)
    keys = sorted({k for r in rows for k in r})
    with open(OUT / ("answerability.csv" if __import__("os").environ.get("T", "3") == "3" else f"answerability_T{__import__('os').environ['T']}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    print(f"done in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
