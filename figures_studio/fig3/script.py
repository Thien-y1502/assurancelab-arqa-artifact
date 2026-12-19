from pathlib import Path
import csv
import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle

PAPER_DIR = Path(__file__).resolve().parents[2]
STUDIO_DIR = PAPER_DIR.parent / "_SHARED_Q1_STUDIO_V2"
if (OUT := Path(__file__).resolve().parent).parent.joinpath("q1_figure_kit.py").is_file():
    sys.path.insert(0, str(OUT.parent))
if STUDIO_DIR.is_dir():
    sys.path.insert(0, str(STUDIO_DIR))

from q1_figure_kit import apply_style, place_top_legend, OI

apply_style(preset="ieee_journal", base_font=9.5, title_font=10.2, tick_font=9.0, legend_font=9.0)
plt.rcParams["savefig.bbox"] = "standard"

csv_path = PAPER_DIR / "experiments" / "results" / "scenario_decisions.csv"
with csv_path.open("r", encoding="utf-8", newline="") as fh:
    rows = list(csv.DictReader(fh))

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

fill_map = {"Rej.": "#FBE5D8", "Ind.": "#FDF5DC", "Aff.": "#DDF3EC"}
color_map = {
    "Rej.": "#8A3400",
    "Ind.": "#7D5600",
    "Aff.": "#104E3B",
}

methods = [r["method"] for r in rows]

fig, ax = plt.subplots(figsize=(7.16, 3.15))
fig.subplots_adjust(left=0.225, right=0.985, top=0.80, bottom=0.15)

for i, r in enumerate(rows):
    for j, (c_key, _) in enumerate(cols):
        lbl = r[c_key]
        ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1.0, 1.0, facecolor=fill_map[lbl], edgecolor="white", linewidth=1.6, zorder=1))
        ax.text(
            j, i, lbl,
            ha="center", va="center",
            fontsize=9.4, fontweight="bold",
            color=color_map[lbl], zorder=4,
        )

ax.set_xlim(-0.5, len(cols) - 0.5)
ax.set_ylim(len(rows) - 0.5, -0.5)
ax.add_patch(Rectangle((-0.46, -0.46), len(cols) - 0.08, 0.92, fill=False, edgecolor=OI["blue"], linewidth=1.8, zorder=6))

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
place_top_legend(fig, handles=legend_handles, labels=[h.get_label() for h in legend_handles], ncol=2, frameon=False, fontsize=8.8, columnspacing=1.5, top_margin=0.81)

out_dir = Path(__file__).resolve().parent
for tgt in (
    out_dir / "fig3.pdf",
    PAPER_DIR / "paper" / "fig3.pdf",
):
    tgt.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(tgt, format="pdf", bbox_inches=None)
fig.savefig(out_dir / "fig3.svg", format="svg", bbox_inches=None)
plt.close(fig)
print("Regenerated 14_ARQA fig3.pdf (7.16 x 3.15 in)")
