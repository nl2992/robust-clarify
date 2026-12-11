"""Milestone M1 sandbox experiments for RA-VoI (refine-logs/EXPERIMENT_TRACKER.md R016-R021).

    python -I scripts/run_m1.py   -> experiments/m1/*.csv, experiments/m1/m1.png
"""
from __future__ import annotations

import csv
import itertools
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from rclarify.ravoi import RAVoI, UserPrior, evaluate_population, evaluate_user, reply_kernel
from rclarify.sandbox import binary_problem, skewed_prior

import os
PARITY = os.environ.get("RCLARIFY_PARITY") == "1"     # add a redundant parity question (R023)
CONFIRM = os.environ.get("RCLARIFY_CONFIRM") == "1"   # add "did you mean X?" confirmation questions (R023)
HORIZON = int(os.environ.get("RCLARIFY_HORIZON", "3"))
_tag = "".join(["_parity" if PARITY else "", "_confirm" if CONFIRM else "", f"_T{HORIZON}" if HORIZON != 3 else ""])
OUT = ROOT / "experiments" / f"m1{_tag}"
OUT.mkdir(parents=True, exist_ok=True)
B = skewed_prior(8, 0.5)
ETAS = (0.0, 0.05, 0.15, 0.3)
P_ON = binary_problem(high_stakes=(3,), abstain_cost=15.0, cond_k=(2,), cond_cost=3.0)
P_OFF = binary_problem(high_stakes=(3,), abstain_cost=15.0)
from rclarify.channels import Question
P_ON.horizon = P_OFF.horizon = HORIZON
if CONFIRM:
    conf = [Question(tuple(int(th == a) for th in range(8)), 2.0, f"confirm{a}") for a in range(8)]
    P_ON.questions = list(P_ON.questions) + conf
    P_OFF.questions = list(P_OFF.questions) + conf
if PARITY:
    par = Question(tuple(((th >> 0) ^ (th >> 1)) & 1 for th in range(8)), 2.0, "parity01")
    P_ON.questions = list(P_ON.questions) + [par]
    P_OFF.questions = list(P_OFF.questions) + [par]
DEPTH = 2                      # the claimed policy: truncated lookahead, receding horizon (T = 3)


def pop(s_types, eta_types):
    return [(ws * we, s, e) for (s, ws), (e, we) in itertools.product(s_types, eta_types)]


DEV = pop([(0.95, .5), (0.6, .2), (0.15, .3)], [(0.0, .6), (0.1, .25), (0.25, .15)])
TEST = pop([(0.95, .4), (0.5, .3), (0.2, .3)], [(0.0, .5), (0.15, .3), (0.3, .2)])
COOP = [(1.0, 0.95, 0.0)]


def eta_prior_from(population, kappa=1.0):
    """Population eta distribution projected on the grid, shrunk towards eta = 0 by (1 - kappa)."""
    w = np.zeros(len(ETAS))
    for wt, _, e in population:
        w[int(np.argmin([abs(e - g) for g in ETAS]))] += wt
    w = w / w.sum()
    return tuple(kappa * w + (1 - kappa) * np.eye(len(ETAS))[0])


def mean_s(population):
    return sum(w * s for w, s, _ in population)


def write(name, rows):
    with open(OUT / f"{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def cost(agent, population):
    return evaluate_population(agent, population)


def oracle_cost(P, population):
    out = None
    for w, s, e in population:
        o = evaluate_user(RAVoI(P, UserPrior(1, 1, etas=(e,), s_fixed=s), B, depth=3), s, e).scale(w)
        out = o if out is None else out + o
    return out


# ---------- R021: dev selection under the 2% cooperative constraint ----------
def select(P, dev=DEV):
    nominal = RAVoI(P, UserPrior(1, 1, etas=(0.0,), s_fixed=0.9), B, DEPTH)
    c_coop_nom = cost(nominal, COOP).cost
    rows, best_ad, best_fx = [], None, None
    # prior on s: mean m0 (dev mean, or optimistic) and strength lam; eta prior shrunk by kappa
    for m0 in sorted({round(mean_s(dev), 3), 0.75, 0.85, 0.9}):
        for lam in (1, 2, 4, 16):
            for kappa in (0.0, 0.1, 0.25, 1.0):
                ag = RAVoI(P, UserPrior(lam * m0, lam * (1 - m0), ETAS, eta_prior_from(dev, kappa)), B, DEPTH)
                cp, cc = cost(ag, dev).cost, cost(ag, COOP).cost
                ok = cc <= 1.02 * c_coop_nom + 1e-9
                rows.append({"family": "RA-VoI", "param": f"m0={m0},lambda={lam},kappa={kappa}", "C_pop_dev": cp, "C_coop": cc,
                             "C_test": cost(ag, TEST).cost, "feasible": ok})
                if ok and (best_ad is None or cp < best_ad[3]):
                    best_ad = (lam, kappa, m0, cp)
    for s in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
        for e in ETAS:
            ag = RAVoI(P, UserPrior(1, 1, etas=(e,), s_fixed=s), B, DEPTH)
            cp, cc = cost(ag, dev).cost, cost(ag, COOP).cost
            ok = cc <= 1.02 * c_coop_nom + 1e-9
            rows.append({"family": "fixed", "param": f"s={s},eta={e}", "C_pop_dev": cp, "C_coop": cc,
                         "C_test": cost(ag, TEST).cost, "feasible": ok})
            if ok and (best_fx is None or cp < best_fx[2]):
                best_fx = (s, e, cp)
    return rows, best_ad, best_fx, c_coop_nom


def policies(P, sel, fx, dev=DEV):
    lam, kappa, m0 = sel[0], sel[1], sel[2]
    m, pe = mean_s(dev), eta_prior_from(dev, kappa)
    return {
        "never ask": RAVoI(P, UserPrior(1, 1, etas=(0.0,), s_fixed=0.9), B, depth=0),
        "nominal VoI (s=0.9, eta=0)": RAVoI(P, UserPrior(1, 1, etas=(0.0,), s_fixed=0.9), B, DEPTH),
        f"fixed channel, dev-selected (s={fx[0]}, eta={fx[1]})": RAVoI(P, UserPrior(1, 1, etas=(fx[1],), s_fixed=fx[0]), B, DEPTH),
        f"update-off (s frozen at {m:.2f})": RAVoI(P, UserPrior(1, 1, ETAS, pe, s_fixed=m), B, DEPTH),
        "RA-VoI, erasure-only (eta=0, untuned lambda=4)": RAVoI(P, UserPrior(4 * m, 4 * (1 - m), ETAS, eta_prior_from(dev, 0.0)), B, DEPTH),
        "RA-VoI, full eta prior (kappa=1, lambda=4)": RAVoI(P, UserPrior(4 * m, 4 * (1 - m), ETAS, eta_prior_from(dev, 1.0)), B, DEPTH),
        f"RA-VoI, dev-selected (m0={m0}, lambda={lam}, kappa={kappa}, depth {DEPTH})": RAVoI(P, UserPrior(lam * m0, lam * (1 - m0), ETAS, pe), B, DEPTH),
        "RA-VoI, dev-selected (exact depth 3)": RAVoI(P, UserPrior(lam * m0, lam * (1 - m0), ETAS, pe), B, 3),
    }


def c1_anchor(P, sel, fx, tag):
    rows = []
    for name, ag in policies(P, sel, fx).items():
        t, c = cost(ag, TEST), cost(ag, COOP)
        rows.append({"menu": tag, "policy": name, "C_test": t.cost, "C_coop": c.cost, "questions": t.questions,
                     "p_conditional": t.p_conditional, "p_abstain": t.p_abstain, "p_answer": t.p_answer,
                     "terminal_loss": t.terminal_loss, "severe": t.severe})
    o, oc = oracle_cost(P, TEST), oracle_cost(P, COOP)
    rows.append({"menu": tag, "policy": "per-user oracle", "C_test": o.cost, "C_coop": oc.cost, "questions": o.questions,
                 "p_conditional": o.p_conditional, "p_abstain": o.p_abstain, "p_answer": o.p_answer,
                 "terminal_loss": o.terminal_loss, "severe": o.severe})
    return rows


# ---------- R018: mechanism gate vs Var(s) at fixed mean ----------
def r018():
    spreads = {"Var=0 (all s=0.6)": [(0.6, 1.0)], "low (0.45/0.75)": [(0.45, .5), (0.75, .5)],
               "mid (0.3/0.9)": [(0.3, .5), (0.9, .5)], "high (0.15/0.95)": [(0.15, .4375), (0.95, .5625)]}
    rows = []
    for label, st in spreads.items():
        popu = pop(st, [(0.0, .6), (0.15, .4)])
        m = mean_s(popu); v = sum(w * (s - m) ** 2 for w, s, _ in popu)
        pe = eta_prior_from(popu)
        lam = max(m * (1 - m) / v - 1, 0.5) if v > 0 else 1e4          # moment-matched Beta
        ad = RAVoI(P_ON, UserPrior(lam * m, lam * (1 - m), ETAS, pe), B, DEPTH)
        off = RAVoI(P_ON, UserPrior(1, 1, ETAS, pe, s_fixed=m), B, DEPTH)
        fixed_best = min(((s, e) for s in np.round(np.arange(0.2, 0.96, 0.05), 2) for e in ETAS),
                         key=lambda se: cost(RAVoI(P_ON, UserPrior(1, 1, etas=(se[1],), s_fixed=se[0]), B, DEPTH), popu).cost)
        fx = RAVoI(P_ON, UserPrior(1, 1, etas=(fixed_best[1],), s_fixed=fixed_best[0]), B, DEPTH)
        r = {"spread": label, "var_s": v, "adaptive": cost(ad, popu).cost, "update_off": cost(off, popu).cost,
             "best_fixed_in_hindsight": cost(fx, popu).cost, "best_fixed_param": str(fixed_best),
             "oracle": oracle_cost(P_ON, popu).cost}
        r["adaptive_vs_fixed_pct"] = 100 * (r["best_fixed_in_hindsight"] - r["adaptive"]) / r["best_fixed_in_hindsight"]
        r["adaptive_vs_updateoff_pct"] = 100 * (r["update_off"] - r["adaptive"]) / r["update_off"]
        r["gap_recovered_vs_fixed_pct"] = 100 * (r["best_fixed_in_hindsight"] - r["adaptive"]) / max(r["best_fixed_in_hindsight"] - r["oracle"], 1e-9)
        rows.append(r)
    write("r018_mechanism_gate", rows)
    return rows


# ---------- R019: 2x2 {adaptive, fixed} x {conditional on, off} x eta ----------
def r019(sel_on, fx_on, sel_off, fx_off):
    rows = []
    m = mean_s(DEV)
    for eta in (0.0, 0.1, 0.2):
        popu = pop([(0.95, .4), (0.5, .3), (0.2, .3)], [(eta, 1.0)])
        for menu, P, sel, fx in (("on", P_ON, sel_on, fx_on), ("off", P_OFF, sel_off, fx_off)):
            lam, kappa, m0 = sel[0], sel[1], sel[2]
            ad = RAVoI(P, UserPrior(lam * m0, lam * (1 - m0), ETAS, eta_prior_from(DEV, kappa)), B, DEPTH)
            f = RAVoI(P, UserPrior(1, 1, etas=(fx[1],), s_fixed=fx[0]), B, DEPTH)
            for pol, ag in (("adaptive", ad), ("fixed", f)):
                o = cost(ag, popu)
                rows.append({"eta_true": eta, "conditional_menu": menu, "policy": pol, "cost": o.cost,
                             "questions": o.questions, "p_conditional": o.p_conditional, "p_abstain": o.p_abstain})
    write("r019_two_by_two", rows)
    return rows


# ---------- R020: switch diagnostic vs Corollary 1 (depth-1 policy) ----------
def r020(n_cases=300, seed=0):
    rng = np.random.default_rng(seed)
    rows, agree = [], 0
    for i in range(n_cases):
        top = rng.uniform(0.3, 0.8); c = rng.uniform(0.5, 4.0); cc = rng.uniform(1.0, 6.0)
        a = rng.uniform(0.5, 6.0); bb = rng.uniform(0.5, 6.0)
        P = binary_problem(high_stakes=(3,), abstain_cost=15.0, cond_k=(2,), cond_cost=cc, ask_cost=c)
        b = skewed_prior(8, top)
        prior = UserPrior(a, bb, (0.0, 0.15), (0.7, 0.3))
        ag = RAVoI(P, prior, b, depth=1)
        W, t = ag.initial_state()
        # G_q at the common (theta, eta) belief
        R0 = ag._terminal_best(b)[1]
        taus = []
        for q in P.questions:
            pa = W[0].sum()
            exp = 0.0
            for r in range(q.n_answers):
                lik = np.stack([reply_kernel(q, e)[:, r] for e in prior.etas], axis=1)
                Wr = W[0] * lik; pr = Wr.sum()
                if pr > 0:
                    exp += pr * ag._terminal_best(Wr.sum(axis=1) / pr)[1]
            G = R0 - exp
            if G > 1e-12:
                taus.append(q.cost / G)
        tau = min(taus) if taus else np.inf
        pred_before = a / (a + bb) > tau + 1e-12
        pred_flip = (a / (a + bb + 1) <= tau + 1e-12) and pred_before
        act0 = ag.act(W, 0)
        q0 = P.questions[act0.index] if act0.kind == "ask" else P.questions[0]
        W1, _ = ag.update(W, 0, q0, q0.n_answers)              # one NULL
        act1 = ag.act(W1, 1)
        obs_flip = act0.kind == "ask" and act1.kind != "ask"
        ok = (pred_before == (act0.kind == "ask")) and (pred_flip == obs_flip)
        agree += ok
        rows.append({"case": i, "E_s_before": a / (a + bb), "E_s_after_null": a / (a + bb + 1), "tau": tau,
                     "pred_ask": pred_before, "obs_ask": act0.kind == "ask", "pred_flip": pred_flip,
                     "obs_flip": obs_flip, "after_flip_action": str(act1) if obs_flip else "", "agree": ok})
    write("r020_switch_diagnostic", rows)
    flips = [r for r in rows if r["obs_flip"]]
    return {"cases": n_cases, "agreement": agree / n_cases, "flips": len(flips),
            "flip_to_conditional": sum(r["after_flip_action"].startswith("conditional") for r in flips)}


def frontier(points):
    """Lower-left Pareto frontier of (C_coop, C_test)."""
    pts = sorted(points)
    out, best = [], np.inf
    for x, y in pts:
        if y < best - 1e-12:
            out.append((x, y)); best = y
    return out


def plot(c1, g018, g019, sel):
    fig, ax = plt.subplots(1, 4, figsize=(21, 4.6))
    a = ax[3]
    for fam, col in (("RA-VoI", "#c44e52"), ("fixed", "#4c72b0")):
        pts = [(r["C_coop"], r["C_test"]) for r in sel if r["family"] == fam and r["menu"] == "on"]
        a.scatter(*zip(*pts), s=10, alpha=.35, color=col)
        a.plot(*zip(*frontier(pts)), marker="o", color=col, label=f"{fam} frontier")
    nom = next(r for r in c1 if r["menu"] == "on" and r["policy"].startswith("nominal"))
    a.axvline(1.02 * nom["C_coop"], color="grey", ls=":", label="2% cooperative budget")
    a.set_xlabel("cost on cooperative users"); a.set_ylabel("cost on test population")
    a.set_title("Pareto: cooperative vs test cost (conditional menu on)", fontsize=9); a.legend(fontsize=7); a.grid(alpha=.3)
    a = ax[0]
    rows = [r for r in c1 if r["menu"] == "on"]
    names = [r["policy"].replace(" (", "\n(") for r in rows]
    a.barh(names, [r["C_test"] for r in rows], color="#4c72b0")
    a.barh(names, [r["C_coop"] for r in rows], color="none", edgecolor="k", hatch="//", label="cooperative users")
    a.invert_yaxis(); a.set_xlabel("expected decision cost"); a.set_title("C1: test population (bars) and cooperative users (hatched)", fontsize=9)
    a.tick_params(axis="y", labelsize=6.5); a.legend(fontsize=7)
    a = ax[1]
    x = np.arange(len(g018))
    for k, lab in (("best_fixed_in_hindsight", "best fixed (hindsight)"), ("update_off", "update-off"), ("adaptive", "RA-VoI"), ("oracle", "per-user oracle")):
        a.plot(x, [r[k] for r in g018], marker="o", label=lab)
    a.set_xticks(x); a.set_xticklabels([r["spread"] for r in g018], fontsize=7); a.set_ylabel("cost")
    a.set_title("R018: gain grows with heterogeneity of s (mean 0.6)", fontsize=9); a.legend(fontsize=7); a.grid(alpha=.3)
    a = ax[2]
    for menu, ls in (("on", "-"), ("off", "--")):
        for pol in ("adaptive", "fixed"):
            pts = [(r["eta_true"], r["cost"]) for r in g019 if r["conditional_menu"] == menu and r["policy"] == pol]
            a.plot(*zip(*pts), ls=ls, marker="o", label=f"{pol}, conditional {menu}")
    a.set_xlabel("true conditional error eta"); a.set_ylabel("cost"); a.set_title("R019: adaptation x conditional menu", fontsize=9)
    a.legend(fontsize=7); a.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(OUT / "m1.png", dpi=150)


if __name__ == "__main__":
    t0 = time.time()
    sel_on, ad_on, fx_on, coop_nom_on = select(P_ON)
    sel_off, ad_off, fx_off, coop_nom_off = select(P_OFF)
    write("r021_selection", [dict(r, menu="on") for r in sel_on] + [dict(r, menu="off") for r in sel_off])
    print("R021", ad_on, fx_on, ad_off, fx_off, round(time.time() - t0, 1))
    if ad_on is None or ad_off is None:
        raise SystemExit("no RA-VoI setting meets the cooperative constraint; see r021_selection.csv")
    c1 = c1_anchor(P_ON, ad_on, fx_on, "on") + c1_anchor(P_OFF, ad_off, fx_off, "off")
    write("c1_anchor", c1); print("C1", round(time.time() - t0, 1))
    g018 = r018(); print("R018", round(time.time() - t0, 1))
    g019 = r019(ad_on, fx_on, ad_off, fx_off); print("R019", round(time.time() - t0, 1))
    s020 = r020(); print("R020", s020, round(time.time() - t0, 1))
    write("r020_summary", [s020])
    sel_all = [dict(r, menu="on") for r in sel_on] + [dict(r, menu="off") for r in sel_off]
    plot(c1, g018, g019, sel_all)
    fr = []
    for menu in ("on", "off"):
        for fam in ("RA-VoI", "fixed"):
            for x, y in frontier([(r["C_coop"], r["C_test"]) for r in sel_all if r["family"] == fam and r["menu"] == menu]):
                fr.append({"menu": menu, "family": fam, "C_coop": x, "C_test": y})
    write("pareto_frontier", fr)
