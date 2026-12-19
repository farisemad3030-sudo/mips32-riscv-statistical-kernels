import { CheckCircle2, GitCompare } from "lucide-react";
import { useState } from "react";

const DISCREPANCIES = [
  {
    id: "mars-gui",
    title: "MARS Built-in InstructionStatistics GUI vs. MarsProfiler.java",
    status: "Bug Fixed in Observer",
    leftLabel: "MARS Built-in GUI Tool",
    leftDetail:
      "Masks funct with 5 bits (bin & 0x1F) and classifies all Coprocessor 1 (COP1 opcode 0x11) floating-point operations into 'Other'.",
    rightLabel: "MarsProfiler.java (Custom Observer)",
    rightDetail:
      "Masks full 6-bit funct (0x3F), decodes opcode 0x11 (distinguishing bc1f/bc1t branches vs FP arithmetic), while matching `Mars4_5.jar nc ic` 100%.",
  },
  {
    id: "cpi-reversal",
    title: "Additive Analytical Model (C_pipe) vs. Scoreboard Pipeline (C_sim)",
    status: "Direction Reversal Resolved",
    leftLabel: "Additive C_pipe Model",
    leftDetail:
      "Applies fixed penalties per class; falsely implies CPI rises from 1.459 (V0) to 1.684 (V3) & 1.793 (V5) because it cannot see instruction scheduling.",
    rightLabel: "Trace-Driven Scoreboard C_sim",
    rightDetail:
      "Tracks EX/MEM forwarding & $f0–$f31 RAW dependencies: 2× interleaving cuts load-use stalls 100→0 and slashes FP RAW stalls 415→66/96, lowering CPI from 1.588 to 1.344 (V3) & 1.411 (V5).",
  },
  {
    id: "cross-isa",
    title: "MIPS32 (MARS 4.5 / SPIM 8.0) vs. RISC-V RV32FD (RARS 1.6)",
    status: "Architectural ISA Gain",
    leftLabel: "MIPS32 Encoding (V5: 610 IC)",
    leftDetail:
      "Expands bge/ble pseudo-branches to 2 instructions (slt + beq), splits int→double into mtc1 + cvt.d.w, and lacks fused multiply-add.",
    rightLabel: "RISC-V RV32FD (RV-V5-FMA: 407 IC)",
    rightDetail:
      "Uses 1-instruction bge/ble branches, direct fcvt.d.w, and hardware fmadd.d/fnmsub.d (-33.3% vs MIPS V5; 3.12× vs MIPS V0 at N=100; identical -50% L1D misses).",
  },
];

export function VerificationSection() {
  const [activeId, setActiveId] = useState(DISCREPANCIES[0].id);
  const current = DISCREPANCIES.find((d) => d.id === activeId) ?? DISCREPANCIES[0];

  return (
    <section id="verification" aria-labelledby="verify-heading" className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
      <div>
        <p className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--accent-secondary)]">
          Cross-Simulator &amp; Cross-ISA Verification
        </p>
        <h2 id="verify-heading" className="mt-1 font-display text-2xl font-bold text-[var(--text-primary)] sm:text-3xl">
          MARS 4.5 vs. SPIM 8.0 vs. RARS 1.6 Parity &amp; Discrepancy Explorer
        </h2>
      </div>

      <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="panel-surface rounded-xl p-4">
          <div className="flex items-center justify-between">
            <span className="font-mono text-xs font-bold text-[var(--text-secondary)]">MARS 4.5 ↔ SPIM 8.0</span>
            <CheckCircle2 className="h-4 w-4 text-[var(--status-success)]" aria-hidden="true" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-[var(--status-success)]">217 / 217</div>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            434 cross-executed runs pass exact Min/Max and Python 64-bit numeric tolerance checks (0 uncompared).
          </p>
        </div>

        <div className="panel-surface rounded-xl p-4">
          <div className="flex items-center justify-between">
            <span className="font-mono text-xs font-bold text-[var(--text-secondary)]">RARS 1.6 (RV32FD)</span>
            <CheckCircle2 className="h-4 w-4 text-[var(--status-success)]" aria-hidden="true" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-[var(--accent-secondary)]">33 / 33</div>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            25 scaling runs + 2 FMA stability checks (0.000% err) + 6 direct L1D cache runs verified.
          </p>
        </div>

        <div className="panel-surface rounded-xl p-4">
          <div className="flex items-center justify-between">
            <span className="font-mono text-xs font-bold text-[var(--text-secondary)]">PIPELINE ACCOUNTING</span>
            <CheckCircle2 className="h-4 w-4 text-[var(--status-success)]" aria-hidden="true" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-[var(--accent-primary)]">70 / 70</div>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            Exact cycle sum identity holds across all 7 kernels × 10 sizes; 0 missing traces.
          </p>
        </div>
      </div>

      <div className="mt-6 flex flex-wrap gap-2">
        {DISCREPANCIES.map((d) => (
          <button
            key={d.id}
            type="button"
            onClick={() => setActiveId(d.id)}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
              activeId === d.id
                ? "bg-[var(--accent-primary)] text-slate-950"
                : "border border-[var(--border-subtle)] bg-[var(--bg-secondary)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            <GitCompare className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{d.title}</span>
          </button>
        ))}
      </div>

      <div className="panel-surface mt-4 rounded-xl p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-subtle)] pb-3">
          <h3 className="font-display text-base font-bold text-[var(--text-primary)]">{current.title}</h3>
          <span className="rounded-full bg-teal-400/10 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-[var(--accent-secondary)]">
            {current.status}
          </span>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="elevated-surface rounded-lg p-4">
            <div className="font-mono text-xs font-bold text-[var(--status-error)]">{current.leftLabel}</div>
            <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">{current.leftDetail}</p>
          </div>
          <div className="elevated-surface rounded-lg border-[var(--accent-secondary)]/40 p-4">
            <div className="font-mono text-xs font-bold text-[var(--status-success)]">{current.rightLabel}</div>
            <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">{current.rightDetail}</p>
          </div>
        </div>
      </div>
    </section>
  );
}
