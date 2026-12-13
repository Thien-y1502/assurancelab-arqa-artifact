from pathlib import Path
import csv
import sys
import numpy as np
import matplotlib.pyplot as plt

PAPER_DIR = Path(__file__).resolve().parents[2]
STUDIO_DIR = PAPER_DIR.parent / "_SHARED_Q1_STUDIO_V2"
sys.path.insert(0, str(STUDIO_DIR))

from q1_figure_kit import apply_style, style_axes, place_panel_top_legend, add_clean_lateral_callout, export_figure, OI

apply_style(preset="ieee_journal", base_font=10.0, title_font=10.4, tick_font=9.4, legend_font=9.1)

scale_csv = PAPER_DIR / "experiments" / "results" / "arqa_runtime_scaling.csv"
trace_csv = PAPER_DIR / "experiments" / "results" / "arqa_compliance_trace.csv"

with scale_csv.open("r", encoding="utf-8", newline="") as fh:
    scale_rows = list(csv.DictReader(fh))
with trace_csv.open("r", encoding="utf-8", newline="") as fh:
    trace_rows = list(csv.DictReader(fh))

fig, (ax0, ax1) = plt.subplots(
    1, 2,
    figsize=(7.45, 3.65),
    gridspec_kw={"width_ratios": [1.0, 1.15]},
    constrained_layout=True,
)

# Panel (a): Measured wall-clock latency scaling (log-log)
for (n_dom, k_ass, lbl_suf, fmt_dec, fmt_full, col, ms_d, ms_f) in [
    (5, 3, "n=5, k=3", "o-", "o--", OI["blue"], 6.0, 5.8),
    (50, 10, "n=50, k=10", "s-", "s--", OI["vermilion"], 4.4, 4.2),
]:
    sub = [r for r in scale_rows if int(r["n_domains"]) == n_dom and int(r["k_assertions"]) == k_ass]
    ns = [int(r["n_records"]) for r in sub]
    t_dec = [float(r["decision_median_ms"]) for r in sub]
    t_full = [float(r["full_hmac_median_ms"]) for r in sub]
    ax0.loglog(ns, t_dec, fmt_dec, color=col, linewidth=1.8, markersize=ms_d, label=f"Set decision ({lbl_suf})", zorder=4)
    ax0.loglog(ns, t_full, fmt_full, color=col, linewidth=1.6, markersize=ms_f, alpha=0.85, label=f"HMAC + dec. ({lbl_suf})", zorder=3)

ax0.set_xlabel("Submitted Reports per Batch $N$", fontsize=9.6)
ax0.set_ylabel("Median Wall-Clock Latency (ms)", fontsize=9.6)
ax0.set_title("(a) Measured CPU Scaling ($N = 45$ to $10^5$)", fontsize=10.1, fontweight="bold", pad=7)
style_axes(ax0, grid="major")

t_25k = float(
    next(
        r["decision_median_ms"]
        for r in scale_rows
        if int(r["n_domains"]) == 5 and int(r["k_assertions"]) == 3 and int(r["n_records"]) == 25000
    )
)
add_clean_lateral_callout(
    ax0,
    xy=(25000, t_25k * 0.78),
    xytext=(16500, 0.013),
    text=f"{t_25k:.2f} ms for 25k records\n(set intersection only)",
    color=OI["blue"],
    side="right",
    ha="center",
    shrinkB=5.0,
    fontsize=9.0,
)

# Panel (b): 720-Hour Compliance Trace Replay (FPR vs Balanced Accuracy)
t_map = {r["method"]: r for r in trace_rows}
m_order = ["ARQA_ConflictVeto", "ARQA", "PerAssertDomMaj", "GlobalDomMaj", "SourceMaj"]
m_lbls = ["Conflict\nVeto", "ARQA\n(std.)", "Per-Ass.\nMaj.", "Global\nMaj.", "Source\nMaj."]

fprs = [float(t_map[m]["fpr_pct"]) for m in m_order]
baccs = [float(t_map[m]["balanced_acc_pct"]) for m in m_order]

xt = np.arange(len(m_order))
wt = 0.36
b_fpr = ax1.bar(xt - wt / 2, fprs, width=wt, color=OI["vermilion"], edgecolor="#2C3E50", linewidth=0.8, label="False-positive rate (%)", zorder=3)
b_bacc = ax1.bar(xt + wt / 2, baccs, width=wt, color=OI["green"], edgecolor="#2C3E50", linewidth=0.8, label="Balanced accuracy (%)", zorder=3)

for rect, val in zip(b_fpr, fprs):
    ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.0, f"{val:.1f}%", ha="center", va="bottom", fontsize=9.0, fontweight="bold", rotation=90)
for rect, val in zip(b_bacc, baccs):
    ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 2.0, f"{val:.1f}%", ha="center", va="bottom", fontsize=9.0, fontweight="bold", rotation=90)

ax1.set_xticks(xt)
ax1.set_xticklabels(m_lbls, fontsize=9.1)
ax1.set_ylim(0, 138)
ax1.set_yticks([0, 25, 50, 75, 100])
ax1.set_ylabel("Trace Metric (%)", fontsize=9.6)
ax1.set_title("(b) 720-Hour Compliance Trace Replay", fontsize=10.1, fontweight="bold", pad=7)
style_axes(ax1, grid="major")
ax1.xaxis.grid(False)

place_panel_top_legend(ax0, ncol=2, title_above=True, fontsize=9.0, columnspacing=0.55, handlelength=1.3)
place_panel_top_legend(ax1, ncol=2, title_above=True, fontsize=9.0)

out_dir = Path(__file__).resolve().parent
overleaf_pdf = PAPER_DIR / "overleaf_package" / "fig6.pdf"
export_figure(
    fig,
    out_dir=out_dir,
    stem="fig6",
    overleaf_pdf=overleaf_pdf,
    source_csvs=[scale_csv, trace_csv],
    preset="ieee_journal",
    dpi=600,
    notes="Measured wall-clock latency scaling across batch sizes and 720-hour structured compliance trace replay.",
)
plt.close(fig)
