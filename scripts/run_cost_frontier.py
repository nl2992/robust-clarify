"""Decision-cost frontier over the question price c in the sandbox (expansion plan N4).

    python scripts/run_cost_frontier.py -> experiments/frontier/frontier.csv

A fixed cap of k questions is the cheapest ClarifyBench agent on a sample where coverage does not respond to
questions. In the sandbox, coverage does respond, so we sweep the question cost c and compare RA-VoI (R021
settings, untouched) with nominal VoI, caps of 1 and 2 questions (nominal VoI with horizon k), never asking and
the per-user oracle, on the held-out TEST population and on cooperative users.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
from run_ablations import B, COOP, DEPTH, ETAS, KAPPA, LAM, M0, TEST, eta_prior, evaluate, oracle
from rclarify.ravoi import RAVoI, UserPrior
from rclarify.sandbox import binary_problem

OUT = ROOT / "experiments" / "frontier"
OUT.mkdir(parents=True, exist_ok=True)


def problem(c, T=3):
    P = binary_problem(high_stakes=(3,), abstain_cost=15.0, cond_k=(2,), cond_cost=3.0, ask_cost=c)
    P.horizon = T
    return P


def main():
    rows = []
    for c in (0.5, 1.0, 2.0, 3.0, 4.0):
        P = problem(c)
        pols = {
            "RA-VoI": RAVoI(P, UserPrior(LAM * M0, LAM * (1 - M0), ETAS, eta_prior(ETAS, KAPPA)), B, DEPTH),
            "nominal VoI": RAVoI(P, UserPrior(1, 1, etas=(0.0,), s_fixed=0.9), B, DEPTH),
            "cap-1 (nominal, T=1)": RAVoI(problem(c, 1), UserPrior(1, 1, etas=(0.0,), s_fixed=0.9), B, 1),
            "cap-2 (nominal, T=2)": RAVoI(problem(c, 2), UserPrior(1, 1, etas=(0.0,), s_fixed=0.9), B, 2),
            "never ask": RAVoI(P, UserPrior(1, 1, etas=(0.0,), s_fixed=0.9), B, depth=0),
        }
        for name, a in pols.items():
            t, co = evaluate(a, TEST), evaluate(a, COOP)
            rows.append(dict(c=c, policy=name, test=t.cost, coop=co.cost, q_test=t.questions, q_coop=co.questions))
        t, co = oracle(P, TEST), oracle(P, COOP)
        rows.append(dict(c=c, policy="per-user oracle", test=t.cost, coop=co.cost, q_test=t.questions, q_coop=co.questions))
        for r in rows[-6:]:
            print(f"c={c:<4} {r['policy']:22s} test {r['test']:6.2f} coop {r['coop']:6.2f} q {r['q_test']:.2f}/{r['q_coop']:.2f}", flush=True)
    with open(OUT / "frontier.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
