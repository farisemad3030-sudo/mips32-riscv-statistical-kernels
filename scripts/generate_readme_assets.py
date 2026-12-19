#!/usr/bin/env python3
"""
Generates custom animated GitHub README SVG visuals (Dark + Light mode pairs)
and an optimized animated GIF fallback from verified project datasets.
Uses unique per-file SVG gradient/marker IDs to prevent DOM ID collisions.
"""

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "docs" / "assets"
RESULTS = ROOT / "results"
ASSETS.mkdir(parents=True, exist_ok=True)


def theme_tokens(dark: bool) -> dict:
    if dark:
        return {
            "bg": "#070B14",
            "bg2": "#0D1424",
            "card": "#0F172A",
            "border": "#1E293B",
            "grid": "#131D33",
            "text": "#F8FAFC",
            "muted": "#94A3B8",
            "accent": "#38BDF8",
            "teal": "#2DD4BF",
            "success": "#22C55E",
            "error": "#F87171",
            "amber": "#FBBF24",
        }
    return {
        "bg": "#F8FAFC",
        "bg2": "#FFFFFF",
        "card": "#FFFFFF",
        "border": "#CBD5E1",
        "grid": "#E2E8F0",
        "text": "#0F172A",
        "muted": "#475569",
        "accent": "#0284C7",
        "teal": "#0D9488",
        "success": "#16A34A",
        "error": "#DC2626",
        "amber": "#D97706",
    }


def make_hero_svg(dark: bool) -> str:
    t = theme_tokens(dark)
    pid = "dark" if dark else "light"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 400" width="100%" role="img" aria-label="MIPS32 and RISC-V Statistical Kernel Optimization Hero Banner">
  <defs>
    <linearGradient id="hero-bg-{pid}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg']}"/>
      <stop offset="100%" stop-color="{t['bg2']}"/>
    </linearGradient>
    <linearGradient id="hero-accent-{pid}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['accent']}"/>
      <stop offset="100%" stop-color="{t['teal']}"/>
    </linearGradient>
    <pattern id="hero-grid-{pid}" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="{t['grid']}" stroke-width="1"/>
    </pattern>
  </defs>
  <style>
    .title {{ font: 700 32px 'Space Grotesk', 'Inter', system-ui, sans-serif; fill: {t['text']}; letter-spacing: -0.02em; }}
    .sub {{ font: 500 15px 'Inter', system-ui, sans-serif; fill: {t['muted']}; }}
    .eyebrow {{ font: 700 12px 'JetBrains Mono', monospace; fill: {t['accent']}; letter-spacing: 0.08em; }}
    .mono {{ font: 600 12px 'JetBrains Mono', monospace; fill: {t['text']}; }}
    .muted-mono {{ font: 500 11px 'JetBrains Mono', monospace; fill: {t['muted']}; }}
    .kpi {{ font: 700 22px 'JetBrains Mono', monospace; fill: {t['text']}; }}
    .pulse {{ animation: pulse-{pid} 2.6s ease-in-out infinite; }}
    .trace-a {{ stroke-dasharray: 8 10; animation: flow-{pid} 3.2s linear infinite; }}
    .trace-b {{ stroke-dasharray: 6 12; animation: flow-{pid} 4.0s linear infinite; }}
    @keyframes pulse-{pid} {{ 0%, 100% {{ opacity: 0.95; }} 50% {{ opacity: 0.45; }} }}
    @keyframes flow-{pid} {{ from {{ stroke-dashoffset: 36; }} to {{ stroke-dashoffset: 0; }} }}
    @media (prefers-reduced-motion: reduce) {{
      .pulse, .trace-a, .trace-b {{ animation: none !important; }}
    }}
  </style>

  <rect width="1200" height="400" rx="14" fill="url(#hero-bg-{pid})"/>
  <rect width="1200" height="400" rx="14" fill="url(#hero-grid-{pid})" opacity="0.65"/>
  <rect x="1" y="1" width="1198" height="398" rx="14" fill="none" stroke="{t['border']}" stroke-width="1.5"/>

  <!-- Top Eyebrow -->
  <circle cx="48" cy="48" r="5" fill="{t['teal']}" class="pulse"/>
  <text x="64" y="52" class="eyebrow">ECE 342 · COMPUTER ORGANIZATION RESEARCH · MIPS32 &amp; RISC-V RV32FD</text>

  <!-- Title & Subtitle -->
  <text x="42" y="102" class="title">Statistical Kernel Optimization &amp;</text>
  <text x="42" y="140" class="title">Dynamic Instruction Profiling</text>
  <text x="42" y="176" class="sub">Seven-kernel MIPS32 ablation (V0–V6), trace-driven 5-stage + COP1 scoreboard,</text>
  <text x="42" y="198" class="sub">5-geometry L1D cache simulation, and RISC-V RV32FD cross-ISA FMA acceleration.</text>

  <!-- Verified KPI Strip -->
  <g transform="translate(42, 234)">
    <rect width="142" height="72" rx="8" fill="{t['card']}" stroke="{t['border']}"/>
    <text x="14" y="30" class="kpi" fill="{t['accent']}">280 / 497</text>
    <text x="14" y="52" class="muted-mono">Configs / Runs</text>

    <rect x="154" width="142" height="72" rx="8" fill="{t['card']}" stroke="{t['border']}"/>
    <text x="168" y="30" class="kpi" fill="{t['teal']}">2.38x</text>
    <text x="168" y="52" class="muted-mono">MIPS Sim Pipe</text>

    <rect x="308" width="142" height="72" rx="8" fill="{t['card']}" stroke="{t['border']}"/>
    <text x="322" y="30" class="kpi" fill="{t['success']}">0.000%</text>
    <text x="322" y="52" class="muted-mono">V5 Double Err</text>

    <rect x="462" width="150" height="72" rx="8" fill="{t['card']}" stroke="{t['border']}"/>
    <text x="476" y="30" class="kpi" fill="{t['accent']}">3.12x</text>
    <text x="476" y="52" class="muted-mono">RISC-V fmadd.d</text>
  </g>

  <text x="42" y="346" class="muted-mono">Authors: Faris Emad · Omar Mohsen Ahmed · Omar Khaled · Moaz Saber</text>
  <text x="42" y="366" class="muted-mono">Verified on MARS 4.5 · SPIM 8.0 (QtSPIM) · RARS 1.6 (RV32FD)</text>

  <!-- Right Panel: Animated Pipeline & ISA Architecture Telemetry -->
  <g transform="translate(680, 38)">
    <rect width="480" height="324" rx="12" fill="{t['card']}" stroke="{t['border']}" stroke-width="1.2"/>
    <text x="20" y="28" class="eyebrow">LIVE SCOREBOARD &amp; CROSS-ISA TRACE (N=50)</text>
    <line x1="20" y1="40" x2="460" y2="40" stroke="{t['border']}"/>

    <!-- 5 Pipeline Stages -->
    <g transform="translate(20, 56)">
      <rect width="74" height="44" rx="6" fill="{t['bg2']}" stroke="{t['accent']}"/>
      <text x="37" y="20" text-anchor="middle" class="mono">IF</text>
      <text x="37" y="35" text-anchor="middle" class="muted-mono">fetch</text>

      <line x1="74" y1="22" x2="92" y2="22" stroke="{t['accent']}" stroke-width="2" class="trace-a"/>
      <rect x="92" width="74" height="44" rx="6" fill="{t['bg2']}" stroke="{t['accent']}"/>
      <text x="129" y="20" text-anchor="middle" class="mono">ID</text>
      <text x="129" y="35" text-anchor="middle" class="muted-mono">decode</text>

      <line x1="166" y1="22" x2="184" y2="22" stroke="{t['teal']}" stroke-width="2" class="trace-a"/>
      <rect x="184" width="74" height="44" rx="6" fill="{t['bg2']}" stroke="{t['teal']}"/>
      <text x="221" y="20" text-anchor="middle" class="mono">EX</text>
      <text x="221" y="35" text-anchor="middle" class="muted-mono">COP1</text>

      <line x1="258" y1="22" x2="276" y2="22" stroke="{t['teal']}" stroke-width="2" class="trace-a"/>
      <rect x="276" width="74" height="44" rx="6" fill="{t['bg2']}" stroke="{t['teal']}"/>
      <text x="313" y="20" text-anchor="middle" class="mono">MEM</text>
      <text x="313" y="35" text-anchor="middle" class="muted-mono">L1D 50%</text>

      <line x1="350" y1="22" x2="368" y2="22" stroke="{t['success']}" stroke-width="2" class="trace-b"/>
      <rect x="368" width="72" height="44" rx="6" fill="{t['bg2']}" stroke="{t['success']}"/>
      <text x="404" y="20" text-anchor="middle" class="mono">WB</text>
      <text x="404" y="35" text-anchor="middle" class="muted-mono">retire</text>
    </g>

    <!-- Trace comparison bars -->
    <g transform="translate(20, 122)">
      <text x="0" y="14" class="muted-mono">V0 Baseline (2P)       1,228 inst | 1,950 cyc | 100 lw</text>
      <rect x="0" y="22" width="440" height="8" rx="4" fill="{t['grid']}"/>
      <rect x="0" y="22" width="400" height="8" rx="4" fill="{t['muted']}"/>

      <text x="0" y="54" class="muted-mono">V6 Welford (Float)       929 inst | 2,099 cyc | 964 RAW</text>
      <rect x="0" y="62" width="440" height="8" rx="4" fill="{t['grid']}"/>
      <rect x="0" y="62" width="430" height="8" rx="4" fill="{t['error']}"/>

      <text x="0" y="94" class="mono">V5 1P 2x Double          610 inst |   861 cyc | 0.000% err</text>
      <rect x="0" y="102" width="440" height="8" rx="4" fill="{t['grid']}"/>
      <rect x="0" y="102" width="177" height="8" rx="4" fill="url(#hero-accent-{pid})"/>

      <text x="0" y="134" class="mono">RV-V5-FMA (fmadd.d)      407 inst | 3.02x Spd | -50% L1D</text>
      <rect x="0" y="142" width="440" height="8" rx="4" fill="{t['grid']}"/>
      <rect x="0" y="142" width="132" height="8" rx="4" fill="{t['success']}"/>
    </g>

    <circle cx="28" cy="300" r="4" fill="{t['success']}" class="pulse"/>
    <text x="40" y="304" class="muted-mono">Load-Use Stalls Eliminated: 100 → 0 (100% reduction in V3 &amp; V5)</text>
  </g>
</svg>
"""


def make_pipeline_svg(dark: bool) -> str:
    t = theme_tokens(dark)
    pid = "dark" if dark else "light"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 322" width="100%" role="img" aria-label="End-to-End Experimental Workflow and Verification Pipeline">
  <defs>
    <marker id="arr-{pid}" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
      <path d="M0,0 L0,6 L7,3 z" fill="{t['accent']}"/>
    </marker>
    <marker id="arr-err-{pid}" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
      <path d="M0,0 L0,6 L7,3 z" fill="{t['error']}"/>
    </marker>
  </defs>
  <style>
    .h {{ font: 700 13px 'Space Grotesk', sans-serif; fill: {t['text']}; }}
    .b {{ font: 500 11px 'JetBrains Mono', monospace; fill: {t['muted']}; }}
    .tag {{ font: 700 10px 'JetBrains Mono', monospace; }}
    .flow {{ stroke-dasharray: 5 5; animation: wf-{pid} 2.2s linear infinite; }}
    @keyframes wf-{pid} {{ from {{ stroke-dashoffset: 20; }} to {{ stroke-dashoffset: 0; }} }}
    @media (prefers-reduced-motion: reduce) {{ .flow {{ animation: none !important; }} }}
  </style>
  <rect width="1120" height="322" rx="12" fill="{t['bg']}" stroke="{t['border']}"/>
  <text x="24" y="30" class="tag" fill="{t['accent']}">EXPERIMENTAL PIPELINE — METHODOLOGY, REGRESSIONS &amp; EDGE CASES</text>

  <!-- Stage 1 -->
  <rect x="24" y="54" width="185" height="96" rx="8" fill="{t['card']}" stroke="{t['accent']}"/>
  <text x="38" y="78" class="h">1. Kernels &amp; Inputs</text>
  <text x="38" y="98" class="b">7 MIPS32 (V0–V6)</text>
  <text x="38" y="114" class="b">5 RISC-V (RV32FD)</text>
  <text x="38" y="130" class="b">N=5..2048, M=0..1e6</text>

  <line x1="209" y1="102" x2="245" y2="102" stroke="{t['accent']}" stroke-width="2" marker-end="url(#arr-{pid})" class="flow"/>

  <!-- Stage 2 -->
  <rect x="252" y="54" width="195" height="96" rx="8" fill="{t['card']}" stroke="{t['accent']}"/>
  <text x="266" y="78" class="h">2. Dual Execution</text>
  <text x="266" y="98" class="b">MARS 4.5 + SPIM 8.0</text>
  <text x="266" y="114" class="b">RARS 1.6 (RV32FD)</text>
  <text x="266" y="130" class="b">497 simulator runs</text>

  <line x1="447" y1="102" x2="483" y2="102" stroke="{t['teal']}" stroke-width="2" marker-end="url(#arr-{pid})" class="flow"/>

  <!-- Stage 3 -->
  <rect x="490" y="54" width="195" height="96" rx="8" fill="{t['card']}" stroke="{t['teal']}"/>
  <text x="504" y="78" class="h">3. Trace Observers</text>
  <text x="504" y="98" class="b">kernel_start..end</text>
  <text x="504" y="114" class="b">PipelineSim (5-stg)</text>
  <text x="504" y="130" class="b">5-geo L1D Cache</text>

  <line x1="685" y1="102" x2="721" y2="102" stroke="{t['teal']}" stroke-width="2" marker-end="url(#arr-{pid})" class="flow"/>

  <!-- Stage 4 -->
  <rect x="728" y="54" width="175" height="96" rx="8" fill="{t['card']}" stroke="{t['success']}"/>
  <text x="742" y="78" class="h">4. Verification</text>
  <text x="742" y="98" class="b">Python 64b truth</text>
  <text x="742" y="114" class="b">Cycle accounting</text>
  <text x="742" y="130" class="b">1,189 live formulas</text>

  <line x1="903" y1="102" x2="939" y2="102" stroke="{t['success']}" stroke-width="2" marker-end="url(#arr-{pid})" class="flow"/>

  <!-- Stage 5 -->
  <rect x="946" y="54" width="150" height="96" rx="8" fill="{t['card']}" stroke="{t['success']}"/>
  <text x="960" y="78" class="h">5. Frontier</text>
  <text x="960" y="98" class="b">V5: 2.26x / 0.00%</text>
  <text x="960" y="114" class="b">L1D: -50.0% miss</text>
  <text x="960" y="130" class="b">RV+FMA: 3.12x</text>

  <!-- Detected Edge Cases & Regressions (single clean column to prevent overlap) -->
  <line x1="815" y1="150" x2="815" y2="182" stroke="{t['error']}" stroke-width="1.6" class="flow"/>
  <rect x="24" y="182" width="1072" height="118" rx="8" fill="{t['bg2']}" stroke="{t['error']}" stroke-dasharray="4 3"/>
  <text x="42" y="206" class="tag" fill="{t['error']}">DETECTED HARDWARE &amp; NUMERICAL FAILURES:</text>
  <text x="42" y="228" class="b">• Small-N Unroll Regression: V4 4x (88 insts) trails V3/V5 (86 insts) at N=5 due to 4-element prologue/remainder.</text>
  <text x="42" y="248" class="b">• Catastrophic Cancellation: V2–V4 single-pass float hit 564.94% error at M=10⁵ &amp; 100% collapse (0.0) at M≥2.5e5.</text>
  <text x="42" y="268" class="b">• Pipeline Bottleneck: V6 Welford executes 51 div.s (50 in loop) → 964 FP RAW stalls (2,099 cyc, 0.93x vs V0).</text>
  <text x="42" y="288" class="b">• MARS Built-in Bug: GUI InstructionStatistics misclassifies COP1 FP ops &amp; 5-bit funct (fixed in MarsProfiler.java).</text>
</svg>
"""


def make_cancellation_svg(dark: bool) -> str:
    t = theme_tokens(dark)
    pid = "dark" if dark else "light"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 260" width="100%" role="img" aria-label="Recorded Catastrophic Cancellation Demonstration at M=100,000">
  <style>
    .h {{ font: 700 13px 'Space Grotesk', sans-serif; fill: {t['text']}; }}
    .m {{ font: 500 11.5px 'JetBrains Mono', monospace; fill: {t['muted']}; }}
    .v {{ font: 700 15px 'JetBrains Mono', monospace; }}
    .blink {{ animation: bl-{pid} 2.0s ease-in-out infinite; }}
    @keyframes bl-{pid} {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.55; }} }}
    @media (prefers-reduced-motion: reduce) {{ .blink {{ animation: none !important; }} }}
  </style>
  <rect width="1120" height="260" rx="12" fill="{t['bg']}" stroke="{t['border']}"/>
  <text x="24" y="30" class="m" fill="{t['accent']}">RECORDED STRESS TEST (MARS 4.5 + SPIM 8.0) · N=20, Offset M=100,000 · True Variance = 154.00</text>

  <!-- Card 1: V3 Single-Pass Float -->
  <rect x="24" y="50" width="340" height="186" rx="8" fill="{t['card']}" stroke="{t['error']}" stroke-width="1.4"/>
  <text x="42" y="76" class="h">V3: Single-Pass 2x (binary32)</text>
  <text x="42" y="98" class="m">E[X²] ≈ 10¹⁰ → float ULP = 1024</text>
  <text x="42" y="118" class="m">E[X²] - Mean² rounds to:</text>
  <text x="42" y="148" class="v blink" fill="{t['error']}">Var = 1,024.00  (+564.94% Err)</text>
  <text x="42" y="176" class="m">At M ≥ 250,000: Var = 0.00 (collapse)</text>
  <text x="42" y="216" class="m">MIPS N=50: 610 insts | 820 sim cyc</text>

  <!-- Card 2: V6 Welford Float -->
  <rect x="390" y="50" width="340" height="186" rx="8" fill="{t['card']}" stroke="{t['amber']}" stroke-width="1.4"/>
  <text x="408" y="76" class="h">V6: Welford Online (binary32)</text>
  <text x="408" y="98" class="m">Mean-centered delta/k avoids X²</text>
  <text x="408" y="118" class="m">Recorded output (stable):</text>
  <text x="408" y="148" class="v" fill="{t['amber']}">Var = 154.14   (0.09% Err)</text>
  <text x="408" y="176" class="m" fill="{t['error']}">Cost: 51 div.s (50 loop) → 964 FP RAW</text>
  <text x="408" y="216" class="m">MIPS N=50: 929 insts | 2,099 cyc (0.93x)</text>

  <!-- Card 3: V5 Double & RV-V5-FMA -->
  <rect x="756" y="50" width="340" height="186" rx="8" fill="{t['card']}" stroke="{t['success']}" stroke-width="1.4"/>
  <text x="774" y="76" class="h">V5 / RV-V5-FMA (binary64 Double)</text>
  <text x="774" y="98" class="m">53-bit significand keeps exact tail</text>
  <text x="774" y="118" class="m">Recorded across M=0 .. 1,000,000:</text>
  <text x="774" y="148" class="v" fill="{t['success']}">Var = 154.00   (0.000% Err)</text>
  <text x="774" y="176" class="m" fill="{t['teal']}">2.44x faster than Welford V6 (N=50)</text>
  <text x="774" y="216" class="m">MIPS: 861 cyc | RV-FMA: 407 insts</text>
</svg>
"""


def make_cancellation_gif() -> None:
    """Create compact 4-frame animated GIF comparing recorded M=100k results."""
    stab = json.loads((RESULTS / "stability_data.json").read_text())
    s100k = {r["kernel_id"]: r for r in stab if r["offset"] == 100000}

    w, h = 900, 320
    frames = []
    offsets_preview = [0, 10000, 100000, 1000000]
    by_off = {(r["offset"], r["kernel_id"]): r for r in stab}
    font = ImageFont.load_default()

    for step, off in enumerate(offsets_preview):
        img = Image.new("RGB", (w, h), (7, 11, 20))
        d = ImageDraw.Draw(img)
        d.rectangle([8, 8, w - 9, h - 9], outline=(30, 41, 59), width=2)
        d.text((28, 24), f"MARS 4.5 + SPIM 8.0 Numerical Stability Replay (N=20, True Var = 154.00)", fill=(56, 189, 248), font=font)
        d.text((28, 46), f"Frame {step + 1}/4 — Current Mean Offset M = {off:,}", fill=(248, 250, 252), font=font)

        cards = [
            ("V3 Single-Pass Float (binary32)", "V3", (248, 113, 113), 28),
            ("V6 Welford Float (51 loop div.s)", "V6", (251, 191, 36), 316),
            ("V5 Single-Pass Double (binary64)", "V5", (34, 197, 94), 604),
        ]
        for title, kid, col, x0 in cards:
            r = by_off[(off, kid)]
            d.rectangle([x0, 82, x0 + 268, 286], fill=(15, 23, 42), outline=col, width=2)
            d.text((x0 + 14, 100), title, fill=(248, 250, 252), font=font)
            d.text((x0 + 14, 136), f"Measured Var : {r['mars_var']:,.2f}", fill=col, font=font)
            d.text((x0 + 14, 162), f"Rel Error    : {r['var_rel_error_pct']:.2f}%", fill=col, font=font)
            if kid == "V3":
                note = "ULP=1024 wipes out Var" if off == 100000 else ("Collapses to 0.0" if off >= 250000 else "Small offset region")
            elif kid == "V6":
                note = "Accurate, 964 FP RAW stalls"
            else:
                note = "Exact 0.000% & 2.44x vs V6"
            d.text((x0 + 14, 210), note, fill=(148, 163, 184), font=font)
            # Progress bar
            bar_w = int(230 * (step + 1) / len(offsets_preview))
            d.rectangle([x0 + 14, 252, x0 + 244, 262], fill=(30, 41, 59))
            d.rectangle([x0 + 14, 252, x0 + 14 + bar_w, 262], fill=col)

        frames.append(img.quantize(colors=64))

    out_gif = ASSETS / "cancellation-demo.gif"
    frames[0].save(out_gif, save_all=True, append_images=frames[1:], duration=1400, loop=0, optimize=True)
    print(f"Saved {out_gif} ({out_gif.stat().st_size // 1024} KB)")


def main():
    (ASSETS / "hero-dark.svg").write_text(make_hero_svg(True))
    (ASSETS / "hero-light.svg").write_text(make_hero_svg(False))
    (ASSETS / "pipeline-dark.svg").write_text(make_pipeline_svg(True))
    (ASSETS / "pipeline-light.svg").write_text(make_pipeline_svg(False))
    (ASSETS / "cancellation-dark.svg").write_text(make_cancellation_svg(True))
    (ASSETS / "cancellation-light.svg").write_text(make_cancellation_svg(False))
    make_cancellation_gif()
    print("Generated README assets in docs/assets/.")


if __name__ == "__main__":
    main()
