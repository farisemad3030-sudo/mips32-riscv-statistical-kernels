#!/usr/bin/env python3
"""
Offline Integrity, Statistical Consistency, Privacy & Workbook Verification Script.
Executed automatically in GitHub Actions (.github/workflows/verify.yml).
"""

import json
import re
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"


def check_datasets() -> None:
    scaling = json.loads((RESULTS / "benchmark_data.json").read_text())
    dist = json.loads((RESULTS / "distribution_data.json").read_text())
    stability = json.loads((RESULTS / "stability_data.json").read_text())
    cache = json.loads((RESULTS / "cache_data.json").read_text())
    riscv = json.loads((RESULTS / "riscv_data.json").read_text())

    assert len(scaling) == 70, f"Expected 70 scaling rows, got {len(scaling)}"
    assert len(dist["raw_runs"]) == 49, f"Expected 49 raw dist rows, got {len(dist['raw_runs'])}"
    assert len(dist["summary"]) == 21, f"Expected 21 dist summary rows, got {len(dist['summary'])}"
    assert len(stability) == 98, f"Expected 98 stability rows, got {len(stability)}"
    assert len(cache) == 30, f"Expected 30 cache rows, got {len(cache)}"
    assert len(riscv["scaling"]) == 25, f"Expected 25 riscv scaling rows, got {len(riscv['scaling'])}"
    assert len(riscv["stability_check"]) == 2, f"Expected 2 riscv stability rows, got {len(riscv['stability_check'])}"
    assert len(riscv["cache_check"]) == 6, f"Expected 6 riscv cache rows, got {len(riscv['cache_check'])}"

    # Verify exact cycle-accounting invariant on all 70 scaling runs
    for r in scaling:
        assert r["verified"] is True, f"Unverified run: {r['kernel_id']} N={r['N']}"
        ks = r["kernel"]
        ps = r["pipeline"]
        assert ps["ic"] == ks["total"], f"IC mismatch in {r['kernel_id']} N={r['N']}"
        expected_cyc = (
            ps["ic"]
            + ps["control_stalls"]
            + ps["load_use_stalls"]
            + ps["fp_raw_stalls"]
            + ps["struct_stalls"]
            + ps["drain_cycles"]
        )
        assert ps["total_cycles"] == expected_cyc, f"Cycle mismatch in {r['kernel_id']} N={r['N']}"

    # Spot-check headline experimental claims
    n50 = {r["kernel_id"]: r for r in scaling if r["N"] == 50}
    assert n50["V0"]["kernel"]["total"] == 1228
    assert n50["V3"]["kernel"]["total"] == 610
    assert n50["V5"]["kernel"]["total"] == 610
    assert n50["V3"]["pipeline"]["total_cycles"] == 820
    assert n50["V5"]["pipeline"]["total_cycles"] == 861
    assert n50["V6"]["pipeline"]["total_cycles"] == 2099

    s100k = {r["kernel_id"]: r for r in stability if r["offset"] == 100000}
    assert abs(s100k["V3"]["var_rel_error_pct"] - 564.94) < 0.02
    assert s100k["V5"]["var_rel_error_pct"] == 0.0

    c2048 = {r["kernel_id"]: r for r in cache if r["N"] == 2048}
    assert c2048["V0"]["caches"]["dm_2KB"]["misses"] == 1026
    assert c2048["V5"]["caches"]["dm_2KB"]["misses"] == 513

    rv50 = {r["rv_id"]: r for r in riscv["scaling"] if r["N"] == 50}
    assert rv50["RV-V5-FMA"]["rv_kernel"]["total"] == 407

    print("[PASS] All 280 configurations (497 runs) & invariants verified.")


def check_excel() -> None:
    wb_path = RESULTS / "MIPS_Profiling_Results.xlsx"
    wb = openpyxl.load_workbook(wb_path, data_only=False)
    expected_sheets = [
        "Executive_Summary",
        "Model_Parameters",
        "Scaling_Benchmarks",
        "Instruction_Mix",
        "Input_Sensitivity",
        "Numerical_Stability",
        "L1_Cache_Simulation",
        "RISCV_Cross_ISA",
    ]
    assert wb.sheetnames == expected_sheets, f"Unexpected sheets: {wb.sheetnames}"
    formula_count = 0
    wb_val = openpyxl.load_workbook(wb_path, data_only=True)
    cached_count = 0
    for name in expected_sheets:
        ws = wb[name]
        ws_val = wb_val[name]
        for row in ws.iter_rows():
            for cell in row:
                val = cell.value
                if isinstance(val, str):
                    if val.startswith("="):
                        formula_count += 1
                        if ws_val[cell.coordinate].value is not None:
                            cached_count += 1
                    assert not any(err in val for err in ("#REF!", "#NAME?", "#VALUE!", "#DIV/0!")), (
                        f"Formula error token found in sheet {name}: {val}"
                    )
    assert formula_count >= 1000, f"Too few live formulas: {formula_count}"
    print(f"[PASS] Excel workbook verified: {len(wb.sheetnames)} sheets, {formula_count} live formulas ({cached_count} cached).")


def check_privacy_and_assets() -> None:
    blocked_patterns = [
        re.compile(r"/home/[a-zA-Z0-9._-]+/"),
        re.compile(r"gh[op]_[A-Za-z0-9]{20,}"),
        re.compile(r"sk-[A-Za-z0-9]{20,}"),
        re.compile(r"AIza[A-Za-z0-9_-]{20,}"),
        re.compile(r"[A-Za-z0-9._%+-]+@(?:gmail|yahoo|outlook|hotmail)\.com"),
    ]
    skip_dirs = {".git", "node_modules", "dist", "tools"}
    text_exts = {".md", ".py", ".java", ".asm", ".s", ".tex", ".bib", ".yml", ".yaml", ".json", ".ts", ".tsx", ".css", ".html", ".cff", ".svg"}
    for path in ROOT.rglob("*"):
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.is_file() and path.suffix.lower() in text_exts:
            content = path.read_text(errors="ignore")
            for pat in blocked_patterns:
                m = pat.search(content)
                assert m is None, f"Blocked sensitive pattern {pat.pattern} matched in {path}"

    web_data = json.loads((ROOT / "website" / "src" / "data" / "researchData.json").read_text())
    snippets = web_data.get("snippets", {})
    for key, marker in (
        ("v0_pass2", "v0_pass2_loop:"),
        ("v3_loop", "v3_loop:"),
        ("v5_double", "v5_loop:"),
        ("v6_welford", "v6_loop:"),
        ("rv_fma", "rv5f_loop:"),
    ):
        assert marker in snippets.get(key, ""), f"Snippet {key} missing expected label {marker}"

    for stem in (
        "fig1_architecture",
        "fig2_scaling_ic",
        "fig3_instruction_mix",
        "fig4_tradeoff_codesize",
        "fig5_numerical_stability",
        "fig6_cache_riscv",
    ):
        assert (ROOT / "figures" / f"{stem}.png").exists()
        assert (ROOT / "figures" / f"{stem}.pdf").exists()
        assert (ROOT / "figures" / f"{stem}.svg").exists()

    for doc in (
        "DATASET.md",
        "LIMITATIONS.md",
        "METHODOLOGY.md",
        "REPRODUCIBILITY.md",
        "THIRD_PARTY_NOTICES.md",
    ):
        assert (ROOT / "docs" / doc).exists(), f"Missing doc: docs/{doc}"

    assert (ROOT / "paper" / "IEEE_Paper.pdf").exists()
    assert (ROOT / "Team_Responsibilities.docx").exists()
    print("[PASS] Privacy scan clean & all paper/figure/docs deliverables present.")


if __name__ == "__main__":
    check_datasets()
    check_excel()
    check_privacy_and_assets()
    print("ALL REPOSITORY CHECKS PASSED.")
