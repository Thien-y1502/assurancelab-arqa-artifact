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

from q1_figure_kit import apply_style, style_axes, place_panel_top_legend, add_clean_lateral_callout, export_figure, OI

apply_style(preset="ieee_journal", base_font=9.5, title_font=10.0, tick_font=9.0, legend_font=9.0)

csv_path = PAPER_DIR / "experiments" / "results" / "topologies_and_split.csv"
with csv_path.open("r", encoding="utf-8", newline="") as fh:
    rows = list(csv.DictReader(fh))

domains = [r["domain"] for r in rows]
bal = [int(r["balanced_sources"]) for r in rows]
fan = [int(r["fanout_sources"]) for r in rows]

fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(7.55, 3.25), gridspec_kw={"width_ratios": [1.05, 1.15]}, constrained_layout=True)

# Panel (a): Sources per domain (Balanced vs Fan-out)
x = np.arange(len(domains))
w = 0.36
b0 = ax0.bar(x - w / 2, bal, width=w, color=OI["blue"], edgecolor="#2C3E50", linewidth=0.8, label="Balanced (3,3,3,3,3)", zorder=3)
b1 = ax0.bar(x + w / 2, fan, width=w, color=OI["vermilion"], edgecolor="#2C3E50", linewidth=0.8, label="Fan-out (20,1,1,1,1)", zorder=3)

for rect, val in zip(b0, bal):
    ax0.text(rect.get_x() + rect.get_width() / 2.0, val + 0.45, str(val), ha="center", va="bottom", fontsize=8.8, fontweight="bold")
for rect, val in zip(b1, fan):
    ax0.text(rect.get_x() + rect.get_width() / 2.0, val + 0.45, str(val), ha="center", va="bottom", fontsize=8.8, fontweight="bold")

ax0.set_xticks(x)
ax0.set_xticklabels(domains, fontsize=9.2, fontweight="bold")
ax0.set_ylim(0, 24.5)
ax0.set_ylabel("Sources per Domain", fontsize=9.4)
ax0.set_title("(a) Recorded Collection Topologies", fontsize=9.8, fontweight="bold", pad=7)
style_axes(ax0, grid="major")
ax0.xaxis.grid(False)

add_clean_lateral_callout(
    ax0,
    xy=(w / 2 + 0.19, 16.5),
    xytext=(1.05, 16.5),
    text="20 correlated sources\nin single domain $D_0$",
    color=OI["vermilion"],
    side="right",
    shrinkB=5.0,
    fontsize=8.6,
)

# Panel (b): Split-assertion support matrix
mat = np.array([
    [int(r["split_availability"]) for r in rows],
    [int(r["split_backup"]) for r in rows],
    [int(r["split_access"]) for r in rows],
], dtype=float)
cmap = ListedColormap(["#F3F5F7", "#DDF3EC"])
ax1.imshow(mat, cmap=cmap, vmin=0.0, vmax=1.0, aspect="auto")

assert_names = ["Availability", "Backup", "Access"]
for ri in range(3):
    for ci in range(len(domains)):
        v = int(mat[ri, ci])
        lbl = "+" if v == 1 else "\u2014"
        col = "#104E3B" if v == 1 else "#6B7280"
        ax1.text(ci, ri, lbl, ha="center", va="center", fontsize=10.5, fontweight="bold" if v == 1 else "normal", color=col)
        ax1.add_patch(Rectangle((ci - 0.5, ri - 0.5), 1.0, 1.0, fill=False, edgecolor="white", linewidth=1.6))

# Highlight D0 column as sole common intersection
ax1.add_patch(Rectangle((-0.46, -0.46), 0.92, 2.92, fill=False, edgecolor=OI["blue"], linewidth=1.8, zorder=6))

ax1.set_xticks(range(len(domains)))
ax1.set_xticklabels(domains, fontsize=9.2, fontweight="bold")
ax1.set_yticks(range(3))
ax1.set_yticklabels(assert_names, fontsize=9.2, fontweight="bold")
ax1.set_title(r"(b) Split Support Pattern ($|C^+| = 1 < 3$)", fontsize=9.8, fontweight="bold", pad=7)
ax1.tick_params(length=0)
for spine in ax1.spines.values():
    spine.set_visible(True)
    spine.set_edgecolor("#4D4D4D")
    spine.set_linewidth(0.8)

h_a = [
    Patch(facecolor=OI["blue"], edgecolor="#2C3E50", linewidth=0.8, label="Balanced (15 sources; 45 rec.)"),
    Patch(facecolor=OI["vermilion"], edgecolor="#2C3E50", linewidth=0.8, label="Fan-out (24 sources; 72 rec.)"),
]
h_b = [
    Patch(facecolor="#DDF3EC", edgecolor="#104E3B", linewidth=0.9, label="+ Positive domain support"),
    Patch(facecolor="none", edgecolor=OI["blue"], linewidth=1.6, label=r"Common domain $D_0$"),
]
place_panel_top_legend(ax0, handles=h_a, labels=[h.get_label() for h in h_a], ncol=1, title_above=True, fontsize=8.5)
place_panel_top_legend(ax1, handles=h_b, labels=[h.get_label() for h in h_b], ncol=1, title_above=True, fontsize=8.5)

out_dir = Path(__file__).resolve().parent
overleaf_pdf = PAPER_DIR / "overleaf_package" / "fig2.pdf"
export_figure(
    fig,
    out_dir=out_dir,
    stem="fig2",
    overleaf_pdf=overleaf_pdf,
    source_csvs=[csv_path],
    preset="ieee_journal",
    dpi=600,
    notes="Collection topologies (Balanced vs Fan-out) and three-assertion split-support pattern.",
)
plt.close(fig)
