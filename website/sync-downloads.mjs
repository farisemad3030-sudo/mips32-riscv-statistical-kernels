import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, "..");
const outDir = resolve(here, "public", "downloads");

mkdirSync(outDir, { recursive: true });

const files = [
  ["paper/IEEE_Paper.pdf", "IEEE_Paper.pdf"],
  ["paper/references.bib", "references.bib"],
  ["results/MIPS_Profiling_Results.xlsx", "MIPS_Profiling_Results.xlsx"],
  ["Team_Responsibilities.docx", "Team_Responsibilities.docx"],
  ["CITATION.cff", "CITATION.cff"],
  ["results/benchmark_data.json", "benchmark_data.json"],
  ["results/cache_data.json", "cache_data.json"],
  ["results/riscv_data.json", "riscv_data.json"],
  ["results/stability_data.json", "stability_data.json"],
  ["results/distribution_data.json", "distribution_data.json"],
  ["docs/assets/ECE342_Experiment_Recording.mp4", "ECE342_Experiment_Recording.mp4"],
  ["docs/assets/experiment-video-poster.jpg", "experiment-video-poster.jpg"],
];

for (const [srcRel, dstName] of files) {
  copyFileSync(resolve(root, srcRel), resolve(outDir, dstName));
}
