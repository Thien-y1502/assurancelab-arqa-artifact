from pathlib import Path
import csv
import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

PAPER_DIR = Path(__file__).resolve().parents[2]
STUDIO_DIR = PAPER_DIR.parent / "_SHARED_Q1_STUDIO_V2"
sys.path.insert(0, str(STUDIO_DIR))

from q1_figure_kit import apply_style, style_axes, place_panel_top_legend, add_clean_lateral_callout, export_figure, OI

apply_style(preset="ieee_journal", base_font=10.0, title_font=10.4, tick_font=9.4, legend_font=9.1)

nkqf_csv = PAPER_DIR / "experiments" / "results" / "arqa_randomized_nkqf.csv"
stress_csv = PAPER_DIR / "experiments" / "results" / "arqa_stochastic_stress.csv"

for p in (nkqf_csv, stress_csv):
    if not p.exists():
        raise FileNotFoundError(f"Missing required CSV: {p}")
with nkqf_csv.open("r", encoding="utf-8", newline="") as fh:
    nkqf_rows = list(csv.DictReader(fh))
with stress_csv.open("r", encoding="utf-8", newline="") as fh:
    stress_rows = list(csv.DictReader(fh))
if not nkqf_rows or not stress_rows:
    raise ValueError("Empty CSV input for 27_J41 fig5")

nk_map = {(int(r["n"]), int(r["k"]), int(r["q"]), int(r["f_adv"]), r["method"]): r for r in nkqf_rows}
st_map = {(r["regime"], r["method"]): r for r in stress_rows}

fig, (ax0, ax1) = plt.subplots(
    1, 2,
    figsize=(7.45, 3.70),
    gridspec_kw={"width_ratios": [1.0, 1.15]},
    constrained_layout=True,
)

# Panel (a): Randomized & adversarial generator FPR vs f_adv in {0..3} (n=5, k=3, q=3, 5 seeds)
f_vals = [0, 1, 2, 3]
xf = np.array(f_vals)
m_styles = [
    ("ARQA_ConflictVeto", "Conflict Veto", "o-", OI["blue"]),
    ("ARQA", "ARQA (std.)", "^-", OI["green"]),
    ("PerAssertDomMaj", "Per-Assert. Maj.", "s--", OI["purple"]),
    ("SourceMaj", "Source Maj.", "d:", OI["vermilion"]),
]

for m_key, m_lbl, fmt, col in m_styles:
    fprs = [float(nk_map[(5, 3, 3, f_v, m_key)]["fpr_pct"]) for f_v in f_vals]
    cis = [float(nk_map[(5, 3, 3, f_v, m_key)]["fpr_ci95"]) for f_v in f_vals]
    ax0.errorbar(xf, fprs, yerr=cis, fmt=fmt, color=col, linewidth=1.75, markersize=5.2, capsize=3.2, label=m_lbl, zorder=4)

ax0.axvline(3.0, color=OI["slate"], linestyle="--", linewidth=1.0, alpha=0.75, zorder=2)
ax0.set_xticks(f_vals)
ax0.set_xticklabels([f"$f={f_v}$" for f_v in f_vals], fontsize=9.3)
ax0.set_xlabel("Compromised Domains $f$ ($n=5, k=3, q=3$)", fontsize=9.6)
ax0.set_ylim(-6, 114)
ax0.set_yticks([0, 25, 50, 75, 100])
ax0.set_ylabel("Randomized False-Positive Rate (%)", fontsize=9.6)
ax0.set_title("(a) Randomized Adversarial Boundary", fontsize=10.1, fontweight="bold", pad=7)
style_axes(ax0, grid="major")
ax0.xaxis.grid(False)

ax0.text(
    1.15, 67.0,
    "Conflict Veto:\n0.04% FPR ($f=2$)",
    ha="center", va="center", fontsize=9.0, fontweight="bold", color=OI["blue"],
    bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor=OI["blue"], lw=0.9),
    zorder=6,
)

# Panel (b): Byzantine Equivocation Attack under 15% Dropout (M4-corrected formula!)
methods_b = ["ARQA_ConflictVeto", "ARQA", "PerAssertDomMaj", "SourceMaj", "NaiveQ3"]
m_lbls_b = ["Conflict\nVeto", "ARQA\n(std.)", "Per-Ass.\nMaj.", "Source\nMaj.", "Naive\n$q = 3$"]
eq_fa = [float(st_map[("equivocation_attack_drop_15pct", m)]["byz_equiv_false_acc_pct"]) for m in methods_b]
coh_ta_b = [float(st_map[("equivocation_attack_drop_15pct", m)]["coherent_true_acc_pct"]) for m in methods_b]

xb = np.arange(len(methods_b))
wb = 0.36
b1 = ax1.bar(xb - wb / 2, eq_fa, width=wb, color=OI["orange"], edgecolor="#2C3E50", linewidth=0.8, label="Equivocation false acc.", zorder=3)
b2 = ax1.bar(xb + wb / 2, coh_ta_b, width=wb, color=OI["green"], edgecolor="#2C3E50", linewidth=0.8, label="Coherent true acc.", zorder=3)

for rect, val in zip(b1, eq_fa):
    ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.0, f"{val:.1f}%", ha="center", va="bottom", fontsize=9.0, fontweight="bold", rotation=90)
for rect, val in zip(b2, coh_ta_b):
    ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.0, f"{val:.1f}%", ha="center", va="bottom", fontsize=9.0, fontweight="bold", rotation=90)

ax1.set_xticks(xb)
ax1.set_xticklabels(m_lbls_b, fontsize=9.1)
ax1.set_ylim(0, 168)
ax1.set_yticks([0, 25, 50, 75, 100])
ax1.set_ylabel("Acceptance Rate (%)", fontsize=9.6)
ax1.set_title("(b) Equivocation Attack (15% Dropout)", fontsize=10.1, fontweight="bold", pad=7)
style_axes(ax1, grid="major")
ax1.xaxis.grid(False)

ax1.text(
    2.0, 150.0,
    r"$\bigcup_a (D_a^+ \cap D_a^-)$ veto cuts FA: 97.2% $\rightarrow$ 0.0%",
    ha="center", va="center", fontsize=8.9, fontweight="bold", color=OI["blue"],
    bbox=dict(boxstyle="round,pad=0.46", facecolor="white", edgecolor=OI["blue"], lw=0.80),
    zorder=6,
)

place_panel_top_legend(ax0, ncol=2, title_above=True, fontsize=9.0, columnspacing=0.60, handlelength=1.35)
place_panel_top_legend(ax1, ncol=2, title_above=True, fontsize=9.0)

out_dir = Path(__file__).resolve().parent
overleaf_pdf = PAPER_DIR / "overleaf_package" / "fig5.pdf"
export_figure(
    fig,
    out_dir=out_dir,
    stem="fig5",
    overleaf_pdf=overleaf_pdf,
    source_csvs=[nkqf_csv, stress_csv],
    preset="ieee_journal",
    dpi=600,
    notes="Randomized adversarial (n,k,q,f) false-positive phase transition and per-assertion equivocation veto ablation.",
)
plt.close(fig)
