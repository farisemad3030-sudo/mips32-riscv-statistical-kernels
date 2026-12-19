# Experimental Methodology

## 1. Research Question
*How much can loop unrolling and single-pass memory traversal reduce dynamic instruction count, L1 cache misses, and branch overhead when computing statistical kernels on MIPS32 (QtSPIM/MARS 4.5), what code-size, pipeline-stall, and IEEE-754 precision trade-offs emerge, and how do these findings transfer to RISC-V (`RV32FD`)?*

## 2. Controlled Seven-Variant Ablation (`V0–V6`)
Every standalone kernel isolates pure computation between global symbols `kernel_start` and `kernel_end` (excluding syscall I/O setup/printing), enforces an identical `blez $s0, kernel_end` guard, initializes `Min = 0x7FFFFFFF` / `Max = 0x80000000` in registers, and uses single-branch skip idioms (`bge`/`ble`):

| Kernel | Passes | Unroll | Addressing | FPU Precision | Purpose in Ablation |
|---|---:|---:|---|---|---|
| **V0** | 2 | 1× | Indexed (`sll + add`) | `float` (24b) | Fair two-pass baseline |
| **V1** | 2 | 2× | Indexed (8B stride) | `float` (24b) | Isolates loop unrolling alone |
| **V2** | 1 | 1× | Pointer (`ptr += 4`) | `float` (24b) | Isolates pass fusion + pointer incrementing |
| **V3** | 1 | 2× | Pointer (`ptr += 8`) | `float` (24b) | Combined single-pass + 2× interleaving |
| **V4** | 1 | 4× | Pointer (`ptr += 16`) | `float` (24b) | Evaluates diminishing returns & code bloat |
| **V5** | 1 | 2× | Pointer (`ptr += 8`) | `double` (53b) | Eliminates cancellation at identical IC to V3 |
| **V6** | 1 | 1× | Pointer (`ptr += 4`) | `float` (Welford) | Tests online `div.s`-based stability baseline |

## 3. Custom Instrumentation & Hardware Simulators
- **`scripts/MarsProfiler.java`:** Built directly on `Mars4_5.jar`'s `Memory` observer API, matching `Mars4_5.jar nc ic` down to exact instruction counts while fixing two MARS GUI `InstructionStatistics` bugs (5-bit `funct` masking and COP1 lumped into "Other").
- **Trace-Driven Cycle-Accurate 5-Stage + COP1 Scoreboard (`PipelineSim`):** Models classic `IF–ID–EX–MEM–WB` in-order execution with EX/MEM forwarding, exact 1-cycle `lw` load-use stalls, predict-not-taken 1-cycle flushes on runtime taken branches/jumps, per-register `$f0–$f31` + `FCC` RAW tracking (`mtc1/add/sub/cvt=2`, `mul.s/d=4/5`, `div.s/d=12/17`, `sqrt.s/d=13/19`), and non-pipelined `div`/`sqrt` structural stalls.
- **Five-Geometry L1 Data-Cache Observer (`MarsProfiler` & `RarsProfiler`):** Simulates `512B DM`, `1KB DM`, `2KB DM`, `2KB 2-way LRU`, and `4KB DM` with 16-byte blocks (4 words/line) directly on `kernel_start..kernel_end` load address streams.
- **Cross-Verification:** All 217 MIPS configurations (Experiments 1–3) were executed in **both** MARS 4.5 and SPIM 8.0 (QtSPIM engine) and checked against 64-bit Python ground truth (`benchmark_data.json`, `distribution_data.json`, `stability_data.json`).
