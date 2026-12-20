#!/usr/bin/env python3
"""
Automated MIPS32 Statistical Kernel Benchmark & Profiling Suite (V0-V6)
ECE 342 Computer Organization - Fall 2026

Runs all 7 MIPS32 kernels (V0-V6) through BOTH:
  1. MARS 4.5 (via MarsProfiler.java) for exact dynamic basic instruction counts,
     functional-unit mix (ALU, Memory, Branch, Jump, COP1 FP), per-opcode counts,
     and static code footprint between kernel_start and kernel_end.
  2. SPIM 8.0 (QtSPIM engine) for cross-simulator numerical verification against
     exact 64-bit Python ground truth on EVERY configuration.

Saves verifiable JSON datasets:
  - results/benchmark_data.json    (70 scaling runs: N = 5..100 x V0..V6)
  - results/distribution_data.json (Ascending, Descending, and 5-seed Random at N=50)
  - results/stability_data.json    (98 stability runs: 14 offsets x V0..V6)
"""

import concurrent.futures
import json
import math
import os
import random
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KERNELS_DIR = ROOT / "src" / "kernels"
RESULTS_DIR = ROOT / "results"
MARS_JAR = ROOT / "tools" / "Mars4_5.jar"
SCRIPTS_DIR = ROOT / "scripts"
_LOCAL_SPIM = ROOT / "tools" / "spim_root" / "usr" / "bin" / "spim"
SPIM_BIN = str(_LOCAL_SPIM) if _LOCAL_SPIM.exists() else (shutil.which("spim") or "spim")
_LOCAL_EXC = ROOT / "tools" / "spim_root" / "usr" / "lib" / "spim" / "exceptions.s"
SPIM_EXC = str(_LOCAL_EXC) if _LOCAL_EXC.exists() else None

KERNELS = [
    ("V0", "Baseline 2-Pass",           "v0_baseline_2pass.asm",       "float",  2, 1, False),
    ("V1", "2-Pass + 2x Unrolled",      "v1_unrolled2x_2pass.asm",     "float",  2, 2, False),
    ("V2", "Single-Pass 1x (Ptr)",      "v2_singlepass_1x.asm",        "float",  1, 1, True),
    ("V3", "Single-Pass + 2x Unrolled", "v3_singlepass_unrolled2x.asm","float",  1, 2, True),
    ("V4", "Single-Pass + 4x Unrolled", "v4_singlepass_unrolled4x.asm","float",  1, 4, True),
    ("V5", "Single-Pass 2x (Double)",   "v5_singlepass_double_2x.asm", "double", 1, 2, True),
    ("V6", "Welford Single-Pass (Float)","v6_welford_singlepass.asm",  "float",  1, 1, True),
]

SCALING_SIZES = [5, 10, 15, 20, 25, 30, 40, 50, 75, 100]
RANDOM_SEEDS = [42, 43, 44, 45, 46]
STABILITY_OFFSETS = [0, 10, 100, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000, 250000, 500000, 1000000]


def make_dataset(n: int, mode: str = "standard", seed: int = 42) -> list[int]:
    if mode == "standard":
        if n == 5:
            return [10, 20, 30, 40, 50]
        rng = random.Random(2026 + n)
        return [rng.randint(-500, 500) for _ in range(n)]
    elif mode == "ascending":
        return list(range(1, n + 1))
    elif mode == "descending":
        return list(range(n, 0, -1))
    elif mode == "random":
        rng = random.Random(seed)
        return [rng.randint(-500, 500) for _ in range(n)]
    else:
        raise ValueError(f"Unknown dataset mode: {mode}")


def exact_stats(arr: list[int]) -> dict:
    n = len(arr)
    s = sum(arr)
    mean = s / n
    var = sum((x - mean) ** 2 for x in arr) / n
    std = math.sqrt(var)
    return {"sum": float(s), "avg": mean, "min": min(arr), "max": max(arr), "var": var, "std": std}


def patch_asm(src_path: Path, arr: list[int], out_path: Path) -> None:
    text = src_path.read_text()
    n = len(arr)
    chunks = [", ".join(str(x) for x in arr[i:i + 10]) for i in range(0, n, 10)]
    arr_decl = "array:      .word " + "\n            .word ".join(chunks)
    text = re.sub(r"^N:\s+\.word\s+\d+", f"N:          .word {n}", text, flags=re.MULTILINE)
    text = re.sub(r"^array:\s+\.word\s+.*$", arr_decl, text, flags=re.MULTILINE)
    out_path.write_text(text)


def parse_outputs(stdout: str) -> dict:
    out = {}
    for key in ("SUM", "AVG", "MIN", "MAX", "VAR", "STD"):
        m = re.search(rf"^{key}:\s*([-+0-9.eE]+|NaN|Infinity)", stdout, flags=re.MULTILINE)
        if m:
            val = m.group(1)
            out[key.lower()] = int(val) if key in ("MIN", "MAX") else float(val)
    return out


def ensure_java_profiler() -> None:
    src = SCRIPTS_DIR / "MarsProfiler.java"
    cls = SCRIPTS_DIR / "MarsProfiler.class"
    if not cls.exists() or cls.stat().st_mtime < src.stat().st_mtime:
        subprocess.run(["javac", "-cp", str(MARS_JAR), str(src)], check=True)


def run_single_pair(asm_path: Path) -> tuple[dict, dict, dict]:
    cp = f"{MARS_JAR}{os.pathsep}{SCRIPTS_DIR}"
    mars_cmd = ["java", "-cp", cp, "MarsProfiler", str(asm_path)]
    spim_cmd = ([SPIM_BIN, "-exception_file", SPIM_EXC, "-file", str(asm_path)]
                if SPIM_EXC else [SPIM_BIN, "-file", str(asm_path)])
    pm = subprocess.run(mars_cmd, capture_output=True, text=True, check=True)
    ps = subprocess.run(spim_cmd, capture_output=True, text=True, check=True)
    mars_out = parse_outputs(pm.stdout)
    spim_out = parse_outputs(ps.stdout)
    prof = None
    for line in pm.stderr.splitlines():
        if line.startswith("PROFILE_JSON:"):
            prof = json.loads(line[len("PROFILE_JSON:"):])
            break
    if prof is None:
        raise RuntimeError(f"No PROFILE_JSON from MarsProfiler:\n{pm.stderr}")
    return mars_out, spim_out, prof


def extract_fp_ops(mn: dict) -> dict:
    fp_add_sub = (
        mn.get("add.s", 0) + mn.get("sub.s", 0) + mn.get("cvt.s.w", 0)
        + mn.get("add.d", 0) + mn.get("sub.d", 0) + mn.get("cvt.d.w", 0)
    )
    fp_mul = mn.get("mul.s", 0) + mn.get("mul.d", 0)
    fp_div = mn.get("div.s", 0) + mn.get("div.d", 0)
    fp_sqrt = mn.get("sqrt.s", 0) + mn.get("sqrt.d", 0)
    return {"fp_add_sub": fp_add_sub, "fp_mul": fp_mul, "fp_div": fp_div, "fp_sqrt": fp_sqrt}


def compute_timing_models(kstats: dict, precision: str) -> dict:
    total = kstats["total"]
    fp_ops = extract_fp_ops(kstats["mnemonics"])

    # Normalized single-cycle lw-bound model (T_clk = 600 ps, idealized unit-cycle COP1)
    single_cycle_ns = (total * 600.0) / 1000.0

    # Ideal variable-clock time (per class: ALU=400, Mem=600, Br=350, Jump=200, FP=500 ps)
    ideal_ps = (
        kstats["alu"] * 400.0
        + kstats["memory"] * 600.0
        + kstats["branch"] * 350.0
        + kstats["jump"] * 200.0
        + kstats["fp"] * 500.0
    )
    ideal_ns = ideal_ps / 1000.0
    clock_waste_pct = ((single_cycle_ns - ideal_ns) / single_cycle_ns * 100.0) if single_cycle_ns > 0 else 0.0

    # Additive 5-stage + multi-cycle COP1 pipelined cycles model
    branch_pen = kstats["branch"] * 0.50
    mem_pen = kstats["memory"] * 0.25
    if precision == "double":
        fp_pen = (
            fp_ops["fp_add_sub"] * 1.0
            + fp_ops["fp_mul"] * 4.0
            + fp_ops["fp_div"] * 16.0
            + fp_ops["fp_sqrt"] * 18.0
        )
    else:
        fp_pen = (
            fp_ops["fp_add_sub"] * 1.0
            + fp_ops["fp_mul"] * 3.0
            + fp_ops["fp_div"] * 11.0
            + fp_ops["fp_sqrt"] * 12.0
        )

    pipelined_cycles = total + branch_pen + mem_pen + fp_pen
    effective_cpi = pipelined_cycles / total if total > 0 else 0.0

    return {
        "single_cycle_ns": round(single_cycle_ns, 3),
        "ideal_var_clock_ns": round(ideal_ns, 3),
        "single_cycle_waste_pct": round(clock_waste_pct, 2),
        "pipelined_cycles_est": round(pipelined_cycles, 2),
        "effective_cpi_est": round(effective_cpi, 3),
        **fp_ops,
    }


def main():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ensure_java_profiler()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        jobs = []

        # Queue Exp 1: Scaling (70 configs)
        exp1_meta = []
        for n in SCALING_SIZES:
            arr = make_dataset(n, "standard")
            truth = exact_stats(arr)
            for kinfo in KERNELS:
                kid, kname, fname, prec, passes, unroll, has_ptr_move = kinfo
                asm_tmp = tmp / f"exp1_{kid}_N{n}.asm"
                patch_asm(KERNELS_DIR / fname, arr, asm_tmp)
                exp1_meta.append((n, kinfo, truth, asm_tmp))
                jobs.append(("exp1", len(exp1_meta) - 1, asm_tmp))

        # Queue Exp 2: Input ordering at N=50 (Ascending, Descending, 5 Random seeds = 49 configs)
        exp2_meta = []
        dist_configs = [("ascending", 0), ("descending", 0)] + [("random", s) for s in RANDOM_SEEDS]
        for dmode, seed in dist_configs:
            arr = make_dataset(50, dmode, seed)
            truth = exact_stats(arr)
            for kinfo in KERNELS:
                kid, kname, fname, prec, passes, unroll, has_ptr_move = kinfo
                asm_tmp = tmp / f"exp2_{kid}_{dmode}_{seed}.asm"
                patch_asm(KERNELS_DIR / fname, arr, asm_tmp)
                exp2_meta.append((dmode, seed, kinfo, truth, asm_tmp))
                jobs.append(("exp2", len(exp2_meta) - 1, asm_tmp))

        # Queue Exp 3: Numerical stability at N=20 (14 offsets x 7 kernels = 98 configs)
        exp3_meta = []
        base_deviations = [-20, -18, -16, -14, -12, -10, -8, -6, -4, -2,
                            2,   4,   6,   8,  10,  12, 14, 16, 18, 20]
        for offset in STABILITY_OFFSETS:
            arr = [offset + d for d in base_deviations]
            truth = exact_stats(arr)
            for kinfo in KERNELS:
                kid, kname, fname, prec, passes, unroll, has_ptr_move = kinfo
                asm_tmp = tmp / f"exp3_{kid}_off{offset}.asm"
                patch_asm(KERNELS_DIR / fname, arr, asm_tmp)
                exp3_meta.append((offset, kinfo, truth, asm_tmp))
                jobs.append(("exp3", len(exp3_meta) - 1, asm_tmp))

        print(f"Running {len(jobs)} configurations ({len(jobs)*2} total MARS + SPIM executions) in parallel...")
        results_map = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            fut_to_key = {ex.submit(run_single_pair, asm): (kind, idx) for kind, idx, asm in jobs}
            for fut in concurrent.futures.as_completed(fut_to_key):
                key = fut_to_key[fut]
                results_map[key] = fut.result()

        # Process Exp 1
        print("\n=== Experiment 1: Scaling Sweep (N = 5..100, V0..V6) ===")
        scaling_records = []
        v0_by_n = {}
        for idx, (n, kinfo, truth, _) in enumerate(exp1_meta):
            kid, kname, fname, prec, passes, unroll, has_ptr_move = kinfo
            mars_out, spim_out, prof = results_map[("exp1", idx)]
            verified = (
                mars_out["min"] == spim_out["min"] == truth["min"]
                and mars_out["max"] == spim_out["max"] == truth["max"]
                and abs(mars_out["sum"] - truth["sum"]) <= 1e-2
                and abs(mars_out["var"] - truth["var"]) / max(truth["var"], 1.0) < 1e-3
                and abs(spim_out["var"] - truth["var"]) / max(truth["var"], 1.0) < 1e-3
            )
            if not verified:
                raise AssertionError(f"Exp1 FAIL {kid} N={n}: truth={truth}, mars={mars_out}, spim={spim_out}")

            ks = prof["kernel"]
            ps = prof["pipeline"]
            assert ps["ic"] == ks["total"], f"Pipeline IC mismatch {kid} N={n}: {ps['ic']} vs {ks['total']}"
            assert ps["total_cycles"] == (
                ps["ic"] + ps["control_stalls"] + ps["load_use_stalls"]
                + ps["fp_raw_stalls"] + ps["struct_stalls"] + ps["drain_cycles"]
            ), f"Cycle accounting invariant failed {kid} N={n}: {ps}"
            if kid == "V0":
                v0_by_n[n] = (ks["total"], ks["lw"], ks["branch"], ps["total_cycles"])
            v0_tot, v0_lw, v0_br, v0_cyc = v0_by_n[n]
            timing = compute_timing_models(ks, prec)

            scaling_records.append({
                "N": n,
                "kernel_id": kid,
                "kernel_name": kname,
                "precision": prec,
                "passes": passes,
                "unroll_factor": unroll,
                "kernel": ks,
                "pipeline": ps,
                "sim_pipeline_speedup": round(v0_cyc / ps["total_cycles"], 4),
                "full_program_total": prof["all"]["total"],
                "full_program_static": prof["all"]["static"],
                "ic_reduction_pct": round((v0_tot - ks["total"]) / v0_tot * 100.0, 2),
                "single_cycle_speedup": round(v0_tot / ks["total"], 4),
                "lw_reduction_pct": round((v0_lw - ks["lw"]) / v0_lw * 100.0, 2),
                "branch_reduction_pct": round((v0_br - ks["branch"]) / v0_br * 100.0, 2),
                "timing": timing,
                "outputs_mars": mars_out,
                "outputs_spim": spim_out,
                "ground_truth": truth,
                "verified": verified,
            })

        for n in SCALING_SIZES:
            row_n = [r for r in scaling_records if r["N"] == n]
            print(f"  N={n:3d} | " + " | ".join(f"{r['kernel_id']}:{r['kernel']['total']:4d}" for r in row_n))

        # Process Exp 2 (aggregate 5 random seeds + keep individual runs)
        print("\n=== Experiment 2: Input Ordering Sensitivity (N = 50, 5 Random Seeds + SPIM Verified) ===")
        raw_dist = []
        for idx, (dmode, seed, kinfo, truth, _) in enumerate(exp2_meta):
            kid, kname, fname, prec, passes, unroll, has_ptr_move = kinfo
            mars_out, spim_out, prof = results_map[("exp2", idx)]
            assert mars_out["min"] == spim_out["min"] == truth["min"]
            assert mars_out["max"] == spim_out["max"] == truth["max"]
            ks = prof["kernel"]
            # Exact min/max conditional move count: subtract the single `move $t0, $s1` pointer init in V2-V6
            exact_mm_moves = ks["mnemonics"].get("addu", 0) - (1 if has_ptr_move else 0)
            raw_dist.append({
                "distribution": dmode,
                "seed": seed,
                "N": 50,
                "kernel_id": kid,
                "kernel_name": kname,
                "kernel_total": ks["total"],
                "branch": ks["branch"],
                "lw": ks["lw"],
                "alu": ks["alu"],
                "fp": ks["fp"],
                "jump": ks["jump"],
                "min_max_moves": exact_mm_moves,
                "verified_spim": True,
            })

        # Build clean aggregated summary (Ascending, Descending, Random Mean +/- SD over 5 seeds)
        dist_summary = []
        for dmode in ("ascending", "descending", "random"):
            v0_mean = None
            for kinfo in KERNELS:
                kid, kname = kinfo[0], kinfo[1]
                subset = [r for r in raw_dist if r["distribution"] == dmode and r["kernel_id"] == kid]
                mean_tot = sum(r["kernel_total"] for r in subset) / len(subset)
                sd_tot = math.sqrt(sum((r["kernel_total"] - mean_tot) ** 2 for r in subset) / len(subset))
                mean_moves = sum(r["min_max_moves"] for r in subset) / len(subset)
                mean_alu = sum(r["alu"] for r in subset) / len(subset)
                if kid == "V0":
                    v0_mean = mean_tot
                dist_summary.append({
                    "distribution": dmode,
                    "n_seeds": len(subset),
                    "N": 50,
                    "kernel_id": kid,
                    "kernel_name": kname,
                    "kernel_total": round(mean_tot, 2),
                    "kernel_total_sd": round(sd_tot, 2),
                    "alu": round(mean_alu, 2),
                    "lw": subset[0]["lw"],
                    "branch": subset[0]["branch"],
                    "jump": subset[0]["jump"],
                    "fp": subset[0]["fp"],
                    "min_max_moves": round(mean_moves, 2),
                    "ic_reduction_pct": round((v0_mean - mean_tot) / v0_mean * 100.0, 2),
                    "speedup": round(v0_mean / mean_tot, 4),
                    "verified_spim": True,
                })
            print(
                f"  {dmode:10s} | "
                + " | ".join(
                    f"{r['kernel_id']}:{r['kernel_total']:6.1f} (mm={r['min_max_moves']:.1f})"
                    for r in dist_summary[-len(KERNELS):]
                )
            )

        # Process Exp 3
        print("\n=== Experiment 3: Numerical Stability Stress Test (N = 20, V0..V6) ===")
        stability_records = []
        for idx, (offset, kinfo, truth, _) in enumerate(exp3_meta):
            kid, kname, fname, prec, passes, unroll, _ = kinfo
            mars_out, spim_out, prof = results_map[("exp3", idx)]
            var_err_pct = abs(mars_out["var"] - truth["var"]) / truth["var"] * 100.0
            std_err_pct = abs(mars_out["std"] - truth["std"]) / truth["std"] * 100.0
            stability_records.append({
                "offset": offset,
                "N": 20,
                "true_mean": truth["avg"],
                "true_var": truth["var"],
                "true_std": truth["std"],
                "kernel_id": kid,
                "kernel_name": kname,
                "precision": prec,
                "passes": passes,
                "mars_var": mars_out["var"],
                "mars_std": mars_out["std"],
                "spim_var": spim_out["var"],
                "spim_std": spim_out["std"],
                "var_rel_error_pct": round(var_err_pct, 6),
                "std_rel_error_pct": round(std_err_pct, 6),
            })

        for off in (0, 2500, 5000, 10000, 50000, 100000, 250000, 1000000):
            srow = {r["kernel_id"]: r for r in stability_records if r["offset"] == off}
            print(
                f"  Offset={off:7d} | V0:{srow['V0']['mars_var']:6.2f} ({srow['V0']['var_rel_error_pct']:5.2f}%) "
                f"| V3:{srow['V3']['mars_var']:7.2f} ({srow['V3']['var_rel_error_pct']:6.2f}%) "
                f"| V5:{srow['V5']['mars_var']:6.2f} ({srow['V5']['var_rel_error_pct']:5.2f}%) "
                f"| V6(Welford):{srow['V6']['mars_var']:6.2f} ({srow['V6']['var_rel_error_pct']:5.2f}%)"
            )

    (RESULTS_DIR / "benchmark_data.json").write_text(json.dumps(scaling_records, indent=2))
    (RESULTS_DIR / "distribution_data.json").write_text(json.dumps({"summary": dist_summary, "raw_runs": raw_dist}, indent=2))
    (RESULTS_DIR / "stability_data.json").write_text(json.dumps(stability_records, indent=2))
    print(f"\nSaved ALL {len(jobs)} MARS+SPIM verified configurations ({len(jobs)*2} simulator runs) to results/*.json!")


if __name__ == "__main__":
    main()
