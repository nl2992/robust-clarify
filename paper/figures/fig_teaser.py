"""Fig. 1 in the layout of figures4papers' VIGIL_teaser: problem / status quo / ours on top,
objectives and headline curves below."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon
from figstyle import (GREEN, GREYREF, MONO_FONT, OURS, PALETTE as P, PINK, ROBOT, apply_style, arrow, block_arrow,
                      box, cross, document, fade_line, finalize, person, ref_line, robot, tick)

EXP = Path(__file__).resolve().parents[2] / "experiments"
apply_style(16)
fig = plt.figure(figsize=(28, 13.2))
top = fig.add_axes([0.0, 0.5, 1.0, 0.5]); top.set_xlim(0, 56); top.set_ylim(0, 13); top.set_aspect("equal"); top.axis("off")
MONO = MONO_FONT


def wedge(ax, pts, color=ROBOT, alpha=0.16):
    ax.add_patch(Polygon(pts, closed=True, fc=color, ec="none", alpha=alpha, zorder=1))


def header(ax, x, w, text, kind):
    kw = dict(fs=21, r=0.35)
    if kind == "problem":
        box(ax, x, 11.3, w, 1.3, "", fc="white", ec="#333333", lw=2.5, ls=(0, (6, 4)), **{k: v for k, v in kw.items() if k != "fs"})
    elif kind == "status":
        box(ax, x, 11.3, w, 1.3, "", fc="#EBEBEB", ec="none", r=0.35)
    else:
        box(ax, x, 11.3, w, 1.3, "", fc="#DCE8F5", ec="none", r=0.35)
    ax.text(x + w / 2, 11.95, text, ha="center", va="center", fontsize=21,
            color=OURS if kind == "ours" else "#111111")


top.text(0.1, 12.9, "a", fontsize=40, fontweight="bold", va="top")
# ---------- a: the problem ----------
header(top, 1.2, 16.5, r"$\bf{Non}$-$\bf{answers}$ lead to $\bf{over}$-$\bf{asking}$.", "problem")
box(top, 1.2, 6.1, 4.6, 3.6, "", fc="white", ec="#111111", lw=3.5, r=0.5)
top.text(3.5, 7.9, "Which account\nshould I pay\nfrom?", ha="center", va="center", fontsize=16, family=MONO, fontweight="bold")
person(top, 3.5, 3.6, s=1.15, label="user")
top.text(3.5, 1.65, "\"Hmm, not sure.\"", ha="center", va="center", fontsize=15, family=MONO, color=P["red_strong"])
wedge(top, [(5.8, 9.7), (5.8, 6.1), (8.3, 6.9), (8.3, 8.9)])
robot(top, 9.4, 7.9, s=1.35, label="LLM agent", fs=19)
wedge(top, [(10.5, 8.9), (10.5, 6.9), (12.9, 1.6), (12.9, 10.4)])
box(top, 12.9, 1.6, 4.8, 8.8, "", fc="#FBECEB", ec="#111111", lw=3.5, r=0.5)
top.text(15.3, 9.4, "Which\ncurrency?", ha="center", va="center", fontsize=15.5, family=MONO, fontweight="bold")
top.text(15.3, 7.95, "\"Can't\nremember.\"", ha="center", va="center", fontsize=15.5, family=MONO, color=P["red_strong"])
top.text(15.3, 6.4, "Which\ndate?", ha="center", va="center", fontsize=15.5, family=MONO, fontweight="bold")
top.text(15.3, 4.35, "Questions: 3", ha="center", va="center", fontsize=16.5, family=MONO, fontweight="bold", color=P["red_strong"])
top.text(15.3, 2.85, "Useful\nanswers: 0", ha="center", va="center", fontsize=16.5, family=MONO, fontweight="bold", color="#3C8D3C")

# ---------- b: what VoI policies do ----------
header(top, 19.3, 16.6, "Most VoI policies assume the user answers.", "status")
document(top, 20.0, 7.1, w=2.4, h=2.6, lw=4.5)
top.text(21.2, 10.2, "question", ha="center", fontsize=18, family=MONO, fontweight="bold")
block_arrow(top, 22.8, 8.4, 24.9, 8.4, width=0.55, c0="#FFFFFF", c1="#C7D9EE")
robot(top, 26.9, 8.25, s=1.4, label="LLM agent", fs=19)
block_arrow(top, 28.9, 8.4, 31.0, 8.4, width=0.55, c0="#FFFFFF", c1="#C7D9EE")
document(top, 31.4, 7.1, w=2.4, h=2.6, color="#2D5F9A", lw=4.5)
top.text(32.6, 10.2, "ask again", ha="center", fontsize=18, family=MONO, fontweight="bold")
person(top, 21.2, 3.7, s=1.15)
top.text(21.2, 1.55, "non-answer", ha="center", fontsize=17, family=MONO, fontweight="bold")
top.annotate("", xy=(23.0, 3.6), xytext=(25.6, 3.6), arrowprops=dict(arrowstyle="<->", ls=(0, (3, 2)), lw=2.5, color="#333333"))
cross(top, 24.3, 3.6, s=0.45, lw=9, c="#E0807C")
box(top, 25.9, 2.5, 2.4, 2.2, r"$s=1$", fc="#EAF5E6", ec="#3C8D3C", lw=3, fs=20, r=0.3)
top.text(27.1, 1.55, "VoI scorer", ha="center", fontsize=17, family=MONO, fontweight="bold", color="#3C8D3C")
block_arrow(top, 27.1, 4.95, 27.1, 6.45, width=0.55, c0="#FFFFFF", c1="#C7D9EE")
top.text(31.6, 3.6, "keeps asking:\nnet VoI = G − c\nnever changes", ha="center", va="center", fontsize=17, family=MONO,
         fontweight="bold", color=P["red_strong"])

# ---------- c: RA-VoI ----------
header(top, 37.6, 18.0, r"We let the agent $\bf{learn\ when\ to\ stop\ asking}$.", "ours")
document(top, 38.3, 7.1, w=2.4, h=2.6, lw=4.5)
top.text(39.5, 10.2, "question", ha="center", fontsize=18, family=MONO, fontweight="bold")
block_arrow(top, 41.1, 8.4, 43.2, 8.4, width=0.55, c0="#FFFFFF", c1="#C7D9EE")
robot(top, 45.2, 8.25, s=1.4, label="LLM agent", fs=19)
block_arrow(top, 47.2, 8.9, 49.1, 9.3, width=0.5, c0="#FFFFFF", c1="#C7D9EE")
block_arrow(top, 47.2, 7.6, 49.1, 7.2, width=0.5, c0="#FFFFFF", c1="#E6E6E6", ec="#AAAAAA")
document(top, 49.4, 8.65, w=1.5, h=1.55, color="#2D5F9A", lw=4)
document(top, 49.4, 6.55, w=1.5, h=1.55, color="#C8C8C8", lw=4)
top.text(51.2, 9.42, "conditional\nanswer", ha="left", va="center", fontsize=16, color="#2D5F9A")
top.text(51.2, 7.32, "ask again:\nblocked", ha="left", va="center", fontsize=16, color="#888888")
person(top, 39.5, 3.7, s=1.15)
top.text(39.5, 1.55, "non-answer", ha="center", fontsize=17, family=MONO, fontweight="bold")
top.annotate("", xy=(41.3, 3.6), xytext=(43.9, 3.6), arrowprops=dict(arrowstyle="<->", ls=(0, (3, 2)), lw=2.5, color="#333333"))
tick(top, 42.6, 3.55, s=0.42, lw=9, c="#5DB85D")
box(top, 44.2, 2.5, 2.4, 2.2, r"$\mathbb{E}[s]\!\downarrow$", fc="#EAF5E6", ec="#3C8D3C", lw=3, fs=20, r=0.3)
top.text(45.4, 1.55, "user belief", ha="center", fontsize=17, family=MONO, fontweight="bold", color="#3C8D3C")
block_arrow(top, 45.4, 4.95, 45.4, 6.45, width=0.55, c0="#FFFFFF", c1="#C7D9EE")
top.text(51.6, 4.0, "ask only while\n" + r"$\mathbb{E}[s]>\tau$", ha="center", va="center", fontsize=18, family=MONO,
         fontweight="bold")

# ---------- bottom row ----------
eq = fig.add_axes([0.0, 0.0, 0.40, 0.46]); eq.set_xlim(0, 20); eq.set_ylim(0, 11); eq.axis("off")
eq.text(0.1, 10.9, "b", fontsize=40, fontweight="bold", va="top")
eq.add_patch(Polygon([(5.3, 10.1), (5.0, 10.1), (5.0, 3.9), (5.3, 3.9)], closed=False, fill=False, lw=2.5))
eq.text(2.6, 7.0, "Common clarifying\npolicies treat the\nreply channel as\nfixed and known",
        ha="center", va="center", fontsize=17)
for y0, fc, ec, txt in [(8.15, "#E6F2E1", "#5E9E4B", r"$\mathrm{VoI}_{\mathrm{nom}}(q)=G_q-c(q)$, user always answers"),
                        (6.1, "#F9E3DA", "#C46B4E", r"$\mathrm{VoI}_{\mathrm{rob}}(q)=\min_{K\in\mathcal{K}}\ \mathrm{VoI}_K(q)$"),
                        (4.05, "#FBF1CF", "#C4A24E", r"$\mathrm{VoI}_{\mathrm{fix}}(q)=\bar{s}\,G_q-c(q)$, one $\bar{s}$ for all users")]:
    box(eq, 5.6, y0, 14.1, 1.75, txt, fc=fc, ec=ec, lw=2.5, fs=17, r=0.3)
eq.add_patch(Polygon([(5.3, 3.3), (5.0, 3.3), (5.0, 0.4), (5.3, 0.4)], closed=False, fill=False, lw=2.5))
eq.text(2.6, 1.85, "RA-VoI discounts\neach question by\nthis user's answer rate", ha="center", va="center", fontsize=17, color=OURS)
box(eq, 5.6, 0.45, 14.1, 2.8, "", fc="#DCE8F5", ec=OURS, lw=2.5, r=0.3)
eq.text(12.65, 2.25, r"$\mathrm{VoI}(q)=\mathbb{E}[s\,|\,\mathrm{history}]\;G_q-c(q)$", ha="center", va="center", fontsize=18.5)
eq.text(12.65, 1.05, r"$\mathbb{E}[s]=\frac{a+\#\mathrm{ans}}{a+b+\#\mathrm{ans}+\#\mathrm{null}}$", ha="center",
        va="center", fontsize=18.5, color="#C2185B")

# c: sessions curve (held-out population)
ax = fig.add_axes([0.45, 0.07, 0.24, 0.36])
r = list(csv.DictReader(open(EXP / "sessions" / "sessions.csv")))
get = lambda pol: [float(x["cost"]) for x in r if x["population"] == "TEST" and x["policy"] == pol]
sess = np.arange(1, 7)
ref_line(ax, get("nominal VoI")[0])
fade_line(ax, sess, get("RA-VoI carry s only (kappa=0.1)"), GREEN)
fade_line(ax, sess, get("RA-VoI carry s+eta (kappa=0.1)"), OURS)
ax.annotate("RA-VoI learns the user\nacross sessions", xy=(2.2, 10.3), xytext=(3.0, 11.6), fontsize=16, color=OURS,
            arrowprops=dict(arrowstyle="->", color=OURS, lw=2, connectionstyle="arc3,rad=0.25"))
ax.set_xlabel("Session with the same user", fontsize=19); ax.set_ylabel("Decision cost ↓", fontsize=19)
ax.set_xticks(sess); ax.set_ylim(9, 13.4)
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([0], [0], color="black", alpha=0.3, lw=4, ls="--", label="nominal VoI"),
                   Line2D([0], [0], color=GREEN, lw=3, marker="o", ms=10, label="carry s only"),
                   Line2D([0], [0], color=OURS, lw=3, marker="o", ms=10, label="RA-VoI (Ours)")],
          loc="lower left", fontsize=15, ncol=1)
fig.text(0.415, 0.455, "c", fontsize=40, fontweight="bold", va="top")

# d: question budget
ax = fig.add_axes([0.75, 0.07, 0.24, 0.36])
r = [x for x in csv.DictReader(open(EXP / "ablations" / "ablations.csv")) if x["axis"] == "horizon T"]
get = lambda pol: [float(x["C_test"]) for x in sorted(r, key=lambda z: int(z["value"])) if x["policy"] == pol]
T = np.array([2, 3, 4, 5])
ref_line(ax, get("never ask")[0])
fade_line(ax, T, get("nominal VoI"), PINK)
fade_line(ax, T, get("RA-VoI"), OURS)
ax.set_xlabel("Question budget T", fontsize=19); ax.set_ylabel("Decision cost ↓", fontsize=19); ax.set_xticks(T)
ax.legend(handles=[Line2D([0], [0], color="black", alpha=0.3, lw=4, ls="--", label="never ask"),
                   Line2D([0], [0], color=PINK, lw=3, marker="o", ms=10, label="nominal VoI"),
                   Line2D([0], [0], color=OURS, lw=3, marker="o", ms=10, label="RA-VoI (Ours)")],
          loc="upper left", fontsize=15, ncol=2)
ax.set_ylim(9.5, 15.6)
ax.annotate("−16%", xy=(5, 12.4), xytext=(4.25, 13.4), fontsize=18, fontweight="bold", color=OURS,
            arrowprops=dict(arrowstyle="->", color=OURS, lw=2))
fig.text(0.715, 0.455, "d", fontsize=40, fontweight="bold", va="top")
finalize(fig, "fig_teaser", tight=False)
