# ==============================================================================
# RISC-V RV32FD KERNEL V5-FMA: Single-Pass 2x Double with Hardware fmadd.d
# SIMULATOR: RARS 1.6 (RV32FD)
#
# DESCRIPTION:
#   Exploits RISC-V RV32FD hardware fused multiply-add (fmadd.d) and fnmsub.d
#   to fuse squaring and accumulation (SumSq = x_i * x_i + SumSq) into ONE
#   instruction with single IEEE-754 rounding, plus native bge/ble and direct
#   fcvt.d.w (eliminating MIPS32 slt+beq and mtc1 overhead).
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
    li      s3, 0x7fffffff
    lui     s4, 0x80000
    fcvt.d.w f2, zero               # Sum (double)
    fmv.d   f10, f2                 # SumSq (double)
    fmv.d   f14, f2                 # 0.0 (double)

    mv      t0, s1
    andi    t5, s0, 1
    sub     t6, s0, t5
    slli    t6, t6, 2
    add     t1, s1, t6

rv5f_loop:
    beq     t0, t1, rv5f_rem
    lw      t3, 0(t0)
    lw      t4, 4(t0)

    bge     t3, s3, rv5f_mn1
    mv      s3, t3
rv5f_mn1:
    ble     t3, s4, rv5f_mx1
    mv      s4, t3
rv5f_mx1:
    bge     t4, s3, rv5f_mn2
    mv      s3, t4
rv5f_mn2:
    ble     t4, s4, rv5f_mx2
    mv      s4, t4
rv5f_mx2:
    fcvt.d.w f4, t3
    fcvt.d.w f5, t4
    fadd.d  f2, f2, f4
    fmadd.d f10, f4, f4, f10        # Fused: SumSq = x_{2k}^2 + SumSq
    fadd.d  f2, f2, f5
    fmadd.d f10, f5, f5, f10        # Fused: SumSq = x_{2k+1}^2 + SumSq

    addi    t0, t0, 8
    j       rv5f_loop

rv5f_rem:
    beqz    t5, rv5f_fin
    lw      t3, 0(t0)
    bge     t3, s3, rv5f_mnr
    mv      s3, t3
rv5f_mnr:
    ble     t3, s4, rv5f_mxr
    mv      s4, t3
rv5f_mxr:
    fcvt.d.w f4, t3
    fadd.d  f2, f2, f4
    fmadd.d f10, f4, f4, f10

rv5f_fin:
    fcvt.d.w f6, s0
    fdiv.d  f8, f2, f6              # Mean = Sum / N
    fdiv.d  f18, f10, f6            # E[X^2] = SumSq / N
    fnmsub.d f20, f8, f8, f18       # Fused: Var = -(Mean * Mean) + E[X^2]
    flt.d   t2, f20, f14
    beqz    t2, rv5f_ok
    fmv.d   f20, f14
rv5f_ok:
    fsqrt.d f22, f20
kernel_end:

    li      a7, 4
    la      a0, lbl_sum
    ecall
    li      a7, 3
    fmv.d   fa0, f2
    ecall

    li      a7, 4
    la      a0, lbl_avg
    ecall
    li      a7, 3
    fmv.d   fa0, f8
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
    li      a7, 3
    fmv.d   fa0, f20
    ecall

    li      a7, 4
    la      a0, lbl_std
    ecall
    li      a7, 3
    fmv.d   fa0, f22
    ecall

    li      a7, 4
    la      a0, newline
    ecall

    li      a7, 10
    ecall
