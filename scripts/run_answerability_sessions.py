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
    """Sessions in the outer loop, then one carried state at a time: build its agent, evaluate every user
    who reaches that state, and free the agent (its memo is the memory hog)."""
    per_session = [0.0] * S
    q_session = [0.0] * S
    dists = [{None: 1.0} for _ in population]
    for k in range(S):
        nxts = [{} for _ in population]
        keys = {key for d in dists for key in d}
        for key in keys:
            pri = prior0 if key is None else carried_prior(prior0, key, carry_eta=carry_eta)
            agent = GroupedRAVoI(P, GROUPS, pri, B, DEPTH)
            for ui, (w, u, e) in enumerate(population):
                pm = dists[ui].get(key)
                if pm is None:
                    continue
                o, states = evaluate_grouped_states(agent, u, e)
                per_session[k] += w * pm * o.cost
                q_session[k] += w * pm * o.questions
                if k + 1 < S:
                    for c, pc in states.items():
                        tot = add_states(key, c)
                        nxts[ui][tot] = nxts[ui].get(tot, 0.0) + pm * pc
            del agent
        dists = nxts
    return per_session, q_session


def main():
    t0 = time.time()
    P = problem()
    rows = []
    only = [x for x in os.environ.get("POPS", "").split(";") if x]
    pols_skip = set(x for x in os.environ.get("SKIP", "").split(";") if x)
    for pname, popn in (("TEST", TEST), ("closed-only users", CLOSED_ONLY), ("TEST, shared s", TEST_SHARED), ("cooperative", COOP)):
        if only and pname not in only:
            continue
        for name, shared, ce in (("RA-VoI, carry shared s + eta", True, True), ("RA-VoI, carry grouped u only", False, False),
                                 ("RA-VoI, carry grouped u + eta (Ours)", False, True)):
            if name in pols_skip:
                continue
            prior0 = population_prior(DEV_U, 2, smooth=SMOOTH, shared=shared, etas=ETAS, eta_prior=eta_prior(KAPPA))
            c, q = run(P, prior0, popn, carry_eta=ce)
            for k in range(S):
                rows.append(dict(population=pname, policy=name, session=k + 1, cost=c[k], questions=q[k]))
            print(f"{pname:18s} {name:38s} " + " ".join(f"{x:6.3f}" for x in c) + f"  ({time.time()-t0:.0f}s)", flush=True)
    with open(OUT / os.environ.get("OUTNAME", "sessions.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, list(rows[0])); wr.writeheader(); wr.writerows(rows)


if __name__ == "__main__":
    main()
