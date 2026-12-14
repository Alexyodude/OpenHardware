// OpenHardware — the FPv4-SP floating-point extension, Armv7E-M (OH-271).
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// The decode is ARM DDI0403E A6, "Floating-point instructions", group for
// group; the arithmetic is softfloat.cc, never the host's.
//
// ## Order, which is the part a program can see
//
// Every instruction here runs ExecuteFPCheck (B1.5.x) before it does
// anything, and that check has side effects:
//
//   1. **CPACR.** CP10 not granting access is a NOCP UsageFault -- for every
//      encoding in the CP10/CP11 space, double precision included, since the
//      access check precedes the decode on silicon.
//   2. **Lazy preservation.** FPCCR.LSPACT set means an exception reserved
//      room for S0-S15 and FPSCR at FPCAR and did not fill it; the first FP
//      instruction fills it and clears LSPACT.
//   3. **FPCA.** FPCCR.ASPEN set and CONTROL.FPCA clear loads FPSCR's control
//      bits from FPDSCR and sets FPCA: this context now owns FP state.
//
// `step` promises that a result other than `Ok` leaves the processor as it
// was, so everything that can refuse -- the decode, alignment, every address
// the instruction or the preservation will touch -- is decided before step 2
// writes anything. That includes a memory-mapped register that would refuse
// a write after an earlier one was accepted, which `STM` shared until both
// asked every word first (`Cpu::write_words`, OH-292).

#include "vfp.h"

#include "softfloat.h"

namespace cortexm0 {
namespace {

namespace sf = softfloat;

inline uint32_t bits(uint32_t value, unsigned high, unsigned low) {
    return (value >> low) & ((1u << (high - low + 1)) - 1u);
}

inline bool bit(uint32_t value, unsigned n) { return ((value >> n) & 1u) != 0; }

/// S0-S15 and FPSCR, the words PreserveFPState writes at FPCAR.
constexpr uint32_t kPreservedWords = 17;
constexpr uint32_t kFpscrNzcv = sf::kFpscrN | sf::kFpscrZ | sf::kFpscrC | sf::kFpscrV;

/// Only CP10 is read. CPACR's CP11 field is meant to be set to the same value,
/// and the ARM ARM makes a CP10/CP11 mismatch UNPREDICTABLE (B3.2.20), so
/// following CP10 alone is one of the behaviours it allows.
bool cp10_granted(const Cpu& cpu) {
    const uint32_t cp10 = (cpu.scs().cpacr >> kCpacrCp10Shift) & 3u;
    return cp10 == 0b01u || cp10 == 0b11u;  // privileged-only or full; the core is privileged
}

bool accessible(const Cpu& cpu, uint32_t address) {
    return cpu.is_mapped(address) || cpu.in_range(address, 4);
}

/// Steps 2 and 3 above, once everything else is known to succeed.
StepResult begin(Cpu& cpu) {
    SystemControl& scs = cpu.scs();
    if (scs.fpccr & kFpccrLspact) {
        // All seventeen or none. An `accessible` check came first here and
        // the writes' own results were dropped, so a mapped word that refused
        // -- a stream on no gate -- went unwritten while the step carried on
        // as if S0-S15 and FPSCR were preserved (OH-292).
        uint32_t words[kPreservedWords] = {};
        for (unsigned i = 0; i < 16; ++i) {
            words[i] = cpu.sreg(i);
        }
        words[16] = cpu.fpscr();
        if (!cpu.write_words(scs.fpcar, words, kPreservedWords)) {
            return StepResult::MemoryFault;
        }
        scs.fpccr &= ~kFpccrLspact;
    }
    if ((scs.fpccr & kFpccrAspen) && !cpu.fpca()) {
        cpu.set_fpscr((cpu.fpscr() & ~kFpdscrWritable) | (scs.fpdscr & kFpdscrWritable));
        cpu.set_fpca(true);
    }
    return StepResult::Ok;
}

/// A single-precision register index from a four-bit field and its fifth bit,
/// which the encoding puts below it: Sd = Vd:D.
inline unsigned single(uint32_t four, bool low) { return (four << 1) | (low ? 1u : 0u); }

/// VLDR, VSTR, VLDM, VSTM, VPUSH and VPOP. A double register is the pair of
/// singles it aliases, low word first, so both widths move words into S.
StepResult load_store(Cpu& cpu, uint16_t hw1, uint16_t hw2, uint32_t address) {
    const bool p = bit(hw1, 8);
    const bool u = bit(hw1, 7);
    const bool w = bit(hw1, 5);
    const bool load = bit(hw1, 4);
    const unsigned rn = bits(hw1, 3, 0);
    const bool dbl = bit(hw2, 8);
    const uint32_t imm8 = bits(hw2, 7, 0);

    unsigned first = 0;
    if (dbl) {
        if (bit(hw1, 6)) return StepResult::Unimplemented;  // D16-D31: FPv4-SP has sixteen
        first = 2u * bits(hw2, 15, 12);
    } else {
        first = single(bits(hw2, 15, 12), bit(hw1, 6));
    }

    uint32_t start = 0;
    uint32_t words = 0;
    bool writeback = false;
    uint32_t after = 0;
    if (p && !w) {
        // VLDR / VSTR. A PC base is the literal form, word-aligned; storing to
        // one is UNPREDICTABLE in Thumb.
        if (rn == kPc && !load) return StepResult::Unimplemented;
        const uint32_t base = rn == kPc ? ((address + 4u) & ~3u) : cpu.reg(rn);
        start = u ? base + 4u * imm8 : base - 4u * imm8;
        words = dbl ? 2u : 1u;
    } else if ((!p && u) || (p && !u && w)) {
        // VLDM / VSTM, increment after or decrement before with writeback.
        if (rn == kPc) return StepResult::Unimplemented;
        if (dbl && (imm8 & 1u)) return StepResult::Unimplemented;  // FLDMX/FSTMX
        words = imm8;
        if (words == 0 || first + words > Cpu::kSingleRegisters) {
            return StepResult::Unimplemented;
        }
        if (dbl && words / 2u > 16u) return StepResult::Unimplemented;
        start = u ? cpu.reg(rn) : cpu.reg(rn) - 4u * imm8;
        writeback = w;
        after = u ? cpu.reg(rn) + 4u * imm8 : start;
    } else {
        return StepResult::Unimplemented;
    }

    // ExecuteFPCheck -- lazy preservation into FPCAR -- comes before the
    // access on the part, and after these checks here. The swap is on
    // purpose: a fault after `begin` had filled the frame would leave the
    // processor changed, which `step`'s contract forbids.
    if (start & 3u) return StepResult::UsageFault;  // UNALIGNED: no FP access permits it
    // A store asks each word whether it would take its value, not only
    // whether it is there: a mapped word can be present and refuse (OH-292).
    // The values are read now, and `begin` cannot change them -- it writes
    // FPSCR and memory, never S0-S31 -- nor change any word's answer, which
    // depends on the map and the value alone.
    uint32_t values[Cpu::kSingleRegisters] = {};
    for (uint32_t i = 0; i < words; ++i) {
        if (load) {
            if (!accessible(cpu, start + 4u * i)) return StepResult::MemoryFault;
        } else {
            values[i] = cpu.sreg(first + i);
            if (!cpu.accepts_word(start + 4u * i, values[i])) return StepResult::MemoryFault;
        }
    }
    const StepResult entered = begin(cpu);
    if (entered != StepResult::Ok) return entered;

    if (load) {
        for (uint32_t i = 0; i < words; ++i) {
            if (!cpu.read_word(start + 4u * i, values[i])) return StepResult::MemoryFault;
        }
        for (uint32_t i = 0; i < words; ++i) {
            cpu.set_sreg(first + i, values[i]);
        }
    } else if (!cpu.write_words(start, values, words)) {
        return StepResult::MemoryFault;
    }
    if (writeback) cpu.set_reg(rn, after);
    return StepResult::Ok;
}

/// VMOV between two core registers and two singles, or one double.
StepResult transfer64(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    const bool to_core = bit(hw1, 4);
    const unsigned t2 = bits(hw1, 3, 0);
    const unsigned t = bits(hw2, 15, 12);
    if (bits(hw2, 7, 6) != 0 || !bit(hw2, 4)) return StepResult::Unimplemented;
    unsigned m = 0;
    if (bit(hw2, 8)) {
        if (bit(hw2, 5)) return StepResult::Unimplemented;  // D16-D31
        m = 2u * bits(hw2, 3, 0);
    } else {
        m = single(bits(hw2, 3, 0), bit(hw2, 5));
        if (m == 31) return StepResult::Unimplemented;
    }
    if (t == kSp || t == kPc || t2 == kSp || t2 == kPc || (to_core && t == t2)) {
        return StepResult::Unimplemented;
    }
    const StepResult entered = begin(cpu);
    if (entered != StepResult::Ok) return entered;
    if (to_core) {
        cpu.set_reg(t, cpu.sreg(m));
        cpu.set_reg(t2, cpu.sreg(m + 1));
    } else {
        cpu.set_sreg(m, cpu.reg(t));
        cpu.set_sreg(m + 1, cpu.reg(t2));
    }
    return StepResult::Ok;
}

/// VMOV core<->single, VMOV core<->scalar, VMRS and VMSR.
StepResult transfer32(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    const unsigned a = bits(hw1, 7, 5);
    const bool to_core = bit(hw1, 4);
    const unsigned t = bits(hw2, 15, 12);
    if (bits(hw2, 3, 0) != 0) return StepResult::Unimplemented;

    if (!bit(hw2, 8)) {
        if (bits(hw2, 6, 5) != 0) return StepResult::Unimplemented;
        if (a == 0b000) {
            if (t == kSp || t == kPc) return StepResult::Unimplemented;
            const unsigned n = single(bits(hw1, 3, 0), bit(hw2, 7));
                    const StepResult entered = begin(cpu);
            if (entered != StepResult::Ok) return entered;
            if (to_core) {
                cpu.set_reg(t, cpu.sreg(n));
            } else {
                cpu.set_sreg(n, cpu.reg(t));
            }
            return StepResult::Ok;
        }
        if (a == 0b111) {
            // VMRS / VMSR, FPSCR only: FPv4-SP has no FPSID, MVFR or FPEXC
            // reachable this way.
            if (bits(hw1, 3, 0) != 0b0001 || bit(hw2, 7)) return StepResult::Unimplemented;
            if (t == kSp || (!to_core && t == kPc)) return StepResult::Unimplemented;
                    const StepResult entered = begin(cpu);
            if (entered != StepResult::Ok) return entered;
            if (!to_core) {
                cpu.set_fpscr(cpu.reg(t));
            } else if (t == kPc) {
                cpu.set_apsr((cpu.apsr() & ~kFpscrNzcv) | (cpu.fpscr() & kFpscrNzcv));
            } else {
                cpu.set_reg(t, cpu.fpscr());
            }
            return StepResult::Ok;
        }
        return StepResult::Unimplemented;
    }

    // A 32-bit scalar, Dd[x], which is S[2d + x]. Everything else with C set
    // is VDUP or a narrower lane, both Advanced SIMD.
    if (bit(hw1, 7) || bit(hw1, 6) || bits(hw2, 6, 5) != 0) return StepResult::Unimplemented;
    if (bit(hw2, 7)) return StepResult::Unimplemented;  // D16-D31
    if (t == kSp || t == kPc) return StepResult::Unimplemented;
    const unsigned s = 2u * bits(hw1, 3, 0) + (bit(hw1, 5) ? 1u : 0u);
    const StepResult entered = begin(cpu);
    if (entered != StepResult::Ok) return entered;
    if (to_core) {
        cpu.set_reg(t, cpu.sreg(s));
    } else {
        cpu.set_sreg(s, cpu.reg(t));
    }
    return StepResult::Ok;
}

/// VFPExpandImm for 32 bits: sign, NOT(b6), b6 five times, b5:b0, zeros.
inline uint32_t expand_imm(uint32_t imm8) {
    const bool b6 = bit(imm8, 6);
    return (bit(imm8, 7) ? 0x80000000u : 0u) | (b6 ? 0x3E000000u : 0x40000000u) |
           ((imm8 & 0x3Fu) << 19);
}

/// The data-processing group's opc1 = 1x11 corner: VMOV immediate and the
/// two-register operations.
StepResult other(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    const unsigned d = single(bits(hw2, 15, 12), bit(hw1, 6));
    const unsigned m = single(bits(hw2, 3, 0), bit(hw2, 5));
    const bool t = bit(hw2, 7);  // opc3's high bit; its low bit is hw2[6]

    if (!bit(hw2, 6)) {
        if (bit(hw2, 7) || bit(hw2, 5)) return StepResult::Unimplemented;
            const StepResult entered = begin(cpu);
        if (entered != StepResult::Ok) return entered;
        cpu.set_sreg(d, expand_imm((bits(hw1, 3, 0) << 4) | bits(hw2, 3, 0)));
        return StepResult::Ok;
    }

    const unsigned opc2 = bits(hw1, 3, 0);
    enum class Op { Mov, Abs, Neg, Sqrt, HalfToSingle, SingleToHalf, Compare, CompareZero,
                    FromInt, ToInt, Fixed };
    Op op;
    unsigned fixed_size = 0;
    unsigned fixed_frac = 0;
    if (opc2 == 0b0000) {
        op = t ? Op::Abs : Op::Mov;
    } else if (opc2 == 0b0001) {
        op = t ? Op::Sqrt : Op::Neg;
    } else if ((opc2 & 0b1110) == 0b0010) {
        op = bit(opc2, 0) ? Op::SingleToHalf : Op::HalfToSingle;
    } else if (opc2 == 0b0100) {
        op = Op::Compare;
    } else if (opc2 == 0b0101) {
        if (bits(hw2, 3, 0) != 0 || bit(hw2, 5)) return StepResult::Unimplemented;
        op = Op::CompareZero;
    } else if (opc2 == 0b1000) {
        op = Op::FromInt;
    } else if ((opc2 & 0b1110) == 0b1100) {
        op = Op::ToInt;
    } else if ((opc2 & 0b1010) == 0b1010) {
        // Fixed point, in place on Sd: frac = size - imm4:i, and a negative
        // one is UNPREDICTABLE.
        fixed_size = t ? 32u : 16u;
        const unsigned imm = (bits(hw2, 3, 0) << 1) | (bit(hw2, 5) ? 1u : 0u);
        if (imm > fixed_size) return StepResult::Unimplemented;
        fixed_frac = fixed_size - imm;
        op = Op::Fixed;
    } else {
        return StepResult::Unimplemented;  // 0111 is single<->double; 0110 and 1001 are undefined
    }

    const StepResult entered = begin(cpu);
    if (entered != StepResult::Ok) return entered;
    uint32_t fpscr = cpu.fpscr();
    const uint32_t sm = cpu.sreg(m);
    uint32_t result = 0;
    switch (op) {
    case Op::Mov: result = sm; break;
    case Op::Abs: result = sf::abs(sm); break;
    case Op::Neg: result = sf::neg(sm); break;
    case Op::Sqrt: result = sf::sqrt(sm, fpscr); break;
    case Op::HalfToSingle:
        result = sf::half_to_single(static_cast<uint16_t>(t ? sm >> 16 : sm), fpscr);
        break;
    case Op::SingleToHalf: {
        const uint32_t half = sf::single_to_half(sm, fpscr);
        const uint32_t old = cpu.sreg(d);
        result = t ? (old & 0x0000FFFFu) | (half << 16) : (old & 0xFFFF0000u) | half;
        break;
    }
    case Op::Compare:
    case Op::CompareZero: {
        const uint32_t nzcv =
            sf::compare(cpu.sreg(d), op == Op::Compare ? sm : 0u, t, fpscr);
        cpu.set_fpscr((fpscr & ~kFpscrNzcv) | (nzcv & kFpscrNzcv));
        return StepResult::Ok;
    }
    case Op::FromInt:
        result = sf::from_fixed(sm, 32, 0, !t, false, fpscr);
        break;
    case Op::ToInt:
        result = sf::to_fixed(sm, 32, 0, !bit(opc2, 0), t, fpscr);
        break;
    case Op::Fixed: {
        const bool is_unsigned = bit(opc2, 0);
        const uint32_t sd = cpu.sreg(d);
        result = bit(opc2, 2)
                     ? sf::to_fixed(sd, fixed_size, fixed_frac, is_unsigned, true, fpscr)
                     : sf::from_fixed(sd, fixed_size, fixed_frac, is_unsigned, true, fpscr);
        break;
    }
    }
    cpu.set_sreg(d, result);
    cpu.set_fpscr(fpscr);
    return StepResult::Ok;
}

/// The three-register data-processing group, single precision.
StepResult data_processing(Cpu& cpu, uint16_t hw1, uint16_t hw2) {
    if (bit(hw2, 8)) return StepResult::Unimplemented;  // double precision: FPv4-SP has none
    const unsigned opc = (bit(hw1, 7) ? 4u : 0u) | bits(hw1, 5, 4);
    if (opc == 0b111) return other(cpu, hw1, hw2);
    const bool op = bit(hw2, 6);
    if (opc == 0b100 && op) return StepResult::Unimplemented;

    const StepResult entered = begin(cpu);
    if (entered != StepResult::Ok) return entered;

    const unsigned d = single(bits(hw2, 15, 12), bit(hw1, 6));
    const uint32_t sn = cpu.sreg(single(bits(hw1, 3, 0), bit(hw2, 7)));
    const uint32_t sm = cpu.sreg(single(bits(hw2, 3, 0), bit(hw2, 5)));
    const uint32_t sd = cpu.sreg(d);
    uint32_t fpscr = cpu.fpscr();
    uint32_t result = 0;
    switch (opc) {
    case 0b000: {  // VMLA, VMLS: two roundings, as the ARM ARM writes them
        const uint32_t product = sf::mul(sn, sm, fpscr);
        result = sf::add(sd, op ? sf::neg(product) : product, fpscr);
        break;
    }
    case 0b001: {  // VNMLS, VNMLA
        const uint32_t product = sf::mul(sn, sm, fpscr);
        result = sf::add(sf::neg(sd), op ? sf::neg(product) : product, fpscr);
        break;
    }
    case 0b010:  // VMUL, VNMUL
        result = sf::mul(sn, sm, fpscr);
        if (op) result = sf::neg(result);
        break;
    case 0b011:  // VADD, VSUB
        result = op ? sf::sub(sn, sm, fpscr) : sf::add(sn, sm, fpscr);
        break;
    case 0b100:  // VDIV
        result = sf::div(sn, sm, fpscr);
        break;
    case 0b101:  // VFNMS, VFNMA
        result = sf::mul_add(sf::neg(sd), op ? sf::neg(sn) : sn, sm, fpscr);
        break;
    default:  // 0b110: VFMA, VFMS
        result = sf::mul_add(sd, op ? sf::neg(sn) : sn, sm, fpscr);
        break;
    }
    cpu.set_sreg(d, result);
    cpu.set_fpscr(fpscr);
    return StepResult::Ok;
}

}  // namespace

StepResult execute_vfp(Cpu& cpu, uint16_t hw1, uint16_t hw2, uint32_t address) {
    if (!cp10_granted(cpu)) return StepResult::UsageFault;
    if (bits(hw1, 9, 8) != 0b10) {
        // 0xEC and 0xED: extension register load/store and 64-bit transfers.
        if (bits(hw1, 8, 5) == 0b0010) return transfer64(cpu, hw1, hw2);
        return load_store(cpu, hw1, hw2, address);
    }
    return bit(hw2, 4) ? transfer32(cpu, hw1, hw2) : data_processing(cpu, hw1, hw2);
}

}  // namespace cortexm0
