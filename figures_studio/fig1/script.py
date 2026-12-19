#!/usr/bin/env python3
"""Generate Figure 1: ARQA Common-Domain Quorum Process Flow (7.16 x 3.65 in, 0 icons, imgs=0)."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np

OUT = Path(__file__).resolve().parent
PAPER_DIR = OUT.parents[1]
REPO_PDF = PAPER_DIR / "paper" / "fig1.pdf"

P14_LOGHUB_CSV = PAPER_DIR / "q1_upgrade" / "results" / "loghub_7host_summary.csv"
P14_DOCKER_CSV = PAPER_DIR / "q1_upgrade" / "results" / "docker_testbed_summary.csv"

C = {
    "ink": "#1A1F2B",
    "slate": "#475569",
    "grid": "#E2E8F0",
    "navy": "#1D4E89",
    "teal": "#1B7A68",
    "teal_lt": "#ECF7F4",
    "brick": "#B84336",
    "brick_lt": "#FCEFEC",
    "amber": "#B4690E",
    "gray_bg": "#F8FAFC",
}

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["STIXGeneral", "Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 9.5,
    "axes.titlesize": 9.4,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.6,
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.0,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "svg.fonttype": "none",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.8,
})


def box(ax, x, y, w, h, fc="white", ec=C["ink"], lw=0.85, ls="-", r=0.045, z=3):
    p = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.0,rounding_size={r}",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=z,
    )
    ax.add_patch(p)
    return p


def arrow(ax, p1, p2, color=C["ink"], lw=1.0, ls="-", z=5):
    a = FancyArrowPatch(
        p1, p2,
        arrowstyle="-|>,head_length=4.5,head_width=2.4",
        color=color, lw=lw, linestyle=ls, shrinkA=0, shrinkB=0, zorder=z,
    )
    ax.add_patch(a)


def require_file(path: Path) -> Path:
    if not path.is_file():
        raise FileNotFoundError(f"Required verified data file missing: {path}")
    return path


def main() -> None:
    with require_file(P14_LOGHUB_CSV).open(encoding="utf-8") as fh:
        lh_rows = {(r["scenario"], r["method"]): r for r in csv.DictReader(fh)}
    with require_file(P14_DOCKER_CSV).open(encoding="utf-8") as fh:
        dk_rows = {(r["regime"], r["method"]): r for r in csv.DictReader(fh)}

    lh_per_fc = float(lh_rows[("clean_7host", "PerAssertDomMaj")]["false_cert_pct"])
    lh_src_fc = float(lh_rows[("clean_7host", "SourceMaj")]["false_cert_pct"])
    lh_nai_fc = float(lh_rows[("clean_7host", "NaiveQ4")]["false_cert_pct"])
    dk_t4_per = float(dk_rows[("T4_flood_d0_equivocation", "PerAssertDomMaj")]["false_cert_pct"])
    dk_t4_src = float(dk_rows[("T4_flood_d0_equivocation", "SourceMaj")]["false_cert_pct"])
    dk_t4_nai = float(dk_rows[("T4_flood_d0_equivocation", "NaiveQ3")]["false_cert_pct"])

    arqa_lh_clean = float(lh_rows[("clean_7host", "ARQA_ConflictVeto")]["false_cert_pct"])
    arqa_lh_eq = float(lh_rows[("flood_1host_equiv", "ARQA_ConflictVeto")]["false_cert_pct"])
    arqa_dk_t2 = float(dk_rows[("T2_split_support_live", "ARQA_ConflictVeto")]["false_cert_pct"])
    arqa_dk_t4 = float(dk_rows[("T4_flood_d0_equivocation", "ARQA_ConflictVeto")]["false_cert_pct"])

    assert abs(lh_per_fc - 24.59) < 1e-6
    assert abs(lh_src_fc - 62.30) < 1e-6
    assert abs(lh_nai_fc - 93.44) < 1e-6
    assert dk_t4_per == 100.0 and dk_t4_src == 100.0 and dk_t4_nai == 100.0
    assert arqa_lh_clean == 0.0 and arqa_lh_eq == 0.0 and arqa_dk_t2 == 0.0 and arqa_dk_t4 == 0.0

    W, H = 7.16, 3.65
    fig = plt.figure(figsize=(W, H), facecolor="white")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    ax.plot([0.16, 6.92], [3.31, 3.31], color=C["slate"], lw=1.1, zorder=2)
    arrow(ax, (6.78, 3.31), (7.02, 3.31), color=C["slate"], lw=1.1)
    stages = [
        (0.68, r"$t_0$: Evidence Stream"),
        (1.90, r"$t_1$: Key-Bound Gate"),
        (3.38, r"$t_2$: Quorum / Intersection"),
        (5.76, r"$t_3$: Measured False Certification"),
    ]
    for sx, lbl in stages:
        ax.plot([sx, sx], [3.25, 3.37], color=C["ink"], lw=1.1, zorder=4)
        ax.text(sx, 3.50, lbl, ha="center", va="center", fontsize=8.1, fontweight="bold", color=C["ink"])

    ax.plot([3.38, 3.38], [0.54, 3.22], color=C["brick"], lw=0.95, ls="--", alpha=0.50, zorder=1)

    x1, w1 = 0.18, 1.02
    x2, w2 = 1.34, 1.13
    x3, w3 = 2.61, 1.52

    # Lane A
    box(ax, 0.10, 1.92, 6.96, 1.24, fc=C["gray_bg"], ec="#CBD5E1", lw=0.85, r=0.05, z=1)
    ax.text(0.20, 3.03,
            "(a) Baseline Per-Assertion / Source / Naive Quorums — Split Support & Fan-Out Cause False Certification",
            ha="left", va="center", fontsize=8.25, fontweight="bold", color=C["brick"])

    ya, ha = 2.02, 0.86
    box(ax, x1, ya, w1, ha, fc="white", ec=C["slate"], lw=0.85)
    ax.text(x1 + w1 / 2, ya + 0.63, "Multi-Domain", ha="center", va="center", fontsize=8.0, fontweight="bold", color=C["ink"])
    ax.text(x1 + w1 / 2, ya + 0.30, "Loghub 7 hosts\nDocker 5 HTTP", ha="center", va="center", fontsize=7.25, color=C["slate"], linespacing=1.3)

    box(ax, x2, ya, w2, ha, fc="white", ec=C["slate"], lw=0.85)
    ax.text(x2 + w2 / 2, ya + 0.63, "Unvetoed / Raw", ha="center", va="center", fontsize=8.0, fontweight="bold", color=C["ink"])
    ax.text(x2 + w2 / 2, ya + 0.30, r"Counts $s_a, N_a$ or" + "\n" + r"per-$a$ sets $D_a^+$", ha="center", va="center", fontsize=7.25, color=C["slate"], linespacing=1.3)

    box(ax, x3, ya, w3, ha, fc=C["brick_lt"], ec=C["brick"], lw=0.92)
    ax.text(x3 + w3 / 2, ya + 0.63, "Separate Thresholds", ha="center", va="center", fontsize=8.0, fontweight="bold", color=C["brick"])
    ax.text(x3 + w3 / 2, ya + 0.30, r"$\forall a,\,|D_a^+|\geq q$ or $s_a\geq q$" + "\n" + r"Passes even if $|C^+|=1 < q$",
            ha="center", va="center", fontsize=7.2, color=C["ink"], linespacing=1.3)

    arrow(ax, (x1 + w1, ya + ha / 2), (x2, ya + ha / 2), color=C["slate"])
    arrow(ax, (x2 + w2, ya + ha / 2), (x3, ya + ha / 2), color=C["brick"])
    arrow(ax, (x3 + w3, ya + ha / 2), (4.30, ya + ha / 2), color=C["brick"])

    ax_a = fig.add_axes([5.24 / W, 2.13 / H, 1.72 / W, 0.69 / H])
    ax_a.set_facecolor("white")
    ys4 = np.arange(4)
    vals_a = [lh_per_fc, lh_src_fc, lh_nai_fc, dk_t4_per]
    lbls_a = ["Loghub Per-Ass.", "Loghub Source", "Loghub Naive q", "Docker T4 Flood"]
    cols_a = [C["amber"], C["brick"], C["brick"], C["brick"]]
    ax_a.barh(ys4, vals_a, height=0.60, color=cols_a, edgecolor=C["ink"], lw=0.45)
    ax_a.set_xlim(0, 140)
    ax_a.set_yticks(ys4)
    ax_a.set_yticklabels(lbls_a, fontsize=6.9)
    ax_a.set_xticks([0, 50, 100])
    ax_a.set_xticklabels(["0%", "50%", "100%"], fontsize=6.8)
    ax_a.invert_yaxis()
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.grid(axis="x", linestyle=":", color=C["grid"], zorder=0)
    ax_a.set_axisbelow(True)
    ax_a.set_title("Baseline False Cert. (%)", fontsize=7.4, fontweight="bold", color=C["brick"], pad=2)
    for yi, v, col in zip(ys4, vals_a, cols_a):
        txt = f"{v:.1f}%" if v >= 99.9 else f"{v:.2f}%"
        ax_a.text(v + 3.0, yi, txt, va="center", ha="left", fontsize=6.8, fontweight="bold", color=col)

    # Lane B
    box(ax, 0.10, 0.56, 6.96, 1.24, fc=C["teal_lt"], ec=C["teal"], lw=0.92, r=0.05, z=1)
    ax.text(0.20, 1.67,
            "(b) Proposed ARQA (Common-Domain Intersection + Veto) — 0.00% False Certification Across Real Benchmarks",
            ha="left", va="center", fontsize=8.25, fontweight="bold", color=C["teal"])

    yb, hb = 0.66, 0.86
    box(ax, x1, yb, w1, hb, fc="white", ec=C["teal"], lw=0.85)
    ax.text(x1 + w1 / 2, yb + 0.65, "Scoped Stream", ha="center", va="center", fontsize=8.0, fontweight="bold", color=C["ink"])
    ax.text(x1 + w1 / 2, yb + 0.30, r"$e=(\mathrm{id},d,a,b,\sigma,\phi,g)$" + "\n14k Loghub, 10.8k HTTP",
            ha="center", va="center", fontsize=6.85, color=C["teal"], linespacing=1.3)

    box(ax, x2, yb, w2, hb, fc="white", ec=C["teal"], lw=0.85)
    ax.text(x2 + w2 / 2, yb + 0.65, "Key-Bound Gate", ha="center", va="center", fontsize=8.0, fontweight="bold", color=C["teal"])
    ax.text(x2 + w2 / 2, yb + 0.30, r"$\mathrm{Verify}_{K_d}(e)=1,\; \phi=1$" + "\n" + r"$\mathrm{id}\notin\mathcal{S}_{\mathrm{seen}}$; opt. $\tilde{d}=g$",
            ha="center", va="center", fontsize=7.1, color=C["ink"], linespacing=1.3)

    box(ax, x3, yb, w3, hb, fc="white", ec=C["teal"], lw=0.95)
    ax.text(x3 + w3 / 2, yb + 0.67, "Intersection & Veto", ha="center", va="center", fontsize=8.0, fontweight="bold", color=C["teal"])
    ax.text(x3 + w3 / 2, yb + 0.43, r"$E_{\mathrm{veto}} = \cup_{a}\,(D_a^+ \cap D_a^-)$",
            ha="center", va="center", fontsize=7.25, color=C["ink"])
    ax.text(x3 + w3 / 2, yb + 0.18, r"$|C^+| = |\cap_{a}\, D_a^{+\prime}| \geq q$",
            ha="center", va="center", fontsize=7.3, color=C["ink"])

    arrow(ax, (x1 + w1, yb + hb / 2), (x2, yb + hb / 2), color=C["teal"])
    arrow(ax, (x2 + w2, yb + hb / 2), (x3, yb + hb / 2), color=C["teal"])
    arrow(ax, (x3 + w3, yb + hb / 2), (4.30, yb + hb / 2), color=C["teal"])

    ax_b = fig.add_axes([5.24 / W, 0.77 / H, 1.72 / W, 0.69 / H])
    ax_b.set_facecolor("white")
    vals_b = [arqa_lh_clean, arqa_lh_eq, arqa_dk_t2, arqa_dk_t4]
    lbls_b = ["Loghub Clean", "Loghub 1-H Eq.", "Docker T2 Split", "Docker T4 Flood"]
    cnts_b = ["0.00% (0/61)", "0.00% (0/61)", "0.00% (0/30)", "0.00% (0/30)"]
    ax_b.barh(ys4, vals_b, height=0.60, color=C["teal"], edgecolor=C["ink"], lw=0.45)
    ax_b.set_xlim(0, 140)
    ax_b.set_yticks(ys4)
    ax_b.set_yticklabels(lbls_b, fontsize=6.9)
    ax_b.set_xticks([0, 50, 100])
    ax_b.set_xticklabels(["0%", "50%", "100%"], fontsize=6.8)
    ax_b.invert_yaxis()
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.grid(axis="x", linestyle=":", color=C["grid"], zorder=0)
    ax_b.set_axisbelow(True)
    ax_b.set_title("Conflict-Veto ARQA FC (%)", fontsize=7.4, fontweight="bold", color=C["teal"], pad=2)
    for yi, txt in zip(ys4, cnts_b):
        ax_b.text(5.0, yi, txt, va="center", ha="left", fontsize=6.9, fontweight="bold", color=C["teal"])

    box(ax, 0.10, 0.08, 6.96, 0.38, fc="white", ec="#CBD5E1", lw=0.8, r=0.04, z=2)
    ax.text(
        3.58, 0.27,
        r"Real-World Latency: Loghub median 9.1–15.2 $\mu$s/window  ·  Docker intersection 11.2–28.9 $\mu$s (<0.2% of 15.15 ms HTTP RTT)  ·  32,768/32,768 oracle parity",
        ha="center", va="center", fontsize=6.95, color=C["slate"],
    )

    for target in (OUT / "fig1.pdf", REPO_PDF):
        target.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(target, format="pdf", bbox_inches=None)
    fig.savefig(OUT / "fig1.svg", format="svg", bbox_inches=None)
    plt.close(fig)
    print("Regenerated 14_ARQA fig1.pdf (7.16 x 3.65 in)")


if __name__ == "__main__":
    main()
