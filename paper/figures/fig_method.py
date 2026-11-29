"""Fig. 2 method overview: reply -> reader -> joint belief -> planner -> execution, with outcome feedback.
Layout follows the ImmunoStruct / RNAGenScape schematics in figures4papers."""
import matplotlib.pyplot as plt
from figstyle import PALETTE as P, ROLE, apply_style, arrow, block_arrow, box, finalize, panel_letter

apply_style(13)
fig, ax = plt.subplots(figsize=(21, 7.6))
ax.set_xlim(0, 31); ax.set_ylim(-0.85, 11.0); ax.set_aspect("equal"); ax.axis("off")
MONO = "DejaVu Sans Mono"
YEL, VIO, GRN, BLU, GRY = P["yellow_1"], P["violet_1"], P["green_1"], P["blue_light"], P["grey_light"]
mid = 5.3

# --- user reply ---
ax.text(2.4, 9.35, "User reply", ha="center", fontsize=15, fontweight="bold", color="#8A6D1F")
box(ax, 0.4, 2.6, 4.0, 6.3, fc=YEL, ec="#333333", r=0.25)
for yy, lab, txt, col in [(7.3, "answer", "\"The EUR one.\"", "#222222"), (5.3, "non-answer", "\"Not sure, sorry.\"", P["red_strong"]),
                          (3.3, "wrong answer", "\"USD.\"", P["red_strong"])]:
    ax.text(0.65, yy + 0.75, lab, fontsize=11.5, style="italic", color="#555555")
    box(ax, 0.65, yy - 0.3, 3.5, 0.85, txt, fc="white", ec="#333333", fs=10.5, family=MONO, color=col, r=0.15)
block_arrow(ax, 4.55, mid, 5.75, mid, width=0.5, c0="#E9D9A6", c1=YEL)

# --- reader ---
ax.text(7.6, 9.35, "Reader", ha="center", fontsize=15, fontweight="bold", color=P["violet"])
box(ax, 5.9, 3.6, 3.4, 3.4, "classify reply r:\na label or NULL\n\nconfusion\nC[r, y]", fc=VIO, ec="#333333", fs=12, r=0.25)
block_arrow(ax, 9.45, mid, 10.65, mid, width=0.5, c0="#C9B3D6", c1=VIO)

# --- joint belief ---
ax.text(14.15, 9.35, "Joint belief over user and intent", ha="center", fontsize=15, fontweight="bold", color="#2E7D32")
box(ax, 10.8, 2.0, 6.7, 6.9, fc="white", ec="#2E7D32", lw=2.2, ls=(0, (5, 3)), r=0.3)
box(ax, 11.1, 6.6, 6.1, 1.8, "answer propensity\ns ~ Beta(a + #ans, b + #null)", fc=GRN, ec="#333333", fs=12.5, r=0.2)
box(ax, 11.1, 4.45, 6.1, 1.8, "error given an answer\nη ∈ {0, .05, .15, .3}", fc=GRN, ec="#333333", fs=12.5, r=0.2)
box(ax, 11.1, 2.3, 6.1, 1.8, "intent\np(θ | replies, s, η)", fc=GRN, ec="#333333", fs=12.5, r=0.2)
block_arrow(ax, 17.7, mid, 19.0, mid, width=0.5, c0="#AADCA9", c1=BLU)

# --- planner ---
ax.text(22.1, 9.35, "RA-VoI planner", ha="center", fontsize=15, fontweight="bold", color=ROLE["ours"])
box(ax, 19.2, 2.0, 5.8, 6.9, fc=BLU, ec="#333333", r=0.3)
ax.text(22.1, 8.2, "depth-2 Bayesian lookahead", ha="center", fontsize=12.5, style="italic")
for i, (a, sub) in enumerate([("ask q", "if E[s]·G_q > c(q)"), ("answer", "one intent"),
                              ("conditional answer", ""), ("abstain", "")]):
    yy = 6.75 - i * 1.3
    box(ax, 19.6, yy, 5.0, 1.05, "", fc="white", ec=ROLE["ours"], r=0.15, lw=1.6)
    ax.text(19.85, yy + 0.53, a, ha="left", va="center", fontsize=12.5, fontweight="bold", color=ROLE["ours"])
    ax.text(24.4, yy + 0.53, sub, ha="right", va="center", fontsize=10.5, color="#333333")
block_arrow(ax, 25.2, mid - 0.4, 26.5, mid - 0.4, width=0.5, c0="#9BB7D4", c1=GRY)

# --- execution ---
ax.text(28.6, 9.35, "Execution", ha="center", fontsize=15, fontweight="bold", color="#4D4D4D")
box(ax, 26.7, 2.9, 3.9, 3.6, "tool call or\nanswer runs\n\nresult reveals θ", fc=GRY, ec="#333333", fs=12.5, r=0.25)

# --- loops ---
# within a dialogue: the question goes back to the user (thin black)
ax.plot([24.6, 25.55, 25.55, 2.4], [7.27, 7.27, 10.45, 10.45], color="#111111", lw=1.6, zorder=3)
arrow(ax, 2.4, 10.45, 2.4, 9.85, color="#111111", lw=1.6)
ax.text(14.0, 10.6, "next question to the same user (within a dialogue)", ha="center", va="bottom", fontsize=12)
# across sessions: outcome feedback updates (s, eta) (dashed dark red)
arrow(ax, 28.6, 2.8, 14.15, 1.95, color=P["red_strong"], lw=2.2, ls=(0, (5, 3)), rad=-0.15)
ax.text(21.4, -0.75, "outcome feedback: label each past reply correct / wrong / NULL,\nupdate (s, η) for the user's next session",
        ha="center", va="bottom", fontsize=12.5, fontweight="bold", style="italic", color=P["red_strong"])
finalize(fig, "fig_method", tight=False)
