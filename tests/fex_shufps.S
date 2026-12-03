.text
.altmacro

/* One function per immediate so FEX translates the actual SHUFPS encoding. */
.macro shuffle_case selector
case_\selector:
    movups (%rdi), %xmm0
    movaps %xmm0, %xmm1
    shufps $\selector, %xmm0, %xmm0
    movups %xmm0, (%rdx)
    movups (%rsi), %xmm2
    shufps $\selector, %xmm2, %xmm1
    movups %xmm1, (%rcx)
    ret
.endm

.set selector, 0
.rept 256
    shuffle_case %selector
    .set selector, selector + 1
.endr

/* Fixed entry point for comparing the translated code length across builds. */
.globl shufps_count_block
shufps_count_block:
    movups (%rdi), %xmm0
    shufps $0xaa, %xmm0, %xmm0
    movups %xmm0, (%rsi)
    ret

.section .rodata
.balign 8
.globl shufps_cases
shufps_cases:
.macro table_entry selector
    .quad case_\selector
.endm
.set selector, 0
.rept 256
    table_entry %selector
    .set selector, selector + 1
.endr

.section .note.GNU-stack,"",@progbits
