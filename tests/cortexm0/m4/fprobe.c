/* OpenHardware - a hard-float Cortex-M4F image, run in lockstep (OH-271).
 *
 * SPDX-License-Identifier: MIT
 * Copyright (c) 2026 the OpenHardware authors. See LICENSE.
 *
 * `probe.c` beside this is soft float on purpose: it is disassembled against
 * objdump, and `core/cortexm0/disasm.py` does not decode the FP space. This
 * is its counterpart for the FPU, and is only ever executed. It is what a
 * sketch for a Cortex-M4F is made of once the compiler is told the FPU is
 * there: arguments and results in S registers under the hard-float ABI,
 * literal-pool constants loaded with `vldr`, `vfma` from `fmaf`, `vsqrt`,
 * conversions both ways, `vcmp` then `vmrs APSR_nzcv` then an IT block, and
 * binary16 through `__fp16`.
 *
 * `_start` turns the FPU on as CMSIS `SystemInit` does -- CPACR CP10 and CP11
 * full -- so the trace begins with the gate closed. `SystemInit` follows the
 * store with `dsb; isb`, and those are left out: the system group is OH-272's
 * and the core refuses it until that is vectored. Nothing here can see the
 * difference -- the core and both oracles act on a CPACR write at once. `run`
 * saves d8 with `vpush`, a VSTMDB, which icicle stores in the reverse order;
 * d8 is zero then, and `run` never returns to pop it, so no trace sees that.
 *
 * ## What it avoids, and why
 *
 * `tools/m4_oracle.py` traces it under Unicorn and icicle, and icicle gets a
 * few things wrong that a trace cannot drop the way a vector can: a NaN result
 * (icicle writes the x86 default NaN), a rounding mode other than nearest, a
 * flush-to-zero, `vcvtr`, a fixed-point `vcvt` and double precision. So every
 * value here is finite and in range, nothing sets FPSCR's controls, and
 * nothing is `double` -- which `-nostdlib` would refuse anyway, as FPv4-SP
 * does doubles in a library. The cumulative flags differ too and are masked
 * where the trace is compared.
 *
 * Built by `zig cc` (clang 19), because no hard-float GCC is on the machines
 * this was written on:
 *
 *   python -m ziglang cc -target thumb-freestanding-eabihf
 *     -mcpu=cortex_m4+vfp4d16sp -O2 -ffreestanding -nostdlib -fno-math-errno
 *     -fno-builtin -Wl,-T,probe.ld -Wl,--build-id=none -o fprobe.elf fprobe.c
 *   python -m ziglang objcopy -O binary fprobe.elf fprobe.bin
 *
 * `_start` is in `.text.start`, which `probe.ld` keeps first, so the entry is
 * the image's first byte and no address has to be pinned.
 */

#include <stdint.h>

volatile float sink[16];
volatile int32_t isink[8];
volatile uint16_t hsink[4];
static float table[12];

__attribute__((noinline)) float mean(const float *v, int n) {
    float sum = 0.0f;
    for (int i = 0; i < n; ++i) sum += v[i];
    return sum / (float)n;
}

__attribute__((noinline)) float rms(const float *v, int n) {
    float sum = 0.0f;
    for (int i = 0; i < n; ++i) sum = __builtin_fmaf(v[i], v[i], sum);
    return __builtin_sqrtf(sum / (float)n);
}

__attribute__((noinline)) float peak(const float *v, int n) {
    float most = 0.0f;
    for (int i = 0; i < n; ++i) {
        float a = __builtin_fabsf(v[i]);
        if (a > most) most = a;
    }
    return most;
}

__attribute__((noinline)) int32_t clamp(float x) {
    if (x > 100.0f) return 100;
    if (x < -100.0f) return -100;
    return (int32_t)x;
}

__attribute__((noinline)) float lerp(float a, float b, float t) {
    return a + (b - a) * t;
}

/* Horner's rule, written so the compiler may not fuse it: VMUL and VADD. */
__attribute__((noinline)) float horner(float x) {
    return ((0.25f * x - 0.5f) * x + 1.5f) * x - 2.0f;
}

__attribute__((noinline)) uint16_t to_half(float x) {
    __fp16 h = (__fp16)x;
    uint16_t bits;
    __builtin_memcpy(&bits, &h, sizeof bits);
    return bits;
}

__attribute__((noinline)) float from_half(uint16_t bits) {
    __fp16 h;
    __builtin_memcpy(&h, &bits, sizeof h);
    return (float)h;
}

__attribute__((noinline)) uint32_t to_unsigned(float x) { return (uint32_t)x; }

__attribute__((noinline)) float from_unsigned(uint32_t x) { return (float)x; }

__attribute__((noinline)) float negate_if(float x, int flag) {
    return flag ? -x : x;
}

__attribute__((noreturn, noinline)) void run(void) {
    for (int i = 0; i < 12; ++i) table[i] = (float)(i * 7 - 30) * 0.375f;

    sink[0] = mean(table, 12);
    sink[1] = rms(table, 12);
    sink[2] = peak(table, 12);
    sink[3] = lerp(table[2], table[9], 0.3f);
    sink[4] = horner(table[5]);
    sink[5] = from_half(to_half(sink[1]));
    sink[6] = from_unsigned(to_unsigned(sink[2] * 1000.0f));
    sink[7] = negate_if(sink[3], 1) - negate_if(sink[4], 0);

    for (int i = 0; i < 8; ++i) isink[i] = clamp(table[i] * 9.5f);

    hsink[0] = to_half(table[11]);
    hsink[1] = to_half(-table[0] / 3.0f);
    hsink[2] = to_half(65504.0f);
    hsink[3] = to_half(sink[0] * sink[0]);

    for (;;) {
    }
}

/* Naked, because a C function's prologue may save an FP register -- clang
 * pushes d8 here -- and that is a UsageFault while the gate is still shut. */
__attribute__((section(".text.start"), naked, noreturn)) void _start(void) {
    __asm volatile(
        "ldr r0, =0xE000ED88\n\t"
        "ldr r1, [r0]\n\t"
        "orr r1, r1, #0xF00000\n\t"
        "str r1, [r0]\n\t"
        "b run\n\t"
        ".ltorg");
}
