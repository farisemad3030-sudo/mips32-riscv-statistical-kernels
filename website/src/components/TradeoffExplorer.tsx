import { useMemo, useState } from "react";
import { SlidersHorizontal } from "lucide-react";
import { researchData } from "../utils/dataHelpers";

const N_STEPS = [5, 10, 15, 20, 25, 30, 40, 50, 75, 100];
const CACHE_SIZES = [64, 128, 256, 512, 1024, 2048];
const GEOMS = [
  { key: "dm_512B", label: "512 B Direct-Mapped" },
  { key: "dm_1KB", label: "1 KB Direct-Mapped" },
  { key: "dm_2KB", label: "2 KB Direct-Mapped" },
  { key: "lru2_2KB", label: "2 KB 2-Way LRU" },
  { key: "dm_4KB", label: "4 KB Direct-Mapped" },
];

export function TradeoffExplorer() {
  const [nIdx, setNIdx] = useState(7); // default N=50
  const [cacheNIdx, setCacheNIdx] = useState(5); // default N=2048
  const [geom, setGeom] = useState("dm_2KB");
  const [missPenalty, setMissPenalty] = useState(20);

  const selectedN = N_STEPS[nIdx];
  const selectedCacheN = CACHE_SIZES[cacheNIdx];

  const scalingComparison = useMemo(() => {
    const rows = researchData.scaling.filter((r) => r.N === selectedN);
    const get = (id: string) => rows.find((r) => r.kernel_id === id);
    return {
      v0: get("V0"),
      v3: get("V3"),
      v4: get("V4"),
      v5: get("V5"),
      v6: get("V6"),
    };
  }, [selectedN]);

  const cacheComparison = useMemo(() => {
    const rows = researchData.cache.filter((r) => r.N === selectedCacheN);
    const v0 = rows.find((r) => r.kernel_id === "V0");
    const v5 = rows.find((r) => r.kernel_id === "V5");
    if (!v0 || !v5) return null;
    const c0 = v0.caches[geom];
    const c5 = v5.caches[geom];
    const stallSaved = (c0.misses - c5.misses) * missPenalty;
    const redPct = ((c0.misses - c5.misses) / c0.misses) * 100;
    const amat0 = 1 + (c0.miss_rate / 100) * missPenalty;
    const amat5 = 1 + (c5.miss_rate / 100) * missPenalty;
    return { v0, v5, c0, c5, stallSaved, redPct, amat0, amat5 };
  }, [selectedCacheN, geom, missPenalty]);

  const v3Ic = scalingComparison.v3?.kernel.total ?? 0;
  const v4Ic = scalingComparison.v4?.kernel.total ?? 0;
  const v4Regresses = v4Ic > v3Ic;

  return (
    <section
      id="tradeoffs"
      aria-labelledby="tradeoffs-heading"
      className="border-y border-[var(--border-subtle)] bg-[var(--bg-secondary)]/40 py-14"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div>
          <p className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--accent-primary)]">
            Interactive Parameter &amp; Budget Sliders
          </p>
          <h2 id="tradeoffs-heading" className="mt-1 font-display text-2xl font-bold text-[var(--text-primary)] sm:text-3xl">
            Primary Trade-Off &amp; L1 Cache Capacity Cliff Explorer
          </h2>
          <p className="mt-2 max-w-2xl text-sm text-[var(--text-secondary)]">
            Adjust array size <code className="font-mono">N</code> and L1D cache parameters to inspect exact simulated
            deltas—including where <code className="font-mono">4×</code> unrolling regresses at <code className="font-mono">N=5</code> and where two-pass <code className="font-mono">V0</code> thrashes.
          </p>
        </div>

        <div className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-2">
          {/* Left: Unrolling & Scoreboard Speedup Slider */}
          <div className="panel-surface rounded-xl p-6">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-2 font-display text-base font-bold text-[var(--text-primary)]">
                <SlidersHorizontal className="h-4 w-4 text-[var(--accent-primary)]" aria-hidden="true" />
                <span>Array Size Sweep (N = {selectedN})</span>
              </h3>
              <span className="font-mono text-xs font-bold text-[var(--accent-primary)]">
                N = {selectedN} elements
              </span>
            </div>

            <div className="mt-4">
              <label htmlFor="slider-n" className="sr-only">Select array size N</label>
              <input
                id="slider-n"
                type="range"
                min={0}
                max={N_STEPS.length - 1}
                value={nIdx}
                onChange={(e) => setNIdx(Number(e.target.value))}
                className="w-full accent-sky-400"
              />
              <div className="mt-1 flex justify-between font-mono text-[10px] text-[var(--text-secondary)]">
                {N_STEPS.map((n) => (
                  <span key={n}>{n}</span>
                ))}
              </div>
            </div>

            <div className="mt-5 grid grid-cols-2 gap-3 font-mono text-xs tabular-nums">
              <div className="elevated-surface rounded-lg p-3">
                <div className="text-[var(--text-secondary)]">V3 (1P 2× Float)</div>
                <div className="mt-1 text-base font-bold text-[var(--accent-secondary)]">
                  {scalingComparison.v3?.kernel.total} IC · {scalingComparison.v3?.pipeline.total_cycles} cyc
                </div>
                <div className="text-[11px] text-[var(--text-secondary)]">
                  Sim Speedup: {scalingComparison.v3?.sim_pipeline_speedup.toFixed(2)}× vs V0
                </div>
              </div>
              <div className="elevated-surface rounded-lg p-3">
                <div className="text-[var(--text-secondary)]">V5 (1P 2× Double)</div>
                <div className="mt-1 text-base font-bold text-[var(--status-success)]">
                  {scalingComparison.v5?.kernel.total} IC · {scalingComparison.v5?.pipeline.total_cycles} cyc
                </div>
                <div className="text-[11px] text-[var(--text-secondary)]">
                  vs Welford V6 ({scalingComparison.v6?.pipeline.total_cycles} cyc):{" "}
                  {(
                    (scalingComparison.v6?.pipeline.total_cycles ?? 1) /
                    (scalingComparison.v5?.pipeline.total_cycles ?? 1)
                  ).toFixed(2)}
                  × faster
                </div>
              </div>
            </div>

            <div
              className={`mt-4 rounded-lg border px-3.5 py-2.5 font-mono text-xs ${
                v4Regresses
                  ? "border-red-500/40 bg-red-500/10 text-[var(--status-error)]"
                  : "border-[var(--border-subtle)] bg-[var(--bg-primary)] text-[var(--text-secondary)]"
              }`}
            >
              V4 (4× Unroll, 91w static): {v4Ic} IC vs. V3 (63w static): {v3Ic} IC →{" "}
              {v4Regresses
                ? "Regression: V4 loses to V3 at small N due to 4-element prologue and remainder loop."
                : `Saves ${v3Ic - v4Ic} insts (${(((v3Ic - v4Ic) / v3Ic) * 100).toFixed(1)}%) at +44.4% code size.`}
            </div>
          </div>

          {/* Right: L1 Cache Capacity & Miss Penalty Explorer */}
          <div className="panel-surface rounded-xl p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-display text-base font-bold text-[var(--text-primary)]">
                L1 Data-Cache Cliff ({selectedCacheN} ints = {selectedCacheN * 4} B)
              </h3>
              <select
                aria-label="L1 Cache Geometry"
                value={geom}
                onChange={(e) => setGeom(e.target.value)}
                className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-primary)] px-2.5 py-1 font-mono text-xs text-[var(--text-primary)]"
              >
                {GEOMS.map((g) => (
                  <option key={g.key} value={g.key}>
                    {g.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="slider-cache-n" className="block font-mono text-[11px] text-[var(--text-secondary)]">
                  Working Set N: {selectedCacheN} ({selectedCacheN * 4} B)
                </label>
                <input
                  id="slider-cache-n"
                  type="range"
                  min={0}
                  max={CACHE_SIZES.length - 1}
                  value={cacheNIdx}
                  onChange={(e) => setCacheNIdx(Number(e.target.value))}
                  className="mt-1 w-full accent-teal-400"
                />
              </div>
              <div>
                <label htmlFor="slider-penalty" className="block font-mono text-[11px] text-[var(--text-secondary)]">
                  L2/DRAM Miss Penalty: {missPenalty} cycles
                </label>
                <input
                  id="slider-penalty"
                  type="range"
                  min={10}
                  max={40}
                  step={5}
                  value={missPenalty}
                  onChange={(e) => setMissPenalty(Number(e.target.value))}
                  className="mt-1 w-full accent-teal-400"
                />
              </div>
            </div>

            {cacheComparison && (
              <div className="mt-4 grid grid-cols-2 gap-3 font-mono text-xs tabular-nums">
                <div className="elevated-surface rounded-lg p-3">
                  <div className="text-[var(--text-secondary)]">V0 (Two-Pass)</div>
                  <div className="mt-1 text-base font-bold text-[var(--status-error)]">
                    {cacheComparison.c0.misses.toLocaleString()} misses
                  </div>
                  <div className="text-[11px] text-[var(--text-secondary)]">
                    Miss Rate: {cacheComparison.c0.miss_rate.toFixed(2)}%
                  </div>
                </div>
                <div className="elevated-surface rounded-lg p-3">
                  <div className="text-[var(--text-secondary)]">V5 (Single-Pass)</div>
                  <div className="mt-1 text-base font-bold text-[var(--status-success)]">
                    {cacheComparison.c5.misses.toLocaleString()} misses (−{cacheComparison.redPct.toFixed(1)}%)
                  </div>
                  <div className="text-[11px] text-[var(--text-secondary)]">
                    Saves {cacheComparison.stallSaved.toLocaleString()} stall cycles
                  </div>
                </div>
              </div>
            )}

            <p className="mt-3 font-mono text-[11px] text-[var(--text-secondary)]">
              Zero-miss-reduction regime occurs when working set fits inside L1; once 4N &gt; Cache Size, Pass 1 evicts lines before Pass 2, causing a 2× miss cliff in V0/V1.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
