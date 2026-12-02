// OpenHardware — taking a Cortex-M exception, and coming back from one.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.

#include "exception.h"

namespace cortexm0 {
namespace {

/// Offsets of the eight stacked words from the frame pointer.
constexpr uint32_t kFrameBytes = 0x20;
constexpr uint32_t kFrameR0 = 0x00;
constexpr uint32_t kFrameR1 = 0x04;
constexpr uint32_t kFrameR2 = 0x08;
constexpr uint32_t kFrameR3 = 0x0C;
constexpr uint32_t kFrameR12 = 0x10;
constexpr uint32_t kFrameLr = 0x14;
constexpr uint32_t kFrameReturnAddress = 0x18;
constexpr uint32_t kFrameXpsr = 0x1C;

/// The bit of SP that an eight-byte alignment forces to zero.
constexpr uint32_t kFrameAlignBit = 4u;

/// The extended frame a Cortex-M4F stacks when CONTROL.FPCA is set (ARM
/// DDI0403E B1.5.7, PushStack): the eight words above, then S0-S15, FPSCR,
/// and one reserved word that keeps the frame a multiple of eight bytes.
constexpr uint32_t kExtendedFrameBytes = 0x68;
constexpr uint32_t kFrameS0 = 0x20;
constexpr uint32_t kFrameFpscr = 0x60;
constexpr unsigned kStackedSingles = 16;

/// EXC_RETURN bit 4, clear when the frame is the extended one. It is
/// NOT(CONTROL.FPCA) at entry, and return sets FPCA back from it.
constexpr uint32_t kExcReturnStandardFrame = 1u << 4;

/// Whether this core has the FP extension at all. Armv6-M's EXC_RETURN has
/// bit 4 set by definition, and a value with it clear is not a return there.
bool has_fp(const Cpu& cpu) { return cpu.profile() == Profile::V7EM; }

/// UpdateFPCCR (B1.5.7): what lazy stacking records so the first FP
/// instruction in the handler can fill the space it reserved. The core is
/// always privileged, so USER is clear; HardFault is always ready, as nothing
/// here runs at priority -1 or below; the configurable faults are never
/// enabled, as no SHCSR is modelled, so their RDY bits stay clear.
void record_lazy_frame(Cpu& cpu, uint32_t frame) {
    SystemControl& scs = cpu.scs();
    scs.fpcar = (frame + kFrameS0) & kFpcarWritable;
    scs.fpccr &= ~(kFpccrUser | kFpccrThread | kFpccrHfrdy | kFpccrBfrdy |
                   kFpccrMmrdy | kFpccrMonrdy);
    scs.fpccr |= kFpccrLspact | kFpccrHfrdy | (scs.ipsr == 0 ? kFpccrThread : 0u);
}

}  // namespace

bool EnterException(Cpu& cpu, unsigned number) {
    const uint32_t sp = cpu.reg(kSp);
    // A context that has used the FPU has its caller-saved FP registers
    // stacked too, or reserved for later under FPCCR.LSPEN.
    const bool extended = has_fp(cpu) && cpu.fpca();
    // Whether SP has to move to reach an eight-byte boundary is decided from
    // where it is *now*, and recorded in the frame so return can undo exactly
    // this and not something that looks like it. Both frame sizes are
    // multiples of eight, so the answer is the same for either.
    const bool realigned = (sp & kFrameAlignBit) != 0;
    const uint32_t frame =
        (sp - (extended ? kExtendedFrameBytes : kFrameBytes)) & ~kFrameAlignBit;
    const bool lazy = extended && (cpu.scs().fpccr & kFpccrLspen) != 0;

    // xPSR as the architecture assembles it: the flags, EPSR.T -- always set,
    // because Armv6-M has no ARM state to return to -- the alignment bit, and
    // the exception number that was running.
    const uint32_t xpsr = cpu.apsr() | kEpsrThumb |
                          (realigned ? kXpsrFrameAlign : 0u) |
                          (cpu.scs().ipsr & kIcsrVectActive);

    // **Nothing is committed until all eight words are written.** A stack
    // pointing at a region that does not exist would otherwise leave the
    // machine half-entered: SP moved, some words stored, PC still in the
    // interrupted code. Writing to a local frame pointer and only then moving
    // SP keeps the failure a clean one.
    const bool stacked =
        cpu.write_word(frame + kFrameR0, cpu.reg(0)) &&
        cpu.write_word(frame + kFrameR1, cpu.reg(1)) &&
        cpu.write_word(frame + kFrameR2, cpu.reg(2)) &&
        cpu.write_word(frame + kFrameR3, cpu.reg(3)) &&
        cpu.write_word(frame + kFrameR12, cpu.reg(12)) &&
        cpu.write_word(frame + kFrameLr, cpu.reg(kLr)) &&
        cpu.write_word(frame + kFrameReturnAddress, cpu.reg(kPc) & ~1u) &&
        cpu.write_word(frame + kFrameXpsr, xpsr);
    if (!stacked) {
        return false;
    }
    // Under LSPEN the FP part is only reserved: nothing is written, and an
    // unmapped reservation faults where the architecture says it does -- at
    // the handler's first FP instruction, which fills it (`vfp.cc`).
    if (extended && !lazy) {
        for (unsigned i = 0; i < kStackedSingles; ++i) {
            if (!cpu.write_word(frame + kFrameS0 + 4u * i, cpu.sreg(i))) {
                return false;
            }
        }
        if (!cpu.write_word(frame + kFrameFpscr, cpu.fpscr())) {
            return false;
        }
    }

    uint32_t handler = 0;
    if (!cpu.read_word(cpu.scs().vector_table + 4u * number, handler)) {
        return false;
    }

    cpu.set_reg(kSp, frame);
    // Handler mode always runs on the main stack, so the EXC_RETURN a handler
    // sees says which mode it came *from*. The nested value is unreachable
    // with one exception source and is produced anyway, because it is what the
    // architecture puts there and a handler is entitled to read it. Bit 4
    // says which frame is under it.
    const uint32_t exc_return =
        cpu.scs().ipsr == 0 ? kExcReturnThread : kExcReturnHandler;
    cpu.set_reg(kLr, extended ? exc_return & ~kExcReturnStandardFrame : exc_return);
    if (lazy) {
        record_lazy_frame(cpu, frame);
    }
    // The handler is a new context, which has not used the FPU yet. Its first
    // FP instruction sets FPCA again, and loads FPSCR's controls from FPDSCR.
    cpu.set_fpca(false);
    cpu.scs().ipsr = number;
    // The vector's low bit is the Thumb bit and is not part of the address.
    // Armv6-M has no other state, so a vector with it clear is a fault on real
    // silicon; masking it here matches what the oracle does and keeps a badly
    // built vector table from becoming an unaligned fetch instead.
    cpu.set_reg(kPc, handler & ~1u);
    // ClearExclusiveLocal, as the architecture's ExceptionEntry does, so a
    // handler cannot complete the exclusive the code it interrupted opened.
    cpu.clear_exclusive();
    return true;
}

bool ReturnFromException(Cpu& cpu, uint32_t exc_return) {
    const uint32_t kind = exc_return & 0xFu;
    if (kind != (kExcReturnThread & 0xFu) && kind != (kExcReturnHandler & 0xFu)) {
        // 0b1101 is "return to Thread mode on the process stack", and this core
        // banks no process stack. Refusing is the loud answer; treating it as
        // the main stack would unstack a frame from somewhere nothing put one.
        return false;
    }
    const bool extended = (exc_return & kExcReturnStandardFrame) == 0;
    if (extended && !has_fp(cpu)) {
        // Armv6-M has no extended frame; the part faults rather than guess.
        return false;
    }

    const uint32_t frame = cpu.reg(kSp);
    uint32_t r0 = 0, r1 = 0, r2 = 0, r3 = 0, r12 = 0, lr = 0, pc = 0, xpsr = 0;
    const bool unstacked =
        cpu.read_word(frame + kFrameR0, r0) &&
        cpu.read_word(frame + kFrameR1, r1) &&
        cpu.read_word(frame + kFrameR2, r2) &&
        cpu.read_word(frame + kFrameR3, r3) &&
        cpu.read_word(frame + kFrameR12, r12) &&
        cpu.read_word(frame + kFrameLr, lr) &&
        cpu.read_word(frame + kFrameReturnAddress, pc) &&
        cpu.read_word(frame + kFrameXpsr, xpsr);
    if (!unstacked) {
        return false;
    }
    // PopStack: a frame whose FP part was reserved and never filled -- LSPACT
    // still set, because the handler ran no FP instruction -- holds nothing to
    // read back, and the registers are still the interrupted context's.
    const bool lazy_unfilled = extended && (cpu.scs().fpccr & kFpccrLspact) != 0;
    uint32_t singles[kStackedSingles] = {};
    uint32_t fpscr = 0;
    if (extended && !lazy_unfilled) {
        for (unsigned i = 0; i < kStackedSingles; ++i) {
            if (!cpu.read_word(frame + kFrameS0 + 4u * i, singles[i])) {
                return false;
            }
        }
        if (!cpu.read_word(frame + kFrameFpscr, fpscr)) {
            return false;
        }
    }

    if (extended) {
        if (lazy_unfilled) {
            cpu.scs().fpccr &= ~kFpccrLspact;
        } else {
            for (unsigned i = 0; i < kStackedSingles; ++i) {
                cpu.set_sreg(i, singles[i]);
            }
            cpu.set_fpscr(fpscr);
        }
    }
    if (has_fp(cpu)) {
        cpu.set_fpca(extended);
    }
    cpu.set_reg(0, r0);
    cpu.set_reg(1, r1);
    cpu.set_reg(2, r2);
    cpu.set_reg(3, r3);
    cpu.set_reg(12, r12);
    cpu.set_reg(kLr, lr);
    cpu.set_reg(kPc, pc & ~1u);
    cpu.set_apsr(xpsr);
    // Put back the four bytes entry took to align the frame, if it took them.
    cpu.set_reg(kSp, (frame + (extended ? kExtendedFrameBytes : kFrameBytes)) |
                         ((xpsr & kXpsrFrameAlign) ? kFrameAlignBit : 0u));
    // **IPSR comes from the frame, not from `exc_return`.** The two agree --
    // a frame stacked from Thread mode carries zero and its EXC_RETURN says
    // Thread -- and the frame is the one that keeps agreeing once exceptions
    // nest, because it names *which* exception was interrupted rather than
    // only whether one was.
    cpu.scs().ipsr = xpsr & kIcsrVectActive;
    // ClearExclusiveLocal, as ExceptionReturn does: a `STREX` resumed after a
    // handler ran fails, and the code retries its read-modify-write.
    cpu.clear_exclusive();
    return true;
}

bool ServicePending(Cpu& cpu) {
    const SystemControl& scs = cpu.scs();
    if (!scs.systick_pending || scs.primask) {
        return false;
    }
    if (scs.ipsr != 0) {
        // Already in a handler. SysTick cannot pre-empt itself, and the request
        // stays pending rather than being dropped, so it is taken the moment
        // the handler returns. Dropping it would lose a millisecond of
        // `millis()` every time a tick landed inside its own handler.
        return false;
    }
    if (!EnterException(cpu, kExceptionSysTick)) {
        return false;
    }
    // Cleared only once the frame is actually on the stack. Clearing first and
    // then failing to stack would lose the tick entirely.
    cpu.scs().systick_pending = false;
    return true;
}

}  // namespace cortexm0
