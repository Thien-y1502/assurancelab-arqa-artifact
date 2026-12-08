from pathlib import Path
import csv
import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

PAPER_DIR = Path(__file__).resolve().parents[2]
STUDIO_DIR = PAPER_DIR.parent / "_SHARED_Q1_STUDIO_V2"
sys.path.insert(0, str(STUDIO_DIR))

from q1_figure_kit import apply_style, style_axes, export_figure, ortho_callout, OI

apply_style(preset="ieee_journal", base_font=9.5, title_font=10.0, tick_font=8.8, legend_font=8.8)

csv_path = PAPER_DIR / "experiments" / "results" / "integrity_and_wilson.csv"
with csv_path.open("r", encoding="utf-8", newline="") as fh:
    rows = list(csv.DictReader(fh))

rec_rows = [r for r in rows if r["accepted_records"]]
wil_rows = [r for r in rows if r["rate_pct"]]

fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(7.45, 3.15), gridspec_kw={"width_ratios": [1.0, 1.35]})
fig.subplots_adjust(left=0.085, right=0.77, top=0.81, bottom=0.21, wspace=0.68)

# Panel (a): Integrity filter counts per episode
s_labels = ["Coherent\nbalanced", "Coherent\nfan-out", "Tamper\nfan-out"]
acc = np.array([int(r["accepted_records"]) for r in rec_rows])
inv = np.array([int(r["invalid_records"]) for r in rec_rows])
x = np.arange(len(s_labels))

b0 = ax0.bar(x, acc, width=0.52, color=OI["blue"], edgecolor="#2C3E50", linewidth=0.8, label="Admitted records", zorder=3)
b1 = ax0.bar(x, inv, bottom=acc, width=0.52, color=OI["vermilion"], edgecolor="#2C3E50", linewidth=0.8, label="Rejected invalid HMAC", zorder=3)

for idx in range(len(x)):
    ax0.text(x[idx], acc[idx] + inv[idx] + 2.0, f"{acc[idx]}/{inv[idx]}", ha="center", va="bottom", fontsize=8.8, fontweight="bold")

ax0.set_xticks(x)
ax0.set_xticklabels(s_labels, fontsize=8.8)
ax0.set_ylim(0, 118)
ax0.set_ylabel("Records per Episode (Admitted / Rejected)", fontsize=9.0)
ax0.set_title("(a) Record Admission Filter", fontsize=9.8, fontweight="bold", pad=7)
style_axes(ax0, grid="major")
ax0.xaxis.grid(False)

ortho_callout(
    ax0,
    "1 invalid HMAC dropped;\n71 valid retain Aff.",
    xy=(2.0, 82.0),
    xytext=(0.75, 102.0),
    color=OI["vermilion"],
    mode="hv",
    fontsize=8.6,
)

# Panel (b): ARQA descriptive Wilson 95% intervals
y = np.arange(len(wil_rows))[::-1]
w_labels = ["In-model\nfalse acc.", "Split false\nacceptance", "Coherent true\nacceptance", "Two-domain\nnon-acc."]
rates = [float(r["rate_pct"]) for r in wil_rows]
los = [float(r["wilson_low_pct"]) for r in wil_rows]
his = [float(r["wilson_high_pct"]) for r in wil_rows]

for idx, (yi, rate, lo, hi, r) in enumerate(zip(y, rates, los, his, wil_rows)):
    col = OI["green"] if rate > 50 else OI["blue"]
    ax1.errorbar(
        rate, yi,
        xerr=[[rate - lo], [hi - rate]],
        fmt="o", color=col, ecolor=col,
        markersize=5.6, elinewidth=1.6, capsize=4.0, capthick=1.4,
        zorder=4,
    )
    ax1.text(
        106.0, yi,
        f"{r['numerator']}/{r['denominator']}  [{lo:.3f}, {hi:.3f}]%",
        ha="left", va="center", fontsize=8.6, color="#1F1F1F", clip_on=False,
    )

ax1.text(106.0, len(wil_rows) - 0.35, "Count   [95% Wilson CI]", ha="left", va="bottom", fontsize=8.8, fontweight="bold", color="#2C3E50", clip_on=False)
ax1.set_yticks(y)
ax1.set_yticklabels(w_labels, fontsize=8.8)
ax1.set_xlim(-6, 106)
ax1.set_ylim(-0.6, len(wil_rows) - 0.4)
ax1.set_xlabel("Observed ARQA Stratum Rate (%)", fontsize=9.2)
ax1.set_title("(b) ARQA Boundary Intervals", fontsize=9.8, fontweight="bold", pad=7)
style_axes(ax1, grid="major")
ax1.yaxis.grid(False)

handles = [
    Patch(facecolor=OI["blue"], edgecolor="#2C3E50", linewidth=0.8, label="Admitted valid HMAC records"),
    Patch(facecolor=OI["vermilion"], edgecolor="#2C3E50", linewidth=0.8, label="Rejected tampered record (Tamper mode)"),
]
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.45, 0.975), ncol=2, frameon=False, fontsize=8.8)

out_dir = Path(__file__).resolve().parent
overleaf_pdf = PAPER_DIR / "overleaf_package" / "fig5.pdf"
export_figure(
    fig,
    out_dir=out_dir,
    stem="fig5",
    overleaf_pdf=overleaf_pdf,
    source_csvs=[csv_path],
    preset="ieee_journal",
    dpi=600,
    notes="Integrity filter admission counts and ARQA conditional Wilson boundary intervals.",
)
plt.close(fig)
