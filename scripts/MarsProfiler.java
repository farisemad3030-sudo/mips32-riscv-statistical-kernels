import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Map;
import java.util.Observable;
import java.util.Observer;
import java.util.TreeMap;
import mars.ErrorList;
import mars.Globals;
import mars.MIPSprogram;
import mars.ProgramStatement;
import mars.Settings;
import mars.mips.hardware.AccessNotice;
import mars.mips.hardware.AddressErrorException;
import mars.mips.hardware.Memory;
import mars.mips.hardware.MemoryAccessNotice;
import mars.mips.hardware.RegisterFile;
import mars.mips.instructions.BasicInstruction;
import mars.mips.instructions.BasicInstructionFormat;
import mars.assembler.SymbolTable;

public class MarsProfiler {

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

    /**
     * Trace-driven, cycle-accurate 5-stage MIPS32 + multi-cycle COP1 scoreboard simulator.
     * Models:
     *  - Classic 5-stage in-order pipeline (IF-ID-EX-MEM-WB) with full EX/MEM forwarding
     *  - Exact 1-cycle load-use RAW stalls (lw latency = 2)
     *  - Exact 1-cycle control-hazard flushes on runtime taken branches & jumps (predict-not-taken)
     *  - Per-register COP1 FP scoreboard ($f0-$f31 + FCC) with exact multi-cycle latencies:
     *      mtc1/mfc1=2, add/sub/cvt/cmp=2, mul.s=4, mul.d=5, div.s=12, div.d=17, sqrt.s=13, sqrt.d=19
     *  - Non-pipelined COP1 div/sqrt structural hazard tracking
     */
    static class PipelineSim {
        long ic = 0;
        long issueCycle = 0;
        long controlStalls = 0;
        long loadUseStalls = 0;
        long fpRawStalls = 0;
        long structStalls = 0;
        long branchesTaken = 0;
        long branchesNotTaken = 0;
        long jumpsExecuted = 0;

        final long[] gprReady = new long[32];
        final long[] fpReady = new long[32];
        long fccReady = 0;
        long divBusyUntil = 0;

        boolean prevWasBranch = false;
        boolean prevWasJump = false;
        int prevPC = -1;

        void step(int pc, ProgramStatement stmt) {
            if (prevWasBranch || prevWasJump) {
                boolean taken = (pc != prevPC + 4);
                if (prevWasJump) {
                    jumpsExecuted++;
                    controlStalls++;
                    issueCycle++;
                } else if (taken) {
                    branchesTaken++;
                    controlStalls++;
                    issueCycle++;
                } else {
                    branchesNotTaken++;
                }
            }

            ic++;
            int bin = stmt.getBinaryStatement();
            int opcode = (bin >>> 26) & 0x3F;
            int rs = (bin >>> 21) & 0x1F;
            int rt = (bin >>> 16) & 0x1F;
            int rd = (bin >>> 11) & 0x1F;
            int funct = bin & 0x3F;

            // Decode source & destination operands
            int[] srcGpr = new int[2]; int nSrcGpr = 0;
            int[] srcFp = new int[4];  int nSrcFp = 0;
            boolean readsFcc = false;

            int dstGpr = 0;
            int[] dstFp = new int[2];  int nDstFp = 0;
            boolean writesFcc = false;

            int lat = 1;
            boolean isDivSqrt = false;
            boolean isBranch = false;
            boolean isJump = false;

            if (opcode == 0x00) {
                if (funct == 0x08) { // jr
                    srcGpr[nSrcGpr++] = rs;
                    isJump = true;
                } else if (funct == 0x09) { // jalr
                    srcGpr[nSrcGpr++] = rs;
                    dstGpr = rd;
                    isJump = true;
                } else if (funct == 0x00 || funct == 0x02 || funct == 0x03) { // sll/srl/sra
                    srcGpr[nSrcGpr++] = rt;
                    dstGpr = rd;
                } else if (funct != 0x0C) { // standard R-type ALU
                    srcGpr[nSrcGpr++] = rs;
                    srcGpr[nSrcGpr++] = rt;
                    dstGpr = rd;
                }
            } else if (opcode == 0x01) { // bltz/bgez
                srcGpr[nSrcGpr++] = rs;
                isBranch = true;
            } else if (opcode == 0x02) { // j
                isJump = true;
            } else if (opcode == 0x03) { // jal
                dstGpr = 31;
                isJump = true;
            } else if (opcode == 0x04 || opcode == 0x05) { // beq/bne
                srcGpr[nSrcGpr++] = rs;
                srcGpr[nSrcGpr++] = rt;
                isBranch = true;
            } else if (opcode == 0x06 || opcode == 0x07) { // blez/bgtz
                srcGpr[nSrcGpr++] = rs;
                isBranch = true;
            } else if (opcode >= 0x08 && opcode <= 0x0E) { // I-type ALU
                srcGpr[nSrcGpr++] = rs;
                dstGpr = rt;
            } else if (opcode == 0x0F) { // lui
                dstGpr = rt;
            } else if (opcode == 0x1C) { // mul
                srcGpr[nSrcGpr++] = rs;
                srcGpr[nSrcGpr++] = rt;
                dstGpr = rd;
                lat = 3;
            } else if (opcode >= 0x20 && opcode <= 0x26) { // integer loads (lw etc.)
                srcGpr[nSrcGpr++] = rs;
                dstGpr = rt;
                lat = 2; // load-use latency
            } else if (opcode >= 0x28 && opcode <= 0x2E) { // integer stores (sw etc.)
                srcGpr[nSrcGpr++] = rs;
                srcGpr[nSrcGpr++] = rt;
            } else if (opcode == 0x31) { // lwc1
                srcGpr[nSrcGpr++] = rs;
                dstFp[nDstFp++] = rt;
                lat = 2;
            } else if (opcode == 0x35) { // ldc1
                srcGpr[nSrcGpr++] = rs;
                dstFp[nDstFp++] = rt;
                if (rt + 1 < 32) dstFp[nDstFp++] = rt + 1;
                lat = 2;
            } else if (opcode == 0x39) { // swc1
                srcGpr[nSrcGpr++] = rs;
                srcFp[nSrcFp++] = rt;
            } else if (opcode == 0x3D) { // sdc1
                srcGpr[nSrcGpr++] = rs;
                srcFp[nSrcFp++] = rt;
                if (rt + 1 < 32) srcFp[nSrcFp++] = rt + 1;
            } else if (opcode == 0x11) { // COP1 FP
                int fmt = rs;
                int ft = rt;
                int fs = rd;
                int fd = (bin >>> 6) & 0x1F;
                if (fmt == 0x00) { // mfc1 rt, fs
                    srcFp[nSrcFp++] = fs;
                    dstGpr = rt;
                    lat = 2;
                } else if (fmt == 0x04) { // mtc1 rt, fs
                    srcGpr[nSrcGpr++] = rt;
                    dstFp[nDstFp++] = fs;
                    lat = 2;
                } else if (fmt == 0x08) { // bc1f / bc1t
                    readsFcc = true;
                    isBranch = true;
                } else {
                    boolean srcD = (fmt == 0x11);
                    boolean dstD = (fmt == 0x11) || (funct == 0x21); // .d ops or cvt.d.*
                    if (funct >= 0x30) { // c.lt / c.eq / c.le
                        srcFp[nSrcFp++] = fs;
                        srcFp[nSrcFp++] = ft;
                        if (srcD) {
                            if (fs + 1 < 32) srcFp[nSrcFp++] = fs + 1;
                            if (ft + 1 < 32) srcFp[nSrcFp++] = ft + 1;
                        }
                        writesFcc = true;
                        lat = 2;
                    } else if (funct == 0x04 || funct == 0x05 || funct == 0x06 || funct == 0x07
                            || funct == 0x20 || funct == 0x21 || funct == 0x24) { // unary: sqrt/abs/mov/neg/cvt
                        srcFp[nSrcFp++] = fs;
                        if (srcD && fs + 1 < 32) srcFp[nSrcFp++] = fs + 1;
                        dstFp[nDstFp++] = fd;
                        if (dstD && fd + 1 < 32) dstFp[nDstFp++] = fd + 1;
                        if (funct == 0x04) { // sqrt
                            lat = srcD ? 19 : 13;
                            isDivSqrt = true;
                        } else {
                            lat = 2;
                        }
                    } else { // binary: add(0), sub(1), mul(2), div(3)
                        srcFp[nSrcFp++] = fs;
                        srcFp[nSrcFp++] = ft;
                        if (srcD) {
                            if (fs + 1 < 32) srcFp[nSrcFp++] = fs + 1;
                            if (ft + 1 < 32) srcFp[nSrcFp++] = ft + 1;
                        }
                        dstFp[nDstFp++] = fd;
                        if (dstD && fd + 1 < 32) dstFp[nDstFp++] = fd + 1;
                        if (funct == 0x02) { // mul
                            lat = srcD ? 5 : 4;
                        } else if (funct == 0x03) { // div
                            lat = srcD ? 17 : 12;
                            isDivSqrt = true;
                        } else { // add / sub
                            lat = 2;
                        }
                    }
                }
            }

            // Compute exact RAW and structural stalls
            long gprWait = issueCycle;
            for (int i = 0; i < nSrcGpr; i++) {
                int r = srcGpr[i];
                if (r != 0 && gprReady[r] > gprWait) gprWait = gprReady[r];
            }
            long fpWait = issueCycle;
            for (int i = 0; i < nSrcFp; i++) {
                int f = srcFp[i];
                if (fpReady[f] > fpWait) fpWait = fpReady[f];
            }
            if (readsFcc && fccReady > fpWait) fpWait = fccReady;

            long structWait = isDivSqrt ? Math.max(issueCycle, divBusyUntil) : issueCycle;

            long startCycle = Math.max(issueCycle, Math.max(Math.max(gprWait, fpWait), structWait));
            long stall = startCycle - issueCycle;
            if (stall > 0) {
                // Attribute stall to dominant cause in priority order: FP RAW -> Load-Use -> Structural
                if (fpWait == startCycle && fpWait > issueCycle) {
                    fpRawStalls += stall;
                } else if (gprWait == startCycle && gprWait > issueCycle) {
                    loadUseStalls += stall;
                } else {
                    structStalls += stall;
                }
                issueCycle = startCycle;
            }

            // Update scoreboard ready cycles
            long finishCycle = issueCycle + lat;
            if (dstGpr != 0) {
                gprReady[dstGpr] = finishCycle;
            }
            for (int i = 0; i < nDstFp; i++) {
                fpReady[dstFp[i]] = finishCycle;
            }
            if (writesFcc) {
                fccReady = finishCycle;
            }
            if (isDivSqrt) {
                divBusyUntil = finishCycle;
            }

            issueCycle++;
            prevWasBranch = isBranch;
            prevWasJump = isJump;
            prevPC = pc;
        }

        void finish(int exitPC) {
            // Handle final branch/jump exiting kernel_start..kernel_end
            if (prevWasBranch || prevWasJump) {
                boolean taken = (exitPC != prevPC + 4);
                if (prevWasJump) {
                    jumpsExecuted++;
                    controlStalls++;
                    issueCycle++;
                } else if (taken) {
                    branchesTaken++;
                    controlStalls++;
                    issueCycle++;
                } else {
                    branchesNotTaken++;
                }
                prevWasBranch = false;
                prevWasJump = false;
            }
        }

        String toJson() {
            long maxReady = issueCycle + 4; // 4 stages to drain last instruction (ID, EX, MEM, WB)
            for (int i = 1; i < 32; i++) if (gprReady[i] + 4 > maxReady) maxReady = gprReady[i] + 4;
            for (int i = 0; i < 32; i++) if (fpReady[i] + 4 > maxReady) maxReady = fpReady[i] + 4;
            long totalCycles = maxReady;
            long drainCycles = totalCycles - issueCycle;
            double cpi = (ic > 0) ? ((double) totalCycles / ic) : 0.0;
            return String.format(
                "{\"ic\":%d,\"total_cycles\":%d,\"cpi\":%.4f,\"control_stalls\":%d,\"load_use_stalls\":%d,\"fp_raw_stalls\":%d,\"struct_stalls\":%d,\"drain_cycles\":%d,\"branches_taken\":%d,\"branches_not_taken\":%d,\"jumps_executed\":%d}",
                ic, totalCycles, cpi, controlStalls, loadUseStalls, fpRawStalls, structStalls, drainCycles,
                branchesTaken, branchesNotTaken, jumpsExecuted
            );
        }
    }

    static class Stats {
        long total = 0;
        long rType = 0, iType = 0, jType = 0;
        long alu = 0, jump = 0, branch = 0, memory = 0, fp = 0, other = 0;
        long lw = 0, sw = 0, lwc1 = 0, swc1 = 0;
        long staticCount = 0;
        Map<String, Long> mnemonics = new TreeMap<>();

        void record(ProgramStatement stmt) {
            total++;
            int bin = stmt.getBinaryStatement();
            int opcode = (bin >>> 26) & 0x3F;
            int rs = (bin >>> 21) & 0x1F;
            int funct = bin & 0x3F;

            BasicInstruction instr = (BasicInstruction) stmt.getInstruction();
            if (instr != null) {
                BasicInstructionFormat fmt = instr.getInstructionFormat();
                if (fmt == BasicInstructionFormat.R_FORMAT) rType++;
                else if (fmt == BasicInstructionFormat.I_FORMAT || fmt == BasicInstructionFormat.I_BRANCH_FORMAT) iType++;
                else if (fmt == BasicInstructionFormat.J_FORMAT) jType++;

                String name = instr.getName();
                mnemonics.put(name, mnemonics.getOrDefault(name, 0L) + 1L);
            }

            if (opcode == 0x00) {
                if (funct == 0x08 || funct == 0x09) jump++;
                else if (funct == 0x0C) other++;
                else alu++;
            } else if (opcode == 0x01) {
                branch++;
            } else if (opcode == 0x02 || opcode == 0x03) {
                jump++;
            } else if (opcode >= 0x04 && opcode <= 0x07) {
                branch++;
            } else if (opcode >= 0x08 && opcode <= 0x0F) {
                alu++;
            } else if (opcode == 0x1C) {
                alu++;
            } else if (opcode == 0x11) {
                if (rs == 0x08) branch++;
                else fp++;
            } else if ((opcode >= 0x20 && opcode <= 0x2E) || opcode == 0x31 || opcode == 0x35 || opcode == 0x39 || opcode == 0x3D) {
                memory++;
                if (opcode == 0x23) lw++;
                else if (opcode == 0x2B) sw++;
                else if (opcode == 0x31) lwc1++;
                else if (opcode == 0x39) swc1++;
            } else {
                other++;
            }
        }

        String toJson() {
            StringBuilder sb = new StringBuilder();
            sb.append("{");
            sb.append("\"total\":").append(total).append(",");
            sb.append("\"static\":").append(staticCount).append(",");
            sb.append("\"r_type\":").append(rType).append(",");
            sb.append("\"i_type\":").append(iType).append(",");
            sb.append("\"j_type\":").append(jType).append(",");
            sb.append("\"alu\":").append(alu).append(",");
            sb.append("\"jump\":").append(jump).append(",");
            sb.append("\"branch\":").append(branch).append(",");
            sb.append("\"memory\":").append(memory).append(",");
            sb.append("\"fp\":").append(fp).append(",");
            sb.append("\"other\":").append(other).append(",");
            sb.append("\"lw\":").append(lw).append(",");
            sb.append("\"sw\":").append(sw).append(",");
            sb.append("\"lwc1\":").append(lwc1).append(",");
            sb.append("\"swc1\":").append(swc1).append(",");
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
            System.err.println("Usage: java -cp tools/Mars4_5.jar:scripts MarsProfiler <file.asm> [maxSteps]");
            System.exit(1);
        }
        String asmPath = args[0];
        int maxSteps = (args.length >= 2) ? Integer.parseInt(args[1]) : 5000000;

        Globals.initialize(false);
        Globals.getSettings().setBooleanSettingNonPersistent(Settings.DELAYED_BRANCHING_ENABLED, false);
        Globals.getSettings().setBooleanSettingNonPersistent(Settings.SELF_MODIFYING_CODE_ENABLED, false);

        MIPSprogram code = new MIPSprogram();
        ArrayList<String> files = new ArrayList<>();
        File mainFile = new File(asmPath).getAbsoluteFile();
        files.add(mainFile.getAbsolutePath());

        ArrayList progs = code.prepareFilesForAssembly(files, mainFile.getAbsolutePath(), null);
        ErrorList warnings = code.assemble(progs, true, false);
        if (warnings != null && warnings.errorsOccurred()) {
            System.err.println(warnings.generateErrorAndWarningReport());
            System.exit(2);
        }

        final Stats allStats = new Stats();
        final Stats kernelStats = new Stats();

        ArrayList machineList = code.getMachineList();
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
        final PipelineSim pipeSim = new PipelineSim();

        RegisterFile.initializeProgramCounter(true);

        final int[] lastTextAddr = new int[] { -1 };
        final boolean[] inKernel = new boolean[] { false };
        final boolean[] kernelExited = new boolean[] { false };

        Observer textObs = new Observer() {
            @Override
            public void update(Observable o, Object arg) {
                if (!(arg instanceof MemoryAccessNotice)) return;
                MemoryAccessNotice m = (MemoryAccessNotice) arg;
                if (!m.accessIsFromMIPS() || m.getAccessType() != AccessNotice.READ) return;
                int addr = m.getAddress();
                if (addr == lastTextAddr[0]) return;
                lastTextAddr[0] = addr;
                boolean wasInKernel = inKernel[0];
                inKernel[0] = hasKernel && (addr >= kernelStart && addr < kernelEnd);
                if (wasInKernel && !inKernel[0] && !kernelExited[0]) {
                    pipeSim.finish(addr);
                    kernelExited[0] = true;
                }
                try {
                    ProgramStatement stmt = Memory.getInstance().getStatement(addr);
                    if (stmt != null) {
                        allStats.record(stmt);
                        if (inKernel[0]) {
                            kernelStats.record(stmt);
                            pipeSim.step(addr, stmt);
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
                if (!m.accessIsFromMIPS()) return;
                int addr = m.getAddress();
                for (L1Cache c : caches) {
                    c.access(addr);
                }
            }
        };

        Memory.getInstance().addObserver(textObs, Memory.textBaseAddress, Memory.textLimitAddress);
        Memory.getInstance().addObserver(dataObs, Memory.dataBaseAddress, Memory.dataSegmentLimitAddress);
        boolean done = code.simulate(maxSteps);
        Memory.getInstance().deleteObserver(textObs);
        Memory.getInstance().deleteObserver(dataObs);

        StringBuilder cjson = new StringBuilder("{");
        for (int i = 0; i < caches.length; i++) {
            if (i > 0) cjson.append(",");
            cjson.append("\"").append(caches[i].name).append("\":").append(caches[i].toJson());
        }
        cjson.append("}");

        System.err.println("PROFILE_JSON:{\"completed\":" + done
                + ",\"has_kernel\":" + hasKernel
                + ",\"all\":" + allStats.toJson()
                + ",\"kernel\":" + kernelStats.toJson()
                + ",\"pipeline\":" + pipeSim.toJson()
                + ",\"caches\":" + cjson.toString()
                + "}");
    }
}
