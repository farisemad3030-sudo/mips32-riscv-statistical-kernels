# Reproducibility Guide

## 1. Offline Data, Workbook & Figure Verification (No Simulators Required)
Verify all archived datasets (`results/*.json`), 1,189 live Excel formulas, privacy invariants, and regenerate all 6 publication figures in one command:

```bash
python3 -m pip install -r requirements.txt
python3 scripts/verify_repo.py
python3 scripts/generate_figures.py
python3 scripts/generate_excel.py
```

## 2. Full From-Scratch Simulator Execution (Requires Java 17+, MARS 4.5, SPIM 8.0, RARS 1.6)
Download third-party simulator JARs into `tools/` (`Mars4_5.jar` and `rars.jar`) and ensure `spim` is installed on `$PATH`:

```bash
# 1. Compile the custom Java instrumentation observers
javac -cp tools/Mars4_5.jar scripts/MarsProfiler.java
javac -cp tools/rars.jar scripts/RarsProfiler.java

# 2. Run all 280 benchmark configurations (497 total executions)
python3 scripts/run_benchmarks.py
python3 scripts/run_advanced_experiments.py

# 3. Rebuild workbook & figures and verify exact consistency
python3 scripts/generate_excel.py
python3 scripts/generate_figures.py
python3 scripts/verify_repo.py
```

## 3. Interactive QtSPIM / MARS Verification
1. Open `src/mips_stat_profiler_interactive.asm` in **QtSPIM** (`F5`).
2. Enter `N = 5`, elements `10, 20, 30, 40, 50`, and Mode `0` to verify exact mathematical agreement across all 7 kernels (`Sum=150, Avg=30, Min=10, Max=50, Var=200, Std=14.142136`).
3. Re-run with `N = 5` and `100010, 100020, 100030, 100040, 100050` (`Mode 0`) to watch catastrophic cancellation live (`V2–V4` fail at `1024.0`; `V5` double & `V6` Welford stay exact at `200.0`).
