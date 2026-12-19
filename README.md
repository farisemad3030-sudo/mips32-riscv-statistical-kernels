<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-light.svg">
  <img alt="MIPS32 and RISC-V RV32FD Statistical Kernel Optimization Hero Banner showing 280 configurations, 497 runs, 2.38x pipeline speedup, 0.000% V5 error, and 3.12x RISC-V FMA speedup" src="docs/assets/hero-dark.svg" width="100%">
</picture>

<br/>

# Software Optimization & Dynamic Instruction Profiling for MIPS32 Statistical Kernels

**Balancing Loop Unrolling, Single-Pass Traversal, L1 Data-Cache Locality, Cross-ISA RISC-V (`RV32FD`) Porting, and IEEE-754 Numerical Stability**

**Authors:** Faris Emad (`241002282`) · Omar Mohsen Ahmed (`241001862`) · Omar Khaled (`241001323`) · Moaz Saber (`241001863`)  
**Course:** ECE 342 — Computer Organization (Fall 2026) · **Instructor:** Dr. Zainab Hassan Hassan

[![Verify Integrity](https://img.shields.io/github/actions/workflow/status/farisemad3030-sudo/mips32-riscv-statistical-kernels/verify.yml?branch=main&label=Verify_CI&style=flat-square)](https://github.com/farisemad3030-sudo/mips32-riscv-statistical-kernels/actions/workflows/verify.yml)
[![Pages Live](https://img.shields.io/website?url=https%3A%2F%2Ffarisemad3030-sudo.github.io%2Fmips32-riscv-statistical-kernels%2F&label=GitHub_Pages&style=flat-square)](https://farisemad3030-sudo.github.io/mips32-riscv-statistical-kernels/)
[![License: MIT](https://img.shields.io/badge/License-MIT-38BDF8?style=flat-square)](LICENSE)
[![MIPS32](https://img.shields.io/badge/ISA-MIPS32-2DD4BF?style=flat-square)](src/kernels/)
[![RISC-V RV32FD](https://img.shields.io/badge/ISA-RISC--V_RV32FD-22C55E?style=flat-square)](src/riscv/)
[![Verified Runs](https://img.shields.io/badge/Experiments-280_Configs_%7C_497_Runs-38BDF8?style=flat-square)](docs/DATASET.md)

[Paper (IEEE PDF)](paper/IEEE_Paper.pdf) ·
[Interactive Website](https://farisemad3030-sudo.github.io/mips32-riscv-statistical-kernels/) ·
[Experiment Video (1080p)](https://farisemad3030-sudo.github.io/mips32-riscv-statistical-kernels/#experiment-video) ·
[Methodology](docs/METHODOLOGY.md) ·
[Datasets & Excel](results/MIPS_Profiling_Results.xlsx) ·
[Source Code](src/) ·
[Reproducibility](docs/REPRODUCIBILITY.md) ·
[Latest Release (`v1.0.0`)](https://github.com/farisemad3030-sudo/mips32-riscv-statistical-kernels/releases/tag/v1.0.0)

</div>

---

## Overview & Motivation

On fixed load-store RISC hardware such as **MIPS32**, textbook two-pass statistical kernels (`Sum, Mean, Min, Max, Population Variance, Standard Deviation`) suffer redundant `lw` memory accesses, duplicate integer-to-floating-point (`mtc1 + cvt.s.w`) conversions, and high loop-control overhead. Simply unrolling loops blindly or switching to textbook single-pass variance creates non-obvious trade-offs across **code footprint**, **pipeline RAW hazards**, **IEEE-754 catastrophic cancellation**, and **L1 data-cache capacity cliffs**.

This repository conducts a controlled **seven-kernel MIPS32 ablation study (`V0–V6`)**, a **trace-driven cycle-accurate 5-stage + COP1 scoreboard simulator**, a **5-geometry L1 data-cache simulation (`N = 64..2048`)**, and a **five-kernel RISC-V `RV32FD` port** evaluated across **280 unique configurations (497 verified executions in MARS 4.5, SPIM 8.0 / QtSPIM, and RARS 1.6)**.

### Research Question
> *How much can loop unrolling and single-pass memory traversal reduce dynamic instruction count, L1 cache misses, and branch overhead when computing statistical kernels on MIPS32 (QtSPIM/MARS 4.5), what code-size, pipeline-stall, and IEEE-754 precision trade-offs emerge, and how do these findings transfer to RISC-V (`RV32FD`)?*

---

## Experiment Recording Video (1080p · 2:32)

Watch the full recorded walkthrough showing live **QtSPIM 9.1.24** execution (`V0–V6` exact match and live `[100010..100050]` catastrophic cancellation proof), live **MARS 4.5** profiling, **5-stage + COP1 scoreboard** results, **L1 data-cache cliffs**, and the **RISC-V `RV32FD` (`RARS 1.6`)** port:

<div align="center">
  <a href="https://farisemad3030-sudo.github.io/mips32-riscv-statistical-kernels/#experiment-video">
    <img src="docs/assets/experiment-video-poster.jpg" alt="ECE 342 Experiment Recording Video — Click to watch 1080p walkthrough on the interactive website" width="88%">
  </a>
  <p>
    <a href="https://farisemad3030-sudo.github.io/mips32-riscv-statistical-kernels/#experiment-video"><strong>Watch Embedded 1080p Video Player</strong></a> ·
    <a href="https://github.com/farisemad3030-sudo/mips32-riscv-statistical-kernels/releases/download/v1.0.0/ECE342_Experiment_Recording.mp4"><strong>Download MP4 (16 MB)</strong></a>
  </p>
</div>

---

## End-to-End Experimental Workflow (Including Detected Failures & Regressions)

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/pipeline-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/pipeline-light.svg">
  <img alt="End-to-end experimental workflow pipeline from MIPS32 and RISC-V assembly kernels through dual execution, custom trace observers, verification, and documented regressions and numerical edge cases" src="docs/assets/pipeline-dark.svg" width="100%">
</picture>
</div>

---

## Recorded Failure Case: Catastrophic Cancellation vs. Welford vs. 64-bit Double

Naively switching to algebraic one-pass variance ($\sigma^2 = \frac{1}{N}\sum x_i^2 - \bar{x}^2$) in 32-bit `binary32` causes severe floating-point cancellation once inputs carry a large mean offset $M$. At $M = 100{,}000$, $\mathbb{E}[X^2] \approx 10^{10}$ has a unit in the last place (`ULP`) of `1024`, nearly `7×` larger than the true variance (`154.0`), yielding **564.94% error** (`1,024.0`) and **100% collapse (`0.0`)** at $M \ge 250{,}000$.

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/cancellation-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/cancellation-light.svg">
  <img alt="Side-by-side comparison at offset M=100,000 showing V3 single-pass float failing with 564.94% error, V6 Welford incurring 964 FP RAW stalls, and V5 64-bit double achieving exact 0.000% error at 2.44x speedup over V6" src="docs/assets/cancellation-dark.svg" width="100%">
</picture>
<br/>
<details>
<summary>Animated GIF Fallback (Step-by-step replay across M = 0 to 1,000,000)</summary>
<img src="docs/assets/cancellation-demo.gif" alt="Animated 4-frame comparison of recorded MARS 4.5 and SPIM 8.0 variance error across offsets M=0 to M=1,000,000" width="820"/>
</details>
</div>

---

## Core Results (`N = 50` MIPS32 & Cross-ISA `RV32FD`)

| Kernel | Source | Static (w) | Dyn IC | IC Red. | `lw` Loads | Ld-Use Stalls | FP RAW Stalls | `C_sim` (5-Stg) | `CPI_sim` | Sim Spd | Var Err (`M=1e5`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **V0** Baseline 2-Pass | [`v0_baseline_2pass.asm`](src/kernels/v0_baseline_2pass.asm) | 41 | 1,228 | 0.00% | 100 | 100 | 415 | 1,950 | 1.588 | 1.00× | 0.00% |
| **V1** 2-Pass + 2× | [`v1_unrolled2x_2pass.asm`](src/kernels/v1_unrolled2x_2pass.asm) | 81 | 982 | −20.03% | 100 | **0** | 390 | 1,531 | 1.559 | 1.27× | 0.00% |
| **V2** Single-Pass 1× Ptr | [`v2_singlepass_1x.asm`](src/kernels/v2_singlepass_1x.asm) | 36 | 682 | −44.46% | 50 | 50 | 266 | 1,166 | 1.710 | 1.67× | 564.94% |
| **V3** Single-Pass 2× Float | [`v3_singlepass_unrolled2x.asm`](src/kernels/v3_singlepass_unrolled2x.asm) | 63 | 610 | −50.33% | 50 | **0** | **66** | **820** | **1.344** | **2.38×** | 564.94% |
| **V4** Single-Pass 4× Float | [`v4_singlepass_unrolled4x.asm`](src/kernels/v4_singlepass_unrolled4x.asm) | 91 | 579 | −52.85% | 50 | 2 | **62** | **776** | **1.340** | **2.51×** | 564.94% |
| **V5** Single-Pass 2× Double | [`v5_singlepass_double_2x.asm`](src/kernels/v5_singlepass_double_2x.asm) | 63 | **610** | **−50.33%** | **50** | **0** | **96** | **861** | **1.411** | **2.26×** | **0.000%** |
| **V6** Welford Online Float | [`v6_welford_singlepass.asm`](src/kernels/v6_welford_singlepass.asm) | 37 | 929 | −24.35% | 50 | 50 | **964** | **2,099** | **2.259** | **0.93×** | 0.09% |

### Cross-ISA RISC-V (`RV32FD` in RARS 1.6) & Direct L1D Cache Capacity Cliffs

| Kernel Variant | MIPS32 (`N=50`) | RISC-V (`N=50`) | ISA Cut | RISC-V (`N=100`) | Spd vs MIPS V0 (`N=100`) | 2 KB L1D Misses (`N=1024 / 2048`) |
|---|---:|---:|---:|---:|---:|---:|
| **V0** (2-Pass) | 1,228 | 1,025 | −16.5% | 2,020 | 1.20× | 514 / 1,026 *(MARS & RARS)* |
| **V3 / V5** (1P 2×) | 610 | 458 | −24.9% | 878 | 2.76× | **257 / 513 (−50.0%, MARS & RARS)** |
| **V5+FMA** (`fmadd.d`) | 610* | **407** | **−33.3%** | **777** | **3.12×** | **257 / 513 (−50.0%, direct RARS)** |
| **V6** (Welford)`†` | 929 | 727 | −21.7% | 1,422 | 1.70× | 257 / 513 (−50.0%, MARS) |

*\*Compared against MIPS V5 (MIPS32 lacks FMA). †`RV-V6` also uses `fmadd.s` for the Welford `M2` update (−50/−100 insts vs. unfused). `RV-V5-FMA` verifies exact `0.000%` error at `M = 100,000` and `1,000,000`.*

---

## Publication-Quality Research Figures (`figures/`)

All figures are generated programmatically in Python (`scripts/generate_figures.py`) directly from verified JSON telemetry (`results/*.json`) with Okabe-Ito colorblind-safe palettes and hatching, exported in PNG, PDF, and SVG.

<details>
<summary>View All 6 Research Figures (Architecture, Scaling, Mix, Pareto & Sensitivity, Stability, L1D Cache & RISC-V)</summary>

| Figure | Description |
|---|---|
| ![Architectural Flow Diagram](figures/fig1_architecture.png) | **Fig. 1:** Two-pass `V0` vs. single-pass `2×` unrolled `V3/V5` control and memory flow. |
| ![Dynamic Instruction Scaling](figures/fig2_scaling_ic.png) | **Fig. 2:** Scaling over `N = 5..100` (`−50.3%` at `N=50`, `4×` regression at `N=5`). |
| ![Instruction Mix Breakdown](figures/fig3_instruction_mix.png) | **Fig. 3:** Functional-unit instruction mix at `N=50` showing `51 div.s` inflation in `V6`. |
| ![Code-Size Pareto & Sensitivity](figures/fig4_tradeoff_codesize.png) | **Fig. 4:** Static footprint Pareto frontier (`V2`, `V3/V5`) and 5-seed ordering sensitivity (`9.2` vs `51.0` moves). |
| ![Numerical Stability Curve](figures/fig5_numerical_stability.png) | **Fig. 5:** Catastrophic cancellation across `M = 10..10^6` (`564.94%` error in `V3` vs `0.000%` in `V5`). |
| ![L1 Cache Cliff and RISC-V Comparison](figures/fig6_cache_riscv.png) | **Fig. 6:** Exact L1D cache capacity cliff (`−50.0%` misses) and `RV32FD` + `fmadd.d` speedup (`3.02×–3.12×`). |

</details>

---

## Key Contributions & Methodology Summary

1. **Controlled Ablation (`V0–V6` + Interactive QtSPIM Driver):** Isolates pass fusion (`V2`) from unrolling (`V1`, `V3`, `V4`), 64-bit IEEE-754 double accumulation (`V5`), and Welford's online algorithm (`V6`).
2. **Custom Bug-Free Profiling & Scoreboard Pipeline (`MarsProfiler.java`, `RarsProfiler.java`):** Fixes MARS GUI `InstructionStatistics` bugs (5-bit `funct` mask & COP1 lumped into "Other"), matches `Mars4_5.jar nc ic` 100%, and executes a trace-driven **5-stage + COP1 scoreboard simulator** (`C_sim`) revealing that 2× interleaving cuts **true CPI from `1.588` (`V0`) down to `1.344` (`V3`) and `1.411` (`V5`)**.
3. **Hardware L1D Cache & Cross-ISA Validation:** Demonstrates exact **50.0% L1D miss reduction** once `4N > C_L1` across 5 cache geometries (`N = 64..2048`), and proves an additional **33.3% instruction cut** via RISC-V `RV32FD` + `fmadd.d`.

See [METHODOLOGY.md](docs/METHODOLOGY.md), [DATASET.md](docs/DATASET.md), and [LIMITATIONS.md](docs/LIMITATIONS.md) for complete protocol details and honest scope boundaries.

---

## Quick Verification & Reproducibility

```bash
# Offline data, formula & integrity checks (no Java/simulators needed)
python3 -m pip install -r requirements.txt
python3 scripts/verify_repo.py
python3 scripts/generate_figures.py
```

For full MARS 4.5, SPIM 8.0, and RARS 1.6 execution instructions (plus interactive QtSPIM demo steps and LaTeX paper build instructions), see [REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md).

---

## Repository Structure

```text
.
├── .github/workflows/          # Offline CI verification (verify.yml) & GitHub Pages deploy
├── docs/
│   ├── assets/                 # Animated dark/light SVGs + optimized GIF fallback
│   └── METHODOLOGY.md · DATASET.md · LIMITATIONS.md · REPRODUCIBILITY.md · THIRD_PARTY_NOTICES.md
├── figures/                    # 6 publication figures (.pdf, .png, .svg) generated via Python
├── paper/                      # IEEEtran 6-page conference paper (IEEE_Paper.pdf, main.tex, references.bib)
├── results/                    # 5 archived JSON datasets + 8-sheet Excel workbook (1,189 live formulas)
├── scripts/                    # Java observers (MarsProfiler, RarsProfiler), benchmark & verification scripts
├── src/
│   ├── kernels/                # Standalone MIPS32 kernels (v0..v6)
│   ├── riscv/                  # Ported RISC-V RV32FD kernels (rv_v0..rv_v6 + RV-V5-FMA)
│   └── mips_stat_profiler_interactive.asm
├── website/                    # Interactive React + Vite + Tailwind + Three.js + Recharts site
└── README.md · CITATION.cff · LICENSE · Team_Responsibilities.docx · requirements.txt
```

---

## Citation

```bibtex
@misc{emad2026mipsriscv,
  author = {Emad, Faris and Mohsen Ahmed, Omar and Khaled, Omar and Saber, Moaz},
  title  = {Software Optimization and Dynamic Instruction Profiling for MIPS32 Statistical Kernels: Balancing Loop Unrolling, Single-Pass Traversal, and IEEE-754 Numerical Stability},
  year   = {2026},
  note   = {ECE 342 Computer Organization Research Project},
  url    = {https://github.com/farisemad3030-sudo/mips32-riscv-statistical-kernels}
}
```

## Acknowledgements
We thank **Dr. Zainab Hassan Hassan** (ECE 342 Instructor) for course guidance, and acknowledge the authors of MARS 4.5, SPIM/QtSPIM, and RARS 1.6 for enabling exact simulator instrumentation. See [THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md) for third-party attributions.
