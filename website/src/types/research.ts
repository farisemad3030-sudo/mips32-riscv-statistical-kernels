export interface KernelCounters {
  total: number;
  static: number;
  r_type?: number;
  i_type?: number;
  j_type?: number;
  alu: number;
  jump: number;
  branch: number;
  memory: number;
  fp: number;
  other: number;
  lw: number;
  fmadd?: number;
  fdiv?: number;
  mnemonics?: Record<string, number>;
}

export interface PipelineRecord {
  ic: number;
  total_cycles: number;
  cpi: number;
  control_stalls: number;
  load_use_stalls: number;
  fp_raw_stalls: number;
  struct_stalls: number;
  drain_cycles: number;
  branches_taken: number;
  branches_not_taken: number;
  jumps_executed: number;
}

export interface TimingRecord {
  single_cycle_ns: number;
  ideal_var_clock_ns: number;
  single_cycle_waste_pct: number;
  pipelined_cycles_est: number;
  effective_cpi_est: number;
  fp_add_sub: number;
  fp_mul: number;
  fp_div: number;
  fp_sqrt: number;
}

export interface ScalingEntry {
  N: number;
  kernel_id: string;
  kernel_name: string;
  precision: "float" | "double";
  passes: number;
  unroll_factor: number;
  kernel: KernelCounters;
  pipeline: PipelineRecord;
  sim_pipeline_speedup: number;
  full_program_total?: number;
  full_program_static?: number;
  ic_reduction_pct: number;
  single_cycle_speedup: number;
  lw_reduction_pct?: number;
  branch_reduction_pct?: number;
  timing?: TimingRecord;
  verified: boolean;
}

export interface DistSummaryEntry {
  distribution: string;
  n_seeds: number;
  kernel_id: string;
  kernel_name: string;
  kernel_total: number;
  kernel_total_sd: number;
  min_max_moves: number;
  alu: number;
  lw: number;
  branch: number;
  fp: number;
  verified: boolean;
}

export interface StabilityEntry {
  offset: number;
  kernel_id: string;
  kernel_name: string;
  precision: string;
  true_var: number;
  true_std: number;
  mars_var: number;
  spim_var: number;
  mars_std: number;
  spim_std: number;
  var_rel_error_pct: number;
  std_rel_error_pct: number;
}

export interface CacheGeomStats {
  accesses: number;
  hits: number;
  misses: number;
  hit_rate: number;
  miss_rate: number;
}

export interface CacheEntry {
  N: number;
  array_bytes: number;
  kernel_id: string;
  kernel_name: string;
  precision: string;
  kernel_total_ic: number;
  kernel_lw: number;
  caches: Record<string, CacheGeomStats>;
  amat_dm1kb_cyc: number;
  amat_dm2kb_cyc: number;
  miss_stall_dm1kb_cyc: number;
  miss_stall_dm2kb_cyc: number;
}

export interface RiscvScalingEntry {
  N: number;
  rv_id: string;
  mips_equiv: string;
  name: string;
  precision: string;
  rv_kernel: KernelCounters;
  caches?: Record<string, CacheGeomStats>;
  mips_equiv_ic?: number;
  mips_equiv_static?: number;
  mips_v0_ic?: number;
  reduction_vs_same_mips_pct: number;
  reduction_vs_mips_v0_pct?: number;
  speedup_vs_mips_v0: number;
  verified: boolean;
}

export interface ResearchDataset {
  meta: {
    title: string;
    subtitle: string;
    course: string;
    instructor: string;
    repo_url: string;
    total_configs: number;
    total_runs: number;
    authors: Array<{ name: string; id?: string; role: string; owned: string }>;
  };
  scaling: ScalingEntry[];
  distribution_summary: DistSummaryEntry[];
  stability: StabilityEntry[];
  cache: CacheEntry[];
  riscv: {
    scaling: RiscvScalingEntry[];
    stability_check: Array<{ offset: number; var: number; std: number; err_pct: number }>;
    cache_check: Array<{
      N: number;
      rv_id: string;
      kernel_ic: number;
      kernel_lw: number;
      caches: Record<string, CacheGeomStats>;
    }>;
  };
  snippets: Record<string, string>;
}
