# ==============================================================================
# KERNEL V6: Welford's Single-Pass Online Variance Kernel (IEEE-754 float)
# COURSE:    ECE 342 Computer Organization - Fall 2026
# SIMULATOR: QtSPIM / SPIM & MARS 4.5
#
# DESCRIPTION:
#   Implements Welford's classic 1962 numerically stable single-pass recurrence:
#       k     = k + 1
#       delta = x_i - mean
#       mean  = mean + delta / k
#       M2    = M2 + delta * (x_i - mean)
#   Eliminates the second memory pass (N lw loads) and avoids catastrophic
#   cancellation even in 32-bit float, at the cost of N floating-point divisions
#   (div.s) inside the hot loop. Included to benchmark against V5 (double-
#   precision algebraic single-pass).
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
    cvt.s.w $f2, $f2                # $f2  = 0.0f (Sum)
    mov.s   $f8, $f2                # $f8  = 0.0f (Running Mean)
    mov.s   $f10, $f2               # $f10 = 0.0f (M2 accumulator)
    li      $t5, 1
    mtc1    $t5, $f14
    cvt.s.w $f14, $f14              # $f14 = 1.0f constant
    mov.s   $f15, $f2               # $f15 = k = 0.0f (float element counter)

    move    $t0, $s1                # ptr = &array[0]
    sll     $t1, $s0, 2
    add     $t1, $s1, $t1           # end_ptr = &array[N]

v6_loop:
    beq     $t0, $t1, v6_finalize
    lw      $t3, 0($t0)             # SINGLE memory load per element

    bge     $t3, $s3, v6_skip_min
    move    $s3, $t3
v6_skip_min:
    ble     $t3, $s4, v6_skip_max
    move    $s4, $t3
v6_skip_max:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4                # $f4 = float(x_i)
    add.s   $f2, $f2, $f4           # Sum += x_i

    add.s   $f15, $f15, $f14        # k += 1.0f
    sub.s   $f16, $f4, $f8          # delta = x_i - mean
    div.s   $f17, $f16, $f15        # delta / k  (expensive per-element div.s!)
    add.s   $f8, $f8, $f17          # mean += delta / k
    sub.s   $f18, $f4, $f8          # delta2 = x_i - new_mean
    mul.s   $f19, $f16, $f18        # delta * delta2
    add.s   $f10, $f10, $f19        # M2 += delta * delta2

    addi    $t0, $t0, 4             # ptr += 4
    j       v6_loop

v6_finalize:
    div.s   $f20, $f10, $f15        # Population Variance = M2 / N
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
