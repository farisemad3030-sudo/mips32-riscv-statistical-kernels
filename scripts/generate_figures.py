#!/usr/bin/env python3
"""
Publication-Grade Scientific Visuals for IEEE Double-Column Paper (V0-V6)
Follows Matplotlib OO best practices (Okabe-Ito colorblind-safe palette,
hatching, constrained_layout, vector PDF + 300-DPI PNG outputs sized for IEEEtran).
"""

import json
from pathlib import Path
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"
FIG_DIR = ROOT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

mpl.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"],
    "font.size": 9,
    "axes.titlesize": 9.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.8,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 7.4,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
    "savefig.dpi": 300,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

C_NAVY = "#1B365D"
C_BLUE = "#0072B2"
C_SKY = "#56B4E9"
C_TEAL = "#009E73"
C_ORANGE = "#E69F00"
C_VERM = "#D55E00"
C_PURPLE = "#CC79A7"
C_GRAY = "#5A6577"
C_BROWN = "#8C564B"

KERNEL_COLORS = {
    "V0": C_GRAY,
    "V1": C_ORANGE,
    "V2": C_SKY,
    "V3": C_BLUE,
    "V4": C_PURPLE,
    "V5": C_TEAL,
    "V6": C_BROWN,
}
KERNEL_MARKERS = {
    "V0": "o",
    "V1": "s",
    "V2": "^",
    "V3": "D",
    "V4": "v",
    "V5": "*",
    "V6": "P",
}
KERNEL_LABELS = {
    "V0": "V0: Baseline 2-Pass",
    "V1": "V1: 2-Pass 2× Unrolled",
    "V2": "V2: Single-Pass 1× (Ptr)",
    "V3": "V3: Single-Pass 2× (Float)",
    "V4": "V4: Single-Pass 4× (Float)",
    "V5": "V5: Single-Pass 2× (Double)",
    "V6": "V6: Welford 1-Pass (Float)",
}


def save_fig(fig, stem: str):
    fig.savefig(FIG_DIR / f"{stem}.pdf", bbox_inches="tight", facecolor="white")
    fig.savefig(FIG_DIR / f"{stem}.png", dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(FIG_DIR / f"{stem}.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved {stem} (.pdf/.png/.svg) to figures/")


# =============================================================================
# FIGURE 1: Architectural Execution Flow Diagram (Baseline vs Optimized)
# =============================================================================
def make_fig1_architecture(scaling):
    r0 = [r for r in scaling if r["N"] == 50 and r["kernel_id"] == "V0"][0]
    r3 = [r for r in scaling if r["N"] == 50 and r["kernel_id"] == "V3"][0]
    k0, k3 = r0["kernel"], r3["kernel"]

    fig = plt.figure(figsize=(7.5, 3.35))
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 48)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc, ec, title_color="white", body_color="#1A202C"):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.0",
                           facecolor=fc, edgecolor=ec, linewidth=1.2)
        ax.add_patch(p)
        hdr_h = h * 0.34
        hdr = FancyBboxPatch((x, y + h - hdr_h), w, hdr_h, boxstyle="round,pad=0.25,rounding_size=0.9",
                             facecolor=ec, edgecolor=ec, linewidth=0.8)
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - hdr_h / 2, title, ha="center", va="center",
                fontsize=7.3, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + (h - hdr_h) / 2, body, ha="center", va="center",
                fontsize=6.6, color=body_color, linespacing=1.32)

    def arrow(x1, y1, x2, y2, color=C_NAVY):
        arr = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=11,
                              linewidth=1.3, color=color)
        ax.add_patch(arr)

    ax.text(1.2, 45.2, "(a) Baseline Two-Pass Kernel (V0) — 2N Memory Loads, Indexed Stride, Redundant Conversions",
            fontsize=8.3, fontweight="bold", color=C_VERM)
    bg1 = FancyBboxPatch((0.8, 25.6), 98.4, 18.2, boxstyle="round,pad=0.2,rounding_size=1.2",
                         facecolor="#FFF8F6", edgecolor="#E2B4A6", linewidth=0.9, linestyle="--")
    ax.add_patch(bg1)

    box(2.0, 27.6, 22.8, 14.2, "Pass 1 Loop (N iters)",
        "sll + add + lw (N loads)\nMin / Max branch checks\nmtc1 + cvt.s.w + add.s",
        "#FFFFFF", C_GRAY)
    box(27.6, 27.6, 15.8, 14.2, "Mean Stage",
        "cvt.s.w N\nMean = Sum / N\n(div.s)",
        "#FFFFFF", C_GRAY)
    box(46.2, 27.6, 25.0, 14.2, "Pass 2 Loop (N iters)",
        "Re-read: sll + add + lw (N)\nRe-convert: mtc1 + cvt.s.w\nsub.s + mul.s + add.s",
        "#FFFFFF", C_VERM)
    box(74.0, 27.6, 24.0, 14.2, "Finalize & Cost (N=50)",
        f"Var = SSD/N, sqrt.s\n{k0['total']:,} dynamic insts\n{k0['lw']} lw | {k0['branch']} branches",
        "#FCE8E6", C_VERM)

    arrow(25.1, 34.7, 27.3, 34.7, C_GRAY)
    arrow(43.7, 34.7, 45.9, 34.7, C_VERM)
    arrow(71.5, 34.7, 73.7, 34.7, C_VERM)

    ax.text(1.2, 21.3, "(b) Optimized Single-Pass 2× Unrolled Kernel (V3 / V5) — N Loads (-50%), Pointer Stride, 64-bit Option",
            fontsize=8.3, fontweight="bold", color=C_TEAL)
    bg2 = FancyBboxPatch((0.8, 1.5), 98.4, 18.4, boxstyle="round,pad=0.2,rounding_size=1.2",
                         facecolor="#F2FBF7", edgecolor="#9BD7C1", linewidth=0.9)
    ax.add_patch(bg2)

    box(2.0, 3.6, 24.5, 14.2, "Dual-Stride Fetch (N/2)",
        "Pointer stride (ptr += 8)\n0(\\$t0) & 4(\\$t0) -> N loads\nEliminates sll + add indexing",
        "#FFFFFF", C_BLUE)
    box(29.3, 3.6, 28.0, 14.2, "Interleaved Single-Pass COP1",
        "Simultaneous Min/Max + Sum + SumSq\nV3: float (.s) | V5: double (.d, 53-bit)\nZero second memory traversal",
        "#FFFFFF", C_TEAL)
    box(60.1, 3.6, 14.5, 14.2, "Odd-N Guard",
        "if (N & 1):\n1 scalar tail\nelement",
        "#FFFFFF", C_NAVY)
    box(77.4, 3.6, 20.6, 14.2, "Algebraic Final (N=50)",
        f"Var = E[X²] - Mean²\n{k3['total']:,} insts (-{r3['ic_reduction_pct']:.1f}%)\n{k3['lw']} lw | {k3['branch']} br ({r3['single_cycle_speedup']:.2f}×)",
        "#E6F4EA", C_TEAL)

    arrow(26.8, 10.7, 29.0, 10.7, C_BLUE)
    arrow(57.6, 10.7, 59.8, 10.7, C_TEAL)
    arrow(74.9, 10.7, 77.1, 10.7, C_TEAL)

    save_fig(fig, "fig1_architecture")


# =============================================================================
# FIGURE 2: Dynamic Instruction Scaling & Speedup (N = 5..100, V0..V6)
# =============================================================================
def make_fig2_scaling(scaling):
    sizes = sorted(set(r["N"] for r in scaling))
    by_k = {k: [] for k in KERNEL_COLORS}
    spd_k = {k: [] for k in KERNEL_COLORS}
    for n in sizes:
        for r in scaling:
            if r["N"] == n:
                by_k[r["kernel_id"]].append(r["kernel"]["total"])
                spd_k[r["kernel_id"]].append(r["single_cycle_speedup"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 3.05), constrained_layout=True)

    for kid in ("V0", "V1", "V6", "V2", "V3", "V4", "V5"):
        ls = "--" if kid == "V5" else ("-." if kid == "V6" else "-")
        lw = 2.0 if kid in ("V0", "V3", "V5") else 1.5
        ms = 6.5 if kid == "V5" else 4.3
        ax1.plot(sizes, by_k[kid], label=KERNEL_LABELS[kid],
                 color=KERNEL_COLORS[kid], marker=KERNEL_MARKERS[kid],
                 linestyle=ls, linewidth=lw, markersize=ms)

    ax1.fill_between(sizes, by_k["V3"], by_k["V0"], color=C_BLUE, alpha=0.08)
    ax1.annotate("-50.3% (N=50)\n-51.3% (N=100)",
                 xy=(50, by_k["V3"][sizes.index(50)]), xytext=(52, 1520),
                 fontsize=7.3, fontweight="bold", color=C_NAVY,
                 bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=C_BLUE, lw=0.8),
                 arrowprops=dict(arrowstyle="->", color=C_BLUE, lw=1.0))
    ax1.set_xlabel("Array Size N (32-bit integers)")
    ax1.set_ylabel("Pure-Kernel Dynamic Instructions")
    ax1.set_title("(a) Dynamic Instruction Scaling (MARS 4.5)")
    ax1.set_xlim(0, 105)
    ax1.set_ylim(0, 2650)

    for kid in ("V1", "V6", "V2", "V3", "V4", "V5"):
        ls = "--" if kid == "V5" else ("-." if kid == "V6" else "-")
        lw = 2.0 if kid in ("V3", "V4", "V5") else 1.5
        ms = 6.5 if kid == "V5" else 4.3
        ax2.plot(sizes, spd_k[kid], label=KERNEL_LABELS[kid],
                 color=KERNEL_COLORS[kid], marker=KERNEL_MARKERS[kid],
                 linestyle=ls, linewidth=lw, markersize=ms)

    ax2.axhline(1.0, color=C_GRAY, linestyle=":", linewidth=1.0)
    ax2.annotate("4× overhead\nat N=5 (1.63× < 1.66×)",
                 xy=(5, spd_k["V4"][0]), xytext=(17, 1.46),
                 fontsize=7.1, color=C_PURPLE, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.22", fc="white", ec=C_PURPLE, lw=0.8),
                 arrowprops=dict(arrowstyle="->", color=C_PURPLE, lw=0.9))
    ax2.annotate("V4: 2.19×\nV3/V5: 2.05×",
                 xy=(100, spd_k["V4"][-1]), xytext=(67, 2.22),
                 fontsize=7.2, color=C_NAVY, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_NAVY, lw=0.9))
    ax2.set_xlabel("Array Size N (32-bit integers)")
    ax2.set_ylabel("Normalized Single-Cycle Speedup")
    ax2.set_title("(b) Single-Cycle Speedup & Unroll Crossover")
    ax2.set_xlim(0, 105)
    ax2.set_ylim(1.05, 2.38)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, -0.17),
               ncol=4, frameon=True, edgecolor="#CBD5E0", fontsize=7.2, columnspacing=0.9)

    save_fig(fig, "fig2_scaling_ic")


# =============================================================================
# FIGURE 3: Stacked Instruction Mix at N = 50 (Single-column, V0..V6)
# =============================================================================
def make_fig3_mix(scaling):
    rows = [r for r in scaling if r["N"] == 50]
    kids = [r["kernel_id"] for r in rows]
    alu = np.array([r["kernel"]["alu"] for r in rows])
    fp = np.array([r["kernel"]["fp"] for r in rows])
    branch = np.array([r["kernel"]["branch"] for r in rows])
    mem = np.array([r["kernel"]["memory"] for r in rows])
    jump = np.array([r["kernel"]["jump"] for r in rows])
    totals = alu + fp + branch + mem + jump

    fig, ax = plt.subplots(figsize=(4.95, 3.05), constrained_layout=True)
    x = np.arange(len(kids))
    w = 0.60

    cats = [
        ("ALU (Int/Addr)", alu, C_NAVY, ""),
        ("FP (COP1 .s/.d)", fp, C_TEAL, "//"),
        ("Branch", branch, C_ORANGE, ".."),
        ("Memory (lw)", mem, C_VERM, "xx"),
        ("Jump (j)", jump, C_SKY, ""),
    ]

    bottom = np.zeros(len(kids))
    for label, vals, col, hatch in cats:
        ax.bar(x, vals, w, bottom=bottom, label=label, color=col,
               edgecolor="white", linewidth=0.7, hatch=hatch)
        bottom += vals

    v0_tot = totals[0]
    for i, tot in enumerate(totals):
        pct = (v0_tot - tot) / v0_tot * 100.0
        txt = f"{tot}\n(Base)" if i == 0 else f"{tot}\n(-{pct:.1f}%)"
        ax.text(x[i], tot + 22, txt, ha="center", va="bottom",
                fontsize=6.9, fontweight="bold", color=C_NAVY)

    callout = (
        f"V0 → V3/V5 (N=50):\n"
        f"• lw: {mem[0]}→{mem[3]} (-50%)\n"
        f"• FP: {fp[0]}→{fp[3]} (-35.9%)\n"
        f"V6: 509 FP (51 div.s!)"
    )
    ax.annotate(callout,
                xy=(3, totals[3] + 150), xytext=(2.15, 1020),
                fontsize=7.2, color=C_NAVY,
                bbox=dict(boxstyle="round,pad=0.28", fc="#F7FAFC", ec=C_BLUE, lw=0.9),
                arrowprops=dict(arrowstyle="->", color=C_BLUE, lw=1.0))

    xlabels = ["V0\n2P", "V1\n2P 2×", "V2\n1P 1×", "V3\n1P 2×f", "V4\n1P 4×f", "V5\n1P 2×d", "V6\nWelf."]
    ax.set_xticks(x)
    ax.set_xticklabels(xlabels, fontsize=7.4)
    ax.set_ylabel("Executed Basic Instructions")
    ax.set_title("Instruction Mix at N = 50 (MARS 4.5)", pad=28)
    ax.set_ylim(0, 1480)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.15), ncol=3,
              frameon=True, edgecolor="#CBD5E0", fontsize=7.2, columnspacing=0.8)

    save_fig(fig, "fig3_instruction_mix")


# =============================================================================
# FIGURE 4: Pareto Trade-Off (Speedup vs Code Size) & Ordering Sensitivity (V0..V6)
# =============================================================================
def make_fig4_tradeoffs(scaling, dist_summary):
    rows50 = [r for r in scaling if r["N"] == 50]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 3.0), constrained_layout=True)

    statics = [r["kernel"]["static"] for r in rows50]
    speedups = [r["single_cycle_speedup"] for r in rows50]

    # Pareto frontier: V2 -> V3/V5 -> V4
    pareto_idx = [2, 3, 4]
    ax1.plot([statics[i] for i in pareto_idx], [speedups[i] for i in pareto_idx],
             color=C_TEAL, linestyle="--", linewidth=1.3, alpha=0.85, label="Pareto Frontier")

    for r in rows50:
        kid = r["kernel_id"]
        sx = r["kernel"]["static"]
        sy = r["single_cycle_speedup"]
        sz = 105 if kid == "V5" else 62
        ax1.scatter(sx, sy, s=sz, color=KERNEL_COLORS[kid], marker=KERNEL_MARKERS[kid],
                    edgecolors="black", linewidths=0.7, zorder=5)

    ax1.annotate("V0 (41w, 1.00×)", xy=(41, 1.00), xytext=(45, 0.96), fontsize=7.2, fontweight="bold", color=C_NAVY)
    ax1.annotate("V6 Welford\n(37w, 1.32×)", xy=(37, 1.3219), xytext=(42, 1.27), fontsize=7.1, fontweight="bold", color=C_BROWN)
    ax1.annotate("V1 (81w, 1.25×)", xy=(81, 1.2505), xytext=(70, 1.13), fontsize=7.2, fontweight="bold", color=C_NAVY)
    ax1.annotate("V2 (36w, 1.80×)", xy=(36, 1.8006), xytext=(39, 1.72), fontsize=7.2, fontweight="bold", color=C_NAVY)
    ax1.annotate("V4 (91w, 2.12×)", xy=(91, 2.1209), xytext=(74, 1.98), fontsize=7.2, fontweight="bold", color=C_NAVY)

    ax1.annotate("Pareto Sweet Spot:\nV3 & V5 overlap (63w, 2.01×)",
                 xy=(63, 2.0131), xytext=(31, 2.09),
                 fontsize=7.1, color=C_TEAL, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.24", fc="#F2FBF7", ec=C_TEAL, lw=0.85),
                 arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=1.0))

    ax1.set_xlabel("Static Kernel Footprint (MIPS 32-bit Instructions)")
    ax1.set_ylabel("Normalized Single-Cycle Speedup (N=50)")
    ax1.set_title("(a) Speedup vs. Static Code-Size Trade-Off")
    ax1.set_xlim(28, 102)
    ax1.set_ylim(0.88, 2.30)
    ax1.legend(loc="lower right", frameon=True, edgecolor="#CBD5E0")

    # Panel (b): All 7 kernels (V3/V5 combined label since exact identical IC)
    plot_kids = ["V0", "V1", "V2", "V3", "V4", "V6"]
    plot_labels = ["V0", "V1", "V2", "V3/V5", "V4", "V6"]
    dists = ["ascending", "descending", "random"]
    dist_colors = {"ascending": C_NAVY, "descending": C_ORANGE, "random": C_TEAL}
    dist_hatches = {"ascending": "", "descending": "//", "random": ".."}
    dist_map = {(r["distribution"], r["kernel_id"]): r["kernel_total"] for r in dist_summary}

    x = np.arange(len(plot_kids))
    bw = 0.25
    for idx_d, dm in enumerate(dists):
        vals = [dist_map[(dm, k)] for k in plot_kids]
        lbl = "Random (5-seed)" if dm == "random" else dm.capitalize()
        ax2.bar(x + (idx_d - 1) * bw, vals, bw, label=lbl,
                color=dist_colors[dm], edgecolor="white", hatch=dist_hatches[dm])

    ax2.annotate("+41.8 insts on monotonic\n(51.0 vs. 9.2 exact moves)",
                 xy=(3 - bw, dist_map[("ascending", "V3")]), xytext=(1.55, 815),
                 fontsize=7.0, color=C_NAVY, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=C_NAVY, lw=0.8),
                 arrowprops=dict(arrowstyle="->", color=C_NAVY, lw=0.9))

    ax2.set_xticks(x)
    ax2.set_xticklabels(plot_labels, fontsize=7.8)
    ax2.set_xlabel("Kernel Variant (N = 50; V3 & V5 identical)")
    ax2.set_ylabel("Mean Dynamic Instructions Executed")
    ax2.set_title("(b) Input-Order Branch Sensitivity (N = 50)")
    ax2.set_ylim(0, 1480)
    ax2.legend(loc="upper right", frameon=True, edgecolor="#CBD5E0", title="Input Order", title_fontsize=7.4, fontsize=7.2)

    save_fig(fig, "fig4_tradeoff_codesize")


# =============================================================================
# FIGURE 5: Numerical Stability Stress Test (Single-column, V0 vs V3 vs V5 vs V6)
# =============================================================================
def make_fig5_stability(stability):
    offsets = sorted(set(r["offset"] for r in stability if r["offset"] > 0))
    smap = {(r["offset"], r["kernel_id"]): r for r in stability}

    FLOOR = 1e-4
    err_v0 = [max(smap[(o, "V0")]["var_rel_error_pct"], FLOOR) for o in offsets]
    err_v3 = [max(smap[(o, "V3")]["var_rel_error_pct"], FLOOR) for o in offsets]
    err_v5 = [max(smap[(o, "V5")]["var_rel_error_pct"], FLOOR) for o in offsets]
    err_v6 = [max(smap[(o, "V6")]["var_rel_error_pct"], FLOOR) for o in offsets]

    fig, ax = plt.subplots(figsize=(4.95, 3.05), constrained_layout=True)

    ax.loglog(offsets, err_v3, color=C_VERM, marker="D", linewidth=2.1, markersize=5.2,
              label="V2/V3/V4: 1-Pass Float (24b)")
    ax.loglog(offsets, err_v6, color=C_BROWN, marker="P", linewidth=1.7, linestyle="-.", markersize=5.2,
              label="V6: Welford 1-Pass Float (<0.10%)")
    ax.loglog(offsets, err_v0, color=C_GRAY, marker="o", linewidth=1.7, linestyle="--", markersize=4.6,
              label="V0/V1: 2-Pass Float (0%)")
    ax.loglog(offsets, err_v5, color=C_TEAL, marker="*", linewidth=2.0, linestyle=":", markersize=7.2,
              label="V5: 1-Pass Double (53b, 0%)")

    ax.axhline(1.0, color=C_ORANGE, linestyle="-.", linewidth=1.0, alpha=0.9)
    ax.text(13, 1.6, "1% Tolerance", fontsize=7.3, color="#B7791F", fontweight="bold")
    ax.axvspan(5000, 1.4e6, color=C_VERM, alpha=0.07)

    ax.annotate("Peak: 564.9% err\nat M = 10⁵ (Var=1024)",
                xy=(100000, 564.94), xytext=(5500, 3200),
                fontsize=7.2, fontweight="bold", color=C_VERM,
                bbox=dict(boxstyle="round,pad=0.24", fc="white", ec=C_VERM, lw=0.85),
                arrowprops=dict(arrowstyle="->", color=C_VERM, lw=1.0))

    ax.annotate("V5 Double: exact 0.00%\n(2.44× faster sim pipe than V6!)",
                xy=(100000, FLOOR), xytext=(120, 0.0022),
                fontsize=7.1, fontweight="bold", color=C_TEAL,
                bbox=dict(boxstyle="round,pad=0.24", fc="#F2FBF7", ec=C_TEAL, lw=0.85),
                arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=1.0))

    ax.set_xlabel("Mean Offset M (True Var = 154.0, N = 20)")
    ax.set_ylabel("Variance Rel. Error (%) [Log]")
    ax.set_title("Numerical Stability: Float vs. Double vs. Welford")
    ax.set_xlim(8, 1.4e6)
    ax.set_ylim(5e-5, 55000)
    ax.set_yticks([1e-4, 1e-2, 1e0, 1e2, 1e4])
    ax.set_yticklabels(["0%*", "0.01%", "1%", "100%", "10⁴%"])
    ax.legend(loc="upper left", frameon=True, edgecolor="#CBD5E0", fontsize=6.9)

    save_fig(fig, "fig5_numerical_stability")


# =============================================================================
# FIGURE 6: L1 Data-Cache Miss Scaling & Cross-ISA RISC-V RV32FD Comparison
# =============================================================================
def make_fig6_cache_riscv(cache_data, riscv_obj):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.95), constrained_layout=True)

    # --- Panel (a): L1 Data-Cache Misses across N = 64..2048 ---
    ns = [64, 128, 256, 512, 1024, 2048]
    cmap = {(r["N"], r["kernel_id"]): r["caches"] for r in cache_data}
    v0_1k = [cmap[(n, "V0")]["dm_1KB"]["misses"] for n in ns]
    v0_2k = [cmap[(n, "V0")]["dm_2KB"]["misses"] for n in ns]
    v5_1k = [cmap[(n, "V5")]["dm_1KB"]["misses"] for n in ns]

    x_idx = np.arange(len(ns))
    ax1.plot(x_idx, v0_1k, color=C_VERM, marker="o", linewidth=2.0, markersize=5.2,
             label="V0 (2-Pass): 1 KB DM")
    ax1.plot(x_idx, v0_2k, color=C_ORANGE, marker="s", linewidth=1.8, linestyle="--", markersize=4.8,
             label="V0 (2-Pass): 2 KB DM / 2-Way")
    ax1.plot(x_idx, v5_1k, color=C_TEAL, marker="*", linewidth=2.1, markersize=7.2,
             label="V5 (1-Pass): 1 KB & 2 KB Floor")

    ax1.fill_between(x_idx, v5_1k, v0_1k, color=C_VERM, alpha=0.10)
    ax1.axvline(2.0, color=C_VERM, linestyle=":", linewidth=0.95, alpha=0.75)
    ax1.axvline(3.0, color=C_ORANGE, linestyle=":", linewidth=0.95, alpha=0.75)
    ax1.text(2.05, 760, "1 KB\nfull", fontsize=6.4, color=C_VERM, va="top", fontweight="bold")
    ax1.text(3.05, 760, "2 KB\nfull", fontsize=6.4, color="#B7791F", va="top", fontweight="bold")

    ax1.annotate("Capacity cliff:\nV0 = 258 vs V5 = 129\n(-50.0% L1 misses)",
                 xy=(3, 258), xytext=(0.05, 455),
                 fontsize=6.7, fontweight="bold", color=C_NAVY,
                 bbox=dict(boxstyle="round,pad=0.22", fc="white", ec=C_VERM, lw=0.8),
                 arrowprops=dict(arrowstyle="->", color=C_VERM, lw=0.95))
    ax1.annotate("513 vs 1,026\n(-50.0%)",
                 xy=(5, 513), xytext=(3.68, 72),
                 fontsize=6.7, fontweight="bold", color=C_TEAL,
                 bbox=dict(boxstyle="round,pad=0.20", fc="#F2FBF7", ec=C_TEAL, lw=0.8),
                 arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=0.95))

    ax1.set_xticks(x_idx)
    ax1.set_xticklabels(["64\n(256B)", "128\n(512B)", "256\n(1KB)", "512\n(2KB)", "1024\n(4KB)", "2048\n(8KB)"], fontsize=6.9)
    ax1.set_xlabel("Array Size N (Working-Set Footprint)")
    ax1.set_ylabel("L1 Data-Cache Misses (16 B Blocks)")
    ax1.set_title("(a) L1 Data-Cache Capacity Cliff (MARS 4.5)")
    ax1.set_ylim(0, 1160)
    ax1.legend(loc="upper left", frameon=True, edgecolor="#CBD5E0", fontsize=6.4)

    # --- Panel (b): Cross-ISA Comparison at N = 50 (MIPS32 vs RISC-V RV32FD) ---
    rv50 = [r for r in riscv_obj["scaling"] if r["N"] == 50]
    labels = ["V0\n(2P)", "V3\n(1P 2×f)", "V5\n(1P 2×d)", "V5+FMA\n(fmadd.d)", "V6\n(Welf.)"]
    mips_vals = [r["mips_equiv_ic"] for r in rv50]
    rv_vals = [r["rv_kernel"]["total"] for r in rv50]
    reds = [r["reduction_vs_same_mips_pct"] for r in rv50]

    xb = np.arange(len(labels))
    bw = 0.36
    ax2.bar(xb - bw / 2, mips_vals, bw, label="MIPS32 (MARS 4.5)", color=C_NAVY, edgecolor="white")
    ax2.bar(xb + bw / 2, rv_vals, bw, label="RISC-V RV32FD (RARS 1.6)", color=C_TEAL, edgecolor="white", hatch="//")

    for i, (mv, rv, rd) in enumerate(zip(mips_vals, rv_vals, reds)):
        ax2.text(xb[i] - bw / 2, mv + 16, f"{mv}", ha="center", va="bottom", fontsize=6.3, color=C_NAVY, fontweight="bold")
        ax2.text(xb[i] + bw / 2 + 0.03, rv + 16, f"{rv}\n-{rd:.1f}%", ha="center", va="bottom", fontsize=6.0, color="#006B4F", fontweight="bold")

    ax2.annotate("RV-V5-FMA: 407 insts\n3.02× vs MIPS V0\n(0.00% err at M=10⁶)",
                 xy=(3 + bw / 2 + 0.04, 540), xytext=(1.58, 920),
                 fontsize=6.7, fontweight="bold", color=C_NAVY,
                 bbox=dict(boxstyle="round,pad=0.22", fc="#F2FBF7", ec=C_TEAL, lw=0.85),
                 arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=0.95))

    ax2.set_xticks(xb)
    ax2.set_xticklabels(labels, fontsize=6.9)
    ax2.set_xlabel("Kernel Architecture (N = 50)")
    ax2.set_ylabel("Pure-Kernel Dynamic Instructions")
    ax2.set_title("(b) Cross-ISA Scaling: MIPS32 vs. RISC-V RV32FD")
    ax2.set_ylim(0, 1440)
    ax2.legend(loc="upper right", frameon=True, edgecolor="#CBD5E0", fontsize=6.5)

    save_fig(fig, "fig6_cache_riscv")


def main():
    scaling = json.loads((RESULTS_DIR / "benchmark_data.json").read_text())
    dist_obj = json.loads((RESULTS_DIR / "distribution_data.json").read_text())
    stability = json.loads((RESULTS_DIR / "stability_data.json").read_text())
    cache_data = json.loads((RESULTS_DIR / "cache_data.json").read_text())
    riscv_obj = json.loads((RESULTS_DIR / "riscv_data.json").read_text())

    make_fig1_architecture(scaling)
    make_fig2_scaling(scaling)
    make_fig3_mix(scaling)
    make_fig4_tradeoffs(scaling, dist_obj["summary"])
    make_fig5_stability(stability)
    make_fig6_cache_riscv(cache_data, riscv_obj)
    print("All 6 publication figures regenerated cleanly!")


if __name__ == "__main__":
    main()
