# Dataset Schema & Experimental Inventory

All experimental results archived in `results/*.json` and `results/MIPS_Profiling_Results.xlsx` come directly from automated execution logs across **280 unique configurations (497 total verified simulator runs)**:

| Archive File | Experiment | Configurations | Simulator Runs | Description |
|---|---|---:|---:|---|
| `results/benchmark_data.json` | Exp 1: Scaling & Pipeline | 70 | 140 (MARS + SPIM) | 10 array sizes `N ∈ {5, 10, 15, 20, 25, 30, 40, 50, 75, 100}` × 7 kernels (`V0–V6`), including functional-unit mix, static footprint, analytical timing, and exact `PipelineSim` cycle breakdown. |
| `results/distribution_data.json` | Exp 2: Input-Ordering Sensitivity | 49 (21 summary) | 98 (MARS + SPIM) | `N = 50` across ascending, descending, and 5 independent random seeds (`42..46`) × 7 kernels, recording exact `min/max` conditional move counts. |
| `results/stability_data.json` | Exp 3: Catastrophic Cancellation | 98 | 196 (MARS + SPIM) | `N = 20` shifted integer arrays `x_i = M + d_i` (true `σ² = 154.0`) across 14 mean offsets `M ∈ [0, 10^6]` × 7 kernels. |
| `results/cache_data.json` | Exp 4: Large-N L1D Cache Cliff | 30 | 30 (MARS 4.5) | `N ∈ {64, 128, 256, 512, 1024, 2048}` × 5 kernels (`V0, V1, V3, V5, V6`) across 5 L1D geometries (16B blocks) + AMAT (20-cycle penalty). |
| `results/riscv_data.json` | Exp 5: Cross-ISA RISC-V (`RV32FD`) | 33 | 33 (RARS 1.6) | 25 scaling runs (`N=5..100` × `RV-V0, RV-V3, RV-V5, RV-V5-FMA, RV-V6`), 2 FMA stability checks (`M=10^5, 10^6`), and 6 direct RARS L1D cache runs (`N=1024, 2048`). |
| `results/MIPS_Profiling_Results.xlsx` | Master Workbook | All 280 | 497 | 8 sheets, 1,189 live Excel formulas referencing `Model_Parameters`, 0 formula errors, and 4 embedded charts. |
