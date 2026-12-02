/* SPDX-License-Identifier: MIT
 * SYSCALL case adapted from FEX's trap_flag_cpuid_syscall.64.cpp.
 * Source: https://github.com/FEX-Emu/FEX/commit/74e9029d539d33a4264c28be348b06258ee4ccbc
 * Copyright (c) 2019 Ryan Houdek <Sonicadvance1@gmail.com>
 */
#define _GNU_SOURCE
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <ucontext.h>

extern void warm_syscall(void), step_syscall(void);
extern char step_jump, syscall_instruction, syscall_return, following_instruction, return_instruction;

__asm__(
    ".text\n"
    "warm_syscall:\n"
    "  mov $39, %eax\n"
    "  jmp syscall_instruction\n"
    "step_syscall:\n"
    "  pushfq\n"
    "  orq $0x100, (%rsp)\n"
    "  popfq\n"
    "  mov $39, %eax\n"
    "step_jump:\n"
    "  jmp syscall_instruction\n"
    "syscall_instruction:\n"
    "  syscall\n"
    "syscall_return:\n"
    "  nop\n"
    "following_instruction:\n"
    "  nop\n"
    "return_instruction:\n"
    "  ret\n"
);

static volatile sig_atomic_t trap_count;
static volatile sig_atomic_t wrong_trap;
static const char *const expected[] = {
    &step_jump, &syscall_instruction, &syscall_return, &following_instruction, &return_instruction
};

static void record_trap(int signal_num, siginfo_t *info, void *context)
{
    (void)signal_num;
    ucontext_t *frame = context;
    const uintptr_t address = frame->uc_mcontext.gregs[REG_RIP];
    const sig_atomic_t index = trap_count;
    if (index >= (sig_atomic_t)(sizeof(expected) / sizeof(*expected)) ||
        address != (uintptr_t)expected[index] || info->si_code != TRAP_TRACE)
        wrong_trap = 1;
    trap_count = index + 1;

    if (address == (uintptr_t)&return_instruction || trap_count >= 16)
        frame->uc_mcontext.gregs[REG_EFL] &= ~0x100;
}

int main(void)
{
    struct sigaction action = {.sa_sigaction = record_trap, .sa_flags = SA_SIGINFO};
    sigemptyset(&action.sa_mask);
    if (sigaction(SIGTRAP, &action, NULL) != 0)
    {
        perror("sigaction");
        return 1;
    }

    warm_syscall();
    step_syscall();
    printf("FEX SYSCALL trap count: %d, exact sequence: %s\n", (int)trap_count,
           wrong_trap ? "no" : "yes");
    return wrong_trap || trap_count != (sig_atomic_t)(sizeof(expected) / sizeof(*expected));
}
