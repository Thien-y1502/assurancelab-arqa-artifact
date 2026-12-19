from pathlib import Path
import csv
import sys
import numpy as np
import matplotlib.pyplot as plt

PAPER_DIR = Path(__file__).resolve().parents[2]
STUDIO_DIR = PAPER_DIR.parent / "_SHARED_Q1_STUDIO_V2"
if (Path(__file__).resolve().parents[1] / "q1_figure_kit.py").is_file():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
if STUDIO_DIR.is_dir():
    sys.path.insert(0, str(STUDIO_DIR))

from q1_figure_kit import apply_style, style_axes, place_panel_top_legend, OI

apply_style(preset="ieee_journal", base_font=10.0, title_font=10.4, tick_font=9.4, legend_font=9.1)
plt.rcParams["savefig.bbox"] = "standard"

spec_csv = PAPER_DIR / "experiments" / "results" / "arqa_specialization_tiers.csv"
sybil_csv = PAPER_DIR / "experiments" / "results" / "arqa_keybind_sybil.csv"

for p in (spec_csv, sybil_csv):
    if not p.exists():
        raise FileNotFoundError(f"Missing required CSV: {p}")
with spec_csv.open("r", encoding="utf-8", newline="") as fh:
    spec_rows = list(csv.DictReader(fh))
with sybil_csv.open("r", encoding="utf-8", newline="") as fh:
    sybil_rows = list(csv.DictReader(fh))
if not spec_rows or not sybil_rows:
    raise ValueError("Empty CSV input for 27_J41 fig4")

spec_map = {(r["scenario"], r["policy"]): r for r in spec_rows}
syb_map = {(r["experiment"], r["param"], r["method"]): r for r in sybil_rows}

fig, (ax0, ax1) = plt.subplots(
    1, 2,
    figsize=(7.16, 3.55),
    gridspec_kw={"width_ratios": [1.08, 1.0]},
    constrained_layout=True,
)

# Panel (a): Specialization False-Rejection Rate vs generalist count (n=6, q=3, 10% dropout)
sc_list = ["spec_0_gen_valid", "spec_1_gen_valid", "spec_2_gen_valid", "spec_3_gen_valid"]
x = np.arange(len(sc_list))
x_lbls = ["0 gen.\n(pure spec.)", "1 gen.\n+ 5 spec.", "2 gen.\n+ 4 spec.", "3 gen.\n+ 3 spec."]

pol_styles = [
    ("StrictARQA", "Strict ARQA", "o-", OI["blue"]),
    ("OverlapTiered_c2", "Overlap-Tiered ($c=2$)", "s--", OI["purple"]),
    ("RoleScoped_c1", "Role-Scoped ($c=1$)", "^-", OI["green"]),
    ("PerAssertDomMaj", "Per-Assert. Maj.", "d:", OI["vermilion"]),
]

for pol_key, pol_lbl, fmt, col in pol_styles:
    vals = [float(spec_map[(sc, pol_key)]["false_rejection_rate_pct"]) for sc in sc_list]
    cis = [float(spec_map[(sc, pol_key)]["aff_ci95_half_pct"]) for sc in sc_list]
    ax0.errorbar(x, vals, yerr=cis, fmt=fmt, color=col, linewidth=1.75, markersize=5.4, capsize=3.2, label=pol_lbl, zorder=4)

ax0.set_xticks(x)
ax0.set_xticklabels(x_lbls, fontsize=9.2)
ax0.set_xlim(-0.28, 3.24)
ax0.set_ylim(-6, 128)
ax0.set_yticks([0, 25, 50, 75, 100])
ax0.set_ylabel("False-Rejection Rate (% \u00b1 95% t-CI)", fontsize=9.6)
ax0.set_title("(a) Specialized-Domain False Rejection", fontsize=10.1, fontweight="bold", pad=7)
style_axes(ax0, grid="major")
ax0.xaxis.grid(False)

ax0.text(
    1.56, 117.5,
    "Role-Scoped ($c=1$): 0.24% FRR (1 gen.) & 0.0% spoof FAR",
    ha="center", va="center", fontsize=8.4, fontweight="bold", color=OI["green"],
    bbox=dict(boxstyle="round,pad=0.30", facecolor="white", edgecolor=OI["green"], lw=0.9),
    zorder=6,
)

# Panel (b): Sybil label-splitting (1 physical principal -> s labels in 1..5)
s_vals = [1, 2, 3, 4, 5]
xs = np.array(s_vals)
dom_only_ver = [float(syb_map[("sybil_split_verified_g", f"s={s}", "ARQA_DomainOnly")]["false_acc_pct"]) for s in s_vals]
grp_ver = [float(syb_map[("sybil_split_verified_g", f"s={s}", "ARQA_GroupCollapse")]["false_acc_pct"]) for s in s_vals]
grp_spoof = [float(syb_map[("sybil_split_spoofed_g", f"s={s}", "ARQA_GroupCollapse")]["false_acc_pct"]) for s in s_vals]

ax1.plot(xs, dom_only_ver, "s--", color=OI["vermilion"], linewidth=1.8, markersize=5.6, label="ARQA (domain label $d$)", zorder=4)
ax1.plot(xs, grp_spoof, "^:", color=OI["gold"], linewidth=1.8, markersize=5.8, label="ARQA + $g$ (spoofed $g$)", zorder=4)
ax1.plot(xs, grp_ver, "o-", color=OI["blue"], linewidth=2.0, markersize=5.6, label="ARQA + $g$ (verified $g$)", zorder=5)

ax1.axvline(3.0, color=OI["slate"], linestyle="--", linewidth=1.0, alpha=0.75, zorder=2)
ax1.text(
    3.12, 41.5, "$s = q = 3$\nthreshold",
    fontsize=9.1, color=OI["slate"], fontweight="bold", ha="left", va="center",
    bbox=dict(facecolor="white", alpha=1.0, edgecolor="none", pad=1.5),
    zorder=6,
)

ax1.set_xticks(s_vals)
ax1.set_xticklabels([str(s) for s in s_vals], fontsize=9.4)
ax1.set_xlabel("Sybil Labels $s$ from One Physical Principal", fontsize=9.6)
ax1.set_ylim(-6, 114)
ax1.set_yticks([0, 25, 50, 75, 100])
ax1.set_ylabel("Sybil False Acceptance (%)", fontsize=9.6)
ax1.set_title("(b) Sybil Splitting & Group-Root Boundary", fontsize=10.1, fontweight="bold", pad=7)
style_axes(ax1, grid="major")
ax1.xaxis.grid(False)

place_panel_top_legend(ax0, ncol=2, title_above=True, fontsize=9.0, columnspacing=0.65, handlelength=1.35)
place_panel_top_legend(ax1, ncol=2, title_above=True, fontsize=8.8, columnspacing=1.15, handlelength=1.30, handletextpad=0.45)

out_dir = Path(__file__).resolve().parent
for tgt in (
    out_dir / "fig4.pdf",
    PAPER_DIR / "paper" / "fig4.pdf",
):
    tgt.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(tgt, format="pdf", bbox_inches=None)
fig.savefig(out_dir / "fig4.svg", format="svg", bbox_inches=None)
plt.close(fig)
print("Regenerated 14_ARQA fig4.pdf (7.16 x 3.55 in)")
