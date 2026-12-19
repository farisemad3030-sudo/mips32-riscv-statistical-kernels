#!/usr/bin/env python3
"""
Generates Team_Responsibilities.docx detailing each team member's specific
contributions, file ownership, and deliverable coverage for ECE 342 (Fall 2026).
"""

from datetime import datetime
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent.parent

FONT_FAMILY = "Arial"
NAVY_HEX = "1B365D"
SLATE_HEX = "2C5282"
LIGHT_BG = "EBF3FA"
ZEBRA_BG = "F7FAFC"
BORDER_HEX = "CBD5E0"
NAVY_RGB = RGBColor(0x1B, 0x36, 0x5D)
SLATE_RGB = RGBColor(0x2C, 0x52, 0x82)
GRAY_RGB = RGBColor(0x4A, 0x55, 0x68)
DARK_RGB = RGBColor(0x1A, 0x20, 0x2C)


def set_cell_bg(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def set_cell_margins(cell, top=42, bottom=42, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_borders(cell, **edges):
    """Set specific cell borders. Each kwarg maps edge -> (val, sz, color)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for edge, spec in edges.items():
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), spec[0])
        el.set(qn("w:sz"), str(spec[1]))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), spec[2])
        tcBorders.append(el)
    tcPr.append(tcBorders)


def set_table_col_widths(table, widths_in):
    """Enforce exact fixed column widths in both Microsoft Word and LibreOffice."""
    table.autofit = False
    dxa_widths = [int(round(w * 1440)) for w in widths_in]
    total_dxa = sum(dxa_widths)

    tblPr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout"):
        existing = tblPr.find(qn(tag))
        if existing is not None:
            tblPr.remove(existing)

    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)

    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

    tblGrid = table._tbl.tblGrid
    if tblGrid is not None:
        table._tbl.remove(tblGrid)
    new_grid = OxmlElement("w:tblGrid")
    for w_dxa in dxa_widths:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(w_dxa))
        new_grid.append(gc)
    tblPr.addnext(new_grid)

    for row in table.rows:
        for cell, w_dxa in zip(row.cells, dxa_widths):
            tcPr = cell._tc.get_or_add_tcPr()
            existing_w = tcPr.find(qn("w:tcW"))
            if existing_w is not None:
                tcPr.remove(existing_w)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(w_dxa))
            tcW.set(qn("w:type"), "dxa")
            tcPr.append(tcW)


def prevent_row_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def repeat_header_row(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def style_table_borders(table, color=BORDER_HEX):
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


def add_page_number_field(paragraph, field_name):
    run = paragraph.add_run()
    run.font.name = FONT_FAMILY
    run.font.size = Pt(8)
    run.font.color.rgb = GRAY_RGB
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {field_name} "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)


def add_section_heading(doc, text, space_before=8):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = FONT_FAMILY
    run.font.size = Pt(11)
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
                "role": "Lead ISA Architect & Kernel Design",
                "contribution": "25%",
                "files": "src/kernels/v0..v3*.asm, src/riscv/rv_*.s, src/mips_stat_profiler_interactive.asm, README.md",
                "tasks": [
                    "Formulated the research question, registered the project proposal, and structured the repository layout and root README.md for standalone reproducibility.",
                    "Designed, commented, and verified MIPS32 kernels V0 (two-pass baseline), V1 (fused single-pass), V2 (2x unrolled), V3 (2x unrolled + register-hoisted), and the 7-mode interactive QtSPIM/MARS driver (src/mips_stat_profiler_interactive.asm).",
                    "Implemented all five RISC-V RV32FD cross-ISA kernels in RARS 1.6 (rv_v0_baseline.s, rv_v3_single_pass_2x.s, rv_v5_double_2x.s, rv_v5_double_fma_2x.s with fmadd.d/fnmsub.d, and rv_v6_welford.s).",
                    "Authored Abstract, Section III (Methodology & Kernel Architecture), and Section VI (Conclusion) in paper/main.tex, and co-led live QtSPIM experiment capture.",
                ],
            },
            {
                "name": "Omar Mohsen Ahmed",
                "id": "241001862",
                "role": "Unrolling, Welford & Stability",
                "contribution": "25%",
                "files": "src/kernels/v4..v6*.asm, results/stability_data.json, results/distribution_data.json",
                "tasks": [
                    "Designed, commented, and verified MIPS32 kernels V4 (4x loop unrolling with scalar epilogue), V5 (64-bit IEEE-754 double-precision single-pass 2x), and V6 (Welford's online algorithm).",
                    "Built the catastrophic cancellation stress suite across 14 mean offsets (M = 0 to 1,000,000) in MIPS32 (MARS 4.5 + SPIM 8.0) and RISC-V RV-V5-FMA (RARS 1.6), measuring the 564.94% single-precision failure at M = 100,000 vs. 0.00% error in V5/V6.",
                    "Executed input-distribution sensitivity runs (7 distributions x 7 kernels = 49 runs) and verified numerical ground truth against Python float64 across all 280 configurations (497 total runs).",
                    "Authored Section IV.D (Numerical Stability Analysis) and Section V (Limitations & Threats to Validity) in paper/main.tex and docs/LIMITATIONS.md.",
                ],
            },
            {
                "name": "Omar Khaled",
                "id": "241001323",
                "role": "Profilers, Cache Sim & Excel",
                "contribution": "25%",
                "files": "scripts/MarsProfiler.java, RarsProfiler.java, run_*.py, verify_repo.py, results/MIPS_Profiling_Results.xlsx",
                "tasks": [
                    "Developed MarsProfiler.java (MIPS32 instruction-class profiling, trace-driven 5-stage + COP1 scoreboard pipeline model, and 5-geometry L1D cache simulator) and RarsProfiler.java (RV32FD instruction and L1D cache observer).",
                    "Built automated benchmark drivers (scripts/run_benchmarks.py, scripts/run_advanced_experiments.py) and offline integrity checks (scripts/verify_repo.py) reproducing all 280 configurations (497 runs) across MARS 4.5, SPIM 8.0, and RARS 1.6.",
                    "Constructed results/MIPS_Profiling_Results.xlsx (8 linked sheets, Model_Parameters tab, 1,189 live formulas with cached values, zero formula errors, and 4 native charts).",
                    "Authored Sections IV.A-C and IV.E (Scaling, Pipeline CPI Reversal, Sensitivity, L1D Cache & RISC-V Analysis) in paper/main.tex and docs/DATASET.md.",
                ],
            },
            {
                "name": "Moaz Saber",
                "id": "241001863",
                "role": "Figures, Literature, Paper & Video",
                "contribution": "25%",
                "files": "scripts/generate_figures.py, figures/*, paper/*, docs/*, ECE342_Experiment_Recording.mp4",
                "tasks": [
                    "Conducted the literature survey across 16 IEEE, ACM, RISC-V, and numerical-analysis references (paper/references.bib) and authored Section I (Introduction) and Section II (Related Work).",
                    "Implemented scripts/generate_figures.py to generate all 6 publication-grade figures (fig1_architecture through fig6_cache_riscv) in PNG, PDF, and SVG formats directly from archived JSON measurements.",
                    "Typeset, edited, and compiled the 6-page IEEEtran double-column conference paper (paper/IEEE_Paper.pdf), supporting documentation (docs/METHODOLOGY.md, docs/REPRODUCIBILITY.md), and companion viewer (website/).",
                    "Produced and verified the 1080p experiment recording (ECE342_Experiment_Recording.mp4) capturing live QtSPIM, MARS 4.5, and RARS 1.6 runs, Excel metrics, and figures, and coordinated final packaging.",
                ],
            },
        ]

    deliverables = [
        (
            "Source Code & README",
            "Faris Emad,\nOmar Mohsen Ahmed",
            "Omar Khaled,\nMoaz Saber",
            "7 MIPS32 kernels (V0-V6), 7-mode QtSPIM/MARS interactive driver, 5 RISC-V RV32FD kernels, Java/Python profilers, and README.md. Commented, organized, and verified in QtSPIM 9.1.24, MARS 4.5, SPIM 8.0, and RARS 1.6.",
        ),
        (
            "Method, Data & Spreadsheet",
            "Omar Khaled,\nOmar Mohsen Ahmed",
            "Faris Emad,\nMoaz Saber",
            "280 configurations (497 runs) archived in 5 JSON files; unified 8-sheet workbook (results/MIPS_Profiling_Results.xlsx, 1,189 live formulas, 4 native charts); 6 labeled vector/raster figures traceable to source code.",
        ),
        (
            "IEEE Conference Paper (6 Pages)",
            "Moaz Saber\n(All 4 co-authored)",
            "All 4 Team\nMembers",
            "paper/IEEE_Paper.pdf (6 pages, IEEEtran double-column template): Abstract, Intro, Related Work (16 refs), Methodology, Results & Pipeline/Cache/RISC-V/Stability Discussion, Limitations, and Conclusion.",
        ),
        (
            "Experiment Video Recording",
            "Moaz Saber,\nFaris Emad",
            "Omar Mohsen Ahmed,\nOmar Khaled",
            "ECE342_Experiment_Recording.mp4 (2:32, 1920x1080 H.264): live QtSPIM 9.1.24 GUI/console verification, MARS 4.5 & RARS 1.6 profiler runs, stability stress test, and workbook/figure walkthrough.",
        ),
        (
            "Documentation & Reproducibility",
            "All 4 Team Members\n(Lead: Faris, Moaz)",
            "All 4 Team\nMembers",
            "Team_Responsibilities.docx, docs/METHODOLOGY.md, DATASET.md, REPRODUCIBILITY.md, LIMITATIONS.md, and scripts/verify_repo.py (automated invariant, formula, and output verification).",
        ),
    ]

    doc = docx.Document()
    doc.core_properties.author = "ECE 342 Team"
    doc.core_properties.title = "ECE 342 Team Member Responsibilities & Contribution Statement"
    doc.core_properties.subject = "ECE 342 Computer Organization (Fall 2026) — Project Deliverable"
    doc.core_properties.comments = "Nile University — Fall 2026 Computer Organization Project"
    now = datetime(2026, 12, 19, 16, 15, 0)
    doc.core_properties.created = now
    doc.core_properties.modified = now

    for sec in doc.sections:
        sec.page_width = Inches(8.5)
        sec.page_height = Inches(11.0)
        sec.top_margin = Inches(0.45)
        sec.bottom_margin = Inches(0.45)
        sec.left_margin = Inches(0.55)
        sec.right_margin = Inches(0.55)
        sec.footer_distance = Inches(0.22)

        footer = sec.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        fr1 = fp.add_run("Nile University — ECE 342 Computer Organization (Fall 2026)  |  Team Responsibilities  |  Page ")
        fr1.font.name = FONT_FAMILY
        fr1.font.size = Pt(8)
        fr1.font.color.rgb = GRAY_RGB
        add_page_number_field(fp, "PAGE")
        fr2 = fp.add_run(" of ")
        fr2.font.name = FONT_FAMILY
        fr2.font.size = Pt(8)
        fr2.font.color.rgb = GRAY_RGB
        add_page_number_field(fp, "NUMPAGES")

    # ── Page 1: Title Banner & Project Metadata Box ─────────────────────────
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(3)

    r_uni = title_p.add_run("NILE UNIVERSITY — ECE 342: COMPUTER ORGANIZATION (FALL 2026)\n")
    r_uni.font.name = FONT_FAMILY
    r_uni.font.size = Pt(9.5)
    r_uni.font.bold = True
    r_uni.font.color.rgb = SLATE_RGB

    r_title = title_p.add_run("Team Member Responsibilities & Contribution Statement")
    r_title.font.name = FONT_FAMILY
    r_title.font.size = Pt(15.5)
    r_title.font.bold = True
    r_title.font.color.rgb = NAVY_RGB

    # Accent Metadata Box
    meta_tbl = doc.add_table(rows=1, cols=1)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_col_widths(meta_tbl, [7.4])
    mcell = meta_tbl.rows[0].cells[0]
    set_cell_bg(mcell, LIGHT_BG)
    set_cell_margins(mcell, top=55, bottom=55, left=110, right=100)
    set_cell_borders(
        mcell,
        left=("single", 24, NAVY_HEX),
        top=("single", 4, BORDER_HEX),
        right=("single", 4, BORDER_HEX),
        bottom=("single", 4, BORDER_HEX),
    )
    mp = mcell.paragraphs[0]
    mp.paragraph_format.space_before = Pt(0)
    mp.paragraph_format.space_after = Pt(0)
    mp.paragraph_format.line_spacing = 1.15
    meta_lines = [
        ("Project Title: ", "Software Optimization and Dynamic Instruction Profiling for MIPS32 Statistical Kernels (with RISC-V RV32FD Cross-ISA Extension)\n"),
        ("Instructor: ", "Dr. Zainab Hassan Hassan   |   "),
        ("Submission Date: ", "19 December 2026   |   "),
        ("Team Size: ", "4 Members (Equal 25% Share)\n"),
        ("Repository: ", "https://github.com/farisemad3030-sudo/mips32-riscv-statistical-kernels"),
    ]
    for label, val in meta_lines:
        rl = mp.add_run(label)
        rl.font.name = FONT_FAMILY
        rl.font.size = Pt(8.5)
        rl.font.bold = True
        rl.font.color.rgb = NAVY_RGB
        rv = mp.add_run(val)
        rv.font.name = FONT_FAMILY
        rv.font.size = Pt(8.5)
        rv.font.color.rgb = DARK_RGB

    # ── Section 1: Team Roster & Primary File Ownership ─────────────────────
    add_section_heading(doc, "1. Team Roster & Primary File Ownership", space_before=9)

    tbl = doc.add_table(rows=2 + len(members), cols=5)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_table_borders(tbl)
    col_widths_1 = [1.35, 0.85, 1.50, 3.15, 0.55]
    set_table_col_widths(tbl, col_widths_1)

    headers = ["Team Member", "Student ID", "Primary Role", "Owned Source Files & Deliverables", "Share"]
    repeat_header_row(tbl.rows[0])
    prevent_row_split(tbl.rows[0])
    for i, h in enumerate(headers):
        cell = tbl.rows[0].cells[i]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_bg(cell, NAVY_HEX)
        set_cell_margins(cell, 55, 55, 70, 70)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(h)
        run.font.name = FONT_FAMILY
        run.font.size = Pt(8.5)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for idx, m in enumerate(members):
        row = tbl.rows[idx + 1]
        prevent_row_split(row)
        vals = [m["name"], m["id"], m["role"], m["files"], m["contribution"]]
        bg = ZEBRA_BG if idx % 2 else "FFFFFF"
        for i, v in enumerate(vals):
            cell = row.cells[i]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_bg(cell, bg)
            set_cell_margins(cell, 48, 48, 70, 70)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i in (1, 4) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            run = p.add_run(v)
            run.font.name = FONT_FAMILY
            run.font.size = Pt(8.3)
            run.font.bold = (i == 0)
            run.font.color.rgb = DARK_RGB

    tot_row = tbl.rows[len(members) + 1]
    prevent_row_split(tot_row)
    tot_vals = ["Total (4 Members)", "—", "Full Project Coverage", "All source code, data, paper, video & docs accounted for", "100%"]
    for i, v in enumerate(tot_vals):
        cell = tot_row.cells[i]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_bg(cell, LIGHT_BG)
        set_cell_margins(cell, 45, 45, 70, 70)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i in (1, 4) else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(v)
        run.font.name = FONT_FAMILY
        run.font.size = Pt(8.3)
        run.font.bold = True
        run.font.color.rgb = NAVY_RGB

    # ── Section 2: Deliverable Coverage & Cross-Review Matrix ───────────────
    add_section_heading(doc, "2. Deliverable Coverage & Cross-Review Matrix", space_before=10)

    dtbl = doc.add_table(rows=1 + len(deliverables), cols=4)
    dtbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_table_borders(dtbl)
    col_widths_2 = [1.35, 1.32, 1.32, 3.41]
    set_table_col_widths(dtbl, col_widths_2)

    d_headers = ["Submission Deliverable", "Lead Owner(s)", "Peer Reviewer(s)", "Concrete Artifacts & Verification Evidence"]
    repeat_header_row(dtbl.rows[0])
    prevent_row_split(dtbl.rows[0])
    for i, h in enumerate(d_headers):
        cell = dtbl.rows[0].cells[i]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_bg(cell, SLATE_HEX)
        set_cell_margins(cell, 52, 52, 70, 70)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(h)
        run.font.name = FONT_FAMILY
        run.font.size = Pt(8.5)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for idx, (deliv, lead, rev, evid) in enumerate(deliverables):
        row = dtbl.rows[idx + 1]
        prevent_row_split(row)
        bg = ZEBRA_BG if idx % 2 else "FFFFFF"
        for i, v in enumerate((deliv, lead, rev, evid)):
            cell = row.cells[i]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_bg(cell, bg)
            set_cell_margins(cell, 48, 48, 70, 70)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            run = p.add_run(v)
            run.font.name = FONT_FAMILY
            run.font.size = Pt(8.2)
            run.font.bold = (i == 0)
            run.font.color.rgb = NAVY_RGB if i == 0 else DARK_RGB

    # Clean explicit page break between Page 1 (Matrices) and Page 2 (Detailed Breakdown & Sign-Off)
    doc.add_page_break()

    # ── Page 2: Section 3 — Specific Individual Contributions ───────────────
    add_section_heading(doc, "3. Specific Individual Contributions", space_before=0)

    for idx, m in enumerate(members, 1):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10 if idx > 1 else 4)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        rn = p.add_run(f"Member {idx}: {m['name']} (ID: {m['id']}) — {m['role']}  [{m['contribution']}]")
        rn.font.name = FONT_FAMILY
        rn.font.size = Pt(10.2)
        rn.font.bold = True
        rn.font.color.rgb = SLATE_RGB

        for task in m["tasks"]:
            bp = doc.add_paragraph(style="List Bullet")
            bp.paragraph_format.space_before = Pt(1.0)
            bp.paragraph_format.space_after = Pt(2.5)
            bp.paragraph_format.line_spacing = 1.15
            rt = bp.add_run(task)
            rt.font.name = FONT_FAMILY
            rt.font.size = Pt(9.2)
            rt.font.color.rgb = DARK_RGB

    out_path = ROOT / "Team_Responsibilities.docx"
    doc.save(out_path)
    print(f"Created {out_path} successfully!")


if __name__ == "__main__":
    build_docx()
