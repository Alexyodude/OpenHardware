// OpenHardware — taking a Cortex-M exception, and coming back from one.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.

#include "exception.h"

#include <algorithm>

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

/// EXC_RETURN bits 27:5, which are all ones in every valid one (B1.5.8). The
/// top nibble is what makes it EXC_RETURN at all, `kExcReturnBase`; bits 4:0
/// are the frame type and the mode and stack returned to.
constexpr uint32_t kExcReturnOnes = 0x0FFFFFE0u;

/// Whether this core has the FP extension at all. Armv6-M's EXC_RETURN has
/// bit 4 set by definition, and a value with it clear is not a return there.
bool has_fp(const Cpu& cpu) { return cpu.profile() == Profile::V7EM; }

/// UpdateFPCCR (B1.5.7): what lazy stacking records so the first FP
/// instruction in the handler can fill the space it reserved. The core is
/// always privileged, so USER is clear; HardFault is always ready, as nothing
/// is entered from priority -1 -- FAULTMASK holds off every exception this
/// core takes, so it is never set when one is stacked; the configurable
/// faults are never enabled, as no SHCSR is modelled, so their RDY bits stay
/// clear.
void record_lazy_frame(Cpu& cpu, uint32_t frame) {
    SystemControl& scs = cpu.scs();
    scs.fpcar = (frame + kFrameS0) & kFpcarWritable;
    scs.fpccr &= ~(kFpccrUser | kFpccrThread | kFpccrHfrdy | kFpccrBfrdy |
                   kFpccrMmrdy | kFpccrMonrdy);
    scs.fpccr |= kFpccrLspact | kFpccrHfrdy | (scs.ipsr == 0 ? kFpccrThread : 0u);
}

/// The priority of exception `number`, as its register holds it: lower runs
/// first. Only the configurable exceptions this core takes have one.
unsigned priority_of(const Cpu& cpu, unsigned number) {
    const SystemControl& scs = cpu.scs();
    switch (number) {
        case kExceptionSvcall:
            return scs.handler_priority[0] >> 24;
        case kExceptionPendsv:
            return (scs.handler_priority[1] >> 16) & 0xFFu;
        case kExceptionSysTick:
            return scs.handler_priority[1] >> 24;
        default:
            return scs.irq_priority[number - kExceptionIrq0];
    }
}

/// The execution priority, B1.5.4: FAULTMASK raises it to -1 and PRIMASK to
/// 0; otherwise it is the highest -- numerically lowest -- of a nonzero
/// BASEPRI and the priority of any active exception, and in Thread mode with
/// neither it is 256, below everything. BASEPRI and each active priority count
/// only as their group, the bits above `PRIGROUP` (OH-312, OH-288).
///
/// That is the whole of grouping. The result is a multiple of the group's
/// size, so a pending exception's group is above it exactly when its full
/// priority is, and the comparison against the full value stays right; and
/// the subpriority still orders the pending exceptions among themselves.
///
/// Signed, because -1 is a priority: every comparison against it has to be
/// one in which nothing configurable is higher.
int execution_priority(const Cpu& cpu) {
    const SystemControl& scs = cpu.scs();
    if (scs.faultmask) {
        return -1;
    }
    if (scs.primask) {
        return 0;
    }
    const unsigned group = ~((2u << scs.prigroup) - 1u);
    unsigned priority = scs.basepri != 0 ? scs.basepri & group : 256u;
    for (unsigned number = 0; number < kExceptionCount; ++number) {
        if (scs.active[number]) {
            priority = std::min(priority, priority_of(cpu, number) & group);
        }
    }
    return static_cast<int>(priority);
}

bool any_active_but(const Cpu& cpu, unsigned number) {
    for (unsigned other = 0; other < kExceptionCount; ++other) {
        if (other != number && cpu.scs().active[other]) {
            return true;
        }
    }
    return false;
}

/// External interrupt `line` is both enabled and pending.
bool irq_due(const SystemControl& scs, unsigned line) {
    const uint32_t bit = 1u << (line % 32u);
    return (scs.irq_enabled[line / 32u] & scs.irq_pending[line / 32u] & bit) != 0;
}

}  // namespace

bool EnterException(Cpu& cpu, unsigned number) {
    // R13 is the stack in use, so the frame goes on the process stack when
    // Thread mode was running on it (B1.5.6 PushStack) with no question asked
    // here; only EXC_RETURN and the switch to MSP below need to know.
    const bool from_process = cpu.spsel();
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

    // **The vector is read before a word of the frame is written** (OH-293).
    // The architecture's ExceptionEntry calls PushStack and then
    // ExceptionTaken, which reads it (ARM DDI0403E B1.5.6), so a table it
    // cannot read is a fault taken with the frame already on the stack. This core takes no such fault; it stops,
    // and a stop promises the caller the state it can restart from -- which
    // a frame written below SP is not, whatever SP says. Entry used to stack
    // first and read second, so a bad VTOR changed memory and reported that
    // it had changed nothing.
    //
    // The order is observable in one case only: a vector table inside the
    // frame being stacked, where the part would read back a stacked word.
    // That table is already overwritten by the entry that reads it, so no
    // program depends on what it answers.
    uint32_t handler = 0;
    if (!cpu.read_word(cpu.scs().vector_table + 4u * number, handler)) {
        return false;
    }

    // **Nothing is committed until the whole frame is written, and none of it
    // is written until every word of it would be.** A stack pointing at a
    // region that does not exist would otherwise leave the machine
    // half-entered: SP moved, some words stored, PC still in the interrupted
    // code. Writing to a local frame pointer and only then moving SP kept
    // registers clean; `write_words` keeps memory clean too, including the
    // case a range check cannot see -- a mapped word that refuses (OH-292).
    //
    // The words are in frame order, so the FP part follows the basic frame
    // with no gap: S0 at +0x20 is the ninth word and FPSCR at +0x60 the
    // twenty-fifth. The reserved word at +0x64 is not written.
    //
    // Under LSPEN the FP part is only reserved: nothing is written, and an
    // unmapped reservation faults where the architecture says it does -- at
    // the handler's first FP instruction, which fills it (`vfp.cc`).
    uint32_t words[(kFrameFpscr + 4u) / 4u] = {
        cpu.reg(0), cpu.reg(1), cpu.reg(2), cpu.reg(3),
        cpu.reg(12), cpu.reg(kLr), cpu.reg(kPc) & ~1u, xpsr,
    };
    size_t count = kFrameBytes / 4u;
    if (extended && !lazy) {
        for (unsigned i = 0; i < kStackedSingles; ++i) {
            words[(kFrameS0 / 4u) + i] = cpu.sreg(i);
        }
        words[kFrameFpscr / 4u] = cpu.fpscr();
        count = (kFrameFpscr + 4u) / 4u;
    }
    if (!cpu.write_words(frame, words, count)) {
        return false;
    }

    cpu.set_reg(kSp, frame);
    // Handler mode always runs on the main stack, so the EXC_RETURN a handler
    // sees says which mode and stack it came *from*: Handler when it
    // pre-empted another handler, Thread on PSP when SPSEL was set. Bit 4
    // says which frame is under it. Clearing SPSEL puts the frame's address
    // in PSP and MSP in R13.
    const uint32_t exc_return =
        cpu.scs().ipsr != 0 ? kExcReturnHandler
        : from_process      ? kExcReturnThreadProcess
                            : kExcReturnThread;
    cpu.set_spsel(false);
    cpu.set_reg(kLr, extended ? exc_return & ~kExcReturnStandardFrame : exc_return);
    if (lazy) {
        record_lazy_frame(cpu, frame);
    }
    // The handler is a new context, which has not used the FPU yet. Its first
    // FP instruction sets FPCA again, and loads FPSCR's controls from FPDSCR.
    cpu.set_fpca(false);
    cpu.scs().ipsr = number;
    // ExceptionTaken: active until its return, and the priority every pending
    // exception has to beat until then.
    cpu.scs().active[number] = true;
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
    // Bits 27:5 are all ones in every EXC_RETURN there is, and one with any
    // of them clear is UNPREDICTABLE (ARM DDI0403E B1.5.8; DDI0419 B1.5.8
    // says <27:4> of Armv6-M, whose bit 4 is refused below). `step` hands
    // over everything from `kExcReturnBase` up, so without this a handler
    // branching to 0xF0000009 unstacked a frame as if it were 0xFFFFFFF9
    // (OH-293). Refused, as the other malformed returns here are: the part's
    // behaviour is not defined, and guessing one would carry on as if a
    // return that may not have been meant had happened.
    if ((exc_return & kExcReturnOnes) != kExcReturnOnes) {
        return false;
    }
    const uint32_t kind = exc_return & 0xFu;
    const bool to_process = kind == (kExcReturnThreadProcess & 0xFu);
    if (kind != (kExcReturnThread & 0xFu) && kind != (kExcReturnHandler & 0xFu) &&
        !to_process) {
        return false;
    }
    if (to_process && !has_fp(cpu)) {
        // Armv6-M has a process stack too, but this core's Armv6-M decodes no
        // MSR to point it anywhere or CONTROL write to select it, so no frame
        // can be on it. Refusing is the loud answer; unstacking one from
        // wherever PSP was left would carry on from somewhere nothing put it.
        return false;
    }
    // The return has to agree with what is still active once this exception
    // is done (B1.5.8): to Thread mode with another handler still running, or
    // to Handler mode with none, is an unpaired return, which the part faults
    // as INVPC. This core takes no UsageFault, so it refuses.
    const bool others = any_active_but(cpu, cpu.scs().ipsr);
    if (others != (kind == (kExcReturnHandler & 0xFu))) {
        return false;
    }
    const bool extended = (exc_return & kExcReturnStandardFrame) == 0;
    if (extended && !has_fp(cpu)) {
        // Armv6-M has no extended frame; the part faults rather than guess.
        return false;
    }

    // ExceptionReturn (B1.5.8): the frame is on the stack EXC_RETURN names.
    // Handler mode runs on MSP, so that is R13 unless it names PSP.
    const uint32_t frame = to_process ? cpu.psp() : cpu.msp();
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
    // The frame's IPSR is the firmware's to overwrite, so it is checked before
    // anything is committed (B1.5.8's integrity check, INVPC on the part): a
    // return to Thread mode resumes exception 0, and one to Handler mode
    // resumes an exception still active underneath this one. Without it a
    // forged number would index `active` past its end on the next return.
    const unsigned resumed = xpsr & kIcsrVectActive;
    const bool resumes_active = resumed != 0 && resumed < kExceptionCount &&
                                resumed != cpu.scs().ipsr && cpu.scs().active[resumed];
    if (kind == (kExcReturnHandler & 0xFu) ? !resumes_active : resumed != 0) {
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
    // Put back the four bytes entry took to align the frame, if it took them,
    // on the stack the frame came from, and select that stack again.
    const uint32_t popped = (frame + (extended ? kExtendedFrameBytes : kFrameBytes)) |
                            ((xpsr & kXpsrFrameAlign) ? kFrameAlignBit : 0u);
    if (to_process) {
        cpu.set_psp(popped);
    } else {
        cpu.set_msp(popped);
    }
    cpu.set_spsel(to_process);
    // DeActivate clears FAULTMASK on the return from anything but NMI, which
    // this core does not take: it is how a handler that raised itself to -1
    // gives that up.
    cpu.scs().faultmask = false;
    // DeActivate the exception that is returning -- the one IPSR still names
    // -- before IPSR is replaced by the one it interrupted.
    cpu.scs().active[cpu.scs().ipsr & kIcsrVectActive] = false;
    // **IPSR comes from the frame, not from `exc_return`.** The two agree --
    // a frame stacked from Thread mode carries zero and its EXC_RETURN says
    // Thread -- and the frame is the one that keeps agreeing once exceptions
    // nest, because it names *which* exception was interrupted rather than
    // only whether one was.
    cpu.scs().ipsr = resumed;
    // ClearExclusiveLocal, as ExceptionReturn does: a `STREX` resumed after a
    // handler ran fails, and the code retries its read-modify-write.
    cpu.clear_exclusive();
    return true;
}

Service ServicePending(Cpu& cpu) {
    SystemControl& scs = cpu.scs();
    // Nothing pending is the common case, and the scan below is not free.
    bool any = scs.systick_pending || scs.pendsv_pending;
    for (unsigned word = 0; word < kNvicLines / 32u; ++word) {
        any = any || (scs.irq_enabled[word] & scs.irq_pending[word]) != 0;
    }
    if (!any) {
        return Service::None;
    }

    // The pending exception that wins: lowest priority value, and among equal
    // values the lowest exception number (B1.5.4). Scanning in number order
    // and replacing only on a strictly lower value is that tie-break.
    unsigned chosen = 0;
    unsigned best = 256;
    const auto consider = [&](unsigned number) {
        const unsigned priority = priority_of(cpu, number);
        if (priority < best) {
            best = priority;
            chosen = number;
        }
    };
    if (scs.pendsv_pending) consider(kExceptionPendsv);
    if (scs.systick_pending) consider(kExceptionSysTick);
    for (unsigned line = 0; line < cpu.nvic_lines(); ++line) {
        if (irq_due(scs, line)) consider(kExceptionIrq0 + line);
    }

    // It pre-empts only by being strictly higher than what is running. Equal
    // waits, still pending, and is taken when the handler returns --
    // tail-chaining, which is what the part does. Dropping it instead would
    // lose a SysTick every time one landed inside its own handler.
    if (chosen == 0 || static_cast<int>(best) >= execution_priority(cpu)) {
        return Service::None;
    }
    if (!EnterException(cpu, chosen)) {
        // **Not `None`.** The caller would fetch and run the next instruction
        // as if nothing had been due, and the exception would be delivered
        // late or never -- a program continuing past an interrupt it was owed.
        return Service::Fault;
    }
    // Cleared only once the frame is actually on the stack, so a failed entry
    // leaves the request where it was.
    if (chosen == kExceptionPendsv) {
        scs.pendsv_pending = false;
    } else if (chosen == kExceptionSysTick) {
        scs.systick_pending = false;
    } else {
        const unsigned line = chosen - kExceptionIrq0;
        scs.irq_pending[line / 32u] &= ~(1u << (line % 32u));
    }
    return Service::Taken;
}

StepResult CallSupervisor(Cpu& cpu) {
    // Inside an IT block the frame would have to carry ITSTATE, and this core
    // stacks only the flags -- the same reason `step` holds a pending
    // exception until a block ends.
    if (cpu.itstate() != 0) {
        return StepResult::Unimplemented;
    }
    // An SVC that cannot pre-empt -- under PRIMASK or FAULTMASK, under a
    // BASEPRI at or above it, or from a handler at SVCall's priority or
    // higher -- escalates to HardFault, which this core
    // does not take. Stopping is the honest answer; carrying on would run
    // past a call that never happened.
    if (static_cast<int>(priority_of(cpu, kExceptionSvcall)) >= execution_priority(cpu)) {
        return StepResult::Unimplemented;
    }
    return EnterException(cpu, kExceptionSvcall) ? StepResult::Ok
                                                 : StepResult::MemoryFault;
}

}  // namespace cortexm0
