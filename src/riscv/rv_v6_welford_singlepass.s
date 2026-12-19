# ==============================================================================
# RISC-V RV32F KERNEL V6: Welford's Single-Pass Online Variance (float)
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
    fmv.s   f8, f2                  # Running Mean
    fmv.s   f10, f2                 # M2
    li      t5, 1
    fcvt.s.w f14, t5                # 1.0f
    fmv.s   f15, f2                 # k = 0.0f

    mv      t0, s1
    slli    t1, s0, 2
    add     t1, s1, t1

rv6_loop:
    beq     t0, t1, rv6_fin
    lw      t3, 0(t0)
    bge     t3, s3, rv6_mn
    mv      s3, t3
rv6_mn:
    ble     t3, s4, rv6_mx
    mv      s4, t3
rv6_mx:
    fcvt.s.w f4, t3
    fadd.s  f2, f2, f4
    fadd.s  f15, f15, f14
    fsub.s  f16, f4, f8
    fdiv.s  f17, f16, f15
    fadd.s  f8, f8, f17
    fsub.s  f18, f4, f8
    fmadd.s f10, f16, f18, f10      # Fused: M2 += delta * delta2
    addi    t0, t0, 4
    j       rv6_loop

rv6_fin:
    fdiv.s  f20, f10, f15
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
