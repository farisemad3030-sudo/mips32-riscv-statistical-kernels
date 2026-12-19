import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { Navbar } from "./components/Navbar";
import { HeroScene } from "./components/HeroScene";
import { MetricsStrip } from "./components/MetricsStrip";
import { MotivationSection } from "./components/MotivationSection";
import { ExperimentalPipeline } from "./components/ExperimentalPipeline";
import { ConfigExplorer } from "./components/ConfigExplorer";
import { TradeoffExplorer } from "./components/TradeoffExplorer";
import { VerificationSection } from "./components/VerificationSection";
import { TimingArchitectureSection } from "./components/TimingArchitectureSection";
import { AuthorsFooter } from "./components/AuthorsFooter";
import { researchData } from "./utils/dataHelpers";

const ResultsDashboard = lazy(() =>
  import("./components/ResultsDashboard").then((m) => ({ default: m.ResultsDashboard }))
);
const LazyFailureLab = lazy(() =>
  import("./components/FailureLab").then((m) => ({ default: m.FailureLab }))
);
const LazyDownloadsSection = lazy(() =>
  import("./components/DownloadsSection").then((m) => ({ default: m.DownloadsSection }))
);

function DeferredDashboard() {
  const hostRef = useRef<HTMLDivElement>(null);
  const [mountCharts, setMountCharts] = useState(
    () => typeof window !== "undefined" && window.location.hash === "#dashboard"
  );

  useEffect(() => {
    if (mountCharts) return;
    const onHash = () => {
      if (window.location.hash === "#dashboard") setMountCharts(true);
    };
    window.addEventListener("hashchange", onHash);
    const el = hostRef.current;
    if (!el || typeof IntersectionObserver === "undefined") {
      setMountCharts(true);
      return () => window.removeEventListener("hashchange", onHash);
    }
    const obs = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) {
          setMountCharts(true);
          obs.disconnect();
        }
      },
      { rootMargin: "0px" }
    );
    obs.observe(el);
    return () => {
      obs.disconnect();
      window.removeEventListener("hashchange", onHash);
    };
  }, [mountCharts]);

  return (
    <div ref={hostRef}>
      {mountCharts ? (
        <Suspense
          fallback={
            <section id="dashboard" className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
              <div className="panel-surface flex h-[360px] items-center justify-center rounded-2xl font-mono text-xs text-[var(--text-secondary)]">
                Loading interactive charts...
              </div>
            </section>
          }
        >
          <ResultsDashboard />
        </Suspense>
      ) : (
        <section id="dashboard" className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
          <div className="panel-surface flex h-[360px] flex-col items-center justify-center gap-3 rounded-2xl p-6 text-center">
            <div className="font-display text-lg font-bold text-[var(--text-primary)]">
              Interactive Results Dashboard Ready
            </div>
            <p className="max-w-md text-xs text-[var(--text-secondary)]">
              Charts load automatically as you scroll into view to keep initial page latency near zero.
            </p>
            <button
              type="button"
              onClick={() => setMountCharts(true)}
              className="rounded-lg bg-[var(--accent-primary)] px-4 py-2 text-xs font-semibold text-slate-950"
            >
              Load Charts Now
            </button>
          </div>
        </section>
      )}
    </div>
  );
}

export function App() {
  const [dark, setDark] = useState(true);

  useEffect(() => {
    const root = document.documentElement;
    if (dark) {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
  }, [dark]);

  return (
    <div className="min-h-screen overflow-x-clip bg-[var(--bg-primary)] text-[var(--text-primary)]">
      <Navbar dark={dark} onToggleTheme={() => setDark((d) => !d)} repoUrl={researchData.meta.repo_url} />
      <main id="main-content">
        <HeroScene />
        <MetricsStrip />
        <MotivationSection />
        <ExperimentalPipeline />
        <ConfigExplorer />
        <DeferredDashboard />
        <TradeoffExplorer />
        <VerificationSection />
        <Suspense fallback={<div id="failure-lab" className="mx-auto max-w-7xl px-4 py-14 font-mono text-xs text-[var(--text-secondary)]">Loading Case Lab...</div>}>
          <LazyFailureLab />
        </Suspense>
        <TimingArchitectureSection />
        <Suspense fallback={<div id="downloads" className="mx-auto max-w-7xl px-4 py-14 font-mono text-xs text-[var(--text-secondary)]">Loading Downloads...</div>}>
          <LazyDownloadsSection />
        </Suspense>
      </main>
      <AuthorsFooter />
    </div>
  );
}

export default App;
