import { useState } from "react";
import { AlertCircle, CheckCircle2, Layers } from "lucide-react";

const PIPELINE_STAGES = [
  {
    id: 0,
    tag: "Stage 1",
    title: "Controlled Assembly Design",
    count: "12 Kernels (7 MIPS32 + 5 RISC-V)",
    detail:
      "Every standalone kernel isolates pure compute between kernel_start and kernel_end, includes identical blez N<=0 guards, initializes Min/Max in registers (0x7FFFFFFF / 0x80000000), and removes strawman penalties.",
    branchNote: "Note: interactive I/O syscalls (~52 fixed instructions) excluded from pure-kernel timings, while full-program parity (195 for V0, 138 for V3/V5 at N=5) is verified separately.",
    sample: "N=50 input: seeded signed integers [-500, 500] | Stability: M + d_i (True Var = 154.0)",
  },
  {
    id: 1,
    tag: "Stage 2",
    title: "Dual Simulator Cross-Execution",
    count: "497 Verified Simulator Runs",
    detail:
      "All 217 MIPS32 configurations (Exp 1–3) execute identically in both MARS 4.5 and SPIM 8.0 (QtSPIM engine). Exp 4 runs 30 large-N cache traces in MARS, and Exp 5 executes 33 RV32FD runs in RARS 1.6.",
    branchNote: "Zero missing or unverified runs: 434/434 MIPS scaling/ordering/stability runs pass exact Min/Max and Python 64-bit ground-truth checks.",
    sample: "V5 N=50 -> SUM=1,454, AVG=29.08, MIN=-495, MAX=467, VAR=71,520.63 (MARS == SPIM)",
  },
  {
    id: 2,
    tag: "Stage 3",
    title: "Zero-Noise Java Trace Observers",
    count: "MarsProfiler.java & RarsProfiler.java",
    detail:
      "Attached directly to MARS and RARS Memory observers to count basic executed instructions (catching pseudo-instructions like bge -> slt+beq) and fixing MARS GUI's 5-bit funct mask & COP1-to-Other bug.",
    branchNote: "Discrepancy resolved: MARS built-in InstructionStatistics drops COP1 instructions into 'Other'; our observer decodes full 6-bit funct + opcode 0x11.",
    sample: "V0 N=50 basic mix: ALU=416, lw=100, Branch=203, Jump=100, COP1=409 -> Total=1,228",
  },
  {
    id: 3,
    tag: "Stage 4",
    title: "Scoreboard Pipeline & 5-Geometry L1D Cache",
    count: "70 Scoreboard Traces + 36 Cache Traces",
    detail:
      "PipelineSim tracks EX/MEM forwarding, 1-cycle load-use stalls, predict-not-taken branch flushes, and per-register $f0–$f31 COP1 hazards. Both profilers run 5 L1D caches (512B–4KB, 16B lines) across N=64..2048.",
    branchNote: "Reversal detected: additive C_pipe falsely predicted higher CPI for V3/V5, whereas PipelineSim proved CPI drops from 1.588 (V0) to 1.344 (V3) and 1.411 (V5).",
    sample: "Invariant checked on 70/70 runs: IC + ctrl + ld_use + fp_raw + struct + drain == total_cycles",
  },
  {
    id: 4,
    tag: "Stage 5",
    title: "Regression & Failure Attribution",
    count: "3 Flagged Regressions",
    detail:
      "Rather than cherry-picking best cases, all regressions are preserved and explained: (1) V4 4x regresses at N=5 (88 vs 86); (2) V2–V4 single-pass float spikes 564.94% at M=10^5; (3) Welford V6 loses to V0 in simulated cycles (0.93x).",
    branchNote: "Conclusion: 64-bit algebraic V5 (MIPS: 861 cyc, 0.000% err, -50% L1D misses) and RV-V5-FMA (407 insts, 3.12x vs MIPS V0) define the practical Pareto frontier.",
    sample: "Top speedups: V3 2.38x (MIPS C_sim) · V5 2.44x vs V6 · RV-V5-FMA 3.12x vs MIPS V0",
  },
];

export function ExperimentalPipeline() {
  const [selected, setSelected] = useState(0);
  const stage = PIPELINE_STAGES[selected];

  return (
    <section id="pipeline" aria-labelledby="pipeline-heading" className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
      <div>
        <p className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--accent-secondary)]">
          Interactive Methodology Pipeline
        </p>
        <h2 id="pipeline-heading" className="mt-1 font-display text-2xl font-bold text-[var(--text-primary)] sm:text-3xl">
          Five-Stage Instrumentation, Verification &amp; Anomaly Filtering
        </h2>
        <p className="mt-2 max-w-2xl text-sm text-[var(--text-secondary)]">
          Click any stage below to inspect sample volumes, observer instrumentation rules, and flagged hardware/numerical failures.
        </p>
      </div>

      <div className="mt-8 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5" role="tablist" aria-label="Experimental stages">
        {PIPELINE_STAGES.map((s) => {
          const active = s.id === selected;
          return (
            <button
              key={s.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setSelected(s.id)}
              className={`rounded-xl p-4 text-left transition-all ${
                active
                  ? "panel-surface border-[var(--accent-primary)] ring-1 ring-[var(--accent-primary)]"
                  : "panel-surface opacity-85 hover:opacity-100"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-bold text-[var(--accent-primary)]">{s.tag}</span>
                <Layers className="h-3.5 w-3.5 text-[var(--text-secondary)]" aria-hidden="true" />
              </div>
              <div className="mt-1.5 text-sm font-semibold text-[var(--text-primary)]">{s.title}</div>
              <div className="mt-1 font-mono text-[11px] text-[var(--text-secondary)]">{s.count}</div>
            </button>
          );
        })}
      </div>

      <div className="panel-surface mt-5 rounded-xl p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-display text-lg font-bold text-[var(--text-primary)]">
            {stage.tag}: {stage.title}
          </h3>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-sky-400/10 px-3 py-1 font-mono text-xs font-semibold text-[var(--accent-primary)]">
            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" /> {stage.count}
          </span>
        </div>

        <p className="mt-3 text-sm leading-relaxed text-[var(--text-secondary)]">{stage.detail}</p>

        <div className="mt-4 flex items-start gap-2.5 rounded-lg border border-amber-500/30 bg-amber-500/5 p-3.5 text-xs leading-relaxed text-[var(--text-primary)]">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" aria-hidden="true" />
          <span>{stage.branchNote}</span>
        </div>

        <div className="mt-4 rounded-lg bg-[var(--bg-primary)] px-3.5 py-2.5 font-mono text-xs text-[var(--accent-secondary)]">
          Sample Telemetry: {stage.sample}
        </div>
      </div>
    </section>
  );
}
