import { useEffect, useRef, useState } from "react";

interface MetricItem {
  value: number;
  decimals?: number;
  suffix: string;
  label: string;
  denom: string;
  tone: "sky" | "teal" | "green" | "amber";
}

const METRICS: MetricItem[] = [
  {
    value: 280,
    suffix: "",
    label: "Test Configurations",
    denom: "497 verified runs (MARS / SPIM / RARS)",
    tone: "sky",
  },
  {
    value: 2.38,
    decimals: 2,
    suffix: "×",
    label: "MIPS Sim Pipeline Speedup",
    denom: "V3: 820 vs. V0 1,950 cycles (N=50)",
    tone: "teal",
  },
  {
    value: 100,
    suffix: "%",
    label: "Load-Use Stalls Cut",
    denom: "100 → 0 stalls in V3 & V5 (N=50)",
    tone: "green",
  },
  {
    value: 0.0,
    decimals: 3,
    suffix: "%",
    label: "V5 Double Variance Err",
    denom: "Exact across all 14 offsets (M ≤ 10⁶)",
    tone: "green",
  },
  {
    value: 50.0,
    decimals: 1,
    suffix: "%",
    label: "L1D Cache Miss Cut",
    denom: "513 vs. 1,026 misses at N=2,048 (2KB)",
    tone: "teal",
  },
  {
    value: 3.12,
    decimals: 2,
    suffix: "×",
    label: "RISC-V RV-V5-FMA Speedup",
    denom: "777 vs. MIPS V0 2,423 insts (N=100)",
    tone: "sky",
  },
];

function AnimatedNumber({
  target,
  decimals = 0,
  suffix,
  active,
  reduced,
}: {
  target: number;
  decimals?: number;
  suffix: string;
  active: boolean;
  reduced: boolean | null;
}) {
  const [val, setVal] = useState(reduced ? target : 0);

  useEffect(() => {
    if (reduced) {
      setVal(target);
      return;
    }
    if (!active) return;
    let raf = 0;
    const duration = 850;
    const start = performance.now();
    const step = (now: number) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      setVal(target * eased);
      if (t < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [active, reduced, target]);

  return (
    <span className="tabular-nums">
      {val.toFixed(decimals)}
      {suffix}
    </span>
  );
}

export function MetricsStrip() {
  const ref = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(false);
  const [reduced] = useState(
    () => typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const obs = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) {
          setVisible(true);
          obs.disconnect();
        }
      },
      { threshold: 0.2 }
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  const toneClasses: Record<MetricItem["tone"], string> = {
    sky: "text-[var(--accent-primary)]",
    teal: "text-[var(--accent-secondary)]",
    green: "text-[var(--status-success)]",
    amber: "text-amber-400",
  };

  return (
    <section
      id="overview"
      ref={ref}
      aria-label="Verified Experimental Summary Metrics"
      className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8"
    >
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {METRICS.map((m) => (
          <div
            key={m.label}
            className="panel-surface rounded-xl p-4 transition-colors hover:border-[var(--accent-primary)]/50"
          >
            <div className={`font-mono text-2xl font-bold tracking-tight ${toneClasses[m.tone]}`}>
              <AnimatedNumber
                target={m.value}
                decimals={m.decimals}
                suffix={m.suffix}
                active={visible}
                reduced={reduced}
              />
            </div>
            <div className="mt-1 text-sm font-semibold text-[var(--text-primary)]">{m.label}</div>
            <div className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
              {m.denom}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
