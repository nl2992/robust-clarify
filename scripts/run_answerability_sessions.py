"""Returning users with question-dependent answerability (tracker R031b).

    python scripts/run_answerability_sessions.py -> experiments/answerability/sessions.csv

Each user keeps (u, eta) and returns for S sessions with a fresh intent. After a session the agent
carries its posterior over the propensity vector u (a function of per-group answered / null counts).
eta is not carried here, so the comparison isolates learning *how* to ask from learning *whether* to ask.
"""
from __future__ import annotations

import csv
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
from run_answerability import (B, COOP, CLOSED_ONLY, DEPTH, DEV_U, ETAS, GROUPS, KAPPA, OUT, SMOOTH, TEST,
                               TEST_SHARED, eta_prior, problem)
from rclarify.answerability import GroupedRAVoI, add_states, carried_prior, evaluate_grouped_states, population_prior

S = int(os.environ.get("SESSIONS", 4))


def run(P, prior0, population, carry_eta=True):
    per_session = [0.0] * S
    q_session = [0.0] * S
    cache = {}
    for w, u, e in population:
        dist = {None: 1.0}
        for k in range(S):
            nxt = {}
            for key, pm in dist.items():
                pri = prior0 if key is None else carried_prior(prior0, key, carry_eta=carry_eta)
                ck = (key, carry_eta)
                if ck not in cache:
                    cache[ck] = GroupedRAVoI(P, GROUPS, pri, B, DEPTH)
                o, states = evaluate_grouped_states(cache[ck], u, e)
                per_session[k] += w * pm * o.cost
                q_session[k] += w * pm * o.questions
                for c, pc in states.items():
                    tot = add_states(key, c)
                    nxt[tot] = nxt.get(tot, 0.0) + pm * pc
            dist = nxt
    return per_session, q_session


def main():
    t0 = time.time()
    P = problem()
    rows = []
    for pname, popn in (("TEST", TEST), ("closed-only users", CLOSED_ONLY), ("TEST, shared s", TEST_SHARED), ("cooperative", COOP)):
        for name, shared, ce in (("RA-VoI, carry shared s + eta", True, True), ("RA-VoI, carry grouped u only", False, False),
                                 ("RA-VoI, carry grouped u + eta (Ours)", False, True)):
            prior0 = population_prior(DEV_U, 2, smooth=SMOOTH, shared=shared, etas=ETAS, eta_prior=eta_prior(KAPPA))
            c, q = run(P, prior0, popn, carry_eta=ce)
            for k in range(S):
                rows.append(dict(population=pname, policy=name, session=k + 1, cost=c[k], questions=q[k]))
            print(f"{pname:18s} {name:38s} " + " ".join(f"{x:6.3f}" for x in c) + f"  ({time.time()-t0:.0f}s)", flush=True)
    with open(OUT / "sessions.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, list(rows[0])); wr.writeheader(); wr.writerows(rows)


if __name__ == "__main__":
    main()
