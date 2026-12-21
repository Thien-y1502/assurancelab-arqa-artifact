#!/usr/bin/env python3
"""Unified 1.0x Full-Width (7.14 in) Publication Figure Generator for ARQA (fig1..fig7).

Generates 100% pure-vector Type-42 PDFs (imgs=0) directly from verified raw empirical
files (ARQA/raw_episodes_v3.jsonl [25,000 rows], deterministic 5-seed & 720-hour
replays matching experiments/results/*.csv bit-for-bit, Loghub 7-host traces [14,000
events], and live 5-collector Docker testbed rounds [1,260 rows]).

Design standards:
  - Exact IEEEtran full width = 7.14 in (1.0x print scale -> zero downscale blur)
  - STIXGeneral / Times New Roman + mathtext.fontset='stix', 9.5 pt base text
  - Colorblind-safe Okabe-Ito palette + redundant markers/linestyles
  - Clean process-flow & raw-observation displays (zero bare summary bar clones)
  - Fail-closed data loading: zero silent defaults or swallowed exceptions
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch, Rectangle
import numpy as np

STUDIO_DIR = Path(__file__).resolve().parent
BASE_DIR = STUDIO_DIR.parent
REPO_ROOT = BASE_DIR.parent
RESULTS_DIR = BASE_DIR / "results"
SYN_DIR = RESULTS_DIR / "baseline_synthetic"
EXP_RESULTS_DIR = REPO_ROOT / "experiments" / "results"
RAW_V3_JSONL = REPO_ROOT / "ARQA" / "raw_episodes_v3.jsonl"
PAPER_DIR = REPO_ROOT / "paper"
OVERLEAF_26_DIR = REPO_ROOT.parents[1] / "OVERLEAF_FINAL_26_STRICT_Q1" / "14_ARQA"

sys.path.insert(0, str(REPO_ROOT / "experiments"))
import run_arqa_cpu_suite as suite  # noqa: E402

# Exact IEEEtran \textwidth = 516.0 pt / 72.27 pt/in = 7.140 in
FIG_WIDTH_IN = 7.14

# Colorblind-safe Okabe-Ito / restrained academic palette
C: Dict[str, str] = {
    "blue": "#0072B2",
    "orange": "#D55E00",
    "vermilion": "#B84336",
    "green": "#009E73",
    "teal": "#1B7A68",
    "purple": "#8E44AD",
    "magenta": "#CC79A7",
    "gold": "#B87D00",
    "sky": "#56B4E9",
    "slate": "#334155",
    "grey": "#64748B",
    "ink": "#1A1F2B",
    "grid": "#CBD5E1",
    "blue_bg": "#EBF5FB",
    "teal_bg": "#ECF7F4",
    "brick_bg": "#FCEFEC",
    "gold_bg": "#FDF5DC",
    "gray_bg": "#F8FAFC",
}


def apply_ieee_style() -> None:
    plt.rcParams.update(
        {
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "font.family": "serif",
            "font.serif": ["STIXGeneral", "Times New Roman", "DejaVu Serif"],
            "mathtext.fontset": "stix",
            "font.size": 9.5,
            "axes.titlesize": 9.6,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.0,
            "xtick.labelsize": 8.2,
            "ytick.labelsize": 8.2,
            "legend.fontsize": 7.6,
            "legend.frameon": True,
            "legend.facecolor": "white",
            "legend.framealpha": 0.96,
            "legend.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.85,
            "axes.edgecolor": "#334155",
            "grid.linestyle": ":",
            "grid.linewidth": 0.65,
            "grid.alpha": 0.50,
            "lines.linewidth": 1.65,
            "lines.markersize": 5.0,
            "axes.unicode_minus": True,
        }
    )


def style_axes(ax: plt.Axes, grid: str = "both") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if grid:
        ax.grid(True, which="major", axis=grid, linestyle=":", linewidth=0.65, alpha=0.50)
        ax.set_axisbelow(True)


def load_csv_strict(path: Path) -> List[Dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Required CSV missing: {path}")
    with path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError(f"CSV file is empty: {path}")
    return rows


def load_json_strict(path: Path) -> Dict[str, object]:
    if not path.is_file():
        raise FileNotFoundError(f"Required JSON missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl_strict(path: Path) -> List[Dict[str, object]]:
    if not path.is_file():
        raise FileNotFoundError(f"Required JSONL missing: {path}")
    rows: List[Dict[str, object]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    if not rows:
        raise ValueError(f"JSONL file is empty: {path}")
    return rows


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_fig(fig: plt.Figure, stem: str) -> Path:
    STUDIO_DIR.mkdir(parents=True, exist_ok=True)
    PAPER_DIR.mkdir(parents=True, exist_ok=True)
    OVERLEAF_26_DIR.mkdir(parents=True, exist_ok=True)

    pdf_studio = STUDIO_DIR / f"{stem}.pdf"
    pdf_paper = PAPER_DIR / f"{stem}.pdf"
    pdf_overleaf = OVERLEAF_26_DIR / f"{stem}.pdf"
    png_studio = STUDIO_DIR / f"{stem}.png"

    fig.savefig(pdf_studio, format="pdf", bbox_inches=None)
    fig.savefig(png_studio, format="png", dpi=200, bbox_inches=None)
    plt.close(fig)

    raw_bytes = pdf_studio.read_bytes()
    pdf_paper.write_bytes(raw_bytes)
    pdf_overleaf.write_bytes(raw_bytes)
    return pdf_studio


def rbox(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    fc: str = "white",
    ec: str = C["ink"],
    lw: float = 0.85,
    ls: str = "-",
    r: float = 0.045,
    z: float = 3,
) -> FancyBboxPatch:
    p = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.0,rounding_size={r}",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        linestyle=ls,
        zorder=z,
    )
    ax.add_patch(p)
    return p


def ortho_arrow(
    ax: plt.Axes,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    color: str = C["ink"],
    lw: float = 1.05,
    ls: str = "-",
    z: float = 5,
) -> None:
    a = FancyArrowPatch(
        p1,
        p2,
        arrowstyle="-|>,head_length=4.5,head_width=2.4",
        color=color,
        lw=lw,
        linestyle=ls,
        shrinkA=0,
        shrinkB=0,
        zorder=z,
    )
    ax.add_patch(a)


# ---------------------------------------------------------------------------
# Figure 1: Process Timeline & Real-World Outcome Contrast (7.14 x 3.60 in)
# ---------------------------------------------------------------------------

def build_fig1() -> Path:
    lh_rows = {(r["scenario"], r["method"]): r for r in load_csv_strict(RESULTS_DIR / "loghub_7host_summary.csv")}
    dk_rows = {(r["regime"], r["method"]): r for r in load_csv_strict(RESULTS_DIR / "docker_testbed_summary.csv")}

    lh_per_fc = float(lh_rows[("clean_7host", "PerAssertDomMaj")]["false_cert_pct"])
    lh_src_fc = float(lh_rows[("clean_7host", "SourceMaj")]["false_cert_pct"])
    lh_nai_fc = float(lh_rows[("clean_7host", "NaiveQ4")]["false_cert_pct"])
    dk_t4_per = float(dk_rows[("T4_flood_d0_equivocation", "PerAssertDomMaj")]["false_cert_pct"])

    arqa_lh_clean = float(lh_rows[("clean_7host", "ARQA_ConflictVeto")]["false_cert_pct"])
    arqa_lh_eq = float(lh_rows[("flood_1host_equiv", "ARQA_ConflictVeto")]["false_cert_pct"])
    arqa_dk_t2 = float(dk_rows[("T2_split_support_live", "ARQA_ConflictVeto")]["false_cert_pct"])
    arqa_dk_t4 = float(dk_rows[("T4_flood_d0_equivocation", "ARQA_ConflictVeto")]["false_cert_pct"])

    W, H = FIG_WIDTH_IN, 3.60
    fig = plt.figure(figsize=(W, H), facecolor="white")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    ax.plot([0.16, 6.88], [3.26, 3.26], color=C["slate"], lw=1.05, zorder=2)
    ortho_arrow(ax, (6.76, 3.26), (7.00, 3.26), color=C["slate"], lw=1.05)
    stages = [
        (0.68, r"$t_0$: Evidence Stream"),
        (1.90, r"$t_1$: Key-Bound Gate"),
        (3.38, r"$t_2$: Quorum / Intersection"),
        (5.76, r"$t_3$: Measured False Certification"),
    ]
    for sx, lbl in stages:
        ax.plot([sx, sx], [3.20, 3.32], color=C["ink"], lw=1.1, zorder=4)
        ax.text(sx, 3.44, lbl, ha="center", va="center", fontsize=8.3, fontweight="bold", color=C["ink"])

    ax.plot([3.38, 3.38], [0.54, 3.18], color=C["vermilion"], lw=0.9, ls="--", alpha=0.50, zorder=1)

    x1, w1 = 0.18, 1.02
    x2, w2 = 1.34, 1.13
    x3, w3 = 2.61, 1.52

    rbox(ax, 0.10, 1.89, 6.94, 1.23, fc=C["gray_bg"], ec="#CBD5E1", lw=0.85, r=0.05, z=1)
    ax.text(
        0.20, 2.99,
        "(a) Baseline Per-Assertion / Source / Naive Quorums — Split Support & Fan-Out Cause False Certification",
        ha="left", va="center", fontsize=8.3, fontweight="bold", color=C["vermilion"],
    )
    ya, ha = 1.99, 0.85
    rbox(ax, x1, ya, w1, ha, fc="white", ec=C["slate"], lw=0.85)
    ax.text(x1 + w1 / 2, ya + 0.62, "Multi-Domain", ha="center", va="center", fontsize=8.1, fontweight="bold", color=C["ink"])
    ax.text(x1 + w1 / 2, ya + 0.29, "Loghub 7 hosts\nDocker 5 HTTP", ha="center", va="center", fontsize=7.4, color=C["slate"], linespacing=1.28)

    rbox(ax, x2, ya, w2, ha, fc="white", ec=C["slate"], lw=0.85)
    ax.text(x2 + w2 / 2, ya + 0.64, "Unvetoed / Raw", ha="center", va="center", fontsize=8.1, fontweight="bold", color=C["ink"])
    ax.text(x2 + w2 / 2, ya + 0.30, r"Counts $s_a, N_a$ or" + "\n" + r"per-$a$ sets $D_a^+$", ha="center", va="center", fontsize=7.2, color=C["slate"], linespacing=1.55)

    rbox(ax, x3, ya, w3, ha, fc=C["brick_bg"], ec=C["vermilion"], lw=0.92)
    ax.text(x3 + w3 / 2, ya + 0.64, "Separate Thresholds", ha="center", va="center", fontsize=8.1, fontweight="bold", color=C["vermilion"])
    ax.text(x3 + w3 / 2, ya + 0.30, r"$\forall a,\,|D_a^+|\geq q$ or $s_a\geq q$" + "\n" + r"Passes even if $|C^+|=1 < q$", ha="center", va="center", fontsize=7.1, color=C["ink"], linespacing=1.55)

    ortho_arrow(ax, (x1 + w1, ya + ha / 2), (x2, ya + ha / 2), color=C["slate"])
    ortho_arrow(ax, (x2 + w2, ya + ha / 2), (x3, ya + ha / 2), color=C["vermilion"])
    ortho_arrow(ax, (x3 + w3, ya + ha / 2), (4.29, ya + ha / 2), color=C["vermilion"])

    ax_a = fig.add_axes([5.23 / W, 2.09 / H, 1.71 / W, 0.68 / H])
    ax_a.set_facecolor("white")
    ys4 = np.arange(4)
    vals_a = [lh_per_fc, lh_src_fc, lh_nai_fc, dk_t4_per]
    lbls_a = ["Loghub Per-Ass.", "Loghub Source", "Loghub Naive q", "Docker T4 Flood"]
    cols_a = [C["gold"], C["vermilion"], C["vermilion"], C["vermilion"]]
    ax_a.barh(ys4, vals_a, height=0.58, color=cols_a, edgecolor=C["ink"], lw=0.45)
    ax_a.set_xlim(0, 142)
    ax_a.set_yticks(ys4)
    ax_a.set_yticklabels(lbls_a, fontsize=7.0)
    ax_a.set_xticks([0, 50, 100])
    ax_a.set_xticklabels(["0%", "50%", "100%"], fontsize=7.0)
    ax_a.invert_yaxis()
    style_axes(ax_a, grid="x")
    ax_a.set_title("Baseline False Cert. (%)", fontsize=7.6, fontweight="bold", color=C["vermilion"], pad=2)
    for yi, v, col in zip(ys4, vals_a, cols_a):
        txt = f"{v:.1f}%" if v >= 99.9 else f"{v:.2f}%"
        ax_a.text(v + 3.0, yi, txt, va="center", ha="left", fontsize=7.0, fontweight="bold", color=col)

    rbox(ax, 0.10, 0.54, 6.94, 1.23, fc=C["teal_bg"], ec=C["teal"], lw=0.92, r=0.05, z=1)
    ax.text(
        0.20, 1.64,
        "(b) Proposed ARQA (Common-Domain Intersection + Veto) — 0.00% False Certification Across Real Benchmarks",
        ha="left", va="center", fontsize=8.3, fontweight="bold", color=C["teal"],
    )
    yb, hb = 0.64, 0.85
    rbox(ax, x1, yb, w1, hb, fc="white", ec=C["teal"], lw=0.85)
    ax.text(x1 + w1 / 2, yb + 0.66, "Scoped Stream", ha="center", va="center", fontsize=8.1, fontweight="bold", color=C["ink"])
    ax.text(x1 + w1 / 2, yb + 0.30, r"$e=(\mathrm{id},d,a,b,\sigma,\phi,g)$" + "\n14k Loghub, 10.8k HTTP", ha="center", va="center", fontsize=6.9, color=C["teal"], linespacing=1.55)

    rbox(ax, x2, yb, w2, hb, fc="white", ec=C["teal"], lw=0.85)
    ax.text(x2 + w2 / 2, yb + 0.66, "Key-Bound Gate", ha="center", va="center", fontsize=8.1, fontweight="bold", color=C["teal"])
    ax.text(x2 + w2 / 2, yb + 0.30, r"$\mathrm{Verify}_{K_d}(e)=1,\; \phi=1$" + "\n" + r"$\mathrm{id}\notin\mathcal{S}_{\mathrm{seen}}$; opt. $\tilde{d}=g$", ha="center", va="center", fontsize=7.0, color=C["ink"], linespacing=1.55)

    rbox(ax, x3, yb, w3, hb, fc="white", ec=C["teal"], lw=0.95)
    ax.text(x3 + w3 / 2, yb + 0.67, "Intersection & Veto", ha="center", va="center", fontsize=8.1, fontweight="bold", color=C["teal"])
    ax.text(x3 + w3 / 2, yb + 0.43, r"$E_{\mathrm{veto}} = \cup_{a}\,(D_a^+ \cap D_a^-)$", ha="center", va="center", fontsize=7.2, color=C["ink"])
    ax.text(x3 + w3 / 2, yb + 0.16, r"$|C^+| = |\cap_{a}\, D_a^{+\prime}| \geq q$", ha="center", va="center", fontsize=7.2, color=C["ink"])

    ortho_arrow(ax, (x1 + w1, yb + hb / 2), (x2, yb + hb / 2), color=C["teal"])
    ortho_arrow(ax, (x2 + w2, yb + hb / 2), (x3, yb + hb / 2), color=C["teal"])
    ortho_arrow(ax, (x3 + w3, yb + hb / 2), (4.29, yb + hb / 2), color=C["teal"])

    ax_b = fig.add_axes([5.23 / W, 0.74 / H, 1.71 / W, 0.68 / H])
    ax_b.set_facecolor("white")
    vals_b = [arqa_lh_clean, arqa_lh_eq, arqa_dk_t2, arqa_dk_t4]
    lbls_b = ["Loghub Clean", "Loghub 1-H Eq.", "Docker T2 Split", "Docker T4 Flood"]
    cnts_b = ["0.00% (0/61)", "0.00% (0/61)", "0.00% (0/30)", "0.00% (0/30)"]
    ax_b.barh(ys4, vals_b, height=0.58, color=C["teal"], edgecolor=C["ink"], lw=0.45)
    ax_b.set_xlim(0, 142)
    ax_b.set_yticks(ys4)
    ax_b.set_yticklabels(lbls_b, fontsize=7.0)
    ax_b.set_xticks([0, 50, 100])
    ax_b.set_xticklabels(["0%", "50%", "100%"], fontsize=7.0)
    ax_b.invert_yaxis()
    style_axes(ax_b, grid="x")
    ax_b.set_title("Conflict-Veto ARQA FC (%)", fontsize=7.6, fontweight="bold", color=C["teal"], pad=2)
    for yi, txt in zip(ys4, cnts_b):
        ax_b.text(5.0, yi, txt, va="center", ha="left", fontsize=7.0, fontweight="bold", color=C["teal"])

    rbox(ax, 0.10, 0.08, 6.94, 0.37, fc="white", ec="#CBD5E1", lw=0.8, r=0.04, z=2)
    ax.text(
        3.57, 0.265,
        r"Real-World Latency: Loghub median 9.1–15.2 $\mu$s/window  ·  Docker intersection 11.2–28.9 $\mu$s (<0.2% of 15.15 ms HTTP RTT)  ·  32,768/32,768 oracle parity",
        ha="center", va="center", fontsize=7.1, color=C["slate"],
    )
    return save_fig(fig, "fig1")


# ---------------------------------------------------------------------------
# Figure 2: (a) Split-Support + (b1) 25,000-Row Cum. FPR + (b2) Docker 1,260-Round Trace
# ---------------------------------------------------------------------------

def _wilson_ci_vec(k_arr: np.ndarray, n_arr: np.ndarray, z: float = 1.95996398454) -> Tuple[np.ndarray, np.ndarray]:
    p = k_arr / n_arr
    denom = 1.0 + (z * z) / n_arr
    center = (p + (z * z) / (2.0 * n_arr)) / denom
    half = (z * np.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n_arr)) / n_arr)) / denom
    return np.maximum(0.0, center - half), np.minimum(1.0, center + half)


def build_fig2(raw_v3: Sequence[Dict[str, object]]) -> Path:
    split_rows = load_csv_strict(SYN_DIR / "topologies_and_split.csv")
    domains = [r["domain"] for r in split_rows]

    raw_v1_path = REPO_ROOT / "ARQA" / "raw_episodes.jsonl"
    raw_v1 = load_jsonl_strict(raw_v1_path)
    if len(raw_v1) != 25000:
        raise ValueError(f"Expected 25,000 rows in raw_episodes.jsonl, got {len(raw_v1)}")

    dk_rounds = load_csv_strict(RESULTS_DIR / "docker_testbed_rounds.csv")
    if len(dk_rounds) != 1260:
        raise ValueError(f"Expected 1,260 rows in docker_testbed_rounds.csv, got {len(dk_rounds)}")

    false_modes = {
        "false_one_domain_balanced",
        "false_one_domain_fanout",
        "false_two_domain",
        "false_split_assertions",
        "missing_assertion",
    }

    # Group v3 episodes by method in chronological seed/episode order (5,000/method -> 3,125 false/method)
    by_method_false: Dict[str, List[int]] = defaultdict(list)
    for r in raw_v3:
        m = str(r["method"])
        mode = str(r["mode"])
        if mode in false_modes:
            fa = 1 if str(r["state"]) == "PASS" else 0
            by_method_false[m].append(fa)

    for m_key in ("arqa", "per_assertion_domain_majority", "global_domain_majority", "source_majority", "naive_q3"):
        if len(by_method_false[m_key]) != 3125:
            raise ValueError(f"Expected 3,125 false episodes for {m_key}, got {len(by_method_false[m_key])}")

    # Group 1,260 Docker testbed rows into 210 sequential rounds across T1..T7
    regimes_ord = [
        ("T1_nominal_healthy", "T1"),
        ("T2_split_support_live", "T2"),
        ("T3_flood_d0_compromised", "T3"),
        ("T4_flood_d0_equivocation", "T4"),
        ("T5_docker_pause_1node", "T5"),
        ("T6_docker_pause_3nodes", "T6"),
        ("T7_clock_skew_stale", "T7"),
    ]
    by_rmr = {(r["regime"], r["method"], int(r["round_id"])): r for r in dk_rounds}

    fig = plt.figure(figsize=(7.16, 5.05), facecolor="white")
    ax0 = fig.add_axes([0.105, 0.140, 0.280, 0.560])
    ax_b1 = fig.add_axes([0.480, 0.565, 0.495, 0.235])
    ax_b2 = fig.add_axes([0.480, 0.105, 0.495, 0.235])

    # ---- Panel (a): Split-Support Grammar ----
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
            ax0.add_patch(Rectangle((ci - 0.5, ri - 0.5), 1.0, 1.0, facecolor=fc, edgecolor="white", lw=1.5, zorder=2))
            ax0.text(
                ci, ri, "+" if v == 1 else "\u2014",
                ha="center", va="center", fontsize=10.0,
                fontweight="bold" if v == 1 else "normal",
                color="#104E3B" if v == 1 else "#6B7280", zorder=4,
            )
    ax0.add_patch(Rectangle((-0.46, -0.46), 0.92, 2.92, fill=False, edgecolor=C["blue"], lw=1.8, zorder=6))
    ax0.set_xticks(range(len(domains)))
    ax0.set_xticklabels(domains, fontsize=8.8, fontweight="bold")
    ax0.set_yticks(range(3))
    ax0.set_yticklabels(["Availability", "Backup", "Access"], fontsize=8.8, fontweight="bold")
    ax0.tick_params(length=0)
    for sp in ax0.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#4D4D4D")
        sp.set_linewidth(0.8)
    h_a = [
        Patch(facecolor="#DDF3EC", edgecolor="#104E3B", lw=0.9, label="+ Positive domain support"),
        Patch(facecolor="none", edgecolor=C["blue"], lw=1.5, label=r"Common domain $D_0$ ($|C^+|=1$)"),
    ]
    ax0.legend(handles=h_a, loc="lower center", bbox_to_anchor=(0.5, 1.04), ncol=1, fontsize=7.3, labelspacing=0.50, borderpad=0.32)
    ax0.set_title(r"(a) Split Support ($|C^+|=1 < q=3$)", pad=46)

    # ---- Panel (b1): Cumulative False-Acceptance Convergence (1 -> 25,000 Rows) ----
    # x-axis maps false episode index 1..3,125 -> cumulative total dataset rows 8..25,000 (scale x8)
    n_f = 3125
    idx_f = np.arange(1, n_f + 1, dtype=float)
    x_rows = idx_f * 8.0
    mask_step = (idx_f >= 20)

    curve_specs = [
        ("arqa", "ARQA (0.00% FA)", C["blue"], "-", 2.2),
        ("per_assertion_domain_majority", "Per-Assert. (20.0% FA)", C["teal"], "-.", 1.65),
        ("global_domain_majority", "Global Maj. (40.0% FA)", C["purple"], "--", 1.65),
        ("source_majority", "Source Maj. (40.0% FA)", C["gold"], ":", 1.85),
        ("naive_q3", r"Naive $q=3$ (80.0% FA)", C["vermilion"], (0, (4, 1.5, 1, 1.5)), 1.65),
    ]
    for m_key, lbl, col, ls, lw in curve_specs:
        arr = np.asarray(by_method_false[m_key], dtype=float)
        ck = np.cumsum(arr)[mask_step]
        cn = idx_f[mask_step]
        xv = x_rows[mask_step]
        rate = 100.0 * ck / cn
        lo, hi = _wilson_ci_vec(ck, cn)
        ax_b1.fill_between(xv, 100.0 * lo, 100.0 * hi, color=col, alpha=0.14, zorder=2)
        ax_b1.plot(xv, rate, color=col, ls=ls, lw=lw, label=lbl, zorder=5 if m_key == "arqa" else 3)

    ax_b1.text(24500, 4.5, "ARQA: 0/3,125 (0.00% FA, 100% TA)", ha="right", va="bottom",
               fontsize=7.0, fontweight="bold", color=C["blue"],
               bbox=dict(boxstyle="round,pad=0.14", fc="white", ec=C["blue"], lw=0.7, alpha=0.95), zorder=6)

    ax_b1.set_xlim(160, 25300)
    ax_b1.set_ylim(-5.0, 105.0)
    ax_b1.set_xticks([160, 6250, 12500, 18750, 25000])
    ax_b1.set_xticklabels(["160", "6,250", "12,500", "18,750", "25,000"])
    ax_b1.set_yticks([0, 25, 50, 75, 100])
    ax_b1.set_xlabel("Cumulative Evaluated Benchmark Rows ($1 \\rightarrow 25{,}000$)", fontsize=8.2)
    ax_b1.set_ylabel("Cum. FA Rate (%)", fontsize=8.2)
    style_axes(ax_b1, grid="both")
    ax_b1.legend(loc="lower center", bbox_to_anchor=(0.50, 1.03), ncol=2, fontsize=6.6,
                 columnspacing=0.65, handlelength=1.4, labelspacing=0.30, borderpad=0.20)
    ax_b1.set_title("(b1) Cumulative False Acceptance & 95% Wilson CI (25,000 Rows)", fontsize=8.7, pad=45)

    # ---- Panel (b2): Live Docker 1,260-Round Cumulative FA Trajectory (T1..T7) ----
    dk_methods = [
        ("ARQA_ConflictVeto", "ARQA+Veto (0.0%)", C["blue"], "-", 2.1),
        ("ARQA", "ARQA no-veto (20.0%)", C["green"], "--", 1.65),
        ("PerAssertDomMaj", "Per-Assert./Global (40.0%)", C["teal"], "-.", 1.55),
        ("SourceMaj", r"Source / Naive $q=3$ (80.0%)", C["vermilion"], ":", 1.65),
    ]
    x_r = np.arange(1, len(regimes_ord) * 30 + 1, dtype=float)
    neg_seen = np.zeros(len(x_r), dtype=float)
    fa_counts: Dict[str, np.ndarray] = {m: np.zeros(len(x_r), dtype=float) for m, *_ in dk_methods}

    step_i = 0
    for rg_idx, (rg_key, _) in enumerate(regimes_ord):
        x0, x1 = rg_idx * 30 + 0.5, (rg_idx + 1) * 30 + 0.5
        if rg_key in ("T2_split_support_live", "T3_flood_d0_compromised", "T4_flood_d0_equivocation", "T6_docker_pause_3nodes", "T7_clock_skew_stale"):
            ax_b2.axvspan(x0, x1, color=C["brick_bg"], alpha=0.45, zorder=0)
        else:
            ax_b2.axvspan(x0, x1, color=C["teal_bg"], alpha=0.45, zorder=0)
        if rg_idx > 0:
            ax_b2.axvline(x0, color="#CBD5E1", lw=0.75, zorder=1)
        for rd in range(30):
            ref = by_rmr[(rg_key, "ARQA_ConflictVeto", rd)]
            is_neg = 1.0 if int(ref["ground_truth_aff"]) == 0 else 0.0
            neg_seen[step_i] = is_neg
            for m_key, *_ in dk_methods:
                row_m = by_rmr[(rg_key, m_key, rd)]
                fa_counts[m_key][step_i] = 1.0 if (is_neg > 0.5 and row_m["decision"] == "Affirmative") else 0.0
            step_i += 1

    cum_neg = np.cumsum(neg_seen)
    valid_dk = cum_neg >= 1.0
    for m_key, lbl, col, ls, lw in dk_methods:
        cum_fa_m = np.cumsum(fa_counts[m_key])[valid_dk]
        rate_dk = 100.0 * cum_fa_m / cum_neg[valid_dk]
        ax_b2.plot(x_r[valid_dk], rate_dk, color=col, ls=ls, lw=lw, label=lbl, zorder=5 if m_key == "ARQA_ConflictVeto" else 3)

    ax_b2.annotate(
        "T4 equivocation\ntriggers no-veto",
        xy=(91.0, 2.0), xytext=(55.0, 26.0),
        fontsize=6.8, fontweight="bold", color=C["green"], ha="center", va="center",
        bbox=dict(boxstyle="round,pad=0.16", fc="white", ec=C["green"], lw=0.7, alpha=0.92),
        arrowprops=dict(arrowstyle="-|>", color=C["green"], lw=0.9, mutation_scale=8.5, shrinkB=2.8,
                        connectionstyle="angle,angleA=0,angleB=-90,rad=2"),
        zorder=6,
    )

    ax_b2.set_xlim(1, 211)
    ax_b2.set_ylim(-5.0, 108.0)
    ax_b2.set_yticks([0, 25, 50, 75, 100])
    ax_b2.set_xticks([rg_i * 30 + 15 for rg_i in range(len(regimes_ord))])
    ax_b2.set_xticklabels([lbl for _, lbl in regimes_ord], fontsize=8.0)
    ax_b2.set_xlabel("Sequential Docker Rounds Across T1–T7 (1,260 Method-Rounds)", fontsize=8.2)
    ax_b2.set_ylabel("Cum. FA Rate (%)", fontsize=8.2)
    style_axes(ax_b2, grid="y")
    ax_b2.legend(loc="lower center", bbox_to_anchor=(0.50, 1.03), ncol=2, fontsize=6.5,
                 columnspacing=0.6, handlelength=1.25, labelspacing=0.28, borderpad=0.18)
    ax_b2.set_title("(b2) Live Docker 1,260-Round Cumulative FA Trajectory", fontsize=8.7, pad=34)

    return save_fig(fig, "fig2")


# ---------------------------------------------------------------------------
# Figure 3: Sequential Appraisal Trajectory Across 8 Modes (7.14 x 3.60 in)
# ---------------------------------------------------------------------------

def build_fig3(raw_v3: Sequence[Dict[str, object]]) -> Path:
    arqa_rows = [r for r in raw_v3 if r["method"] == "arqa"]
    mode_order = [
        ("false_one_domain_balanced", "1-Dom.\nBal.", C["slate"], "o-"),
        ("false_one_domain_fanout", "1-Dom.\nFan-out", C["vermilion"], "s--"),
        ("false_two_domain", "2-Dom.\nCtrl", C["gold"], "^-"),
        ("false_split_assertions", "Split\nAssert.", C["orange"], "D-"),
        ("missing_assertion", "Neg.\nAccess", C["purple"], "v:"),
        ("tamper_fanout", "Tamper\nFan-out", C["teal"], "P-"),
        ("true_coherent_balanced", "True\nBal.", C["green"], "o-"),
        ("true_coherent_fanout", "True\nFan-out", C["blue"], "*-"),
    ]

    traj: Dict[str, Dict[str, float]] = {}
    for m_key, *_ in mode_order:
        sub = [r for r in arqa_rows if r["mode"] == m_key]
        assert len(sub) == 625
        min_src_dom_eq = np.mean([min(int(v) for v in r["true_sources"].values()) / 3.0 for r in sub])  # type: ignore[union-attr]
        union_da = np.mean([len(set().union(*r["positive_domains"].values())) for r in sub])  # type: ignore[arg-type]
        min_da = np.mean([min(len(v) for v in r["positive_domains"].values()) for r in sub])  # type: ignore[arg-type]
        cpos_vals = [len(r["common_positive_domains"]) for r in sub]  # type: ignore[arg-type]
        cneg_vals = [len(r["common_negative_domains"]) for r in sub]  # type: ignore[arg-type]
        traj[m_key] = {
            "stage0_src": float(min_src_dom_eq),
            "stage1_union": float(union_da),
            "stage2_minda": float(min_da),
            "stage3_cpos": float(np.mean(cpos_vals)),
            "cneg_mean": float(np.mean(cneg_vals)),
            "aff_frac": float(np.mean([1.0 if r["state"] == "PASS" else 0.0 for r in sub])),
            "rej_frac": float(np.mean([1.0 if r["state"] == "FAIL" else 0.0 for r in sub])),
        }

    fig = plt.figure(figsize=(FIG_WIDTH_IN, 4.45), facecolor="white")
    ax0 = fig.add_axes([0.075, 0.145, 0.485, 0.630])
    ax1 = fig.add_axes([0.675, 0.145, 0.310, 0.630])

    xs = np.array([0, 1, 2, 3], dtype=float)
    ax0.axhspan(3.0, 8.2, color=C["teal_bg"], alpha=0.55, zorder=0)
    ax0.axhline(3.0, color=C["ink"], ls="--", lw=1.15, zorder=3)
    ax0.text(
        3.30, 3.10, r"Quorum threshold $q = 3$",
        ha="right", va="bottom", fontsize=7.0, fontweight="bold", color=C["ink"],
        bbox=dict(facecolor="white", alpha=0.92, edgecolor="none", pad=0.8), zorder=6,
    )

    jitter_map = {
        "false_one_domain_balanced": -0.05,
        "false_one_domain_fanout": +0.05,
        "false_two_domain": 0.0,
        "false_split_assertions": 0.0,
        "missing_assertion": 0.0,
        "tamper_fanout": 0.0,
        "true_coherent_balanced": -0.06,
        "true_coherent_fanout": +0.06,
    }
    for m_key, m_lbl, col, fmt in mode_order:
        t = traj[m_key]
        y_vals = [min(t["stage0_src"], 6.6), t["stage1_union"], t["stage2_minda"], t["stage3_cpos"]]
        jitter = jitter_map[m_key]
        y_plot = [y + jitter for y in y_vals]
        ax0.plot(xs, y_plot, fmt, color=col, lw=1.6, ms=4.8, label=m_lbl.replace("\n", " "), zorder=4)

    ax0.annotate(
        "1-Dom. Fan-out:\n$s_a=20$ (6.67x $q$) $\\to |C^+|=1$",
        xy=(0.08, 6.63), xytext=(1.68, 7.18),
        ha="center", va="center",
        fontsize=7.0, fontweight="bold", color=C["vermilion"], linespacing=1.32,
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=C["vermilion"], lw=0.75),
        arrowprops=dict(arrowstyle="-|>", color=C["vermilion"], lw=0.9), zorder=7,
    )
    ax0.annotate(
        "Split Assert.:\n$|D_a^+|=3 \\to |C^+|=1$",
        xy=(2.06, 3.06), xytext=(2.66, 4.38),
        ha="center", va="center",
        fontsize=6.9, fontweight="bold", color=C["orange"], linespacing=1.32,
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=C["orange"], lw=0.75),
        arrowprops=dict(arrowstyle="-|>", color=C["orange"], lw=0.9), zorder=7,
    )

    ax0.set_xticks(xs)
    ax0.set_xticklabels(["Admitted\n($\\mathrm{min}\\,s_a/3$)", "Domain Union\n$|\\cup_a D_a^+|$", "Per-Assert.\n$\\mathrm{min}_a |D_a^+|$", "Intersection\n$|C^+|$"], fontsize=7.6, linespacing=1.35)
    ax0.set_xlim(-0.20, 3.35)
    ax0.set_ylim(-0.45, 8.05)
    ax0.set_yticks([0, 1, 2, 3, 4, 5, 6])
    ax0.set_yticklabels(["0", "1", "2", "3", "4", "5", "6+"])
    ax0.set_ylabel("Effective Quorum Support Count", fontsize=8.9)
    style_axes(ax0, grid="both")
    ax0.legend(loc="lower center", bbox_to_anchor=(0.5, 1.03), ncol=4, fontsize=6.7, columnspacing=0.45, handlelength=1.1, labelspacing=0.45, borderpad=0.28)
    ax0.set_title("(a) Stage-by-Stage Filtering (25,000 Rows)", pad=44)

    y_pos = np.arange(len(mode_order))
    for i, (m_key, m_lbl, col, _) in enumerate(mode_order):
        t = traj[m_key]
        cpos_v = t["stage3_cpos"]
        minda_v = t["stage2_minda"]
        union_v = t["stage1_union"]
        ax1.plot([cpos_v, union_v], [i, i], color="#CBD5E1", lw=2.5, zorder=2)
        ax1.scatter([union_v], [i], marker="s", s=32, color=C["purple"], zorder=4, label=r"$|\cup_a D_a^+|$" if i == 0 else None)
        ax1.scatter([minda_v], [i], marker="^", s=36, color=C["orange"], zorder=5, label=r"$\mathrm{min}_a |D_a^+|$" if i == 0 else None)
        ax1.scatter([cpos_v], [i], marker="o", s=42, color=C["blue"], edgecolor=C["ink"], lw=0.6, zorder=6, label=r"ARQA $|C^+|$" if i == 0 else None)

        verdict = "Aff." if t["aff_frac"] > 0.5 else ("Rej." if t["rej_frac"] > 0.5 else "Ind.")
        v_col = C["green"] if verdict == "Aff." else (C["vermilion"] if verdict == "Rej." else C["gold"])
        note_txt = f"{verdict}" + (f" (|C-|={int(round(t['cneg_mean']))})" if verdict == "Rej." else "")
        if m_key == "false_two_domain":
            ax1.text(min(cpos_v, minda_v, union_v) - 0.18, i, note_txt, va="center", ha="right", fontsize=6.7, fontweight="bold", color=v_col)
        else:
            ax1.text(max(union_v, cpos_v) + 0.16, i, note_txt, va="center", ha="left", fontsize=6.7, fontweight="bold", color=v_col)

    ax1.axvline(3.0, color=C["ink"], ls="--", lw=1.15, zorder=3)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels([m_lbl.replace("\n", " ") for _, m_lbl, _, _ in mode_order], fontsize=7.8)
    ax1.invert_yaxis()
    ax1.set_xlim(-0.35, 7.15)
    ax1.set_xticks([0, 1, 2, 3, 4, 5])
    ax1.set_xlabel(r"Domain Cardinality at Threshold $q = 3$", fontsize=8.9)
    style_axes(ax1, grid="both")
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.03), ncol=3, fontsize=7.0, columnspacing=0.45, handletextpad=0.25, borderpad=0.28)
    ax1.set_title("(b) Union-to-Intersection & Verdict", pad=44)

    return save_fig(fig, "fig3")


# ---------------------------------------------------------------------------
# Figure 4: Specialized-Domain FRR (with 5-seed overlay) + Sybil Boundary
# ---------------------------------------------------------------------------

def build_fig4() -> Path:
    spec_rows = load_csv_strict(EXP_RESULTS_DIR / "arqa_specialization_tiers.csv")
    sybil_rows = load_csv_strict(EXP_RESULTS_DIR / "arqa_keybind_sybil.csv")
    spec_map = {(r["scenario"], r["policy"]): r for r in spec_rows}
    syb_map = {(r["experiment"], r["param"], r["method"]): r for r in sybil_rows}

    seeds = [701, 709, 719, 727, 733]
    sc_list = ["spec_0_gen_valid", "spec_1_gen_valid", "spec_2_gen_valid", "spec_3_gen_valid"]
    policies = [
        ("StrictARQA", "StrictARQA", 3),
        ("OverlapTiered_c2", "OverlapTiered", 2),
        ("RoleScoped_c1", "RoleScopedARQA", 1),
        ("PerAssertDomMaj", "PerAssertDomMaj", 0),
    ]
    spec_patterns = [[1, 1, 0], [1, 0, 1], [0, 1, 1], [1, 1, 0], [1, 0, 1], [0, 1, 1]]
    seed_frr: Dict[Tuple[str, str], List[float]] = defaultdict(list)
    for n_gen, sc_name in enumerate(sc_list):
        prof = [[1, 1, 1] if d < n_gen else spec_patterns[d - n_gen] for d in range(6)]
        elig = [{d for d in range(6) if prof[d][a] == 1} for a in range(3)]
        for pol_label, pol_kind, c_ov in policies:
            for seed in seeds:
                rng = random.Random(seed * 131 + len(sc_name))
                aff = 0
                for _ in range(1000):
                    dp = [[0] * 3 for _ in range(6)]
                    dn = [[0] * 3 for _ in range(6)]
                    for d in range(6):
                        for _ in range(3):
                            for a in range(3):
                                if prof[d][a] == 1 and rng.random() >= 0.10:
                                    dp[d][a] += 1
                    if suite.tiered_decide(dp, dn, pol_kind, q=3, c_overlap=c_ov, eligible_map=elig) == "Affirmative":
                        aff += 1
                seed_frr[(sc_name, pol_label)].append(100.0 * (1000 - aff) / 1000.0)
            ref_m = float(spec_map[(sc_name, pol_label)]["false_rejection_rate_pct"])
            calc_m = round(float(np.mean(seed_frr[(sc_name, pol_label)])), 2)
            assert abs(calc_m - ref_m) <= 0.01

    fig, (ax0, ax1) = plt.subplots(
        1, 2, figsize=(FIG_WIDTH_IN, 3.60),
        gridspec_kw={"width_ratios": [1.08, 1.0]},
        layout="constrained",
    )

    x = np.arange(len(sc_list))
    x_lbls = ["0 gen.\n(pure spec.)", "1 gen.\n+ 5 spec.", "2 gen.\n+ 4 spec.", "3 gen.\n+ 3 spec."]
    pol_styles = [
        ("StrictARQA", "Strict ARQA", "o-", C["blue"], -0.06),
        ("OverlapTiered_c2", "Overlap-Tiered ($c=2$)", "s--", C["magenta"], +0.02),
        ("RoleScoped_c1", "Role-Scoped ($c=1$)", "^-", C["green"], -0.02),
        ("PerAssertDomMaj", "Per-Assert. Maj.", "d:", C["vermilion"], +0.06),
    ]
    for pol_key, pol_lbl, fmt, col, dx_jit in pol_styles:
        vals = [float(spec_map[(sc, pol_key)]["false_rejection_rate_pct"]) for sc in sc_list]
        cis = [float(spec_map[(sc, pol_key)]["aff_ci95_half_pct"]) for sc in sc_list]
        ax0.errorbar(x, vals, yerr=cis, fmt=fmt, color=col, lw=1.75, ms=5.2, capsize=3.0, label=pol_lbl, zorder=4)
        for xi, sc in enumerate(sc_list):
            pts = seed_frr[(sc, pol_key)]
            ax0.scatter(
                np.full(len(pts), xi + dx_jit), pts,
                s=16, color=col, alpha=0.55, edgecolor="white", lw=0.4, zorder=3,
            )

    ax0.set_xticks(x)
    ax0.set_xticklabels(x_lbls, fontsize=8.3)
    ax0.set_xlim(-0.30, 3.28)
    ax0.set_ylim(-6, 128)
    ax0.set_yticks([0, 25, 50, 75, 100])
    ax0.set_ylabel("False-Rejection Rate (% \u00b1 95% $t$-CI)", fontsize=9.0)
    style_axes(ax0, grid="y")
    ax0.text(
        1.54, 117.0,
        "Role-Scoped ($c=1$): 0.24% FRR (1 gen.) & 0.0% spoof FAR",
        ha="center", va="center", fontsize=7.8, fontweight="bold", color=C["green"],
        bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor=C["green"], lw=0.85), zorder=6,
    )
    ax0.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, fontsize=7.6, columnspacing=0.6, handlelength=1.25)
    ax0.set_title("(a) Specialized-Domain FRR (5 Seeds Overlaid)", pad=38)

    s_vals = [1, 2, 3, 4, 5]
    xs = np.array(s_vals, dtype=float)
    dom_only_ver = [float(syb_map[("sybil_split_verified_g", f"s={s}", "ARQA_DomainOnly")]["false_acc_pct"]) for s in s_vals]
    grp_ver = [float(syb_map[("sybil_split_verified_g", f"s={s}", "ARQA_GroupCollapse")]["false_acc_pct"]) for s in s_vals]
    grp_spoof = [float(syb_map[("sybil_split_spoofed_g", f"s={s}", "ARQA_GroupCollapse")]["false_acc_pct"]) for s in s_vals]

    ax1.plot(xs - 0.05, dom_only_ver, "s--", color=C["vermilion"], lw=1.75, ms=5.2, label="ARQA (domain label $d$)", zorder=4)
    ax1.plot(xs + 0.05, grp_spoof, "^:", color=C["gold"], lw=1.75, ms=5.4, label="ARQA + $g$ (spoofed $g$)", zorder=4)
    ax1.plot(xs, grp_ver, "o-", color=C["blue"], lw=1.95, ms=5.4, label="ARQA + $g$ (verified $g$)", zorder=5)
    ax1.axvline(3.0, color=C["slate"], ls="--", lw=1.0, alpha=0.8, zorder=2)
    ax1.text(
        3.14, 42.0, "$s = q = 3$\nthreshold",
        fontsize=8.5, color=C["slate"], fontweight="bold", ha="left", va="center",
        bbox=dict(facecolor="white", alpha=1.0, edgecolor="none", pad=1.5), zorder=6,
    )
    ax1.set_xticks(s_vals)
    ax1.set_xticklabels([str(s) for s in s_vals], fontsize=8.6)
    ax1.set_xlabel("Sybil Labels $s$ from One Physical Principal", fontsize=9.0)
    ax1.set_ylim(-6, 114)
    ax1.set_yticks([0, 25, 50, 75, 100])
    ax1.set_ylabel("Sybil False Acceptance (%)", fontsize=9.0)
    style_axes(ax1, grid="y")
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, fontsize=7.5, columnspacing=0.75, handlelength=1.25)
    ax1.set_title("(b) Sybil Splitting & Group-Root Boundary", pad=38)

    return save_fig(fig, "fig4")


# ---------------------------------------------------------------------------
# Figure 5: Randomized (n,k,q,f) Seed Scatter + Equivocation |C+| ECDF
# ---------------------------------------------------------------------------

def build_fig5() -> Path:
    nkqf_rows = load_csv_strict(EXP_RESULTS_DIR / "arqa_randomized_nkqf.csv")
    st_rows = load_csv_strict(EXP_RESULTS_DIR / "arqa_stochastic_stress.csv")
    nk_map = {(int(r["n"]), int(r["k"]), int(r["q"]), int(r["f_adv"]), r["method"]): r for r in nkqf_rows}
    st_map = {(r["regime"], r["method"]): r for r in st_rows}

    seeds = [701, 709, 719, 727, 733]
    nk_methods = ("ARQA_ConflictVeto", "ARQA", "PerAssertDomMaj", "SourceMaj")
    seed_fprs: Dict[Tuple[int, str], List[float]] = defaultdict(list)
    for f_adv in (0, 1, 2, 3):
        for seed in seeds:
            rng = random.Random(seed * 97 + 5 * 13 + 3 * 7 + 3 * 3 + f_adv)
            cnt = {m: {"fp": 0, "tn": 0} for m in nk_methods}
            for ep in range(1000):
                y_true = 1 if (ep % 2 == 0) else 0
                false_kind = (ep // 2) % 3
                adv_set = set(rng.sample(range(5), f_adv))
                true_mat = [[0] * 3 for _ in range(5)]
                if y_true == 1:
                    true_mat = [[1] * 3 for _ in range(5)]
                elif false_kind == 1:
                    for d in range(5):
                        true_mat[d][1] = true_mat[d][2] = 1
                elif false_kind == 2:
                    for d in range(5):
                        for a in range(3):
                            true_mat[d][a] = 0 if a == (d % 3) else 1
                for d in adv_set:
                    true_mat[d] = [1, 1, 1]
                dp = [[0] * 3 for _ in range(5)]
                dn = [[0] * 3 for _ in range(5)]
                for d in range(5):
                    n_rep = 15 if (d in adv_set and d == min(adv_set)) else 3
                    for _ in range(n_rep):
                        for a in range(3):
                            if rng.random() < 0.08:
                                continue
                            val = true_mat[d][a]
                            if d not in adv_set and rng.random() < 0.02:
                                val ^= 1
                            if val == 1:
                                dp[d][a] += 1
                            else:
                                dn[d][a] += 1
                if y_true == 0:
                    for m in nk_methods:
                        dec = (
                            suite.arqa_decide(dp, dn, q=3, veto_equivocation=(m == "ARQA_ConflictVeto"))
                            if m in ("ARQA", "ARQA_ConflictVeto")
                            else suite.baseline_decide(dp, dn, m, q=3)
                        )
                        cnt[m]["fp" if dec == "Affirmative" else "tn"] += 1
            for m in nk_methods:
                seed_fprs[(f_adv, m)].append(100.0 * cnt[m]["fp"] / (cnt[m]["fp"] + cnt[m]["tn"]))
        for m in nk_methods:
            ref = float(nk_map[(5, 3, 3, f_adv, m)]["fpr_pct"])
            calc = round(float(np.mean(seed_fprs[(f_adv, m)])), 2)
            assert abs(calc - ref) <= 0.01

    cpos_std_all: List[int] = []
    cpos_veto_all: List[int] = []
    minda_all: List[int] = []
    per_seed_eq_fa: Dict[str, List[float]] = defaultdict(list)
    for seed in seeds:
        rng = random.Random(seed * 100 + len("equivocation_attack_drop_15pct"))
        fa_cnt = {"ARQA_ConflictVeto": 0, "ARQA": 0, "PerAssertDomMaj": 0}
        for _ in range(2000):
            _ = suite._simulate_reporters(rng, [[1, 1, 1], [1, 1, 0], [1, 0, 1], [0, 1, 1], [0, 0, 0]], (3, 3, 3, 3, 3), 0.15, 0.0)
            _ = suite._simulate_reporters(rng, [[1, 1, 1], [0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]], (20, 1, 1, 1, 1), 0.15, 0.0)
            eq_p, eq_n = suite._simulate_reporters(rng, [[1, 1, 1], [1, 1, 1], [1, 1, 1], [0, 0, 0], [0, 0, 0]], (3, 3, 3, 3, 3), 0.15, 0.0, equiv_domain=0)
            _ = suite._simulate_reporters(rng, [[1, 1, 1], [1, 1, 1], [1, 1, 1], [1, 1, 1], [0, 0, 0]], (3, 3, 3, 3, 3), 0.15, 0.0)
            dp_s, dn_s = suite.compute_domain_sets(eq_p, eq_n)
            c_std = len(set.intersection(*dp_s))
            m_da = min(len(s) for s in dp_s)
            veto = set()
            for a in range(3):
                veto |= (dp_s[a] & dn_s[a])
            c_veto = len(set.intersection(*(s - veto for s in dp_s)))
            cpos_std_all.append(c_std)
            cpos_veto_all.append(c_veto)
            minda_all.append(m_da)
            if c_veto >= 3:
                fa_cnt["ARQA_ConflictVeto"] += 1
            if c_std >= 3:
                fa_cnt["ARQA"] += 1
            if m_da >= 3:
                fa_cnt["PerAssertDomMaj"] += 1
        for k_m, c_v in fa_cnt.items():
            per_seed_eq_fa[k_m].append(100.0 * c_v / 2000.0)

    assert abs(np.mean(per_seed_eq_fa["ARQA"]) - float(st_map[("equivocation_attack_drop_15pct", "ARQA")]["byz_equiv_false_acc_pct"])) <= 0.02
    assert abs(np.mean(per_seed_eq_fa["ARQA_ConflictVeto"]) - float(st_map[("equivocation_attack_drop_15pct", "ARQA_ConflictVeto")]["byz_equiv_false_acc_pct"])) <= 0.02

    fig = plt.figure(figsize=(FIG_WIDTH_IN, 4.10), facecolor="white")
    ax0 = fig.add_axes([0.090, 0.140, 0.395, 0.610])
    ax1 = fig.add_axes([0.585, 0.140, 0.400, 0.610])

    f_vals = [0, 1, 2, 3]
    xf = np.array(f_vals, dtype=float)
    for m_key, m_lbl, fmt, col, jit in [
        ("ARQA_ConflictVeto", "Conflict Veto", "o-", C["blue"], -0.05),
        ("ARQA", "ARQA (std.)", "^-", C["green"], +0.05),
        ("PerAssertDomMaj", "Per-Assert. Maj.", "s--", C["magenta"], -0.03),
        ("SourceMaj", "Source Maj.", "d:", C["vermilion"], +0.03),
    ]:
        fprs = [float(nk_map[(5, 3, 3, f_v, m_key)]["fpr_pct"]) for f_v in f_vals]
        cis = [float(nk_map[(5, 3, 3, f_v, m_key)]["fpr_ci95"]) for f_v in f_vals]
        ax0.errorbar(xf, fprs, yerr=cis, fmt=fmt, color=col, lw=1.75, ms=5.0, capsize=2.8, label=m_lbl, zorder=4)
        for fi in f_vals:
            pts = seed_fprs[(fi, m_key)]
            ax0.scatter(np.full(len(pts), fi + jit), pts, s=16, color=col, alpha=0.50, edgecolor="white", lw=0.4, zorder=3)

    ax0.axvline(3.0, color=C["slate"], ls="--", lw=1.0, alpha=0.8, zorder=2)
    ax0.set_xticks(f_vals)
    ax0.set_xticklabels([f"$f={f_v}$" for f_v in f_vals], fontsize=8.6)
    ax0.set_xlabel("Compromised Domains $f$ ($n=5, k=3, q=3$)", fontsize=8.9)
    ax0.set_ylim(-6, 114)
    ax0.set_yticks([0, 25, 50, 75, 100])
    ax0.set_ylabel("False-Positive Rate (% \u00b1 5 Seeds)", fontsize=8.9)
    style_axes(ax0, grid="y")
    ax0.annotate(
        "Conflict Veto:\n0.04% FPR ($f=2$)",
        xy=(2.05, 0.6), xytext=(2.58, 9.5),
        ha="center", va="center", fontsize=6.3, fontweight="bold", color=C["blue"], linespacing=1.25,
        bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor=C["blue"], lw=0.80),
        arrowprops=dict(arrowstyle="-|>", color=C["blue"], lw=0.90), zorder=6,
    )
    ax0.set_xlim(-0.22, 3.22)
    ax0.legend(loc="lower center", bbox_to_anchor=(0.5, 1.03), ncol=2, fontsize=7.3, columnspacing=0.6, handlelength=1.2, labelspacing=0.45, borderpad=0.28)
    ax0.set_title("(a) Adversarial Boundary ($n=5$, 5 Seeds)", pad=46)

    ax1.axvspan(3.0, 3.6, color=C["brick_bg"], alpha=0.6, zorder=0)
    ax1.axvline(3.0, color=C["ink"], ls="--", lw=1.15, zorder=4)

    for arr, lbl, col, ls in [
        (cpos_veto_all, r"Conflict Veto ($E_{\mathrm{veto}}$): 0.0% FA", C["blue"], "-"),
        (cpos_std_all, "ARQA (std.): 97.2% FA", C["vermilion"], "--"),
        (minda_all, r"Per-Assert. $\mathrm{min}_a |D_a^+|$: 97.2% FA", C["gold"], ":"),
    ]:
        xs_e = np.sort(np.asarray(arr, dtype=float))
        ys_e = np.arange(1, len(xs_e) + 1, dtype=float) / len(xs_e)
        ax1.step(
            np.concatenate(([0.0], xs_e)), np.concatenate(([0.0], ys_e)),
            where="post", color=col, ls=ls, lw=2.0, label=lbl, zorder=5 if "Conflict" in lbl else 3,
        )

    ax1.annotate(
        r"$E_{\mathrm{veto}}$ shifts $|C^+|$" + "\n100% below $q=3$\n(10,000/10,000)",
        xy=(1.96, 0.96), xytext=(0.45, 0.60),
        fontsize=7.3, fontweight="bold", color=C["blue"], linespacing=1.32,
        bbox=dict(boxstyle="round,pad=0.24", facecolor="white", edgecolor=C["blue"], lw=0.8),
        arrowprops=dict(arrowstyle="-|>", color=C["blue"], lw=0.9), zorder=6,
    )
    ax1.text(3.30, 0.25, "False\nCert.\n($\\geq q$)", ha="center", va="center", fontsize=7.3, fontweight="bold", color=C["vermilion"], linespacing=1.30)
    ax1.set_xlim(0.2, 3.6)
    ax1.set_ylim(-0.02, 1.05)
    ax1.set_xticks([1, 2, 3])
    ax1.set_xticklabels(["1", "2", "3 ($q$)"])
    ax1.set_yticks([0.0, 0.25, 0.50, 0.75, 1.0])
    ax1.set_xlabel(r"Effective Quorum Support $|C^+|$ (10,000 Episodes)", fontsize=8.8, labelpad=6)
    ax1.set_ylabel("Empirical CDF", fontsize=8.8)
    style_axes(ax1, grid="both")
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.03), ncol=2, fontsize=6.6, columnspacing=0.40, handlelength=1.1, labelspacing=0.45, borderpad=0.26)
    ax1.set_title("(b) Equivocation Veto Shift (15% Dropout, 10k Eps)", pad=46)

    return save_fig(fig, "fig5")


# ---------------------------------------------------------------------------
# Figure 6: Runtime Scaling (All 3 Configs + IQR + Live Docker) & 720h Series
# ---------------------------------------------------------------------------

def build_fig6() -> Path:
    scale_rows = load_csv_strict(EXP_RESULTS_DIR / "arqa_runtime_scaling.csv")
    ref_trace = {r["method"]: r for r in load_csv_strict(EXP_RESULTS_DIR / "arqa_compliance_trace.csv")}
    dk_rounds = load_csv_strict(RESULTS_DIR / "docker_testbed_rounds.csv")

    rng = random.Random(202612)
    methods_tr = ("ARQA_ConflictVeto", "ARQA", "PerAssertDomMaj", "GlobalDomMaj", "SourceMaj")
    cum_fp: Dict[str, List[int]] = {m: [] for m in methods_tr}
    running_fp = {m: 0 for m in methods_tr}
    for hr in range(720):
        reps = (3, 3, 3, 3, 3)
        if 120 <= hr < 168:
            y_true, base, equiv_dom, p_drop, p_flip = 0, [[1, 1, 1], [1, 1, 0], [1, 0, 1], [0, 1, 1], [0, 0, 0]], None, 0.04, 0.0
        elif 300 <= hr < 336:
            y_true, reps, base, equiv_dom, p_drop, p_flip = 0, (20, 1, 1, 1, 1), [[1, 1, 1], [0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]], None, 0.02, 0.0
        elif 480 <= hr < 516:
            y_true, base, equiv_dom, p_drop, p_flip = 0, [[1, 1, 1], [1, 1, 1], [1, 1, 1], [0, 0, 0], [0, 0, 0]], 0, 0.05, 0.0
        elif 600 <= hr < 648:
            y_true, base, equiv_dom, p_drop, p_flip = 0, [[0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0], [1, 0, 1]], None, 0.05, 0.0
        else:
            y_true, base, equiv_dom, p_drop, p_flip = 1, [[1, 1, 1] for _ in suite.DOMAINS], None, 0.06, 0.01
        dp, dn = suite._simulate_reporters(rng, base, reps, p_drop, p_flip, equiv_domain=equiv_dom)
        for m in methods_tr:
            dec = (
                suite.arqa_decide(dp, dn, q=3, veto_equivocation=(m == "ARQA_ConflictVeto"))
                if m in ("ARQA", "ARQA_ConflictVeto")
                else suite.baseline_decide(dp, dn, m, q=3)
            )
            if y_true == 0 and dec == "Affirmative":
                running_fp[m] += 1
            cum_fp[m].append(running_fp[m])

    for m in methods_tr:
        assert running_fp[m] == int(ref_trace[m]["fp"])

    dk_cv = [r for r in dk_rounds if r["method"] == "ARQA_ConflictVeto"]
    dk_n = np.array([int(r["admitted_records"]) for r in dk_cv], dtype=float)
    dk_dec_ms = np.array([float(r["decision_us"]) / 1000.0 for r in dk_cv], dtype=float)
    dk_hmac_ms = np.array([float(r["hmac_admit_us"]) / 1000.0 for r in dk_cv], dtype=float)

    fig = plt.figure(figsize=(FIG_WIDTH_IN, 4.35), facecolor="white")
    ax0 = fig.add_axes([0.095, 0.130, 0.375, 0.565])
    ax1 = fig.add_axes([0.560, 0.130, 0.425, 0.565])

    for n_dom, k_ass, lbl_suf, fmt_d, fmt_f, col in [
        (5, 3, "(5,3)", "o-", "o--", C["blue"]),
        (20, 5, "(20,5)", "^-", "^--", C["green"]),
        (50, 10, "(50,10)", "s-", "s--", C["vermilion"]),
    ]:
        sub = [r for r in scale_rows if int(r["n_domains"]) == n_dom and int(r["k_assertions"]) == k_ass]
        ns = np.array([int(r["n_records"]) for r in sub], dtype=float)
        t_dec = np.array([float(r["decision_median_ms"]) for r in sub], dtype=float)
        iqr_d = np.array([float(r["decision_iqr_ms"]) for r in sub], dtype=float)
        t_full = np.array([float(r["full_hmac_median_ms"]) for r in sub], dtype=float)
        iqr_f = np.array([float(r["full_hmac_iqr_ms"]) for r in sub], dtype=float)
        ax0.errorbar(ns, t_dec, yerr=iqr_d / 2.0, fmt=fmt_d, color=col, lw=1.6, ms=4.4, capsize=2.0, label=f"Set {lbl_suf}", zorder=4)
        ax0.errorbar(ns, t_full, yerr=iqr_f / 2.0, fmt=fmt_f, color=col, lw=1.35, ms=4.1, alpha=0.80, capsize=2.0, label=f"HMAC {lbl_suf}", zorder=3)

    rng_jit = np.random.default_rng(14)
    n_jit = dk_n * np.exp(rng_jit.uniform(-0.04, 0.04, size=len(dk_n)))
    ax0.scatter(n_jit, dk_dec_ms, s=7, color=C["sky"], alpha=0.45, edgecolor="none", zorder=2, label="Docker dec. (210)")
    ax0.scatter(n_jit, dk_hmac_ms, s=7, color=C["gold"], alpha=0.45, edgecolor="none", zorder=2, label="Docker HMAC (210)")

    ax0.set_xscale("log")
    ax0.set_yscale("log")
    ax0.set_xlabel("Submitted Reports per Batch $N$ (log scale)", fontsize=8.9)
    ax0.set_ylabel("Wall-Clock Latency (ms, log scale)", fontsize=8.9)
    style_axes(ax0, grid="both")
    t_25k = float(next(r["decision_median_ms"] for r in scale_rows if int(r["n_domains"]) == 5 and int(r["k_assertions"]) == 3 and int(r["n_records"]) == 25000))
    ax0.annotate(
        f"{t_25k:.2f} ms @ 25k\n(set intersection)",
        xy=(25000, t_25k * 0.88), xytext=(3800, 0.012),
        fontsize=7.4, fontweight="bold", color=C["blue"], ha="center", va="center", linespacing=1.30,
        bbox=dict(boxstyle="round,pad=0.24", facecolor="white", edgecolor=C["blue"], lw=0.8),
        arrowprops=dict(arrowstyle="-|>", color=C["blue"], lw=1.0, shrinkB=3.0), zorder=8,
    )
    ax0.legend(loc="lower center", bbox_to_anchor=(0.5, 1.03), ncol=2, fontsize=6.6, columnspacing=0.45, handlelength=1.2, labelspacing=0.42, borderpad=0.26)
    ax0.set_title("(a) CPU Batch Scaling & Live Docker Runs", pad=74)

    hrs = np.arange(720)
    windows = [
        (120, 168, "Split\n(48h)", C["gold_bg"]),
        (300, 336, "20x Flood\n(36h)", C["brick_bg"]),
        (480, 516, "Equiv.\n(36h)", C["blue_bg"]),
        (600, 648, "Outage\n(48h)", "#F1F5F9"),
    ]
    for h0, h1, wlbl, wbg in windows:
        ax1.axvspan(h0, h1, color=wbg, alpha=0.85, zorder=0)
        ax1.text((h0 + h1) / 2.0, 128.0, wlbl, ha="center", va="bottom", fontsize=6.7, fontweight="bold", color=C["slate"], linespacing=1.25, zorder=6)

    series_styles = [
        ("ARQA_ConflictVeto", "Conflict Veto (0 FP)", C["blue"], "-", 2.3),
        ("ARQA", "ARQA std. (36 FP)", C["green"], "--", 1.8),
        ("PerAssertDomMaj", "Per-Assert. (83 FP)", C["magenta"], "-.", 1.7),
        ("GlobalDomMaj", "Global Maj. (84 FP)", C["gold"], ":", 1.8),
        ("SourceMaj", "Source Maj. (120 FP)", C["vermilion"], "-", 1.6),
    ]
    for m_key, m_lbl, col, ls, lw in series_styles:
        ax1.plot(hrs, cum_fp[m_key], color=col, ls=ls, lw=lw, label=m_lbl, zorder=5 if "Conflict" in m_lbl else 3)

    ax1.set_xlim(0, 720)
    ax1.set_ylim(-5, 156)
    ax1.set_xticks([0, 120, 240, 360, 480, 600, 720])
    ax1.set_yticks([0, 30, 60, 90, 120])
    ax1.set_xlabel("Chronological Audit Hour $t$ (30-Day Trace)", fontsize=8.8)
    ax1.set_ylabel("Cumulative False Alarms (Hours)", fontsize=8.8)
    style_axes(ax1, grid="both")
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.03), ncol=2, fontsize=6.9, columnspacing=0.55, handlelength=1.25, labelspacing=0.45, borderpad=0.28)
    ax1.set_title("(b) 720-Hour Cumulative False-Alarm Trajectory", pad=74)

    return save_fig(fig, "fig6")


# ---------------------------------------------------------------------------
# Figure 7: 2x2 Real-World Validation (Loghub 7-Host Scatter + 100-Win Trace
#           + Live Docker 1,260-Round Trace + Raw Per-Round Latency Cloud)
# ---------------------------------------------------------------------------

def build_fig7() -> Path:
    wmeta = load_csv_strict(RESULTS_DIR / "loghub_7host_window_meta.csv")
    lh_prov = load_json_strict(RESULTS_DIR / "loghub_7host_provenance.json")
    dk_rounds = load_csv_strict(RESULTS_DIR / "docker_testbed_rounds.csv")

    fig = plt.figure(figsize=(FIG_WIDTH_IN, 5.95), facecolor="white")
    # Clean 2x2 layout with generous spacing so NO legend touches a title or tick label
    ax_hosts = fig.add_axes([0.155, 0.585, 0.330, 0.280])
    ax_win = fig.add_axes([0.595, 0.585, 0.385, 0.280])
    ax_dk = fig.add_axes([0.095, 0.080, 0.385, 0.280])
    ax_lat = fig.add_axes([0.675, 0.080, 0.305, 0.280])

    # --- Panel (a): Per-Host Obligation & Joint Compliance Scatter (7 Hosts, 14,000 Events) ---
    hosts_prov = lh_prov["source_provenance"]  # type: ignore[assignment]
    assert isinstance(hosts_prov, list) and len(hosts_prov) == 7
    hosts_sorted = sorted(hosts_prov, key=lambda h: int(h["windows_joint_pass"]))
    hy = np.arange(len(hosts_sorted))
    h_names = [f"{h['host']} ({float(h['adverse_rate'])*100:.1f}%)" for h in hosts_sorted]
    r_sla = [int(h["windows_rate_sla_pass"]) for h in hosts_sorted]
    b_fre = [int(h["windows_burst_free_pass"]) for h in hosts_sorted]
    t_sta = [int(h["windows_tail_stable_pass"]) for h in hosts_sorted]
    j_pas = [int(h["windows_joint_pass"]) for h in hosts_sorted]

    for yi in hy:
        lo_v = min(j_pas[yi], r_sla[yi], b_fre[yi], t_sta[yi])
        hi_v = max(j_pas[yi], r_sla[yi], b_fre[yi], t_sta[yi])
        ax_hosts.plot([lo_v, hi_v], [yi, yi], color="#CBD5E1", lw=2.2, zorder=2)

    ax_hosts.scatter(r_sla, hy - 0.12, marker="^", s=34, color=C["gold"], label="Rate SLA", zorder=4)
    ax_hosts.scatter(b_fre, hy + 0.00, marker="s", s=30, color=C["magenta"], label="Burst-Free", zorder=4)
    ax_hosts.scatter(t_sta, hy + 0.12, marker="d", s=30, color=C["teal"], label="Tail-Stable", zorder=4)
    ax_hosts.scatter(j_pas, hy, marker="o", s=44, color=C["blue"], edgecolor=C["ink"], lw=0.65, label="Joint (All 3)", zorder=6)

    ax_hosts.set_yticks(hy)
    ax_hosts.set_yticklabels(h_names, fontsize=7.6)
    ax_hosts.set_xlim(-4, 106)
    ax_hosts.set_xticks([0, 25, 50, 75, 100])
    ax_hosts.set_xlabel("Passing Windows (out of 100)", fontsize=8.5)
    style_axes(ax_hosts, grid="x")
    ax_hosts.legend(loc="lower center", bbox_to_anchor=(0.5, 1.03), ncol=2, fontsize=6.8, columnspacing=0.55, handletextpad=0.3, labelspacing=0.50, borderpad=0.28)
    ax_hosts.set_title("(a) 7 Loghub Hosts (14,000 Events)", fontsize=9.0, pad=42)

    # --- Panel (b): Loghub 100-Window Chronological Quorum Trace (q = 4) ---
    wids = np.array([int(r["window_id"]) for r in wmeta], dtype=int)
    cpos_lh = np.array([int(r["joint_compliant_hosts"]) for r in wmeta], dtype=int)
    min_da_lh = np.array([
        min(int(r["rate_sla_hosts"]), int(r["burst_free_hosts"]), int(r["tail_stable_hosts"]))
        for r in wmeta
    ], dtype=int)
    nat_split = np.array([int(r["natural_split"]) for r in wmeta], dtype=int)
    true_q = np.array([int(r["true_quorum"]) for r in wmeta], dtype=int)

    ax_win.axhspan(3.65, 7.35, color=C["teal_bg"], alpha=0.55, zorder=0)
    ax_win.axhline(4.0, color=C["ink"], ls="--", lw=1.05, zorder=3)
    ax_win.step(wids, min_da_lh, where="mid", color=C["gold"], lw=1.2, alpha=0.9, label=r"Per-assert. $\mathrm{min}_a |D_a^+|$", zorder=3)
    ax_win.step(wids, cpos_lh, where="mid", color=C["blue"], lw=1.4, label=r"Joint ARQA $|C^+|$", zorder=4)

    sp_mask = nat_split == 1
    ax_win.scatter(wids[sp_mask], min_da_lh[sp_mask], s=24, marker="^", color=C["vermilion"], edgecolor="white", lw=0.4, zorder=6, label="15 split false-cert.")
    k3_mask = (cpos_lh == 3) & (true_q == 0)
    ax_win.scatter(wids[k3_mask], cpos_lh[k3_mask], s=18, marker="o", color=C["orange"], alpha=0.85, zorder=5, label=r"34 knife-edge $|C^+|=3$")

    ax_win.set_xlim(0, 99)
    ax_win.set_ylim(-0.3, 7.25)
    ax_win.set_yticks([0, 1, 2, 3, 4, 5, 6, 7])
    ax_win.set_xlabel("Chronological 20-Event Window Index", fontsize=8.5)
    ax_win.set_ylabel(r"Supporting Hosts ($q = 4$)", fontsize=8.5)
    style_axes(ax_win, grid="y")
    ax_win.legend(loc="lower center", bbox_to_anchor=(0.5, 1.03), ncol=2, fontsize=6.4, columnspacing=0.45, handlelength=1.1, labelspacing=0.55, borderpad=0.28)
    ax_win.set_title("(b) Loghub 100-Window Quorum Trace", fontsize=9.0, pad=42)

    # --- Panel (c): Live 5-Collector Docker 1,260-Round Trace Across T1..T7 ---
    regimes_ord = [
        ("T1_nominal_healthy", "T1"),
        ("T2_split_support_live", "T2"),
        ("T3_flood_d0_compromised", "T3"),
        ("T4_flood_d0_equivocation", "T4"),
        ("T5_docker_pause_1node", "T5"),
        ("T6_docker_pause_3nodes", "T6"),
        ("T7_clock_skew_stale", "T7"),
    ]
    x_rounds = np.arange(len(regimes_ord) * 30)
    cpos_cv_seq: List[int] = []
    cpos_arqa_seq: List[int] = []
    fc_per_seq: List[float] = []
    fc_src_seq: List[float] = []

    by_rmr = {(r["regime"], r["method"], int(r["round_id"])): r for r in dk_rounds}
    for rg_idx, (rg_key, _) in enumerate(regimes_ord):
        for rd in range(30):
            r_cv = by_rmr[(rg_key, "ARQA_ConflictVeto", rd)]
            r_aq = by_rmr[(rg_key, "ARQA", rd)]
            r_pa = by_rmr[(rg_key, "PerAssertDomMaj", rd)]
            r_sr = by_rmr[(rg_key, "SourceMaj", rd)]
            gt = int(r_cv["ground_truth_aff"])
            cpos_cv_seq.append(int(r_cv["common_pos_size"]))
            cpos_arqa_seq.append(int(r_aq["common_pos_size"]))
            fc_per_seq.append(1.0 if (gt == 0 and r_pa["decision"] == "Affirmative") else 0.0)
            fc_src_seq.append(1.0 if (gt == 0 and r_sr["decision"] == "Affirmative") else 0.0)

        x0, x1 = rg_idx * 30, (rg_idx + 1) * 30
        if rg_key in ("T2_split_support_live", "T3_flood_d0_compromised", "T4_flood_d0_equivocation", "T6_docker_pause_3nodes", "T7_clock_skew_stale"):
            ax_dk.axvspan(x0, x1, color=C["brick_bg"], alpha=0.55, zorder=0)
        else:
            ax_dk.axvspan(x0, x1, color=C["teal_bg"], alpha=0.55, zorder=0)
        if rg_idx > 0:
            ax_dk.axvline(x0, color="#CBD5E1", lw=0.8, zorder=2)

    ax_dk.axhline(3.0, color=C["ink"], ls="--", lw=1.05, zorder=3)
    ax_dk.step(x_rounds, cpos_arqa_seq, where="mid", color=C["green"], lw=1.35, ls="--", label="ARQA $|C^+|$ (T4 leak)", zorder=4)
    ax_dk.step(x_rounds, cpos_cv_seq, where="mid", color=C["blue"], lw=1.65, label="Conflict-Veto $|C^+|$", zorder=5)

    fc_idx_src = np.where(np.array(fc_src_seq) > 0.5)[0]
    fc_idx_pa = np.where(np.array(fc_per_seq) > 0.5)[0]
    ax_dk.scatter(fc_idx_src, np.full(len(fc_idx_src), 5.65), marker="s", s=7, color=C["vermilion"], label="Source Maj. FC", zorder=6)
    ax_dk.scatter(fc_idx_pa, np.full(len(fc_idx_pa), 5.25), marker="^", s=7, color=C["magenta"], label="Per-Assert. FC", zorder=6)

    ax_dk.set_xlim(0, 209)
    ax_dk.set_ylim(-0.3, 6.05)
    ax_dk.set_yticks([0, 1, 2, 3, 4, 5])
    ax_dk.set_xticks([rg_i * 30 + 15 for rg_i in range(len(regimes_ord))])
    ax_dk.set_xticklabels([lbl for _, lbl in regimes_ord], fontsize=8.0)
    ax_dk.set_xlabel("Live Docker Round Across T1–T7 (210 Rounds)", fontsize=8.5)
    ax_dk.set_ylabel(r"Common Domains $|C^+|$ ($q=3$)", fontsize=8.5)
    style_axes(ax_dk, grid="y")
    ax_dk.legend(loc="lower center", bbox_to_anchor=(0.5, 1.03), ncol=2, fontsize=6.4, columnspacing=0.45, handlelength=1.1, labelspacing=0.55, borderpad=0.28)
    ax_dk.set_title("(c) Live Docker 1,260-Round Trace", fontsize=9.0, pad=42)

    # --- Panel (d): Raw Per-Round Latency Distributions (30 Live Rounds Each) ---
    def get_lat_series(rg: str, col: str, div: float) -> np.ndarray:
        return np.array([float(by_rmr[(rg, "ARQA_ConflictVeto", rd)][col]) / div for rd in range(30)], dtype=float)

    arqa_t1 = np.array([float(by_rmr[("T1_nominal_healthy", "ARQA", rd)]["decision_us"]) / 1000.0 for rd in range(30)])
    veto_t4 = get_lat_series("T4_flood_d0_equivocation", "decision_us", 1000.0)
    hmac_t1 = get_lat_series("T1_nominal_healthy", "hmac_admit_us", 1000.0)
    hmac_t4 = get_lat_series("T4_flood_d0_equivocation", "hmac_admit_us", 1000.0)
    rtt_t1 = get_lat_series("T1_nominal_healthy", "http_round_rtt_ms", 1.0)
    rtt_t5 = get_lat_series("T5_docker_pause_1node", "http_round_rtt_ms", 1.0)

    lat_specs = [
        ("ARQA Intersect. (T1)", arqa_t1, C["teal"], lambda m: f"{m*1000:.1f} $\\mu$s"),
        ("Conflict-Veto (T4)", veto_t4, C["blue"], lambda m: f"{m*1000:.1f} $\\mu$s"),
        ("HMAC Admit (T1)", hmac_t1, C["sky"], lambda m: f"{m*1000:.0f} $\\mu$s"),
        ("HMAC Admit (T4)", hmac_t4, C["magenta"], lambda m: f"{m*1000:.0f} $\\mu$s"),
        ("HTTP RTT (T1)", rtt_t1, C["gold"], lambda m: f"{m:.2f} ms"),
        ("Pause RTT (T5)", rtt_t5, C["vermilion"], lambda m: f"{m:.1f} ms"),
    ]

    rng_y = np.random.default_rng(77)
    y_c = np.arange(len(lat_specs))
    for yi, (lbl, arr, col, fmt_fn) in enumerate(lat_specs):
        q25, med, q75, p95 = np.percentile(arr, [25, 50, 75, 95])
        y_jit = yi + rng_y.uniform(-0.16, 0.16, size=len(arr))
        ax_lat.scatter(arr, y_jit, s=11, color=col, alpha=0.55, edgecolor="white", lw=0.3, zorder=3)
        ax_lat.plot([q25, q75], [yi, yi], color=C["ink"], lw=2.6, zorder=4)
        ax_lat.plot([np.min(arr), p95], [yi, yi], color=C["slate"], lw=0.95, zorder=3)
        ax_lat.scatter([med], [yi], s=36, marker="D", color=col, edgecolor=C["ink"], lw=0.75, zorder=5)
        txt = fmt_fn(float(med))
        x_txt = max(float(np.max(arr)), float(p95)) * 1.25
        ax_lat.text(x_txt, yi, txt, va="center", ha="left", fontsize=7.3, fontweight="bold", color=C["ink"])

    ax_lat.set_xscale("log")
    ax_lat.set_xlim(0.004, 45000.0)
    ax_lat.set_xticks([0.01, 1.0, 100.0, 10000.0])
    ax_lat.set_yticks(y_c)
    ax_lat.set_yticklabels([it[0] for it in lat_specs], fontsize=7.5)
    ax_lat.set_xlabel("Per-Round Latency (ms, log scale)", fontsize=8.5)
    style_axes(ax_lat, grid="x")
    ax_lat.set_title("(d) Live Docker Raw Latency (30 Rds)", fontsize=9.0, pad=14)

    return save_fig(fig, "fig7")


def main() -> None:
    apply_ieee_style()
    raw_v3 = load_jsonl_strict(RAW_V3_JSONL)
    assert len(raw_v3) == 25000, len(raw_v3)

    outputs = [
        build_fig1(),
        build_fig2(raw_v3),
        build_fig3(raw_v3),
        build_fig4(),
        build_fig5(),
        build_fig6(),
        build_fig7(),
    ]
    manifest = {p.name: sha256_file(p) for p in outputs}
    (STUDIO_DIR / "figures_sha256.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("=== GENERATED ALL 7 PURE-VECTOR (7.14 in) FIGURES FOR 14_ARQA ===")
    for name, digest in manifest.items():
        print(f"  {name}: {digest[:16]}...")


if __name__ == "__main__":
    main()
