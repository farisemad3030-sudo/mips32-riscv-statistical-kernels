import { useRef, useState } from "react";
import { Check, Copy, Download, ExternalLink, FileSpreadsheet, FileText, Film, Play } from "lucide-react";

const VIDEO_CHAPTERS = [
  { label: "0:00 Overview", time: 0 },
  { label: "0:12 Live QtSPIM (V0–V6)", time: 12 },
  { label: "0:34 Ablation & Scaling", time: 34 },
  { label: "0:48 MARS & Scoreboard", time: 48 },
  { label: "1:06 Live Cancellation", time: 66 },
  { label: "1:28 Stability & Pareto", time: 88 },
  { label: "1:42 L1D & RISC-V", time: 102 },
  { label: "2:02 Deliverables", time: 122 },
];

const BIBTEX = `@misc{emad2026mipsriscv,
  author = {Emad, Faris and Mohsen Ahmed, Omar and Khaled, Omar and Saber, Moaz},
  title  = {Software Optimization and Dynamic Instruction Profiling for MIPS32 Statistical Kernels: Balancing Loop Unrolling, Single-Pass Traversal, and IEEE-754 Numerical Stability},
  year   = {2026},
  note   = {ECE 342 Computer Organization Research Project},
  url    = {https://github.com/farisemad3030-sudo/mips32-riscv-statistical-kernels}
}`;

const DOWNLOAD_ITEMS = [
  {
    name: "IEEE Double-Column Paper (6 Pages)",
    file: "downloads/IEEE_Paper.pdf",
    meta: "PDF · 16 verified BibTeX refs",
    kind: "pdf",
  },
  {
    name: "Master Profiling Workbook (8 Sheets)",
    file: "downloads/MIPS_Profiling_Results.xlsx",
    meta: "XLSX · 1,189 live formulas, 0 errors",
    kind: "xlsx",
  },
  {
    name: "Team Responsibilities Statement",
    file: "downloads/Team_Responsibilities.docx",
    meta: "DOCX · Team contribution statement",
    kind: "doc",
  },
  {
    name: "BibTeX Citation Database",
    file: "downloads/references.bib",
    meta: "BIB · 16 verified references",
    kind: "code",
  },
  {
    name: "Scaling & Scoreboard Dataset (70 runs)",
    file: "downloads/benchmark_data.json",
    meta: "JSON · Full MARS + SPIM telemetry",
    kind: "json",
  },
  {
    name: "Experiment Recording Video (1080p MP4)",
    file: "downloads/ECE342_Experiment_Recording.mp4",
    meta: "MP4 · 2m 24s live QtSPIM 9.1.24, MARS 4.5 & RARS 1.6 recording",
    kind: "video",
  },
  {
    name: "L1D Cache & RISC-V Telemetry",
    file: "downloads/riscv_data.json",
    meta: "JSON · RARS 1.6 RV32FD + FMA + Cache",
    kind: "json",
  },
];

export function DownloadsSection() {
  const [copied, setCopied] = useState(false);
  const [previewPdf, setPreviewPdf] = useState(false);
  const videoRef = useRef<HTMLVideoElement | null>(null);

  const jumpToChapter = (seconds: number) => {
    const vid = videoRef.current;
    if (!vid) return;
    vid.currentTime = seconds;
    vid.play().catch(() => {});
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(BIBTEX);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  return (
    <section
      id="downloads"
      aria-labelledby="downloads-heading"
      className="border-t border-[var(--border-subtle)] bg-[var(--bg-secondary)]/40 py-14"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div>
          <p className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--accent-primary)]">
            Experiment Video, Paper &amp; Reproducibility Artifacts
          </p>
          <h2 id="downloads-heading" className="mt-1 font-display text-2xl font-bold text-[var(--text-primary)] sm:text-3xl">
            Experiment Video, Downloads &amp; Citation
          </h2>
        </div>

        {/* Full-Width 1080p Experiment Recording Video Player */}
        <div id="experiment-video" className="panel-surface mt-8 overflow-hidden rounded-2xl">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-subtle)] px-4 py-3 sm:px-5">
            <span className="flex items-center gap-2 font-mono text-xs font-semibold text-[var(--text-primary)]">
              <Film className="h-4 w-4 text-[var(--accent-secondary)]" aria-hidden="true" />
              <span>ECE342_Experiment_Recording.mp4 (1920×1080 · 2:24 · Live QtSPIM 9.1.24, MARS 4.5 &amp; RARS 1.6)</span>
            </span>
            <a
              href="downloads/ECE342_Experiment_Recording.mp4"
              download
              className="inline-flex items-center gap-1.5 font-mono text-xs font-semibold text-[var(--accent-primary)] hover:underline"
            >
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Download MP4 (16 MB)</span>
            </a>
          </div>
          <div className="bg-[#070B14]">
            <video
              ref={videoRef}
              controls
              playsInline
              preload="metadata"
              poster="downloads/experiment-video-poster.jpg"
              className="aspect-video w-full max-h-[600px] bg-[#070B14]"
              aria-label="ECE 342 experiment recording video showing live QtSPIM, MARS 4.5, and RARS 1.6 runs"
            >
              <source src="downloads/ECE342_Experiment_Recording.mp4" type="video/mp4" />
              Your browser does not support embedded MP4 playback.{" "}
              <a href="downloads/ECE342_Experiment_Recording.mp4" download>
                Download ECE342_Experiment_Recording.mp4
              </a>
              .
            </video>
          </div>
          <div className="flex flex-wrap items-center gap-2 border-t border-[var(--border-subtle)] px-4 py-3 sm:px-5">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
              Chapters:
            </span>
            {VIDEO_CHAPTERS.map((ch) => (
              <button
                key={ch.time}
                type="button"
                onClick={() => jumpToChapter(ch.time)}
                className="inline-flex items-center gap-1 rounded-md border border-[var(--border-subtle)] bg-[var(--bg-primary)] px-2.5 py-1 font-mono text-[11px] font-medium text-[var(--text-secondary)] transition-colors hover:border-[var(--accent-primary)] hover:text-[var(--accent-primary)]"
              >
                <Play className="h-2.5 w-2.5" aria-hidden="true" />
                <span>{ch.label}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="panel-surface min-w-0 overflow-hidden rounded-xl lg:col-span-7">
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] px-4 py-3">
              <span className="flex items-center gap-2 font-mono text-xs font-semibold text-[var(--text-primary)]">
                <FileText className="h-4 w-4 text-[var(--accent-primary)]" aria-hidden="true" />
                <span>IEEE_Paper.pdf (6 Pages)</span>
              </span>
              <a
                href="downloads/IEEE_Paper.pdf"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 font-mono text-xs font-semibold text-[var(--accent-primary)] hover:underline"
              >
                <span>Open PDF</span>
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
            {previewPdf ? (
              <object
                data="downloads/IEEE_Paper.pdf"
                type="application/pdf"
                className="h-[410px] w-full bg-[#070B14]"
                aria-label="Embedded preview of the 6-page IEEE conference paper"
              >
                <div className="flex h-full flex-col items-center justify-center p-6 text-center">
                  <FileText className="h-10 w-10 text-[var(--accent-primary)]" aria-hidden="true" />
                  <p className="mt-3 text-sm text-[var(--text-secondary)]">
                    Inline PDF preview is unavailable in this browser view.
                  </p>
                  <a
                    href="downloads/IEEE_Paper.pdf"
                    download
                    className="mt-4 inline-flex items-center gap-2 rounded-lg bg-[var(--accent-primary)] px-4 py-2 text-xs font-semibold text-slate-950"
                  >
                    <Download className="h-4 w-4" />
                    <span>Download IEEE_Paper.pdf</span>
                  </a>
                </div>
              </object>
            ) : (
              <div className="flex h-[360px] flex-col items-center justify-center bg-[#070B14] p-6 text-center">
                <FileText className="h-10 w-10 text-sky-400" aria-hidden="true" />
                <h3 className="mt-3 font-display text-base font-bold text-slate-100">
                  6-Page IEEE Double-Column Paper Ready
                </h3>
                <p className="mt-1.5 max-w-md text-xs leading-relaxed text-slate-300">
                  Covers all 7 MIPS32 kernels (V0–V6), 5-stage + COP1 scoreboard cycles, 5-geometry L1D cache cliffs,
                  catastrophic cancellation sweep, RISC-V RV32FD port, and 16 verified references.
                </p>
                <div className="mt-5 flex flex-wrap justify-center gap-3">
                  <button
                    type="button"
                    onClick={() => setPreviewPdf(true)}
                    className="inline-flex items-center gap-2 rounded-lg bg-sky-400 px-4 py-2 text-xs font-semibold text-slate-950 hover:opacity-90"
                  >
                    <span>Load Interactive PDF Preview</span>
                  </button>
                  <a
                    href="downloads/IEEE_Paper.pdf"
                    download
                    className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 px-4 py-2 text-xs font-semibold text-slate-100 hover:border-sky-400"
                  >
                    <Download className="h-3.5 w-3.5" />
                    <span>Download PDF (347 KB)</span>
                  </a>
                </div>
              </div>
            )}
          </div>

          <div className="min-w-0 space-y-4 lg:col-span-5">
            <div className="grid grid-cols-1 gap-3">
              {DOWNLOAD_ITEMS.map((item) => (
                <a
                  key={item.file}
                  href={item.file}
                  download
                  className="panel-surface flex items-center justify-between rounded-xl px-4 py-3 transition-colors hover:border-[var(--accent-primary)]"
                >
                  <div className="flex items-center gap-3">
                    {item.kind === "xlsx" ? (
                      <FileSpreadsheet className="h-4 w-4 shrink-0 text-[var(--status-success)]" aria-hidden="true" />
                    ) : item.kind === "video" ? (
                      <Film className="h-4 w-4 shrink-0 text-[var(--accent-secondary)]" aria-hidden="true" />
                    ) : (
                      <FileText className="h-4 w-4 shrink-0 text-[var(--accent-primary)]" aria-hidden="true" />
                    )}
                    <div>
                      <div className="text-xs font-semibold text-[var(--text-primary)]">{item.name}</div>
                      <div className="font-mono text-[11px] text-[var(--text-secondary)]">{item.meta}</div>
                    </div>
                  </div>
                  <Download className="h-4 w-4 shrink-0 text-[var(--text-secondary)]" aria-hidden="true" />
                </a>
              ))}
            </div>

            <div className="panel-surface rounded-xl p-4">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-semibold text-[var(--text-primary)]">BibTeX Citation</span>
                <button
                  type="button"
                  onClick={handleCopy}
                  className="inline-flex items-center gap-1 rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-1 font-mono text-[11px] font-semibold text-[var(--accent-primary)]"
                >
                  {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                  <span>{copied ? "Copied" : "Copy BibTeX"}</span>
                </button>
              </div>
              <pre className="mt-2 overflow-x-auto rounded-lg bg-[var(--bg-primary)] p-2.5 font-mono text-[10.5px] leading-relaxed text-[var(--text-secondary)]">
                {BIBTEX}
              </pre>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
