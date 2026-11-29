"""Data figures in the figures4papers house style: theory, over-asking, sessions, horizon, ClarifyBench."""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from figstyle import PALETTE as P, ROLE, apply_style, finalize

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments"
apply_style(15)
LW = 2.6


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


# ---------- theory: one non-answer flips ask -> stop ----------
def fig_theory():
    fig, ax = plt.subplots(1, 2, figsize=(13.5, 4.8), gridspec_kw={"width_ratios": [1.25, 1]})
    a = ax[0]
    k = np.arange(0, 7)
    A, B, tau = 1.5, 0.5, 0.42
    es = A / (A + B + k)
    asks = es > tau
    a.plot(k, es, color=ROLE["ours"], lw=LW, marker="o", ms=9, label="RA-VoI: E[s] = a / (a + b + k)", zorder=3)
    a.scatter(k[~asks], es[~asks], s=110, facecolor="white", edgecolor=ROLE["ours"], lw=2.2, zorder=4)
    a.axhline(A / (A + B), color=ROLE["baseline"], lw=LW, ls="-", label="fixed-s planner: E[s] never moves")
    a.axhline(tau, color="#555555", lw=2, ls="--")
    a.text(6.1, tau + 0.015, "τ = min c(q) / G_q", ha="right", va="bottom", fontsize=13, color="#555555")
    kstar = int(np.ceil(A / tau - A - B))
    a.axvspan(-0.3, kstar - 0.5, color=P["blue_light"], alpha=0.55, lw=0)
    a.text((kstar - 0.8) / 2, 0.22, f"asks\n(k* = {kstar} questions)", ha="center", fontsize=13, color=ROLE["ours"], fontweight="bold")
    a.text((kstar + 6) / 2 + 0.3, 0.52, "stops: conditional\nanswer or commit", ha="center", fontsize=13, color="#333333")
    a.set_xlim(-0.3, 6.3); a.set_ylim(0.15, 1.0)
    a.set_xlabel("non-answers so far, k"); a.set_ylabel("posterior mean answer rate")
    a.legend(loc="upper right", fontsize=11.5)
    a.text(-0.12, 1.04, "a", transform=a.transAxes, fontsize=24, fontweight="bold")
    b = ax[1]
    r = rows(EXP / "theory" / "p3_overask_bound.csv")
    ex = np.array([float(x["excess"]) for x in r]); bd = np.array([float(x["bound"]) for x in r])
    m = max(bd.max(), ex.max()) * 1.05
    b.fill_between([0, m], [0, m], [m, m], color=P["green_1"], lw=0)
    b.plot([0, m], [0, m], color="#555555", lw=2, ls="--")
    b.scatter(bd, ex, s=46, color=ROLE["baseline"], edgecolor="white", lw=0.6, zorder=3)
    b.text(0.05 * m, 0.88 * m, "bound c(q)(1 − E[s]/s_nom)\nholds in 73 / 73 cases", fontsize=12.5, color="#2E7D32", fontweight="bold")
    b.set_xlim(0, m); b.set_ylim(0, m)
    b.set_xlabel("bound on one-step excess cost"); b.set_ylabel("nominal VoI excess cost")
    b.text(-0.17, 1.04, "b", transform=b.transAxes, fontsize=24, fontweight="bold")
    finalize(fig, "fig_theory")


# ---------- over-asking ----------
def fig_overasking():
    r = rows(EXP / "figures" / "fig1_overasking.csv")
    style = [("nominal", "nominal VoI (assumes s = 0.9)", ROLE["baseline"], "-"),
             ("robust, rho in [0.5", "max-min robust VoI, band [0.5, 0.9]", P["red_2"], "-."),
             ("never", "never ask (= max-min, wide band)", ROLE["reference"], ":"),
             ("oracle", "oracle (knows the channel)", ROLE["ours"], "--")]
    fig, ax = plt.subplots(1, 2, figsize=(13.5, 4.8))
    for a, sweep, xl, letter in ((ax[0], "rho", "true answer rate ρ", "a"), (ax[1], "mislead", "misleading-reply rate μ (ρ + μ = 0.8)", "b")):
        for key, lab, col, ls in style:
            pts = sorted((float(x["x"]), float(x["cost"])) for x in r if x["sweep"] == sweep and x["policy"].startswith(key))
            a.plot(*zip(*pts), color=col, lw=LW, ls=ls, label=lab)
        a.set_xlabel(xl); a.set_ylabel("expected decision cost")
        a.text(-0.13, 1.04, letter, transform=a.transAxes, fontsize=24, fontweight="bold")
    ax[0].legend(fontsize=11.5, loc="upper right")
    finalize(fig, "fig_overasking")


# ---------- sessions ----------
def fig_sessions():
    r = rows(EXP / "sessions" / "sessions.csv")
    pols = {"RA-VoI carry s+eta (kappa=0.1)": ("RA-VoI, carry s and η", ROLE["ours"], "-", "o"),
            "RA-VoI carry s only (kappa=0.1)": ("RA-VoI, carry s only", P["blue_secondary"], "--", "s"),
            "RA-VoI no carry-over (kappa=0.1)": ("RA-VoI, no carry-over", P["green_3"], "-", "^"),
            "nominal VoI": ("nominal VoI", ROLE["baseline"], "-", None),
            "never ask": ("never ask", ROLE["reference"], ":", None),
            "per-user oracle": ("per-user oracle", "#222222", "--", None)}
    pops = [("TEST", "held-out population"), ("cooperative", "cooperative users"), ("high-eta (eta=0.2)", "users with η = 0.2")]
    fig, ax = plt.subplots(1, 4, figsize=(21, 4.8), gridspec_kw={"width_ratios": [1, 1, 1, 0.62]})
    for i, (a, (pk, title)) in enumerate(zip(ax, pops)):
        for pol, (lab, col, ls, mk) in pols.items():
            ys = [float(x["cost"]) for x in r if x["population"] == pk and x["policy"] == pol]
            a.plot(range(1, len(ys) + 1), ys, color=col, lw=LW, ls=ls, marker=mk, ms=8, label=lab)
        a.set_title(title, fontsize=15); a.set_xlabel("session"); a.set_xticks(range(1, 7))
        if i == 0:
            a.set_ylabel("expected decision cost")
        a.text(-0.12, 1.06, "abc"[i], transform=a.transAxes, fontsize=24, fontweight="bold")
    h, l = ax[0].get_legend_handles_labels()
    ax[3].axis("off"); ax[3].legend(h, l, loc="center left", fontsize=13)
    finalize(fig, "fig_sessions")


# ---------- horizon ablation ----------
def fig_horizon():
    r = [x for x in rows(EXP / "ablations" / "ablations.csv") if x["axis"] == "horizon T"]
    pols = {"RA-VoI": (ROLE["ours"], "-", "o"), "nominal VoI": (ROLE["baseline"], "-", "s"),
            "update-off": (P["green_3"], "--", "^"), "never ask": (ROLE["reference"], ":", None),
            "per-user oracle": ("#222222", "--", None)}
    fig, ax = plt.subplots(figsize=(6.6, 4.8))
    for pol, (col, ls, mk) in pols.items():
        pts = sorted((int(x["value"]), float(x["C_test"])) for x in r if x["policy"] == pol)
        ax.plot(*zip(*pts), color=col, lw=LW, ls=ls, marker=mk, ms=8, label=pol)
    ax.annotate("−16.3%", xy=(5, 12.29), xytext=(4.55, 13.35), fontsize=13, color=ROLE["ours"], fontweight="bold",
                arrowprops=dict(arrowstyle="<->", color=ROLE["ours"], lw=1.6), ha="center")
    ax.set_xlabel("question budget T"); ax.set_ylabel("expected decision cost"); ax.set_xticks([2, 3, 4, 5])
    ax.legend(fontsize=11.5, loc="upper left")
    finalize(fig, "fig_horizon")


# ---------- ClarifyBench ----------
def fig_clarifybench():
    bad = {"448fca88", "64abbd0e"}
    agents = [("baseline", "clarifybench_pilot", ROLE["baseline_light"], ""), ("cap-1", "clarifybench_cap1", P["neutral"], "//"),
              ("persona", "clarifybench_persona", P["green_2"], ""), ("RA-VoI", "clarifybench_ravoi_tau0.6_a1.5_b0.5", ROLE["ours"], "")]
    stats = {}
    # paired comparison: only tasks finished by every agent (runs can stop at the Codex quota mid-batch)
    common = set.intersection(*({x["task"] for x in rows(EXP / d / "per_task.csv")} for _, d, _, _ in agents)) - bad
    for name, d, _, _ in agents:
        rr = [x for x in rows(EXP / d / "per_task.csv") if x["task"] in common]
        for cond in ("clean", "s0.5_eta0.1"):
            c = [x for x in rr if x["condition"] == cond]
            stats[(name, cond)] = (np.mean([float(x["questions"]) for x in c]), np.mean([float(x["coverage_success"]) for x in c]), len(c))
    fig, ax = plt.subplots(1, 3, figsize=(17, 4.9), gridspec_kw={"width_ratios": [1, 1, 0.5]})
    for j, (metric, ylab) in enumerate(((0, "clarification questions per task"), (1, "coverage success"))):
        a = ax[j]
        w = 0.19
        for i, (name, _, col, hatch) in enumerate(agents):
            vals = [stats[(name, c)][metric] for c in ("clean", "s0.5_eta0.1")]
            xs = np.arange(2) + (i - 1.5) * w
            bars = a.bar(xs, vals, w, color=col, edgecolor="black", lw=1.5, hatch=hatch, label=name)
            for x, v in zip(xs, vals):
                a.text(x, v + 0.02, f"{v:.2f}", ha="center", va="bottom", fontsize=11)
        a.set_xticks([0, 1]); a.set_xticklabels(["cooperative user", "noisy user (s = 0.5, η = 0.1)"])
        a.set_ylabel(ylab); a.set_ylim(0, 1.25 if metric == 0 else 0.5)
        a.text(-0.12, 1.04, "ab"[j], transform=a.transAxes, fontsize=24, fontweight="bold")
    n = stats[("RA-VoI", "clean")][2]
    ax[2].text(0.0, 0.12, f"n = {n} tasks\n(2 mislabelled\ntasks excluded)", transform=ax[2].transAxes, fontsize=12, color="#555555")
    h, l = ax[0].get_legend_handles_labels()
    ax[2].axis("off"); ax[2].legend(h, l, loc="center left", fontsize=13)
    finalize(fig, "fig_clarifybench")


if __name__ == "__main__":
    fig_theory(); fig_overasking(); fig_sessions(); fig_horizon(); fig_clarifybench()
