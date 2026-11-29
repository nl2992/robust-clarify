"""Shared figure style (figures4papers house style; see CLAUDE.md)."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon
import numpy as np

PALETTE = {
    "blue_main": "#0F4D92", "blue_secondary": "#3775BA", "blue_light": "#CFE2F3",
    "green_1": "#DDF3DE", "green_2": "#AADCA9", "green_3": "#8BCF8B",
    "red_1": "#F6CFCB", "red_2": "#E9A6A1", "red_strong": "#B64342",
    "neutral": "#CFCECE", "grey_dark": "#4D4D4D", "grey_light": "#EFEFEF",
    "yellow_1": "#FCEFC7", "violet_1": "#E6D9EC", "violet": "#9A4D8E", "teal": "#42949E",
    "highlight": "#FFD700",
}
# Method colours as used in the figures4papers result plots (VIGIL, ImmunoStruct, MACL).
OURS, PINK, GREEN, GREYREF = "#0F4D92", "#D88F8A", "#8BCF8B", "#B0B0B0"
ROBOT = "#D9773B"            # the orange agent icon of VIGIL_teaser
MONO_FONT = "FreeMono"       # Courier-like bold labels in the schematics
# Semantic roles used across every figure of the paper.
ROLE = {"ours": PALETTE["blue_main"], "ours_light": PALETTE["blue_light"],
        "baseline": PALETTE["red_strong"], "baseline_light": PALETTE["red_1"],
        "variant": PALETTE["green_3"], "variant_light": PALETTE["green_1"],
        "reference": "#767676", "reference_light": PALETTE["neutral"]}
OUT = Path(__file__).resolve().parent


def apply_style(font_size=15, lw=3.0):
    plt.rcParams.update({
        "font.family": ["Helvetica", "FreeSans", "Arial", "DejaVu Sans", "sans-serif"],
        "font.size": font_size, "axes.spines.right": False, "axes.spines.top": False,
        "axes.linewidth": lw, "legend.frameon": False, "svg.fonttype": "none",
        "xtick.major.width": lw, "ytick.major.width": lw, "pdf.fonttype": 42,
        "xtick.major.size": 7, "ytick.major.size": 7, "mathtext.fontset": "custom",
        "mathtext.rm": "FreeSans", "mathtext.it": "FreeSans:italic", "mathtext.bf": "FreeSans:bold",
    })


def finalize(fig, name, pad=1.0, tight=True):
    if tight:
        fig.tight_layout(pad=pad)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(fig)


# ---------- schematic primitives (miscellaneous-visuals style) ----------
def box(ax, x, y, w, h, text="", fc=PALETTE["green_1"], ec="#222222", lw=1.8, r=0.08, fs=13, bold=False,
        color="#111111", family=None, ls="-", ha="center", va="center", z=2):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.0,rounding_size={r}", fc=fc, ec=ec, lw=lw, ls=ls, zorder=z)
    ax.add_patch(p)
    if text:
        tx = x + w / 2 if ha == "center" else x + 0.06
        ax.text(tx, y + h / 2, text, ha=ha, va=va, fontsize=fs, fontweight="bold" if bold else "normal",
                color=color, family=family, zorder=z + 1, linespacing=1.25)
    return p


def block_arrow(ax, x0, y0, x1, y1, width=0.12, c0="#9BB7D4", c1=PALETTE["blue_light"], ec="#333333", n=24, z=1):
    """Thick block arrow with a gradient fill (main-flow arrows)."""
    v = np.array([x1 - x0, y1 - y0], float); L = np.hypot(*v); u = v / L; nrm = np.array([-u[1], u[0]])
    head = min(0.35 * L, width * 2.2)
    a0, a1 = np.array([x0, y0]), np.array([x0, y0]) + u * (L - head)
    ca, cb = np.array(matplotlib.colors.to_rgb(c0)), np.array(matplotlib.colors.to_rgb(c1))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        p0, p1 = a0 + (a1 - a0) * t0, a0 + (a1 - a0) * t1
        col = ca + (cb - ca) * t0
        ax.add_patch(Polygon([p0 + nrm * width / 2, p1 + nrm * width / 2, p1 - nrm * width / 2, p0 - nrm * width / 2],
                             closed=True, fc=col, ec="none", zorder=z))
    tip = np.array([x1, y1])
    ax.add_patch(Polygon([a1 + nrm * width, tip, a1 - nrm * width], closed=True, fc=cb, ec=ec, lw=1.2, zorder=z))
    ax.add_patch(Polygon([a0 + nrm * width / 2, a1 + nrm * width / 2, a1 + nrm * width, tip, a1 - nrm * width,
                          a1 - nrm * width / 2, a0 - nrm * width / 2], closed=True, fc="none", ec=ec, lw=1.2, zorder=z + 0.1))


def arrow(ax, x0, y0, x1, y1, color="#111111", lw=1.6, ls="-", rad=0.0, ms=14, z=3):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw,
                                 ls=ls, connectionstyle=f"arc3,rad={rad}", zorder=z))


def panel_letter(ax, x, y, s):
    ax.text(x, y, s, fontsize=26, fontweight="bold", ha="left", va="top")


def cross(ax, x, y, s=0.12, c=PALETTE["red_strong"], lw=6):
    ax.plot([x - s, x + s], [y - s, y + s], color=c, lw=lw, solid_capstyle="round", zorder=5)
    ax.plot([x - s, x + s], [y + s, y - s], color=c, lw=lw, solid_capstyle="round", zorder=5)


def tick(ax, x, y, s=0.12, c="#4CAF50", lw=6):
    ax.plot([x - s, x - s / 3, x + s], [y, y - s * 0.8, y + s], color=c, lw=lw, solid_capstyle="round",
            solid_joinstyle="round", zorder=5)


# ---------- plot helpers matching figures4papers result figures ----------
def fade_line(ax, x, y, color, lw=4, ms=12, marker="o", a0=0.3, a1=0.95, z=3, label=None, ls="-"):
    """VIGIL post-training style: line segments whose alpha rises left to right, solid markers."""
    from matplotlib.collections import LineCollection
    from matplotlib.colors import to_rgba
    x, y = np.asarray(x, float), np.asarray(y, float)
    segs = [[(x[i], y[i]), (x[i + 1], y[i + 1])] for i in range(len(x) - 1)]
    rgb = to_rgba(color)[:3]
    cols = [(*rgb, a) for a in np.linspace(a0, a1, max(len(segs), 1))]
    ax.add_collection(LineCollection(segs, colors=cols, linewidths=lw, capstyle="round", linestyles=ls, zorder=z))
    ax.plot(x, y, lw=0, marker=marker, ms=ms, color=color, zorder=z + 1, label=label)


def ref_line(ax, y, label=None, color="black", alpha=0.3, lw=4):
    ax.axhline(y, color=color, alpha=alpha, lw=lw, ls="--", label=label, zorder=1)


# ---------- icons (VIGIL / ImmunoStruct schematic vocabulary) ----------
def robot(ax, cx, cy, s=1.0, color=None, label=None, fs=15):
    from matplotlib.patches import Circle, FancyBboxPatch
    color = color or ROBOT
    w, h = 1.5 * s, 1.15 * s
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={0.32 * s}",
                                fc="white", ec=color, lw=4.5 * s, zorder=5))
    for dx in (-0.33, 0.33):
        ax.add_patch(Circle((cx + dx * s, cy + 0.05 * s), 0.2 * s, fc="white", ec=color, lw=4 * s, zorder=6))
    ax.plot([cx - 0.18 * s, cx + 0.18 * s], [cy - 0.33 * s] * 2, color=color, lw=4 * s, solid_capstyle="round", zorder=6)
    ax.plot([cx, cx], [cy + h / 2, cy + h / 2 + 0.3 * s], color=color, lw=4 * s, zorder=4)
    ax.add_patch(Circle((cx, cy + h / 2 + 0.38 * s), 0.13 * s, fc="white", ec=color, lw=3.5 * s, zorder=6))
    for dx in (-1, 1):
        ax.add_patch(FancyBboxPatch((cx + dx * (w / 2 + 0.05 * s) - (0.16 * s if dx > 0 else 0) + (0 if dx > 0 else -0.0),
                                     cy - 0.2 * s), 0.16 * s, 0.4 * s, boxstyle="round,pad=0,rounding_size=0.05",
                                    fc=color, ec=color, zorder=4))
    if label:
        ax.text(cx, cy - h / 2 - 0.22 * s, label, ha="center", va="top", fontsize=fs, fontweight="bold",
                color=color, family=MONO_FONT)


def person(ax, cx, cy, s=1.0, color="#555555", label=None, fs=15):
    from matplotlib.patches import Circle, Wedge
    ax.add_patch(Circle((cx, cy + 0.35 * s), 0.32 * s, fc="white", ec=color, lw=4 * s, zorder=5))
    ax.add_patch(Wedge((cx, cy - 0.55 * s), 0.62 * s, 0, 180, fc="white", ec=color, lw=4 * s, zorder=5))
    if label:
        ax.text(cx, cy - 0.75 * s, label, ha="center", va="top", fontsize=fs, fontweight="bold", color=color,
                family=MONO_FONT)


def document(ax, x, y, w=1.3, h=1.6, color="#111111", fc="white", lines=4, line_color=None, lw=4):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.12", fc=fc, ec=color, lw=lw, zorder=4))
    lc = line_color or color
    for i in range(lines):
        yy = y + h - 0.35 - i * (h - 0.6) / max(lines - 1, 1)
        ax.plot([x + 0.22, x + w - (0.22 if i < lines - 1 else 0.6)], [yy, yy], color=lc, lw=lw * 0.8,
                solid_capstyle="round", zorder=5)


def trapezoid(ax, x, y, w, h, fc, text="", narrow="right", fs=22, ec="#222222", lw=1.8):
    d = h * 0.25
    if narrow == "right":
        pts = [(x, y), (x + w, y + d), (x + w, y + h - d), (x, y + h)]
    else:
        pts = [(x, y + d), (x + w, y), (x + w, y + h), (x, y + h - d)]
    ax.add_patch(Polygon(pts, closed=True, fc=fc, ec=ec, lw=lw, zorder=3))
    if text:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, zorder=4)


def vector(ax, x, y, w, h, fcs, ec="#222222", lw=1.8):
    """Stacked feature vector (ImmunoStruct's concatenated embedding)."""
    n = len(fcs)
    for i, fc in enumerate(fcs):
        ax.add_patch(matplotlib.patches.Rectangle((x, y + h * i / n), w, h / n, fc=fc, ec="none", zorder=3))
    ax.add_patch(matplotlib.patches.Rectangle((x, y), w, h, fc="none", ec=ec, lw=lw, zorder=4))


def callout(ax, x, y, w, h, parts, fc="#EEF5E9", color="#4E7D35", fs=14, r=0.25):
    """Rounded pastel callout whose key words are bold (RNAGenScape teaser). parts: list of (text, bold) lines."""
    box(ax, x, y, w, h, fc=fc, ec="none", r=r)
    ax.text(x + w / 2, y + h / 2, "\n".join(t for t, _ in parts), ha="center", va="center", fontsize=fs,
            color=color, linespacing=1.35, zorder=5)
