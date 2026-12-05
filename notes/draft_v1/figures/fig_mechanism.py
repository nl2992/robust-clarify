"""Mechanism figure: (a) where channel error enters the ask-or-stop decision, (b) harmful asks vs n (Table 1)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "paper" / "figures"))
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from figstyle import apply_style, PALETTE, ROLE

apply_style(font_size=11, lw=1.5)
fig = plt.figure(figsize=(11, 4.2))
ax = fig.add_axes([0.0, 0.0, 0.62, 1.0]); ax.set_xlim(0, 10); ax.set_ylim(0, 6); ax.axis("off")
fig.text(0.01, 0.95, "a", fontsize=18, fontweight="bold")

def box(x, y, w, h, text, fc, ec="#333333", color="black", bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.15", fc=fc, ec=ec, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=10, color=color, fontweight="bold" if bold else "normal")

def arrow(p, q, color="black", ls="-", lw=1.4):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=13, color=color, lw=lw, linestyle=ls))

box(0.2, 3.9, 2.4, 1.2, "belief b, loss L,\ncontinuation map $\\mu$\n(fixed, public)", PALETTE["grey_light"])
box(0.2, 1.3, 2.4, 1.5, "reply channel K(y|$\\theta$)\n(what the user would say)", PALETTE["yellow_1"])
box(3.5, 1.3, 2.6, 1.5, "estimated channel\n$\\hat K$ from n samples", PALETTE["blue_light"], bold=True, color=ROLE["ours"])
box(3.5, 3.9, 2.6, 1.2, "ask risk $\\hat R(q)$\nvs stop risk", PALETTE["green_1"])
box(7.2, 3.9, 2.5, 1.2, "ask if $\\hat R(q)$ <\nstop risk, else stop", PALETTE["violet_1"])
arrow((2.6, 2.05), (3.5, 2.05)); arrow((4.8, 2.8), (4.8, 3.9)); arrow((2.6, 4.5), (3.5, 4.5)); arrow((6.1, 4.5), (7.2, 4.5))
ax.text(3.05, 2.25, "sample", fontsize=8.5, ha="center")
# error sources
red = ROLE["baseline"]
box(3.5, 0.05, 1.2, 0.8, "sampling\nerror", PALETTE["red_1"], ec=red, color=red, bold=True)
box(4.9, 0.05, 1.5, 0.8, "systematic\nshift", PALETTE["red_1"], ec=red, color=red, bold=True)
arrow((4.1, 0.85), (4.4, 1.3), color=red, ls="--"); arrow((5.65, 0.85), (5.3, 1.3), color=red, ls="--")
box(7.2, 1.6, 2.5, 1.2, "penalty: add $\\lambda$ to\neach ask risk", PALETTE["green_2"], bold=True)
arrow((8.45, 2.8), (8.45, 3.9), color="#2E7D32")
ax.text(8.45, 1.0, "helps with sampling error;\nlittle help under a wrong forecast", fontsize=8.5, ha="center", color=red, style="italic")

bx = fig.add_axes([0.70, 0.17, 0.27, 0.68]); fig.text(0.665, 0.95, "b", fontsize=18, fontweight="bold")
ns = ["5", "10", "50", "200", "exact"]; harm = [0.571, 0.484, 0.312, 0.113, 0.0]
bx.bar(ns, harm, color=[ROLE["baseline_light"]] * 4 + [ROLE["reference_light"]], edgecolor=red, lw=1.2)
for i, v in enumerate(harm): bx.text(i, v + 0.012, f"{v:.3f}", ha="center", fontsize=9)
bx.set_xlabel("samples per intent, n"); bx.set_ylabel("harmful asks\n(share of task-draws)"); bx.set_ylim(0, 0.68)
bx.set_title("(0.7, 0.2) profile, 176 tasks", fontsize=10)
for ext in ("png", "pdf"): fig.savefig(HERE / f"fig_mechanism.{ext}", dpi=300)
