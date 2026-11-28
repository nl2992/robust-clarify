"""R025: returning users with outcome feedback across sessions.

    python -I scripts/run_sessions.py -> experiments/sessions/sessions.csv, sessions.png
"""
from __future__ import annotations

import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import run_ablations as A
from rclarify.ravoi import RAVoI, UserPrior, evaluate_user
from rclarify.sessions import SessionAgent, evaluate_sessions

OUT = ROOT / "experiments" / "sessions"
OUT.mkdir(parents=True, exist_ok=True)
N = 6
POPS = {"TEST": A.TEST, "cooperative": A.COOP,
        "high-eta (eta=0.2)": A.pop([(0.95, .4), (0.5, .3), (0.2, .3)], [(0.2, 1.0)])}


def pop_sessions(sa, population):
    tot = [0.0] * N
    for w, s, e in population:
        for i, c in enumerate(evaluate_sessions(sa, s, e, N)):
            tot[i] += w * c
    return tot


def flat(agent, population):
    return [sum(w * evaluate_user(agent, s, e).cost for w, s, e in population)] * N


def main():
    t0 = time.time()
    P = A.problem(3)
    rows = []
    for kappa in (0.1, 1.0):
        prior = UserPrior(A.LAM * A.M0, A.LAM * (1 - A.M0), A.ETAS, A.eta_prior(A.ETAS, kappa))
        variants = {f"RA-VoI carry s+eta (kappa={kappa})": SessionAgent(P, prior, A.B, A.DEPTH, True, True),
                    f"RA-VoI carry s only (kappa={kappa})": SessionAgent(P, prior, A.B, A.DEPTH, True, False),
                    f"RA-VoI no carry-over (kappa={kappa})": SessionAgent(P, prior, A.B, A.DEPTH, False, False)}
        for name, sa in variants.items():
            for pn, popu in POPS.items():
                for i, c in enumerate(pop_sessions(sa, popu)):
                    rows.append({"population": pn, "policy": name, "session": i + 1, "cost": c})
            print(name, round(time.time() - t0, 1), flush=True)
    base = A.agents(P)
    for name in ("nominal VoI", "never ask"):
        for pn, popu in POPS.items():
            for i, c in enumerate(flat(base[name], popu)):
                rows.append({"population": pn, "policy": name, "session": i + 1, "cost": c})
    for pn, popu in POPS.items():
        for i, c in enumerate([A.oracle(P, popu).cost] * N):
            rows.append({"population": pn, "policy": "per-user oracle", "session": i + 1, "cost": c})
    with open(OUT / "sessions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    fig, ax = plt.subplots(1, 3, figsize=(17, 4.6))
    for a, pn in zip(ax, POPS):
        for pol in dict.fromkeys(r["policy"] for r in rows):
            ys = [r["cost"] for r in rows if r["population"] == pn and r["policy"] == pol]
            a.plot(range(1, N + 1), ys, marker="o", ls="--" if "kappa=1.0" in pol else "-", label=pol)
        a.set_title(pn, fontsize=9); a.set_xlabel("session"); a.set_ylabel("expected cost"); a.grid(alpha=.3)
    ax[0].legend(fontsize=6.5)
    fig.tight_layout(); fig.savefig(OUT / "sessions.png", dpi=140)
    print("done", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
