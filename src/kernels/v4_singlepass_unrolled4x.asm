# ==============================================================================
# KERNEL V4: Single-Pass + 4x Loop Unrolling + Pointer Stride (float)
# COURSE:    ECE 342 Computer Organization - Fall 2026
# SIMULATOR: QtSPIM / SPIM & MARS 4.5
#
# DESCRIPTION:
#   Extends single-pass unrolling to factor 4x (16-byte stride: 0, 4, 8, 12($t0))
#   plus a compact scalar epilogue loop for N % 4 elements.
#   Used to quantify diminishing returns of aggressive unrolling vs. static code
#   size growth and register pressure.
# ==============================================================================

.data
N:          .word 5
array:      .word 10, 20, 30, 40, 50

lbl_sum:    .asciiz "SUM: "
lbl_avg:    .asciiz "\nAVG: "
lbl_min:    .asciiz "\nMIN: "
lbl_max:    .asciiz "\nMAX: "
lbl_var:    .asciiz "\nVAR: "
lbl_std:    .asciiz "\nSTD: "
newline:    .asciiz "\n"

.text
.globl main
.globl kernel_start
.globl kernel_end

main:
    lw      $s0, N
    la      $s1, array

# ------------------------------------------------------------------------------
# PURE COMPUTATIONAL KERNEL (PROFILED REGION)
# ------------------------------------------------------------------------------
kernel_start:
    blez    $s0, kernel_end         # Safety guard for N <= 0
    li      $s3, 0x7fffffff         # Min = INT_MAX
    lui     $s4, 0x8000             # Max = INT_MIN
    mtc1    $zero, $f2
    cvt.s.w $f2, $f2                # $f2 = 0.0f (Sum)
    mov.s   $f10, $f2               # $f10 = 0.0f (SumSq)
    mov.s   $f14, $f2               # $f14 = 0.0f constant

    move    $t0, $s1                # ptr = &array[0]
    andi    $t7, $s0, 3             # rem = N % 4
    sub     $t8, $s0, $t7           # main_count = N - (N % 4)
    sll     $t8, $t8, 2
    add     $t1, $s1, $t8           # main_end_ptr
    sll     $t9, $s0, 2
    add     $t2, $s1, $t9           # full_end_ptr = &array[N]

v4_loop:
    beq     $t0, $t1, v4_rem_loop
    lw      $t3, 0($t0)             # x_{4k}
    lw      $t4, 4($t0)             # x_{4k+1}
    lw      $t5, 8($t0)             # x_{4k+2}
    lw      $t6, 12($t0)            # x_{4k+3}

    # Element 0 Min/Max
    bge     $t3, $s3, v4_smin0
    move    $s3, $t3
v4_smin0:
    ble     $t3, $s4, v4_smax0
    move    $s4, $t3
v4_smax0:

    # Element 1 Min/Max
    bge     $t4, $s3, v4_smin1
    move    $s3, $t4
v4_smin1:
    ble     $t4, $s4, v4_smax1
    move    $s4, $t4
v4_smax1:

    # Element 2 Min/Max
    bge     $t5, $s3, v4_smin2
    move    $s3, $t5
v4_smin2:
    ble     $t5, $s4, v4_smax2
    move    $s4, $t5
v4_smax2:

    # Element 3 Min/Max
    bge     $t6, $s3, v4_smin3
    move    $s3, $t6
v4_smin3:
    ble     $t6, $s4, v4_smax3
    move    $s4, $t6
v4_smax3:

    # Batched FP transfers, conversions, and sum/sum-of-squares accumulation
    mtc1    $t3, $f4
    mtc1    $t4, $f5
    mtc1    $t5, $f7
    mtc1    $t6, $f9
    cvt.s.w $f4, $f4
    cvt.s.w $f5, $f5
    cvt.s.w $f7, $f7
    cvt.s.w $f9, $f9

    add.s   $f2, $f2, $f4
    mul.s   $f16, $f4, $f4
    add.s   $f2, $f2, $f5
    mul.s   $f17, $f5, $f5
    add.s   $f2, $f2, $f7
    mul.s   $f18, $f7, $f7
    add.s   $f2, $f2, $f9
    mul.s   $f19, $f9, $f9

    add.s   $f10, $f10, $f16
    add.s   $f10, $f10, $f17
    add.s   $f10, $f10, $f18
    add.s   $f10, $f10, $f19

    addi    $t0, $t0, 16            # ptr += 16
    j       v4_loop

v4_rem_loop:
    beq     $t0, $t2, v4_finalize
    lw      $t3, 0($t0)

    bge     $t3, $s3, v4_sminr
    move    $s3, $t3
v4_sminr:
    ble     $t3, $s4, v4_smaxr
    move    $s4, $t3
v4_smaxr:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    add.s   $f2, $f2, $f4
    mul.s   $f16, $f4, $f4
    add.s   $f10, $f10, $f16

    addi    $t0, $t0, 4
    j       v4_rem_loop

v4_finalize:
    mtc1    $s0, $f6
    cvt.s.w $f6, $f6
    div.s   $f8, $f2, $f6           # Mean = Sum / N
    div.s   $f18, $f10, $f6         # E[X^2]
    mul.s   $f19, $f8, $f8          # Mean^2
    sub.s   $f20, $f18, $f19        # Var = E[X^2] - Mean^2

    c.lt.s  $f20, $f14
    bc1f    v4_var_ok
    mov.s   $f20, $f14
v4_var_ok:
    sqrt.s  $f22, $f20
kernel_end:

# ------------------------------------------------------------------------------
# OUTPUT PRINTING
# ------------------------------------------------------------------------------
    li      $v0, 4
    la      $a0, lbl_sum
    syscall
    li      $v0, 2
    mov.s   $f12, $f2
    syscall

    li      $v0, 4
    la      $a0, lbl_avg
    syscall
    li      $v0, 2
    mov.s   $f12, $f8
    syscall

    li      $v0, 4
    la      $a0, lbl_min
    syscall
    li      $v0, 1
    move    $a0, $s3
    syscall

    li      $v0, 4
    la      $a0, lbl_max
    syscall
    li      $v0, 1
    move    $a0, $s4
    syscall

    li      $v0, 4
    la      $a0, lbl_var
    syscall
    li      $v0, 2
    mov.s   $f12, $f20
    syscall

    li      $v0, 4
    la      $a0, lbl_std
    syscall
    li      $v0, 2
    mov.s   $f12, $f22
    syscall

    li      $v0, 4
    la      $a0, newline
    syscall

    li      $v0, 10
    syscall
