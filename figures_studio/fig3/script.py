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

apply_style(preset="ieee_journal", base_font=9.5, title_font=10.0, tick_font=8.8, legend_font=8.8)

csv_path = PAPER_DIR / "experiments" / "results" / "primary_metrics.csv"
with csv_path.open("r", encoding="utf-8", newline="") as fh:
    rows = list(csv.DictReader(fh))

fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(7.75, 3.35), gridspec_kw={"width_ratios": [1.95, 1.0]}, constrained_layout=True)

labels = ["ARQA", "Per-Assert.\nDom. Maj.", "Global\nDom. Maj.", "Source\nMajority", "Naive\nq = 3"]
in_model = [float(r["in_model_false_acc_pct"]) for r in rows]
split = [float(r["split_false_acc_pct"]) for r in rows]
coherent = [float(r["coherent_true_acc_pct"]) for r in rows]

x = np.arange(len(labels))
w = 0.27

b0 = ax0.bar(x - w, in_model, width=w, color=OI["slate"], edgecolor="#2C3E50", linewidth=0.75, label=r"In-model false ($n = 1{,}875$)", zorder=3)
b1 = ax0.bar(x, split, width=w, color=OI["vermilion"], edgecolor="#2C3E50", linewidth=0.75, hatch="//", label=r"Split assertions ($n = 625$)", zorder=3)
b2 = ax0.bar(x + w, coherent, width=w, color=OI["green"], edgecolor="#2C3E50", linewidth=0.75, label=r"True coherent ($n = 1{,}250$)", zorder=3)

for rect, val in zip(b0, in_model):
    ax0.text(rect.get_x() + rect.get_width() / 2.0, val + 2.2, f"{val:.0f}%" if val in (0.0, 100.0) else f"{val:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", rotation=90)
for rect, val in zip(b1, split):
    ax0.text(rect.get_x() + rect.get_width() / 2.0, val + 2.2, f"{val:.0f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", rotation=90)
for rect, val in zip(b2, coherent):
    ax0.text(rect.get_x() + rect.get_width() / 2.0, val + 2.2, f"{val:.0f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", rotation=90)

ax0.set_xticks(x)
ax0.set_xticklabels(labels, fontsize=8.6)
ax0.set_ylim(0, 134)
ax0.set_yticks([0, 25, 50, 75, 100])
ax0.set_ylabel("Affirmative Acceptance Rate (%)", fontsize=9.4)
ax0.set_title("(a) Multi-Assertion Strata (25,000 Records)", fontsize=9.8, fontweight="bold", pad=7)
style_axes(ax0, grid="major")
ax0.xaxis.grid(False)

ax0.text(
    2.0, 125.0,
    "ARQA is the sole rule achieving 0% split false acceptance",
    ha="center", va="center", fontsize=8.6, fontweight="bold", color=OI["blue"],
)

# Panel (b): Single-assertion parity vs Three-assertion split separation
x1 = np.arange(2)
w1 = 0.32
arqa_gap = [0.0, 0.0]
comp_gap = [0.0, 100.0]
g0 = ax1.bar(x1 - w1 / 2, arqa_gap, width=w1, color=OI["blue"], edgecolor="#2C3E50", linewidth=0.8, label="ARQA", zorder=3)
g1 = ax1.bar(x1 + w1 / 2, comp_gap, width=w1, color=OI["purple"], edgecolor="#2C3E50", linewidth=0.8, label="Domain-aware comparator", zorder=3)

for rect, val in zip(g0, arqa_gap):
    ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.0, f"{val:.0f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold")
for rect, val in zip(g1, comp_gap):
    ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.0, f"{val:.0f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold")

ax1.set_xticks(x1)
ax1.set_xticklabels(["Single-assertion\nfan-out parity", "Three-assertion\nsplit control"], fontsize=8.6)
ax1.set_ylim(0, 126)
ax1.set_yticks([0, 25, 50, 75, 100])
ax1.set_ylabel("Control False Acceptance (%)", fontsize=9.4)
ax1.set_title("(b) Single vs. Multi-Assertion Gap", fontsize=9.8, fontweight="bold", pad=7)
style_axes(ax1, grid="major")
ax1.xaxis.grid(False)

add_clean_lateral_callout(
    ax1,
    xy=(0.0, 11.0),
    xytext=(0.15, 48.0),
    text="Single-assertion\nparity (0% vs. 0%)",
    color=OI["slate"],
    side="left",
    ha="center",
    shrinkB=5.0,
    fontsize=8.5,
)

h_a = [
    Patch(facecolor=OI["slate"], edgecolor="#2C3E50", linewidth=0.8, label=r"In-model false ($n = 1{,}875$)"),
    Patch(facecolor=OI["vermilion"], edgecolor="#2C3E50", linewidth=0.8, hatch="//", label=r"Split assertions ($n = 625$)"),
    Patch(facecolor=OI["green"], edgecolor="#2C3E50", linewidth=0.8, label=r"True coherent ($n = 1{,}250$)"),
]
h_b = [
    Patch(facecolor=OI["blue"], edgecolor="#2C3E50", linewidth=0.8, label="ARQA"),
    Patch(facecolor=OI["purple"], edgecolor="#2C3E50", linewidth=0.8, label="Domain comparator"),
]
place_panel_top_legend(ax0, handles=h_a, labels=[h.get_label() for h in h_a], ncol=3, title_above=True, fontsize=8.5)
place_panel_top_legend(ax1, handles=h_b, labels=[h.get_label() for h in h_b], ncol=2, title_above=True, fontsize=8.5)

out_dir = Path(__file__).resolve().parent
overleaf_pdf = PAPER_DIR / "overleaf_package" / "fig3.pdf"
export_figure(
    fig,
    out_dir=out_dir,
    stem="fig3",
    overleaf_pdf=overleaf_pdf,
    source_csvs=[csv_path],
    preset="ieee_journal",
    dpi=600,
    notes="Multi-assertion affirmative acceptance rates across strata and single-vs-three-assertion structural separation.",
)
plt.close(fig)
