"""Stage A sandbox experiments A2-A6 (CPU only, ~1-2 min).

    python -I scripts/run_stage_a.py   -> experiments/stage_a/{*.csv, *.png}
"""
from __future__ import annotations

import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from rclarify.adaptive import BayesAdaptivePlanner, calibrate_channel, minimax_regret_select
from rclarify.channels import Question, ReplyChannel, band, helpful
from rclarify.dp import Planner, Problem, evaluate
from rclarify.sandbox import binary_problem, skewed_prior
from rclarify.voi import ask_threshold_rho

OUT = ROOT / "experiments" / "stage_a"
OUT.mkdir(parents=True, exist_ok=True)
KW = dict(high_stakes=(3,), abstain_cost=15.0, cond_k=())  # conditional answers are studied separately (A5)
P, P0 = binary_problem(**KW), binary_problem(horizon=0, **KW)
B = skewed_prior(8, 0.5)
NOMINAL = helpful(0.9)
_oracle_cache: dict = {}


def cost(pl, K):
    return evaluate(pl, B, K).summary(B)


def oracle(K):
    key = (round(K.rho, 6), round(K.mislead, 6))
    if key not in _oracle_cache:
        _oracle_cache[key] = cost(Planner(P, K), K)
    return _oracle_cache[key]


def write(name, rows):
    with open(OUT / f"{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)


# ---------------- A2a: RC-2 calibration plug-in, homogeneous users ----------------
def a2_calibration(reps=40):
    rng = np.random.default_rng(0)
    rows = []
    for rho, mu in [(0.2, 0.0), (0.5, 0.0), (0.8, 0.0), (0.7, 0.1), (0.5, 0.2)]:
        K = ReplyChannel(rho, mu)
        orc, nom = oracle(K)["cost"], cost(Planner(P, NOMINAL), K)["cost"]
        for n in [0, 5, 10, 20, 50, 100, 500]:
            cs = []
            for _ in range(reps if n > 0 else 1):
                Kh = calibrate_channel(rho, mu, n, rng)
                cs.append(cost(Planner(P, Kh), K)["cost"])
            rows.append({"rho": rho, "mu": mu, "n_calib": n, "rc2_cost": np.mean(cs), "rc2_cost_sd": np.std(cs),
                         "oracle_cost": orc, "nominal_cost": nom,
                         "rc2_gap_pct": 100 * (np.mean(cs) - orc) / orc, "nominal_gap_pct": 100 * (nom - orc) / orc})
    write("a2_calibration", rows)
    return rows


# ---------------- A2b + A6: within-dialogue Bayes-adaptive, homogeneous and mixed users ----------------
def a2b_a6_adaptive():
    rows = []
    ba_unif = BayesAdaptivePlanner(P, 1.0, 1.0)
    rhos = np.round(np.linspace(0.05, 1.0, 20), 3)
    nom = Planner(P, NOMINAL)
    never = Planner(P0, NOMINAL)
    for r in rhos:
        K = helpful(float(r))
        rows.append({"setting": "homogeneous", "rho": r, "nominal": cost(nom, K)["cost"], "never_ask": cost(never, K)["cost"],
                     "bayes_adaptive_unif": ba_unif.evaluate(B, float(r)).summary(B)["cost"], "oracle": oracle(K)["cost"]})
    write("a2b_bayes_adaptive", rows)

    # A6: population = 60% reliable (rho=0.9), 40% unreliable (rho=0.15)
    comps, w = (0.9, 0.15), (0.6, 0.4)
    m = sum(c * x for c, x in zip(comps, w)); v = sum(x * (c - m) ** 2 for c, x in zip(comps, w))
    k = m * (1 - m) / v - 1                       # moment-matched Beta
    ba_mm = BayesAdaptivePlanner(P, m * k, (1 - m) * k)
    pols = {"nominal (rho=0.9)": lambda r: cost(nom, helpful(r))["cost"],
            "never ask": lambda r: cost(never, helpful(r))["cost"],
            f"population-mean plug-in (rho={m:.2f})": (lambda pl: (lambda r: cost(pl, helpful(r))["cost"]))(Planner(P, helpful(m))),
            "Bayes-adaptive, uniform prior": lambda r: ba_unif.evaluate(B, r).summary(B)["cost"],
            f"Bayes-adaptive, population prior Beta({m*k:.2f},{(1-m)*k:.2f})": lambda r: ba_mm.evaluate(B, r).summary(B)["cost"],
            "per-user oracle": lambda r: oracle(helpful(r))["cost"]}
    het = []
    for name, f in pols.items():
        per = [f(c) for c in comps]
        het.append({"policy": name, "cost_reliable": per[0], "cost_unreliable": per[1],
                    "population_cost": sum(x * c for x, c in zip(w, per))})
    write("a6_heterogeneous", het)
    return rows, het


# ---------------- A3: minimax-regret selection ----------------
def a3_minimax_regret():
    grid = [ReplyChannel(r, mu) for r in np.round(np.arange(0.1, 1.01, 0.1), 2) for mu in (0.0, 0.1, 0.2) if r + mu <= 1]
    fam = {f"plug-in(rho={K.rho},mu={K.mislead})": Planner(P, K) for K in grid}
    fam["never ask"] = Planner(P0, NOMINAL)
    fam["max-min robust (rho in [0.1,1], mu in [0,0.2])"] = Planner(P, NOMINAL, band(0.1, 1.0, 0.0, 0.2))
    fam["max-min robust (rho in [0.5,0.9])"] = Planner(P, NOMINAL, band(0.5, 0.9))
    best, table = minimax_regret_select(P, B, fam, grid)
    rows = [{"policy": k, "max_regret": v, "selected": k == best,
             "max_regret_pct_of_mean_oracle": 100 * v / np.mean([oracle(K)["cost"] for K in grid])}
            for k, v in sorted(table.items(), key=lambda kv: kv[1])]
    write("a3_minimax_regret_table", rows)
    curve = []
    for K in grid:
        curve.append({"rho": K.rho, "mu": K.mislead, "oracle": oracle(K)["cost"],
                      "minimax_regret": cost(fam[best], K)["cost"],
                      "minimax_regret_questions": cost(fam[best], K)["questions"],
                      "nominal": cost(fam["plug-in(rho=0.9,mu=0.0)"], K)["cost"],
                      "maxmin": cost(fam["max-min robust (rho in [0.1,1], mu in [0,0.2])"], K)["cost"],
                      "never_ask": cost(fam["never ask"], K)["cost"]})
    write("a3_minimax_regret_curve", curve)
    return best, rows, curve


# ---------------- A4: theory checks ----------------
def a4_theory():
    rows = []
    # (i) one-step closed-form threshold rho* = c / (p_err L) vs DP switch point
    for top, L, c in [(0.7, 20, 2), (0.5, 20, 2), (0.7, 10, 1), (0.8, 40, 3), (0.6, 20, 5)]:
        n = 4
        loss = np.full((n, n), float(L)); np.fill_diagonal(loss, 0.0)
        prob = Problem(loss, [Question((0, 1, 2, 3), c, "which")], horizon=1)
        b = np.full(n, (1 - top) / (n - 1)); b[0] = top
        rho_star = ask_threshold_rho(1 - top, L, c)
        grid = np.linspace(0, 1, 2001)
        asks = [Planner(prob, helpful(float(r))).act(b, 0).kind == "ask" for r in grid]
        switch = grid[int(np.argmax(asks))] if any(asks) else np.nan
        # nominal (assumes 0.9) excess at rho below threshold, vs formula c - rho * p_err * L
        r_low = rho_star / 2
        nomp = Planner(prob, helpful(0.9))
        exc = evaluate(nomp, b, helpful(r_low)).summary(b)["cost"] - Planner(prob, helpful(r_low)).value(b) if rho_star < 0.9 else np.nan
        rows.append({"check": "one-step threshold", "top": top, "L": L, "c": c, "rho_star_formula": rho_star,
                     "rho_switch_dp": switch, "abs_err": abs(rho_star - switch) if rho_star <= 1 else np.nan,
                     "excess_dp_at_rho_star/2": exc, "excess_formula": c - r_low * (1 - top) * L if rho_star < 0.9 else np.nan})
    write("a4_theory_checks", rows)
    # (ii) H-step over-asking gap vs overestimate (rho_hat - rho_true), binary sandbox
    gap = []
    for rh in (0.6, 0.75, 0.9, 1.0):
        pl = Planner(P, helpful(rh))
        for r in np.round(np.linspace(0.05, rh, 12), 3):
            gap.append({"rho_hat": rh, "rho_true": r, "overestimate": rh - r,
                        "excess_cost": cost(pl, helpful(float(r)))["cost"] - oracle(helpful(float(r)))["cost"],
                        "questions_nominal": cost(pl, helpful(float(r)))["questions"],
                        "bound_H_times_c": P.horizon * P.questions[0].cost})
    write("a4_overasking_gap", gap)
    return rows, gap


# ---------------- A5: conditional answer vs ask ----------------
def a5_conditional():
    rows = []
    for cc in (1.0, 2.0, 3.0, 5.0, 8.0):
        for mu in (0.0, 0.1, 0.2, 0.3):
            K = ReplyChannel(0.7, mu)
            with_c = binary_problem(high_stakes=(3,), abstain_cost=15.0, cond_k=(2, 3), cond_cost=cc)
            without = binary_problem(high_stakes=(3,), abstain_cost=15.0, cond_k=())
            pw, po = Planner(with_c, K), Planner(without, K)
            ew, eo = evaluate(pw, B, K).summary(B), evaluate(po, B, K).summary(B)
            rows.append({"cond_cost": cc, "mu": mu, "cost_with_conditional": ew["cost"], "cost_without": eo["cost"],
                         "saving_pct": 100 * (eo["cost"] - ew["cost"]) / eo["cost"],
                         "first_action": str(pw.act(B, 0)), "questions_with": ew["questions"], "questions_without": eo["questions"]})
    write("a5_conditional", rows)
    return rows


def plots(a2, a2b, a3curve, gap, a5):
    fig, ax = plt.subplots(2, 2, figsize=(12, 8.5))
    a = ax[0, 0]
    for (rho, mu) in dict.fromkeys((r["rho"], r["mu"]) for r in a2):
        pts = [(r["n_calib"], r["rc2_gap_pct"]) for r in a2 if r["rho"] == rho and r["mu"] == mu and r["n_calib"] > 0]
        nom = next(r["nominal_gap_pct"] for r in a2 if r["rho"] == rho and r["mu"] == mu)
        l, = a.plot(*zip(*pts), marker="o", ms=3, label=f"RC-2 plug-in, rho={rho}, mu={mu} (nominal: +{nom:.0f}%)")
    a.set_xscale("log"); a.set_xlabel("# labelled calibration replies"); a.set_ylabel("cost gap vs oracle (%)")
    a.set_title("A2a: RC-2 calibration closes the gap"); a.legend(fontsize=6.5); a.grid(alpha=.3)
    a = ax[0, 1]
    xs = [r["rho"] for r in a2b]
    for k, lab in [("nominal", "nominal (rho=0.9)"), ("never_ask", "never ask"),
                   ("bayes_adaptive_unif", "Bayes-adaptive (within dialogue)"), ("oracle", "oracle")]:
        a.plot(xs, [r[k] for r in a2b], marker="o", ms=3, label=lab, ls="--" if k == "oracle" else "-")
    a.set_xlabel("true rho"); a.set_ylabel("expected decision cost"); a.set_title("A2b: within-dialogue adaptation (horizon 3)")
    a.legend(fontsize=7); a.grid(alpha=.3)
    a = ax[1, 0]
    for mu in (0.0, 0.1, 0.2):
        pts = [r for r in a3curve if r["mu"] == mu]
        x = [r["rho"] for r in pts]
        a.plot(x, [r["nominal"] - r["oracle"] for r in pts], ls=":", marker=".", label=f"nominal regret, mu={mu}")
        a.plot(x, [r["minimax_regret"] - r["oracle"] for r in pts], marker="o", ms=3, label=f"minimax-regret pick, mu={mu}")
        a.plot(x, [r["maxmin"] - r["oracle"] for r in pts], ls="--", label=f"max-min regret, mu={mu}")
    a.set_xlabel("true rho"); a.set_ylabel("regret vs channel-oracle"); a.set_title("A3: minimax-regret vs nominal vs max-min")
    a.legend(fontsize=6); a.grid(alpha=.3)
    a = ax[1, 1]
    for rh in dict.fromkeys(r["rho_hat"] for r in gap):
        pts = [(r["overestimate"], r["excess_cost"]) for r in gap if r["rho_hat"] == rh]
        a.plot(*zip(*pts), marker="o", ms=3, label=f"assumed rho={rh}")
    a.set_xlabel("overestimate rho_hat - rho_true"); a.set_ylabel("excess cost vs oracle")
    a.set_title("A4: over-asking gap grows with the overestimate"); a.legend(fontsize=7); a.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(OUT / "stage_a.png", dpi=150)


if __name__ == "__main__":
    t = time.time()
    a2 = a2_calibration(); print("A2a", round(time.time() - t, 1))
    a2b, het = a2b_a6_adaptive(); print("A2b/A6", round(time.time() - t, 1))
    best, a3tab, a3curve = a3_minimax_regret(); print("A3", best, round(time.time() - t, 1))
    a4, gap = a4_theory(); print("A4", round(time.time() - t, 1))
    a5 = a5_conditional(); print("A5", round(time.time() - t, 1))
    plots(a2, a2b, a3curve, gap, a5)
    print("done", OUT)
