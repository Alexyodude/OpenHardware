// OpenHardware — execute one 32-bit Thumb-2 instruction, Armv7E-M (OH-64).
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// ## What this is the counterpart of
//
// `disasm.py`'s `_wide` tree, group for group and bit for bit. The decoder was
// written first (OH-50) and held to objdump across the whole 32-bit space; this
// file executes what that one names, and declined what that one declines until
// OH-272 gave this one groups the decoder still prints as `.word` (OH-285). The
// split is the same one -- `op1 = hw1[12:11]` and then a few bits of each half
// -- so a reader holding the two side by side can check one against the other
// line by line, and a disagreement between them is a bug in one of the two.
//
// What it is held to is not the decoder, though: it is
// `tests/cortexm0/m4/vectors.json.gz`, which `tools/m4_oracle.py` produced by
// running every case in Unicorn 2.1.4 and icicle-emu 0.0.11 and keeping only
// what both agreed on. See that tool's docstring for why it is those two.
//
// ## What is refused, and why refusing is the right answer
//
// `Unimplemented`, for two different reasons that look the same from
// outside:
//
//   * **UNPREDICTABLE encodings** -- PC as a data-processing destination, a
//     writeback onto a register the same instruction loads, `MLS` with no
//     accumulator. The architecture says nothing about what they do, so any
//     behaviour here would be invented, and the oracle filtered them out for
//     the same reason (see `_unpredictable_pc` in `tools/m4_oracle.py`).
//   * **Groups this slice does not cover** -- `BLX`
//     immediate (which would change to Arm state, which an M-profile part does
//     not have), every coprocessor but the FPU (vfp.cc), and a SYSm no
//     special register is allocated to. `m4_oracle.REFUSED` lists what the
//     oracle never generated.
//
// `MSR`/`MRS` of `MSP`, `PSP`, `BASEPRI`, `BASEPRI_MAX`, `FAULTMASK` and
// `CONTROL` run since OH-288 and are held by hand, in
// `tests/cortexm0/test_special_registers.py`; no vector holds them yet
// (OH-364), so `REFUSED` still names them.
//
// The PC-relative loads, ADR, the table branches, the exclusives, the
// system group (`MSR`/`MRS` of xPSR and PRIMASK, the barriers, the wide
// hints) and the DSP extension were in the second list until OH-272 gave them
// vectors of their own, from a readable code page, in
// `tests/cortexm0/m4/groups.json.gz`. The loads and ADR read PC as
// `Align(PC, 4)`, which is `literal_base`; a table branch reads it unaligned.
// Of the DSP extension, the forms icicle faults on or saturates wrongly are
// held by hand in `test_thumb2_exec.py` instead, to the pseudocode's values.
//
// A program that reaches any of them stops, naming the address, rather than
// running on past an instruction that did not happen -- the contract in
// cpu.h's `StepResult`.
//
// ## Flags, again
//
// Thumb-2 makes setting the flags a choice, the `S` bit, where Thumb-16 made
// it a property of the encoding. Three rules, each of which the vectors caught
// at least one emulator breaking (see the ticket's notes):
//
//   * A logical operation with `S` sets N and Z from the result and **C from
//     the operand's shifter** -- from `ThumbExpandImm_C` for an immediate, from
//     the shift for a register. V is never touched.
//   * An arithmetic operation with `S` sets all four from `AddWithCarry`.
//   * Without `S` nothing is written, including by `MUL`, which in its narrow
//     form always sets N and Z.

#include "thumb2.h"

#include "exec.h"
#include "shift.h"
#include "vfp.h"

namespace cortexm0 {
namespace {

inline uint32_t bits(uint32_t value, unsigned high, unsigned low) {
    return (value >> low) & ((1u << (high - low + 1)) - 1u);
}

inline bool bit(uint32_t value, unsigned n) { return ((value >> n) & 1u) != 0; }

/// The low `width` bits set. `width` 32 is the whole word, which `1u << 32`
/// would not give: shifting by the width of the type is undefined in C++.
inline uint32_t low_mask(unsigned width) {
    return width >= 32 ? 0xFFFFFFFFu : (1u << width) - 1u;
}

/// What PC reads as in a PC-relative address: `Align(PC, 4)`, where PC is
/// the instruction's address plus 4. ADR and every literal load use it.
inline uint32_t literal_base(uint32_t address) { return (address + 4) & ~3u; }

inline uint32_t sign_extend_bits(uint32_t value, unsigned width) {
    const uint32_t sign = 1u << (width - 1);
    value &= low_mask(width);
    return (value ^ sign) - sign;
}

/// `ThumbExpandImm_C`, DDI0403 A5.3.2, with the carry it produces.
///
/// The value half is `disasm._expand_immediate`'s and that function's comment
/// is the one to read for the four repeat patterns. The half that matters
/// here is the carry, because it is where icicle-emu is wrong: **a rotated
/// constant sets C to bit 31 of the constant**, and a repeated one leaves C
/// alone. icicle keeps C in both cases, Unicorn does not, and the manual is
/// on Unicorn's side -- `ROR_C` returns the result's top bit as its carry, and
/// only the `00` patterns skip it. The vectors keep only the cases where the
/// two happen to agree (C already equal to bit 31), so the rule itself is held
/// by a hand-written test in `test_thumb2_exec.py` rather than by them.
///
/// A repeat pattern of a zero byte is UNPREDICTABLE, and returns false.
bool expand_immediate(uint32_t imm12, bool carry_in, Shifted& out) {
    if ((imm12 >> 10) == 0) {
        const uint32_t byte = imm12 & 0xFFu;
        const unsigned kind = (imm12 >> 8) & 3u;
        if (kind != 0 && byte == 0) {
            return false;
        }
        switch (kind) {
            case 0: out = {byte, carry_in}; break;
            case 1: out = {byte | (byte << 16), carry_in}; break;
            case 2: out = {(byte << 8) | (byte << 24), carry_in}; break;
            default: out = {byte * 0x01010101u, carry_in}; break;
        }
        return true;
    }
    out = ror(0x80u | (imm12 & 0x7Fu), (imm12 >> 7) & 0x1Fu, carry_in);
    return true;
}

/// `DecodeImmShift` then `Shift_C`, the shifted-register operand.
///
/// The three readings of a zero amount that `disasm._shift_suffix` describes
/// are all here: `LSL #0` is no shift and keeps C; `LSR #0` and `ASR #0` are
/// shifts by 32; and `ROR #0` is `RRX`, a one-bit rotate *through* carry,
/// whose carry out is the bit that fell off the bottom.
Shifted shift_immediate(uint32_t value, unsigned type, unsigned amount, bool carry_in) {
    switch (type) {
        case 0: return lsl(value, amount, carry_in);
        case 1: return lsr(value, amount == 0 ? 32u : amount, carry_in);
        case 2: return asr(value, amount == 0 ? 32u : amount, carry_in);
        default:
            if (amount == 0) {
                return {(carry_in ? 0x80000000u : 0u) | (value >> 1), bit(value, 0)};
            }
            return ror(value, amount, carry_in);
    }
}

/// `Shift_C` by a register amount: the bottom byte only, zero meaning none.
Shifted shift_register(uint32_t value, unsigned type, uint32_t amount, bool carry_in) {
    amount &= 0xFFu;
    switch (type) {
        case 0: return lsl(value, amount, carry_in);
        case 1: return lsr(value, amount, carry_in);
        case 2: return asr(value, amount, carry_in);
        default: return ror(value, amount, carry_in);
    }
}

// --- the DSP extension --------------------------------------------------------
//
// What Armv7E-M adds to Armv7-M: SIMD on halfwords and bytes, saturation, and
// the halfword and most-significant-word multiplies. Each is DDI0403's A7
// pseudocode and the names here follow it. Two rules cover the whole group:
// SP or PC as any operand is UNPREDICTABLE, and **Q is sticky** -- these set
// it and nothing here clears it; only `MSR` does.

inline bool bad_reg(unsigned r) { return r == kSp || r == kPc; }

inline void set_q(Cpu& cpu) { cpu.set_apsr(cpu.apsr() | kFlagQ); }

inline int64_t half(uint32_t value, bool top) {
    return static_cast<int16_t>(top ? value >> 16 : value);
}

/// `SignedSatQ`: `value` clamped to a signed `width`-bit range, 1 to 32.
int64_t signed_sat(int64_t value, unsigned width, bool& saturated) {
    const int64_t high = (int64_t{1} << (width - 1)) - 1;
    const int64_t low = -high - 1;
    saturated = value > high || value < low;
    return value > high ? high : value < low ? low : value;
}

/// `UnsignedSatQ`: `value` clamped to 0 .. 2^width - 1, width 0 to 31.
int64_t unsigned_sat(int64_t value, unsigned width, bool& saturated) {
    const int64_t high = (int64_t{1} << width) - 1;
    saturated = value > high || value < 0;
    return value > high ? high : value < 0 ? 0 : value;
}

/// The parallel additions and subtractions, A5.3.14 and A5.3.15: six
/// operations in six flavours. `op` is hw1[6:4] -- ADD8, ADD16, ASX, -, SUB8,
/// SUB16, SAX -- and `flavour` hw2[6:4]: S, Q, SH, -, U, UQ, UH. Only S and U
/// write GE, one bit per byte of the result, so a halfword lane sets two; Q
/// and UQ saturate each lane without touching the Q flag.
StepResult parallel(Cpu& cpu, unsigned op, unsigned flavour, unsigned rd,
                    uint32_t n, uint32_t m) {
    if (op == 0b011 || op == 0b111 || (flavour & 3u) == 3u) {
        return StepResult::Unimplemented;
    }
    const bool is_unsigned = bit(flavour, 2);
    const unsigned width = (op & 3u) == 0 ? 8u : 16u;
    const unsigned lanes = 32u / width;
    const uint32_t mask = low_mask(width);
    auto lane = [&](uint32_t word, unsigned i) -> int64_t {
        const uint32_t raw = (word >> (i * width)) & mask;
        return is_unsigned ? int64_t{raw}
                           : static_cast<int64_t>(static_cast<int32_t>(sign_extend_bits(raw, width)));
    };
    uint32_t result = 0;
    uint32_t ge = 0;
    for (unsigned i = 0; i < lanes; ++i) {
        // ASX subtracts in the bottom lane and adds in the top, crossing the
        // halves of Rm; SAX is the other way round.
        bool subtract = bit(op, 2);
        unsigned other = i;
        if (op == 0b010 || op == 0b110) {
            subtract = (op == 0b010) == (i == 0);
            other = 1 - i;
        }
        const int64_t value = subtract ? lane(n, i) - lane(m, other)
                                       : lane(n, i) + lane(m, other);
        int64_t out = value;
        bool unused = false;
        switch (flavour & 3u) {
            case 0: {
                const bool set = is_unsigned && !subtract ? value >= int64_t{1} << width
                                                          : value >= 0;
                if (set) ge |= (width == 8 ? 1u : 3u) << (i * width / 8);
                break;
            }
            case 1:
                out = is_unsigned ? unsigned_sat(value, width, unused)
                                  : signed_sat(value, width, unused);
                break;
            default:
                out = value >> 1;   // arithmetic: a negative difference halves down
                break;
        }
        result |= (static_cast<uint32_t>(out) & mask) << (i * width);
    }
    cpu.set_reg(rd, result);
    if ((flavour & 3u) == 0) {
        cpu.set_apsr((cpu.apsr() & ~kApsrGe) | (ge << 16));
    }
    return StepResult::Ok;
}

/// `QADD`, `QDADD`, `QSUB`, `QDSUB`: Rm plus or minus Rn, Rn doubled first
/// in the D forms, every step saturated to 32 bits and any saturation
/// setting Q. Note the operand order: the first source is Rm.
StepResult saturating_add(Cpu& cpu, unsigned kind, unsigned rd, uint32_t n, uint32_t m) {
    bool saturated = false;
    bool doubled_saturated = false;
    int64_t other = static_cast<int32_t>(n);
    if (bit(kind, 0)) {
        other = signed_sat(2 * other, 32, doubled_saturated);
    }
    const int64_t first = static_cast<int32_t>(m);
    const int64_t value = signed_sat(bit(kind, 1) ? first - other : first + other, 32, saturated);
    cpu.set_reg(rd, static_cast<uint32_t>(value));
    if (saturated || doubled_saturated) set_q(cpu);
    return StepResult::Ok;
}

/// `SSAT`, `USAT` and their halfword forms, from the plain-binary-immediate
/// group. `amount` and `sat` are the encoding's shift and saturate fields;
/// a right shift of zero is the halfword form.
StepResult saturate(Cpu& cpu, bool is_unsigned, bool shift_right, unsigned rn,
                    unsigned rd, unsigned amount, unsigned sat) {
    if (bad_reg(rd) || bad_reg(rn)) {
        return StepResult::Unimplemented;
    }
    const uint32_t value = cpu.reg(rn);
    bool saturated = false;
    if (shift_right && amount == 0) {
        if (bit(sat, 4)) return StepResult::Unimplemented;
        const unsigned width = is_unsigned ? sat : sat + 1;
        uint32_t result = 0;
        for (unsigned i = 0; i < 2; ++i) {
            bool lane = false;
            const int64_t out = is_unsigned ? unsigned_sat(half(value, i == 1), width, lane)
                                            : signed_sat(half(value, i == 1), width, lane);
            result |= (static_cast<uint32_t>(out) & 0xFFFFu) << (16 * i);
            saturated = saturated || lane;
        }
        cpu.set_reg(rd, result);
    } else {
        const int64_t operand = shift_right
            ? int64_t{static_cast<int32_t>(value) >> amount}
            : int64_t{static_cast<int32_t>(value << amount)};
        const int64_t out = is_unsigned ? unsigned_sat(operand, sat, saturated)
                                        : signed_sat(operand, sat + 1, saturated);
        cpu.set_reg(rd, static_cast<uint32_t>(out));
    }
    if (saturated) set_q(cpu);
    return StepResult::Ok;
}

/// `PKHBT` and `PKHTB`: the bottom half of one register and the top of the
/// other, Rm shifted first -- left for BT, arithmetically right for TB, where
/// a zero amount means 32 as it does for every `ASR`.
StepResult pack_halfword(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    const unsigned rn = bits(hw1, 3, 0);
    const unsigned rd = bits(hw2, 11, 8);
    const unsigned rm = bits(hw2, 3, 0);
    if (bit(hw1, 4) || bit(hw2, 4) || bad_reg(rd) || bad_reg(rn) || bad_reg(rm)) {
        return StepResult::Unimplemented;
    }
    const bool top_from_n = bit(hw2, 5);
    const unsigned amount = (bits(hw2, 14, 12) << 2) | bits(hw2, 7, 6);
    const uint32_t shifted =
        shift_immediate(cpu.reg(rm), top_from_n ? 2u : 0u, amount, cpu.c()).value;
    const uint32_t n = cpu.reg(rn);
    cpu.set_reg(rd, top_from_n ? (n & 0xFFFF0000u) | (shifted & 0xFFFFu)
                               : (shifted & 0xFFFF0000u) | (n & 0xFFFFu));
    return StepResult::Ok;
}

/// The halfword, dual and most-significant-word multiplies, A5.3.17 with
/// op1 not zero. `kind` is hw2[5:4]; Ra = PC is the form without an
/// accumulator, except for `SMMLS`, which has none.
StepResult dsp_multiply(Cpu& cpu, unsigned op, unsigned kind, unsigned rn,
                        unsigned ra, unsigned rd, unsigned rm) {
    if (bad_reg(rd) || bad_reg(rn) || bad_reg(rm) || ra == kSp) {
        return StepResult::Unimplemented;
    }
    if ((op >= 2 && bit(kind, 1)) || (op == 7 && kind != 0) || (op == 6 && ra == kPc)) {
        return StepResult::Unimplemented;
    }
    const bool accumulate = ra != kPc;
    const uint32_t n = cpu.reg(rn);
    const uint32_t m = cpu.reg(rm);
    const int64_t acc = accumulate ? int64_t{static_cast<int32_t>(cpu.reg(ra))} : 0;
    // The forms that can overflow 32 bits set Q when they do; the
    // multiply-only forms of op 1 and 3 cannot be asked to.
    auto set_word = [&](int64_t value, bool can_set_q) {
        cpu.set_reg(rd, static_cast<uint32_t>(value));
        if (can_set_q && value != static_cast<int32_t>(value)) set_q(cpu);
    };
    switch (op) {
        case 1:                                              // SMLA<x><y>, SMUL<x><y>
            set_word(half(n, bit(kind, 1)) * half(m, bit(kind, 0)) + acc, accumulate);
            return StepResult::Ok;
        case 2:                                              // SMLAD{X}, SMUAD{X}
        case 4: {                                            // SMLSD{X}, SMUSD{X}
            const uint32_t swapped = bit(kind, 0) ? (m >> 16) | (m << 16) : m;
            const int64_t low = half(n, false) * half(swapped, false);
            const int64_t high = half(n, true) * half(swapped, true);
            set_word((op == 2 ? low + high : low - high) + acc, true);
            return StepResult::Ok;
        }
        case 3: {                                            // SMLAW<y>, SMULW<y>
            const int64_t product = int64_t{static_cast<int32_t>(n)} * half(m, bit(kind, 0));
            set_word((product + acc * 65536) >> 16, accumulate);
            return StepResult::Ok;
        }
        case 5:                                              // SMMLA{R}, SMMUL{R}
        case 6: {                                            // SMMLS{R}
            // Bits 63:32 of a sum that may not fit 64 signed bits; unsigned
            // arithmetic keeps the same bits without the overflow.
            const uint64_t product = static_cast<uint64_t>(
                int64_t{static_cast<int32_t>(n)} * int64_t{static_cast<int32_t>(m)});
            const uint64_t base = static_cast<uint64_t>(acc) << 32;
            uint64_t value = op == 5 ? base + product : base - product;
            if (bit(kind, 0)) value += 0x80000000u;
            cpu.set_reg(rd, static_cast<uint32_t>(value >> 32));
            return StepResult::Ok;
        }
        default: {                                           // USADA8, USAD8
            uint32_t sum = accumulate ? cpu.reg(ra) : 0u;
            for (unsigned i = 0; i < 32; i += 8) {
                const uint32_t a = (n >> i) & 0xFFu;
                const uint32_t b = (m >> i) & 0xFFu;
                sum += a > b ? a - b : b - a;
            }
            cpu.set_reg(rd, sum);
            return StepResult::Ok;
        }
    }
}

/// The long multiplies Armv7E-M adds, A5.3.18: `SMLAL<x><y>`, `SMLALD{X}`,
/// `SMLSLD{X}` and `UMAAL`. None sets a flag: 64 bits hold every result.
StepResult dsp_long_multiply(Cpu& cpu, unsigned op, unsigned kind, unsigned rn,
                             unsigned low, unsigned high, unsigned rm) {
    if (bad_reg(low) || bad_reg(high) || bad_reg(rn) || bad_reg(rm) || low == high) {
        return StepResult::Unimplemented;
    }
    const uint32_t n = cpu.reg(rn);
    const uint32_t m = cpu.reg(rm);
    const uint64_t acc = (static_cast<uint64_t>(cpu.reg(high)) << 32) | cpu.reg(low);
    uint64_t value = 0;
    if (op == 6 && kind == 0b0110) {                         // UMAAL
        value = uint64_t{n} * m + cpu.reg(low) + cpu.reg(high);
    } else if (op == 4 && (kind >> 2) == 0b10) {             // SMLAL<x><y>
        value = acc + static_cast<uint64_t>(half(n, bit(kind, 1)) * half(m, bit(kind, 0)));
    } else if ((op == 4 || op == 5) && (kind >> 1) == 0b110) {   // SMLALD{X}, SMLSLD{X}
        const uint32_t swapped = bit(kind, 0) ? (m >> 16) | (m << 16) : m;
        const int64_t lo = half(n, false) * half(swapped, false);
        const int64_t hi = half(n, true) * half(swapped, true);
        value = acc + static_cast<uint64_t>(op == 4 ? lo + hi : lo - hi);
    } else {
        return StepResult::Unimplemented;
    }
    cpu.set_reg(low, static_cast<uint32_t>(value));
    cpu.set_reg(high, static_cast<uint32_t>(value >> 32));
    return StepResult::Ok;
}

// --- data processing --------------------------------------------------------
//
// The modified-immediate and shifted-register groups share one table of
// sixteen operations, `disasm.DP_OPS`, and differ only in where the second
// operand comes from. So both decode their operand and hand it here.

StepResult data_processing(Cpu& cpu, unsigned op, bool setflags, unsigned rn,
                           unsigned rd, Shifted operand) {
    const bool compare = rd == kPc && setflags;
    if (rd == kPc && !compare) {
        return StepResult::Unimplemented;   // a branch by arithmetic: UNPREDICTABLE
    }
    // Two operations read no Rn at all when it is PC: ORR becomes MOV and ORN
    // becomes MVN. Everywhere else, Rn = PC is UNPREDICTABLE (`ADR` is the
    // plain-immediate group's, not this one's).
    const bool from_pc = rn == kPc && (op == 2 || op == 3);
    if (rn == kPc && !from_pc) {
        return StepResult::Unimplemented;
    }
    // The compare forms exist only for AND, EOR, ADD and SUB. Rd = PC with S
    // on any other operation is UNPREDICTABLE.
    if (compare && op != 0 && op != 4 && op != 8 && op != 13) {
        return StepResult::Unimplemented;
    }
    const uint32_t left = from_pc ? 0u : cpu.reg(rn);
    const uint32_t right = operand.value;

    uint32_t logical = 0;
    switch (op) {
        case 0: logical = left & right; break;                        // AND, TST
        case 1: logical = left & ~right; break;                       // BIC
        case 2: logical = from_pc ? right : (left | right); break;    // ORR, MOV
        case 3: logical = from_pc ? ~right : (left | ~right); break;  // ORN, MVN
        case 4: logical = left ^ right; break;                        // EOR, TEQ
        default: {
            Sum sum{};
            switch (op) {
                case 8: sum = add_with_carry(left, right, false); break;       // ADD, CMN
                case 10: sum = add_with_carry(left, right, cpu.c()); break;    // ADC
                case 11: sum = add_with_carry(left, ~right, cpu.c()); break;   // SBC
                case 13: sum = add_with_carry(left, ~right, true); break;      // SUB, CMP
                case 14: sum = add_with_carry(~left, right, true); break;      // RSB
                default: return StepResult::Unimplemented;  // the holes
            }
            if (!compare) {
                cpu.set_reg(rd, sum.value);
            }
            if (setflags) {
                cpu.set_nz(sum.value);
                cpu.set_c(sum.carry);
                cpu.set_v(sum.overflow);
            }
            return StepResult::Ok;
        }
    }
    if (!compare) {
        cpu.set_reg(rd, logical);
    }
    if (setflags) {
        cpu.set_nz(logical);
        cpu.set_c(operand.carry);
    }
    return StepResult::Ok;
}

StepResult modified_immediate(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    const uint32_t imm12 = (bits(hw1, 10, 10) << 11) | (bits(hw2, 14, 12) << 8) | bits(hw2, 7, 0);
    Shifted operand{};
    if (!expand_immediate(imm12, cpu.c(), operand)) {
        return StepResult::Unimplemented;
    }
    return data_processing(cpu, bits(hw1, 8, 5), bit(hw1, 4), bits(hw1, 3, 0),
                           bits(hw2, 11, 8), operand);
}

StepResult shifted_register(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    if (bit(hw2, 15)) {
        return StepResult::Unimplemented;
    }
    const unsigned rm = bits(hw2, 3, 0);
    if (rm == kPc) {
        return StepResult::Unimplemented;
    }
    const unsigned amount = (bits(hw2, 14, 12) << 2) | bits(hw2, 7, 6);
    if (bits(hw1, 8, 5) == 0b0110) {
        return pack_halfword(cpu, hw1, hw2);
    }
    const Shifted operand = shift_immediate(cpu.reg(rm), bits(hw2, 5, 4), amount, cpu.c());
    return data_processing(cpu, bits(hw1, 8, 5), bit(hw1, 4), bits(hw1, 3, 0),
                           bits(hw2, 11, 8), operand);
}

/// The plain-binary-immediate group: `ADDW`, `SUBW`, `MOVW`, `MOVT` and the
/// bitfield operations. None of them sets flags.
StepResult plain_immediate(Cpu& cpu, uint16_t hw1, uint16_t hw2, uint32_t address) {
    const unsigned op = bits(hw1, 8, 4);
    const unsigned rn = bits(hw1, 3, 0);
    const unsigned rd = bits(hw2, 11, 8);
    if (rd == kPc) {
        return StepResult::Unimplemented;
    }
    const uint32_t imm12 = (bits(hw1, 10, 10) << 11) | (bits(hw2, 14, 12) << 8) | bits(hw2, 7, 0);
    switch (op) {
        case 0b00000:                                                   // ADDW
        case 0b01010:                                                   // SUBW
            if (rn == kPc && rd == kSp) {
                return StepResult::Unimplemented;   // ADR to SP is UNPREDICTABLE
            }
            {
                // ADR when Rn is PC, which reads as `Align(PC, 4)`.
                const uint32_t base = rn == kPc ? literal_base(address) : cpu.reg(rn);
                cpu.set_reg(rd, op == 0 ? base + imm12 : base - imm12);
            }
            return StepResult::Ok;
        case 0b00100:                                                   // MOVW
            cpu.set_reg(rd, (rn << 12) | imm12);
            return StepResult::Ok;
        case 0b01100:                                                   // MOVT
            cpu.set_reg(rd, (cpu.reg(rd) & 0xFFFFu) | (((rn << 12) | imm12) << 16));
            return StepResult::Ok;
        default:
            break;
    }
    // The bitfields leave two bits of the encoding that must be zero, the
    // same two `disasm._wide_plain_immediate` checks before naming one.
    if ((hw2 & 0x8020u) != 0 || bit(hw1, 10)) {
        return StepResult::Unimplemented;
    }
    const unsigned lsb = (bits(hw2, 14, 12) << 2) | bits(hw2, 7, 6);
    const unsigned tail = bits(hw2, 4, 0);
    if (op == 0b10100 || op == 0b11100) {                               // SBFX, UBFX
        const unsigned width = tail + 1;
        if (rn == kPc || lsb + width > 32) {
            return StepResult::Unimplemented;
        }
        const uint32_t field = (cpu.reg(rn) >> lsb) & low_mask(width);
        cpu.set_reg(rd, op == 0b10100 ? sign_extend_bits(field, width) : field);
        return StepResult::Ok;
    }
    if (op == 0b10110) {                                                // BFI, BFC
        // `tail` is the msb here, not a width: the one bitfield encoding that
        // names both ends of the field rather than one end and a length.
        if (tail < lsb) {
            return StepResult::Unimplemented;
        }
        const uint32_t mask = low_mask(tail - lsb + 1) << lsb;
        const uint32_t insert = rn == kPc ? 0u : (cpu.reg(rn) << lsb);
        cpu.set_reg(rd, (cpu.reg(rd) & ~mask) | (insert & mask));
        return StepResult::Ok;
    }
    if (op == 0b10000 || op == 0b10010 || op == 0b11000 || op == 0b11010) {
        return saturate(cpu, bit(op, 3), bit(op, 1), rn, rd, lsb, tail);   // SSAT, USAT
    }
    return StepResult::Unimplemented;
}

/// The SYSm values `MRS` and `MSR` accept that read or write xPSR: APSR,
/// IAPSR, EAPSR, XPSR, IPSR, EPSR and IEPSR. 4 is not one of them.
bool is_xpsr(unsigned sysm) { return sysm < 8 && sysm != 4; }

constexpr unsigned kSysmMsp = 8;
constexpr unsigned kSysmPsp = 9;
constexpr unsigned kSysmPrimask = 16;
constexpr unsigned kSysmBasepri = 17;
constexpr unsigned kSysmBasepriMax = 18;
constexpr unsigned kSysmFaultmask = 19;
constexpr unsigned kSysmControl = 20;

/// Is `sysm` a special register this profile has? Armv6-M allocates the
/// xPSR group, MSP, PSP, PRIMASK and CONTROL (DDI0419 B5.2.2); Armv7-M adds
/// BASEPRI, BASEPRI_MAX and FAULTMASK between the last two (OH-365).
bool allocated(const Cpu& cpu, unsigned sysm) {
    if (is_xpsr(sysm) || sysm == kSysmMsp || sysm == kSysmPsp ||
        sysm == kSysmPrimask || sysm == kSysmControl) {
        return true;
    }
    return cpu.profile() == Profile::V7EM && sysm >= kSysmBasepri && sysm <= kSysmFaultmask;
}

/// CONTROL's bits (B1.4.4).
constexpr uint32_t kControlNpriv = 1u << 0;
constexpr uint32_t kControlSpsel = 1u << 1;
constexpr uint32_t kControlFpca = 1u << 2;

/// `MRS Rd, <spec_reg>` (B5.2.2). From xPSR: IPSR where SYSm[0] is set, and
/// the flags where SYSm[2] is clear; EPSR always reads as zero. MSP and PSP
/// read whichever is not R13 from its bank; PRIMASK and FAULTMASK are one bit
/// each; BASEPRI_MAX reads BASEPRI; CONTROL is SPSEL and FPCA, nPRIV being
/// always clear. Any other SYSm is unallocated and refused (OH-288), and so
/// is one this profile does not have. Armv6-M's CONTROL has no FPCA, and its
/// IPSR is six bits wide, which every exception number it takes fits in.
StepResult move_from_special(Cpu& cpu, uint16_t hw2) {
    const unsigned rd = bits(hw2, 11, 8);
    const unsigned sysm = bits(hw2, 7, 0);
    if (bad_reg(rd) || !allocated(cpu, sysm)) {
        return StepResult::Unimplemented;   // UNPREDICTABLE
    }
    uint32_t value = 0;
    if (is_xpsr(sysm)) {
        if (bit(sysm, 0)) value |= cpu.scs().ipsr & kIcsrVectActive;
        if (!bit(sysm, 2)) value |= cpu.apsr();
    } else if (sysm == kSysmMsp) {
        value = cpu.msp();
    } else if (sysm == kSysmPsp) {
        value = cpu.psp();
    } else if (sysm == kSysmPrimask) {
        value = cpu.scs().primask ? 1u : 0u;
    } else if (sysm == kSysmBasepri || sysm == kSysmBasepriMax) {
        value = cpu.scs().basepri;
    } else if (sysm == kSysmFaultmask) {
        value = cpu.scs().faultmask ? 1u : 0u;
    } else if (sysm == kSysmControl) {
        value = (cpu.spsel() ? kControlSpsel : 0u) |
                (cpu.profile() == Profile::V7EM && cpu.fpca() ? kControlFpca : 0u);
    } else {
        return StepResult::Unimplemented;
    }
    cpu.set_reg(rd, value);
    return StepResult::Ok;
}

/// `MSR <spec_reg>, Rn` (B5.2.3). Into xPSR, mask[1] writes N Z C V Q and
/// mask[0] writes GE[3:0], and only where SYSm[2] is clear: IPSR and EPSR
/// ignore the write. A mask of 00, or of anything but 10 for a SYSm without
/// APSR in it, is UNPREDICTABLE. This core runs privileged throughout, so
/// every write below is a privileged one:
///
/// - MSP and PSP are written whole, wherever SPSEL has put each. The low two
///   bits are kept, as every other write to SP here keeps them and as Unicorn
///   does; firmware writes an aligned stack.
/// - PRIMASK and FAULTMASK take bit 0. The architecture keeps a handler at
///   priority -1 or below -- NMI, HardFault -- from setting FAULTMASK; this
///   core takes neither, so the write is the bit, and clearing it is a write
///   of zero from anywhere, as `__set_FAULTMASK(0)` expects.
/// - BASEPRI keeps the bits a priority field implements. BASEPRI_MAX writes
///   it only to raise the priority: nonzero, and below BASEPRI or with
///   BASEPRI zero, compared on the implemented bits, so a write whose
///   implemented bits are all clear cannot turn masking off.
/// - CONTROL: SPSEL only in Thread mode, since Handler mode always runs on
///   MSP; FPCA always. **Setting nPRIV is refused**, with nothing written:
///   it would make Thread mode unprivileged, and a core with no unprivileged
///   model would carry on as if it held.
///
/// Any other SYSm is refused, as for `MRS`. Armv6-M's encoding has no mask:
/// the field is fixed at 10, and anything else there is UNPREDICTABLE. Nor
/// has its CONTROL an FPCA to write (DDI0419 B5.2.3).
StepResult move_to_special(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    const unsigned rn = bits(hw1, 3, 0);
    const unsigned mask = bits(hw2, 11, 10);
    const unsigned sysm = bits(hw2, 7, 0);
    const bool v7em = cpu.profile() == Profile::V7EM;
    if (bad_reg(rn) || mask == 0 || (mask != 2 && (sysm > 3 || !v7em)) ||
        !allocated(cpu, sysm)) {
        return StepResult::Unimplemented;   // UNPREDICTABLE
    }
    const uint32_t value = cpu.reg(rn);
    if (is_xpsr(sysm)) {
        if (!bit(sysm, 2)) {
            uint32_t written = 0;
            if (bit(mask, 1)) written |= kFlagN | kFlagZ | kFlagC | kFlagV | kFlagQ;
            if (bit(mask, 0)) written |= kApsrGe;
            cpu.set_apsr((cpu.apsr() & ~written) | (value & written));
        }
    } else if (sysm == kSysmMsp) {
        cpu.set_msp(value);
    } else if (sysm == kSysmPsp) {
        cpu.set_psp(value);
    } else if (sysm == kSysmPrimask) {
        cpu.scs().primask = (value & 1u) != 0;
    } else if (sysm == kSysmBasepri) {
        cpu.scs().basepri = static_cast<uint8_t>(value & cpu.priority_mask());
    } else if (sysm == kSysmBasepriMax) {
        const uint8_t raised = static_cast<uint8_t>(value & cpu.priority_mask());
        uint8_t& basepri = cpu.scs().basepri;
        if (raised != 0 && (basepri == 0 || raised < basepri)) {
            basepri = raised;
        }
    } else if (sysm == kSysmFaultmask) {
        cpu.scs().faultmask = (value & 1u) != 0;
    } else if (sysm == kSysmControl) {
        if ((value & kControlNpriv) != 0) {
            return StepResult::Unimplemented;
        }
        if (cpu.scs().ipsr == 0) {
            cpu.set_spsel((value & kControlSpsel) != 0);
        }
        if (v7em) {
            cpu.set_fpca((value & kControlFpca) != 0);
        }
    } else {
        return StepResult::Unimplemented;
    }
    return StepResult::Ok;
}

/// The miscellaneous-control group (A5.3.4): `B<c>.W`'s encoding with a
/// condition of 1110 or 1111. `MSR`, `MRS`, the hints, and `CLREX` and the
/// barriers. Every bit the architecture fixes is checked, so nothing
/// near-miss is run as its neighbour.
///
/// The hints all retire as `NOP`, as the narrow ones do in `exec.cc` and for
/// the reason given there; the architecture asks the same of an unallocated
/// one. The barriers are no-ops on a core that retires every access before
/// the next instruction and has no cache. What is refused: the wide `CPS`,
/// which Armv7-M does not have; `UDF.W` and the rest of the undefined space;
/// and what `move_from_special` and `move_to_special` refuse.
StepResult system(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    if (bit(hw2, 13) || bit(hw1, 10)) {
        return StepResult::Unimplemented;   // UDF.W, and undefined
    }
    if ((hw1 & 0xFFF0u) == 0xF380u && (hw2 & 0x0300u) == 0) {
        return move_to_special(cpu, hw1, hw2);
    }
    if (hw1 == 0xF3EFu) {
        return move_from_special(cpu, hw2);
    }
    if (hw1 == 0xF3AFu && (hw2 & 0x0F00u) == 0) {
        return StepResult::Ok;              // NOP, YIELD, WFE, WFI, SEV, DBG
    }
    if (hw1 == 0xF3BFu && (hw2 & 0x0F00u) == 0x0F00u) {
        switch (bits(hw2, 7, 4)) {
        case 0x2:
            if (bits(hw2, 3, 0) != 0xF) break;
            cpu.clear_exclusive();          // CLREX
            return StepResult::Ok;
        case 0x4: case 0x5: case 0x6:       // DSB, DMB, ISB
            return StepResult::Ok;
        default:
            break;
        }
    }
    return StepResult::Unimplemented;
}

// --- branches ---------------------------------------------------------------

StepResult branch(Cpu& cpu, uint16_t hw1, uint16_t hw2, uint32_t address,
                  bool in_it, bool last_in_it) {
    const uint32_t s = bit(hw1, 10);
    const uint32_t j1 = bit(hw2, 13);
    const uint32_t j2 = bit(hw2, 11);
    const uint32_t imm11 = bits(hw2, 10, 0);
    const bool link = bit(hw2, 14);
    const bool wide_form = bit(hw2, 12);
    const uint32_t base = address + 4;

    if (!link && !wide_form) {
        // B<c>.W, T3 -- or, with a condition of 1110 or 1111, the
        // miscellaneous-control group.
        const unsigned condition = bits(hw1, 9, 6);
        if (condition >= 0xE) {
            return system(cpu, hw1, hw2);
        }
        if (in_it) {
            return StepResult::Unimplemented;
        }
        if (condition_holds(cpu, condition)) {
            const uint32_t offset = sign_extend_bits(
                (s << 20) | (j2 << 19) | (j1 << 18) | (bits(hw1, 5, 0) << 12) | (imm11 << 1), 21);
            cpu.set_reg(kPc, base + offset);
        }
        return StepResult::Ok;
    }
    if (link && !wide_form) {
        return StepResult::Unimplemented;   // BLX immediate: to Arm state, which M-profile lacks
    }
    // B.W and BL. Both are allowed inside an IT block only as its last
    // instruction; anywhere earlier they are UNPREDICTABLE.
    if (in_it && !last_in_it) {
        return StepResult::Unimplemented;
    }
    // `I = NOT(J EOR S)`; see `disasm._wide_branch` for why it is not J.
    const uint32_t i1 = 1u - (j1 ^ s);
    const uint32_t i2 = 1u - (j2 ^ s);
    const uint32_t offset = sign_extend_bits(
        (s << 24) | (i1 << 23) | (i2 << 22) | (bits(hw1, 9, 0) << 12) | (imm11 << 1), 25);
    if (link) {
        cpu.set_reg(kLr, base | 1u);
    }
    cpu.set_reg(kPc, base + offset);
    return StepResult::Ok;
}

// --- memory ---------------------------------------------------------------
//
// **No alignment checks**, which is the V6M core's memory model and is
// deliberate there for the reason cpu.h gives: `read_word` and its kin are
// byte-wise and work at any offset. On an M4 that is right for the single
// loads and stores, which are permitted unaligned, and wrong for `LDM`,
// `STM`, `LDRD` and `STRD`, which take a UsageFault -- a fault this core does
// not model. A compiler never emits one unaligned, so the difference shows
// only in a program that is already broken.

/// Every word read before any register is written, so a fault partway down
/// the list leaves the register file as it was -- the `StepResult` contract.
StepResult load_store_multiple(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    const unsigned op = bits(hw1, 8, 7);
    const bool writeback = bit(hw1, 5);
    const bool load = bit(hw1, 4);
    const unsigned rn = bits(hw1, 3, 0);
    const uint32_t list = hw2;
    if ((op != 0b01 && op != 0b10) || rn == kPc || list == 0) {
        return StepResult::Unimplemented;
    }
    if (writeback && (list & (1u << rn))) {
        return StepResult::Unimplemented;   // UNPREDICTABLE, and filtered from the vectors
    }
    if (!load && (list & (1u << kPc))) {
        return StepResult::Unimplemented;   // storing PC is UNPREDICTABLE
    }
    unsigned count = 0;
    for (unsigned i = 0; i < 16; ++i) {
        count += (list >> i) & 1u;
    }
    const uint32_t start = cpu.reg(rn);
    const uint32_t lowest = op == 0b01 ? start : start - 4u * count;
    const uint32_t after = op == 0b01 ? start + 4u * count : start - 4u * count;

    if (!load) {
        // Every word or none, as a load sets every register or none: a word
        // that refuses partway leaves the ones below it unwritten (OH-292).
        uint32_t words[16] = {};
        unsigned n = 0;
        for (unsigned i = 0; i < 16; ++i) {
            if (list & (1u << i)) words[n++] = cpu.reg(i);
        }
        if (!cpu.write_words(lowest, words, n)) return StepResult::MemoryFault;
        if (writeback) {
            cpu.set_reg(rn, after);
        }
        return StepResult::Ok;
    }

    uint32_t words[16] = {};
    uint32_t at = lowest;
    for (unsigned i = 0; i < 16; ++i) {
        if (list & (1u << i)) {
            if (!cpu.read_word(at, words[i])) return StepResult::MemoryFault;
            at += 4;
        }
    }
    for (unsigned i = 0; i < 15; ++i) {
        if (list & (1u << i)) {
            cpu.set_reg(i, words[i]);
        }
    }
    // The base before PC, as `POP {pc}` does in exec.cc: a `POP.W` that
    // returns from an exception unstacks from SP, and has to unstack from the
    // SP that is past the words it just popped.
    if (writeback) {
        cpu.set_reg(rn, after);
    }
    if (list & (1u << kPc)) {
        return write_pc_or_return(cpu, words[kPc]);
    }
    return StepResult::Ok;
}

/// `TBB [Rn, Rm]` and `TBH [Rn, Rm, LSL #1]`: a forward branch by twice the
/// byte or halfword at the index. With Rn = PC the table follows the
/// instruction, and PC reads as the address plus 4 -- not aligned, unlike a
/// literal load, since the table's entries are as wide as their own alignment.
StepResult table_branch(Cpu& cpu, uint16_t hw1, uint16_t hw2, uint32_t address,
                        bool in_it, bool last_in_it) {
    const unsigned rn = bits(hw1, 3, 0);
    const unsigned rm = bits(hw2, 3, 0);
    if (rn == kSp || bad_reg(rm) || (in_it && !last_in_it)) {
        return StepResult::Unimplemented;   // UNPREDICTABLE
    }
    const uint32_t base = rn == kPc ? address + 4 : cpu.reg(rn);
    uint32_t entry = 0;
    if (bit(hw2, 4)) {
        uint16_t half = 0;
        if (!cpu.read_halfword(base + (cpu.reg(rm) << 1), half)) return StepResult::MemoryFault;
        entry = half;
    } else {
        uint8_t byte = 0;
        if (!cpu.read_byte_checked(base + cpu.reg(rm), byte)) return StepResult::MemoryFault;
        entry = byte;
    }
    cpu.set_reg(kPc, address + 4 + 2 * entry);
    return StepResult::Ok;
}

/// `LDREX`, `STREX` and their byte and halfword forms, against the local
/// monitor in `Cpu::exclusive`. Only the outcomes the architecture fixes are
/// executed: a load marks, a store with the monitor clear fails without
/// writing, and a store to exactly what was marked succeeds. Everything else
/// is refused -- see the cases below for which and why.
StepResult exclusive(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    const bool load = bit(hw1, 4);
    const unsigned rn = bits(hw1, 3, 0);
    const unsigned rt = bits(hw2, 15, 12);
    unsigned size = 4;
    uint32_t offset = bits(hw2, 7, 0) << 2;
    unsigned rd = bits(hw2, 11, 8);
    if (bit(hw1, 7)) {
        // The byte and halfword forms. op3 = 0111 is LDREXD and STREXD, which
        // Armv7-M does not have; 0000 and 0001 are the table branches.
        const unsigned op3 = bits(hw2, 7, 4);
        if ((op3 != 0b0100 && op3 != 0b0101) || bits(hw2, 11, 8) != 0xF) {
            return StepResult::Unimplemented;
        }
        size = op3 == 0b0100 ? 1u : 2u;
        offset = 0;
        rd = bits(hw2, 3, 0);
        if (load && rd != 0xF) {
            return StepResult::Unimplemented;
        }
    } else if (load && rd != 0xF) {
        return StepResult::Unimplemented;
    }
    if (rn == kPc || bad_reg(rt)) {
        return StepResult::Unimplemented;   // UNPREDICTABLE
    }
    const uint32_t at = cpu.reg(rn) + offset;
    if (at % size != 0) {
        // An exclusive is never unaligned: it takes a UsageFault, which this
        // core does not model (see the note above `load_store_multiple`).
        return StepResult::Unimplemented;
    }
    if (load) {
        uint32_t value = 0;
        if (size == 4) {
            if (!cpu.read_word(at, value)) return StepResult::MemoryFault;
        } else if (size == 2) {
            uint16_t half = 0;
            if (!cpu.read_halfword(at, half)) return StepResult::MemoryFault;
            value = half;
        } else {
            uint8_t byte = 0;
            if (!cpu.read_byte_checked(at, byte)) return StepResult::MemoryFault;
            value = byte;
        }
        cpu.set_reg(rt, value);
        cpu.mark_exclusive(at, size);
        return StepResult::Ok;
    }
    if (bad_reg(rd) || rd == rn || rd == rt) {
        return StepResult::Unimplemented;   // UNPREDICTABLE
    }
    const Cpu::Exclusive monitor = cpu.exclusive();
    if (monitor.open && (monitor.address != at || monitor.size != size)) {
        // A store to somewhere other than what was marked: whether it
        // succeeds is IMPLEMENTATION DEFINED, and UNPREDICTABLE at a
        // different size (Armv7-M A3.4). Both oracles fail the first and
        // part on the second, and neither is the M4's own answer.
        return StepResult::Unimplemented;
    }
    if (monitor.open) {
        const uint32_t value = cpu.reg(rt);
        const bool stored = size == 4 ? cpu.write_word(at, value)
                          : size == 2 ? cpu.write_halfword(at, static_cast<uint16_t>(value))
                                      : cpu.write_byte_checked(at, static_cast<uint8_t>(value));
        if (!stored) return StepResult::MemoryFault;
    }
    cpu.set_reg(rd, monitor.open ? 0u : 1u);
    cpu.clear_exclusive();
    return StepResult::Ok;
}

StepResult load_store_dual(Cpu& cpu, uint16_t hw1, uint16_t hw2, uint32_t address) {
    const bool pre = bit(hw1, 8);
    const bool up = bit(hw1, 7);
    const bool writeback = bit(hw1, 5);
    const bool load = bit(hw1, 4);
    const unsigned rn = bits(hw1, 3, 0);
    const unsigned rt = bits(hw2, 15, 12);
    const unsigned rt2 = bits(hw2, 11, 8);
    if (!pre && !writeback) {
        return exclusive(cpu, hw1, hw2);    // the table branches are decoded before this
    }
    // Rn = PC is `LDRD (literal)`, and only a load and only without
    // writeback; anything else naming PC is UNPREDICTABLE.
    if ((rn == kPc && (!load || writeback)) || rt == kPc || rt2 == kPc ||
        (load && rt == rt2)) {
        return StepResult::Unimplemented;
    }
    if (writeback && (rn == rt || rn == rt2)) {
        return StepResult::Unimplemented;
    }
    const uint32_t offset = bits(hw2, 7, 0) << 2;
    const uint32_t base = rn == kPc ? literal_base(address) : cpu.reg(rn);
    const uint32_t moved = up ? base + offset : base - offset;
    const uint32_t at = pre ? moved : base;
    if (load) {
        uint32_t first = 0;
        uint32_t second = 0;
        if (!cpu.read_word(at, first) || !cpu.read_word(at + 4, second)) {
            return StepResult::MemoryFault;
        }
        cpu.set_reg(rt, first);
        cpu.set_reg(rt2, second);
    } else {
        // Two words, so both or neither, as STM's are (OH-292).
        const uint32_t words[2] = {cpu.reg(rt), cpu.reg(rt2)};
        if (!cpu.write_words(at, words, 2)) {
            return StepResult::MemoryFault;
        }
    }
    if (writeback) {
        cpu.set_reg(rn, moved);
    }
    return StepResult::Ok;
}

/// LDR/STR, byte, halfword and word, signed and not, in their three shapes.
/// See `disasm._wide_load_store_single` for the shapes.
StepResult load_store_single(Cpu& cpu, uint16_t hw1, uint16_t hw2, uint32_t address) {
    const bool sign = bit(hw1, 8);
    const bool imm12_form = bit(hw1, 7);
    const unsigned size = bits(hw1, 6, 5);  // 0 byte, 1 halfword, 2 word
    const bool load = bit(hw1, 4);
    const unsigned rn = bits(hw1, 3, 0);
    const unsigned rt = bits(hw2, 15, 12);
    if (size == 3 || (sign && (!load || size == 2))) {
        return StepResult::Unimplemented;
    }
    if (rn == kPc) {
        // The literal forms: `[PC, #+/-imm12]`, U in hw1[7] where every other
        // shape keeps the imm12-or-not bit. There is no store to a literal.
        if (!load) {
            return StepResult::Unimplemented;
        }
        if (rt == kPc && size != 2) {
            // PLD and PLI (literal), and the two unallocated hints in the
            // halfword slots, which the ARM says to treat as NOPs. Nothing
            // here caches, so a preload is a NOP too.
            return StepResult::Ok;
        }
    } else if (rt == kPc && (!load || size != 2)) {
        // A byte or halfword "load" into PC is a preload hint (PLD, PLI), and
        // a store of PC is UNPREDICTABLE.
        return StepResult::Unimplemented;
    }

    const uint32_t base = rn == kPc ? literal_base(address) : cpu.reg(rn);
    uint32_t at = base;
    uint32_t moved = base;
    bool writeback = false;
    if (rn == kPc) {
        at = imm12_form ? base + bits(hw2, 11, 0) : base - bits(hw2, 11, 0);
    } else if (imm12_form) {
        at = base + bits(hw2, 11, 0);
    } else if (bit(hw2, 11)) {
        const bool pre = bit(hw2, 10);
        const bool up = bit(hw2, 9);
        writeback = bit(hw2, 8);
        if (!pre && !writeback) {
            return StepResult::Unimplemented;
        }
        const uint32_t offset = bits(hw2, 7, 0);
        moved = up ? base + offset : base - offset;
        at = pre ? moved : base;
    } else {
        if (bits(hw2, 11, 6) != 0) {
            return StepResult::Unimplemented;
        }
        const unsigned rm = bits(hw2, 3, 0);
        if (rm == kPc) {
            return StepResult::Unimplemented;
        }
        at = base + (cpu.reg(rm) << bits(hw2, 5, 4));
    }
    if (writeback && rn == rt) {
        return StepResult::Unimplemented;   // UNPREDICTABLE
    }

    if (!load) {
        const uint32_t value = cpu.reg(rt);
        bool ok = false;
        switch (size) {
            case 0: ok = cpu.write_byte_checked(at, static_cast<uint8_t>(value)); break;
            case 1: ok = cpu.write_halfword(at, static_cast<uint16_t>(value)); break;
            default: ok = cpu.write_word(at, value); break;
        }
        if (!ok) return StepResult::MemoryFault;
        if (writeback) cpu.set_reg(rn, moved);
        return StepResult::Ok;
    }

    uint32_t value = 0;
    switch (size) {
        case 0: {
            uint8_t byte = 0;
            if (!cpu.read_byte_checked(at, byte)) return StepResult::MemoryFault;
            value = sign ? sign_extend_bits(byte, 8) : byte;
            break;
        }
        case 1: {
            uint16_t half = 0;
            if (!cpu.read_halfword(at, half)) return StepResult::MemoryFault;
            value = sign ? sign_extend_bits(half, 16) : half;
            break;
        }
        default:
            if (!cpu.read_word(at, value)) return StepResult::MemoryFault;
            break;
    }
    if (writeback) cpu.set_reg(rn, moved);
    if (rt == kPc) {
        return write_pc_or_return(cpu, value);
    }
    cpu.set_reg(rt, value);
    return StepResult::Ok;
}

// --- the register group: shifts by register, extends, CLZ, REV -----------

/// `sxtb16`/`uxtb16`'s operation, and the accumulating forms', per halfword.
uint32_t per_halfword(uint32_t accumulate, uint32_t rotated, bool is_signed) {
    const uint32_t low = is_signed ? sign_extend_bits(rotated & 0xFFu, 8) : (rotated & 0xFFu);
    const uint32_t high = is_signed ? sign_extend_bits((rotated >> 16) & 0xFFu, 8)
                                    : ((rotated >> 16) & 0xFFu);
    const uint32_t lo16 = ((accumulate & 0xFFFFu) + low) & 0xFFFFu;
    const uint32_t hi16 = ((accumulate >> 16) + high) & 0xFFFFu;
    return lo16 | (hi16 << 16);
}

uint32_t reverse_bits(uint32_t value) {
    uint32_t out = 0;
    for (unsigned i = 0; i < 32; ++i) {
        out = (out << 1) | ((value >> i) & 1u);
    }
    return out;
}

StepResult register_group(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    if (bits(hw2, 15, 12) != 0xF) {
        return StepResult::Unimplemented;
    }
    const unsigned rn = bits(hw1, 3, 0);
    const unsigned rd = bits(hw2, 11, 8);
    const unsigned rm = bits(hw2, 3, 0);
    const unsigned kind = bits(hw2, 7, 4);
    const unsigned op = bits(hw1, 6, 4);
    if (rd == kPc || rm == kPc) {
        return StepResult::Unimplemented;
    }

    if (!bit(hw1, 7) && kind == 0) {                       // LSL/LSR/ASR/ROR.W Rd, Rn, Rm
        if (rn == kPc) return StepResult::Unimplemented;
        const Shifted shifted =
            shift_register(cpu.reg(rn), bits(hw1, 6, 5), cpu.reg(rm), cpu.c());
        cpu.set_reg(rd, shifted.value);
        if (bit(hw1, 4)) {
            cpu.set_nz(shifted.value);
            cpu.set_c(shifted.carry);
        }
        return StepResult::Ok;
    }
    if (!bit(hw1, 7) && (kind >> 2) == 0b10) {             // the extends
        if (op > 5) return StepResult::Unimplemented;
        const uint32_t rotated = ror(cpu.reg(rm), bits(hw2, 5, 4) * 8u, false).value;
        const bool accumulate = rn != kPc;
        const uint32_t base = accumulate ? cpu.reg(rn) : 0u;
        uint32_t result = 0;
        switch (op) {
            case 0: result = base + sign_extend_bits(rotated, 16); break;    // SXT(A)H
            case 1: result = base + (rotated & 0xFFFFu); break;              // UXT(A)H
            case 2: result = per_halfword(base, rotated, true); break;       // SXT(A)B16
            case 3: result = per_halfword(base, rotated, false); break;      // UXT(A)B16
            case 4: result = base + sign_extend_bits(rotated, 8); break;     // SXT(A)B
            default: result = base + (rotated & 0xFFu); break;               // UXT(A)B
        }
        cpu.set_reg(rd, result);
        return StepResult::Ok;
    }
    // CLZ and the REV family name their one operand twice, in hw1[3:0] and
    // hw2[3:0]. The two must agree; where they do not the encoding is
    // UNPREDICTABLE, and the generator dropped every such case.
    if (bit(hw1, 7) && kind == 0b1000 && op == 0b011) {    // CLZ
        if (rn != rm) return StepResult::Unimplemented;
        const uint32_t value = cpu.reg(rm);
        unsigned zeros = 0;
        while (zeros < 32 && !bit(value, 31 - zeros)) {
            ++zeros;
        }
        cpu.set_reg(rd, zeros);
        return StepResult::Ok;
    }
    if (bit(hw1, 7) && op == 0b001 && (kind >> 2) == 0b10) {
        if (rn != rm) return StepResult::Unimplemented;
        const uint32_t v = cpu.reg(rm);
        uint32_t result = 0;
        switch (kind & 3u) {
            case 0:                                                           // REV
                result = (v >> 24) | ((v >> 8) & 0xFF00u) | ((v << 8) & 0xFF0000u) | (v << 24);
                break;
            case 1:                                                           // REV16
                result = ((v >> 8) & 0x00FF00FFu) | ((v << 8) & 0xFF00FF00u);
                break;
            case 2: result = reverse_bits(v); break;                          // RBIT
            default:                                                          // REVSH
                result = sign_extend_bits(((v & 0xFFu) << 8) | ((v >> 8) & 0xFFu), 16);
                break;
        }
        cpu.set_reg(rd, result);
        return StepResult::Ok;
    }
    if (bad_reg(rn) || bad_reg(rd) || bad_reg(rm)) {
        return StepResult::Unimplemented;
    }
    if (bit(hw1, 7) && !bit(kind, 3)) {
        return parallel(cpu, op, kind, rd, cpu.reg(rn), cpu.reg(rm));
    }
    if (bit(hw1, 7) && op == 0b000 && (kind >> 2) == 0b10) {
        return saturating_add(cpu, kind & 3u, rd, cpu.reg(rn), cpu.reg(rm));
    }
    if (bit(hw1, 7) && op == 0b010 && kind == 0b1000) {   // SEL
        const uint32_t ge = bits(cpu.apsr(), 19, 16);
        uint32_t result = 0;
        for (unsigned i = 0; i < 4; ++i) {
            const uint32_t from = bit(ge, i) ? cpu.reg(rn) : cpu.reg(rm);
            result |= from & (0xFFu << (8 * i));
        }
        cpu.set_reg(rd, result);
        return StepResult::Ok;
    }
    return StepResult::Unimplemented;
}

// --- multiply and divide ------------------------------------------------------

StepResult multiply(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    const bool long_form = bit(hw1, 7);
    const unsigned op = bits(hw1, 6, 4);
    const unsigned rn = bits(hw1, 3, 0);
    const unsigned ra = bits(hw2, 15, 12);
    const unsigned rd = bits(hw2, 11, 8);
    const unsigned rm = bits(hw2, 3, 0);
    const unsigned kind = bits(hw2, 7, 4);
    if (rn == kPc || rm == kPc || rd == kPc) {
        return StepResult::Unimplemented;
    }
    const uint32_t left = cpu.reg(rn);
    const uint32_t right = cpu.reg(rm);

    if (!long_form) {
        if (bits(hw2, 7, 6) != 0) return StepResult::Unimplemented;
        if (op != 0) return dsp_multiply(cpu, op, bits(hw2, 5, 4), rn, ra, rd, rm);
        const uint32_t product = left * right;
        if (kind == 0) {                                     // MUL, MLA
            cpu.set_reg(rd, ra == kPc ? product : product + cpu.reg(ra));
            return StepResult::Ok;
        }
        if (kind == 1 && ra != kPc) {                        // MLS
            cpu.set_reg(rd, cpu.reg(ra) - product);
            return StepResult::Ok;
        }
        return StepResult::Unimplemented;
    }

    const unsigned low = ra;
    const unsigned high = rd;
    if (kind == 0 && (op == 0 || op == 2 || op == 4 || op == 6)) {
        if (low == kPc || low == high) return StepResult::Unimplemented;
        const bool is_signed = op == 0 || op == 4;
        uint64_t result = is_signed
            ? static_cast<uint64_t>(static_cast<int64_t>(static_cast<int32_t>(left)) *
                                    static_cast<int64_t>(static_cast<int32_t>(right)))
            : static_cast<uint64_t>(left) * static_cast<uint64_t>(right);
        if (op >= 4) {                                       // SMLAL, UMLAL
            result += (static_cast<uint64_t>(cpu.reg(high)) << 32) | cpu.reg(low);
        }
        cpu.set_reg(low, static_cast<uint32_t>(result));
        cpu.set_reg(high, static_cast<uint32_t>(result >> 32));
        return StepResult::Ok;
    }
    if (kind == 0xF && (op == 1 || op == 3) && low == kPc) {
        // **Divide by zero is zero**, because CCR.DIV_0_TRP resets clear and
        // this core does not model setting it. INT_MIN / -1 overflows, and the
        // architecture defines that result as INT_MIN rather than trapping --
        // which C++ would not do for us: in C++ it is undefined behaviour.
        uint32_t quotient = 0;
        if (right != 0) {
            if (op == 3) {
                quotient = left / right;
            } else if (left == 0x80000000u && right == 0xFFFFFFFFu) {
                quotient = 0x80000000u;
            } else {
                quotient = static_cast<uint32_t>(static_cast<int32_t>(left) /
                                                 static_cast<int32_t>(right));
            }
        }
        cpu.set_reg(high, quotient);
        return StepResult::Ok;
    }
    return dsp_long_multiply(cpu, op, kind, rn, low, high, rm);
}

}  // namespace

StepResult execute_system_v6m(Cpu& cpu, uint16_t first, uint16_t second) {
    // op2 = hw2[14:12] is 000 for all five (DDI0419 A5.3.1), and hw2[15] is
    // set in every 32-bit encoding.
    if ((second & 0xF000u) != 0x8000u) {
        return StepResult::Unimplemented;
    }
    const bool msr = (first & 0xFFF0u) == 0xF380u;
    const bool mrs = first == 0xF3EFu;
    const unsigned barrier = bits(second, 7, 4);
    const bool barriers = first == 0xF3BFu && barrier >= 0x4 && barrier <= 0x6;
    if (!msr && !mrs && !barriers) {
        return StepResult::Unimplemented;   // the wide hints, CLREX: Armv7-M's
    }
    return system(cpu, first, second);
}

StepResult execute_thumb2(Cpu& cpu, uint16_t first, uint16_t second,
                          uint32_t address, bool in_it, bool last_in_it) {
    const unsigned op1 = bits(first, 12, 11);
    if (op1 == 0b10) {
        if (bit(second, 15)) {
            return branch(cpu, first, second, address, in_it, last_in_it);
        }
        return bit(first, 9) ? plain_immediate(cpu, first, second, address)
                             : modified_immediate(cpu, first, second);
    }
    if (op1 == 0b01 && bits(first, 10, 4) == 0b0001101 && bits(second, 15, 5) == 0x780) {
        return table_branch(cpu, first, second, address, in_it, last_in_it);
    }
    if (op1 == 0b01 && bits(first, 10, 9) == 0b00) {
        return bit(first, 6) ? load_store_dual(cpu, first, second, address)
                             : load_store_multiple(cpu, first, second);
    }
    if (op1 == 0b01 && bits(first, 10, 9) == 0b01) {
        return shifted_register(cpu, first, second);
    }
    if (op1 == 0b11) {
        if (bits(first, 10, 9) == 0b00) {
            return load_store_single(cpu, first, second, address);
        }
        if (bits(first, 10, 8) == 0b010) {
            return register_group(cpu, first, second);
        }
        const unsigned group = bits(first, 10, 7);
        if (group == 0b0110 || group == 0b0111) {
            return multiply(cpu, first, second);
        }
    }
    // op1 = 01 or 11 with hw1[10] set is the coprocessor space. CP10 and
    // CP11 there are the FPU (OH-271); any other coprocessor is absent.
    if (is_vfp(first, second)) {
        return execute_vfp(cpu, first, second, address);
    }
    return StepResult::Unimplemented;
}

}  // namespace cortexm0
