import { AlertTriangle, CheckCircle2, Terminal } from "lucide-react";
import { useState } from "react";
import { researchData } from "../utils/dataHelpers";

export function MotivationSection() {
  const [mode, setMode] = useState<"naive" | "stress">("stress");
  const s0 = researchData.stability.filter((r) => r.offset === 0);
  const s100k = researchData.stability.filter((r) => r.offset === 100000);
  const rows = mode === "naive" ? s0 : s100k;

  const pick = (kid: string) => rows.find((r) => r.kernel_id === kid);

  return (
    <section
      aria-labelledby="motivation-heading"
      className="border-y border-[var(--border-subtle)] bg-[var(--bg-secondary)]/50 py-14"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--accent-primary)]">
              Motivation &amp; Root Fault Walkthrough
            </p>
            <h2 id="motivation-heading" className="mt-1 font-display text-2xl font-bold text-[var(--text-primary)] sm:text-3xl">
              Why Naive Testing Passes While Real Inputs Trigger 564.94% Error
            </h2>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[var(--text-secondary)]">
              On small textbook arrays (<code className="font-mono">M = 0</code> or <code className="font-mono">[10..50]</code>),
              all seven kernels agree to 0.00% error. Shift the identical distribution by{" "}
              <code className="font-mono">M = 100,000</code> and 32-bit single-pass float suffers severe IEEE-754 cancellation—while
              Welford&apos;s fix stalls the pipeline with <code className="font-mono">51 div.s</code> divisions.
            </p>
          </div>

          <div className="inline-flex rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-primary)] p-1">
            <button
              type="button"
              onClick={() => setMode("naive")}
              className={`rounded-md px-3 py-1.5 text-xs font-semibold transition-colors ${
                mode === "naive"
                  ? "bg-[var(--accent-primary)] text-slate-950"
                  : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              Textbook Input (M = 0)
            </button>
            <button
              type="button"
              onClick={() => setMode("stress")}
              className={`rounded-md px-3 py-1.5 text-xs font-semibold transition-colors ${
                mode === "stress"
                  ? "bg-red-600 text-white"
                  : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              Stress Offset (M = 100,000)
            </button>
          </div>
        </div>

        <div className="mt-8 grid grid-cols-1 gap-5 lg:grid-cols-3">
          {/* V3 Single-Pass Float */}
          <div className="panel-surface rounded-xl p-5">
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs font-bold text-[var(--text-secondary)]">
                V3 · SINGLE-PASS FLOAT (binary32)
              </span>
              {mode === "stress" ? (
                <span className="inline-flex items-center gap-1 rounded-full bg-red-500/15 px-2.5 py-0.5 font-mono text-xs font-semibold text-[var(--status-error)]">
                  <AlertTriangle className="h-3 w-3" /> +{pick("V3")?.var_rel_error_pct.toFixed(2)}% Err
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2.5 py-0.5 font-mono text-xs font-semibold text-[var(--status-success)]">
                  <CheckCircle2 className="h-3 w-3" /> Exact
                </span>
              )}
            </div>
            <div className="mt-4 font-mono text-2xl font-bold tabular-nums text-[var(--text-primary)]">
              Var = {pick("V3")?.mars_var.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
              <span className="ml-2 text-xs font-normal text-[var(--text-secondary)]">(True: 154.00)</span>
            </div>
            <pre className="mt-4 overflow-x-auto rounded-lg bg-[var(--bg-primary)] p-3 font-mono text-xs text-[var(--text-secondary)]">
{`sub.s $f20, $f18, $f19  # E[X²] - Mean²
# At M=100,000: X² ≈ 10¹⁰ (ULP = 1,024)
# True variance (154) < 1 ULP -> rounds to 1024.0`}
            </pre>
          </div>

          {/* V6 Welford Float */}
          <div className="panel-surface rounded-xl p-5">
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs font-bold text-[var(--text-secondary)]">
                V6 · WELFORD ONLINE (binary32)
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-2.5 py-0.5 font-mono text-xs font-semibold text-amber-400">
                <Terminal className="h-3 w-3" /> {pick("V6")?.var_rel_error_pct.toFixed(2)}% Err
              </span>
            </div>
            <div className="mt-4 font-mono text-2xl font-bold tabular-nums text-[var(--text-primary)]">
              Var = {pick("V6")?.mars_var.toFixed(2)}
              <span className="ml-2 text-xs font-normal text-[var(--status-error)]">2,099 sim cyc (0.93×)</span>
            </div>
            <pre className="mt-4 overflow-x-auto rounded-lg bg-[var(--bg-primary)] p-3 font-mono text-xs text-[var(--text-secondary)]">
{`div.s $f17, $f16, $f15  # delta / k EVERY sample
# 51 div.s ops (50 loop + 1 final) -> 964 FP RAW stalls:
# Welford is 7.6% slower than baseline V0 at N=50`}
            </pre>
          </div>

          {/* V5 Single-Pass Double */}
          <div className="panel-surface rounded-xl border-[var(--accent-secondary)]/50 p-5">
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs font-bold text-[var(--accent-secondary)]">
                V5 · SINGLE-PASS 2× DOUBLE (binary64)
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2.5 py-0.5 font-mono text-xs font-semibold text-[var(--status-success)]">
                <CheckCircle2 className="h-3 w-3" /> {pick("V5")?.var_rel_error_pct.toFixed(3)}% Err
              </span>
            </div>
            <div className="mt-4 font-mono text-2xl font-bold tabular-nums text-[var(--text-primary)]">
              Var = {pick("V5")?.mars_var.toFixed(2)}
              <span className="ml-2 text-xs font-normal text-[var(--status-success)]">861 cyc (2.44× vs V6)</span>
            </div>
            <pre className="mt-4 overflow-x-auto rounded-lg bg-[var(--bg-primary)] p-3 font-mono text-xs text-[var(--text-secondary)]">
{`mul.d $f18, $f4, $f4    # 53-bit significand
# Zero loop divisions + 0 load-use stalls
# Exact 0.000% error from M=0 to M=1,000,000`}
            </pre>
          </div>
        </div>
      </div>
    </section>
  );
}
