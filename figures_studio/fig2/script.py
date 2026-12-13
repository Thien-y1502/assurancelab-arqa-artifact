from pathlib import Path
import csv
import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch, Rectangle

PAPER_DIR = Path(__file__).resolve().parents[2]
STUDIO_DIR = PAPER_DIR.parent / "_SHARED_Q1_STUDIO_V2"
sys.path.insert(0, str(STUDIO_DIR))

from q1_figure_kit import apply_style, style_axes, place_panel_top_legend, export_figure, OI

apply_style(preset="ieee_journal", base_font=10.0, title_font=10.4, tick_font=9.4, legend_font=9.2)

split_csv = PAPER_DIR / "experiments" / "results" / "topologies_and_split.csv"
prim_csv = PAPER_DIR / "experiments" / "results" / "primary_metrics_reconciled.csv"

with split_csv.open("r", encoding="utf-8", newline="") as fh:
    split_rows = list(csv.DictReader(fh))
with prim_csv.open("r", encoding="utf-8", newline="") as fh:
    prim_rows = list(csv.DictReader(fh))

domains = [r["domain"] for r in split_rows]

fig, (ax0, ax1) = plt.subplots(
    1, 2,
    figsize=(7.45, 3.55),
    gridspec_kw={"width_ratios": [1.0, 1.55]},
    constrained_layout=True,
)

# Panel (a): Split-assertion support matrix
mat = np.array([
    [int(r["split_availability"]) for r in split_rows],
    [int(r["split_backup"]) for r in split_rows],
    [int(r["split_access"]) for r in split_rows],
], dtype=float)
cmap = ListedColormap(["#F3F5F7", "#DDF3EC"])
ax0.imshow(mat, cmap=cmap, vmin=0.0, vmax=1.0, aspect="auto")

assert_names = ["Availability", "Backup", "Access"]
for ri in range(3):
    for ci in range(len(domains)):
        v = int(mat[ri, ci])
        lbl = "+" if v == 1 else "\u2014"
        col = "#104E3B" if v == 1 else "#6B7280"
        ax0.text(ci, ri, lbl, ha="center", va="center", fontsize=10.5, fontweight="bold" if v == 1 else "normal", color=col)
        ax0.add_patch(Rectangle((ci - 0.5, ri - 0.5), 1.0, 1.0, fill=False, edgecolor="white", linewidth=1.6))

ax0.add_patch(Rectangle((-0.46, -0.46), 0.92, 2.92, fill=False, edgecolor=OI["blue"], linewidth=1.8, zorder=6))
ax0.set_xticks(range(len(domains)))
ax0.set_xticklabels(domains, fontsize=9.4, fontweight="bold")
ax0.set_yticks(range(3))
ax0.set_yticklabels(assert_names, fontsize=9.4, fontweight="bold")
ax0.set_title(r"(a) Split Support ($|C^+| = 1 < 3$)", fontsize=10.2, fontweight="bold", pad=7)
ax0.tick_params(length=0)
for spine in ax0.spines.values():
    spine.set_visible(True)
    spine.set_edgecolor("#4D4D4D")
    spine.set_linewidth(0.8)

# Panel (b): Core multi-assertion strata affirmative acceptance rates
labels = ["ARQA", "Per-Assert.\nDom. Maj.", "Global\nDom. Maj.", "Source\nMajority", "Naive\n$q = 3$"]
in_model = [float(r["in_model_false_acc_pct"]) for r in prim_rows]
split_fa = [float(r["split_false_acc_pct"]) for r in prim_rows]
comp_k1 = [float(r["comp_key_f1_fanout_fa_pct"]) for r in prim_rows]
coherent = [float(r["coherent_true_acc_pct"]) for r in prim_rows]

x = np.arange(len(labels))
w = 0.20

b0 = ax1.bar(x - 1.5 * w, in_model, width=w, color=OI["slate"], edgecolor="#2C3E50", linewidth=0.7, label=r"In-model false ($n = 1{,}875$)", zorder=3)
b1 = ax1.bar(x - 0.5 * w, split_fa, width=w, color=OI["vermilion"], edgecolor="#2C3E50", linewidth=0.7, hatch="//", label=r"Split false ($n = 625$)", zorder=3)
b2 = ax1.bar(x + 0.5 * w, comp_k1, width=w, color=OI["gold"], edgecolor="#2C3E50", linewidth=0.7, hatch="..", label=r"Comp. key $f = 1$ FA", zorder=3)
b3 = ax1.bar(x + 1.5 * w, coherent, width=w, color=OI["green"], edgecolor="#2C3E50", linewidth=0.7, label=r"True & tamper TA", zorder=3)

for bars in (b0, b1, b2, b3):
    for rect in bars:
        val = rect.get_height()
        txt = f"{val:.0f}%" if val in (0.0, 100.0) else f"{val:.1f}%"
        ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.0, txt, ha="center", va="bottom", fontsize=9.0, fontweight="bold", rotation=90)

ax1.set_xticks(x)
ax1.set_xticklabels(labels, fontsize=9.2)
ax1.set_ylim(0, 142)
ax1.set_yticks([0, 25, 50, 75, 100])
ax1.set_ylabel("Affirmative Rate (%)", fontsize=9.8)
ax1.set_title("(b) Core Benchmark Acceptance (25,000 Rows)", fontsize=10.2, fontweight="bold", pad=7)
style_axes(ax1, grid="major")
ax1.xaxis.grid(False)

ax1.text(
    2.02, 132.5,
    "ARQA alone achieves 0% across all three false-acceptance strata",
    ha="center", va="center", fontsize=8.8, fontweight="bold", color=OI["blue"],
)

h_a = [
    Patch(facecolor="#DDF3EC", edgecolor="#104E3B", linewidth=0.9, label="+ Positive domain support"),
    Patch(facecolor="none", edgecolor=OI["blue"], linewidth=1.6, label=r"Common domain $D_0$"),
]
place_panel_top_legend(ax0, handles=h_a, labels=[h.get_label() for h in h_a], ncol=1, title_above=True, fontsize=9.1)
place_panel_top_legend(ax1, ncol=2, title_above=True, fontsize=9.1, columnspacing=0.85, handlelength=1.3)

out_dir = Path(__file__).resolve().parent
overleaf_pdf = PAPER_DIR / "overleaf_package" / "fig2.pdf"
export_figure(
    fig,
    out_dir=out_dir,
    stem="fig2",
    overleaf_pdf=overleaf_pdf,
    source_csvs=[split_csv, prim_csv],
    preset="ieee_journal",
    dpi=600,
    notes="Split-assertion support grammar and core multi-assertion acceptance rates across strata.",
)
plt.close(fig)
