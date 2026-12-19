# ==============================================================================
# KERNEL V0: Baseline Two-Pass Statistical Kernel (Indexed Addressing)
# COURSE:    ECE 342 Computer Organization - Fall 2026
# SIMULATOR: QtSPIM / SPIM & MARS 4.5
#
# DESCRIPTION:
#   Standard textbook two-pass implementation over a 32-bit signed integer array:
#   - Pass 1: Computes Sum (IEEE-754 single-precision), Min, and Max using
#             indexed addressing (sll + add + lw), then computes Mean.
#   - Pass 2: Re-traverses memory to compute Population Variance
#             Var = (1/N) * sum((x_i - Mean)^2) and StdDev = sqrt(Var).
#
# REGISTER MAP (inside kernel_start .. kernel_end):
#   $s0 : Array length N
#   $s1 : Base address of array
#   $s3 : Minimum value (int32)
#   $s4 : Maximum value (int32)
#   $f2 : Sum (float)
#   $f6 : float(N)
#   $f8 : Mean / Average (float)
#   $f10: Sum of squared deviations (float)
#   $f20: Population Variance (float)
#   $f22: Standard Deviation (float)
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
    lw      $s0, N                  # $s0 = N
    la      $s1, array              # $s1 = &array[0]

# ------------------------------------------------------------------------------
# PURE COMPUTATIONAL KERNEL (PROFILED REGION)
# ------------------------------------------------------------------------------
kernel_start:
    blez    $s0, kernel_end         # Safety guard for N <= 0
    # Initialize Min = INT_MAX, Max = INT_MIN, Sum = 0.0f
    li      $s3, 0x7fffffff         # Min = +2147483647
    lui     $s4, 0x8000             # Max = -2147483648
    mtc1    $zero, $f2
    cvt.s.w $f2, $f2                # $f2 = 0.0f (Sum)

    # --- PASS 1: Sum, Min, Max (indexed addressing) ---
    li      $t0, 0                  # i = 0
v0_pass1_loop:
    beq     $t0, $s0, v0_pass1_done
    sll     $t1, $t0, 2             # offset = i * 4
    add     $t2, $s1, $t1           # addr = &array[i]
    lw      $t3, 0($t2)             # x_i = array[i]

    bge     $t3, $s3, v0_skip_min
    move    $s3, $t3                # Min = x_i
v0_skip_min:
    ble     $t3, $s4, v0_skip_max
    move    $s4, $t3                # Max = x_i
v0_skip_max:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4                # $f4 = float(x_i)
    add.s   $f2, $f2, $f4           # Sum += float(x_i)

    addi    $t0, $t0, 1             # i++
    j       v0_pass1_loop

v0_pass1_done:
    mtc1    $s0, $f6
    cvt.s.w $f6, $f6                # $f6 = float(N)
    div.s   $f8, $f2, $f6           # Mean = Sum / N

    # --- PASS 2: Population Variance (second full array traversal) ---
    li      $t0, 0                  # i = 0
    mtc1    $zero, $f10
    cvt.s.w $f10, $f10              # $f10 = 0.0f (Sum of squared diffs)

v0_pass2_loop:
    beq     $t0, $s0, v0_pass2_done
    sll     $t1, $t0, 2             # offset = i * 4
    add     $t2, $s1, $t1           # addr = &array[i]
    lw      $t3, 0($t2)             # x_i = array[i]

    mtc1    $t3, $f4
    cvt.s.w $f4, $f4                # $f4 = float(x_i)
    sub.s   $f16, $f4, $f8          # d = x_i - Mean
    mul.s   $f16, $f16, $f16        # d^2
    add.s   $f10, $f10, $f16        # SSD += d^2

    addi    $t0, $t0, 1             # i++
    j       v0_pass2_loop

v0_pass2_done:
    div.s   $f20, $f10, $f6         # Variance = SSD / N
    sqrt.s  $f22, $f20              # StdDev = sqrt(Variance)
kernel_end:

# ------------------------------------------------------------------------------
# OUTPUT PRINTING (OUTSIDE PROFILED KERNEL REGION)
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
