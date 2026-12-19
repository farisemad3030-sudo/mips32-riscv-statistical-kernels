import { useState } from "react";
import { Cpu } from "lucide-react";

const MODELS = [
  {
    id: "single",
    name: "Single-Cycle Normalized (600 ps)",
    equation: "T_single = IC_kernel × 600 ps",
    basis: "I-Mem (200) + RF (50) + ALU (100) + D-Mem (200) + WB (50) = 600 ps lw-bound cycle",
    caveat: "Idealizes unit-cycle COP1 execution strictly to isolate dynamic IC reduction (V3/V5: 2.01× at N=50).",
  },
  {
    id: "waste",
    name: "Ideal Variable-Clock Waste (Eq. 1)",
    equation: "Waste = (T_single − Σ N_c·d_c) / T_single × 100%",
    basis: "d_ALU=400 ps, d_Mem=600 ps, d_Br=350 ps, d_Jump=200 ps, d_FP=500 ps",
    caveat: "Explains why V2 rises to 28.80% waste despite 30.5% faster T_single than V1 (removing 600 ps loads raises jump share).",
  },
  {
    id: "additive",
    name: "Additive Pipelined Model (C_pipe)",
    equation: "C_pipe = IC + 0.50·N_br + 0.25·N_mem + Σ ΔL_f·N_f",
    basis: "ΔL = 1 (add/sub/cvt), 3/4 (mul.s/.d), 11/16 (div.s/.d), 12/18 (sqrt.s/.d)",
    caveat: "Useful high-level penalty sum, but blind to instruction interleaving—predicts higher CPI for V3/V5 than V0.",
  },
  {
    id: "scoreboard",
    name: "Trace-Driven 5-Stage + COP1 Scoreboard (C_sim)",
    equation: "C_sim = IC + S_ctrl + S_ld + S_fp + S_struct + C_drain",
    basis: "EX/MEM forwarding, 1-cycle lw load-use interlock, runtime taken-branch flush, $f0–$f31 RAW scoreboard",
    caveat: "Exact accounting verified across 70/70 runs. Proves 2× interleaving cuts true CPI from 1.588 (V0) to 1.344 (V3) & 1.411 (V5).",
  },
];

export function TimingArchitectureSection() {
  const [selected, setSelected] = useState(3);
  const model = MODELS[selected];

  return (
    <section aria-labelledby="arch-heading" className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
      <div>
        <p className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--accent-secondary)]">
          Hardware Timing &amp; Pipeline Equations
        </p>
        <h2 id="arch-heading" className="mt-1 font-display text-2xl font-bold text-[var(--text-primary)] sm:text-3xl">
          Analytical Delay Models vs. Cycle-Accurate Scoreboard Execution
        </h2>
      </div>

      <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {MODELS.map((m, i) => (
          <button
            key={m.id}
            type="button"
            onClick={() => setSelected(i)}
            className={`panel-surface rounded-xl p-4 text-left transition-colors ${
              selected === i ? "border-[var(--accent-primary)] ring-1 ring-[var(--accent-primary)]" : "opacity-85 hover:opacity-100"
            }`}
          >
            <div className="flex items-center gap-2 font-mono text-xs font-bold text-[var(--accent-primary)]">
              <Cpu className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Model {i + 1}</span>
            </div>
            <div className="mt-1.5 text-sm font-semibold text-[var(--text-primary)]">{m.name}</div>
          </button>
        ))}
      </div>

      <div className="panel-surface mt-4 rounded-xl p-6">
        <div className="font-mono text-sm font-bold text-[var(--accent-secondary)]">{model.equation}</div>
        <p className="mt-3 text-sm text-[var(--text-primary)]">
          <strong>Architectural Basis:</strong> {model.basis}
        </p>
        <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
          <strong>Model Assumption &amp; Scope:</strong> {model.caveat}
        </p>
      </div>
    </section>
  );
}
