# ==============================================================================
# KERNEL V5: Numerically Stable Single-Pass 2x Unrolled (IEEE-754 Double)
# COURSE:    ECE 342 Computer Organization - Fall 2026
# SIMULATOR: QtSPIM / SPIM & MARS 4.5
#
# DESCRIPTION:
#   Addresses catastrophic cancellation in single-precision one-pass variance
#   (E[X^2] - Mean^2) on large-offset datasets by upgrading Coprocessor 1
#   accumulators to 64-bit IEEE-754 double precision (53-bit significand),
#   while preserving the exact single-pass 2x-unrolled memory & branch profile!
#
# DOUBLE REGISTER MAP (even-numbered register pairs):
#   $f2/$f3   : Sum (double)
#   $f4/$f5   : x_{2k} (double)
#   $f6/$f7   : double(N)
#   $f8/$f9   : Mean (double)
#   $f10/$f11 : Sum of squares (double)
#   $f14/$f15 : 0.0 (double constant)
#   $f16/$f17 : scratch / x_{2k+1} (double)
#   $f18/$f19 : scratch squared / E[X^2] (double)
#   $f20/$f21 : Variance (double)
#   $f22/$f23 : StdDev (double)
#   $f24/$f25 : scratch squared 2 (double)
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
    cvt.d.w $f2, $f2                # $f2/$f3 = 0.0 (double Sum)
    mov.d   $f10, $f2               # $f10/$f11 = 0.0 (double SumSq)
    mov.d   $f14, $f2               # $f14/$f15 = 0.0 constant

    move    $t0, $s1                # ptr = &array[0]
    andi    $t7, $s0, 1             # rem = N % 2
    sub     $t8, $s0, $t7           # main_count = N - (N % 2)
    sll     $t8, $t8, 2
    add     $t1, $s1, $t8           # main_end_ptr

v5_loop:
    beq     $t0, $t1, v5_rem
    lw      $t3, 0($t0)             # x_{2k}
    lw      $t4, 4($t0)             # x_{2k+1}

    bge     $t3, $s3, v5_skip_min1
    move    $s3, $t3
v5_skip_min1:
    ble     $t3, $s4, v5_skip_max1
    move    $s4, $t3
v5_skip_max1:

    bge     $t4, $s3, v5_skip_min2
    move    $s3, $t4
v5_skip_min2:
    ble     $t4, $s4, v5_skip_max2
    move    $s4, $t4
v5_skip_max2:

    # Double-precision conversion & interleaved accumulation
    mtc1    $t3, $f4
    mtc1    $t4, $f16
    cvt.d.w $f4, $f4                # $f4/$f5 = double(x_{2k})
    cvt.d.w $f16, $f16              # $f16/$f17 = double(x_{2k+1})
    add.d   $f2, $f2, $f4
    mul.d   $f18, $f4, $f4
    add.d   $f2, $f2, $f16
    mul.d   $f24, $f16, $f16
    add.d   $f10, $f10, $f18
    add.d   $f10, $f10, $f24

    addi    $t0, $t0, 8             # ptr += 8
    j       v5_loop

v5_rem:
    beqz    $t7, v5_finalize
    lw      $t3, 0($t0)

    bge     $t3, $s3, v5_skip_minr
    move    $s3, $t3
v5_skip_minr:
    ble     $t3, $s4, v5_skip_maxr
    move    $s4, $t3
v5_skip_maxr:
    mtc1    $t3, $f4
    cvt.d.w $f4, $f4
    add.d   $f2, $f2, $f4
    mul.d   $f18, $f4, $f4
    add.d   $f10, $f10, $f18

v5_finalize:
    mtc1    $s0, $f6
    cvt.d.w $f6, $f6                # double(N)
    div.d   $f8, $f2, $f6           # Mean = Sum / N
    div.d   $f18, $f10, $f6         # E[X^2]
    mul.d   $f24, $f8, $f8          # Mean^2
    sub.d   $f20, $f18, $f24        # Var = E[X^2] - Mean^2

    c.lt.d  $f20, $f14
    bc1f    v5_var_ok
    mov.d   $f20, $f14
v5_var_ok:
    sqrt.d  $f22, $f20              # StdDev = sqrt(Var)
kernel_end:

# ------------------------------------------------------------------------------
# OUTPUT PRINTING (syscall 3 prints 64-bit double from $f12/$f13)
# ------------------------------------------------------------------------------
    li      $v0, 4
    la      $a0, lbl_sum
    syscall
    li      $v0, 3
    mov.d   $f12, $f2
    syscall

    li      $v0, 4
    la      $a0, lbl_avg
    syscall
    li      $v0, 3
    mov.d   $f12, $f8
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
    li      $v0, 3
    mov.d   $f12, $f20
    syscall

    li      $v0, 4
    la      $a0, lbl_std
    syscall
    li      $v0, 3
    mov.d   $f12, $f22
    syscall

    li      $v0, 4
    la      $a0, newline
    syscall

    li      $v0, 10
    syscall
