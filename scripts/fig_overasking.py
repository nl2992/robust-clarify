"""Phase-1 mechanism figure: nominal VoI over-asks when user reliability is overestimated.

    python -I scripts/fig_overasking.py   (writes experiments/figures/fig1_overasking.{png,csv})
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from rclarify.channels import ReplyChannel, band, helpful
from rclarify.dp import Planner, evaluate
from rclarify.sandbox import binary_problem, skewed_prior

KW = dict(high_stakes=(3,), abstain_cost=15.0, cond_k=())  # conditional answers are studied separately (A5)
P, P0 = binary_problem(**KW), binary_problem(horizon=0, **KW)
B = skewed_prior(8, 0.5)
ASSUMED = helpful(0.9)


def policies():
    return {
        "never ask": Planner(P0, ASSUMED),
        "nominal VoI (assumes rho=0.9)": Planner(P, ASSUMED),
        "robust, rho in [0.5, 0.9]": Planner(P, ASSUMED, band(0.5, 0.9)),
        "robust, rho in [0.2, 0.9]": Planner(P, ASSUMED, band(0.2, 0.9)),
    }


def main():
    out = ROOT / "experiments" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    rows, pols = [], policies()
    rhos = np.round(np.linspace(0.05, 1.0, 20), 3)
    for r in rhos:
        true = helpful(float(r))
        for name, pl in {**pols, "oracle (knows true rho)": Planner(P, true)}.items():
            rows.append({"sweep": "rho", "x": r, "policy": name, **evaluate(pl, B, true).summary(B)})
    mus = np.round(np.linspace(0.0, 0.3, 13), 3)
    pols_mu = {"never ask": pols["never ask"], "nominal VoI (assumes rho=0.9)": pols["nominal VoI (assumes rho=0.9)"],
               "robust, rho in [0.5,0.9], mu in [0,0.3]": Planner(P, ASSUMED, band(0.5, 0.9, 0.0, 0.3))}
    for m in mus:
        true = ReplyChannel(0.7, float(m))
        for name, pl in {**pols_mu, "oracle (knows true K)": Planner(P, true)}.items():
            rows.append({"sweep": "mislead", "x": m, "policy": name, **evaluate(pl, B, true).summary(B)})

    with open(out / "fig1_overasking.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

    fig, ax = plt.subplots(1, 3, figsize=(14, 4))
    for sweep, metric, a, xl, yl in [("rho", "cost", ax[0], "true reliability rho", "expected total decision cost"),
                                      ("rho", "questions", ax[1], "true reliability rho", "expected # questions"),
                                      ("mislead", "cost", ax[2], "true misleading-reply prob mu (rho=0.7)", "expected total decision cost")]:
        names = dict.fromkeys(r["policy"] for r in rows if r["sweep"] == sweep)
        for n in names:
            pts = [(r["x"], r[metric]) for r in rows if r["sweep"] == sweep and r["policy"] == n]
            a.plot(*zip(*pts), marker="o", ms=3, label=n, ls="--" if n.startswith("oracle") else "-")
        a.set_xlabel(xl); a.set_ylabel(yl); a.grid(alpha=0.3)
    ax[0].axvline(0.9, color="grey", lw=0.8, ls=":")
    ax[0].legend(fontsize=7); ax[2].legend(fontsize=7)
    fig.suptitle("Synthetic sandbox: 8 intents, 3 yes/no questions (cost 2), wrong answer 20 (60 for a high-stakes intent), horizon 3", fontsize=9)
    fig.tight_layout()
    fig.savefig(out / "fig1_overasking.png", dpi=150)
    print("wrote", out / "fig1_overasking.png")


if __name__ == "__main__":
    main()
