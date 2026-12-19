import java.io.File;
import java.util.ArrayList;
import java.util.Map;
import java.util.Observable;
import java.util.Observer;
import java.util.TreeMap;
import rars.ErrorList;
import rars.Globals;
import rars.ProgramStatement;
import rars.RISCVprogram;
import rars.assembler.SymbolTable;
import rars.riscv.BasicInstruction;
import rars.riscv.hardware.AccessNotice;
import rars.riscv.hardware.AddressErrorException;
import rars.riscv.hardware.Memory;
import rars.riscv.hardware.MemoryAccessNotice;
import rars.riscv.hardware.RegisterFile;

public class RarsProfiler {

    /** Exact set-associative / direct-mapped LRU L1 Data Cache model (16B blocks = 4 words). */
    static class L1Cache {
        final String name;
        final int numSets;
        final int ways;
        final int blockBytes;
        final int blockShift;
        final int setMask;
        final long[][] tags;
        final boolean[][] valid;
        final long[][] lruTick;
        long tick = 0;
        long accesses = 0;
        long hits = 0;
        long misses = 0;

        L1Cache(String name, int sizeBytes, int ways, int blockBytes) {
            this.name = name;
            this.ways = ways;
            this.blockBytes = blockBytes;
            this.numSets = sizeBytes / (ways * blockBytes);
            this.blockShift = Integer.numberOfTrailingZeros(blockBytes);
            this.setMask = numSets - 1;
            this.tags = new long[numSets][ways];
            this.valid = new boolean[numSets][ways];
            this.lruTick = new long[numSets][ways];
        }

        void access(int addr) {
            accesses++;
            tick++;
            long uaddr = addr & 0xFFFFFFFFL;
            long blockAddr = uaddr >>> blockShift;
            int setIdx = (int) (blockAddr & setMask);
            long tag = blockAddr >>> Integer.numberOfTrailingZeros(numSets);

            for (int w = 0; w < ways; w++) {
                if (valid[setIdx][w] && tags[setIdx][w] == tag) {
                    hits++;
                    lruTick[setIdx][w] = tick;
                    return;
                }
            }
            misses++;
            int victim = 0;
            long oldest = Long.MAX_VALUE;
            for (int w = 0; w < ways; w++) {
                if (!valid[setIdx][w]) {
                    victim = w;
                    break;
                }
                if (lruTick[setIdx][w] < oldest) {
                    oldest = lruTick[setIdx][w];
                    victim = w;
                }
            }
            valid[setIdx][victim] = true;
            tags[setIdx][victim] = tag;
            lruTick[setIdx][victim] = tick;
        }

        String toJson() {
            double hitRate = (accesses > 0) ? (100.0 * hits / accesses) : 0.0;
            double missRate = (accesses > 0) ? (100.0 * misses / accesses) : 0.0;
            return String.format(
                "{\"accesses\":%d,\"hits\":%d,\"misses\":%d,\"hit_rate\":%.3f,\"miss_rate\":%.3f}",
                accesses, hits, misses, hitRate, missRate
            );
        }
    }

    static class Stats {
        long total = 0;
        long alu = 0, jump = 0, branch = 0, memory = 0, fp = 0, other = 0;
        long lw = 0, fmadd = 0, fdiv = 0;
        long staticCount = 0;
        Map<String, Long> mnemonics = new TreeMap<>();

        void record(ProgramStatement stmt) {
            total++;
            int bin = stmt.getBinaryStatement();
            int opcode = bin & 0x7F; // RISC-V 7-bit major opcode

            BasicInstruction instr = (BasicInstruction) stmt.getInstruction();
            if (instr != null) {
                String name = instr.getName();
                mnemonics.put(name, mnemonics.getOrDefault(name, 0L) + 1L);
                if (name.equals("lw")) lw++;
                else if (name.startsWith("fmadd")) fmadd++;
                else if (name.startsWith("fdiv")) fdiv++;
            }

            switch (opcode) {
                case 0x03: // LOAD (lw, lh, lb, etc.)
                case 0x07: // LOAD-FP (flw, fld)
                case 0x23: // STORE
                case 0x27: // STORE-FP
                    memory++;
                    break;
                case 0x63: // BRANCH (beq, bne, blt, bge, ...)
                    branch++;
                    break;
                case 0x6F: // JAL
                case 0x67: // JALR
                    jump++;
                    break;
                case 0x13: // OP-IMM (addi, slli, andi, ...)
                case 0x33: // OP (add, sub, mul, div, ...)
                case 0x37: // LUI
                case 0x17: // AUIPC
                    alu++;
                    break;
                case 0x43: // MADD (fmadd.s / fmadd.d)
                case 0x47: // MSUB
                case 0x4B: // NMSUB
                case 0x4F: // NMADD
                case 0x53: // OP-FP (fadd, fsub, fmul, fdiv, fsqrt, fcvt, flt, fmv, ...)
                    fp++;
                    break;
                default:   // SYSTEM (ecall) etc.
                    other++;
                    break;
            }
        }

        String toJson() {
            StringBuilder sb = new StringBuilder("{");
            sb.append("\"total\":").append(total).append(",");
            sb.append("\"static\":").append(staticCount).append(",");
            sb.append("\"alu\":").append(alu).append(",");
            sb.append("\"jump\":").append(jump).append(",");
            sb.append("\"branch\":").append(branch).append(",");
            sb.append("\"memory\":").append(memory).append(",");
            sb.append("\"fp\":").append(fp).append(",");
            sb.append("\"other\":").append(other).append(",");
            sb.append("\"lw\":").append(lw).append(",");
            sb.append("\"fmadd\":").append(fmadd).append(",");
            sb.append("\"fdiv\":").append(fdiv).append(",");
            sb.append("\"mnemonics\":{");
            boolean first = true;
            for (Map.Entry<String, Long> e : mnemonics.entrySet()) {
                if (!first) sb.append(",");
                sb.append("\"").append(e.getKey()).append("\":").append(e.getValue());
                first = false;
            }
            sb.append("}}");
            return sb.toString();
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 1) {
            System.err.println("Usage: java -cp tools/rars.jar:scripts RarsProfiler <file.s> [maxSteps]");
            System.exit(1);
        }
        String srcPath = args[0];
        int maxSteps = (args.length >= 2) ? Integer.parseInt(args[1]) : 5000000;

        Globals.initialize();
        RISCVprogram code = new RISCVprogram();
        ArrayList<String> files = new ArrayList<>();
        File mainFile = new File(srcPath).getAbsoluteFile();
        files.add(mainFile.getAbsolutePath());

        ArrayList<RISCVprogram> progs = code.prepareFilesForAssembly(files, mainFile.getAbsolutePath(), null);
        ErrorList warnings = code.assemble(progs, true, false);
        if (warnings != null && warnings.errorsOccurred()) {
            System.err.println(warnings.generateErrorAndWarningReport());
            System.exit(2);
        }

        final Stats allStats = new Stats();
        final Stats kernelStats = new Stats();
        ArrayList<ProgramStatement> machineList = code.getMachineList();
        allStats.staticCount = (machineList != null) ? machineList.size() : 0;

        int kStart = Globals.symbolTable.getAddressLocalOrGlobal("kernel_start");
        int kEnd = Globals.symbolTable.getAddressLocalOrGlobal("kernel_end");
        if (kStart == SymbolTable.NOT_FOUND) kStart = code.getLocalSymbolTable().getAddress("kernel_start");
        if (kEnd == SymbolTable.NOT_FOUND) kEnd = code.getLocalSymbolTable().getAddress("kernel_end");
        final int kernelStart = kStart;
        final int kernelEnd = kEnd;
        final boolean hasKernel = (kernelStart != SymbolTable.NOT_FOUND && kernelEnd != SymbolTable.NOT_FOUND && kernelEnd > kernelStart);
        if (hasKernel) {
            kernelStats.staticCount = (kernelEnd - kernelStart) / 4;
        }

        final L1Cache[] caches = new L1Cache[] {
            new L1Cache("dm_512B",  512,  1, 16),
            new L1Cache("dm_1KB",   1024, 1, 16),
            new L1Cache("dm_2KB",   2048, 1, 16),
            new L1Cache("lru2_2KB", 2048, 2, 16),
            new L1Cache("dm_4KB",   4096, 1, 16),
        };

        RegisterFile.initializeProgramCounter(true);

        final int[] lastAddr = new int[] { -1 };
        final boolean[] inKernel = new boolean[] { false };
        Observer obs = new Observer() {
            @Override
            public void update(Observable o, Object arg) {
                if (!(arg instanceof MemoryAccessNotice)) return;
                MemoryAccessNotice m = (MemoryAccessNotice) arg;
                if (m.getAccessType() != AccessNotice.READ) return;
                int addr = m.getAddress();
                if (addr == lastAddr[0]) return;
                lastAddr[0] = addr;
                inKernel[0] = hasKernel && (addr >= kernelStart && addr < kernelEnd);
                try {
                    ProgramStatement stmt = Globals.memory.getStatementNoNotify(addr);
                    if (stmt != null) {
                        allStats.record(stmt);
                        if (inKernel[0]) {
                            kernelStats.record(stmt);
                        }
                    }
                } catch (AddressErrorException e) {
                    // ignore
                }
            }
        };

        Observer dataObs = new Observer() {
            @Override
            public void update(Observable o, Object arg) {
                if (!inKernel[0]) return;
                if (!(arg instanceof MemoryAccessNotice)) return;
                MemoryAccessNotice m = (MemoryAccessNotice) arg;
                if (m.getAccessType() != AccessNotice.READ) return;
                int addr = m.getAddress();
                for (L1Cache c : caches) {
                    c.access(addr);
                }
            }
        };

        Globals.memory.addObserver(obs, Memory.textBaseAddress, Memory.textLimitAddress);
        Globals.memory.addObserver(dataObs, Memory.dataBaseAddress, Memory.dataSegmentLimitAddress);
        code.simulate(maxSteps);
        Globals.memory.deleteObserver(obs);
        Globals.memory.deleteObserver(dataObs);

        StringBuilder cjson = new StringBuilder("{");
        for (int i = 0; i < caches.length; i++) {
            if (i > 0) cjson.append(",");
            cjson.append("\"").append(caches[i].name).append("\":").append(caches[i].toJson());
        }
        cjson.append("}");

        System.err.println("RARS_JSON:{\"has_kernel\":" + hasKernel
                + ",\"all\":" + allStats.toJson()
                + ",\"kernel\":" + kernelStats.toJson()
                + ",\"caches\":" + cjson.toString()
                + "}");
    }
}
