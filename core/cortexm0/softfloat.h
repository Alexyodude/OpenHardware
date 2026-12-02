// OpenHardware — IEEE 754 binary32 arithmetic as FPv4-SP performs it.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// Integer arithmetic on bit patterns, never the host's `float` (OH-271).
//
// **The host FPU cannot stand in, and not for want of precision.** Four things
// a Cortex-M4F does are things an x86 or an AArch64 host does differently or
// not at all, and each changes a bit pattern a program can see:
//
//   * **Tininess is detected before rounding** (ARM DDI0403E A2.5.3,
//     FPRound). x86 SSE detects it after, so a result that rounds up to the
//     smallest normal sets UFC here and not there.
//   * **NaN propagation has an order** -- a signalling NaN in either operand
//     first, the first operand before the second -- and the result is the
//     chosen operand quietened. A host picks its own.
//   * **FPSCR.FZ and FPSCR.DN** flush denormals and replace every NaN with
//     0x7FC00000. A host without them in its control word cannot be asked.
//   * **The rounding mode and the cumulative flags live in FPSCR**, which is
//     the emulated program's register. Mapping it onto the host's would make
//     the host's floating-point state part of the emulated machine's and the
//     emulated machine's part of every other thread's -- the nondeterminism
//     `rules/determinism.md` exists to keep out.
//
// So every operation takes FPSCR by reference: it reads AHP, DN, FZ and RMode
// from it and ORs into it the cumulative flags IOC, DZC, OFC, UFC, IXC and IDC
// that the operation raised. Nothing else in FPSCR is read or written here;
// NZCV belongs to `compare`'s caller.
//
// The names below are the ARM ARM's pseudocode functions, so a reader can lay
// the two side by side: `add` is FPAdd, `mul_add` FPMulAdd, `to_fixed`
// FPToFixed, and so on. Every one is `fpscr_controlled` TRUE -- FPv4-SP has no
// Advanced SIMD unit, and that is the only caller that passes FALSE.

#ifndef OPENHARDWARE_CORTEXM0_SOFTFLOAT_H
#define OPENHARDWARE_CORTEXM0_SOFTFLOAT_H

#include <stdint.h>

namespace cortexm0 {
namespace softfloat {

/// FPSCR, ARM DDI0403E B1.4.3 (the bits FPv4-SP has).
constexpr uint32_t kFpscrN = 1u << 31;
constexpr uint32_t kFpscrZ = 1u << 30;
constexpr uint32_t kFpscrC = 1u << 29;
constexpr uint32_t kFpscrV = 1u << 28;
/// Alternative half-precision: VCVTB/VCVTT read binary16 without infinities
/// or NaNs, so its top exponent is ordinary numbers.
constexpr uint32_t kFpscrAhp = 1u << 26;
/// Default NaN: every NaN result is 0x7FC00000.
constexpr uint32_t kFpscrDn = 1u << 25;
/// Flush-to-zero: denormal inputs read as zero (raising IDC) and tiny
/// results are written as zero (raising UFC).
constexpr uint32_t kFpscrFz = 1u << 24;
constexpr unsigned kFpscrRModeShift = 22;
constexpr uint32_t kFpscrRMode = 3u << kFpscrRModeShift;
constexpr uint32_t kFpscrIdc = 1u << 7;
constexpr uint32_t kFpscrIxc = 1u << 4;
constexpr uint32_t kFpscrUfc = 1u << 3;
constexpr uint32_t kFpscrOfc = 1u << 2;
constexpr uint32_t kFpscrDzc = 1u << 1;
constexpr uint32_t kFpscrIoc = 1u << 0;
/// Every bit FPv4-SP implements. VMSR keeps these and drops the rest, as the
/// M4's FPSCR reads the others as zero.
constexpr uint32_t kFpscrWritable = kFpscrN | kFpscrZ | kFpscrC | kFpscrV |
                                    kFpscrAhp | kFpscrDn | kFpscrFz | kFpscrRMode |
                                    kFpscrIdc | kFpscrIxc | kFpscrUfc | kFpscrOfc |
                                    kFpscrDzc | kFpscrIoc;

/// FPSCR.RMode, in its own encoding.
enum class Rounding : unsigned {
    Nearest = 0,       // RN: to nearest, ties to even
    PlusInfinity = 1,  // RP
    MinusInfinity = 2, // RM
    Zero = 3,          // RZ
};

/// FPDefaultNaN.
constexpr uint32_t kDefaultNaN = 0x7FC00000u;

uint32_t add(uint32_t op1, uint32_t op2, uint32_t& fpscr);
uint32_t sub(uint32_t op1, uint32_t op2, uint32_t& fpscr);
uint32_t mul(uint32_t op1, uint32_t op2, uint32_t& fpscr);
uint32_t div(uint32_t op1, uint32_t op2, uint32_t& fpscr);
uint32_t sqrt(uint32_t op, uint32_t& fpscr);

/// FPMulAdd: `addend + op1 * op2` rounded once. VFMA and its three kin; the
/// caller negates operands for the others. Not VMLA, which the ARM ARM writes
/// as FPAdd(d, FPMul(n, m)) and so rounds twice.
uint32_t mul_add(uint32_t addend, uint32_t op1, uint32_t op2, uint32_t& fpscr);

/// FPNeg and FPAbs: the sign bit and nothing else -- no flag, no NaN
/// processing, not even for a signalling NaN.
constexpr uint32_t neg(uint32_t op) { return op ^ 0x80000000u; }
constexpr uint32_t abs(uint32_t op) { return op & 0x7FFFFFFFu; }

/// FPCompare: FPSCR's NZCV as the result's bits 31:28 -- 0110 equal, 1000 less
/// than, 0010 greater than, 0011 unordered. `quiet_nan_exc` is VCMPE's: a
/// quiet NaN raises IOC too, where VCMP raises it only for a signalling one.
uint32_t compare(uint32_t op1, uint32_t op2, bool quiet_nan_exc, uint32_t& fpscr);

/// FPToFixed: `op * 2^fraction_bits` as a `width`-bit integer (16 or 32),
/// saturated, and returned extended to 32 bits as its signedness says. NaN
/// converts to zero. `round_zero` true is VCVT's truncation; false is VCVTR's
/// FPSCR.RMode. Saturation and NaN raise IOC, an inexact in-range result IXC.
uint32_t to_fixed(uint32_t op, unsigned width, unsigned fraction_bits,
                  bool is_unsigned, bool round_zero, uint32_t& fpscr);

/// FixedToFP: the low `width` bits (16 or 32) of `op`, read as a signed or an
/// unsigned integer with `fraction_bits` of them below the point, rounded to
/// binary32. `round_nearest` true rounds to nearest whatever FPSCR.RMode says
/// -- VCVT's fixed-point form, whose pseudocode passes TRUE -- and false
/// follows RMode, as the integer form does.
uint32_t from_fixed(uint32_t op, unsigned width, unsigned fraction_bits,
                    bool is_unsigned, bool round_nearest, uint32_t& fpscr);

/// FPHalfToSingle and FPSingleToHalf, honouring FPSCR.AHP.
uint32_t half_to_single(uint16_t op, uint32_t& fpscr);
uint16_t single_to_half(uint32_t op, uint32_t& fpscr);

}  // namespace softfloat
}  // namespace cortexm0

#endif
