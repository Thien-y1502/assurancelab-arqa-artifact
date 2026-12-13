#!/usr/bin/env python3
"""Generate Figure 1: ARQA Common-Domain Quorum Coherence Architecture (IEEE legible scale)."""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon

OUT = Path(__file__).resolve().parent
PAPER_DIR = OUT.parents[1]
OVERLEAF_PDF = PAPER_DIR / "overleaf_package" / "fig1.pdf"

for cand in (OUT.parent, PAPER_DIR.parent / "_SHARED_Q1_STUDIO_V2"):
    if (cand / "q1_figure_kit.py").is_file():
        sys.path.insert(0, str(cand))
        break
import q1_figure_kit as qk

qk.apply_style(preset="ieee_journal", base_font=10.0, title_font=10.5, tick_font=9.5, legend_font=9.5)
OI = qk.OI


def rbox(ax, x, y, w, h, fc="white", ec=OI["slate"], lw=1.05, r=0.08, ls="-", zorder=2, alpha=1.0):
    p = FancyBboxPatch(
        (x, y), w, h, boxstyle=f"round,pad=0.0,rounding_size={r}",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=zorder, alpha=alpha,
    )
    ax.add_patch(p)
    return p


def ortho_arrow(ax, pts, color=OI["slate"], lw=1.30, ls="-", arrow=True, zorder=6):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, ls=ls, solid_capstyle="round", solid_joinstyle="round", zorder=zorder)
    if arrow:
        arr = FancyArrowPatch(
            pts[-2], pts[-1], arrowstyle="-|>,head_length=5.0,head_width=2.9",
            color=color, lw=lw, linestyle=ls, shrinkA=0, shrinkB=0, mutation_scale=1.0, zorder=zorder + 0.2,
        )
        ax.add_patch(arr)
    else:
        ax.plot(xs[-2:], ys[-2:], color=color, lw=lw, ls=ls, solid_capstyle="round", zorder=zorder)


def draw_hmac_shield(ax, cx, cy, s=0.30, fc=OI["orange_bg"], ec=OI["orange"], zorder=5):
    pts = [
        (cx, cy + s * 0.94), (cx + s * 0.84, cy + s * 0.56), (cx + s * 0.78, cy - s * 0.14),
        (cx, cy - s * 0.90), (cx - s * 0.78, cy - s * 0.14), (cx - s * 0.84, cy + s * 0.56),
    ]
    ax.add_patch(Polygon(pts, closed=True, fc=fc, ec=ec, lw=1.15, zorder=zorder))
    ax.text(cx, cy + 0.02, "HMAC", ha="center", va="center", fontsize=7.8, fontweight="bold", color=ec, zorder=zorder + 0.2)


# IEEE full-width near-1:1 canvas: 7.45 x 4.70 in -> ~540 pt wide -> 0.94x at 507 pt (0.98\textwidth) -> PrMed ~ 8.6 pt
W, H = 7.45, 4.70
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
ax.set_xlim(0.0, W)
ax.set_ylim(0.0, H)
ax.axis("off")

# =====================================================================
# LAYER 1 (TOP): Key-Bound Admission, Group Binding & Deduplication
# =====================================================================
rbox(ax, 0.08, 2.66, 7.29, 1.96, fc=OI["blue_bg"], ec=OI["blue"], lw=1.15, ls="--", r=0.10, zorder=1, alpha=0.55)
ax.text(0.20, 4.46, "Layer 1: Per-Domain Key Binding, Freshness Screening, and Deduplication",
        ha="left", va="center", fontsize=10.1, fontweight="bold", color=OI["blue"], zorder=4)

# 1A: Collector Domain Nodes -> Submitted Reports E (x=0.20..2.34, w=2.14)
rbox(ax, 0.20, 2.78, 2.14, 1.52, fc="white", ec=OI["slate"], lw=1.05, r=0.08, zorder=3)
ax.text(1.27, 4.14, r"Submitted Reports $\mathcal{E}$", ha="center", va="center", fontsize=9.7, fontweight="bold", color=OI["slate"], zorder=5)
for di, (dx, dcol, dbg) in enumerate([
    (0.45, OI["blue"], OI["blue_bg"]), (0.86, OI["blue"], OI["blue_bg"]),
    (1.27, OI["green"], OI["green_bg"]), (1.68, OI["orange"], OI["orange_bg"]),
    (2.09, OI["purple"], OI["purple_bg"]),
]):
    ax.add_patch(Circle((dx, 3.68), 0.155, fc=dbg, ec=dcol, lw=1.0, zorder=5))
    ax.text(dx, 3.68, rf"$d_{di}$", ha="center", va="center", fontsize=8.8, fontweight="bold", color=dcol, zorder=6)
ax.text(1.27, 3.26, r"$e = (\mathrm{id}, d, a, b, \sigma, \phi, g)$", ha="center", va="center", fontsize=9.2, color=OI["black"], zorder=5)
ax.text(1.27, 2.96, "Balanced (45) or Fan-out (72)", ha="center", va="center", fontsize=9.0, color=OI["slate"], zorder=5)

# 1B: Key-Bound & Fresh Admission with HMAC Badge (x=2.58..4.86, w=2.28)
rbox(ax, 2.58, 2.78, 2.28, 1.52, fc="white", ec=OI["orange"], lw=1.05, r=0.08, zorder=3)
ax.text(3.72, 4.14, "Key-Bound & Fresh Admission", ha="center", va="center", fontsize=9.7, fontweight="bold", color=OI["orange"], zorder=5)
draw_hmac_shield(ax, 2.98, 3.55, s=0.31, fc=OI["orange_bg"], ec=OI["orange"], zorder=5)
ax.text(4.08, 3.72, r"$\mathrm{Verify}_{K_d}(e) = 1$", ha="center", va="center", fontsize=9.4, fontweight="bold", color=OI["black"], zorder=5)
ax.text(4.08, 3.40, r"$\mathrm{Fresh}(t, \mathrm{id}) = 1$", ha="center", va="center", fontsize=9.2, color=OI["slate"], zorder=5)
ax.text(3.72, 2.96, r"Optional $g$-collapse ($\mathcal{E}_{\mathrm{acc}}$)", ha="center", va="center", fontsize=9.2, color=OI["orange"], fontweight="bold", zorder=5)

# 1C: Assertion Support & Conflict Veto (x=5.10..7.25, w=2.15)
rbox(ax, 5.10, 2.78, 2.15, 1.52, fc="white", ec=OI["blue"], lw=1.05, r=0.08, zorder=3)
ax.text(6.175, 4.14, "Assertion Support & Veto", ha="center", va="center", fontsize=9.7, fontweight="bold", color=OI["blue"], zorder=5)
rbox(ax, 5.24, 3.52, 0.88, 0.36, fc=OI["green_bg"], ec=OI["green"], lw=0.85, r=0.04, zorder=5)
ax.text(5.68, 3.70, r"$D_a^+$ (pos)", ha="center", va="center", fontsize=9.0, fontweight="bold", color=OI["green"], zorder=6)
rbox(ax, 6.23, 3.52, 0.88, 0.36, fc=OI["orange_bg"], ec=OI["orange"], lw=0.85, r=0.04, zorder=5)
ax.text(6.67, 3.70, r"$D_a^-$ (neg)", ha="center", va="center", fontsize=9.0, fontweight="bold", color=OI["orange"], zorder=6)
ax.text(6.175, 3.24, r"Deduplicate $d$ per assertion $a$", ha="center", va="center", fontsize=9.0, color=OI["black"], zorder=5)
ax.text(6.175, 2.96, r"Veto $E_{\mathrm{veto}} = \bigcup_a (D_a^+ \cap D_a^-)$", ha="center", va="center", fontsize=8.9, color=OI["purple"], fontweight="bold", zorder=5)

# =====================================================================
# DOMAIN-IDENTITY SEPARATION BOUNDARY (MID)
# =====================================================================
mid_y = 2.34
ax.plot([0.08, 7.37], [mid_y, mid_y], color=OI["slate"], lw=1.05, ls="--", zorder=2)
rbox(ax, 0.56, mid_y - 0.20, 5.20, 0.40, fc="white", ec=OI["slate"], lw=0.85, r=0.06, zorder=4)
ax.text(3.16, mid_y, r"Domain-Identity Separation: $|D_a^+| \geq q$ does not imply $|\bigcap_a\, D_a^+| \geq q$",
        ha="center", va="center", fontsize=9.2, fontweight="bold", color=OI["slate"], zorder=5)

# =====================================================================
# LAYER 2 (BOTTOM): Common-Domain Venn Intersection & Three-State Rule
# =====================================================================
rbox(ax, 0.08, 0.08, 7.29, 1.96, fc=OI["green_bg"], ec=OI["green"], lw=1.15, ls="--", r=0.10, zorder=1, alpha=0.50)
ax.text(0.20, 0.23, "Layer 2: Cross-Assertion Common-Domain Quorum Construction and Appraisal",
        ha="left", va="center", fontsize=10.0, fontweight="bold", color=OI["green"], zorder=4)

# 2C (Right): Common / Tiered Quorum with Authentic 3-Circle Venn Diagram (x=4.96..7.25, w=2.29)
rbox(ax, 4.96, 0.42, 2.29, 1.50, fc="white", ec=OI["blue"], lw=1.1, r=0.08, zorder=3)
ax.text(6.105, 1.76, "Common-Domain Quorum", ha="center", va="center", fontsize=9.6, fontweight="bold", color=OI["blue"], zorder=5)
vx, vy, vr = 5.62, 1.07, 0.34
c1 = Circle((vx - 0.17, vy + 0.11), vr, fc=OI["blue_bg"], ec=OI["blue"], lw=1.0, alpha=0.55, zorder=4)
c2 = Circle((vx + 0.17, vy + 0.11), vr, fc=OI["green_bg"], ec=OI["green"], lw=1.0, alpha=0.55, zorder=4.1)
c3 = Circle((vx, vy - 0.15), vr, fc=OI["orange_bg"], ec=OI["orange"], lw=1.0, alpha=0.55, zorder=4.2)
ax.add_patch(c1); ax.add_patch(c2); ax.add_patch(c3)
ax.add_patch(Circle((vx, vy + 0.02), 0.135, fc=OI["green"], ec="white", lw=0.9, zorder=5.2))
ax.text(vx, vy + 0.02, r"$C^+$", ha="center", va="center", fontsize=8.4, fontweight="bold", color="white", zorder=5.5)
ax.text(vx - 0.35, vy + 0.32, r"$D_1^+$", fontsize=8.4, color=OI["blue"], fontweight="bold", zorder=5.5)
ax.text(vx + 0.22, vy + 0.32, r"$D_2^+$", fontsize=8.4, color=OI["green"], fontweight="bold", zorder=5.5)
ax.text(vx, vy - 0.42, r"$D_3^+$", fontsize=8.4, color=OI["orange"], ha="center", fontweight="bold", zorder=5.5)

ax.text(6.68, 1.34, r"$C^+ = \bigcap_a\, D_a^+$", ha="center", va="center", fontsize=9.2, fontweight="bold", color=OI["blue"], zorder=5)
ax.text(6.68, 1.00, r"$C^- = \bigcap_a\, D_a^-$", ha="center", va="center", fontsize=9.2, fontweight="bold", color=OI["orange"], zorder=5)
ax.text(6.66, 0.66, "or Tiered / Role", ha="center", va="center", fontsize=8.8, color=OI["slate"], zorder=5)

# 2B (Middle): Ordered Three-State Appraisal with 3-State Traffic-Light Indicator (x=2.48..4.72, w=2.24)
rbox(ax, 2.48, 0.42, 2.24, 1.50, fc="white", ec=OI["green"], lw=1.1, r=0.08, zorder=3)
ax.text(3.60, 1.76, "Ordered Three-State Rule", ha="center", va="center", fontsize=9.6, fontweight="bold", color=OI["green"], zorder=5)
verdicts = [
    (2.58, 1.30, 2.04, r"$|C^+| \geq q \Rightarrow$ Affirmative", OI["green_bg"], OI["green"]),
    (2.58, 0.92, 2.04, r"$|C^-| \geq q \Rightarrow$ Rejected", OI["orange_bg"], OI["orange"]),
    (2.58, 0.54, 2.04, r"Else $\Rightarrow$ Indeterminate ($q{=}3$)", OI["slate_bg"], OI["slate"]),
]
for bx, by, bw, lbl, bfc, bec in verdicts:
    rbox(ax, bx, by, bw, 0.30, fc=bfc, ec=bec, lw=0.85, r=0.04, zorder=5)
    ax.add_patch(Circle((bx + 0.13, by + 0.15), 0.055, fc=bec, ec="none", zorder=6))
    ax.text(bx + 1.10, by + 0.15, lbl, ha="center", va="center", fontsize=8.9, fontweight="bold", color=bec, zorder=6)

# 2A (Left): Assurance Boundary (x=0.20..2.24, w=2.04)
rbox(ax, 0.20, 0.42, 2.04, 1.50, fc="white", ec=OI["slate"], lw=1.05, r=0.08, zorder=3)
ax.text(1.22, 1.76, "Assurance Boundary", ha="center", va="center", fontsize=9.6, fontweight="bold", color=OI["slate"], zorder=5)
ax.text(1.22, 1.32, "Tests label-level coherence;", ha="center", va="center", fontsize=9.1, color=OI["black"], zorder=5)
ax.text(1.22, 1.00, "requires external key custody", ha="center", va="center", fontsize=9.1, color=OI["slate"], zorder=5)
ax.text(1.22, 0.68, "and verified group roots", ha="center", va="center", fontsize=9.1, color=OI["slate"], zorder=5)

# =====================================================================
# STRICT ORTHOGONAL ROUTING ARROWS
# =====================================================================
ortho_arrow(ax, [(2.34, 3.54), (2.58, 3.54)], color=OI["slate"], lw=1.25)
ortho_arrow(ax, [(4.86, 3.54), (5.10, 3.54)], color=OI["orange"], lw=1.25)
ortho_arrow(ax, [(6.175, 2.78), (6.175, 1.92)], color=OI["blue"], lw=1.30)
ortho_arrow(ax, [(4.96, 1.17), (4.72, 1.17)], color=OI["blue"], lw=1.25)
ortho_arrow(ax, [(2.48, 1.17), (2.24, 1.17)], color=OI["green"], lw=1.25)

qk.export_figure(
    fig, OUT, "fig1", overleaf_pdf=OVERLEAF_PDF, source_csvs=[],
    preset="ieee_journal", dpi=300,
    notes="V4 IEEE legible Graphic-Rich upgrade of ARQA Architecture (PrMed >= 8.4 pt).",
)
print("Generated V4 27_J41 fig1")
