import { useMemo, useState } from "react";
import { Download, Table as TableIcon } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { downloadCsv, researchData } from "../utils/dataHelpers";

type TabId = "scaling" | "mix" | "stability" | "cache_riscv";

const TABS: Array<{ id: TabId; label: string }> = [
  { id: "scaling", label: "1. Scaling & Sim Cycles" },
  { id: "mix", label: "2. Mix & Hazard Stalls (N=50)" },
  { id: "stability", label: "3. Numerical Stability (M=0..10⁶)" },
  { id: "cache_riscv", label: "4. L1D Cache & RISC-V FMA" },
];

export function ResultsDashboard() {
  const [tab, setTab] = useState<TabId>("scaling");
  const [showTable, setShowTable] = useState(false);

  const scalingSeries = useMemo(() => {
    const sizes = Array.from(new Set(researchData.scaling.map((r) => r.N))).sort((a, b) => a - b);
    return sizes.map((n) => {
      const row: Record<string, number> = { N: n };
      researchData.scaling
        .filter((r) => r.N === n)
        .forEach((r) => {
          row[`${r.kernel_id}_ic`] = r.kernel.total;
          row[`${r.kernel_id}_cyc`] = r.pipeline.total_cycles;
        });
      return row;
    });
  }, []);

  const mixSeries = useMemo(() => {
    return researchData.scaling
      .filter((r) => r.N === 50)
      .map((r) => ({
        kernel: r.kernel_id,
        ALU: r.kernel.alu,
        Memory: r.kernel.memory,
        Branch: r.kernel.branch,
        Jump: r.kernel.jump,
        FP: r.kernel.fp,
        CtrlStall: r.pipeline.control_stalls,
        LoadUse: r.pipeline.load_use_stalls,
        FpRaw: r.pipeline.fp_raw_stalls,
        TotalCyc: r.pipeline.total_cycles,
      }));
  }, []);

  const stabilitySeries = useMemo(() => {
    const offsets = Array.from(new Set(researchData.stability.map((r) => r.offset))).sort((a, b) => a - b);
    return offsets.map((off) => {
      const byK = new Map(
        researchData.stability.filter((r) => r.offset === off).map((r) => [r.kernel_id, r.var_rel_error_pct])
      );
      return {
        label: off === 0 ? "0" : off >= 1000 ? `${off / 1000}k` : String(off),
        offset: off,
        V0: byK.get("V0") ?? 0,
        V3: byK.get("V3") ?? 0,
        V5: byK.get("V5") ?? 0,
        V6: byK.get("V6") ?? 0,
      };
    });
  }, []);

  const cacheSeries = useMemo(() => {
    const ns = [64, 128, 256, 512, 1024, 2048];
    return ns.map((n) => {
      const v0 = researchData.cache.find((r) => r.N === n && r.kernel_id === "V0");
      const v5 = researchData.cache.find((r) => r.N === n && r.kernel_id === "V5");
      return {
        label: `${n} (${n * 4}B)`,
        N: n,
        V0_1KB: v0?.caches.dm_1KB.misses ?? 0,
        V5_1KB: v5?.caches.dm_1KB.misses ?? 0,
        V0_2KB: v0?.caches.dm_2KB.misses ?? 0,
        V5_2KB: v5?.caches.dm_2KB.misses ?? 0,
      };
    });
  }, []);

  const rvFmaSeries = useMemo(() => {
    const rvSizes = [5, 10, 20, 50, 100];
    return rvSizes.map((n) => {
      const mipsV0 = researchData.scaling.find((r) => r.N === n && r.kernel_id === "V0")?.kernel.total ?? 0;
      const mipsV5 = researchData.scaling.find((r) => r.N === n && r.kernel_id === "V5")?.kernel.total ?? 0;
      const rvV5 = researchData.riscv.scaling.find((r) => r.N === n && r.rv_id === "RV-V5")?.rv_kernel.total ?? 0;
      const rvFma = researchData.riscv.scaling.find((r) => r.N === n && r.rv_id === "RV-V5-FMA")?.rv_kernel.total ?? 0;
      const rvV6 = researchData.riscv.scaling.find((r) => r.N === n && r.rv_id === "RV-V6")?.rv_kernel.total ?? 0;
      return { label: `N=${n}`, N: n, mipsV0, mipsV5, rvV5, rvFma, rvV6 };
    });
  }, []);

  const handleExportCsv = () => {
    if (tab === "scaling") {
      downloadCsv(
        "mips_scaling_cycles.csv",
        ["N", "V0_IC", "V3_IC", "V5_IC", "V6_IC", "V0_SimCyc", "V3_SimCyc", "V5_SimCyc", "V6_SimCyc"],
        scalingSeries.map((r) => [
          r.N, r.V0_ic, r.V3_ic, r.V5_ic, r.V6_ic, r.V0_cyc, r.V3_cyc, r.V5_cyc, r.V6_cyc,
        ])
      );
    } else if (tab === "mix") {
      downloadCsv(
        "instruction_mix_n50.csv",
        ["Kernel", "ALU", "Memory", "Branch", "Jump", "FP", "CtrlStall", "LoadUse", "FpRaw", "TotalCyc"],
        mixSeries.map((r) => [r.kernel, r.ALU, r.Memory, r.Branch, r.Jump, r.FP, r.CtrlStall, r.LoadUse, r.FpRaw, r.TotalCyc])
      );
    } else if (tab === "stability") {
      downloadCsv(
        "numerical_stability_offsets.csv",
        ["Offset", "V0_Err_Pct", "V3_Err_Pct", "V5_Err_Pct", "V6_Err_Pct"],
        stabilitySeries.map((r) => [r.offset, r.V0, r.V3, r.V5, r.V6])
      );
    } else {
      downloadCsv(
        "l1d_cache_misses.csv",
        ["N", "V0_1KB_DM", "V5_1KB_DM", "V0_2KB_DM", "V5_2KB_DM"],
        cacheSeries.map((r) => [r.N, r.V0_1KB, r.V5_1KB, r.V0_2KB, r.V5_2KB])
      );
    }
  };

  return (
    <section id="dashboard" aria-labelledby="dashboard-heading" className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--accent-secondary)]">
            Interactive Results Dashboard
          </p>
          <h2 id="dashboard-heading" className="mt-1 font-display text-2xl font-bold text-[var(--text-primary)] sm:text-3xl">
            Verified Charts, Tooltips &amp; Underlying Telemetry
          </h2>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setShowTable((s) => !s)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-secondary)] px-3 py-1.5 text-xs font-semibold text-[var(--text-primary)] hover:border-[var(--accent-primary)]"
          >
            <TableIcon className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{showTable ? "Hide Data Table" : "View Data Table"}</span>
          </button>
          <button
            type="button"
            onClick={handleExportCsv}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-secondary)] px-3 py-1.5 text-xs font-semibold text-[var(--accent-primary)] hover:border-[var(--accent-primary)]"
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Export CSV</span>
          </button>
        </div>
      </div>

      <div className="mt-6 flex flex-wrap gap-2" role="tablist" aria-label="Dashboard chart views">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            onClick={() => setTab(t.id)}
            className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
              tab === t.id
                ? "bg-[var(--accent-primary)] text-slate-950"
                : "border border-[var(--border-subtle)] bg-[var(--bg-secondary)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="panel-surface mt-5 rounded-2xl p-4 sm:p-6">
        <div className={tab === "cache_riscv" ? "w-full" : "h-[340px] w-full"}>
          {tab === "scaling" && (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={scalingSeries} margin={{ top: 10, right: 16, left: 4, bottom: 22 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" opacity={0.5} />
                <XAxis dataKey="N" stroke="var(--text-secondary)" fontSize={11} label={{ value: "Array Size N", position: "insideBottom", offset: -12, fill: "var(--text-secondary)", fontSize: 11 }} />
                <YAxis stroke="var(--text-secondary)" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "var(--bg-secondary)", borderColor: "var(--border-subtle)", color: "var(--text-primary)", fontSize: 12 }} />
                <Legend verticalAlign="top" wrapperStyle={{ fontSize: 11, paddingBottom: 12 }} />
                <Line isAnimationActive={false} type="monotone" dataKey="V6_cyc" name="V6 Welford Sim Cycles" stroke="#F87171" strokeWidth={2.2} strokeDasharray="4 4" dot={{ r: 3 }} />
                <Line isAnimationActive={false} type="monotone" dataKey="V0_cyc" name="V0 Baseline Sim Cycles" stroke="#94A3B8" strokeWidth={2} dot={{ r: 3 }} />
                <Line isAnimationActive={false} type="monotone" dataKey="V0_ic" name="V0 Dynamic IC" stroke="#38BDF8" strokeWidth={1.8} strokeDasharray="3 3" dot={false} />
                <Line isAnimationActive={false} type="monotone" dataKey="V5_cyc" name="V5 Double Sim Cycles" stroke="#22C55E" strokeWidth={2.5} dot={{ r: 3.5 }} />
                <Line isAnimationActive={false} type="monotone" dataKey="V3_cyc" name="V3 Float Sim Cycles" stroke="#2DD4BF" strokeWidth={2.2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          )}

          {tab === "mix" && (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={mixSeries} margin={{ top: 10, right: 16, left: 4, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" opacity={0.5} />
                <XAxis dataKey="kernel" stroke="var(--text-secondary)" fontSize={11} />
                <YAxis stroke="var(--text-secondary)" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "var(--bg-secondary)", borderColor: "var(--border-subtle)", color: "var(--text-primary)", fontSize: 12 }} />
                <Legend verticalAlign="top" wrapperStyle={{ fontSize: 11, paddingBottom: 12 }} />
                <Bar isAnimationActive={false} dataKey="ALU" stackId="ic" fill="#38BDF8" />
                <Bar isAnimationActive={false} dataKey="FP" stackId="ic" fill="#2DD4BF" />
                <Bar isAnimationActive={false} dataKey="Branch" stackId="ic" fill="#FBBF24" />
                <Bar isAnimationActive={false} dataKey="Memory" stackId="ic" fill="#F87171" />
                <Bar isAnimationActive={false} dataKey="LoadUse" name="Load-Use Stalls" stackId="stall" fill="#FB7185" />
                <Bar isAnimationActive={false} dataKey="FpRaw" name="FP RAW Stalls" stackId="stall" fill="#A855F7" />
              </BarChart>
            </ResponsiveContainer>
          )}

          {tab === "stability" && (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stabilitySeries} margin={{ top: 10, right: 16, left: 4, bottom: 22 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" opacity={0.5} />
                <XAxis dataKey="label" stroke="var(--text-secondary)" fontSize={11} label={{ value: "Mean Offset M (True Variance = 154.0)", position: "insideBottom", offset: -12, fill: "var(--text-secondary)", fontSize: 11 }} />
                <YAxis stroke="var(--text-secondary)" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "var(--bg-secondary)", borderColor: "var(--border-subtle)", color: "var(--text-primary)", fontSize: 12 }} />
                <Legend verticalAlign="top" wrapperStyle={{ fontSize: 11, paddingBottom: 12 }} />
                <Bar isAnimationActive={false} dataKey="V3" name="V3 Single-Pass Float (% Err)" fill="#F87171" />
                <Bar isAnimationActive={false} dataKey="V6" name="V6 Welford Float (% Err)" fill="#FBBF24" />
                <Bar isAnimationActive={false} dataKey="V5" name="V5 64-bit Double (% Err)" fill="#22C55E" />
              </BarChart>
            </ResponsiveContainer>
          )}

          {tab === "cache_riscv" && (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <div className="h-[260px] lg:h-[340px]">
                <p className="mb-1 font-mono text-[11px] font-semibold text-[var(--text-secondary)]">
                  L1D Cache Misses (1KB &amp; 2KB DM, 16B Lines)
                </p>
                <ResponsiveContainer width="100%" height="88%">
                  <BarChart data={cacheSeries} margin={{ top: 6, right: 10, left: 0, bottom: 4 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" opacity={0.5} />
                    <XAxis dataKey="label" stroke="var(--text-secondary)" fontSize={10} />
                    <YAxis stroke="var(--text-secondary)" fontSize={10} />
                    <Tooltip contentStyle={{ backgroundColor: "var(--bg-secondary)", borderColor: "var(--border-subtle)", color: "var(--text-primary)", fontSize: 12 }} />
                    <Legend verticalAlign="top" wrapperStyle={{ fontSize: 10, paddingBottom: 6 }} />
                    <Bar isAnimationActive={false} dataKey="V0_1KB" name="V0 1KB" fill="#F87171" />
                    <Bar isAnimationActive={false} dataKey="V0_2KB" name="V0 2KB" fill="#FBBF24" />
                    <Bar isAnimationActive={false} dataKey="V5_2KB" name="V5 (−50%)" fill="#22C55E" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="h-[260px] lg:h-[340px]">
                <p className="mb-1 font-mono text-[11px] font-semibold text-[var(--text-secondary)]">
                  MIPS32 vs. RISC-V RV32FD &amp; fmadd.d Dynamic IC
                </p>
                <ResponsiveContainer width="100%" height="88%">
                  <BarChart data={rvFmaSeries} margin={{ top: 6, right: 10, left: 0, bottom: 4 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" opacity={0.5} />
                    <XAxis dataKey="label" stroke="var(--text-secondary)" fontSize={10} />
                    <YAxis stroke="var(--text-secondary)" fontSize={10} />
                    <Tooltip contentStyle={{ backgroundColor: "var(--bg-secondary)", borderColor: "var(--border-subtle)", color: "var(--text-primary)", fontSize: 12 }} />
                    <Legend verticalAlign="top" wrapperStyle={{ fontSize: 10, paddingBottom: 6 }} />
                    <Bar isAnimationActive={false} dataKey="mipsV0" name="MIPS V0" fill="#94A3B8" />
                    <Bar isAnimationActive={false} dataKey="mipsV5" name="MIPS V5" fill="#38BDF8" />
                    <Bar isAnimationActive={false} dataKey="rvV5" name="RV-V5" fill="#2DD4BF" />
                    <Bar isAnimationActive={false} dataKey="rvFma" name="RV-V5+FMA" fill="#22C55E" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </div>

        {showTable && (
          <div className="table-scroll-wrap mt-6 border-t border-[var(--border-subtle)] pt-4">
            <table className="w-full min-w-[540px] text-left font-mono text-xs tabular-nums">
              <thead>
                <tr className="border-b border-[var(--border-subtle)] text-[var(--text-secondary)]">
                  {tab === "scaling" && ["N", "V0 IC", "V3 IC", "V5 IC", "V0 SimCyc", "V3 SimCyc", "V5 SimCyc", "V6 SimCyc"].map((h) => <th key={h} className="px-2 py-2">{h}</th>)}
                  {tab === "mix" && ["Kernel", "ALU", "Mem", "Branch", "FP", "Load-Use", "FP RAW", "SimCyc"].map((h) => <th key={h} className="px-2 py-2">{h}</th>)}
                  {tab === "stability" && ["Offset M", "V0 %Err", "V3 %Err", "V5 %Err", "V6 %Err"].map((h) => <th key={h} className="px-2 py-2">{h}</th>)}
                  {tab === "cache_riscv" && ["N (Bytes)", "V0 1KB DM", "V5 1KB DM", "V0 2KB DM", "V5 2KB DM"].map((h) => <th key={h} className="px-2 py-2">{h}</th>)}
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {tab === "scaling" &&
                  scalingSeries.map((r) => (
                    <tr key={r.N}>
                      <td className="px-2 py-1.5 font-bold">{r.N}</td>
                      <td className="px-2 py-1.5">{r.V0_ic}</td>
                      <td className="px-2 py-1.5">{r.V3_ic}</td>
                      <td className="px-2 py-1.5">{r.V5_ic}</td>
                      <td className="px-2 py-1.5">{r.V0_cyc}</td>
                      <td className="px-2 py-1.5 text-[var(--accent-secondary)]">{r.V3_cyc}</td>
                      <td className="px-2 py-1.5 text-[var(--status-success)]">{r.V5_cyc}</td>
                      <td className="px-2 py-1.5 text-[var(--status-error)]">{r.V6_cyc}</td>
                    </tr>
                  ))}
                {tab === "mix" &&
                  mixSeries.map((r) => (
                    <tr key={r.kernel}>
                      <td className="px-2 py-1.5 font-bold">{r.kernel}</td>
                      <td className="px-2 py-1.5">{r.ALU}</td>
                      <td className="px-2 py-1.5">{r.Memory}</td>
                      <td className="px-2 py-1.5">{r.Branch}</td>
                      <td className="px-2 py-1.5">{r.FP}</td>
                      <td className="px-2 py-1.5">{r.LoadUse}</td>
                      <td className="px-2 py-1.5">{r.FpRaw}</td>
                      <td className="px-2 py-1.5 font-bold">{r.TotalCyc}</td>
                    </tr>
                  ))}
                {tab === "stability" &&
                  stabilitySeries.map((r) => (
                    <tr key={r.offset}>
                      <td className="px-2 py-1.5 font-bold">{r.offset.toLocaleString()}</td>
                      <td className="px-2 py-1.5">{r.V0.toFixed(2)}%</td>
                      <td className="px-2 py-1.5 text-[var(--status-error)]">{r.V3.toFixed(2)}%</td>
                      <td className="px-2 py-1.5 text-[var(--status-success)]">{r.V5.toFixed(3)}%</td>
                      <td className="px-2 py-1.5">{r.V6.toFixed(2)}%</td>
                    </tr>
                  ))}
                {tab === "cache_riscv" &&
                  cacheSeries.map((r) => (
                    <tr key={r.N}>
                      <td className="px-2 py-1.5 font-bold">{r.label}</td>
                      <td className="px-2 py-1.5">{r.V0_1KB}</td>
                      <td className="px-2 py-1.5 text-[var(--status-success)]">{r.V5_1KB}</td>
                      <td className="px-2 py-1.5">{r.V0_2KB}</td>
                      <td className="px-2 py-1.5 text-[var(--status-success)]">{r.V5_2KB}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
            {tab === "cache_riscv" && (
              <table className="mt-4 w-full min-w-[540px] border-t border-[var(--border-subtle)] pt-3 text-left font-mono text-xs tabular-nums">
                <thead>
                  <tr className="border-b border-[var(--border-subtle)] text-[var(--text-secondary)]">
                    {["Size", "MIPS V0 IC", "MIPS V5 IC", "RV-V5 IC", "RV-V5+FMA IC", "RV-V6 (fmadd.s) IC"].map((h) => (
                      <th key={h} className="px-2 py-2">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-subtle)]">
                  {rvFmaSeries.map((r) => (
                    <tr key={r.N}>
                      <td className="px-2 py-1.5 font-bold">{r.label}</td>
                      <td className="px-2 py-1.5">{r.mipsV0}</td>
                      <td className="px-2 py-1.5">{r.mipsV5}</td>
                      <td className="px-2 py-1.5 text-[var(--accent-secondary)]">{r.rvV5}</td>
                      <td className="px-2 py-1.5 text-[var(--status-success)]">{r.rvFma}</td>
                      <td className="px-2 py-1.5">{r.rvV6}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
