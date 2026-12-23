# V1: Two-pass 2x unrolled statistical kernel (MIPS32, IEEE-754 float)
# Unrolls both passes by 2x with a scalar remainder epilogue for odd N.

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

kernel_start:
    blez    $s0, kernel_end  # Safety guard for N <= 0
    li      $s3, 0x7fffffff  # Min = INT_MAX
    lui     $s4, 0x8000  # Max = INT_MIN
    mtc1    $zero, $f2
    cvt.s.w $f2, $f2  # Sum = 0.0f

    srl     $t9, $s0, 1
    andi    $t7, $s0, 1

    li      $t0, 0
v1_p1_loop:
    beq     $t0, $t9, v1_p1_rem
    sll     $t1, $t0, 3
    add     $t2, $s1, $t1
    lw      $t3, 0($t2)
    lw      $t4, 4($t2)

    bge     $t3, $s3, v1_skip_min1
    move    $s3, $t3
v1_skip_min1:
    ble     $t3, $s4, v1_skip_max1
    move    $s4, $t3
v1_skip_max1:

    bge     $t4, $s3, v1_skip_min2
    move    $s3, $t4
v1_skip_min2:
    ble     $t4, $s4, v1_skip_max2
    move    $s4, $t4
v1_skip_max2:

    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    mtc1    $t4, $f5
    cvt.s.w $f5, $f5
    add.s   $f2, $f2, $f4
    add.s   $f2, $f2, $f5

    addi    $t0, $t0, 1
    j       v1_p1_loop

v1_p1_rem:
    beqz    $t7, v1_p1_done
    sll     $t1, $t9, 3
    add     $t2, $s1, $t1
    lw      $t3, 0($t2)

    bge     $t3, $s3, v1_skip_minr
    move    $s3, $t3
v1_skip_minr:
    ble     $t3, $s4, v1_skip_maxr
    move    $s4, $t3
v1_skip_maxr:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    add.s   $f2, $f2, $f4

v1_p1_done:
    mtc1    $s0, $f6
    cvt.s.w $f6, $f6
    div.s   $f8, $f2, $f6  # Mean = Sum / N

    li      $t0, 0
    mtc1    $zero, $f10
    cvt.s.w $f10, $f10

v1_p2_loop:
    beq     $t0, $t9, v1_p2_rem
    sll     $t1, $t0, 3
    add     $t2, $s1, $t1
    lw      $t3, 0($t2)
    lw      $t4, 4($t2)

    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    sub.s   $f16, $f4, $f8
    mul.s   $f16, $f16, $f16
    add.s   $f10, $f10, $f16

    mtc1    $t4, $f5
    cvt.s.w $f5, $f5
    sub.s   $f17, $f5, $f8
    mul.s   $f17, $f17, $f17
    add.s   $f10, $f10, $f17

    addi    $t0, $t0, 1
    j       v1_p2_loop

v1_p2_rem:
    beqz    $t7, v1_p2_done
    sll     $t1, $t9, 3
    add     $t2, $s1, $t1
    lw      $t3, 0($t2)

    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    sub.s   $f16, $f4, $f8
    mul.s   $f16, $f16, $f16
    add.s   $f10, $f10, $f16

v1_p2_done:
    div.s   $f20, $f10, $f6  # Variance
    sqrt.s  $f22, $f20  # StdDev
kernel_end:

# OUTPUT PRINTING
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
