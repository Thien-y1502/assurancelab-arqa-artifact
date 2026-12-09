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

apply_style(preset="ieee_journal", base_font=9.5, title_font=10.0, tick_font=8.8, legend_font=8.5)

csv_path = PAPER_DIR / "experiments" / "results" / "arqa_stochastic_stress.csv"
with csv_path.open("r", encoding="utf-8", newline="") as fh:
    rows = list(csv.DictReader(fh))

by_key = {(r["regime"], r["method"]): r for r in rows}

fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(7.75, 3.45), gridspec_kw={"width_ratios": [1.10, 1.15]}, constrained_layout=True)

# Panel (a): Split-assertion false acceptance & coherent true acceptance under dropout/flip regimes
regimes_a = ["clean_nominal", "dropout_15pct", "dropout_35pct", "flip_5pct_drop_15pct"]
reg_labels = ["Nominal\n(0%, 0%)", "Drop 15%\n(0% flip)", "Drop 35%\n(0% flip)", "Drop 15%\n+Flip 5%"]
x = np.arange(len(regimes_a))

arqa_sp = [float(by_key[(rg, "ARQA")]["split_false_acc_pct"]) for rg in regimes_a]
arqa_sp_ci = [float(by_key[(rg, "ARQA")]["split_fa_ci95_half_pct"]) for rg in regimes_a]
per_sp = [float(by_key[(rg, "PerAssertDomMaj")]["split_false_acc_pct"]) for rg in regimes_a]
per_sp_ci = [float(by_key[(rg, "PerAssertDomMaj")]["split_fa_ci95_half_pct"]) for rg in regimes_a]
arqa_ta = [float(by_key[(rg, "ARQA")]["coherent_true_acc_pct"]) for rg in regimes_a]
arqa_ta_ci = [float(by_key[(rg, "ARQA")]["coherent_ta_ci95_half_pct"]) for rg in regimes_a]

ax0.errorbar(x, per_sp, yerr=per_sp_ci, fmt="s--", color=OI["vermilion"], linewidth=1.6, markersize=5.0, capsize=3.5, label="Per-assert. split FA", zorder=4)
ax0.errorbar(x, arqa_sp, yerr=arqa_sp_ci, fmt="o-", color=OI["blue"], linewidth=1.8, markersize=5.4, capsize=3.5, label="ARQA split FA", zorder=5)
ax0.errorbar(x, arqa_ta, yerr=arqa_ta_ci, fmt="^-", color=OI["green"], linewidth=1.8, markersize=5.4, capsize=3.5, label="ARQA coherent TA", zorder=5)

ax0.set_xticks(x)
ax0.set_xticklabels(reg_labels, fontsize=8.6)
ax0.set_ylim(-6, 114)
ax0.set_yticks([0, 25, 50, 75, 100])
ax0.set_ylabel("5-Seed Mean Rate (% \u00b1 95% t-CI)", fontsize=9.0)
ax0.set_title("(a) Dropout & Bit-Flip Stress (5 Seeds)", fontsize=9.5, fontweight="bold", pad=7)
style_axes(ax0, grid="major")
ax0.xaxis.grid(False)

add_clean_lateral_callout(
    ax0,
    xy=(3.0, 4.2),
    xytext=(1.75, 34.0),
    text="ARQA split FA \u2264 3.56%\n(91.78% coh. at 35% drop)",
    color=OI["blue"],
    side="left",
    ha="center",
    shrinkB=5.0,
    fontsize=8.5,
)

# Panel (b): Byzantine Equivocation Attack under 15% Dropout
methods_b = ["ARQA_ConflictVeto", "ARQA", "PerAssertDomMaj", "SourceMaj", "NaiveQ3"]
m_lbls_b = ["Conflict\nVeto", "ARQA\n(std.)", "Per-Ass.\nMaj.", "Source\nMaj.", "Naive\n$q = 3$"]
eq_fa = [float(by_key[("equivocation_attack_drop_15pct", m)]["byz_equiv_false_acc_pct"]) for m in methods_b]
coh_ta_b = [float(by_key[("equivocation_attack_drop_15pct", m)]["coherent_true_acc_pct"]) for m in methods_b]

xb = np.arange(len(methods_b))
wb = 0.36
b1 = ax1.bar(xb - wb / 2, eq_fa, width=wb, color=OI["orange"], edgecolor="#2C3E50", linewidth=0.8, label="Equivocation false acc.", zorder=3)
b2 = ax1.bar(xb + wb / 2, coh_ta_b, width=wb, color=OI["green"], edgecolor="#2C3E50", linewidth=0.8, label="Coherent true acc.", zorder=3)

# Rotate bar value labels cleanly inside headroom above bars, capping axis ticks at 100
for rect, val in zip(b1, eq_fa):
    ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.0, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", rotation=90)
for rect, val in zip(b2, coh_ta_b):
    ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.0, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", rotation=90)

ax1.set_xticks(xb)
ax1.set_xticklabels(m_lbls_b, fontsize=8.6)
ax1.set_ylim(0, 146)
ax1.set_yticks([0, 25, 50, 75, 100])
ax1.set_ylabel("Acceptance Rate (%)", fontsize=9.0)
ax1.set_title("(b) Equivocation Attack (15% Dropout)", fontsize=9.5, fontweight="bold", pad=7)
style_axes(ax1, grid="major")
ax1.xaxis.grid(False)

ax1.text(
    2.0, 136.0,
    r"Explicit $C^{+}\cap C^{-}$ veto cuts FA: 97.2% $\rightarrow$ 0.0%",
    ha="center", va="center", fontsize=8.5, fontweight="bold", color=OI["blue"],
    bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=OI["blue"], lw=0.75),
)

place_panel_top_legend(ax0, ncol=3, title_above=True, fontsize=8.5, columnspacing=0.55, handlelength=1.35)
place_panel_top_legend(ax1, ncol=2, title_above=True, fontsize=8.5)

out_dir = Path(__file__).resolve().parent
overleaf_pdf = PAPER_DIR / "overleaf_package" / "fig6.pdf"
export_figure(
    fig,
    out_dir=out_dir,
    stem="fig6",
    overleaf_pdf=overleaf_pdf,
    source_csvs=[csv_path],
    preset="ieee_journal",
    dpi=600,
    notes="Multi-seed telemetry dropout, bit-flip, and Byzantine equivocation veto comparison across 5 seeds.",
)
plt.close(fig)
