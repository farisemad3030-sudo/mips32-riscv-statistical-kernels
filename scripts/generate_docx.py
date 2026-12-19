#!/usr/bin/env python3
"""
Generates Team_Responsibilities.docx detailing each team member's
contributions and file ownership for ECE 342 (Fall 2026).
"""

from datetime import datetime
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent.parent

NAVY_HEX = "1B365D"
SLATE_HEX = "2C5282"
LIGHT_BG = "EBF3FA"
ZEBRA_BG = "F7FAFC"
NAVY_RGB = RGBColor(0x1B, 0x36, 0x5D)
SLATE_RGB = RGBColor(0x2C, 0x52, 0x82)
GRAY_RGB = RGBColor(0x4A, 0x55, 0x68)


def set_cell_bg(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def style_table_borders(table, color="CBD5E0"):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def add_section_heading(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = "Calibri"
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.color.rgb = NAVY_RGB
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "2")
    bottom.set(qn("w:color"), NAVY_HEX)
    pBdr.append(bottom)
    pPr.append(pBdr)
    return p


def build_docx(members=None):
    if members is None:
        members = [
            {
                "name": "Faris Emad",
                "id": "241002282",
                "role": "Lead ISA Architect & Kernel Optimization",
                "contribution": "25%",
                "files": "src/kernels/v0..v3*.asm, src/riscv/rv_*.s, src/mips_stat_profiler_interactive.asm",
                "tasks": [
                    "Defined the research question, project scope, and completed the course registration form.",
                    "Designed and implemented MIPS32 kernels V0-V3 and the interactive QtSPIM/MARS driver (Modes 0-7) for interactive testing and verification.",
                    "Ported five statistical kernels (RV-V0, RV-V3, RV-V5, RV-V5-FMA using fmadd.d/fnmsub.d, and RV-V6) to RISC-V RV32FD in RARS 1.6.",
                    "Authored the Methodology (Section III) and Conclusion (Section VI) sections of the IEEE conference paper.",
                ],
            },
            {
                "name": "Omar Mohsen Ahmed",
                "id": "241001862",
                "role": "Unrolling, Welford & Numerical Stability",
                "contribution": "25%",
                "files": "src/kernels/v4..v6*.asm, results/stability_data.json",
                "tasks": [
                    "Implemented 4x loop unrolling with scalar epilogue (V4), 64-bit IEEE-754 double-precision single-pass (V5), and Welford's online kernel (V6).",
                    "Designed the catastrophic cancellation stress test (mean offsets M = 0 to 1,000,000) across MIPS32 (MARS + SPIM) and RISC-V RV-V5-FMA.",
                    "Verified exact ground-truth outputs across all 280 experimental configurations (497 total executions across MARS 4.5, SPIM 8.0, and RARS 1.6).",
                    "Authored the Numerical Stability Analysis (Section IV.D) and Limitations discussion in the IEEE paper.",
                ],
            },
            {
                "name": "Omar Khaled",
                "id": "241001323",
                "role": "Profiling, L1 Cache Simulation & Excel",
                "contribution": "25%",
                "files": "scripts/MarsProfiler.java, RarsProfiler.java, run_*.py, results/MIPS_Profiling_Results.xlsx",
                "tasks": [
                    "Built MarsProfiler.java (with trace-driven cycle-accurate 5-stage+COP1 scoreboard pipeline and 5-geometry L1D cache simulation) and RarsProfiler.java (with L1D cache observer).",
                    "Built automated Python harnesses (run_benchmarks.py, run_advanced_experiments.py) executing all 280 configurations (497 simulator runs).",
                    "Constructed the 8-sheet Excel workbook (MIPS_Profiling_Results.xlsx) with Model_Parameters, 100% live formulas (including exact cycle accounting), L1 cache & RISC-V tabs, and native charts.",
                    "Authored Experimental Results (Sections IV.A-C, IV.E) and single-cycle/waste/pipelined/cache analytical models.",
                ],
            },
            {
                "name": "Moaz Saber",
                "id": "241001863",
                "role": "Visualization, Literature & Paper Editing",
                "contribution": "25%",
                "files": "scripts/generate_figures.py, figures/*, paper/*, docs/*, README.md, website/",
                "tasks": [
                    "Conducted the literature review across 16 IEEE/ACM/RISC-V/numerical-analysis sources and compiled the BibTeX database.",
                    "Generated all 6 publication-grade vector figures (architecture, scaling, instruction mix, Pareto trade-off, stability, and L1 cache + RISC-V).",
                    "Formatted, proofread, and compiled the 6-page IEEE double-column conference paper (IEEEtran LaTeX), technical documentation, and companion web interface.",
                    "Recorded and edited the QtSPIM/MARS/RARS experiment video (ECE342_Experiment_Recording.mp4) and coordinated final submission packaging.",
                ],
            },
        ]

    doc = docx.Document()
    doc.core_properties.author = "ECE 342 Team"
    doc.core_properties.title = "ECE 342 Team Member Responsibilities & Contribution Statement"
    doc.core_properties.comments = "Fall 2026 Computer Organization Project"
    now = datetime(2026, 12, 19, 15, 30, 0)
    doc.core_properties.created = now
    doc.core_properties.modified = now
    for sec in doc.sections:
        sec.top_margin = Inches(0.55)
        sec.bottom_margin = Inches(0.55)
        sec.left_margin = Inches(0.7)
        sec.right_margin = Inches(0.7)

    # Header Banner
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_after = Pt(2)
    r1 = title_p.add_run("ECE 342 — COMPUTER ORGANIZATION (FALL 2026)\n")
    r1.font.name = "Calibri"
    r1.font.size = Pt(11)
    r1.font.bold = True
    r1.font.color.rgb = SLATE_RGB

    r2 = title_p.add_run("Team Member Responsibilities & Contribution Statement")
    r2.font.name = "Calibri"
    r2.font.size = Pt(18)
    r2.font.bold = True
    r2.font.color.rgb = NAVY_RGB

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_p.paragraph_format.space_after = Pt(10)
    r3 = sub_p.add_run(
        "Project Title: Software Optimization and Dynamic Instruction Profiling for MIPS32 Statistical Kernels\n"
        "Instructor: Dr. Zainab Hassan Hassan  |  Department of Computer Engineering  |  Submission Date: December 2026"
    )
    r3.font.name = "Calibri"
    r3.font.size = Pt(10)
    r3.font.italic = True
    r3.font.color.rgb = GRAY_RGB

    # Section 1: Summary Matrix
    add_section_heading(doc, "1. Team Roster & Responsibility Matrix")

    tbl = doc.add_table(rows=1 + len(members), cols=5)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_table_borders(tbl)

    headers = ["Team Member", "Student ID", "Primary Role", "Owned Deliverables / Files", "Share"]
    widths = [Inches(1.45), Inches(0.95), Inches(1.65), Inches(2.25), Inches(0.6)]
    for i, h in enumerate(headers):
        cell = tbl.rows[0].cells[i]
        cell.width = widths[i]
        set_cell_bg(cell, NAVY_HEX)
        set_cell_margins(cell, 90, 90, 100, 100)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.font.name = "Calibri"
        run.font.size = Pt(10)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for idx, m in enumerate(members):
        row = tbl.rows[idx + 1]
        vals = [m["name"], m["id"], m["role"], m["files"], m["contribution"]]
        bg = ZEBRA_BG if idx % 2 else "FFFFFF"
        for i, v in enumerate(vals):
            cell = row.cells[i]
            cell.width = widths[i]
            set_cell_bg(cell, bg)
            set_cell_margins(cell, 70, 70, 90, 90)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i in (1, 4) else WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(v)
            run.font.name = "Calibri"
            run.font.size = Pt(9.5)
            run.font.bold = (i == 0)

    # Section 2: Detailed Breakdown per Member
    add_section_heading(doc, "2. Detailed Individual Contributions")

    for idx, m in enumerate(members, 1):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.keep_with_next = True
        rn = p.add_run(f"Member {idx}: {m['name']} ({m['id']}) — {m['role']} [{m['contribution']}]")
        rn.font.name = "Calibri"
        rn.font.size = Pt(10.5)
        rn.font.bold = True
        rn.font.color.rgb = SLATE_RGB

        for task in m["tasks"]:
            bp = doc.add_paragraph(style="List Bullet")
            bp.paragraph_format.space_before = Pt(0.5)
            bp.paragraph_format.space_after = Pt(1.5)
            rt = bp.add_run(task)
            rt.font.name = "Calibri"
            rt.font.size = Pt(9.5)

    # Section 3: Academic Integrity & Individual Submission Declaration
    add_section_heading(doc, "3. Declaration of Verification & Individual Submission")
    decl = doc.add_paragraph()
    decl.paragraph_format.space_after = Pt(6)
    rd = decl.add_run(
        "We confirm that every experimental measurement reported in our IEEE paper and 8-sheet Excel workbook "
        "was produced directly by executing our MIPS32 and RISC-V (RV32FD) assembly kernels in MARS 4.5, SPIM 8.0 "
        "(QtSPIM engine), and RARS 1.6 with full reproducibility via scripts/run_benchmarks.py and "
        "scripts/run_advanced_experiments.py. All team members reviewed the complete project, understand every "
        "component for the oral discussion, and commit to submitting all required project files individually "
        "on the course portal prior to the 19 December 2026 deadline."
    )
    rd.font.name = "Calibri"
    rd.font.size = Pt(10)

    out_path = ROOT / "Team_Responsibilities.docx"
    doc.save(out_path)
    print(f"Created {out_path} successfully!")


if __name__ == "__main__":
    build_docx()
