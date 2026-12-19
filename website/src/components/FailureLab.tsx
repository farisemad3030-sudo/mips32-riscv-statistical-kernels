import { useEffect, useState } from "react";
import { Pause, Play, RotateCcw, SkipBack, SkipForward } from "lucide-react";
import { researchData } from "../utils/dataHelpers";

interface LabScenario {
  id: string;
  label: string;
  tag: string;
  steps: Array<{
    title: string;
    explanation: string;
    v3State: string;
    v5State: string;
    v6State: string;
    codeSnippet: string;
  }>;
}

const SCENARIOS: LabScenario[] = [
  {
    id: "cancel_100k",
    label: "Offset M = 100,000 (Cancellation Peak)",
    tag: "Recorded MARS + SPIM Measurements",
    steps: [
      {
        title: "Step 1: Load Integer Input (x_i = 100,000 + d_i)",
        explanation: "All kernels read exact 32-bit integers around 100,000 with true population variance = 154.00.",
        v3State: "Loads 20 words cleanly (lw = 20)",
        v5State: "Loads 20 words cleanly (lw = 20)",
        v6State: "Loads 20 words cleanly (lw = 20)",
        codeSnippet: researchData.snippets.v3_loop,
      },
      {
        title: "Step 2: Square & Accumulate Sum of Squares",
        explanation: "Squaring 100,000 yields 10¹⁰. In IEEE-754 binary32 (24-bit mantissa), 1 ULP at 10¹⁰ equals 1,024—nearly 7× larger than the true variance 154.0.",
        v3State: "binary32 E[X²] quantized to ULP=1024",
        v5State: "binary64 (53-bit) ULP ≈ 1.9×10⁻⁶ (exact)",
        v6State: "Subtracts (x_i - mean) BEFORE squaring -> avoids 10¹⁰",
        codeSnippet: researchData.snippets.v5_double,
      },
      {
        title: "Step 3: Finalize Variance & Compare Recorded Outputs",
        explanation: "Subtracting E[X²] - Mean² in binary32 explodes to 1,024.0 (+564.94% error), while V5 achieves exact 154.00 (0.000% error) and runs 2.44× faster than Welford V6.",
        v3State: "Var = 1,024.00 (+564.94% Err)",
        v5State: "Var = 154.00 (0.000% Exact)",
        v6State: "Var = 154.14 (0.09% Err, 21 div.s: 20 loop + 1 final)",
        codeSnippet: researchData.snippets.v6_welford,
      },
    ],
  },
  {
    id: "collapse_250k",
    label: "Offset M ≥ 250,000 (Total Collapse to 0.0)",
    tag: "Recorded MARS + SPIM Measurements",
    steps: [
      {
        title: "Step 1: Accumulate Near 250,000 (X² ≈ 6.25×10¹⁰)",
        explanation: "At M = 250,000, both E[X²] and Mean² round to the exact same binary32 bit pattern (62,499,999,744.0).",
        v3State: "E[X²] == Mean² in binary32",
        v5State: "53-bit binary64 retains full variance bits",
        v6State: "Online recurrence avoids large square",
        codeSnippet: researchData.snippets.v3_loop,
      },
      {
        title: "Step 2: Algebraic Subtraction Collapses to +0.0",
        explanation: "Single-precision algebraic variance collapses completely to 0.00 (100% relative error), whereas V5 double stays exact through M = 1,000,000.",
        v3State: "Var = 0.00 (100% Collapse)",
        v5State: "Var = 154.00 (0.000% Exact)",
        v6State: "Var = 153.93 (0.05% Err)",
        codeSnippet: researchData.snippets.v5_double,
      },
    ],
  },
  {
    id: "hazards_n50",
    label: "Pipeline Hazard Lab (N = 50, MIPS32 vs. RISC-V FMA)",
    tag: "Recorded Scoreboard & RARS Measurements",
    steps: [
      {
        title: "Step 1: Baseline Load-Use + Re-Read Stalls (V0)",
        explanation: "In V0, using an immediately loaded register stalls 1 cycle every time (100 load-use stalls) and Pass 2 re-triggers 415 FP RAW stalls.",
        v3State: "V0: 1,950 cyc (100 Ld-Use, 415 FP RAW)",
        v5State: "V0 CPI_sim = 1.588",
        v6State: "V6 adds 51 div.s -> 964 FP RAW stalls",
        codeSnippet: researchData.snippets.v0_pass2,
      },
      {
        title: "Step 2: Interleaved 2× Schedule & RISC-V fmadd.d",
        explanation: "Loading $t3 and $t4 back-to-back hides load latency (0 load-use stalls) and cuts FP RAW stalls 76.9%–84.1%. Porting to RISC-V fmadd.d drops total IC to 407.",
        v3State: "V3: 820 cyc (0 Ld-Use, 66 FP RAW, 2.38×)",
        v5State: "V5: 861 cyc (0 Ld-Use, 96 FP RAW, 2.26×)",
        v6State: "RV-V5-FMA: 407 IC (-33.3% vs MIPS V5)",
        codeSnippet: researchData.snippets.rv_fma,
      },
    ],
  },
];

export function FailureLab() {
  const [scenarioId, setScenarioId] = useState(SCENARIOS[0].id);
  const [stepIdx, setStepIdx] = useState(0);
  const [playing, setPlaying] = useState(false);

  const scenario = SCENARIOS.find((s) => s.id === scenarioId) ?? SCENARIOS[0];
  const step = scenario.steps[stepIdx] ?? scenario.steps[0];

  useEffect(() => {
    setStepIdx(0);
    setPlaying(false);
  }, [scenarioId]);

  useEffect(() => {
    if (!playing) return;
    const id = window.setInterval(() => {
      setStepIdx((prev) => {
        if (prev + 1 >= scenario.steps.length) {
          setPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, 2200);
    return () => window.clearInterval(id);
  }, [playing, scenario.steps.length]);

  return (
    <section
      id="failure-lab"
      aria-labelledby="lab-heading"
      className="border-y border-[var(--border-subtle)] bg-[var(--bg-secondary)]/40 py-14"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--accent-primary)]">
              Interactive Step-by-Step Case Lab
            </p>
            <h2 id="lab-heading" className="mt-1 font-display text-2xl font-bold text-[var(--text-primary)] sm:text-3xl">
              Step Through Catastrophic Cancellation &amp; Pipeline Hazard Traces
            </h2>
          </div>

          <select
            aria-label="Select lab scenario"
            value={scenarioId}
            onChange={(e) => setScenarioId(e.target.value)}
            className="w-full max-w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-primary)] px-3 py-2 font-mono text-xs font-semibold text-[var(--text-primary)] sm:w-auto"
          >
            {SCENARIOS.map((s) => (
              <option key={s.id} value={s.id}>
                {s.label}
              </option>
            ))}
          </select>
        </div>

        <div className="panel-surface mt-6 rounded-2xl p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-4">
            <div>
              <span className="rounded bg-sky-400/10 px-2 py-0.5 font-mono text-[11px] font-semibold text-[var(--accent-primary)]">
                {scenario.tag} · Step {stepIdx + 1} / {scenario.steps.length}
              </span>
              <h3 className="mt-2 font-display text-lg font-bold text-[var(--text-primary)]">{step.title}</h3>
            </div>

            <div className="flex items-center gap-1.5">
              <button
                type="button"
                aria-label="Previous step"
                disabled={stepIdx === 0}
                onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
                className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] disabled:opacity-40"
              >
                <SkipBack className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={() => setPlaying((p) => !p)}
                className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-[var(--accent-primary)] px-3.5 text-xs font-semibold text-slate-950"
              >
                {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                <span>{playing ? "Pause" : "Play"}</span>
              </button>
              <button
                type="button"
                aria-label="Next step"
                disabled={stepIdx + 1 >= scenario.steps.length}
                onClick={() => setStepIdx((i) => Math.min(scenario.steps.length - 1, i + 1))}
                className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] disabled:opacity-40"
              >
                <SkipForward className="h-4 w-4" />
              </button>
              <button
                type="button"
                aria-label="Reset scenario"
                onClick={() => {
                  setPlaying(false);
                  setStepIdx(0);
                }}
                className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)]"
              >
                <RotateCcw className="h-4 w-4" />
              </button>
            </div>
          </div>

          <p className="mt-4 text-sm leading-relaxed text-[var(--text-secondary)]">{step.explanation}</p>

          <div className="mt-5 grid grid-cols-1 gap-4 lg:grid-cols-12">
            <div className="min-w-0 space-y-3 lg:col-span-5 font-mono text-xs">
              <div className="elevated-surface rounded-lg border-red-500/30 p-3.5">
                <div className="text-[11px] font-bold text-[var(--status-error)]">Baseline / Unprotected Trace</div>
                <div className="mt-1 text-sm font-bold text-[var(--text-primary)]">{step.v3State}</div>
              </div>
              <div className="elevated-surface rounded-lg border-emerald-500/30 p-3.5">
                <div className="text-[11px] font-bold text-[var(--status-success)]">V5 (64-bit Double) Trace</div>
                <div className="mt-1 text-sm font-bold text-[var(--text-primary)]">{step.v5State}</div>
              </div>
              <div className="elevated-surface rounded-lg p-3.5">
                <div className="text-[11px] font-bold text-[var(--accent-secondary)]">V6 Welford / RISC-V FMA Comparison</div>
                <div className="mt-1 text-sm font-bold text-[var(--text-primary)]">{step.v6State}</div>
              </div>
            </div>

            <div className="min-w-0 lg:col-span-7">
              <div className="rounded-xl border border-[var(--border-subtle)] bg-[#070B14] p-4">
                <div className="mb-2 font-mono text-[11px] font-semibold text-sky-400">
                  Actual Kernel Assembly Trace Excerpt
                </div>
                <pre className="max-h-[240px] overflow-auto font-mono text-[11.5px] leading-relaxed text-slate-200">
                  {step.codeSnippet}
                </pre>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
