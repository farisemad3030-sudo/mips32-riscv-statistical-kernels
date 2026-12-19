# ==============================================================================
# KERNEL V3: Single-Pass + 2x Loop Unrolling + Pointer Stride (float)
# COURSE:    ECE 342 Computer Organization - Fall 2026
# SIMULATOR: QtSPIM / SPIM & MARS 4.5
#
# DESCRIPTION:
#   Combines single-pass algebraic traversal (Var = E[X^2] - Mean^2),
#   2x loop unrolling (dual loads at 0($t0) and 4($t0)), and strength-reduced
#   pointer arithmetic (ptr += 8) with an odd-N remainder epilogue.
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
    andi    $t7, $s0, 1             # rem = N % 2
    sub     $t8, $s0, $t7           # main_count = N - (N % 2)
    sll     $t8, $t8, 2             # main_bytes = main_count * 4
    add     $t1, $s1, $t8           # main_end_ptr

v3_loop:
    beq     $t0, $t1, v3_rem
    lw      $t3, 0($t0)             # x_{2k}
    lw      $t4, 4($t0)             # x_{2k+1}

    # Min / Max for x_{2k}
    bge     $t3, $s3, v3_skip_min1
    move    $s3, $t3
v3_skip_min1:
    ble     $t3, $s4, v3_skip_max1
    move    $s4, $t3
v3_skip_max1:

    # Min / Max for x_{2k+1}
    bge     $t4, $s3, v3_skip_min2
    move    $s3, $t4
v3_skip_min2:
    ble     $t4, $s4, v3_skip_max2
    move    $s4, $t4
v3_skip_max2:

    # Interleaved FP conversions and accumulations (hides FP latency)
    mtc1    $t3, $f4
    mtc1    $t4, $f5
    cvt.s.w $f4, $f4
    cvt.s.w $f5, $f5
    add.s   $f2, $f2, $f4
    mul.s   $f16, $f4, $f4
    add.s   $f2, $f2, $f5
    mul.s   $f17, $f5, $f5
    add.s   $f10, $f10, $f16
    add.s   $f10, $f10, $f17

    addi    $t0, $t0, 8             # ptr += 8
    j       v3_loop

v3_rem:
    beqz    $t7, v3_finalize
    lw      $t3, 0($t0)

    bge     $t3, $s3, v3_skip_minr
    move    $s3, $t3
v3_skip_minr:
    ble     $t3, $s4, v3_skip_maxr
    move    $s4, $t3
v3_skip_maxr:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    add.s   $f2, $f2, $f4
    mul.s   $f16, $f4, $f4
    add.s   $f10, $f10, $f16

v3_finalize:
    mtc1    $s0, $f6
    cvt.s.w $f6, $f6
    div.s   $f8, $f2, $f6           # Mean = Sum / N
    div.s   $f18, $f10, $f6         # E[X^2]
    mul.s   $f19, $f8, $f8          # Mean^2
    sub.s   $f20, $f18, $f19        # Var = E[X^2] - Mean^2

    c.lt.s  $f20, $f14
    bc1f    v3_var_ok
    mov.s   $f20, $f14
v3_var_ok:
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
