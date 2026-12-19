# ==============================================================================
# RISC-V RV32F KERNEL V0: Baseline Two-Pass Statistical Kernel (Indexed)
# SIMULATOR: RARS 1.6 (RV32FD)
# ==============================================================================

.data
N:          .word 5
array:      .word 10, 20, 30, 40, 50

lbl_sum:    .asciz "SUM: "
lbl_avg:    .asciz "\nAVG: "
lbl_min:    .asciz "\nMIN: "
lbl_max:    .asciz "\nMAX: "
lbl_var:    .asciz "\nVAR: "
lbl_std:    .asciz "\nSTD: "
newline:    .asciz "\n"

.text
.globl main
.globl kernel_start
.globl kernel_end

main:
    lw      s0, N
    la      s1, array

kernel_start:
    blez    s0, kernel_end
    li      s3, 0x7fffffff          # Min = INT_MAX
    lui     s4, 0x80000             # Max = INT_MIN (-2147483648)
    fcvt.s.w f2, zero               # Sum = 0.0f

    li      t0, 0                   # i = 0
rv0_p1:
    beq     t0, s0, rv0_p1_done
    slli    t1, t0, 2
    add     t2, s1, t1
    lw      t3, 0(t2)

    bge     t3, s3, rv0_smin        # Native 1-instruction compare-branch!
    mv      s3, t3
rv0_smin:
    ble     t3, s4, rv0_smax        # Native 1-instruction compare-branch!
    mv      s4, t3
rv0_smax:
    fcvt.s.w f4, t3                 # Direct int->float (no mtc1!)
    fadd.s  f2, f2, f4
    addi    t0, t0, 1
    j       rv0_p1

rv0_p1_done:
    fcvt.s.w f6, s0                 # float(N)
    fdiv.s  f8, f2, f6              # Mean

    li      t0, 0
    fcvt.s.w f10, zero              # SSD = 0.0f
rv0_p2:
    beq     t0, s0, rv0_p2_done
    slli    t1, t0, 2
    add     t2, s1, t1
    lw      t3, 0(t2)
    fcvt.s.w f4, t3
    fsub.s  f16, f4, f8
    fmul.s  f16, f16, f16
    fadd.s  f10, f10, f16
    addi    t0, t0, 1
    j       rv0_p2

rv0_p2_done:
    fdiv.s  f20, f10, f6            # Variance
    fsqrt.s f22, f20                # StdDev
kernel_end:

    li      a7, 4
    la      a0, lbl_sum
    ecall
    li      a7, 2
    fmv.s   fa0, f2
    ecall

    li      a7, 4
    la      a0, lbl_avg
    ecall
    li      a7, 2
    fmv.s   fa0, f8
    ecall

    li      a7, 4
    la      a0, lbl_min
    ecall
    li      a7, 1
    mv      a0, s3
    ecall

    li      a7, 4
    la      a0, lbl_max
    ecall
    li      a7, 1
    mv      a0, s4
    ecall

    li      a7, 4
    la      a0, lbl_var
    ecall
    li      a7, 2
    fmv.s   fa0, f20
    ecall

    li      a7, 4
    la      a0, lbl_std
    ecall
    li      a7, 2
    fmv.s   fa0, f22
    ecall

    li      a7, 4
    la      a0, newline
    ecall

    li      a7, 10
    ecall
