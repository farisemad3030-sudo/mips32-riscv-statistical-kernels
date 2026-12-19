#!/usr/bin/env python3
"""
Single validated data-generation pipeline for website/.
Reads directly from archived results/*.json and kernel source files,
writes website/src/data/researchData.json and copies downloadable assets
to website/public/downloads/ without fabricating or altering any numbers.
"""

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
WEBSITE = ROOT / "website"
DATA_OUT = WEBSITE / "src" / "data" / "researchData.json"
DOWNLOADS = WEBSITE / "public" / "downloads"


def extract_block(path: Path, start_label: str, stop_labels: tuple[str, ...], max_lines: int = 34) -> str:
    lines = path.read_text().splitlines()
    start_idx = next((i for i, ln in enumerate(lines) if ln.strip().startswith(start_label)), None)
    if start_idx is None:
        raise ValueError(f"Label {start_label!r} not found in {path}")
    out = []
    for ln in lines[start_idx : start_idx + max_lines]:
        stripped = ln.strip()
        if out and any(stripped.startswith(stop) for stop in stop_labels):
            break
        out.append(ln)
    return "\n".join(out).rstrip()


def main() -> None:
    DATA_OUT.parent.mkdir(parents=True, exist_ok=True)
    DOWNLOADS.mkdir(parents=True, exist_ok=True)

    scaling = json.loads((RESULTS / "benchmark_data.json").read_text())
    dist = json.loads((RESULTS / "distribution_data.json").read_text())
    stability = json.loads((RESULTS / "stability_data.json").read_text())
    cache = json.loads((RESULTS / "cache_data.json").read_text())
    riscv = json.loads((RESULTS / "riscv_data.json").read_text())

    # Extract assembly loop excerpts dynamically by label
    snippets = {
        "v0_pass2": extract_block(ROOT / "src" / "kernels" / "v0_baseline_2pass.asm", "v0_pass2_loop:", ("kernel_end:",)),
        "v3_loop": extract_block(ROOT / "src" / "kernels" / "v3_singlepass_unrolled2x.asm", "v3_loop:", ("v3_rem:",)),
        "v5_double": extract_block(ROOT / "src" / "kernels" / "v5_singlepass_double_2x.asm", "v5_loop:", ("v5_rem:",)),
        "v6_welford": extract_block(ROOT / "src" / "kernels" / "v6_welford_singlepass.asm", "v6_loop:", ("kernel_end:",)),
        "rv_fma": extract_block(ROOT / "src" / "riscv" / "rv_v5_fma_double_2x.s", "rv5f_loop:", ("rv5f_rem:",))
        + "\n...\n"
        + extract_block(ROOT / "src" / "riscv" / "rv_v5_fma_double_2x.s", "rv5f_fin:", ("kernel_end:",)),
    }

    scaling_slim = [
        {
            "N": r["N"],
            "kernel_id": r["kernel_id"],
            "kernel_name": r["kernel_name"],
            "precision": r["precision"],
            "passes": r["passes"],
            "unroll_factor": r["unroll_factor"],
            "kernel": {k: v for k, v in r["kernel"].items() if k != "mnemonics"},
            "pipeline": r["pipeline"],
            "sim_pipeline_speedup": r["sim_pipeline_speedup"],
            "ic_reduction_pct": r["ic_reduction_pct"],
            "single_cycle_speedup": r["single_cycle_speedup"],
            "verified": r["verified"],
        }
        for r in scaling
    ]

    riscv_slim = {
        "scaling": [
            {
                "N": r["N"],
                "rv_id": r["rv_id"],
                "mips_equiv": r["mips_equiv"],
                "name": r["name"],
                "precision": r["precision"],
                "rv_kernel": {k: v for k, v in r["rv_kernel"].items() if k != "mnemonics"},
                "reduction_vs_same_mips_pct": r["reduction_vs_same_mips_pct"],
                "speedup_vs_mips_v0": r["speedup_vs_mips_v0"],
                "verified": r["verified"],
            }
            for r in riscv["scaling"]
        ],
        "stability_check": riscv["stability_check"],
        "cache_check": riscv["cache_check"],
    }

    payload = {
        "meta": {
            "title": "Software Optimization and Dynamic Instruction Profiling for MIPS32 Statistical Kernels",
            "subtitle": "Balancing Loop Unrolling, Single-Pass Traversal, L1 Data-Cache Locality, Cross-ISA RISC-V (RV32FD) Porting, and IEEE-754 Numerical Stability",
            "course": "ECE 342 — Computer Organization (Fall 2026)",
            "instructor": "Dr. Zainab Hassan Hassan",
            "repo_url": "https://github.com/farisemad3030-sudo/mips32-riscv-statistical-kernels",
            "total_configs": 280,
            "total_runs": 497,
            "authors": [
                {
                    "name": "Faris Emad",
                    "id": "241002282",
                    "role": "Lead ISA Architect & Kernel Optimization",
                    "owned": "src/kernels/v0–v3, src/riscv/rv_*.s, interactive QtSPIM driver, Methodology & Conclusion",
                },
                {
                    "name": "Omar Mohsen Ahmed",
                    "id": "241001862",
                    "role": "Unrolling, Welford & Numerical Stability",
                    "owned": "src/kernels/v4–v6, catastrophic cancellation sweep (M=0..1e6), cross-simulator verification",
                },
                {
                    "name": "Omar Khaled",
                    "id": "241001323",
                    "role": "Profiling, Scoreboard Pipeline & L1D Cache",
                    "owned": "MarsProfiler.java, RarsProfiler.java, automated benchmark runners, 8-sheet live Excel workbook",
                },
                {
                    "name": "Moaz Saber",
                    "id": "241001863",
                    "role": "Visualization, Literature & Paper Editing",
                    "owned": "Publication-grade figures, 6-page IEEEtran LaTeX paper, 16 BibTeX refs, documentation & demo",
                },
            ],
        },
        "scaling": scaling_slim,
        "distribution_summary": dist["summary"],
        "stability": [
            {
                "offset": r["offset"],
                "kernel_id": r["kernel_id"],
                "mars_var": r["mars_var"],
                "var_rel_error_pct": r["var_rel_error_pct"],
            }
            for r in stability
        ],
        "cache": cache,
        "riscv": riscv_slim,
        "snippets": snippets,
    }

    DATA_OUT.write_text(json.dumps(payload, separators=(",", ":")))

    # Sync downloadable artifacts to public/downloads/
    copies = [
        (ROOT / "paper" / "IEEE_Paper.pdf", DOWNLOADS / "IEEE_Paper.pdf"),
        (ROOT / "paper" / "references.bib", DOWNLOADS / "references.bib"),
        (ROOT / "results" / "MIPS_Profiling_Results.xlsx", DOWNLOADS / "MIPS_Profiling_Results.xlsx"),
        (ROOT / "Team_Responsibilities.docx", DOWNLOADS / "Team_Responsibilities.docx"),
        (ROOT / "CITATION.cff", DOWNLOADS / "CITATION.cff"),
        (RESULTS / "benchmark_data.json", DOWNLOADS / "benchmark_data.json"),
        (RESULTS / "cache_data.json", DOWNLOADS / "cache_data.json"),
        (RESULTS / "riscv_data.json", DOWNLOADS / "riscv_data.json"),
        (RESULTS / "stability_data.json", DOWNLOADS / "stability_data.json"),
        (RESULTS / "distribution_data.json", DOWNLOADS / "distribution_data.json"),
        (ROOT / "docs" / "assets" / "ECE342_Experiment_Recording.mp4", DOWNLOADS / "ECE342_Experiment_Recording.mp4"),
        (ROOT / "docs" / "assets" / "experiment-video-poster.jpg", DOWNLOADS / "experiment-video-poster.jpg"),
    ]
    for src, dst in copies:
        shutil.copy2(src, dst)

    print(f"Synced {DATA_OUT} ({DATA_OUT.stat().st_size // 1024} KB) and {len(copies)} downloadable files.")


if __name__ == "__main__":
    main()
