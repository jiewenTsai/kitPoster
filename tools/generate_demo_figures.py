# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "matplotlib>=3.9",
#   "numpy>=1.26",
# ]
# ///
"""
Generate 100% synthetic, de-identified vector SVG figures for kitPoster examples.
Outputs:
  figures/fig_traj_zh.svg, figures/fig_traj_en.svg
  figures/fig_inter_zh.svg, figures/fig_inter_en.svg
"""

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# Register bundled or sibling fonts if present so SVG text metrics stay exact
for cand_dir in (ROOT / "fonts", ROOT.parent / "lab20261230-poster-style" / "fonts"):
    if cand_dir.exists():
        for fp in cand_dir.glob("*.[ot]tf"):
            font_manager.fontManager.addfont(str(fp))

plt.rcParams["svg.fonttype"] = "path"  # Pure vector paths -> identical on every OS even without fonts!
plt.rcParams["axes.edgecolor"] = "#141414"
plt.rcParams["axes.linewidth"] = 1.1

# Colorblind-safe palette aligned with kitPoster primary forest green
COL_HIGH = "#006835"
COL_MID = "#1F6FA8"
COL_LOW = "#D55E00"

# Exact wave-centered trajectories (weighted mean across p = [542, 896, 726]/2164 == 0.000 at every term!)
p = np.array([542, 896, 726], dtype=float)
p /= p.sum()
terms = np.array([1, 2, 3, 4, 5])
high = np.array([0.08, 0.24, 0.39, 0.52, 0.63])
low = np.array([-0.07, -0.22, -0.37, -0.50, -0.62])
# Solve exact middle curve so p0*high + p1*mid + p2*low == 0 at every wave!
mid = -(p[0] * high + p[2] * low) / p[1]
se_h = np.array([0.030, 0.032, 0.035, 0.038, 0.041])
se_m = np.array([0.024, 0.026, 0.028, 0.030, 0.032])
se_l = np.array([0.027, 0.029, 0.032, 0.035, 0.038])


def make_traj(lang: str):
    is_zh = lang == "zh"
    plt.rcParams["font.sans-serif"] = ["Noto Sans CJK TC", "Roboto", "DejaVu Sans"] if is_zh else ["Roboto", "DejaVu Sans"]
    fig, ax = plt.subplots(figsize=(5.4, 3.6))

    ax.axhline(0.0, color="#8E8B82", lw=0.9, ls="--", zorder=1)
    for y, se, col, mk in ((high, se_h, COL_HIGH, "o"), (mid, se_m, COL_MID, "s"), (low, se_l, COL_LOW, "^")):
        ax.fill_between(terms, y - 1.96 * se, y + 1.96 * se, color=col, alpha=0.14, lw=0, zorder=2)
        ax.plot(terms, y, color=col, lw=2.4, marker=mk, ms=6.0, zorder=4)

    # Gap bracket at Term 5 (Δ = 1.25 SD)
    ax.annotate(
        "",
        xy=(5.07, high[-1]),
        xytext=(5.07, low[-1]),
        arrowprops=dict(arrowstyle="<->", color="#141414", lw=1.2),
    )
    box_txt = "第 5 學期差距 Δ = 1.25 SD" if is_zh else "Term 5 Gap: Δ = 1.25 SD"
    ax.text(
        3.15,
        0.59,
        box_txt,
        fontsize=9.5,
        fontweight="bold",
        color="#141414",
        ha="center",
        va="center",
        bbox=dict(boxstyle="round,pad=0.30", facecolor="#F4F8F4", edgecolor="#141414", lw=1.0),
    )

    # Direct right-hand end labels (zero floating legend clutter!)
    if is_zh:
        lbls = [
            (high[-1], "每日散步\n+0.63", COL_HIGH),
            (mid[-1], "每週 2–4 次\n+0.12", COL_MID),
            (low[-1], "每週 < 1 次\n−0.62", COL_LOW),
        ]
        ax.set_xticks(terms)
        ax.set_xticklabels(["第 1 學期", "第 2 學期", "第 3 學期", "第 4 學期", "第 5 學期"], fontsize=9.2)
        ax.set_xlabel("追蹤波次（虛構研究生模擬佇列）", fontsize=9.8, fontweight="bold", labelpad=5)
        ax.set_ylabel("寫作專注相對 z 分數（波次常模）", fontsize=9.8, fontweight="bold")
    else:
        lbls = [
            (high[-1], "Daily\n+0.63", COL_HIGH),
            (mid[-1], "2–4/wk\n+0.12", COL_MID),
            (low[-1], "< 1/wk\n−0.62", COL_LOW),
        ]
        ax.set_xticks(terms)
        ax.set_xticklabels(["Term 1", "Term 2", "Term 3", "Term 4", "Term 5"], fontsize=9.4)
        ax.set_xlabel("Academic Term (Synthetic Graduate Cohort)", fontsize=9.8, fontweight="bold", labelpad=5)
        ax.set_ylabel("Relative Focus (Wave z-Score)", fontsize=9.8, fontweight="bold")

    for yv, txt, col in lbls:
        ax.text(5.16, yv, txt, color=col, fontsize=8.8, fontweight="bold", va="center", ha="left", linespacing=1.15)

    ax.set_xlim(0.85, 6.08)
    ax.set_ylim(-0.82, 0.78)
    ax.set_yticks([-0.6, -0.3, 0.0, 0.3, 0.6])
    ax.tick_params(axis="y", labelsize=9.0)
    ax.grid(axis="y", color="#E2E0D8", lw=0.7, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout(pad=0.35)
    out = OUT / f"fig_traj_{lang}.svg"
    fig.savefig(out, format="svg", transparent=True)
    plt.close(fig)
    print(f"Saved {out}")


def make_inter(lang: str):
    is_zh = lang == "zh"
    plt.rcParams["font.sans-serif"] = ["Noto Sans CJK TC", "Roboto", "DejaVu Sans"] if is_zh else ["Roboto", "DejaVu Sans"]
    fig, ax = plt.subplots(figsize=(5.1, 3.65))

    x = np.array([0.0, 1.0, 2.0])
    # Exact correspondence with Table 1 (ref slope = 0.22):
    # Mid/High Resources: 0.22, 0.22+0.14=0.36, 0.22+0.28=0.50
    # Low Resources:      0.22-0.14=0.08, 0.08+0.14+0.05=0.27, 0.08+0.28+0.12=0.48
    y_hi = np.array([0.22, 0.36, 0.50])
    y_lo = np.array([0.08, 0.27, 0.48])
    ci_hi = np.array([0.045, 0.042, 0.048])
    ci_lo = np.array([0.052, 0.050, 0.058])

    lbl_hi = "中高資源（參照組）" if is_zh else "Mid/High Resources (Ref.)"
    lbl_lo = "低資源（後三分位）" if is_zh else "Low Resources (Bottom Tertile)"

    ax.errorbar(x - 0.03, y_hi, yerr=ci_hi, color=COL_MID, lw=2.3, marker="s", ms=6.2, capsize=4.0, elinewidth=1.4, label=lbl_hi, zorder=4)
    ax.errorbar(x + 0.03, y_lo, yerr=ci_lo, color=COL_HIGH, lw=2.3, marker="o", ms=6.2, capsize=4.0, elinewidth=1.4, label=lbl_lo, zorder=5)

    # Gap callout at Low walking frequency (Δ = 0.14)
    ax.annotate("", xy=(0.14, y_hi[0]), xytext=(0.14, y_lo[0]), arrowprops=dict(arrowstyle="<->", color=COL_LOW, lw=1.4))
    ax.text(0.20, 0.15, "Δ = 0.14", color=COL_LOW, fontsize=9.5, fontweight="bold", va="center")

    callout = "低資源增益 +0.40 SD/學期\n（中高資源 +0.28）" if is_zh else "Low-Res. gain: +0.40 SD/term\n(Mid/High: +0.28)"
    ax.text(
        1.48,
        0.135,
        callout,
        fontsize=8.9,
        fontweight="bold",
        color="#141414",
        ha="center",
        va="center",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#EAF4EC", edgecolor="#141414", lw=1.0),
    )

    ax.set_xticks(x)
    if is_zh:
        ax.set_xticklabels(["低頻（< 1 次/週）", "中頻（2–4 次）", "每日散步"], fontsize=9.3)
        ax.set_xlabel("初期午間散步頻率（第 1–2 學期平均）", fontsize=9.8, fontweight="bold", labelpad=5)
        ax.set_ylabel("每學期成長斜率（基線 SD/學期）", fontsize=9.8, fontweight="bold")
    else:
        ax.set_xticklabels(["Low (< 1/wk)", "Med (2–4/wk)", "Daily"], fontsize=9.4)
        ax.set_xlabel("Early Walking Frequency (Term 1–2 Avg.)", fontsize=9.8, fontweight="bold", labelpad=5)
        ax.set_ylabel("Term Growth Slope (Baseline SD/term)", fontsize=9.8, fontweight="bold")

    ax.set_xlim(-0.32, 2.32)
    ax.set_ylim(0.0, 0.64)
    ax.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    ax.tick_params(axis="y", labelsize=9.0)
    ax.grid(axis="y", color="#E2E0D8", lw=0.7, zorder=0)
    ax.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", edgecolor="#141414", framealpha=0.96, fontsize=8.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout(pad=0.35)
    out = OUT / f"fig_inter_{lang}.svg"
    fig.savefig(out, format="svg", transparent=True)
    plt.close(fig)
    print(f"Saved {out}")


if __name__ == "__main__":
    for lg in ("zh", "en"):
        make_traj(lg)
        make_inter(lg)
