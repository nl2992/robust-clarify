"""Data figures in the figures4papers style (VIGIL line plots, ImmunoStruct / MACL bar plots)."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from figstyle import GREEN, GREYREF, OURS, PALETTE as P, PINK, apply_style, fade_line, finalize, ref_line

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments"
apply_style(20)
BAD = {"448fca88", "64abbd0e"}


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def h_line(color, label, marker="o"):
    return Line2D([0], [0], color=color, lw=3, marker=marker, ms=11, label=label)


def h_ref(label, color="black", alpha=0.3):
    return Line2D([0], [0], color=color, alpha=alpha, lw=4, ls="--", label=label)


def letter(fig, x, y, s):
    fig.text(x, y, s, fontsize=34, fontweight="bold", va="top")


# ---------- theory ----------
def fig_theory():
    fig, ax = plt.subplots(1, 2, figsize=(17, 6.3), gridspec_kw={"width_ratios": [1.2, 1]})
    a = ax[0]
    k = np.arange(0, 7); A, B, tau = 1.5, 0.5, 0.42
    es = A / (A + B + k)
    a.axvspan(-0.3, 1.5, color="#DCE8F5", lw=0)
    ref_line(a, tau)
    a.axhline(A / (A + B), color=PINK, lw=4)
    fade_line(a, k, es, OURS)
    a.text(0.6, 0.2, "asks", ha="center", fontsize=21, color=OURS, fontweight="bold")
    a.text(4.0, 0.47, "stops: conditional answer or commit", ha="center", fontsize=18, color="#333333")
    a.text(6.2, tau - 0.045, r"$\tau=\min_q c(q)/G_q$", ha="right", fontsize=18, color="#555555")
    a.set_xlim(-0.3, 6.3); a.set_ylim(0.15, 0.95)
    a.set_xlabel("Non-answers so far, k"); a.set_ylabel(r"Posterior mean answer rate $\mathbb{E}[s]$")
    a.legend(handles=[h_line(OURS, "RA-VoI"), Line2D([0], [0], color=PINK, lw=4, label="fixed-s planner")],
             loc="upper right", fontsize=17)
    b = ax[1]
    r = rows(EXP / "theory" / "p3_overask_bound.csv")
    ex = np.array([float(x["excess"]) for x in r]); bd = np.array([float(x["bound"]) for x in r])
    m = max(bd.max(), ex.max()) * 1.05
    b.fill_between([0, m], [0, m], [m, m], color="#EAF5E6", lw=0)
    b.plot([0, m], [0, m], color="black", alpha=0.3, lw=4, ls="--")
    b.scatter(bd, ex, s=90, color=PINK, edgecolor="white", lw=0.8, zorder=3)
    b.text(0.05 * m, 0.86 * m, "bound holds\nin 73 / 73 cases", fontsize=19, color="#3C8D3C", fontweight="bold")
    b.set_xlim(0, m); b.set_ylim(0, m)
    b.set_xlabel(r"Bound $c(q)\,(1-\mathbb{E}[s]/s_{\mathrm{nom}})$"); b.set_ylabel("Nominal VoI excess cost")
    letter(fig, 0.0, 1.0, "a"); letter(fig, 0.53, 1.0, "b")
    finalize(fig, "fig_theory", pad=1.5)


# ---------- over-asking ----------
def fig_overasking():
    r = rows(EXP / "figures" / "fig1_overasking.csv")
    fig, ax = plt.subplots(1, 2, figsize=(17, 6.3))
    for a, sweep in ((ax[0], "rho"), (ax[1], "mislead")):
        get = lambda key: sorted((float(x["x"]), float(x["cost"])) for x in r if x["sweep"] == sweep and x["policy"].startswith(key))
        nev = get("never")[0][1]
        ref_line(a, nev)
        for key, col, mk in (("robust, rho in [0.5", GREEN, "s"), ("nominal", PINK, "o")):
            pts = get(key)[::2]
            fade_line(a, *zip(*pts), col, marker=mk, ms=9)
        pts = get("oracle")
        a.plot(*zip(*pts), color="#222222", lw=2.5, ls=":")
        a.set_ylabel("Decision cost ↓")
    ax[0].set_xlabel(r"True answer rate $\rho$"); ax[1].set_xlabel(r"Misleading-reply rate $\mu$  ($\rho+\mu=0.8$)")
    ax[0].legend(handles=[h_ref("never ask"), h_line(PINK, "nominal VoI"), h_line(GREEN, "max-min robust VoI", "s"),
                          Line2D([0], [0], color="#222222", lw=2.5, ls=":", label="oracle")], fontsize=17, loc="upper right")
    letter(fig, 0.0, 1.0, "a"); letter(fig, 0.5, 1.0, "b")
    finalize(fig, "fig_overasking", pad=1.5)


# ---------- sessions ----------
def fig_sessions():
    r = rows(EXP / "sessions" / "sessions.csv")
    pops = [("TEST", "Held-out population"), ("cooperative", "Cooperative users"), ("high-eta (eta=0.2)", r"Users with $\eta=0.2$")]
    fig, ax = plt.subplots(1, 3, figsize=(24, 6.6))
    s = np.arange(1, 7)
    for i, (a, (pk, title)) in enumerate(zip(ax, pops)):
        get = lambda pol: [float(x["cost"]) for x in r if x["population"] == pk and x["policy"] == pol]
        ref_line(a, get("nominal VoI")[0], color=PINK, alpha=0.9)
        ref_line(a, get("per-user oracle")[0])
        fade_line(a, s, get("RA-VoI no carry-over (kappa=0.1)"), "#B5B5B5", marker="^")
        fade_line(a, s, get("RA-VoI carry s only (kappa=0.1)"), GREEN, marker="s")
        fade_line(a, s, get("RA-VoI carry s+eta (kappa=0.1)"), OURS)
        a.set_title(title, fontsize=23); a.set_xlabel("Session with the same user"); a.set_xticks(s)
        if i == 0:
            a.set_ylabel("Decision cost ↓")
        letter(fig, i / 3 + 0.003, 1.02, "abc"[i])
    fig.legend(handles=[h_ref("nominal VoI", PINK, 0.9), h_ref("per-user oracle"), h_line("#B5B5B5", "RA-VoI, no carry-over", "^"),
                        h_line(GREEN, "RA-VoI, carry s", "s"), h_line(OURS, r"RA-VoI, carry $s$ and $\eta$ (Ours)")],
               loc="lower center", ncol=5, fontsize=18, bbox_to_anchor=(0.5, -0.08))
    finalize(fig, "fig_sessions", pad=1.5)


# ---------- horizon ----------
def fig_horizon():
    r = [x for x in rows(EXP / "ablations" / "ablations.csv") if x["axis"] == "horizon T"]
    get = lambda pol: [float(x["C_test"]) for x in sorted(r, key=lambda z: int(z["value"])) if x["policy"] == pol]
    T = np.array([2, 3, 4, 5])
    fig, ax = plt.subplots(figsize=(8.5, 6.6))
    ref_line(ax, get("never ask")[0]); ref_line(ax, get("per-user oracle")[-1], color=OURS, alpha=0.35)
    fade_line(ax, T, get("nominal VoI"), PINK)
    fade_line(ax, T, get("RA-VoI"), OURS)
    ax.annotate("−16%", xy=(5, 12.4), xytext=(4.25, 13.5), fontsize=22, fontweight="bold", color=OURS,
                arrowprops=dict(arrowstyle="->", color=OURS, lw=2.5))
    ax.set_xticks(T); ax.set_xlabel("Question budget T"); ax.set_ylabel("Decision cost ↓")
    ax.legend(handles=[h_ref("never ask"), h_ref("per-user oracle", OURS, 0.35), h_line(PINK, "nominal VoI"),
                       h_line(OURS, "RA-VoI (Ours)")], fontsize=16, loc="upper left", ncol=2)
    ax.set_ylim(8.8, 16)
    finalize(fig, "fig_horizon", pad=1.5)


# ---------- ClarifyBench (ImmunoStruct / MACL bars) ----------
def fig_clarifybench():
    agents = [("baseline (ReAct)", "clarifybench_pilot", "#D3D3D3"), ("cap-1", "clarifybench_cap1", "#F3E9A6"),
              ("persona prompt", "clarifybench_persona", "#F6CFD6"), ("RA-VoI (Ours)", "clarifybench_ravoi_tau0.6_a1.5_b0.5", "#3775BA")]
    per = {name: [x for x in rows(EXP / d / "per_task.csv") if x["task"] not in BAD] for name, d, _ in agents}
    common = set.intersection(*[{x["task"] for x in v} for v in per.values()])
    stat = {}
    for name, v in per.items():
        for cond in ("clean", "s0.5_eta0.1"):
            c = [x for x in v if x["condition"] == cond and x["task"] in common]
            q = np.array([float(x["questions"]) for x in c]); cov = np.array([float(x["coverage_success"]) for x in c])
            cost = (1 - cov) * 10 + q
            stat[(name, cond)] = [(arr.mean(), arr.std(ddof=1) / np.sqrt(len(arr))) for arr in (q, cov, cost)]
    fig, ax = plt.subplots(1, 4, figsize=(26, 6.4), gridspec_kw={"width_ratios": [1, 1, 1, 0.55]})
    metrics = [("Questions per task ↓", 0), ("Coverage success ↑", 1), ("Decision cost ↓", 2)]
    for j, (ylab, mi) in enumerate(metrics):
        a = ax[j]; w = 0.2
        for i, (name, _, col) in enumerate(agents):
            for g, cond in enumerate(("clean", "s0.5_eta0.1")):
                m, se = stat[(name, cond)][mi]
                x = g + (i - 1.5) * w
                a.bar(x, m, w * 0.92, color=col, yerr=se, capsize=4, error_kw=dict(lw=1.5, capthick=1.5))
                a.text(x, m + se + (0.02 if mi != 2 else 0.12), f"{m:.2f}", ha="center", va="bottom", fontsize=13)
        a.set_xticks([0, 1]); a.set_xticklabels(["cooperative\nuser", "noisy user\n" + r"($s=0.5,\ \eta=0.1$)"])
        a.set_ylabel(ylab)
        letter(fig, j * 0.255 + 0.0, 1.02, "abc"[j])
    ax[2].set_ylim(5.5, 9.2)
    ax[3].axis("off")
    ax[3].legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in agents], labels=[n for n, _, _ in agents],
                 loc="center left", fontsize=19)
    ax[3].text(0.02, 0.12, f"n = {len(common)} paired tasks\n(2 mislabelled tasks excluded)\ncost = 10(1 − coverage) + #questions",
               transform=ax[3].transAxes, fontsize=14, color="#555555")
    finalize(fig, "fig_clarifybench", pad=1.5)



# ---------- OR-Clarify (gpt-6-luna) ----------
def fig_orclarify():
    agents = [("baseline (ReAct)", "orclarify_baseline_gpt-6-luna", "#D3D3D3"), ("cap-1", "orclarify_cap1_gpt-6-luna", "#F3E9A6"),
              ("persona prompt", "orclarify_persona_gpt-6-luna", "#F6CFD6"),
              ("RA-VoI (Ours)", "orclarify_ravoi_tau0.6_a1.5_b0.5_gpt-6-luna", "#3775BA")]
    def stat(d, cond, col):
        v = np.array([float(x[col]) for x in rows(EXP / d / "per_case.csv") if x["condition"] == cond])
        return v.mean(), v.std(ddof=1) / np.sqrt(len(v)), len(v)
    panels = [("Questions per case ↓", "_scaffold", "questions", "with shared planning step"),
              ("Decision cost ↓", "_scaffold", "decision_cost", "with shared planning step"),
              ("Decision cost ↓", "", "decision_cost", "without planning step")]
    fig, ax = plt.subplots(1, 4, figsize=(26, 6.4), gridspec_kw={"width_ratios": [1, 1, 1, 0.55]})
    ns = {}
    for j, (ylab, suf, col, title) in enumerate(panels):
        a = ax[j]; w = 0.2
        for i, (name, d, c) in enumerate(agents):
            for g, cond in enumerate(("clean", "s0.5_eta0.1")):
                m, se, n = stat(d + suf, cond, col)
                ns[j] = n
                x = g + (i - 1.5) * w
                a.bar(x, m, w * 0.92, color=c, yerr=se, capsize=4, error_kw=dict(lw=1.5, capthick=1.5))
                a.text(x, m + se + 0.1, f"{m:.1f}", ha="center", va="bottom", fontsize=13)
        a.set_xticks([0, 1]); a.set_xticklabels(["clean\nclient", "noisy client\n" + r"($s=0.5,\ \eta=0.1$)"])
        a.set_ylabel(ylab); a.set_title(f"{title} (n = {ns[j]})", fontsize=17, color="#555555")
        letter(fig, j * 0.255 + 0.0, 1.04, "abc"[j])
    ax[1].set_ylim(5, 17.5); ax[2].set_ylim(5, 17.5)
    ax[3].axis("off")
    ax[3].legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in agents], labels=[nm for nm, _, _ in agents],
                 loc="center left", fontsize=19)
    ax[3].text(0.02, 0.10, "paired cases\ncost = severity loss (10/5/2) + #questions\nagent, user and router: gpt-6-luna",
               transform=ax[3].transAxes, fontsize=14, color="#555555")
    finalize(fig, "fig_orclarify", pad=1.5)


# ---------- answerability (R031) ----------
def fig_answerability():
    r = rows(EXP / "answerability" / "sessions.csv")
    a1 = {(x["population"], x["policy"]): float(x["cost"]) for x in rows(EXP / "answerability" / "answerability.csv")}
    pops = [("TEST", "Held-out population"), ("closed-only users", "Users who answer only yes/no"),
            ("TEST, shared s", "No difference between question types")]
    fig, ax = plt.subplots(1, 3, figsize=(24, 6.6))
    s = np.arange(1, 1 + max(int(x['session']) for x in r))
    for i, (a, (pk, title)) in enumerate(zip(ax, pops)):
        get = lambda pol: [float(x["cost"]) for x in r if x["population"] == pk and x["policy"] == pol]
        ref_line(a, a1[(pk, "nominal VoI")], color=PINK, alpha=0.9)
        ref_line(a, a1[(pk, "per-user oracle")])
        uo = get("RA-VoI, carry grouped u only")
        if uo:
            fade_line(a, s, uo, "#B5B5B5", marker="^")
        fade_line(a, s, get("RA-VoI, carry shared s + eta"), GREEN, marker="s")
        fade_line(a, s, get("RA-VoI, carry grouped u + eta (Ours)"), OURS)
        a.set_title(title, fontsize=23); a.set_xlabel("Session with the same user"); a.set_xticks(s)
        if i == 0:
            a.set_ylabel("Decision cost ↓")
        letter(fig, i / 3 + 0.003, 1.02, "abc"[i])
    fig.legend(handles=[h_ref("nominal VoI", PINK, 0.9), h_ref("per-user oracle"), h_line("#B5B5B5", "grouped u, no η carry", "^"),
                        h_line(GREEN, r"shared $s$ + $\eta$ (RA-VoI)", "s"), h_line(OURS, r"grouped $u$ + $\eta$ (Ours)")],
               loc="lower center", ncol=5, fontsize=18, bbox_to_anchor=(0.5, -0.08))
    finalize(fig, "fig_answerability", pad=1.5)

if __name__ == "__main__":
    fig_theory(); fig_overasking(); fig_sessions(); fig_horizon(); fig_clarifybench(); fig_answerability(); fig_orclarify()
