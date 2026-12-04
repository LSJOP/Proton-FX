.text
.global _start
_start:
    lea left(%rip), %rdi
    lea right(%rip), %rsi
    lea result(%rip), %rdx

    # Legacy SSE must preserve both upper qwords even on an identity.
    vmovups (%rdi), %ymm0
    shufps $0xe4, %xmm0, %xmm0
    vmovups %ymm0, (%rdx)
    mov 16(%rdx), %rax
    cmp 16(%rdi), %rax
    jne fail
    mov 24(%rdx), %rax
    cmp 24(%rdi), %rax
    jne fail

    call identity_256
    mov 0(%rdx), %rax
    cmp 0(%rdi), %rax
    jne fail
    mov 8(%rdx), %rax
    cmp 8(%rdi), %rax
    jne fail
    mov 16(%rdx), %rax
    cmp 16(%rdi), %rax
    jne fail
    mov 24(%rdx), %rax
    cmp 24(%rdi), %rax
    jne fail

    call identity_128
    mov 0(%rdx), %rax
    cmp 0(%rdi), %rax
    jne fail
    mov 8(%rdx), %rax
    cmp 8(%rdi), %rax
    jne fail
    mov 16(%rdx), %rax
    or 24(%rdx), %rax
    jne fail

    vmovups (%rdi), %ymm0
    vmovups (%rsi), %ymm1
    vshufps $0xe4, %ymm1, %ymm0, %ymm0
    vmovups %ymm0, (%rdx)
    mov 0(%rdx), %rax
    cmp 0(%rdi), %rax
    jne fail
    mov 8(%rdx), %rax
    cmp 8(%rsi), %rax
    jne fail
    mov 16(%rdx), %rax
    cmp 16(%rdi), %rax
    jne fail
    mov 24(%rdx), %rax
    cmp 24(%rsi), %rax
    jne fail

    xor %edi, %edi
    jmp exit
fail:
    mov $1, %edi
exit:
    mov $60, %eax
    syscall

.global identity_256
identity_256:
    vmovups (%rdi), %ymm0
    vshufps $0xe4, %ymm0, %ymm0, %ymm0
    vmovups %ymm0, (%rdx)
    ret

identity_128:
    vmovups (%rdi), %ymm0
    vshufps $0xe4, %xmm0, %xmm0, %xmm0
    vmovups %ymm0, (%rdx)
    ret

.section .rodata
.balign 32
left:
    .quad 0x123456789abcdef0, 0x0123456789abcdef
    .quad 0x13579bdf2468ace0, 0x89abcdef01234567
right:
    .quad 0xcdef0123456789ab, 0xbdf2468ace013579
    .quad 0xf0123456789abcde, 0x89abcdfe01234567
.bss
.balign 32
result:
    .skip 32
.section .note.GNU-stack,"",@progbits
