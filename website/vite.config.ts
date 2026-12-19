import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  base: "/mips32-riscv-statistical-kernels/",
  build: {
    outDir: "dist",
    sourcemap: false,
  },
});
