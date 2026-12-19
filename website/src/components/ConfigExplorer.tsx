import { useMemo, useState } from "react";
import { researchData } from "../utils/dataHelpers";

type FilterMode = "all" | "singlepass" | "twopass" | "double_safe" | "riscv";

const SIZES = [5, 10, 20, 50, 100];

export function ConfigExplorer() {
  const [filter, setFilter] = useState<FilterMode>("all");
  const [nSize, setNSize] = useState<number>(50);

  const stability100k = useMemo(() => {
    const map = new Map<string, number>();
    researchData.stability
      .filter((r) => r.offset === 100000)
      .forEach((r) => map.set(r.kernel_id, r.var_rel_error_pct));
    return map;
  }, []);

  const mipsRows = useMemo(() => {
    return researchData.scaling.filter((r) => r.N === nSize);
  }, [nSize]);

  const rvRows = useMemo(() => {
    return researchData.riscv.scaling.filter((r) => r.N === nSize);
  }, [nSize]);

  const combinedRows = useMemo(() => {
    const out: Array<{
      id: string;
      isa: "MIPS32" | "RISC-V RV32FD";
      name: string;
      passes: string;
      precision: string;
      staticW: number;
      dynIc: number;
      lw: number;
      simCyc: string;
      simCpi: string;
      speedupVsV0: string;
      err100k: string;
      doubleSafe: boolean;
    }> = [];

    const mipsV0Ic = mipsRows.find((r) => r.kernel_id === "V0")?.kernel.total ?? 1;

    for (const r of mipsRows) {
      out.push({
        id: r.kernel_id,
        isa: "MIPS32",
        name: r.kernel_name,
        passes: `${r.passes}P / ${r.unroll_factor}×`,
        precision: r.precision === "double" ? "binary64 (64b)" : "binary32 (32b)",
        staticW: r.kernel.static,
        dynIc: r.kernel.total,
        lw: r.kernel.lw,
        simCyc: r.pipeline.total_cycles.toLocaleString(),
        simCpi: r.pipeline.cpi.toFixed(3),
        speedupVsV0: `${r.sim_pipeline_speedup.toFixed(2)}× (pipe)`,
        err100k: `${(stability100k.get(r.kernel_id) ?? 0).toFixed(2)}%`,
        doubleSafe: r.passes === 2 || r.precision === "double" || r.kernel_id === "V6",
      });
    }

    for (const rv of rvRows) {
      const err = rv.rv_id === "RV-V5" || rv.rv_id === "RV-V5-FMA" || rv.rv_id === "RV-V0" ? "0.00%" : rv.rv_id === "RV-V6" ? "<0.10%" : "564.94%*";
      out.push({
        id: rv.rv_id,
        isa: "RISC-V RV32FD",
        name: rv.name,
        passes: rv.rv_id.includes("V0") ? "2P / 1×" : rv.rv_id.includes("V6") ? "1P / 1×" : "1P / 2×",
        precision: rv.precision === "double" ? "binary64 (64b)" : "binary32 (32b)",
        staticW: rv.rv_kernel.static,
        dynIc: rv.rv_kernel.total,
        lw: rv.rv_kernel.lw,
        simCyc: "RARS IC",
        simCpi: "—",
        speedupVsV0: `${(mipsV0Ic / rv.rv_kernel.total).toFixed(2)}× (IC)`,
        err100k: err,
        doubleSafe: rv.rv_id !== "RV-V3",
      });
    }

    return out.filter((row) => {
      if (filter === "singlepass") return row.passes.startsWith("1P");
      if (filter === "twopass") return row.passes.startsWith("2P");
      if (filter === "double_safe") return row.doubleSafe;
      if (filter === "riscv") return row.isa === "RISC-V RV32FD";
      return true;
    });
  }, [filter, mipsRows, rvRows, stability100k]);

  return (
    <section
      id="explorer"
      aria-labelledby="explorer-heading"
      className="border-y border-[var(--border-subtle)] bg-[var(--bg-secondary)]/40 py-14"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--accent-primary)]">
              Configuration &amp; Cross-ISA Explorer
            </p>
            <h2 id="explorer-heading" className="mt-1 font-display text-2xl font-bold text-[var(--text-primary)] sm:text-3xl">
              Compare All 7 MIPS32 Variants &amp; 5 RISC-V Ports
            </h2>
            <p className="mt-2 max-w-2xl text-sm text-[var(--text-secondary)]">
              Note that MIPS32 timing columns reflect trace-driven 5-stage scoreboard simulation (<code className="font-mono">C_sim</code>),
              while RARS 1.6 reports exact <code className="font-mono">RV32FD</code> dynamic instruction counts (protocol separation preserved).
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <label htmlFor="explorer-size" className="font-mono text-xs font-semibold text-[var(--text-secondary)]">
              Array N:
            </label>
            <select
              id="explorer-size"
              value={nSize}
              onChange={(e) => setNSize(Number(e.target.value))}
              className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-primary)] px-3 py-1.5 font-mono text-sm font-semibold text-[var(--text-primary)]"
            >
              {SIZES.map((s) => (
                <option key={s} value={s}>
                  N = {s} ({s * 4} B)
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-5 flex flex-wrap gap-2" role="group" aria-label="Filter kernel configurations">
          {(
            [
              ["all", "All Kernels (12)"],
              ["singlepass", "Single-Pass Only"],
              ["twopass", "Two-Pass Baselines"],
              ["double_safe", "Numerically Safe (≤0.10%)"],
              ["riscv", "RISC-V RV32FD Ports"],
            ] as Array<[FilterMode, string]>
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setFilter(key)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
                filter === key
                  ? "bg-[var(--accent-primary)] text-slate-950"
                  : "border border-[var(--border-subtle)] bg-[var(--bg-primary)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="panel-surface table-scroll-wrap mt-5 rounded-xl">
          <table className="w-full min-w-[760px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--border-subtle)] bg-[var(--bg-elevated)] font-mono text-[11px] uppercase text-[var(--text-secondary)]">
                <th scope="col" className="px-4 py-3">Kernel</th>
                <th scope="col" className="px-3 py-3">ISA</th>
                <th scope="col" className="px-3 py-3">Strategy</th>
                <th scope="col" className="px-3 py-3">Precision</th>
                <th scope="col" className="px-3 py-3 text-right">Static (w)</th>
                <th scope="col" className="px-3 py-3 text-right">Dyn IC</th>
                <th scope="col" className="px-3 py-3 text-right">Loads (lw)</th>
                <th scope="col" className="px-3 py-3 text-right">Sim Cycles</th>
                <th scope="col" className="px-3 py-3 text-right">Sim CPI</th>
                <th scope="col" className="px-3 py-3 text-right">Speedup</th>
                <th scope="col" className="px-4 py-3 text-right">M=10⁵ Err</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)] tabular-nums">
              {combinedRows.map((row) => {
                const highlight = row.id === "V5" || row.id === "RV-V5-FMA";
                return (
                  <tr
                    key={`${row.isa}-${row.id}`}
                    className={highlight ? "bg-emerald-500/5 font-medium" : "hover:bg-[var(--bg-elevated)]/50"}
                  >
                    <td className="px-4 py-2.5 font-mono font-bold text-[var(--text-primary)]">{row.id}</td>
                    <td className="px-3 py-2.5">
                      <span
                        className={`inline-block rounded px-1.5 py-0.5 font-mono text-[11px] font-semibold ${
                          row.isa === "MIPS32"
                            ? "bg-sky-400/10 text-[var(--accent-primary)]"
                            : "bg-teal-400/10 text-[var(--accent-secondary)]"
                        }`}
                      >
                        {row.isa}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 text-[var(--text-primary)]">{row.passes}</td>
                    <td className="px-3 py-2.5 font-mono text-[var(--text-secondary)]">{row.precision}</td>
                    <td className="px-3 py-2.5 text-right font-mono">{row.staticW}</td>
                    <td className="px-3 py-2.5 text-right font-mono font-bold text-[var(--text-primary)]">
                      {row.dynIc.toLocaleString()}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono">{row.lw}</td>
                    <td className="px-3 py-2.5 text-right font-mono">{row.simCyc}</td>
                    <td className="px-3 py-2.5 text-right font-mono">{row.simCpi}</td>
                    <td className="px-3 py-2.5 text-right font-mono text-[var(--accent-secondary)]">{row.speedupVsV0}</td>
                    <td
                      className={`px-4 py-2.5 text-right font-mono font-semibold ${
                        row.err100k.startsWith("564") ? "text-[var(--status-error)]" : "text-[var(--status-success)]"
                      }`}
                    >
                      {row.err100k}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="mt-2 font-mono text-[11px] text-[var(--text-secondary)]">
          Showing {combinedRows.length} entries at N = {nSize}. *RV-V5-FMA M=10⁵, 10⁶ verified directly in RARS 1.6 (0.000% error); RV-V3 inherits binary32 ULP=1024 cancellation.
        </p>
      </div>
    </section>
  );
}
