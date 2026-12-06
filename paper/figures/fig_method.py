"""Fig. 2 RA-VoI overview in the layout of figures4papers' ImmunoStruct / RNAGenScape schematics."""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Polygon
from scipy.stats import beta as Beta
from figstyle import (GREEN, MONO_FONT, OURS, PALETTE as P, PINK, apply_style, arrow, block_arrow, box, finalize,
                      person, trapezoid, vector)

apply_style(16)
G1, B1, Y1, V1 = "#DCEBD3", "#CFE2F5", "#FBEFC6", "#E5D6EA"          # ImmunoStruct pastels
G2, B2, Y2, V2 = "#4F7F3A", "#1F4E8C", "#9C7A1E", "#6A2C70"
MONO = MONO_FONT
fig = plt.figure(figsize=(28, 15.5))
ax = fig.add_axes([0, 0.42, 1, 0.58]); ax.set_xlim(0, 56); ax.set_ylim(0, 17.4); ax.set_aspect("equal"); ax.axis("off")
ax.text(0.1, 17.3, "a", fontsize=40, fontweight="bold", va="top")

# user and three reply branches
person(ax, 2.6, 8.6, s=1.7)
ax.text(2.6, 6.1, "user", ha="center", fontsize=20, family=MONO, fontweight="bold", color="#555555")
rows = [(13.2, G1, G2, "Answer", "EUR one", "#BBD5AE"), (8.6, B1, B2, "Non-answer", "not sure", "#A9C8EA"),
        (4.0, Y1, Y2, "Wrong\nanswer", "USD", "#EBD58E")]
for (y, fc, dc, name, chip, ac), (x0, y0) in zip(rows, [(4.3, 10.0), (4.6, 8.6), (4.3, 7.2)]):
    block_arrow(ax, x0, y0, 6.6, y, width=0.75, c0="#888888", c1=ac)
    box(ax, 6.9, y - 1.0, 4.6, 2.0, name, fc=fc, ec="#222222", lw=2.2, fs=21, r=0.9)
    block_arrow(ax, 11.8, y, 13.4, y, width=0.75, c0="#888888", c1=ac)
    box(ax, 13.6, y - 0.55, 4.4, 1.1, "", fc=fc, ec="none", r=0.05)
    ax.text(15.8, y, chip.upper(), ha="center", va="center", fontsize=17, family=MONO, fontweight="bold")
    block_arrow(ax, 18.3, y, 20.0, y, width=0.75, c0="#888888", c1=ac)

# branch modules
ax.text(23.6, 15.6, r"Intent posterior  $p(\theta\mid\mathrm{replies})$", ha="center", fontsize=20, color=G2, fontweight="bold")
trapezoid(ax, 20.3, 11.6, 3.2, 3.2, G1, r"$\mathcal{B}_\theta$", fs=30)
for i, h in enumerate([0.45, 0.25, 0.9, 0.3, 0.6]):
    ax.add_patch(plt.Rectangle((24.2 + i * 0.55, 12.2), 0.42, h * 1.9, fc=G2, ec="none", alpha=0.85, zorder=3))
ax.plot([24.0, 27.1], [12.2, 12.2], color="#222222", lw=1.8)
ax.text(23.6, 10.75, r"Answer rate  $s\sim\mathrm{Beta}(a+\#\mathrm{ans},\,b+\#\mathrm{null})$", ha="center", fontsize=20,
        color=B2, fontweight="bold")
box(ax, 20.3, 7.2, 7.0, 2.8, "", fc=B1, ec="#222222", lw=2.2, r=0.25)
xs = np.linspace(0.005, 0.995, 200)
for (a, b), col, ls in [((3, 1), "#7A9CC6", "--"), ((3, 2), B2, "-")]:
    y = Beta.pdf(xs, a, b); y = y / y.max()
    ax.plot(20.6 + xs * 6.4, 7.45 + y * 2.2, color=col, lw=3, ls=ls, zorder=4)
ax.text(20.7, 9.75, "prior", ha="left", va="top", fontsize=14, color="#7A9CC6")
ax.text(20.7, 9.1, "after NULL", ha="left", va="top", fontsize=14, color=B2)
ax.text(23.6, 6.0, r"Error rate  $\eta$  (revealed by outcomes)", ha="center", fontsize=20, color=Y2, fontweight="bold")
trapezoid(ax, 20.3, 2.4, 3.2, 3.2, Y1, r"$\mathcal{B}_\eta$", fs=30)
for i, h in enumerate([0.95, 0.45, 0.2, 0.1]):
    ax.add_patch(plt.Rectangle((24.2 + i * 0.7, 3.0), 0.55, h * 2.2, fc=Y2, ec="none", alpha=0.85, zorder=3))
ax.plot([24.0, 27.1], [3.0, 3.0], color="#222222", lw=1.8)
for y in (13.2, 8.6, 4.0):
    block_arrow(ax, 27.6, y, 29.1, y, width=0.75, c0="#FFFFFF", c1="#B9C9DC")
    arrow(ax, 29.6, y, 31.2, 8.6 + (y - 8.6) * 0.22, lw=2.2)

# joint belief vector -> planner -> actions
vector(ax, 31.3, 5.4, 1.0, 6.4, [Y1, B1, G1])
ax.text(31.8, 12.3, r"$b_t$", ha="center", fontsize=24)
arrow(ax, 32.5, 8.6, 34.2, 8.6, lw=2.5)
ax.text(38.6, 14.4, "RA-VoI planner", ha="center", fontsize=24, color=V2, fontweight="bold")
box(ax, 34.4, 3.6, 8.4, 10.0, "Depth-2\nBayesian\nlookahead\n\nask iff\n" + r"$\mathbb{E}[s]\,G_q>c(q)$", fc=V1, ec="#222222",
    lw=2.5, fs=21, r=0.6)
# small decision network (MLP-style neurons) to four actions
L1 = [(44.6, 6.2 + i * 1.6) for i in range(4)]
L2 = [(47.0, 5.4 + i * 2.15) for i in range(4)]
for p in L1:
    arrow(ax, 42.9, 8.6, p[0] - 0.35, p[1], lw=1.2, ms=8)
for p in L1:
    for q in L2:
        ax.plot([p[0], q[0]], [p[1], q[1]], color="#333333", lw=1.0, zorder=2)
for p in L1:
    ax.add_patch(Circle(p, 0.35, fc="#F3EDF5", ec="#6A6A6A", lw=1.8, zorder=4))
acts = [("abstain", "#777777"), ("conditional answer", OURS), ("answer", "#333333"), ("ask  q", V2)]
for q, (name, col) in zip(L2, acts):
    ax.add_patch(Circle(q, 0.42, fc="#F3EDF5", ec=col, lw=2.4, zorder=4))
    ax.text(q[0] + 0.8, q[1], name, ha="left", va="center", fontsize=21, fontweight="bold", color=col)
# loops: next question (thin black), outcome feedback (dashed dark red, like 'Reconstruction')
ax.plot([47.0, 47.0, 2.6, 2.6], [12.3, 16.6, 16.6, 10.9], color="#111111", lw=2.0, zorder=2)
arrow(ax, 2.6, 11.4, 2.6, 10.75, lw=2.0)
ax.text(25.0, 16.75, "next question to the same user", ha="center", va="bottom", fontsize=18, family=MONO, fontweight="bold")
ax.plot([51.0, 51.0, 29.9], [4.7, 0.9, 0.9], color=P["red_strong"], lw=2.4, ls=(0, (4, 3)), zorder=2)
arrow(ax, 29.9, 0.9, 27.7, 2.6, color=P["red_strong"], lw=2.4, ls=(0, (4, 3)))
ax.text(40.5, 1.25, "Outcome feedback: label past replies correct / wrong, update  " + r"$(s,\eta)$" + "  for the next session",
        ha="center", va="bottom", fontsize=18, style="italic", color=P["red_strong"])

# ---------- b: belief update concept (VIGIL concept style) ----------
bx = fig.add_axes([0.04, 0.05, 0.27, 0.31])
fig.text(0.005, 0.385, "b", fontsize=40, fontweight="bold", va="top")
xs = np.linspace(0.001, 0.999, 400)
for (a, b), col, lab in [((3, 1), "#6E6E6E", "prior"), ((3, 2), PINK, "after 1 non-answer"),
                         ((4, 1), OURS, "after 1 answer")]:
    y = Beta.pdf(xs, a, b); y = np.minimum(y, 4.5)
    bx.plot(xs, y, color=col, lw=3, label=lab); bx.fill_between(xs, y, color=col, alpha=0.12)
bx.axvline(0.68, color="#333333", ls=":", lw=2.5)
bx.text(0.69, 4.1, r"$\tau$", fontsize=22)
for (a, b), col in [((3, 1), "#6E6E6E"), ((3, 2), PINK), ((4, 1), OURS)]:
    bx.plot([a / (a + b)] * 2, [0, 0.35], color=col, lw=4)
bx.set_xlabel("Answer rate s", fontsize=20); bx.set_ylabel("Density", fontsize=20); bx.set_ylim(0, 4.6)
bx.legend(loc="upper left", fontsize=15)
bx.set_title("Within a dialogue: one reply moves E[s] across τ", fontsize=18)

# ---------- c: eta posterior across sessions (MACL bar style) ----------
cx = fig.add_axes([0.37, 0.05, 0.27, 0.31])
fig.text(0.345, 0.385, "c", fontsize=40, fontweight="bold", va="top")
etas = np.array([0, .05, .15, .3]); pri = np.array([.9, .04, .03, .03])
def post(nc, nw):
    w = pri * (1 - etas) ** nc * np.where(etas > 0, etas, 1e-300) ** nw
    return w / w.sum()
shades = ["#B5E0E3", "#B7C9E2", "#7196C3", "#0F4D92"]
cases = [("prior", post(0, 0)), ("session 1\n0/3 wrong", post(3, 0)), ("session 2\n2/6 wrong", post(4, 2)),
         ("session 4\n4/12 wrong", post(8, 4))]
wbar = 0.2
for i, (lab, pp) in enumerate(cases):
    cx.bar(np.arange(4) + (i - 1.5) * wbar, pp, wbar, color=shades[i], label=lab.replace("\n", ", "))
cx.set_xticks(range(4)); cx.set_xticklabels([r"$\eta$=0", "0.05", "0.15", "0.3"])
cx.set_ylabel("Posterior", fontsize=20); cx.set_xlabel(r"Error rate $\eta$ of a user who is wrong 1/3 of the time", fontsize=18)
cx.legend(fontsize=13.5, loc="upper center")
cx.set_title("Across sessions: outcomes reveal wrong answers", fontsize=18)

# ---------- d: the gate inside an LLM agent ----------
dx = fig.add_axes([0.67, 0.02, 0.33, 0.37]); dx.set_xlim(0, 16); dx.set_ylim(0, 10); dx.axis("off")
fig.text(0.665, 0.385, "d", fontsize=40, fontweight="bold", va="top")
box(dx, 0.4, 7.0, 6.2, 1.9, "ReAct agent\nwants to ask", fc="#EFEFEF", ec="#222222", lw=2.2, fs=18, r=0.4)
block_arrow(dx, 3.5, 6.8, 3.5, 5.75, width=0.6, c0="#FFFFFF", c1="#C7D9EE")
dx.add_patch(Polygon([(3.5, 5.6), (6.4, 4.1), (3.5, 2.6), (0.6, 4.1)], closed=True, fc=V1, ec="#222222", lw=2.2))
dx.text(3.5, 4.1, r"$\mathbb{E}[s]>\tau$ ?", ha="center", va="center", fontsize=19)
block_arrow(dx, 6.6, 4.6, 8.6, 6.6, width=0.55, c0="#FFFFFF", c1=G1)
block_arrow(dx, 6.6, 3.6, 8.6, 1.6, width=0.55, c0="#FFFFFF", c1="#F3C9C4")
box(dx, 8.8, 6.0, 6.8, 1.9, "yes: ask the question", fc=G1, ec=G2, lw=2.2, fs=17.5, r=0.4, color=G2)
box(dx, 8.8, 0.6, 6.8, 2.1, "no: re-prompt to commit\nor answer conditionally", fc="#FBE3E0", ec=P["red_strong"], lw=2.2,
    fs=17, r=0.4, color=P["red_strong"])
dx.text(12.2, 4.15, "no extra LLM call\nunless a question\nis blocked", ha="center", va="center", fontsize=16, style="italic",
        color="#555555")
dx.text(8.0, 9.6, "Gate in an LLM agent (ClarifyBench)", ha="center", fontsize=18)
finalize(fig, "fig_method", tight=False)
