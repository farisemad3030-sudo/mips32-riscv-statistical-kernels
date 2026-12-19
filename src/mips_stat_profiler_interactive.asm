# ==============================================================================
# PROJECT:   Software Optimization and Dynamic Instruction Profiling for
#            MIPS32 Statistical Kernels (Interactive QtSPIM / MARS 4.5 Demo)
# COURSE:    ECE 342 Computer Organization - Fall 2026
# INSTRUCTOR: Dr. Zainab Hassan Hassan
# SIMULATOR: QtSPIM / SPIM & MARS 4.5
#
# DESCRIPTION:
#   Interactive console driver demonstrating and cross-verifying all seven
#   MIPS32 statistical kernels (Sum, Mean, Min, Max, Population Variance,
#   Standard Deviation) on user-supplied integer arrays (1 <= N <= 50):
#     Mode 0 : Run & Verify ALL 7 Kernels Sequentially
#     Mode 1 : V0 - Baseline Two-Pass (Indexed Addressing, float)
#     Mode 2 : V1 - Two-Pass + 2x Loop Unrolling (Indexed, float)
#     Mode 3 : V2 - True Single-Pass 1x (Pointer-Increment, float)
#     Mode 4 : V3 - Single-Pass + 2x Loop Unrolling (Pointer, float)
#     Mode 5 : V4 - Single-Pass + 4x Loop Unrolling (Pointer, float)
#     Mode 6 : V5 - Single-Pass + 2x Unrolled (IEEE-754 double)
#     Mode 7 : V6 - Welford's Single-Pass Online Variance (float)
#
# CALLING CONVENTION (Integer Callee-Saved Leaf Subroutines + FP Contract):
#   Inputs : $a0 = N, $a1 = &array[0]
#   Outputs: $v0 = Min (int32), $v1 = Max (int32)
#            $f2 = Sum, $f8 = Mean, $f20 = Variance, $f22 = StdDev
#            (even register pairs in V5 for IEEE-754 double; $f24 scratch in V5)
#   Integer callee-saved registers ($s0-$s7, $sp, $fp, $ra) are NEVER modified.
# ==============================================================================

.data
array:          .space  200                     # Up to 50 x 32-bit integers
banner:         .asciiz "\n==============================================================\n  MIPS32 Statistical Kernel Optimization Suite (ECE 342)\n==============================================================\n"
prompt_n:       .asciiz "Enter number of elements N (1-50): "
prompt_int:     .asciiz "Enter integer: "
err_n:          .asciiz "Invalid size! Please enter N between 1 and 50.\n"
menu_mode:      .asciiz "\nSelect Kernel Mode:\n  0 = Run & Compare ALL 7 Kernels\n  1 = V0: Baseline Two-Pass (Indexed, float)\n  2 = V1: Two-Pass + 2x Unrolled (float)\n  3 = V2: Single-Pass 1x Pointer-Increment (float)\n  4 = V3: Single-Pass + 2x Unrolled (float)\n  5 = V4: Single-Pass + 4x Unrolled (float)\n  6 = V5: Single-Pass + 2x Unrolled (IEEE-754 double)\n  7 = V6: Welford's Single-Pass Online Variance (float)\nChoice (0-7): "
err_mode:       .asciiz "Invalid choice! Enter a number from 0 to 7.\n"

msg_arr:        .asciiz "\nInput Array: [ "
msg_comma:      .asciiz ", "
msg_close:      .asciiz " ]\n"

hdr_v0:         .asciiz "\n--- [V0] Baseline Two-Pass (Indexed, float) ---"
hdr_v1:         .asciiz "\n--- [V1] Two-Pass + 2x Loop Unrolled (float) ---"
hdr_v2:         .asciiz "\n--- [V2] Single-Pass 1x Pointer-Increment (float) ---"
hdr_v3:         .asciiz "\n--- [V3] Single-Pass + 2x Loop Unrolled (float) ---"
hdr_v4:         .asciiz "\n--- [V4] Single-Pass + 4x Loop Unrolled (float) ---"
hdr_v5:         .asciiz "\n--- [V5] Single-Pass + 2x Unrolled (IEEE-754 double) ---"
hdr_v6:         .asciiz "\n--- [V6] Welford's Single-Pass Online Variance (float) ---"

lbl_sum:        .asciiz "\n  Sum                : "
lbl_avg:        .asciiz "\n  Mean (Average)     : "
lbl_min:        .asciiz "\n  Minimum            : "
lbl_max:        .asciiz "\n  Maximum            : "
lbl_var:        .asciiz "\n  Population Variance: "
lbl_std:        .asciiz "\n  Standard Deviation : "
newline:        .asciiz "\n"
msg_done:       .asciiz "\nAll selected kernel executions completed.\n"

.text
.globl main

main:
    li      $v0, 4
    la      $a0, banner
    syscall

# ------------------------------------------------------------------------------
# STEP 1: READ & VALIDATE ARRAY SIZE N (1..50)
# ------------------------------------------------------------------------------
read_n:
    li      $v0, 4
    la      $a0, prompt_n
    syscall

    li      $v0, 5
    syscall
    move    $s0, $v0                # $s0 = N

    blez    $s0, bad_n
    li      $t0, 50
    bgt     $s0, $t0, bad_n
    j       read_elements

bad_n:
    li      $v0, 4
    la      $a0, err_n
    syscall
    j       read_n

read_elements:
    la      $s1, array              # $s1 = base pointer
    move    $t0, $s1
    sll     $t1, $s0, 2
    add     $t1, $s1, $t1           # $t1 = end pointer

input_loop:
    beq     $t0, $t1, print_array
    li      $v0, 4
    la      $a0, prompt_int
    syscall

    li      $v0, 5
    syscall
    sw      $v0, 0($t0)
    addi    $t0, $t0, 4
    j       input_loop

print_array:
    li      $v0, 4
    la      $a0, msg_arr
    syscall

    li      $t0, 0
print_arr_loop:
    sll     $t1, $t0, 2
    add     $t2, $s1, $t1
    lw      $a0, 0($t2)
    li      $v0, 1
    syscall

    addi    $t0, $t0, 1
    beq     $t0, $s0, print_arr_done
    li      $v0, 4
    la      $a0, msg_comma
    syscall
    j       print_arr_loop

print_arr_done:
    li      $v0, 4
    la      $a0, msg_close
    syscall

# ------------------------------------------------------------------------------
# STEP 2: SELECT KERNEL MODE (0..7)
# ------------------------------------------------------------------------------
select_mode:
    li      $v0, 4
    la      $a0, menu_mode
    syscall

    li      $v0, 5
    syscall
    move    $s2, $v0                # $s2 = Mode

    bltz    $s2, bad_mode
    li      $t0, 7
    bgt     $s2, $t0, bad_mode
    j       dispatch_mode

bad_mode:
    li      $v0, 4
    la      $a0, err_mode
    syscall
    j       select_mode

dispatch_mode:
    beq     $s2, $zero, run_all_modes
    li      $t0, 1
    beq     $s2, $t0, do_v0
    li      $t0, 2
    beq     $s2, $t0, do_v1
    li      $t0, 3
    beq     $s2, $t0, do_v2
    li      $t0, 4
    beq     $s2, $t0, do_v3
    li      $t0, 5
    beq     $s2, $t0, do_v4
    li      $t0, 6
    beq     $s2, $t0, do_v5
    j       do_v6

run_all_modes:
    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v0
    la      $a0, hdr_v0
    move    $a1, $v0
    move    $a2, $v1
    jal     print_float_results

    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v1
    la      $a0, hdr_v1
    move    $a1, $v0
    move    $a2, $v1
    jal     print_float_results

    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v2
    la      $a0, hdr_v2
    move    $a1, $v0
    move    $a2, $v1
    jal     print_float_results

    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v3
    la      $a0, hdr_v3
    move    $a1, $v0
    move    $a2, $v1
    jal     print_float_results

    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v4
    la      $a0, hdr_v4
    move    $a1, $v0
    move    $a2, $v1
    jal     print_float_results

    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v5
    la      $a0, hdr_v5
    move    $a1, $v0
    move    $a2, $v1
    jal     print_double_results

    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v6
    la      $a0, hdr_v6
    move    $a1, $v0
    move    $a2, $v1
    jal     print_float_results
    j       exit_program

do_v0:
    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v0
    la      $a0, hdr_v0
    move    $a1, $v0
    move    $a2, $v1
    jal     print_float_results
    j       exit_program

do_v1:
    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v1
    la      $a0, hdr_v1
    move    $a1, $v0
    move    $a2, $v1
    jal     print_float_results
    j       exit_program

do_v2:
    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v2
    la      $a0, hdr_v2
    move    $a1, $v0
    move    $a2, $v1
    jal     print_float_results
    j       exit_program

do_v3:
    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v3
    la      $a0, hdr_v3
    move    $a1, $v0
    move    $a2, $v1
    jal     print_float_results
    j       exit_program

do_v4:
    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v4
    la      $a0, hdr_v4
    move    $a1, $v0
    move    $a2, $v1
    jal     print_float_results
    j       exit_program

do_v5:
    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v5
    la      $a0, hdr_v5
    move    $a1, $v0
    move    $a2, $v1
    jal     print_double_results
    j       exit_program

do_v6:
    move    $a0, $s0
    move    $a1, $s1
    jal     kernel_v6
    la      $a0, hdr_v6
    move    $a1, $v0
    move    $a2, $v1
    jal     print_float_results
    j       exit_program

exit_program:
    li      $v0, 4
    la      $a0, msg_done
    syscall
    li      $v0, 10
    syscall

# ==============================================================================
# INTEGER CALLEE-SAVED LEAF KERNEL SUBROUTINES ($s0-$s7 strictly untouched)
# Inputs : $a0 = N, $a1 = &array[0]
# Outputs: $v0 = Min, $v1 = Max, $f2 = Sum, $f8 = Mean, $f20 = Var, $f22 = StdDev
# Callee-saved registers ($s0-$s7) are strictly untouched.
# ==============================================================================

# --- V0: Baseline Two-Pass ---
kernel_v0:
    blez    $a0, kv0_ret
    li      $v0, 0x7fffffff         # Min
    lui     $v1, 0x8000             # Max
    mtc1    $zero, $f2
    cvt.s.w $f2, $f2

    li      $t0, 0
kv0_p1:
    beq     $t0, $a0, kv0_p1_done
    sll     $t1, $t0, 2
    add     $t2, $a1, $t1
    lw      $t3, 0($t2)
    bge     $t3, $v0, kv0_smin
    move    $v0, $t3
kv0_smin:
    ble     $t3, $v1, kv0_smax
    move    $v1, $t3
kv0_smax:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    add.s   $f2, $f2, $f4
    addi    $t0, $t0, 1
    j       kv0_p1
kv0_p1_done:
    mtc1    $a0, $f6
    cvt.s.w $f6, $f6
    div.s   $f8, $f2, $f6

    li      $t0, 0
    mtc1    $zero, $f10
    cvt.s.w $f10, $f10
kv0_p2:
    beq     $t0, $a0, kv0_p2_done
    sll     $t1, $t0, 2
    add     $t2, $a1, $t1
    lw      $t3, 0($t2)
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    sub.s   $f16, $f4, $f8
    mul.s   $f16, $f16, $f16
    add.s   $f10, $f10, $f16
    addi    $t0, $t0, 1
    j       kv0_p2
kv0_p2_done:
    div.s   $f20, $f10, $f6
    sqrt.s  $f22, $f20
kv0_ret:
    jr      $ra

# --- V1: Two-Pass + 2x Loop Unrolling ---
kernel_v1:
    blez    $a0, kv1_ret
    li      $v0, 0x7fffffff
    lui     $v1, 0x8000
    mtc1    $zero, $f2
    cvt.s.w $f2, $f2
    srl     $t9, $a0, 1
    andi    $t7, $a0, 1

    li      $t0, 0
kv1_p1:
    beq     $t0, $t9, kv1_p1_rem
    sll     $t1, $t0, 3
    add     $t2, $a1, $t1
    lw      $t3, 0($t2)
    lw      $t4, 4($t2)
    bge     $t3, $v0, kv1_smin1
    move    $v0, $t3
kv1_smin1:
    ble     $t3, $v1, kv1_smax1
    move    $v1, $t3
kv1_smax1:
    bge     $t4, $v0, kv1_smin2
    move    $v0, $t4
kv1_smin2:
    ble     $t4, $v1, kv1_smax2
    move    $v1, $t4
kv1_smax2:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    mtc1    $t4, $f5
    cvt.s.w $f5, $f5
    add.s   $f2, $f2, $f4
    add.s   $f2, $f2, $f5
    addi    $t0, $t0, 1
    j       kv1_p1
kv1_p1_rem:
    beqz    $t7, kv1_p1_done
    sll     $t1, $t9, 3
    add     $t2, $a1, $t1
    lw      $t3, 0($t2)
    bge     $t3, $v0, kv1_sminr
    move    $v0, $t3
kv1_sminr:
    ble     $t3, $v1, kv1_smaxr
    move    $v1, $t3
kv1_smaxr:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    add.s   $f2, $f2, $f4
kv1_p1_done:
    mtc1    $a0, $f6
    cvt.s.w $f6, $f6
    div.s   $f8, $f2, $f6

    li      $t0, 0
    mtc1    $zero, $f10
    cvt.s.w $f10, $f10
kv1_p2:
    beq     $t0, $t9, kv1_p2_rem
    sll     $t1, $t0, 3
    add     $t2, $a1, $t1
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
    j       kv1_p2
kv1_p2_rem:
    beqz    $t7, kv1_p2_done
    sll     $t1, $t9, 3
    add     $t2, $a1, $t1
    lw      $t3, 0($t2)
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    sub.s   $f16, $f4, $f8
    mul.s   $f16, $f16, $f16
    add.s   $f10, $f10, $f16
kv1_p2_done:
    div.s   $f20, $f10, $f6
    sqrt.s  $f22, $f20
kv1_ret:
    jr      $ra

# --- V2: Single-Pass 1x Pointer-Increment ---
kernel_v2:
    blez    $a0, kv2_ret
    li      $v0, 0x7fffffff
    lui     $v1, 0x8000
    mtc1    $zero, $f2
    cvt.s.w $f2, $f2
    mov.s   $f10, $f2
    mov.s   $f14, $f2
    move    $t0, $a1
    sll     $t1, $a0, 2
    add     $t1, $a1, $t1
kv2_loop:
    beq     $t0, $t1, kv2_fin
    lw      $t3, 0($t0)
    bge     $t3, $v0, kv2_smin
    move    $v0, $t3
kv2_smin:
    ble     $t3, $v1, kv2_smax
    move    $v1, $t3
kv2_smax:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    add.s   $f2, $f2, $f4
    mul.s   $f16, $f4, $f4
    add.s   $f10, $f10, $f16
    addi    $t0, $t0, 4
    j       kv2_loop
kv2_fin:
    mtc1    $a0, $f6
    cvt.s.w $f6, $f6
    div.s   $f8, $f2, $f6
    div.s   $f18, $f10, $f6
    mul.s   $f19, $f8, $f8
    sub.s   $f20, $f18, $f19
    c.lt.s  $f20, $f14
    bc1f    kv2_ok
    mov.s   $f20, $f14
kv2_ok:
    sqrt.s  $f22, $f20
kv2_ret:
    jr      $ra

# --- V3: Single-Pass + 2x Unrolled ---
kernel_v3:
    blez    $a0, kv3_ret
    li      $v0, 0x7fffffff
    lui     $v1, 0x8000
    mtc1    $zero, $f2
    cvt.s.w $f2, $f2
    mov.s   $f10, $f2
    mov.s   $f14, $f2
    move    $t0, $a1
    andi    $t7, $a0, 1
    sub     $t8, $a0, $t7
    sll     $t8, $t8, 2
    add     $t1, $a1, $t8
kv3_loop:
    beq     $t0, $t1, kv3_rem
    lw      $t3, 0($t0)
    lw      $t4, 4($t0)
    bge     $t3, $v0, kv3_smin1
    move    $v0, $t3
kv3_smin1:
    ble     $t3, $v1, kv3_smax1
    move    $v1, $t3
kv3_smax1:
    bge     $t4, $v0, kv3_smin2
    move    $v0, $t4
kv3_smin2:
    ble     $t4, $v1, kv3_smax2
    move    $v1, $t4
kv3_smax2:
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
    addi    $t0, $t0, 8
    j       kv3_loop
kv3_rem:
    beqz    $t7, kv3_fin
    lw      $t3, 0($t0)
    bge     $t3, $v0, kv3_sminr
    move    $v0, $t3
kv3_sminr:
    ble     $t3, $v1, kv3_smaxr
    move    $v1, $t3
kv3_smaxr:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    add.s   $f2, $f2, $f4
    mul.s   $f16, $f4, $f4
    add.s   $f10, $f10, $f16
kv3_fin:
    mtc1    $a0, $f6
    cvt.s.w $f6, $f6
    div.s   $f8, $f2, $f6
    div.s   $f18, $f10, $f6
    mul.s   $f19, $f8, $f8
    sub.s   $f20, $f18, $f19
    c.lt.s  $f20, $f14
    bc1f    kv3_ok
    mov.s   $f20, $f14
kv3_ok:
    sqrt.s  $f22, $f20
kv3_ret:
    jr      $ra

# --- V4: Single-Pass + 4x Unrolled ---
kernel_v4:
    blez    $a0, kv4_ret
    li      $v0, 0x7fffffff
    lui     $v1, 0x8000
    mtc1    $zero, $f2
    cvt.s.w $f2, $f2
    mov.s   $f10, $f2
    mov.s   $f14, $f2
    move    $t0, $a1
    andi    $t7, $a0, 3
    sub     $t8, $a0, $t7
    sll     $t8, $t8, 2
    add     $t1, $a1, $t8
    sll     $t9, $a0, 2
    add     $t2, $a1, $t9
kv4_loop:
    beq     $t0, $t1, kv4_rem
    lw      $t3, 0($t0)
    lw      $t4, 4($t0)
    lw      $t5, 8($t0)
    lw      $t6, 12($t0)
    bge     $t3, $v0, kv4_mn0
    move    $v0, $t3
kv4_mn0:
    ble     $t3, $v1, kv4_mx0
    move    $v1, $t3
kv4_mx0:
    bge     $t4, $v0, kv4_mn1
    move    $v0, $t4
kv4_mn1:
    ble     $t4, $v1, kv4_mx1
    move    $v1, $t4
kv4_mx1:
    bge     $t5, $v0, kv4_mn2
    move    $v0, $t5
kv4_mn2:
    ble     $t5, $v1, kv4_mx2
    move    $v1, $t5
kv4_mx2:
    bge     $t6, $v0, kv4_mn3
    move    $v0, $t6
kv4_mn3:
    ble     $t6, $v1, kv4_mx3
    move    $v1, $t6
kv4_mx3:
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
    addi    $t0, $t0, 16
    j       kv4_loop
kv4_rem:
    beq     $t0, $t2, kv4_fin
    lw      $t3, 0($t0)
    bge     $t3, $v0, kv4_mnr
    move    $v0, $t3
kv4_mnr:
    ble     $t3, $v1, kv4_mxr
    move    $v1, $t3
kv4_mxr:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    add.s   $f2, $f2, $f4
    mul.s   $f16, $f4, $f4
    add.s   $f10, $f10, $f16
    addi    $t0, $t0, 4
    j       kv4_rem
kv4_fin:
    mtc1    $a0, $f6
    cvt.s.w $f6, $f6
    div.s   $f8, $f2, $f6
    div.s   $f18, $f10, $f6
    mul.s   $f19, $f8, $f8
    sub.s   $f20, $f18, $f19
    c.lt.s  $f20, $f14
    bc1f    kv4_ok
    mov.s   $f20, $f14
kv4_ok:
    sqrt.s  $f22, $f20
kv4_ret:
    jr      $ra

# --- V5: Single-Pass + 2x Unrolled (IEEE-754 double) ---
kernel_v5:
    blez    $a0, kv5_ret
    li      $v0, 0x7fffffff
    lui     $v1, 0x8000
    mtc1    $zero, $f2
    cvt.d.w $f2, $f2
    mov.d   $f10, $f2
    mov.d   $f14, $f2
    move    $t0, $a1
    andi    $t7, $a0, 1
    sub     $t8, $a0, $t7
    sll     $t8, $t8, 2
    add     $t1, $a1, $t8
kv5_loop:
    beq     $t0, $t1, kv5_rem
    lw      $t3, 0($t0)
    lw      $t4, 4($t0)
    bge     $t3, $v0, kv5_smin1
    move    $v0, $t3
kv5_smin1:
    ble     $t3, $v1, kv5_smax1
    move    $v1, $t3
kv5_smax1:
    bge     $t4, $v0, kv5_smin2
    move    $v0, $t4
kv5_smin2:
    ble     $t4, $v1, kv5_smax2
    move    $v1, $t4
kv5_smax2:
    mtc1    $t3, $f4
    mtc1    $t4, $f16
    cvt.d.w $f4, $f4
    cvt.d.w $f16, $f16
    add.d   $f2, $f2, $f4
    mul.d   $f18, $f4, $f4
    add.d   $f2, $f2, $f16
    mul.d   $f24, $f16, $f16
    add.d   $f10, $f10, $f18
    add.d   $f10, $f10, $f24
    addi    $t0, $t0, 8
    j       kv5_loop
kv5_rem:
    beqz    $t7, kv5_fin
    lw      $t3, 0($t0)
    bge     $t3, $v0, kv5_sminr
    move    $v0, $t3
kv5_sminr:
    ble     $t3, $v1, kv5_smaxr
    move    $v1, $t3
kv5_smaxr:
    mtc1    $t3, $f4
    cvt.d.w $f4, $f4
    add.d   $f2, $f2, $f4
    mul.d   $f18, $f4, $f4
    add.d   $f10, $f10, $f18
kv5_fin:
    mtc1    $a0, $f6
    cvt.d.w $f6, $f6
    div.d   $f8, $f2, $f6
    div.d   $f18, $f10, $f6
    mul.d   $f24, $f8, $f8
    sub.d   $f20, $f18, $f24
    c.lt.d  $f20, $f14
    bc1f    kv5_ok
    mov.d   $f20, $f14
kv5_ok:
    sqrt.d  $f22, $f20
kv5_ret:
    jr      $ra

# --- V6: Welford's Single-Pass Online Variance (float) ---
kernel_v6:
    blez    $a0, kv6_ret
    li      $v0, 0x7fffffff
    lui     $v1, 0x8000
    mtc1    $zero, $f2
    cvt.s.w $f2, $f2
    mov.s   $f8, $f2
    mov.s   $f10, $f2
    li      $t5, 1
    mtc1    $t5, $f14
    cvt.s.w $f14, $f14
    mov.s   $f15, $f2
    move    $t0, $a1
    sll     $t1, $a0, 2
    add     $t1, $a1, $t1
kv6_loop:
    beq     $t0, $t1, kv6_fin
    lw      $t3, 0($t0)
    bge     $t3, $v0, kv6_smin
    move    $v0, $t3
kv6_smin:
    ble     $t3, $v1, kv6_smax
    move    $v1, $t3
kv6_smax:
    mtc1    $t3, $f4
    cvt.s.w $f4, $f4
    add.s   $f2, $f2, $f4
    add.s   $f15, $f15, $f14
    sub.s   $f16, $f4, $f8
    div.s   $f17, $f16, $f15
    add.s   $f8, $f8, $f17
    sub.s   $f18, $f4, $f8
    mul.s   $f19, $f16, $f18
    add.s   $f10, $f10, $f19
    addi    $t0, $t0, 4
    j       kv6_loop
kv6_fin:
    div.s   $f20, $f10, $f15
    sqrt.s  $f22, $f20
kv6_ret:
    jr      $ra

# ==============================================================================
# DISPLAY HELPERS (O32-Compliant: $a0 = header, $a1 = Min, $a2 = Max)
# ==============================================================================
print_float_results:
    li      $v0, 4
    syscall                         # header in $a0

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
    move    $a0, $a1
    syscall

    li      $v0, 4
    la      $a0, lbl_max
    syscall
    li      $v0, 1
    move    $a0, $a2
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
    jr      $ra

print_double_results:
    li      $v0, 4
    syscall                         # header in $a0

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
    move    $a0, $a1
    syscall

    li      $v0, 4
    la      $a0, lbl_max
    syscall
    li      $v0, 1
    move    $a0, $a2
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
    jr      $ra
