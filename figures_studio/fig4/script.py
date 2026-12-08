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

from q1_figure_kit import apply_style, export_figure, OI

apply_style(preset="ieee_journal", base_font=9.5, title_font=10.2, tick_font=9.0, legend_font=9.0)

csv_path = PAPER_DIR / "experiments" / "results" / "scenario_decisions.csv"
with csv_path.open("r", encoding="utf-8", newline="") as fh:
    rows = list(csv.DictReader(fh))

cols = [
    ("one_dom_bal", "1-dom.\nbalanced"),
    ("one_dom_fan", "1-dom.\nfan-out"),
    ("split_assert", "Split\nassert."),
    ("two_dom_ctrl", "2-dom.\ncontrol"),
    ("missing_assert", "Missing\nassert."),
    ("tamper_fan", "Tamper\nfan-out"),
    ("true_bal", "True\nbalanced"),
    ("true_fan", "True\nfan-out"),
]

code_map = {"Rej.": 0, "Ind.": 1, "Aff.": 2}
color_map = {
    "Rej.": "#8A3400",
    "Ind.": "#7D5600",
    "Aff.": "#104E3B",
}

mat = np.array([[code_map[r[c]] for c, _ in cols] for r in rows], dtype=float)
methods = [r["method"] for r in rows]

# Colorblind-safe Okabe-Ito soft tints: Rejected (vermilion tint), Indeterminate (gold tint), Affirmative (teal tint)
cmap = ListedColormap(["#FBE5D8", "#FDF5DC", "#DDF3EC"])

fig, ax = plt.subplots(figsize=(7.45, 3.45))
fig.subplots_adjust(left=0.23, right=0.985, top=0.80, bottom=0.22)

ax.imshow(mat, cmap=cmap, vmin=0.0, vmax=2.0, aspect="auto")

for i, r in enumerate(rows):
    for j, (c_key, _) in enumerate(cols):
        lbl = r[c_key]
        ax.text(
            j, i, lbl,
            ha="center", va="center",
            fontsize=9.4, fontweight="bold",
            color=color_map[lbl],
        )
        ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1.0, 1.0, fill=False, edgecolor="white", linewidth=1.6))

# Highlight ARQA row
ax.add_patch(Rectangle((-0.49, -0.49), len(cols) - 0.02, 0.98, fill=False, edgecolor=OI["blue"], linewidth=1.8))

ax.set_xticks(range(len(cols)))
ax.set_xticklabels([c_lbl for _, c_lbl in cols], fontsize=8.8)
ax.set_yticks(range(len(methods)))
ax.set_yticklabels(methods, fontsize=9.0, fontweight="bold")
ax.tick_params(length=0)
for spine in ax.spines.values():
    spine.set_visible(True)
    spine.set_edgecolor("#4D4D4D")
    spine.set_linewidth(0.8)

legend_handles = [
    Patch(facecolor="#DDF3EC", edgecolor="#104E3B", linewidth=0.9, label="Aff. = Affirmative quorum"),
    Patch(facecolor="#FBE5D8", edgecolor="#8A3400", linewidth=0.9, label="Rej. = Rejected quorum"),
    Patch(facecolor="#FDF5DC", edgecolor="#7D5600", linewidth=0.9, label="Ind. = Indeterminate quorum"),
    Patch(facecolor="none", edgecolor=OI["blue"], linewidth=1.6, label="ARQA common-domain rule"),
]
fig.legend(handles=legend_handles, loc="upper center", bbox_to_anchor=(0.60, 0.975), ncol=2, frameon=False, fontsize=8.8, columnspacing=1.5)

fig.text(
    0.60, 0.025,
    "Each cell summarizes 625 identical paired episodes across 5 random-seed blocks (25,000 total evaluations).",
    ha="center", va="bottom", fontsize=8.6, color="#4A4A4A",
)

out_dir = Path(__file__).resolve().parent
overleaf_pdf = PAPER_DIR / "overleaf_package" / "fig4.pdf"
export_figure(
    fig,
    out_dir=out_dir,
    stem="fig4",
    overleaf_pdf=overleaf_pdf,
    source_csvs=[csv_path],
    preset="ieee_journal",
    dpi=600,
    notes="Observed terminal appraisal states across eight evidence modes and five decision rules.",
)
plt.close(fig)
