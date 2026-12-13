#!/usr/bin/env python3
"""Unified 1.0x Full-Width (7.16 in) Publication Figure Generator for ARQA (fig1..fig7).

Generates 100% vector Type-42 PDFs (imgs=0) and 300-DPI QA PNGs directly from
verified empirical CSV/JSON result files (baseline synthetic benchmarks + Pillar 1
Loghub 7-host audit quorum + Pillar 2 live 5-collector Docker testbed).

Design standards:
  - Exact IEEEtran full width = 7.16 in (1.0x print scale -> zero downscale blur)
  - STIXGeneral / Times New Roman + mathtext.fontset='stix', 9.5-11.0 pt text
  - Colorblind-safe Okabe-Ito palette + distinct markers/hatches
  - Graphic-Rich domain-glyph Figure 1 with strict orthogonal (--|) connectors
  - Fail-closed CSV/JSON loading: zero silent zero defaults or swallowed exceptions
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Patch, Polygon, Rectangle
import numpy as np


STUDIO_DIR = Path(__file__).resolve().parent
BASE_DIR = STUDIO_DIR.parent
RESULTS_DIR = BASE_DIR / "results"
SYN_DIR = RESULTS_DIR / "baseline_synthetic"
OVERLEAF_DIR = BASE_DIR / "overleaf_submit"

# Okabe-Ito colorblind-safe publication palette
OI: Dict[str, str] = {
    "blue": "#0072B2",
    "orange": "#D55E00",
    "vermilion": "#D55E00",
    "green": "#009E73",
    "purple": "#CC79A7",
    "gold": "#B87D00",
    "sky": "#56B4E9",
    "slate": "#2C3E50",
    "grey": "#64748B",
    "black": "#111827",
    "blue_bg": "#EBF5FB",
    "orange_bg": "#FDF2EB",
    "green_bg": "#EBF8F4",
    "purple_bg": "#FAF1F6",
    "gold_bg": "#FDF8EA",
    "slate_bg": "#F4F6F8",
    "red_bg": "#FDECEC",
    "red": "#B91C1C",
}


def apply_ieee_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["STIXGeneral", "Times New Roman", "DejaVu Serif"],
            "mathtext.fontset": "stix",
            "font.size": 10.0,
            "axes.titlesize": 10.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 10.0,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
            "legend.fontsize": 9.2,
            "legend.frameon": True,
            "legend.facecolor": "white",
            "legend.framealpha": 0.96,
            "legend.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.9,
            "axes.edgecolor": "#334155",
            "grid.linestyle": ":",
            "grid.linewidth": 0.65,
            "grid.alpha": 0.45,
            "lines.linewidth": 1.85,
            "lines.markersize": 5.8,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "axes.unicode_minus": True,
        }
    )


def style_axes(ax: plt.Axes, grid: str = "major") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if grid:
        ax.grid(True, which=grid, linestyle=":", linewidth=0.65, alpha=0.45)


def load_csv_strict(path: Path) -> List[Dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Required data file missing: {path}")
    with path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError(f"CSV file is empty: {path}")
    return rows


def load_json_strict(path: Path) -> Dict[str, object]:
    if not path.is_file():
        raise FileNotFoundError(f"Required JSON file missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_fig(fig: plt.Figure, stem: str, tight: bool = True) -> Path:
    STUDIO_DIR.mkdir(parents=True, exist_ok=True)
    OVERLEAF_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = STUDIO_DIR / f"{stem}.pdf"
    png_path = STUDIO_DIR / f"{stem}.png"
    overleaf_pdf = OVERLEAF_DIR / f"{stem}.pdf"

    save_kw = {"bbox_inches": "tight", "pad_inches": 0.04} if tight else {}
    fig.savefig(pdf_path, format="pdf", **save_kw)
    fig.savefig(png_path, format="png", dpi=250, **save_kw)
    plt.close(fig)

    overleaf_pdf.write_bytes(pdf_path.read_bytes())
    return pdf_path


# ---------------------------------------------------------------------------
# Vector Glyph Primitives for Figure 1
# ---------------------------------------------------------------------------

def rbox(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    fc: str = "white",
    ec: str = OI["slate"],
    lw: float = 1.0,
    r: float = 0.07,
    ls: str = "-",
    zorder: float = 2,
    alpha: float = 1.0,
) -> FancyBboxPatch:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.0,rounding_size={r}",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        linestyle=ls,
        zorder=zorder,
        alpha=alpha,
    )
    ax.add_patch(patch)
    return patch


def ortho_arrow(
    ax: plt.Axes,
    pts: Sequence[Tuple[float, float]],
    color: str = OI["slate"],
    lw: float = 1.3,
    ls: str = "-",
    zorder: float = 6,
) -> None:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if len(pts) > 2:
        ax.plot(
            xs[:-1],
            ys[:-1],
            color=color,
            lw=lw,
            ls=ls,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=zorder,
        )
    arr = FancyArrowPatch(
        pts[-2],
        pts[-1],
        arrowstyle="-|>,head_length=5.2,head_width=2.8",
        color=color,
        lw=lw,
        linestyle=ls,
        shrinkA=0,
        shrinkB=0,
        mutation_scale=1.0,
        zorder=zorder + 0.2,
    )
    ax.add_patch(arr)


def draw_cylinder(ax: plt.Axes, cx: float, cy: float, w: float, h: float, fc: str, ec: str, zorder: float = 5) -> None:
    eh = h * 0.24
    ax.add_patch(Rectangle((cx - w / 2, cy - h / 2 + eh / 2), w, h - eh, fc=fc, ec="none", zorder=zorder))
    ax.plot([cx - w / 2, cx - w / 2], [cy - h / 2 + eh / 2, cy + h / 2 - eh / 2], color=ec, lw=1.0, zorder=zorder + 0.2)
    ax.plot([cx + w / 2, cx + w / 2], [cy - h / 2 + eh / 2, cy + h / 2 - eh / 2], color=ec, lw=1.0, zorder=zorder + 0.2)
    ax.add_patch(Ellipse((cx, cy - h / 2 + eh / 2), w, eh, fc=fc, ec=ec, lw=1.0, zorder=zorder + 0.1))
    ax.add_patch(Ellipse((cx, cy + h / 2 - eh / 2), w, eh, fc="white", ec=ec, lw=1.0, zorder=zorder + 0.3))


def draw_shield(ax: plt.Axes, cx: float, cy: float, s: float, fc: str, ec: str, label: str, zorder: float = 5) -> None:
    pts = [
        (cx, cy + s * 0.96),
        (cx + s * 0.85, cy + s * 0.56),
        (cx + s * 0.78, cy - s * 0.16),
        (cx, cy - s * 0.92),
        (cx - s * 0.78, cy - s * 0.16),
        (cx - s * 0.85, cy + s * 0.56),
    ]
    ax.add_patch(Polygon(pts, closed=True, fc=fc, ec=ec, lw=1.15, zorder=zorder))
    ax.text(cx, cy + 0.02, label, ha="center", va="center", fontsize=8.0, fontweight="bold", color=ec, zorder=zorder + 0.2)


def draw_key_glyph(ax: plt.Axes, cx: float, cy: float, s: float, color: str, zorder: float = 6) -> None:
    ax.add_patch(Circle((cx - s * 0.45, cy), s * 0.32, fc="white", ec=color, lw=1.1, zorder=zorder))
    ax.plot([cx - s * 0.13, cx + s * 0.75], [cy, cy], color=color, lw=1.2, zorder=zorder)
    ax.plot([cx + s * 0.42, cx + s * 0.42], [cy, cy - s * 0.28], color=color, lw=1.1, zorder=zorder)
    ax.plot([cx + s * 0.68, cx + s * 0.68], [cy, cy - s * 0.24], color=color, lw=1.1, zorder=zorder)


# ---------------------------------------------------------------------------
# Figure 1: Graphic-Rich Domain-Glyph Architecture (7.16 x 4.85 in, 1.0x)
# ---------------------------------------------------------------------------

def build_fig1() -> Path:
    W, H = 7.16, 4.85
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.axis("off")

    # =====================================================================
    # LAYER 1 (TOP): Multi-Host Sources + Key-Bound Admission + Support Sets
    # =====================================================================
    rbox(ax, 0.06, 2.72, 7.04, 2.07, fc=OI["blue_bg"], ec=OI["blue"], lw=1.15, ls="--", r=0.09, zorder=1, alpha=0.55)
    ax.text(
        0.18, 4.62,
        "Layer 1: Independent Evidence Domains, Cryptographic Admission, and Support Construction",
        ha="left", va="center", fontsize=9.8, fontweight="bold", color=OI["blue"], zorder=4,
    )

    # Box 1A: Real Multi-Host Sources (Loghub 7-Host + Live 5-Docker Containers)
    rbox(ax, 0.16, 2.84, 2.16, 1.60, fc="white", ec=OI["slate"], lw=1.05, r=0.07, zorder=3)
    ax.text(1.24, 4.29, "Multi-Domain Collectors", ha="center", va="center", fontsize=9.6, fontweight="bold", color=OI["slate"], zorder=5)

    # Top mini-glyph row: Loghub 7-Host Cylinder + mini alert sparkline
    draw_cylinder(ax, 0.45, 3.83, 0.30, 0.36, fc=OI["blue_bg"], ec=OI["blue"], zorder=5)
    # Mini alert waveform bars next to cylinder
    bar_x = [0.68, 0.75, 0.82, 0.89, 0.96, 1.03, 1.10]
    bar_h = [0.22, 0.12, 0.14, 0.06, 0.09, 0.05, 0.19]
    bar_c = [OI["vermilion"], OI["orange"], OI["orange"], OI["green"], OI["green"], OI["green"], OI["vermilion"]]
    for bx, bh, bc in zip(bar_x, bar_h, bar_c):
        ax.add_patch(Rectangle((bx, 3.68), 0.045, bh, fc=bc, ec="none", zorder=5))
    ax.text(1.66, 3.92, "Loghub 7 Hosts", ha="center", va="center", fontsize=8.8, fontweight="bold", color=OI["blue"], zorder=5)
    ax.text(1.66, 3.74, "14,000 events", ha="center", va="center", fontsize=8.3, color=OI["slate"], zorder=5)

    # Divider line inside 1A
    ax.plot([0.26, 2.22], [3.55, 3.55], color="#CBD5E1", lw=0.75, ls=":", zorder=4)

    # Bottom mini-glyph row: 5 Isolated Docker Container Nodes D0..D4
    docker_x = [0.38, 0.72, 1.06, 1.40, 1.74]
    docker_st = [
        (OI["red_bg"], OI["red"], r"$D_0$"),
        (OI["green_bg"], OI["green"], r"$D_1$"),
        (OI["green_bg"], OI["green"], r"$D_2$"),
        (OI["blue_bg"], OI["blue"], r"$D_3$"),
        (OI["slate_bg"], OI["grey"], r"$D_4$"),
    ]
    for dx, (bfc, bec, dlbl) in zip(docker_x, docker_st):
        rbox(ax, dx - 0.13, 3.16, 0.26, 0.28, fc=bfc, ec=bec, lw=0.95, r=0.04, zorder=5)
        ax.text(dx, 3.30, dlbl, ha="center", va="center", fontsize=8.0, fontweight="bold", color=bec, zorder=6)
    ax.text(2.06, 3.30, "HTTP", ha="center", va="center", fontsize=7.8, fontweight="bold", color=OI["slate"], zorder=5)
    ax.text(1.24, 2.98, r"5 Docker domains, $e=(\mathrm{id},d,a,b,\sigma,\phi,g)$", ha="center", va="center", fontsize=8.3, color=OI["black"], zorder=5)

    # Box 1B: Cryptographic Admission & Freshness Gate
    rbox(ax, 2.54, 2.84, 2.12, 1.60, fc="white", ec=OI["orange"], lw=1.05, r=0.07, zorder=3)
    ax.text(3.60, 4.29, "Key-Bound Admission", ha="center", va="center", fontsize=9.6, fontweight="bold", color=OI["orange"], zorder=5)
    draw_shield(ax, 2.94, 3.74, s=0.30, fc=OI["orange_bg"], ec=OI["orange"], label="HMAC", zorder=5)
    draw_key_glyph(ax, 2.94, 3.24, s=0.22, color=OI["orange"], zorder=5)
    ax.text(3.96, 3.92, r"$\mathrm{Verify}_{K_d}(e)=1$", ha="center", va="center", fontsize=9.2, fontweight="bold", color=OI["black"], zorder=5)
    ax.text(3.96, 3.60, r"$t_{\mathrm{now}}-t_e \leq \Delta_{\max}$", ha="center", va="center", fontsize=9.0, color=OI["slate"], zorder=5)
    ax.text(3.96, 3.28, r"Nonce $\mathrm{id} \notin \mathcal{S}_{\mathrm{seen}}$", ha="center", va="center", fontsize=9.0, color=OI["slate"], zorder=5)
    ax.text(3.60, 2.98, r"Optional verified $g$-collapse ($\mathcal{E}_{\mathrm{acc}}$)", ha="center", va="center", fontsize=8.5, fontweight="bold", color=OI["orange"], zorder=5)

    # Box 1C: Per-Assertion Deduplication & Conflict Veto
    rbox(ax, 4.88, 2.84, 2.12, 1.60, fc="white", ec=OI["blue"], lw=1.05, r=0.07, zorder=3)
    ax.text(5.94, 4.29, "Deduplication & Veto", ha="center", va="center", fontsize=9.6, fontweight="bold", color=OI["blue"], zorder=5)
    rbox(ax, 5.02, 3.68, 0.86, 0.36, fc=OI["green_bg"], ec=OI["green"], lw=0.9, r=0.04, zorder=5)
    ax.text(5.45, 3.86, r"$D_a^+$ (pos)", ha="center", va="center", fontsize=8.9, fontweight="bold", color=OI["green"], zorder=6)
    rbox(ax, 6.00, 3.68, 0.86, 0.36, fc=OI["orange_bg"], ec=OI["orange"], lw=0.9, r=0.04, zorder=5)
    ax.text(6.43, 3.86, r"$D_a^-$ (neg)", ha="center", va="center", fontsize=8.9, fontweight="bold", color=OI["orange"], zorder=6)
    ax.text(5.94, 3.42, r"Existential sets per control $a \in \mathcal{A}$", ha="center", va="center", fontsize=8.6, color=OI["black"], zorder=5)
    rbox(ax, 4.98, 2.91, 1.92, 0.36, fc=OI["purple_bg"], ec=OI["purple"], lw=0.85, r=0.04, zorder=5)
    ax.text(5.94, 3.09, r"Veto $E_{\mathrm{veto}} = \bigcup_a (D_a^+ \cap D_a^-)$", ha="center", va="center", fontsize=8.5, fontweight="bold", color=OI["purple"], zorder=6)

    # =====================================================================
    # MID SEPARATION BAND
    # =====================================================================
    mid_y = 2.45
    ax.plot([0.06, 7.10], [mid_y, mid_y], color=OI["slate"], lw=1.0, ls="--", zorder=2)
    rbox(ax, 0.62, mid_y - 0.17, 4.92, 0.34, fc="white", ec=OI["slate"], lw=0.85, r=0.05, zorder=4)
    ax.text(
        3.08, mid_y,
        r"Structural Gap: Per-control quorums $|D_a^+| \geq q$ do not imply $|\bigcap_a D_a^+| \geq q$",
        ha="center", va="center", fontsize=9.0, fontweight="bold", color=OI["slate"], zorder=5,
    )

    # =====================================================================
    # LAYER 2 (BOTTOM): Side-by-Side Mechanistic Contrast (Naive vs. ARQA)
    # =====================================================================
    # Left Panel: Baseline Naive / Per-Assertion Quorum (Muted Red/Grey)
    rbox(ax, 0.06, 0.08, 2.38, 2.08, fc=OI["red_bg"], ec=OI["red"], lw=1.05, ls=":", r=0.09, zorder=1, alpha=0.55)
    ax.text(1.25, 1.99, "Baseline Quorums (Vulnerable)", ha="center", va="center", fontsize=9.4, fontweight="bold", color=OI["red"], zorder=4)

    # Mini contrast diagram inside Baseline box: 3 unaligned columns + flood
    rbox(ax, 0.16, 0.22, 2.18, 1.58, fc="white", ec="#FCA5A5", lw=0.95, r=0.06, zorder=3)
    # 3 assertion columns showing split {0,1,2}, {0,1,3}, {0,2,3}
    col_x = [0.50, 1.25, 2.00]
    col_lbls = [r"$D_A^+$", r"$D_B^+$", r"$D_C^+$"]
    col_sets = ["{0,1,2}", "{0,1,3}", "{0,2,3}"]
    for cx, cl, cs in zip(col_x, col_lbls, col_sets):
        rbox(ax, cx - 0.28, 1.15, 0.56, 0.50, fc=OI["slate_bg"], ec=OI["grey"], lw=0.8, r=0.04, zorder=5)
        ax.text(cx, 1.50, cl, ha="center", va="center", fontsize=8.6, fontweight="bold", color=OI["slate"], zorder=6)
        ax.text(cx, 1.29, cs, ha="center", va="center", fontsize=8.2, color=OI["black"], zorder=6)
    ax.text(1.25, 0.94, r"Each $|D_a^+| = 3 \geq q$, yet $|C^+| = 1$", ha="center", va="center", fontsize=8.6, color=OI["black"], zorder=5)
    rbox(ax, 0.26, 0.34, 1.98, 0.44, fc=OI["red_bg"], ec=OI["red"], lw=0.9, r=0.05, zorder=5)
    ax.text(1.25, 0.63, "False Certification:", ha="center", va="center", fontsize=8.6, fontweight="bold", color=OI["red"], zorder=6)
    ax.text(1.25, 0.44, "24.6% Loghub | 100% Flood/Split", ha="center", va="center", fontsize=8.2, color=OI["red"], zorder=6)

    # Right Panel: ARQA Common-Domain Intersection + Ordered 3-State Appraisal
    rbox(ax, 2.58, 0.08, 4.52, 2.08, fc=OI["green_bg"], ec=OI["green"], lw=1.15, ls="--", r=0.09, zorder=1, alpha=0.55)
    ax.text(2.70, 1.99, "Layer 2: ARQA Intersection & Appraisal", ha="left", va="center", fontsize=9.5, fontweight="bold", color=OI["green"], zorder=4)

    # 2A (Right inside Layer 2): Authentic 3-Circle Venn Intersection
    rbox(ax, 4.86, 0.22, 2.14, 1.58, fc="white", ec=OI["blue"], lw=1.05, r=0.06, zorder=3)
    ax.text(5.93, 1.65, "Common-Domain Intersection", ha="center", va="center", fontsize=9.2, fontweight="bold", color=OI["blue"], zorder=5)
    vx, vy, vr = 5.42, 0.96, 0.33
    ax.add_patch(Circle((vx - 0.16, vy + 0.11), vr, fc=OI["blue_bg"], ec=OI["blue"], lw=1.0, alpha=0.60, zorder=4))
    ax.add_patch(Circle((vx + 0.16, vy + 0.11), vr, fc=OI["green_bg"], ec=OI["green"], lw=1.0, alpha=0.60, zorder=4.1))
    ax.add_patch(Circle((vx, vy - 0.14), vr, fc=OI["orange_bg"], ec=OI["orange"], lw=1.0, alpha=0.60, zorder=4.2))
    ax.add_patch(Circle((vx, vy + 0.02), 0.13, fc=OI["green"], ec="white", lw=0.9, zorder=5.2))
    ax.text(vx, vy + 0.02, r"$C^+$", ha="center", va="center", fontsize=8.3, fontweight="bold", color="white", zorder=5.5)
    ax.text(vx - 0.34, vy + 0.31, r"$D_A^+$", fontsize=8.2, color=OI["blue"], fontweight="bold", zorder=5.5)
    ax.text(vx + 0.19, vy + 0.31, r"$D_B^+$", fontsize=8.2, color=OI["green"], fontweight="bold", zorder=5.5)
    ax.text(vx, vy - 0.42, r"$D_C^+$", fontsize=8.2, color=OI["orange"], ha="center", fontweight="bold", zorder=5.5)

    ax.text(6.46, 1.24, r"$C^+ = \bigcap_a\, D_a^{+\prime}$", ha="center", va="center", fontsize=9.0, fontweight="bold", color=OI["blue"], zorder=5)
    ax.text(6.46, 0.90, r"$C^- = \bigcap_a\, D_a^{-\prime}$", ha="center", va="center", fontsize=9.0, fontweight="bold", color=OI["orange"], zorder=5)
    ax.text(6.46, 0.52, "or Tiered / Role", ha="center", va="center", fontsize=8.4, color=OI["slate"], zorder=5)

    # 2B (Left inside Layer 2): Ordered Three-State Verdict + Traffic-Light Dots
    rbox(ax, 2.68, 0.22, 1.98, 1.58, fc="white", ec=OI["green"], lw=1.05, r=0.06, zorder=3)
    ax.text(3.67, 1.65, "Ordered Appraisal Rule", ha="center", va="center", fontsize=9.2, fontweight="bold", color=OI["green"], zorder=5)
    verdicts = [
        (2.77, 1.21, 1.80, r"$|C^+| \geq q \Rightarrow$ Affirmative", OI["green_bg"], OI["green"]),
        (2.77, 0.85, 1.80, r"$|C^-| \geq q \Rightarrow$ Rejected", OI["orange_bg"], OI["orange"]),
        (2.77, 0.49, 1.80, r"Else $\Rightarrow$ Indeterminate", OI["slate_bg"], OI["slate"]),
    ]
    for bx, by, bw, lbl, bfc, bec in verdicts:
        rbox(ax, bx, by, bw, 0.28, fc=bfc, ec=bec, lw=0.85, r=0.04, zorder=5)
        ax.add_patch(Circle((bx + 0.11, by + 0.14), 0.05, fc=bec, ec="none", zorder=6))
        ax.text(bx + 0.98, by + 0.14, lbl, ha="center", va="center", fontsize=8.5, fontweight="bold", color=bec, zorder=6)
    ax.text(3.67, 0.33, "0.0% FC (Loghub & Docker)", ha="center", va="center", fontsize=8.3, fontweight="bold", color=OI["blue"], zorder=6)

    # =====================================================================
    # STRICT ORTHOGONAL ROUTING ARROWS (ZERO DIAGONALS, ZERO TEXT CROSSING)
    # =====================================================================
    ortho_arrow(ax, [(2.32, 3.64), (2.54, 3.64)], color=OI["slate"], lw=1.25)
    ortho_arrow(ax, [(4.66, 3.64), (4.88, 3.64)], color=OI["orange"], lw=1.25)
    # Down from 1C into Layer 2 Venn along clear right channel (x=6.42, clear of left-aligned Layer 2 title)
    ortho_arrow(ax, [(6.42, 2.84), (6.42, 1.80)], color=OI["blue"], lw=1.35)
    # Left from Venn to Ordered 3-State Rule
    ortho_arrow(ax, [(4.86, 1.01), (4.66, 1.01)], color=OI["green"], lw=1.30)

    return save_fig(fig, "fig1", tight=False)


# ---------------------------------------------------------------------------
# Figure 2: Split-Assertion Support Matrix + Core 25k Benchmark (7.16 x 3.55 in)
# ---------------------------------------------------------------------------

def build_fig2() -> Path:
    split_rows = load_csv_strict(SYN_DIR / "topologies_and_split.csv")
    prim_rows = load_csv_strict(SYN_DIR / "primary_metrics_reconciled.csv")
    domains = [r["domain"] for r in split_rows]

    fig, (ax0, ax1) = plt.subplots(
        1, 2, figsize=(7.16, 3.55), gridspec_kw={"width_ratios": [1.0, 1.58]}, constrained_layout=True
    )

    mat = np.array(
        [
            [int(r["split_availability"]) for r in split_rows],
            [int(r["split_backup"]) for r in split_rows],
            [int(r["split_access"]) for r in split_rows],
        ],
        dtype=float,
    )
    ax0.set_xlim(-0.5, len(domains) - 0.5)
    ax0.set_ylim(2.5, -0.5)
    for ri in range(3):
        for ci in range(len(domains)):
            v = int(mat[ri, ci])
            fc = "#DDF3EC" if v == 1 else "#F3F5F7"
            ax0.add_patch(Rectangle((ci - 0.5, ri - 0.5), 1.0, 1.0, facecolor=fc, edgecolor="white", linewidth=1.6, zorder=2))
            ax0.text(
                ci, ri, "+" if v == 1 else "\u2014",
                ha="center", va="center", fontsize=10.5, fontweight="bold" if v == 1 else "normal",
                color="#104E3B" if v == 1 else "#6B7280", zorder=4,
            )
    ax0.add_patch(Rectangle((-0.46, -0.46), 0.92, 2.92, fill=False, edgecolor=OI["blue"], linewidth=1.8, zorder=6))
    ax0.set_xticks(range(len(domains)))
    ax0.set_xticklabels(domains, fontsize=9.5, fontweight="bold")
    ax0.set_yticks(range(3))
    ax0.set_yticklabels(["Availability", "Backup", "Access"], fontsize=9.5, fontweight="bold")
    ax0.tick_params(length=0)
    for sp in ax0.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#4D4D4D")
        sp.set_linewidth(0.8)

    h_a = [
        Patch(facecolor="#DDF3EC", edgecolor="#104E3B", lw=0.9, label="+ Positive domain support"),
        Patch(facecolor="none", edgecolor=OI["blue"], lw=1.6, label=r"Common domain $D_0$"),
    ]
    ax0.legend(handles=h_a, loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=1, fontsize=9.0, frameon=True)
    ax0.set_title(r"(a) Split Support ($|C^+| = 1 < 3$)", fontsize=10.3, fontweight="bold", pad=44)

    labels = ["ARQA", "Per-Assert.\nDom. Maj.", "Global\nDom. Maj.", "Source\nMajority", "Naive\n$q = 3$"]
    in_model = [float(r["in_model_false_acc_pct"]) for r in prim_rows]
    split_fa = [float(r["split_false_acc_pct"]) for r in prim_rows]
    comp_k1 = [float(r["comp_key_f1_fanout_fa_pct"]) for r in prim_rows]
    coherent = [float(r["coherent_true_acc_pct"]) for r in prim_rows]

    x = np.arange(len(labels))
    w = 0.20
    b0 = ax1.bar(x - 1.5 * w, in_model, width=w, color=OI["slate"], edgecolor="#2C3E50", lw=0.7, label=r"In-model false ($n=1{,}875$)", zorder=3)
    b1 = ax1.bar(x - 0.5 * w, split_fa, width=w, color=OI["vermilion"], edgecolor="#2C3E50", lw=0.7, hatch="//", label=r"Split false ($n=625$)", zorder=3)
    b2 = ax1.bar(x + 0.5 * w, comp_k1, width=w, color=OI["gold"], edgecolor="#2C3E50", lw=0.7, hatch="..", label=r"Comp. key $f=1$ FA", zorder=3)
    b3 = ax1.bar(x + 1.5 * w, coherent, width=w, color=OI["green"], edgecolor="#2C3E50", lw=0.7, label="True & tamper TA", zorder=3)
    for bars in (b0, b1, b2, b3):
        for rect in bars:
            val = rect.get_height()
            txt = f"{val:.0f}%" if val in (0.0, 100.0) else f"{val:.1f}%"
            ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.2, txt, ha="center", va="bottom", fontsize=8.8, fontweight="bold", rotation=90)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9.1)
    ax1.set_ylim(0, 145)
    ax1.set_yticks([0, 25, 50, 75, 100])
    ax1.set_ylabel("Affirmative Rate (%)", fontsize=9.8)
    style_axes(ax1, grid="major")
    ax1.xaxis.grid(False)
    ax1.text(2.0, 134.5, "ARQA alone holds 0% across all three false-acceptance strata", ha="center", va="center", fontsize=8.8, fontweight="bold", color=OI["blue"])
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, fontsize=8.8, columnspacing=0.8, handlelength=1.3)
    ax1.set_title("(b) Core Benchmark Acceptance (25,000 Rows)", fontsize=10.3, fontweight="bold", pad=44)

    return save_fig(fig, "fig2")


# ---------------------------------------------------------------------------
# Figure 3: Eight-Mode Decision Heatmap (7.16 x 3.25 in)
# ---------------------------------------------------------------------------

def build_fig3() -> Path:
    rows = load_csv_strict(SYN_DIR / "scenario_decisions.csv")
    cols = [
        ("one_dom_bal", "1-domain\nbalanced"),
        ("one_dom_fan", "1-domain\nfan-out"),
        ("split_assert", "Split\nassertions"),
        ("two_dom_ctrl", "2-domain\ncontrol"),
        ("missing_assert", "Negative\naccess"),
        ("tamper_fan", "Tamper\nfan-out"),
        ("true_bal", "True\nbalanced"),
        ("true_fan", "True\nfan-out"),
    ]
    bg_map = {"Rej.": "#FBE5D8", "Ind.": "#FDF5DC", "Aff.": "#DDF3EC"}
    color_map = {"Rej.": "#8A3400", "Ind.": "#7D5600", "Aff.": "#104E3B"}
    methods = [r["method"] for r in rows]

    fig, ax = plt.subplots(figsize=(7.16, 3.25))
    fig.subplots_adjust(left=0.23, right=0.985, top=0.80, bottom=0.15)
    ax.set_xlim(-0.5, len(cols) - 0.5)
    ax.set_ylim(len(rows) - 0.5, -0.5)

    for i, r in enumerate(rows):
        for j, (c_key, _) in enumerate(cols):
            lbl = r[c_key]
            ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1.0, 1.0, facecolor=bg_map[lbl], edgecolor="white", lw=1.6, zorder=2))
            ax.text(j, i, lbl, ha="center", va="center", fontsize=9.6, fontweight="bold", color=color_map[lbl], zorder=4)

    ax.add_patch(Rectangle((-0.46, -0.46), len(cols) - 0.08, 0.92, fill=False, edgecolor=OI["blue"], lw=1.9, zorder=6))
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels([c_lbl for _, c_lbl in cols], fontsize=9.1)
    ax.set_yticks(range(len(methods)))
    ax.set_yticklabels(methods, fontsize=9.3, fontweight="bold")
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#4D4D4D")
        sp.set_linewidth(0.8)

    handles = [
        Patch(facecolor="#DDF3EC", edgecolor="#104E3B", lw=0.9, label="Aff. = Affirmative quorum"),
        Patch(facecolor="#FBE5D8", edgecolor="#8A3400", lw=0.9, label="Rej. = Rejected quorum"),
        Patch(facecolor="#FDF5DC", edgecolor="#7D5600", lw=0.9, label="Ind. = Indeterminate quorum"),
        Patch(facecolor="none", edgecolor=OI["blue"], lw=1.7, label="ARQA common-domain rule"),
    ]
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.56, 0.99), ncol=2, frameon=False, fontsize=9.2, columnspacing=1.5)
    return save_fig(fig, "fig3")


# ---------------------------------------------------------------------------
# Figure 4: Specialization FRR + Sybil Splitting (7.16 x 3.70 in)
# ---------------------------------------------------------------------------

def build_fig4() -> Path:
    spec_rows = load_csv_strict(SYN_DIR / "arqa_specialization_tiers.csv")
    sybil_rows = load_csv_strict(SYN_DIR / "arqa_keybind_sybil.csv")
    spec_map = {(r["scenario"], r["policy"]): r for r in spec_rows}
    syb_map = {(r["experiment"], r["param"], r["method"]): r for r in sybil_rows}

    fig, (ax0, ax1) = plt.subplots(
        1, 2, figsize=(7.16, 3.70), gridspec_kw={"width_ratios": [1.08, 1.0]}, constrained_layout=True
    )

    sc_list = ["spec_0_gen_valid", "spec_1_gen_valid", "spec_2_gen_valid", "spec_3_gen_valid"]
    x = np.arange(len(sc_list))
    x_lbls = ["0 gen.\n(pure spec.)", "1 gen.\n+ 5 spec.", "2 gen.\n+ 4 spec.", "3 gen.\n+ 3 spec."]
    for pol_key, pol_lbl, fmt, col in [
        ("StrictARQA", "Strict ARQA", "o-", OI["blue"]),
        ("OverlapTiered_c2", "Overlap-Tiered ($c=2$)", "s--", OI["purple"]),
        ("RoleScoped_c1", "Role-Scoped ($c=1$)", "^-", OI["green"]),
        ("PerAssertDomMaj", "Per-Assert. Maj.", "d:", OI["vermilion"]),
    ]:
        vals = [float(spec_map[(sc, pol_key)]["false_rejection_rate_pct"]) for sc in sc_list]
        cis = [float(spec_map[(sc, pol_key)]["aff_ci95_half_pct"]) for sc in sc_list]
        ax0.errorbar(x, vals, yerr=cis, fmt=fmt, color=col, lw=1.8, ms=5.5, capsize=3.2, label=pol_lbl, zorder=4)

    ax0.set_xticks(x)
    ax0.set_xticklabels(x_lbls, fontsize=9.2)
    ax0.set_xlim(-0.28, 3.25)
    ax0.set_ylim(-6, 130)
    ax0.set_yticks([0, 25, 50, 75, 100])
    ax0.set_ylabel("False-Rejection Rate (% \u00b1 95% $t$-CI)", fontsize=9.7)
    style_axes(ax0, grid="major")
    ax0.xaxis.grid(False)
    ax0.text(
        1.52, 118.5, "Role-Scoped ($c=1$): 0.24% FRR & 0.0% spoof FAR",
        ha="center", va="center", fontsize=8.5, fontweight="bold", color=OI["green"],
        bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor=OI["green"], lw=0.9), zorder=6,
    )
    ax0.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, fontsize=8.7, columnspacing=0.6, handlelength=1.3)
    ax0.set_title("(a) Specialized-Domain False Rejection", fontsize=10.2, fontweight="bold", pad=44)

    s_vals = [1, 2, 3, 4, 5]
    xs = np.array(s_vals)
    dom_only_ver = [float(syb_map[("sybil_split_verified_g", f"s={s}", "ARQA_DomainOnly")]["false_acc_pct"]) for s in s_vals]
    grp_ver = [float(syb_map[("sybil_split_verified_g", f"s={s}", "ARQA_GroupCollapse")]["false_acc_pct"]) for s in s_vals]
    grp_spoof = [float(syb_map[("sybil_split_spoofed_g", f"s={s}", "ARQA_GroupCollapse")]["false_acc_pct"]) for s in s_vals]

    ax1.plot(xs, dom_only_ver, "s--", color=OI["vermilion"], lw=1.8, ms=5.6, label="ARQA (domain label $d$)", zorder=4)
    ax1.plot(xs, grp_spoof, "^:", color=OI["gold"], lw=1.8, ms=5.8, label="ARQA + $g$ (spoofed $g$)", zorder=4)
    ax1.plot(xs, grp_ver, "o-", color=OI["blue"], lw=2.0, ms=5.6, label="ARQA + $g$ (verified $g$)", zorder=5)
    ax1.axvline(3.0, color=OI["slate"], ls="--", lw=1.0, alpha=0.75, zorder=2)
    ax1.text(3.12, 42.0, "$s = q = 3$\nthreshold", fontsize=9.1, color=OI["slate"], fontweight="bold", ha="left", va="center", bbox=dict(facecolor="white", alpha=1.0, edgecolor="none", pad=1.5), zorder=6)
    ax1.set_xticks(s_vals)
    ax1.set_xticklabels([str(s) for s in s_vals], fontsize=9.5)
    ax1.set_xlabel("Sybil Labels $s$ from One Physical Principal", fontsize=9.6)
    ax1.set_ylim(-6, 114)
    ax1.set_yticks([0, 25, 50, 75, 100])
    ax1.set_ylabel("Sybil False Acceptance (%)", fontsize=9.7)
    style_axes(ax1, grid="major")
    ax1.xaxis.grid(False)
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, fontsize=8.5, columnspacing=0.6, handlelength=1.3)
    ax1.set_title("(b) Sybil Splitting & Group-Root Boundary", fontsize=10.2, fontweight="bold", pad=44)

    return save_fig(fig, "fig4")


# ---------------------------------------------------------------------------
# Figure 5: Randomized (n,k,q,f) Boundary + Equivocation Veto (7.16 x 3.75 in)
# ---------------------------------------------------------------------------

def build_fig5() -> Path:
    nkqf_rows = load_csv_strict(SYN_DIR / "arqa_randomized_nkqf.csv")
    stress_rows = load_csv_strict(SYN_DIR / "arqa_stochastic_stress.csv")
    nk_map = {(int(r["n"]), int(r["k"]), int(r["q"]), int(r["f_adv"]), r["method"]): r for r in nkqf_rows}
    st_map = {(r["regime"], r["method"]): r for r in stress_rows}

    fig, (ax0, ax1) = plt.subplots(
        1, 2, figsize=(7.16, 3.45), gridspec_kw={"width_ratios": [1.0, 1.15]}, constrained_layout=True
    )

    f_vals = [0, 1, 2, 3]
    xf = np.array(f_vals)
    for m_key, m_lbl, fmt, col in [
        ("ARQA_ConflictVeto", "Conflict Veto", "o-", OI["blue"]),
        ("ARQA", "ARQA (std.)", "^-", OI["green"]),
        ("PerAssertDomMaj", "Per-Assert. Maj.", "s--", OI["purple"]),
        ("SourceMaj", "Source Maj.", "d:", OI["vermilion"]),
    ]:
        fprs = [float(nk_map[(5, 3, 3, f_v, m_key)]["fpr_pct"]) for f_v in f_vals]
        cis = [float(nk_map[(5, 3, 3, f_v, m_key)]["fpr_ci95"]) for f_v in f_vals]
        ax0.errorbar(xf, fprs, yerr=cis, fmt=fmt, color=col, lw=1.8, ms=5.4, capsize=3.2, label=m_lbl, zorder=4)

    ax0.axvline(3.0, color=OI["slate"], ls="--", lw=1.0, alpha=0.75, zorder=2)
    ax0.set_xticks(f_vals)
    ax0.set_xticklabels([f"$f={f_v}$" for f_v in f_vals], fontsize=9.4)
    ax0.set_xlabel("Compromised Domains $f$ ($n=5, k=3, q=3$)", fontsize=9.6)
    ax0.set_ylim(-6, 114)
    ax0.set_yticks([0, 25, 50, 75, 100])
    ax0.set_ylabel("Randomized False-Positive Rate (%)", fontsize=9.7)
    style_axes(ax0, grid="major")
    ax0.xaxis.grid(False)
    ax0.text(
        1.12, 66.0, "Conflict Veto:\n0.04% FPR ($f=2$)",
        ha="center", va="center", fontsize=8.9, fontweight="bold", color=OI["blue"],
        bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor=OI["blue"], lw=0.9), zorder=6,
    )
    ax0.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, fontsize=8.8, columnspacing=0.6, handlelength=1.3)
    ax0.set_title("(a) Randomized Adversarial Boundary", fontsize=10.2, fontweight="bold", pad=44)

    methods_b = ["ARQA_ConflictVeto", "ARQA", "PerAssertDomMaj", "SourceMaj", "NaiveQ3"]
    m_lbls_b = ["Conflict\nVeto", "ARQA\n(std.)", "Per-Ass.\nMaj.", "Source\nMaj.", "Naive\n$q=3$"]
    eq_fa = [float(st_map[("equivocation_attack_drop_15pct", m)]["byz_equiv_false_acc_pct"]) for m in methods_b]
    coh_ta_b = [float(st_map[("equivocation_attack_drop_15pct", m)]["coherent_true_acc_pct"]) for m in methods_b]

    xb = np.arange(len(methods_b))
    wb = 0.36
    b1 = ax1.bar(xb - wb / 2, eq_fa, width=wb, color=OI["orange"], edgecolor="#2C3E50", lw=0.8, label="Equivocation false acc.", zorder=3)
    b2 = ax1.bar(xb + wb / 2, coh_ta_b, width=wb, color=OI["green"], edgecolor="#2C3E50", lw=0.8, label="Coherent true acc.", zorder=3)
    for rect, val in zip(b1, eq_fa):
        ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.2, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.9, fontweight="bold", rotation=90)
    for rect, val in zip(b2, coh_ta_b):
        ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.2, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.9, fontweight="bold", rotation=90)

    ax1.set_xticks(xb)
    ax1.set_xticklabels(m_lbls_b, fontsize=9.1)
    ax1.set_ylim(0, 168)
    ax1.set_yticks([0, 25, 50, 75, 100])
    ax1.set_ylabel("Acceptance Rate (%)", fontsize=9.7)
    style_axes(ax1, grid="major")
    ax1.xaxis.grid(False)
    ax1.text(
        2.0, 150.0, r"$\bigcup_a (D_a^+ \cap D_a^-)$ veto cuts FA: 97.2% $\rightarrow$ 0.0%",
        ha="center", va="center", fontsize=8.8, fontweight="bold", color=OI["blue"],
        bbox=dict(boxstyle="round,pad=0.36", facecolor="white", edgecolor=OI["blue"], lw=0.85), zorder=6,
    )
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, fontsize=8.8, columnspacing=0.6, handlelength=1.3)
    ax1.set_title("(b) Equivocation Attack (15% Dropout)", fontsize=10.2, fontweight="bold", pad=44)

    return save_fig(fig, "fig5")


# ---------------------------------------------------------------------------
# Figure 6: CPU Scaling + 720-Hour Compliance Trace (7.16 x 3.70 in)
# ---------------------------------------------------------------------------

def build_fig6() -> Path:
    scale_rows = load_csv_strict(SYN_DIR / "arqa_runtime_scaling.csv")
    trace_rows = load_csv_strict(SYN_DIR / "arqa_compliance_trace.csv")

    fig, (ax0, ax1) = plt.subplots(
        1, 2, figsize=(7.16, 3.45), gridspec_kw={"width_ratios": [1.0, 1.15]}, constrained_layout=True
    )

    for n_dom, k_ass, lbl_suf, fmt_dec, fmt_full, col, ms_d, ms_f in [
        (5, 3, "$n=5, k=3$", "o-", "o--", OI["blue"], 5.8, 5.5),
        (50, 10, "$n=50, k=10$", "s-", "s--", OI["vermilion"], 4.6, 4.4),
    ]:
        sub = [r for r in scale_rows if int(r["n_domains"]) == n_dom and int(r["k_assertions"]) == k_ass]
        ns = [int(r["n_records"]) for r in sub]
        t_dec = [float(r["decision_median_ms"]) for r in sub]
        t_full = [float(r["full_hmac_median_ms"]) for r in sub]
        ax0.loglog(ns, t_dec, fmt_dec, color=col, lw=1.8, ms=ms_d, label=f"Set dec. ({lbl_suf})", zorder=4)
        ax0.loglog(ns, t_full, fmt_full, color=col, lw=1.6, ms=ms_f, alpha=0.85, label=f"HMAC+dec. ({lbl_suf})", zorder=3)

    ax0.set_xlabel("Submitted Reports per Batch $N$", fontsize=9.7)
    ax0.set_ylabel("Median Wall-Clock Latency (ms)", fontsize=9.7)
    style_axes(ax0, grid="major")
    t_25k = float(
        next(
            r["decision_median_ms"]
            for r in scale_rows
            if int(r["n_domains"]) == 5 and int(r["k_assertions"]) == 3 and int(r["n_records"]) == 25000
        )
    )
    ax0.annotate(
        f"{t_25k:.2f} ms @ 25k\n(set intersection)",
        xy=(25000, t_25k * 0.78),
        xytext=(5500, 0.015),
        fontsize=8.8,
        fontweight="bold",
        color=OI["blue"],
        ha="center",
        va="center",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor=OI["blue"], lw=0.85),
        arrowprops=dict(arrowstyle="-|>", color=OI["blue"], lw=1.15, shrinkB=5),
        zorder=8,
    )
    ax0.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, fontsize=8.5, columnspacing=0.45, handlelength=1.25)
    ax0.set_title("(a) Measured CPU Scaling ($N = 45$ to $10^5$)", fontsize=10.1, fontweight="bold", pad=44)

    t_map = {r["method"]: r for r in trace_rows}
    m_order = ["ARQA_ConflictVeto", "ARQA", "PerAssertDomMaj", "GlobalDomMaj", "SourceMaj"]
    m_lbls = ["Conflict\nVeto", "ARQA\n(std.)", "Per-Ass.\nMaj.", "Global\nMaj.", "Source\nMaj."]
    fprs = [float(t_map[m]["fpr_pct"]) for m in m_order]
    baccs = [float(t_map[m]["balanced_acc_pct"]) for m in m_order]

    xt = np.arange(len(m_order))
    wt = 0.36
    b_fpr = ax1.bar(xt - wt / 2, fprs, width=wt, color=OI["vermilion"], edgecolor="#2C3E50", lw=0.8, label="False-positive rate (%)", zorder=3)
    b_bacc = ax1.bar(xt + wt / 2, baccs, width=wt, color=OI["green"], edgecolor="#2C3E50", lw=0.8, label="Balanced accuracy (%)", zorder=3)
    for rect, val in zip(b_fpr, fprs):
        ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.2, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold", rotation=90)
    for rect, val in zip(b_bacc, baccs):
        ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.2, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold", rotation=90)

    ax1.set_xticks(xt)
    ax1.set_xticklabels(m_lbls, fontsize=9.1)
    ax1.set_ylim(0, 138)
    ax1.set_yticks([0, 25, 50, 75, 100])
    ax1.set_ylabel("Trace Metric (%)", fontsize=9.7)
    style_axes(ax1, grid="major")
    ax1.xaxis.grid(False)
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, fontsize=8.8, columnspacing=0.6, handlelength=1.3)
    ax1.set_title("(b) 720-Hour Compliance Trace Replay", fontsize=10.1, fontweight="bold", pad=44)

    return save_fig(fig, "fig6")


# ---------------------------------------------------------------------------
# Figure 7: Real-World Validation — Loghub 7-Host + Live 5-Docker Testbed
# (7.16 x 5.15 in, 1.0x full width, 3-panel layout)
# ---------------------------------------------------------------------------

def build_fig7() -> Path:
    lh_rows = load_csv_strict(RESULTS_DIR / "loghub_7host_summary.csv")
    dk_rows = load_csv_strict(RESULTS_DIR / "docker_testbed_summary.csv")
    dk_prov = load_json_strict(RESULTS_DIR / "docker_testbed_provenance.json")

    lh_map = {(r["scenario"], r["method"]): r for r in lh_rows}
    dk_map = {(r["regime"], r["method"]): r for r in dk_rows}

    fig = plt.figure(figsize=(7.16, 4.95))
    # Explicit exact axes placement so Panel (c) labels never compress Panels (a) and (b)
    ax_lh = fig.add_axes([0.09, 0.525, 0.39, 0.345])
    ax_dk = fig.add_axes([0.58, 0.525, 0.40, 0.345])
    ax_lat = fig.add_axes([0.34, 0.09, 0.64, 0.29])

    # Shared 5-policy style across Loghub (q=4) and Docker (q=3)
    shared_styles = [
        ("ARQA_ConflictVeto", "ARQA_ConflictVeto", "Conflict Veto", OI["blue"], ""),
        ("ARQA", "ARQA", "ARQA (std.)", OI["green"], ""),
        ("PerAssertDomMaj", "PerAssertDomMaj", "Per-Assert. Maj.", OI["purple"], "//"),
        ("SourceMaj", "SourceMaj", "Source Maj.", OI["gold"], ".."),
        ("NaiveQ4", "NaiveQ3", "Naive ($q=4$/$3$)", OI["vermilion"], "xx"),
    ]

    # --- Panel (a): Real Loghub 7-Host Security Audit Quorum (14,000 events) ---
    lh_scenarios = [
        ("clean_7host", "Clean\n7-Host"),
        ("flood_1host_equiv", "1-Host Flood\n+ Equiv."),
        ("host_dropout_20pct", "20% Host\nDropout"),
        ("correlated_incident", "Correlated\nIncident"),
    ]
    x_a = np.arange(len(lh_scenarios))
    w_a = 0.165
    for m_idx, (m_lh, _m_dk, m_lbl, col, hatch) in enumerate(shared_styles):
        vals = [float(lh_map[(sc, m_lh)]["false_cert_pct"]) for sc, _ in lh_scenarios]
        lo = [max(0.0, float(lh_map[(sc, m_lh)]["false_cert_pct"]) - float(lh_map[(sc, m_lh)]["false_cert_wilson95_lo"])) for sc, _ in lh_scenarios]
        hi = [max(0.0, float(lh_map[(sc, m_lh)]["false_cert_wilson95_hi"]) - float(lh_map[(sc, m_lh)]["false_cert_pct"])) for sc, _ in lh_scenarios]
        offset = (m_idx - 2.0) * w_a
        ax_lh.bar(
            x_a + offset,
            vals,
            width=w_a,
            color=col,
            edgecolor="#2C3E50",
            lw=0.65,
            hatch=hatch,
            yerr=[lo, hi],
            error_kw={"elinewidth": 0.9, "capsize": 2.0, "ecolor": "#111827"},
            label=m_lbl,
            zorder=3,
        )

    ax_lh.set_xticks(x_a)
    ax_lh.set_xticklabels([lbl for _, lbl in lh_scenarios], fontsize=8.8)
    ax_lh.set_xlim(-0.55, 3.55)
    ax_lh.set_ylim(0, 128)
    ax_lh.set_yticks([0, 25, 50, 75, 100])
    ax_lh.set_ylabel("False Cert. (% + 95% Wilson CI)", fontsize=9.3)
    style_axes(ax_lh, grid="major")
    ax_lh.xaxis.grid(False)
    ax_lh.text(
        1.5, 117.0,
        "Conflict Veto: 0.0% FC (all 4 regimes)",
        ha="center", va="center", fontsize=8.3, fontweight="bold", color=OI["blue"],
        bbox=dict(boxstyle="round,pad=0.24", facecolor="white", edgecolor=OI["blue"], lw=0.85), zorder=6,
    )
    ax_lh.set_title("(a) Real 7-Host Loghub (14,000 Events)", fontsize=9.9, fontweight="bold", pad=6)

    # --- Panel (b): Live 5-Collector Docker Testbed Fault Containment ---
    dk_regimes = [
        ("T2_split_support_live", "T2: Split\nSupport"),
        ("T3_flood_d0_compromised", "T3: D0\n20x Flood"),
        ("T4_flood_d0_equivocation", "T4: D0\nEquiv."),
        ("T6_docker_pause_3nodes", "T6: Pause\n3 Nodes"),
    ]
    x_b = np.arange(len(dk_regimes))
    w_b = 0.165
    for m_idx, (_m_lh, m_dk, _m_lbl, col, hatch) in enumerate(shared_styles):
        vals = [float(dk_map[(rg, m_dk)]["false_cert_pct"]) for rg, _ in dk_regimes]
        offset = (m_idx - 2.0) * w_b
        ax_dk.bar(
            x_b + offset,
            vals,
            width=w_b,
            color=col,
            edgecolor="#2C3E50",
            lw=0.65,
            hatch=hatch,
            zorder=3,
        )

    ax_dk.set_xticks(x_b)
    ax_dk.set_xticklabels([lbl for _, lbl in dk_regimes], fontsize=8.8)
    ax_dk.set_xlim(-0.55, 3.55)
    ax_dk.set_ylim(0, 128)
    ax_dk.set_yticks([0, 25, 50, 75, 100])
    ax_dk.set_ylabel("Live False Certification (%)", fontsize=9.3)
    style_axes(ax_dk, grid="major")
    ax_dk.xaxis.grid(False)
    ax_dk.text(
        1.5, 117.0,
        "T1/T5 Pause: 100% TC | T7/T8: 0% FC",
        ha="center", va="center", fontsize=8.3, fontweight="bold", color=OI["green"],
        bbox=dict(boxstyle="round,pad=0.24", facecolor="white", edgecolor=OI["green"], lw=0.85), zorder=6,
    )
    ax_dk.set_title("(b) Live 5-Collector Docker (30 Rounds)", fontsize=9.9, fontweight="bold", pad=6)

    # Single shared legend centered at top of figure above (a) and (b)
    handles, labels = ax_lh.get_legend_handles_labels()
    fig.legend(
        handles, labels, loc="upper center", bbox_to_anchor=(0.52, 0.992),
        ncol=5, fontsize=8.6, frameon=True, columnspacing=0.85, handlelength=1.25, borderpad=0.35,
    )

    # --- Panel (c): Real Docker End-to-End Latency Breakdown (Log-Scale Horizontal Bars) ---
    rtt_pause_ms = float(dk_map[("T5_docker_pause_1node", "ARQA_ConflictVeto")]["median_http_rtt_ms"])
    rtt_nom_ms = float(dk_map[("T1_nominal_healthy", "ARQA_ConflictVeto")]["median_http_rtt_ms"])
    hmac_flood_ms = float(dk_map[("T4_flood_d0_equivocation", "ARQA_ConflictVeto")]["median_hmac_admit_us"]) / 1000.0
    hmac_nom_ms = float(dk_map[("T1_nominal_healthy", "ARQA_ConflictVeto")]["median_hmac_admit_us"]) / 1000.0
    dec_veto_ms = float(dk_map[("T4_flood_d0_equivocation", "ARQA_ConflictVeto")]["median_decision_us"]) / 1000.0
    dec_arqa_ms = float(dk_map[("T1_nominal_healthy", "ARQA")]["median_decision_us"]) / 1000.0

    lat_items = [
        ("ARQA Intersection (T1 nominal)", dec_arqa_ms, OI["green"], f"{dec_arqa_ms*1000:.1f} $\\mu$s (0.07% of RTT)"),
        ("Conflict-Veto Appraisal (T4 flood)", dec_veto_ms, OI["blue"], f"{dec_veto_ms*1000:.1f} $\\mu$s (0.19% of RTT)"),
        ("Per-Domain HMAC (T1, 45 rec.)", hmac_nom_ms, OI["sky"], f"{hmac_nom_ms*1000:.1f} $\\mu$s ({hmac_nom_ms:.2f} ms)"),
        ("Per-Domain HMAC (T4, 102 rec.)", hmac_flood_ms, OI["purple"], f"{hmac_flood_ms*1000:.1f} $\\mu$s ({hmac_flood_ms:.2f} ms)"),
        ("5-Container HTTP RTT (T1)", rtt_nom_ms, OI["gold"], f"{rtt_nom_ms:.2f} ms median"),
        ("Live docker pause Timeout (T5)", rtt_pause_ms, OI["vermilion"], f"{rtt_pause_ms:.2f} ms (350 ms cap)"),
    ]
    y_c = np.arange(len(lat_items))
    vals_c = [it[1] for it in lat_items]
    cols_c = [it[2] for it in lat_items]
    ax_lat.barh(y_c, vals_c, height=0.62, color=cols_c, edgecolor="#2C3E50", lw=0.75, zorder=3)
    ax_lat.set_xscale("log")
    ax_lat.set_xlim(0.005, 95000.0)
    ax_lat.set_yticks(y_c)
    ax_lat.set_yticklabels([it[0] for it in lat_items], fontsize=9.0)
    ax_lat.set_xlabel("Median Measured Latency per Distributed Round (ms, log scale)", fontsize=9.4)
    for yi, (_, val, _, txt) in enumerate(lat_items):
        ax_lat.text(val * 1.22, yi, txt, va="center", ha="left", fontsize=8.6, fontweight="bold", color=OI["black"])
    style_axes(ax_lat, grid="major")
    ax_lat.yaxis.grid(False)
    docker_ver = str(dk_prov["docker_engine_version"])
    fig.text(
        0.52, 0.408,
        f"(c) Live Docker Engine {docker_ver} Latency Breakdown (ARQA Decision < 0.2% of Network RTT)",
        ha="center", va="center", fontsize=9.7, fontweight="bold", color=OI["black"],
    )

    return save_fig(fig, "fig7", tight=False)


def main() -> None:
    apply_ieee_style()
    outputs = [
        build_fig1(),
        build_fig2(),
        build_fig3(),
        build_fig4(),
        build_fig5(),
        build_fig6(),
        build_fig7(),
    ]
    manifest = {p.name: sha256_file(p) for p in outputs}
    (STUDIO_DIR / "figures_sha256.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("=== GENERATED ALL 7 FULL-WIDTH (7.16 in) VECTOR FIGURES ===")
    for name, digest in manifest.items():
        print(f"  {name}: {digest[:16]}...")


if __name__ == "__main__":
    main()
