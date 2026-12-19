#!/usr/bin/env python3
"""
Builds the master Excel workbook: results/MIPS_Profiling_Results.xlsx
Contains 8 cleanly formatted sheets with 100% LIVE Excel formulas and native charts:
  1. Executive_Summary     - N=50 & Cross-Scale KPI comparison (V0-V6) + embedded bar chart
  2. Model_Parameters      - Explicit hardware delay, pipeline latency & L1 cache penalty table
  3. Scaling_Benchmarks    - Full 70-run scaling table (N=5..100 x V0..V6) with 100% live formulas
  4. Instruction_Mix       - Dynamic functional-unit & format breakdown (N=50) + stacked bar chart
  5. Input_Sensitivity     - Ascending, Descending, and 5-seed Random sensitivity at N=50
  6. Numerical_Stability   - Catastrophic cancellation sweep (M=0..1,000,000) across V0, V3, V5, V6
  7. L1_Cache_Simulation   - 30-run large-N (64..2048) L1 D-Cache simulation across 5 geometries + chart
  8. RISCV_Cross_ISA       - 25-run RISC-V RV32FD (RARS 1.6) vs MIPS32 comparison including fmadd.d + chart
"""

import json
from pathlib import Path
import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"

NAVY = "1B365D"
SLATE = "2C5282"
LIGHT_BLUE = "EBF3FA"
ZEBRA = "F7FAFC"
ACCENT_GREEN = "E6F4EA"
ACCENT_RED = "FCE8E6"
ACCENT_AMBER = "FEF5E7"
BORDER_GRAY = "CBD5E0"

THIN_BORDER = Border(
    left=Side(style="thin", color=BORDER_GRAY),
    right=Side(style="thin", color=BORDER_GRAY),
    top=Side(style="thin", color=BORDER_GRAY),
    bottom=Side(style="thin", color=BORDER_GRAY),
)


def style_header_row(ws, row_idx, num_cols, fill_hex=NAVY):
    fill = PatternFill(start_color=fill_hex, end_color=fill_hex, fill_type="solid")
    font = Font(name="Calibri", size=10.5, bold=True, color="FFFFFF")
    for c in range(1, num_cols + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[row_idx].height = 28


def style_title(ws, title, subtitle, span_cols):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=span_cols)
    t = ws.cell(row=1, column=1, value=title)
    t.font = Font(name="Calibri", size=14, bold=True, color=NAVY)
    t.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 26

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=span_cols)
    s = ws.cell(row=2, column=1, value=subtitle)
    s.font = Font(name="Calibri", size=9.5, italic=True, color="4A5568")
    s.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[2].height = 18


def autofit_columns(ws, min_w=10, max_w=28):
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            if cell.row <= 2:
                continue
            val = str(cell.value or "")
            if val.startswith("="):
                val = "12345.67%"
            max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = max(min_w, min(max_w, max_len + 3))


def main():
    scaling = json.loads((RESULTS_DIR / "benchmark_data.json").read_text())
    dist_obj = json.loads((RESULTS_DIR / "distribution_data.json").read_text())
    dist_summary = dist_obj["summary"]
    stability = json.loads((RESULTS_DIR / "stability_data.json").read_text())
    cache_data = json.loads((RESULTS_DIR / "cache_data.json").read_text())
    riscv_obj = json.loads((RESULTS_DIR / "riscv_data.json").read_text())
    riscv_data = riscv_obj["scaling"]

    wb = openpyxl.Workbook()

    # =========================================================================
    # SHEET 1: Executive_Summary
    # =========================================================================
    ws1 = wb.active
    ws1.title = "Executive_Summary"
    style_title(
        ws1,
        "MIPS32 Statistical Kernel Optimization (V0–V6) — Executive Summary",
        "ECE 342 Computer Organization (Fall 2026) | Instructor: Dr. Zainab Hassan Hassan | Verified in MARS 4.5, SPIM 8.0 & RARS 1.6",
        13,
    )

    h1 = [
        "Kernel ID", "Kernel Variant", "Passes", "Unroll", "Precision",
        "Static (w)", "Dyn IC (N=50)", "IC Reduction", "Single-Cycle Spd",
        "Mem lw (N=50)", "Branches (N=50)", "Sim Cycles (N=50)", "Sim Pipe Spd"
    ]
    for c, h in enumerate(h1, 1):
        ws1.cell(row=4, column=c, value=h)
    style_header_row(ws1, 4, len(h1))

    n50_rows = [r for r in scaling if r["N"] == 50]
    # Find N=50 row indices on Scaling_Benchmarks (7 kernels per N; N=50 is index 7 -> rows 5 + 7*7 = 54..60)
    n50_start_row = 5 + 7 * 7  # 54

    for idx, r in enumerate(n50_rows):
        row = 5 + idx
        sb_row = n50_start_row + idx
        ks = r["kernel"]
        vals = [
            r["kernel_id"], r["kernel_name"], r["passes"], f"{r['unroll_factor']}x",
            r["precision"], ks["static"], f"=Scaling_Benchmarks!E{sb_row}",
            f"=(G$5-G{row})/G$5",
            f"=G$5/G{row}",
            f"=Scaling_Benchmarks!I{sb_row}",
            f"=Scaling_Benchmarks!J{sb_row}",
            f"=Scaling_Benchmarks!AB{sb_row}",
            f"=L$5/L{row}",
        ]
        bg = ACCENT_GREEN if r["kernel_id"] == "V5" else (ACCENT_AMBER if r["kernel_id"] == "V6" else (ZEBRA if idx % 2 else "FFFFFF"))
        fill = PatternFill(start_color=bg, end_color=bg, fill_type="solid")
        for c, v in enumerate(vals, 1):
            cell = ws1.cell(row=row, column=c, value=v)
            cell.font = Font(name="Calibri", size=10, bold=(c == 1 or r["kernel_id"] == "V5"))
            cell.fill = fill
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal=("left" if c == 2 else "center"), vertical="center")
        ws1.cell(row=row, column=8).number_format = "0.00%"
        ws1.cell(row=row, column=9).number_format = '0.00"x"'
        ws1.cell(row=row, column=12).number_format = "#,##0"
        ws1.cell(row=row, column=13).number_format = '0.00"x"'

    # Cross-Scale Summary Table
    ws1.cell(row=14, column=1, value="Cross-Scale Performance & Numerical Stability Summary (N = 5, 50, 100)").font = Font(
        name="Calibri", size=11.5, bold=True, color=SLATE
    )
    h1b = [
        "Kernel ID", "Kernel Variant", "Dyn IC (N=5)", "Spd (N=5)",
        "Dyn IC (N=50)", "Spd (N=50)", "Dyn IC (N=100)", "Spd (N=100)",
        "Static Ratio", "Pipelined Spd (N=50)", "Var Err (M=1e5)", "SPIM Match"
    ]
    for c, h in enumerate(h1b, 1):
        ws1.cell(row=15, column=c, value=h)
    style_header_row(ws1, 15, len(h1b), fill_hex=SLATE)

    by_key = {(r["kernel_id"], r["N"]): r for r in scaling}
    # N=5 is rows 5..11 on Scaling_Benchmarks; N=100 is rows 5 + 9*7 = 68..74
    # On Numerical_Stability, M=100,000 is index 10 -> row 15 (cols: D=V0, F=V3, H=V5, J=V6)
    stab_col_for_kid = {"V0": "D", "V1": "D", "V2": "F", "V3": "F", "V4": "F", "V5": "H", "V6": "J"}
    for idx, r50 in enumerate(n50_rows):
        kid = r50["kernel_id"]
        row = 16 + idx
        r5 = by_key[(kid, 5)]
        r100 = by_key[(kid, 100)]
        sb_n5 = 5 + idx
        sb_n100 = 68 + idx
        scol = stab_col_for_kid[kid]
        vals = [
            kid, r50["kernel_name"],
            f"=Scaling_Benchmarks!E{sb_n5}", f"=C$16/C{row}",
            f"=G{5+idx}", f"=E$16/E{row}",
            f"=Scaling_Benchmarks!E{sb_n100}", f"=G$16/G{row}",
            f"=F{5+idx}/F$5",
            f"=L$5/L{5+idx}",
            f"=Numerical_Stability!{scol}15",
            "EXACT" if (r5["verified"] and r50["verified"] and r100["verified"]) else "CHECK",
        ]
        for c, v in enumerate(vals, 1):
            cell = ws1.cell(row=row, column=c, value=v)
            cell.font = Font(name="Calibri", size=10, bold=(c == 1 or kid == "V5"))
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal=("left" if c == 2 else "center"), vertical="center")
        for c in (4, 6, 8, 9, 10):
            ws1.cell(row=row, column=c).number_format = '0.00"x"'
        ws1.cell(row=row, column=11).number_format = "0.00%"

    chart1 = BarChart()
    chart1.type = "col"
    chart1.style = 10
    chart1.title = "Dynamic Kernel Instructions & Pipelined Cycles at N = 50"
    chart1.y_axis.title = "Count (Lower is Better)"
    chart1.x_axis.title = "Kernel Variant"
    d_ic = Reference(ws1, min_col=7, min_row=4, max_row=11)
    d_pc = Reference(ws1, min_col=12, min_row=4, max_row=11)
    cats1 = Reference(ws1, min_col=1, min_row=5, max_row=11)
    chart1.add_data(d_ic, titles_from_data=True)
    chart1.add_data(d_pc, titles_from_data=True)
    chart1.set_categories(cats1)
    chart1.width = 20
    chart1.height = 10
    ws1.add_chart(chart1, "A25")
    autofit_columns(ws1)

    # =========================================================================
    # SHEET 2: Model_Parameters (Explicit parameters referenced by live formulas)
    # =========================================================================
    ws_p = wb.create_sheet("Model_Parameters")
    style_title(
        ws_p,
        "Analytical Hardware Delay & Pipelined Cycle Model Parameters",
        "All timing, clock-waste, and pipelined-cycle cells on Scaling_Benchmarks reference these exact parameters via live Excel formulas.",
        4,
    )
    hp = ["Parameter", "Value", "Units", "Architectural Basis (Patterson & Hennessy)"]
    for c, h in enumerate(hp, 1):
        ws_p.cell(row=4, column=c, value=h)
    style_header_row(ws_p, 4, len(hp))

    params = [
        ("T_clk (Normalized lw-bound single-cycle)", 600, "ps", "I-Mem(200) + RF(50) + ALU(100) + D-Mem(200) + WB(50); idealized unit-cycle COP1"),
        ("Ideal Delay: ALU Class", 400, "ps", "I-Mem(200) + RF(50) + ALU(100) + WB(50)"),
        ("Ideal Delay: Memory (lw) Class", 600, "ps", "Full 5-stage critical path"),
        ("Ideal Delay: Branch Class", 350, "ps", "I-Mem(200) + RF(50) + ALU compare(100)"),
        ("Ideal Delay: Jump Class", 200, "ps", "I-Mem(200) + PC target mux"),
        ("Ideal Delay: FP (COP1) Class", 500, "ps", "Idealized normalized COP1 path for single-cycle waste model"),
        ("Pipeline Penalty: Branch stall", 0.50, "cycles/br", "Average static/1-bit branch control stall"),
        ("Pipeline Penalty: Memory stall", 0.25, "cycles/lw", "Average L1 hit / load-use stall"),
        ("Pipeline Extra Latency: FP add/sub/cvt", 1.0, "cycles/op", "2-cycle FP adder/converter (1 extra over base 1-cycle issue)"),
        ("Pipeline Extra Latency: FP mul.s (float)", 3.0, "cycles/op", "4-cycle single-precision FP multiplier"),
        ("Pipeline Extra Latency: FP div.s (float)", 11.0, "cycles/op", "12-cycle single-precision FP divider"),
        ("Pipeline Extra Latency: FP sqrt.s (float)", 12.0, "cycles/op", "13-cycle single-precision FP square root"),
        ("Pipeline Extra Latency: FP mul.d (double)", 4.0, "cycles/op", "5-cycle double-precision FP multiplier"),
        ("Pipeline Extra Latency: FP div.d (double)", 16.0, "cycles/op", "17-cycle double-precision FP divider"),
        ("Pipeline Extra Latency: FP sqrt.d (double)", 18.0, "cycles/op", "19-cycle double-precision FP square root"),
        ("L1 Data Cache Hit Time", 1.0, "cycle", "Single-cycle L1D cache access on hit (16-byte / 4-word lines)"),
        ("L1 Data Cache Miss Penalty", 20.0, "cycles/miss", "Standard L1->L2/SRAM miss refill penalty for AMAT calculation"),
    ]
    # Parameter rows: B5..B21
    for idx, (pname, pval, punit, pdesc) in enumerate(params):
        row = 5 + idx
        for c, v in enumerate((pname, pval, punit, pdesc), 1):
            cell = ws_p.cell(row=row, column=c, value=v)
            cell.font = Font(name="Calibri", size=10, bold=(c == 2))
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal=("center" if c in (2, 3) else "left"), vertical="center")
    autofit_columns(ws_p, min_w=12, max_w=68)

    # =========================================================================
    # SHEET 3: Scaling_Benchmarks (70 runs, 100% LIVE FORMULAS)
    # =========================================================================
    ws2 = wb.create_sheet("Scaling_Benchmarks")
    style_title(
        ws2,
        "Full Scaling Benchmark & Cycle-Accurate Pipeline Dataset (N = 5 to 100 across V0–V6)",
        "Exact pure-kernel IC & trace-driven 5-stage+COP1 scoreboard stalls via MarsProfiler.java (SPIM 8.0 verified) | 100% live Excel formulas",
        30,
    )
    h2 = [
        "N", "Kernel ID", "Kernel Variant", "Precision", "Dynamic Total",
        "IC Reduction %", "Single-Cycle Spd", "ALU", "Memory (lw)", "Branch",
        "Jump", "FP (COP1)", "FP add/sub/cvt", "FP mul", "FP div", "FP sqrt",
        "Single-Cycle (ns)", "Ideal Var-Clk (ns)", "Clock Waste %",
        "Est. Pipe Cyc", "Est. CPI", "SPIM Verified",
        "Sim Ctrl Stalls", "Sim Load-Use", "Sim FP RAW", "Sim Struct",
        "Sim Drain", "Sim Total Cycles", "Sim CPI", "Sim Pipe Spd"
    ]
    for c, h in enumerate(h2, 1):
        ws2.cell(row=4, column=c, value=h)
    style_header_row(ws2, 4, len(h2))

    v0_row_by_n = {}
    for idx, r in enumerate(scaling):
        row = 5 + idx
        if r["kernel_id"] == "V0":
            v0_row_by_n[r["N"]] = row
        base_r = v0_row_by_n[r["N"]]
        ks = r["kernel"]
        tm = r["timing"]
        ps = r["pipeline"]

        # 100% live Excel formulas referencing Model_Parameters!B5:B19
        f_single_ns = f"=E{row}*Model_Parameters!$B$5/1000"
        f_ideal_ns = (
            f"=(H{row}*Model_Parameters!$B$6+I{row}*Model_Parameters!$B$7"
            f"+J{row}*Model_Parameters!$B$8+K{row}*Model_Parameters!$B$9"
            f"+L{row}*Model_Parameters!$B$10)/1000"
        )
        f_waste = f"=(Q{row}-R{row})/Q{row}"
        f_pipe = (
            f'=E{row}+J{row}*Model_Parameters!$B$11+I{row}*Model_Parameters!$B$12'
            f'+M{row}*Model_Parameters!$B$13'
            f'+IF(D{row}="double",'
            f'N{row}*Model_Parameters!$B$17+O{row}*Model_Parameters!$B$18+P{row}*Model_Parameters!$B$19,'
            f'N{row}*Model_Parameters!$B$14+O{row}*Model_Parameters!$B$15+P{row}*Model_Parameters!$B$16)'
        )
        f_cpi = f"=T{row}/E{row}"
        # Cycle-accurate scoreboard total: exact accounting identity IC + Ctrl + LoadUse + FP_RAW + Struct + Drain
        f_sim_tot = f"=E{row}+W{row}+X{row}+Y{row}+Z{row}+AA{row}"
        f_sim_cpi = f"=AB{row}/E{row}"
        f_sim_spd = f"=AB{base_r}/AB{row}"

        vals = [
            r["N"], r["kernel_id"], r["kernel_name"], r["precision"], ks["total"],
            f"=(E{base_r}-E{row})/E{base_r}",
            f"=E{base_r}/E{row}",
            ks["alu"], ks["lw"], ks["branch"], ks["jump"], ks["fp"],
            tm["fp_add_sub"], tm["fp_mul"], tm["fp_div"], tm["fp_sqrt"],
            f_single_ns, f_ideal_ns, f_waste, f_pipe, f_cpi,
            "PASS" if r["verified"] else "FAIL",
            ps["control_stalls"], ps["load_use_stalls"], ps["fp_raw_stalls"],
            ps["struct_stalls"], ps["drain_cycles"], f_sim_tot, f_sim_cpi, f_sim_spd,
        ]
        bg = LIGHT_BLUE if r["kernel_id"] == "V0" else (ACCENT_GREEN if r["kernel_id"] == "V5" else ("FFFFFF" if idx % 2 == 0 else ZEBRA))
        fill = PatternFill(start_color=bg, end_color=bg, fill_type="solid")
        for c, v in enumerate(vals, 1):
            cell = ws2.cell(row=row, column=c, value=v)
            cell.font = Font(name="Calibri", size=9.5, bold=(r["kernel_id"] in ("V0", "V5")))
            cell.fill = fill
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal=("left" if c == 3 else "center"), vertical="center")
        ws2.cell(row=row, column=6).number_format = "0.00%"
        ws2.cell(row=row, column=7).number_format = '0.00"x"'
        ws2.cell(row=row, column=17).number_format = "0.0"
        ws2.cell(row=row, column=18).number_format = "0.0"
        ws2.cell(row=row, column=19).number_format = "0.00%"
        ws2.cell(row=row, column=20).number_format = "0.0"
        ws2.cell(row=row, column=21).number_format = "0.000"
        ws2.cell(row=row, column=28).number_format = "#,##0"
        ws2.cell(row=row, column=29).number_format = "0.000"
        ws2.cell(row=row, column=30).number_format = '0.00"x"'

    autofit_columns(ws2, min_w=9, max_w=24)

    # =========================================================================
    # SHEET 4: Instruction_Mix (N = 50 breakdown + Stacked Chart)
    # =========================================================================
    ws3 = wb.create_sheet("Instruction_Mix")
    style_title(
        ws3,
        "Dynamic Instruction Mix & Format Breakdown (N = 50, V0–V6)",
        "Exact basic-instruction counts classified by MIPS functional unit (ALU, Memory, Branch, Jump, COP1 FP)",
        12,
    )
    h3 = [
        "Kernel ID", "Variant", "ALU", "Memory (lw)", "Branch", "Jump", "FP (COP1)",
        "Total (Formula)", "R-Type", "I-Type", "J-Type", "Memory Share %"
    ]
    for c, h in enumerate(h3, 1):
        ws3.cell(row=4, column=c, value=h)
    style_header_row(ws3, 4, len(h3))

    for idx, r in enumerate(n50_rows):
        row = 5 + idx
        ks = r["kernel"]
        vals = [
            r["kernel_id"], r["kernel_name"],
            ks["alu"], ks["memory"], ks["branch"], ks["jump"], ks["fp"],
            f"=SUM(C{row}:G{row})",
            ks["r_type"], ks["i_type"], ks["j_type"],
            f"=D{row}/H{row}",
        ]
        for c, v in enumerate(vals, 1):
            cell = ws3.cell(row=row, column=c, value=v)
            cell.font = Font(name="Calibri", size=10, bold=(c == 1))
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal=("left" if c == 2 else "center"), vertical="center")
        ws3.cell(row=row, column=12).number_format = "0.00%"

    chart3 = BarChart()
    chart3.type = "col"
    chart3.grouping = "stacked"
    chart3.overlap = 100
    chart3.title = "Dynamic Instruction Mix by Category (N = 50, V0–V6)"
    chart3.y_axis.title = "Executed Basic Instructions"
    chart3.x_axis.title = "Kernel Variant"
    d3 = Reference(ws3, min_col=3, max_col=7, min_row=4, max_row=11)
    c3 = Reference(ws3, min_col=1, min_row=5, max_row=11)
    chart3.add_data(d3, titles_from_data=True)
    chart3.set_categories(c3)
    chart3.width = 20
    chart3.height = 11
    ws3.add_chart(chart3, "A14")
    autofit_columns(ws3)

    # =========================================================================
    # SHEET 5: Input_Sensitivity (Multi-seed Random + Monotonic at N = 50)
    # =========================================================================
    ws4 = wb.create_sheet("Input_Sensitivity")
    style_title(
        ws4,
        "Data-Ordering Branch Sensitivity Analysis (N = 50, 5 Random Seeds, MARS + SPIM Verified)",
        "Exact Min/Max conditional move counts and dynamic instructions across Ascending, Descending, and 5-seed Random arrays",
        12,
    )
    h4 = [
        "Distribution", "Seeds", "Kernel ID", "Variant", "Mean Dyn IC", "IC SD",
        "Exact Min/Max Moves", "ALU", "Memory (lw)", "Branch", "FP (COP1)", "Speedup vs V0"
    ]
    for c, h in enumerate(h4, 1):
        ws4.cell(row=4, column=c, value=h)
    style_header_row(ws4, 4, len(h4))

    v0_dist_row = {}
    for idx, r in enumerate(dist_summary):
        row = 5 + idx
        if r["kernel_id"] == "V0":
            v0_dist_row[r["distribution"]] = row
        br = v0_dist_row[r["distribution"]]
        vals = [
            r["distribution"].capitalize(), r["n_seeds"], r["kernel_id"], r["kernel_name"],
            r["kernel_total"], r["kernel_total_sd"], r["min_max_moves"],
            r["alu"], r["lw"], r["branch"], r["fp"],
            f"=E{br}/E{row}",
        ]
        for c, v in enumerate(vals, 1):
            cell = ws4.cell(row=row, column=c, value=v)
            cell.font = Font(name="Calibri", size=10)
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal=("left" if c in (1, 4) else "center"), vertical="center")
        ws4.cell(row=row, column=5).number_format = "0.0"
        ws4.cell(row=row, column=6).number_format = "0.00"
        ws4.cell(row=row, column=7).number_format = "0.0"
        ws4.cell(row=row, column=12).number_format = '0.00"x"'
    autofit_columns(ws4)

    # =========================================================================
    # SHEET 6: Numerical_Stability (V0 vs V3 vs V5 vs V6 Welford)
    # =========================================================================
    ws5 = wb.create_sheet("Numerical_Stability")
    style_title(
        ws5,
        "Numerical Stability & Catastrophic Cancellation Stress Test (N = 20, True Variance = 154.0)",
        "Comparing Two-Pass Float (V0), Single-Pass Float (V3), Single-Pass Double (V5), and Welford Online Float (V6)",
        10,
    )
    h5 = [
        "Mean Offset (M)", "True Var", "V0 (2P Float)", "V0 Rel Err %",
        "V3 (1P Float)", "V3 Rel Err %", "V5 (1P Double)", "V5 Rel Err %",
        "V6 (Welford Float)", "V6 Rel Err %"
    ]
    for c, h in enumerate(h5, 1):
        ws5.cell(row=4, column=c, value=h)
    style_header_row(ws5, 4, len(h5))

    offsets = sorted(set(r["offset"] for r in stability))
    stab_map = {(r["offset"], r["kernel_id"]): r for r in stability}
    for idx, off in enumerate(offsets):
        row = 5 + idx
        r0 = stab_map[(off, "V0")]
        r3 = stab_map[(off, "V3")]
        r5 = stab_map[(off, "V5")]
        r6 = stab_map[(off, "V6")]
        vals = [
            off, r0["true_var"],
            r0["mars_var"], f"=ABS(C{row}-B{row})/B{row}",
            r3["mars_var"], f"=ABS(E{row}-B{row})/B{row}",
            r5["mars_var"], f"=ABS(G{row}-B{row})/B{row}",
            r6["mars_var"], f"=ABS(I{row}-B{row})/B{row}",
        ]
        for c, v in enumerate(vals, 1):
            cell = ws5.cell(row=row, column=c, value=v)
            cell.font = Font(name="Calibri", size=10)
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center")
            if c in (5, 6) and r3["var_rel_error_pct"] > 5.0:
                cell.fill = PatternFill(start_color=ACCENT_RED, end_color=ACCENT_RED, fill_type="solid")
            elif c in (7, 8, 9, 10):
                cell.fill = PatternFill(start_color=ACCENT_GREEN, end_color=ACCENT_GREEN, fill_type="solid")
        ws5.cell(row=row, column=1).number_format = "#,##0"
        for c in (4, 6, 8, 10):
            ws5.cell(row=row, column=c).number_format = "0.00%"

    autofit_columns(ws5)

    # =========================================================================
    # SHEET 7: L1_Cache_Simulation (30 runs, N=64..2048, 5 cache geometries)
    # =========================================================================
    ws6 = wb.create_sheet("L1_Cache_Simulation")
    style_title(
        ws6,
        "Large-N L1 Data-Cache Simulation (N = 64 to 2048, 16-Byte Blocks = 4 Words/Line)",
        "Exact load-address trace simulation inside MARS 4.5 kernel_start..kernel_end across 5 L1D geometries | 100% live Excel formulas",
        16,
    )
    h6 = [
        "N", "Array (B)", "Kernel ID", "Kernel Variant", "Dyn Kernel IC",
        "Data Loads (lw)", "512B-DM Miss", "1KB-DM Miss", "1KB-DM Miss %",
        "1KB Miss Red. vs V0", "2KB-DM Miss", "2KB-2Way Miss", "4KB-DM Miss",
        "AMAT 1KB (cyc)", "1KB Stall Cyc", "IC + 1KB Stall Cyc"
    ]
    for c, h in enumerate(h6, 1):
        ws6.cell(row=4, column=c, value=h)
    style_header_row(ws6, 4, len(h6))

    v0_cache_row = {}
    for idx, r in enumerate(cache_data):
        row = 5 + idx
        if r["kernel_id"] == "V0":
            v0_cache_row[r["N"]] = row
        br = v0_cache_row[r["N"]]
        cs = r["caches"]
        vals = [
            r["N"], r["array_bytes"], r["kernel_id"], r["kernel_name"],
            r["kernel_total_ic"], r["kernel_lw"],
            cs["dm_512B"]["misses"], cs["dm_1KB"]["misses"],
            f"=H{row}/F{row}",
            f"=(H{br}-H{row})/H{br}",
            cs["dm_2KB"]["misses"], cs["lru2_2KB"]["misses"], cs["dm_4KB"]["misses"],
            f"=Model_Parameters!$B$20+I{row}*Model_Parameters!$B$21",
            f"=H{row}*Model_Parameters!$B$21",
            f"=E{row}+O{row}",
        ]
        bg = LIGHT_BLUE if r["kernel_id"] == "V0" else (ACCENT_GREEN if r["kernel_id"] == "V5" else (ZEBRA if idx % 2 else "FFFFFF"))
        fill = PatternFill(start_color=bg, end_color=bg, fill_type="solid")
        for c, v in enumerate(vals, 1):
            cell = ws6.cell(row=row, column=c, value=v)
            cell.font = Font(name="Calibri", size=9.5, bold=(r["kernel_id"] in ("V0", "V5")))
            cell.fill = fill
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal=("left" if c == 4 else "center"), vertical="center")
        ws6.cell(row=row, column=9).number_format = "0.00%"
        ws6.cell(row=row, column=10).number_format = "0.00%"
        ws6.cell(row=row, column=14).number_format = "0.00"
        ws6.cell(row=row, column=15).number_format = "#,##0"
        ws6.cell(row=row, column=16).number_format = "#,##0"

    # Compact V0 vs V5 Cache Miss Summary Table for Chart (Rows 37..43)
    ws6.cell(row=36, column=1, value="Summary: Two-Pass (V0) vs. Single-Pass (V5) L1 Data-Cache Misses Across Array Sizes").font = Font(
        name="Calibri", size=11, bold=True, color=SLATE
    )
    h6s = ["N (Array Size)", "V0 1KB-DM Misses", "V5 1KB-DM Misses", "V0 2KB-DM Misses", "V5 2KB-DM Misses", "2KB Miss Reduction"]
    for c, h in enumerate(h6s, 1):
        ws6.cell(row=37, column=c, value=h)
    style_header_row(ws6, 37, len(h6s), fill_hex=SLATE)
    cache_ns = [64, 128, 256, 512, 1024, 2048]
    for idx_n, n_val in enumerate(cache_ns):
        srow = 38 + idx_n
        v0_r = 5 + idx_n * 5      # V0 is offset 0 per N (5 kernels per N: V0, V1, V3, V5, V6)
        v5_r = 5 + idx_n * 5 + 3  # V5 is offset 3 per N
        vals = [
            f"N={n_val} ({n_val*4}B)",
            f"=H{v0_r}", f"=H{v5_r}",
            f"=K{v0_r}", f"=K{v5_r}",
            f"=(D{srow}-E{srow})/D{srow}",
        ]
        for c, v in enumerate(vals, 1):
            cell = ws6.cell(row=srow, column=c, value=v)
            cell.font = Font(name="Calibri", size=10, bold=(c == 1))
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center")
        ws6.cell(row=srow, column=6).number_format = "0.00%"

    chart6 = BarChart()
    chart6.type = "col"
    chart6.style = 10
    chart6.title = "L1 Data-Cache Capacity Cliff: Two-Pass V0 vs. Single-Pass V5"
    chart6.y_axis.title = "L1 Cache Misses (Lower is Better)"
    chart6.x_axis.title = "Array Size (Working Set)"
    d6 = Reference(ws6, min_col=2, max_col=5, min_row=37, max_row=43)
    c6 = Reference(ws6, min_col=1, min_row=38, max_row=43)
    chart6.add_data(d6, titles_from_data=True)
    chart6.set_categories(c6)
    chart6.width = 20
    chart6.height = 10
    ws6.add_chart(chart6, "H36")
    autofit_columns(ws6, min_w=10, max_w=24)

    # =========================================================================
    # SHEET 8: RISCV_Cross_ISA (25 runs, RARS 1.6 RV32FD vs MIPS32)
    # =========================================================================
    ws7 = wb.create_sheet("RISCV_Cross_ISA")
    style_title(
        ws7,
        "Cross-ISA Validation: RISC-V RV32FD (RARS 1.6) vs. MIPS32 (MARS 4.5)",
        "Exact dynamic instruction comparison for V0, V3, V5, V5-FMA (fmadd.d/fnmsub.d), and V6 across N = 5..100 | 100% live Excel formulas",
        16,
    )
    h7 = [
        "N", "RISC-V Kernel", "MIPS Equiv", "Precision", "RV32FD Dyn IC",
        "RV Static (w)", "RV ALU", "RV Mem (lw)", "RV Branch", "RV FP (F/D)",
        "RV FMA Ops", "MIPS Equiv IC", "MIPS Static (w)", "ISA Red. vs Same MIPS",
        "Total Red. vs MIPS V0", "Speedup vs MIPS V0"
    ]
    for c, h in enumerate(h7, 1):
        ws7.cell(row=4, column=c, value=h)
    style_header_row(ws7, 4, len(h7))

    mips_v0_col_by_n = {}
    for idx, r in enumerate(riscv_data):
        row = 5 + idx
        if r["rv_id"] == "RV-V0":
            mips_v0_col_by_n[r["N"]] = row
        base_v0_r = mips_v0_col_by_n[r["N"]]
        rk = r["rv_kernel"]
        vals = [
            r["N"], r["rv_id"], r["mips_equiv"], r["precision"],
            rk["total"], rk["static"], rk["alu"], rk["memory"], rk["branch"],
            rk["fp"], rk["fmadd"], r["mips_equiv_ic"], r["mips_equiv_static"],
            f"=(L{row}-E{row})/L{row}",
            f"=(L{base_v0_r}-E{row})/L{base_v0_r}",
            f"=L{base_v0_r}/E{row}",
        ]
        bg = ACCENT_GREEN if r["rv_id"] == "RV-V5-FMA" else (LIGHT_BLUE if r["rv_id"] == "RV-V0" else (ZEBRA if idx % 2 else "FFFFFF"))
        fill = PatternFill(start_color=bg, end_color=bg, fill_type="solid")
        for c, v in enumerate(vals, 1):
            cell = ws7.cell(row=row, column=c, value=v)
            cell.font = Font(name="Calibri", size=9.5, bold=(r["rv_id"] in ("RV-V0", "RV-V5-FMA")))
            cell.fill = fill
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center")
        ws7.cell(row=row, column=14).number_format = "0.00%"
        ws7.cell(row=row, column=15).number_format = "0.00%"
        ws7.cell(row=row, column=16).number_format = '0.00"x"'

    # Build clean 6-row N=50 mini table at rows 32..37 so chart titles come directly from header row
    ws7.cell(row=31, column=1, value="N = 50 Head-to-Head Cross-ISA Summary (MIPS32 vs. RISC-V RV32FD)").font = Font(
        name="Calibri", size=11, bold=True, color=SLATE
    )
    h7s = ["Kernel", "MIPS32 Dyn IC", "RISC-V RV32FD Dyn IC", "ISA Savings %", "Speedup vs MIPS V0"]
    for c, h in enumerate(h7s, 1):
        ws7.cell(row=32, column=c, value=h)
    style_header_row(ws7, 32, len(h7s), fill_hex=SLATE)
    for k_idx in range(5):
        src_r = 20 + k_idx
        dst_r = 33 + k_idx
        vals = [f"=B{src_r}", f"=L{src_r}", f"=E{src_r}", f"=N{src_r}", f"=P{src_r}"]
        for c, v in enumerate(vals, 1):
            cell = ws7.cell(row=dst_r, column=c, value=v)
            cell.font = Font(name="Calibri", size=10, bold=(c == 1 or k_idx == 3))
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center")
        ws7.cell(row=dst_r, column=4).number_format = "0.00%"
        ws7.cell(row=dst_r, column=5).number_format = '0.00"x"'

    chart7 = BarChart()
    chart7.type = "col"
    chart7.style = 10
    chart7.title = "Cross-ISA Dynamic Instructions at N = 50 (MIPS32 vs. RISC-V RV32FD)"
    chart7.y_axis.title = "Pure-Kernel Dynamic Instructions"
    chart7.x_axis.title = "Kernel Variant"
    d7 = Reference(ws7, min_col=2, max_col=3, min_row=32, max_row=37)
    c7 = Reference(ws7, min_col=1, min_row=33, max_row=37)
    chart7.add_data(d7, titles_from_data=True)
    chart7.set_categories(c7)
    chart7.width = 20
    chart7.height = 10
    ws7.add_chart(chart7, "G31")

    # Direct RARS 1.6 L1D Cache Verification Table (Rows 40..47)
    rv_cache_rows = riscv_obj.get("cache_check", [])
    if rv_cache_rows:
        ws7.cell(row=40, column=1, value="Direct RARS 1.6 L1 Data-Cache Measurement (N = 1024 & 2048, 16 B Blocks)").font = Font(
            name="Calibri", size=11, bold=True, color=SLATE
        )
        h7c = ["N", "RISC-V Kernel", "Dyn IC", "Data Loads (lw)", "2KB-DM Misses", "2KB-2Way Misses", "Miss Red. vs RV-V0"]
        for c, h in enumerate(h7c, 1):
            ws7.cell(row=41, column=c, value=h)
        style_header_row(ws7, 41, len(h7c), fill_hex=SLATE)
        rv_v0_c_row = {}
        for idx_c, rc in enumerate(rv_cache_rows):
            r_c = 42 + idx_c
            if rc["rv_id"] == "RV-V0":
                rv_v0_c_row[rc["N"]] = r_c
            b_rc = rv_v0_c_row[rc["N"]]
            vals = [
                rc["N"], rc["rv_id"], rc["kernel_ic"], rc["kernel_lw"],
                rc["caches"]["dm_2KB"]["misses"], rc["caches"]["lru2_2KB"]["misses"],
                f"=(E{b_rc}-E{r_c})/E{b_rc}",
            ]
            for c, v in enumerate(vals, 1):
                cell = ws7.cell(row=r_c, column=c, value=v)
                cell.font = Font(name="Calibri", size=10, bold=(rc["rv_id"] == "RV-V5-FMA"))
                cell.border = THIN_BORDER
                cell.alignment = Alignment(horizontal="center", vertical="center")
            ws7.cell(row=r_c, column=7).number_format = "0.00%"

    autofit_columns(ws7, min_w=10, max_w=22)

    for ws in wb.worksheets:
        ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
        ws.page_setup.paperSize = ws.PAPERSIZE_LETTER
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0

    out_path = RESULTS_DIR / "MIPS_Profiling_Results.xlsx"
    wb.save(out_path)
    print(f"Created {out_path} with 8 sheets and 100% live formulas!")


if __name__ == "__main__":
    main()
