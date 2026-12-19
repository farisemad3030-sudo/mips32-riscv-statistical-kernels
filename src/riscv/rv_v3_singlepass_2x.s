# ==============================================================================
# RISC-V RV32F KERNEL V3: Single-Pass + 2x Loop Unrolling + Pointer Stride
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
    li      s3, 0x7fffffff
    lui     s4, 0x80000
    fcvt.s.w f2, zero               # Sum
    fmv.s   f10, f2                 # SumSq
    fmv.s   f14, f2                 # 0.0f

    mv      t0, s1
    andi    t5, s0, 1
    sub     t6, s0, t5
    slli    t6, t6, 2
    add     t1, s1, t6

rv3_loop:
    beq     t0, t1, rv3_rem
    lw      t3, 0(t0)
    lw      t4, 4(t0)

    bge     t3, s3, rv3_mn1
    mv      s3, t3
rv3_mn1:
    ble     t3, s4, rv3_mx1
    mv      s4, t3
rv3_mx1:
    bge     t4, s3, rv3_mn2
    mv      s3, t4
rv3_mn2:
    ble     t4, s4, rv3_mx2
    mv      s4, t4
rv3_mx2:
    fcvt.s.w f4, t3
    fcvt.s.w f5, t4
    fadd.s  f2, f2, f4
    fmul.s  f16, f4, f4
    fadd.s  f2, f2, f5
    fmul.s  f17, f5, f5
    fadd.s  f10, f10, f16
    fadd.s  f10, f10, f17

    addi    t0, t0, 8
    j       rv3_loop

rv3_rem:
    beqz    t5, rv3_fin
    lw      t3, 0(t0)
    bge     t3, s3, rv3_mnr
    mv      s3, t3
rv3_mnr:
    ble     t3, s4, rv3_mxr
    mv      s4, t3
rv3_mxr:
    fcvt.s.w f4, t3
    fadd.s  f2, f2, f4
    fmul.s  f16, f4, f4
    fadd.s  f10, f10, f16

rv3_fin:
    fcvt.s.w f6, s0
    fdiv.s  f8, f2, f6
    fdiv.s  f18, f10, f6
    fmul.s  f19, f8, f8
    fsub.s  f20, f18, f19
    flt.s   t2, f20, f14
    beqz    t2, rv3_ok
    fmv.s   f20, f14
rv3_ok:
    fsqrt.s f22, f20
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
