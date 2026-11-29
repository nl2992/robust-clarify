"""Fig. 1 teaser: the problem, what current VoI policies do, what RA-VoI does (VIGIL-teaser layout)."""
import matplotlib.pyplot as plt
from figstyle import PALETTE as P, ROLE, apply_style, arrow, block_arrow, box, cross, finalize, panel_letter, tick

apply_style(14)
fig, ax = plt.subplots(figsize=(21, 7.2))
ax.set_xlim(0, 31.4); ax.set_ylim(0, 10.6); ax.set_aspect("equal"); ax.axis("off")
MONO = "DejaVu Sans Mono"

# ---------------- (a) the problem ----------------
panel_letter(ax, 0.0, 10.55, "a")
box(ax, 0.6, 9.0, 9.4, 1.05, "Users often can't answer the question.", fc="white", ec="#555555", ls=(0, (5, 3)),
    fs=14, bold=True, r=0.25)
turns = [("agent", "Which account should\nI pay from?"), ("user", "Hmm, I'm not sure."),
         ("agent", "Which currency?"), ("user", "Can't remember, sorry."), ("agent", "Which date?")]
y = 7.75
for who, txt in turns:
    if who == "agent":
        box(ax, 0.9, y - 0.55, 5.4, 1.0 if "\n" in txt else 0.75, txt, fc=P["grey_light"], ec="#333333", fs=11.5, family=MONO, r=0.18)
        ax.text(0.75, y - 0.2, "Agent", ha="right", va="center", fontsize=11, color="#555555", rotation=90)
    else:
        box(ax, 4.0, y - 0.45, 5.8, 0.75, txt, fc="#FFFFFF", ec=P["red_strong"], fs=11.5, family=MONO, r=0.18,
            color=P["red_strong"])
    y -= 1.25 if "\n" in txt else 1.05
ax.text(4.9, 1.55, "3 questions asked, nothing learned,\nstill guessing the account.", ha="center", va="center",
        fontsize=13.5, fontweight="bold", style="italic", color=P["red_strong"])
cross(ax, 9.55, 1.55, s=0.26)

# ---------------- (b) current methods ----------------
panel_letter(ax, 10.6, 10.55, "b")
box(ax, 11.3, 9.0, 8.7, 1.05, "VoI policies assume the user answers.", fc=P["grey_light"], ec="none", fs=15, r=0.25)
for yy, name, out, note in [(6.6, "Nominal VoI", "keeps asking", "+25% cost at\nanswer rate 0.2"),
                            (2.9, "Max-min robust\nVoI", "never asks", "+58% cost on\ncooperative\nusers")]:
    box(ax, 11.3, yy - 0.7, 3.3, 1.6, name, fc=ROLE["baseline_light"], ec="#333333", fs=12.5, bold=True, r=0.2)
    block_arrow(ax, 14.8, yy + 0.1, 16.3, yy + 0.1, width=0.42, c0="#E9A6A1", c1=P["red_1"])
    ax.text(16.5, yy + 0.45, out, ha="left", va="center", fontsize=15, fontweight="bold", color=P["red_strong"])
    ax.text(16.5, yy - 0.45, note, ha="left", va="center", fontsize=12.5, color="#333333")
    cross(ax, 20.05, yy + 0.45, s=0.2)
ax.text(15.65, 4.75, "neither adapts to the user in front of it", ha="center", va="center", fontsize=12.5,
        style="italic", color="#555555")

# ---------------- (c) RA-VoI ----------------
panel_letter(ax, 20.6, 10.55, "c")
box(ax, 21.3, 9.0, 9.6, 1.05, "RA-VoI learns when to stop asking.", fc=P["blue_light"], ec="none", fs=15, bold=True,
    color=ROLE["ours"], r=0.25)
box(ax, 21.1, 7.35, 3.9, 0.8, "\"Hmm, I'm not sure.\"", fc="white", ec=P["red_strong"], fs=11.5, family=MONO, r=0.18,
    color=P["red_strong"])
block_arrow(ax, 23.05, 7.25, 23.05, 6.4, width=0.4)
# belief gauge: E[s] before and after one non-answer, threshold tau
gx, gy, gh = 21.95, 2.9, 3.0
ax.text(gx + 1.1, 1.2, "E[s]: belief about the\nuser's answer rate", ha="center", va="center", fontsize=11.5, style="italic")
for i, (v, lab, col) in enumerate([(0.75, "before", P["blue_secondary"]), (0.50, "after one\nnon-answer", ROLE["ours"])]):
    x = gx + i * 1.35
    box(ax, x, gy, 0.85, gh, fc="white", ec="#333333", r=0.05, lw=1.5)
    box(ax, x, gy, 0.85, gh * v, fc=col, ec="none", r=0.05, z=3)
    ax.text(x + 0.425, gy + gh + 0.08, f"{v:.2f}", ha="center", va="bottom", fontsize=12, fontweight="bold", zorder=6)
    ax.text(x + 0.425, gy - 0.15, lab, ha="center", va="top", fontsize=11)
ax.plot([gx - 0.25, gx + 2.5], [gy + gh * 0.6] * 2, ls="--", color=P["red_strong"], lw=2, zorder=5)
ax.text(gx - 0.3, gy + gh * 0.6, "τ", ha="right", va="center", fontsize=16, color=P["red_strong"], fontweight="bold")
block_arrow(ax, 24.6, 4.35, 25.75, 4.35, width=0.4)
box(ax, 25.9, 3.0, 5.0, 2.7, "If you meant the\nEUR account, done.\nOtherwise, reply\n\"USD\" to switch.",
    fc=P["blue_light"], ec=ROLE["ours"], fs=11.5, family=MONO, r=0.2, color="#0B2F5A")
ax.text(25.95, 6.05, "conditional answer", ha="left", va="bottom", fontsize=13, fontweight="bold", color=ROLE["ours"])
tick(ax, 30.85, 6.35, s=0.2)
ax.text(28.4, 1.65, "sandbox: −20% to −27% cost\nvs nominal VoI\nClarifyBench: −32% questions\nat the same success",
        ha="center", va="center", fontsize=12, fontweight="bold", color=ROLE["ours"])
finalize(fig, "fig_teaser", tight=False)
