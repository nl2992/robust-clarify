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
# Semantic roles used across every figure of the paper.
ROLE = {"ours": PALETTE["blue_main"], "ours_light": PALETTE["blue_light"],
        "baseline": PALETTE["red_strong"], "baseline_light": PALETTE["red_1"],
        "variant": PALETTE["green_3"], "variant_light": PALETTE["green_1"],
        "reference": "#767676", "reference_light": PALETTE["neutral"]}
OUT = Path(__file__).resolve().parent


def apply_style(font_size=15, lw=2.0):
    plt.rcParams.update({
        "font.family": ["Arial", "Helvetica", "DejaVu Sans", "sans-serif"],
        "font.size": font_size, "axes.spines.right": False, "axes.spines.top": False,
        "axes.linewidth": lw, "legend.frameon": False, "svg.fonttype": "none",
        "xtick.major.width": lw, "ytick.major.width": lw, "pdf.fonttype": 42,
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
