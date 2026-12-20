#!/usr/bin/env python3
"""
Advanced Architecture Experiments (L1 Data-Cache & RISC-V RV32FD Port):
  Experiment 4: Large-N L1 Data-Cache Simulation (N = 64..2048) via MARS 4.5
                Memory Observer (512B, 1KB, 2KB DM, 2KB 2-way LRU, 4KB DM; 16B lines)
  Experiment 5: Cross-ISA MIPS32 vs. RISC-V RV32FD (+ fmadd.d) via RARS 1.6
                across N = 5, 10, 20, 50, 100 + stability check at M = 100,000

Outputs:
  - results/cache_data.json
  - results/riscv_data.json
"""

import concurrent.futures
import json
import math
import os
import random
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIPS_DIR = ROOT / "src" / "kernels"
RV_DIR = ROOT / "src" / "riscv"
RESULTS_DIR = ROOT / "results"
MARS_JAR = ROOT / "tools" / "Mars4_5.jar"
RARS_JAR = ROOT / "tools" / "rars.jar"
SCRIPTS_DIR = ROOT / "scripts"

CACHE_SIZES = [64, 128, 256, 512, 1024, 2048]
CACHE_KERNELS = [
    ("V0", "Baseline 2-Pass",       "v0_baseline_2pass.asm",        "float"),
    ("V1", "2-Pass + 2x Unrolled",  "v1_unrolled2x_2pass.asm",      "float"),
    ("V3", "Single-Pass 2x (Float)","v3_singlepass_unrolled2x.asm", "float"),
    ("V5", "Single-Pass 2x (Double)","v5_singlepass_double_2x.asm", "double"),
    ("V6", "Welford 1-Pass (Float)","v6_welford_singlepass.asm",    "float"),
]

RV_SIZES = [5, 10, 20, 50, 100]
RV_KERNELS = [
    ("RV-V0",     "V0", "RISC-V Baseline 2-Pass",       "rv_v0_baseline_2pass.s",       "float"),
    ("RV-V3",     "V3", "RISC-V Single-Pass 2x (Float)","rv_v3_singlepass_2x.s",        "float"),
    ("RV-V5",     "V5", "RISC-V Single-Pass 2x (Double)","rv_v5_singlepass_double_2x.s","double"),
    ("RV-V5-FMA", "V5", "RISC-V Single-Pass 2x + FMA",  "rv_v5_fma_double_2x.s",        "double"),
    ("RV-V6",     "V6", "RISC-V Welford 1-Pass (Float)","rv_v6_welford_singlepass.s",   "float"),
]


def make_dataset(n: int) -> list[int]:
    if n == 5:
        return [10, 20, 30, 40, 50]
    rng = random.Random(2026 + n)
    return [rng.randint(-500, 500) for _ in range(n)]


def exact_stats(arr: list[int]) -> dict:
    n = len(arr)
    s = sum(arr)
    mean = s / n
    var = sum((x - mean) ** 2 for x in arr) / n
    return {"sum": float(s), "avg": mean, "min": min(arr), "max": max(arr), "var": var, "std": math.sqrt(var)}


def patch_asm(src_path: Path, arr: list[int], out_path: Path) -> None:
    text = src_path.read_text()
    n = len(arr)
    chunks = [", ".join(str(x) for x in arr[i:i + 16]) for i in range(0, n, 16)]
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


def ensure_java_profilers() -> None:
    for name, jar in (("MarsProfiler", MARS_JAR), ("RarsProfiler", RARS_JAR)):
        src = SCRIPTS_DIR / f"{name}.java"
        cls = SCRIPTS_DIR / f"{name}.class"
        if not cls.exists() or cls.stat().st_mtime < src.stat().st_mtime:
            subprocess.run(["javac", "-cp", str(jar), str(src)], check=True)


def run_mars_cache(asm_path: Path) -> tuple[dict, dict]:
    cmd = ["java", "-cp", f"{MARS_JAR}{os.pathsep}{SCRIPTS_DIR}", "MarsProfiler", str(asm_path), "2000000"]
    p = subprocess.run(cmd, capture_output=True, text=True, check=True)
    out = parse_outputs(p.stdout)
    prof = None
    for line in p.stderr.splitlines():
        if line.startswith("PROFILE_JSON:"):
            prof = json.loads(line[len("PROFILE_JSON:"):])
            break
    if prof is None:
        raise RuntimeError(f"No PROFILE_JSON: {p.stderr}")
    return out, prof


def run_rars_prof(src_path: Path) -> tuple[dict, dict]:
    cmd = ["java", "-cp", f"{RARS_JAR}{os.pathsep}{SCRIPTS_DIR}", "RarsProfiler", str(src_path), "2000000"]
    p = subprocess.run(cmd, capture_output=True, text=True, check=True)
    out = parse_outputs(p.stdout)
    prof = None
    for line in p.stderr.splitlines():
        if line.startswith("RARS_JSON:"):
            prof = json.loads(line[len("RARS_JSON:"):])
            break
    if prof is None:
        raise RuntimeError(f"No RARS_JSON: {p.stderr}")
    return out, prof


def main():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ensure_java_profilers()
    mips_bench = json.loads((RESULTS_DIR / "benchmark_data.json").read_text())
    mips_map = {(r["kernel_id"], r["N"]): r["kernel"] for r in mips_bench}

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)

        # ------------------------------------------------------------------
        # EXPERIMENT 4: LARGE-N L1 DATA CACHE SIMULATION (N = 64..2048)
        # ------------------------------------------------------------------
        cache_jobs = []
        for n in CACHE_SIZES:
            arr = make_dataset(n)
            truth = exact_stats(arr)
            for kid, kname, fname, prec in CACHE_KERNELS:
                asm_tmp = tmp / f"cache_{kid}_N{n}.asm"
                patch_asm(MIPS_DIR / fname, arr, asm_tmp)
                cache_jobs.append((n, kid, kname, prec, truth, asm_tmp))

        print(f"=== Experiment 4: L1 Data-Cache Simulation ({len(cache_jobs)} runs, N=64..2048) ===")
        cache_res = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            futs = {ex.submit(run_mars_cache, j[5]): i for i, j in enumerate(cache_jobs)}
            for fut in concurrent.futures.as_completed(futs):
                cache_res[futs[fut]] = fut.result()

        cache_records = []
        for i, (n, kid, kname, prec, truth, _) in enumerate(cache_jobs):
            out, prof = cache_res[i]
            assert out["min"] == truth["min"] and out["max"] == truth["max"]
            ks = prof["kernel"]
            caches = prof["caches"]
            # Self-assertion: every kernel lw matches cache accesses exactly
            assert caches["dm_1KB"]["accesses"] == ks["lw"], f"Cache access mismatch {kid} N={n}"

            # Compute AMAT (1-cycle L1 hit + 20-cycle L2/DRAM miss penalty)
            miss_pen = 20.0
            c1 = caches["dm_1KB"]
            c2 = caches["dm_2KB"]
            amat_1kb = round(1.0 + (c1["miss_rate"] / 100.0) * miss_pen, 3)
            amat_2kb = round(1.0 + (c2["miss_rate"] / 100.0) * miss_pen, 3)
            cache_stall_1kb = round(c1["misses"] * miss_pen, 1)
            cache_stall_2kb = round(c2["misses"] * miss_pen, 1)

            cache_records.append({
                "N": n,
                "array_bytes": n * 4,
                "kernel_id": kid,
                "kernel_name": kname,
                "precision": prec,
                "kernel_total_ic": ks["total"],
                "kernel_lw": ks["lw"],
                "caches": caches,
                "amat_dm1kb_cyc": amat_1kb,
                "amat_dm2kb_cyc": amat_2kb,
                "miss_stall_dm1kb_cyc": cache_stall_1kb,
                "miss_stall_dm2kb_cyc": cache_stall_2kb,
            })

        for n in CACHE_SIZES:
            row = {r["kernel_id"]: r for r in cache_records if r["N"] == n}
            v0, v5 = row["V0"], row["V5"]
            print(
                f"  N={n:4d} ({n*4:4d}B) | 1KB-DM misses: V0={v0['caches']['dm_1KB']['misses']:4d} vs V5={v5['caches']['dm_1KB']['misses']:4d} "
                f"| 2KB-DM misses: V0={v0['caches']['dm_2KB']['misses']:4d} vs V5={v5['caches']['dm_2KB']['misses']:4d} "
                f"| 2KB-2way misses: V0={v0['caches']['lru2_2KB']['misses']:4d} vs V5={v5['caches']['lru2_2KB']['misses']:4d}"
            )

        # ------------------------------------------------------------------
        # EXPERIMENT 5: CROSS-ISA MIPS32 vs. RISC-V RV32FD (+ fmadd.d)
        # ------------------------------------------------------------------
        rv_jobs = []
        for n in RV_SIZES:
            arr = make_dataset(n)
            truth = exact_stats(arr)
            for rvid, mips_ref, rname, fname, prec in RV_KERNELS:
                src_tmp = tmp / f"{rvid}_N{n}.s"
                patch_asm(RV_DIR / fname, arr, src_tmp)
                rv_jobs.append((n, rvid, mips_ref, rname, prec, truth, src_tmp))

        print(f"\n=== Experiment 5: Cross-ISA RISC-V RV32FD Sweep ({len(rv_jobs)} runs, N=5..100) ===")
        rv_res = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
            futs = {ex.submit(run_rars_prof, j[6]): i for i, j in enumerate(rv_jobs)}
            for fut in concurrent.futures.as_completed(futs):
                rv_res[futs[fut]] = fut.result()

        rv_records = []
        for i, (n, rvid, mips_ref, rname, prec, truth, _) in enumerate(rv_jobs):
            out, prof = rv_res[i]
            assert out["min"] == truth["min"] and out["max"] == truth["max"]
            assert abs(out["var"] - truth["var"]) / max(truth["var"], 1.0) < 1e-3, f"RV verify fail {rvid} N={n}: {out} vs {truth}"
            ks = prof["kernel"]
            mips_k = mips_map[(mips_ref, n)]
            mips_v0 = mips_map[("V0", n)]
            vs_same_mips_pct = round((mips_k["total"] - ks["total"]) / mips_k["total"] * 100.0, 2)
            vs_mips_v0_pct = round((mips_v0["total"] - ks["total"]) / mips_v0["total"] * 100.0, 2)
            vs_mips_v0_spd = round(mips_v0["total"] / ks["total"], 4)

            rv_records.append({
                "N": n,
                "rv_id": rvid,
                "mips_equiv": mips_ref,
                "name": rname,
                "precision": prec,
                "rv_kernel": ks,
                "caches": prof["caches"],
                "mips_equiv_ic": mips_k["total"],
                "mips_equiv_static": mips_k["static"],
                "mips_v0_ic": mips_v0["total"],
                "reduction_vs_same_mips_pct": vs_same_mips_pct,
                "reduction_vs_mips_v0_pct": vs_mips_v0_pct,
                "speedup_vs_mips_v0": vs_mips_v0_spd,
                "verified": True,
            })

        for n in RV_SIZES:
            rows_n = [r for r in rv_records if r["N"] == n]
            print(
                f"  N={n:3d} | "
                + " | ".join(f"{r['rv_id']}:{r['rv_kernel']['total']:4d} (vs MIPS {r['mips_equiv']}:{r['mips_equiv_ic']:4d}, -{r['reduction_vs_same_mips_pct']:.1f}%)" for r in rows_n)
            )

        # Quick RISC-V FMA numerical stability check at M = 100,000 & 1,000,000
        base_dev = [-20,-18,-16,-14,-12,-10,-8,-6,-4,-2,2,4,6,8,10,12,14,16,18,20]
        rv_stab = []
        for off in (100000, 1000000):
            arr = [off + d for d in base_dev]
            s_tmp = tmp / f"rv5fma_off{off}.s"
            patch_asm(RV_DIR / "rv_v5_fma_double_2x.s", arr, s_tmp)
            out, _ = run_rars_prof(s_tmp)
            err = abs(out["var"] - 154.0) / 154.0 * 100.0
            rv_stab.append({"offset": off, "var": out["var"], "std": out["std"], "err_pct": round(err, 6)})
        print(f"  RV-V5-FMA stability check: {rv_stab}")

        # Direct RARS 1.6 L1D cache simulation for RV-V0, RV-V5, RV-V5-FMA at N = 1024, 2048
        rv_cache_check = []
        for n in (1024, 2048):
            arr = make_dataset(n)
            truth = exact_stats(arr)
            for rvid, fname in (("RV-V0", "rv_v0_baseline_2pass.s"), ("RV-V5", "rv_v5_singlepass_double_2x.s"), ("RV-V5-FMA", "rv_v5_fma_double_2x.s")):
                s_tmp = tmp / f"rvcache_{rvid}_N{n}.s"
                patch_asm(RV_DIR / fname, arr, s_tmp)
                out, prof = run_rars_prof(s_tmp)
                assert out["min"] == truth["min"] and out["max"] == truth["max"]
                assert prof["caches"]["dm_2KB"]["accesses"] == prof["kernel"]["lw"], f"RARS cache mismatch {rvid} N={n}"
                rv_cache_check.append({
                    "N": n,
                    "rv_id": rvid,
                    "kernel_ic": prof["kernel"]["total"],
                    "kernel_lw": prof["kernel"]["lw"],
                    "caches": prof["caches"],
                })
        print("  Direct RARS 1.6 L1D Cache Check (2KB DM / 2KB 2-way):")
        for rc in rv_cache_check:
            c2 = rc["caches"]["dm_2KB"]
            c2w = rc["caches"]["lru2_2KB"]
            print(f"    {rc['rv_id']:9s} N={rc['N']}: lw={rc['kernel_lw']:4d}, 2KB-DM={c2['misses']:4d}, 2KB-2way={c2w['misses']:4d}")

    (RESULTS_DIR / "cache_data.json").write_text(json.dumps(cache_records, indent=2))
    (RESULTS_DIR / "riscv_data.json").write_text(json.dumps({"scaling": rv_records, "stability_check": rv_stab, "cache_check": rv_cache_check}, indent=2))
    print("\nSaved results/cache_data.json and results/riscv_data.json successfully!")


if __name__ == "__main__":
    main()
