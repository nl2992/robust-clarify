"""Mechanism figure in the figures4papers 'miscellaneous' schematic style (shared primitives from paper/figures/figstyle.py).
(a) where channel error enters the ask-or-stop decision; (b) harmful asks vs n (Table 1)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "paper" / "figures"))
import matplotlib.pyplot as plt
import figstyle as fs
from figstyle import PALETTE as P, ROLE, apply_style, box, block_arrow, arrow, panel_letter

apply_style(font_size=11, lw=1.5)
DARKRED = "#8B1A1A"
fig = plt.figure(figsize=(12, 4.6))
ax = fig.add_axes([0.0, 0.0, 0.64, 1.0]); ax.set_xlim(0, 11); ax.set_ylim(0, 6.2); ax.axis("off")
panel_letter(ax, 0.05, 6.15, "a")

# module titles (coloured, bold)
ax.text(1.55, 5.55, "public inputs", ha="center", fontsize=10.5, fontweight="bold", color=P["grey_dark"])
ax.text(5.1, 5.55, "ask-or-stop rule", ha="center", fontsize=10.5, fontweight="bold", color="#2E7D32")
ax.text(9.35, 5.55, "decision", ha="center", fontsize=10.5, fontweight="bold", color=P["violet"])
ax.text(1.55, 2.95, "evaluator only", ha="center", fontsize=10.5, fontweight="bold", color="#9A7B00")
ax.text(4.65, 2.95, "channel estimate", ha="center", fontsize=10.5, fontweight="bold", color=ROLE["ours"])

box(ax, 0.1, 4.0, 2.9, 1.35, "belief $b$, loss $L$,\ncontinuation map $\\mu$", fc=P["grey_light"], fs=10.5)
box(ax, 3.7, 4.0, 2.8, 1.35, "ask risk $\\hat R(q)$\nvs stop risk", fc=P["green_1"], fs=10.5)
box(ax, 7.9, 4.0, 2.9, 1.35, "ask only if\n$\\hat R(q)$ < stop risk", fc=P["violet_1"], fs=10.5)
box(ax, 0.1, 1.45, 2.9, 1.35, "true channel $K_q(y | \\theta)$\n(what the user says)", fc=P["yellow_1"], fs=10.5)
box(ax, 3.7, 1.45, 2.8, 1.35, "$\\hat K_q$ from $n$ sampled\nreplies per intent", fc=P["blue_light"], fs=10.5, bold=True, color=ROLE["ours"])

# main flow: thick block arrows; data flow: thin black arrows
block_arrow(ax, 3.05, 4.67, 3.65, 4.67, width=0.28, c0="#BFD3E6", c1=P["green_2"])
block_arrow(ax, 6.55, 4.67, 7.85, 4.67, width=0.28, c0=P["green_2"], c1=P["violet_1"])
arrow(ax, 3.05, 2.12, 3.65, 2.12, lw=1.5)
ax.text(3.35, 2.32, "sample", fontsize=8.5, ha="center")
arrow(ax, 6.0, 2.85, 6.0, 3.95, lw=1.5)

# error sources: dashed dark-red arrows
box(ax, 3.2, 0.1, 1.5, 0.8, "sampling\nerror", fc=P["red_1"], ec=ROLE["baseline"], fs=10, bold=True, color=ROLE["baseline"])
box(ax, 4.95, 0.1, 1.6, 0.8, "systematic\nshift", fc=P["red_1"], ec=ROLE["baseline"], fs=10, bold=True, color=ROLE["baseline"])
arrow(ax, 3.95, 0.95, 4.3, 1.4, color=DARKRED, ls="--", lw=1.6)
arrow(ax, 5.75, 0.95, 5.4, 1.4, color=DARKRED, ls="--", lw=1.6)

# penalty module
box(ax, 7.9, 1.75, 2.9, 1.2, "penalty: add $\\lambda$ to every\nask risk", fc=P["green_2"], fs=10.5, bold=True)
arrow(ax, 9.35, 3.0, 9.35, 3.95, color="#2E7D32", lw=1.8)
ax.text(9.35, 1.2, "closes 18 to 86% of the gap under sampling\nerror and 7 to 87% under shifts, with a loss\ngain of at most 0.0112 under shifts",
        ha="center", va="center", fontsize=9, fontweight="bold", style="italic", color=DARKRED)

bx = fig.add_axes([0.725, 0.19, 0.255, 0.66]); fig.text(0.68, 0.955, "b", fontsize=26, fontweight="bold", va="top")
ns = ["5", "10", "50", "200", "exact"]; harm = [0.571, 0.484, 0.312, 0.113, 0.0]
bx.bar(ns, harm, color=[ROLE["baseline_light"]] * 4 + [ROLE["reference_light"]], edgecolor=ROLE["baseline"], lw=1.4)
for i, v in enumerate(harm): bx.text(i, v + 0.012, f"{v:.3f}", ha="center", fontsize=9)
bx.set_xlabel("samples per intent, $n$"); bx.set_ylabel("harmful asks\n(share of task-draws)"); bx.set_ylim(0, 0.68)
bx.set_title("(0.7, 0.2) profile, 176 tasks", fontsize=10)
for ext in ("png", "pdf"): fig.savefig(HERE / f"fig_mechanism.{ext}", dpi=300, facecolor="white")
