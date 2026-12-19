import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { ArrowRight, BookOpen, Cpu, FlaskConical, Github, Pause, Play, RotateCcw } from "lucide-react";
import { researchData } from "../utils/dataHelpers";

const Pipeline3DCanvas = lazy(() => import("./Pipeline3DCanvas"));

const STAGES = [
  { id: "IF", label: "IF · Fetch", detail: "2x dual-fetch eliminates loop-closing jumps (100 → 25 at N=50)" },
  { id: "ID", label: "ID · Decode", detail: "Pointer stride (ptr += 8) removes sll + add indexing (ALU -65.4%)" },
  { id: "EX", label: "EX · COP1 FPU", detail: "Interleaving cuts FP RAW stalls 84.1% (V3) & 76.9% (V5); RV fmadd.d fuses X²" },
  { id: "MEM", label: "MEM · L1D Cache", detail: "Single-pass cuts lw 50% (100 → 50) & halves L1D misses when 4N > C_L1" },
  { id: "WB", label: "WB · Retire", detail: "64-bit binary64 V5 locks 0.000% variance error at 1.411 simulated CPI" },
];

export function HeroScene() {
  const [activeStage, setActiveStage] = useState(2);
  const [paused, setPaused] = useState(false);
  const [resetNonce, setResetNonce] = useState(0);
  const [webglActive, setWebglActive] = useState(false);
  const [webglSupported] = useState(
    () => typeof window !== "undefined" && typeof WebGLRenderingContext !== "undefined"
  );
  const [inView, setInView] = useState(true);
  const heroRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const el = heroRef.current;
    if (!el) return;
    const obs = new IntersectionObserver(
      (entries) => setInView(entries[0]?.isIntersecting ?? true),
      { threshold: 0.05 }
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  return (
    <section
      id="top"
      ref={heroRef}
      className="relative border-b border-[var(--border-subtle)] bg-[var(--bg-primary)]"
    >
      <div className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-10 px-4 py-12 sm:px-6 lg:grid-cols-12 lg:py-16 lg:px-8">
        <div className="lg:col-span-6 min-w-0">
          <div className="inline-flex items-center gap-2 rounded-full border border-[var(--border-subtle)] bg-[var(--bg-secondary)] px-3 py-1 font-mono text-xs font-semibold text-[var(--accent-primary)]">
            <Cpu className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{researchData.meta.course}</span>
          </div>

          <h1 className="mt-4 font-display text-3xl font-bold tracking-tight text-[var(--text-primary)] sm:text-4xl lg:text-[2.65rem] lg:leading-[1.12]">
            Software Optimization &amp; Dynamic Instruction Profiling for MIPS32 &amp; RISC-V
          </h1>

          <p className="mt-4 max-w-xl text-base leading-relaxed text-[var(--text-secondary)]">
            A controlled seven-kernel MIPS32 ablation (<code className="font-mono text-xs text-[var(--accent-primary)]">V0–V6</code>),
            trace-driven 5-stage + COP1 scoreboard simulator, 5-geometry L1 data-cache sweep, and
            RISC-V <code className="font-mono text-xs text-[var(--accent-secondary)]">RV32FD</code> port across{" "}
            <strong className="text-[var(--text-primary)]">280 configurations (497 verified runs)</strong>.
          </p>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <a
              href="#downloads"
              className="inline-flex items-center gap-2 rounded-lg bg-[var(--accent-primary)] px-4 py-2.5 text-sm font-semibold text-slate-950 transition-opacity hover:opacity-90"
            >
              <BookOpen className="h-4 w-4" aria-hidden="true" />
              <span>Read IEEE Paper</span>
            </a>
            <a
              href="#dashboard"
              className="inline-flex items-center gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-secondary)] px-4 py-2.5 text-sm font-semibold text-[var(--text-primary)] transition-colors hover:border-[var(--accent-primary)]"
            >
              <span>Explore Results</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </a>
            <a
              href="#experiment-video"
              className="inline-flex items-center gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-secondary)] px-4 py-2.5 text-sm font-semibold text-[var(--text-primary)] transition-colors hover:border-[var(--accent-secondary)]"
            >
              <Play className="h-4 w-4 text-[var(--accent-secondary)]" aria-hidden="true" />
              <span>Experiment Video</span>
            </a>
            <a
              href="#failure-lab"
              className="inline-flex items-center gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-secondary)] px-4 py-2.5 text-sm font-semibold text-[var(--text-primary)] transition-colors hover:border-[var(--accent-secondary)]"
            >
              <FlaskConical className="h-4 w-4 text-[var(--accent-secondary)]" aria-hidden="true" />
              <span>Failure Lab</span>
            </a>
            <a
              href={researchData.meta.repo_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 px-2 py-2 text-sm font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            >
              <Github className="h-4 w-4" aria-hidden="true" />
              <span>Source</span>
            </a>
          </div>

          <p className="mt-5 text-xs text-[var(--text-secondary)]">
            Authors: {researchData.meta.authors.map((a) => a.name).join(" · ")} · Instructor:{" "}
            {researchData.meta.instructor}
          </p>
        </div>

        <div className="lg:col-span-6 min-w-0">
          <div className="panel-surface overflow-hidden rounded-2xl">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-subtle)] px-4 py-2.5">
              <div className="font-mono text-xs font-semibold text-[var(--text-primary)]">
                Interactive 3D Datapath · 5-Stage + COP1 + L1D
              </div>
              <div className="flex items-center gap-1.5">
                {webglSupported && (
                  <button
                    type="button"
                    onClick={() => setWebglActive((w) => !w)}
                    className="inline-flex items-center gap-1 rounded-md border border-[var(--border-subtle)] bg-[var(--accent-primary)]/15 px-2.5 py-1 font-mono text-xs font-semibold text-[var(--accent-primary)] hover:bg-[var(--accent-primary)]/25"
                  >
                    <span>{webglActive ? "2D Schematic" : "Launch 3D WebGL"}</span>
                  </button>
                )}
                {webglActive && (
                  <>
                    <button
                      type="button"
                      onClick={() => setPaused((p) => !p)}
                      className="inline-flex items-center gap-1 rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-1 text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                    >
                      {paused ? <Play className="h-3 w-3" /> : <Pause className="h-3 w-3" />}
                      <span>{paused ? "Resume" : "Pause"}</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => setResetNonce((n) => n + 1)}
                      aria-label="Reset 3D camera"
                      className="inline-flex items-center gap-1 rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-1 text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                    >
                      <RotateCcw className="h-3 w-3" />
                      <span>Reset</span>
                    </button>
                  </>
                )}
              </div>
            </div>

            <div className="relative h-[290px] w-full bg-[#070B14] sm:h-[320px]">
              {webglSupported && webglActive ? (
                <Suspense
                  fallback={
                    <div className="flex h-full items-center justify-center font-mono text-xs text-slate-400">
                      Loading 3D Pipeline Architecture...
                    </div>
                  }
                >
                  <Pipeline3DCanvas
                    activeStage={activeStage}
                    onSelectStage={setActiveStage}
                    paused={paused || !inView}
                    resetNonce={resetNonce}
                  />
                </Suspense>
              ) : (
                <svg viewBox="0 0 600 280" className="h-full w-full p-4" role="img" aria-label="Interactive 5-stage pipeline and COP1 scoreboard schematic">
                  <defs>
                    <linearGradient id="hero-svg-rail" x1="0" y1="0" x2="1" y2="0">
                      <stop offset="0%" stopColor="#38BDF8" />
                      <stop offset="50%" stopColor="#2DD4BF" />
                      <stop offset="100%" stopColor="#22C55E" />
                    </linearGradient>
                  </defs>
                  <line x1="60" y1="128" x2="540" y2="128" stroke="url(#hero-svg-rail)" strokeWidth="3" strokeDasharray="6 6" />
                  <rect x="242" y="24" width="116" height="40" rx="6" fill="#0F172A" stroke="#2DD4BF" strokeWidth="1.4" />
                  <text x="300" y="42" textAnchor="middle" fill="#2DD4BF" fontFamily="monospace" fontSize="11" fontWeight="bold">COP1 FPU</text>
                  <text x="300" y="56" textAnchor="middle" fill="#94A3B8" fontFamily="monospace" fontSize="9">64b binary64</text>
                  <line x1="300" y1="64" x2="300" y2="85" stroke="#2DD4BF" strokeWidth="1.5" strokeDasharray="3 3" />

                  <rect x="358" y="24" width="116" height="40" rx="6" fill="#0F172A" stroke="#38BDF8" strokeWidth="1.4" />
                  <text x="416" y="42" textAnchor="middle" fill="#38BDF8" fontFamily="monospace" fontSize="11" fontWeight="bold">L1D Cache</text>
                  <text x="416" y="56" textAnchor="middle" fill="#94A3B8" fontFamily="monospace" fontSize="9">-50.0% misses</text>
                  <line x1="416" y1="64" x2="416" y2="85" stroke="#38BDF8" strokeWidth="1.5" strokeDasharray="3 3" />

                  {STAGES.map((st, idx) => {
                    const x = 22 + idx * 114;
                    const active = idx === activeStage;
                    return (
                      <g key={st.id} onClick={() => setActiveStage(idx)} className="cursor-pointer">
                        <rect
                          x={x}
                          y={88}
                          width={96}
                          height={96}
                          rx={10}
                          fill={active ? "#13223D" : "#0D1424"}
                          stroke={active ? "#38BDF8" : "#1E293B"}
                          strokeWidth={active ? 2.5 : 1.3}
                        />
                        <text x={x + 48} y={130} textAnchor="middle" fill="#F8FAFC" fontFamily="monospace" fontWeight="bold" fontSize="15">
                          {st.id}
                        </text>
                        <text x={x + 48} y={152} textAnchor="middle" fill={active ? "#38BDF8" : "#94A3B8"} fontFamily="monospace" fontSize="10">
                          Stage {idx + 1}
                        </text>
                      </g>
                    );
                  })}
                  <text x="300" y="222" textAnchor="middle" fill="#22C55E" fontFamily="monospace" fontSize="11" fontWeight="bold">
                    V3/V5 Interleaving: 100 → 0 Load-Use Stalls · CPI 1.588 → 1.344 / 1.411
                  </text>
                </svg>
              )}

              <div className="pointer-events-none absolute bottom-2 left-3 rounded-md bg-slate-950/80 px-2.5 py-1 font-mono text-[11px] text-slate-300 backdrop-blur-sm">
                {webglActive ? "Interactive 3D WebGL datapath · drag/hover for parallax" : "Interactive SVG schematic · click stages or Launch 3D WebGL"}
              </div>
            </div>

            <div className="border-t border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3">
              <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Pipeline stages">
                {STAGES.map((st, idx) => {
                  const selected = idx === activeStage;
                  return (
                    <button
                      key={st.id}
                      type="button"
                      role="tab"
                      aria-selected={selected}
                      onClick={() => setActiveStage(idx)}
                      className={`rounded-md px-2.5 py-1 font-mono text-xs font-semibold transition-colors ${
                        selected
                          ? "bg-[var(--accent-primary)] text-slate-950"
                          : "border border-[var(--border-subtle)] bg-[var(--bg-secondary)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                      }`}
                    >
                      {st.label}
                    </button>
                  );
                })}
              </div>
              <p className="mt-2 font-mono text-xs text-[var(--text-primary)]">
                {STAGES[activeStage]?.detail}
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
