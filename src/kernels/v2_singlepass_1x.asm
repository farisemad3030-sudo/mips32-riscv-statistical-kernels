# ==============================================================================
# KERNEL V2: True Single-Pass Statistical Kernel (1x, Pointer-Increment)
# COURSE:    ECE 342 Computer Organization - Fall 2026
# SIMULATOR: QtSPIM / SPIM & MARS 4.5
#
# DESCRIPTION:
#   Eliminates the second memory traversal entirely using the algebraic identity:
#       Var = (1/N) * sum(x_i^2) - Mean^2
#   Also replaces indexed addressing (sll + add) with strength-reduced pointer
#   incrementing (ptr += 4 up to end_ptr), cutting array loads (lw) by 50%.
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
    cvt.s.w $f2, $f2                # $f2 = 0.0f (Sum of x_i)
    mov.s   $f10, $f2               # $f10 = 0.0f (Sum of x_i^2)
    mov.s   $f14, $f2               # $f14 = 0.0f constant for non-neg guard

    move    $t0, $s1                # ptr = &array[0]
    sll     $t1, $s0, 2             # byte_len = N * 4
    add     $t1, $s1, $t1           # end_ptr = &array[N]

v2_loop:
    beq     $t0, $t1, v2_finalize
    lw      $t3, 0($t0)             # SINGLE memory load per element

    bge     $t3, $s3, v2_skip_min
    move    $s3, $t3
v2_skip_min:
    ble     $t3, $s4, v2_skip_max
    move    $s4, $t3
v2_skip_max:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4                # $f4 = float(x_i)
    add.s   $f2, $f2, $f4           # Sum += x_i
    mul.s   $f16, $f4, $f4          # x_i^2
    add.s   $f10, $f10, $f16        # SumSq += x_i^2

    addi    $t0, $t0, 4             # ptr += 4
    j       v2_loop

v2_finalize:
    mtc1    $s0, $f6
    cvt.s.w $f6, $f6                # $f6 = float(N)
    div.s   $f8, $f2, $f6           # Mean = Sum / N
    div.s   $f18, $f10, $f6         # E[X^2] = SumSq / N
    mul.s   $f19, $f8, $f8          # (E[X])^2 = Mean^2
    sub.s   $f20, $f18, $f19        # Var = E[X^2] - Mean^2

    # Clamp tiny negative FP rounding error to 0.0f before sqrt.s
    c.lt.s  $f20, $f14
    bc1f    v2_var_ok
    mov.s   $f20, $f14
v2_var_ok:
    sqrt.s  $f22, $f20              # StdDev = sqrt(Var)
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
