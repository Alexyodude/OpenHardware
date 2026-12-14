// OpenHardware — taking a Cortex-M exception, and coming back from one.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// ## Why this is a file rather than three functions in exec.cc
//
// The same reason `core/i8086/interrupt.h` is one: what an exception does to
// the machine is not what an *instruction* does to it, and the stack frame's
// layout is a contract three separate places have to agree on -- entry writes
// it, return reads it, and a test compares it word by word against rp2040js.
// Spreading that across the decoder would make the agreement implicit.
//
// ## What is modelled, and what is deliberately not
//
// **Four exception sources, arbitrated by priority** (OH-310): SysTick,
// PendSV, SVCall and the NVIC's external interrupts, against ARM DDI0403E
// B1.5.4. The execution priority is 0 under PRIMASK, otherwise the highest
// priority of any active exception, otherwise 256. A pending exception is
// taken only when its own priority is strictly higher; ties between pending
// ones go to the lower exception number; an equal one waits and is taken the
// moment the handler returns, which is tail-chaining. Entry marks an exception
// active and return deactivates the one IPSR names, so a return from a nested
// handler restores the outer one's priority.
//
// **AIRCR.PRIGROUP splits each priority into group and subpriority** (OH-312),
// and only the group pre-empts: an active exception raises the execution
// priority to its group alone. Armv6-M has no PRIGROUP, and there it reads
// zero. A keyed AIRCR write asking for a reset is refused, as a fault naming
// AIRCR, rather than acted on.
//
// **SVC enters SVCall from the instruction's own step**, with the stacked
// return address the instruction after it. Pending it for the next step
// instead would need state nothing else reads, and a failed entry would then
// be discovered one step late. An SVC that could not pre-empt -- under
// PRIMASK, or from a handler at SVCall's priority or above -- escalates to
// HardFault on the part; this core takes none, so it refuses the SVC
// untouched. So does one inside an IT block, whose frame would need ITSTATE.
//
// Not modelled: BASEPRI and FAULTMASK, STIR, IABR, ICSR.VECTPENDING, and the
// faults. Each is a write that faults here rather than one that is quietly
// ignored.
//
// **One stack: the main one.** Armv6-M has a banked process stack selected by
// `CONTROL.SPSEL`, and nothing here selects it: an image comes out of reset on
// MSP, and only an RTOS switches. So `EXC_RETURN` is always 0xFFFFFFF9 from
// Thread mode, and the 0xFFFFFFFD case has no caller. Adding the bank for a
// caller that does not exist is what rule 6 forbids; `ReturnFromException`
// refuses the value rather than silently treating it as the main stack, so the
// day an RTOS arrives it stops loudly instead of running on the wrong stack.
//
// ## The frame, and where its shape comes from
//
// Eight words, in this order from the frame pointer: r0, r1, r2, r3, r12, LR,
// the return address, xPSR. Only the *locations* are architected, not the
// order they are written in.
//
// SP is forced down to an eight-byte boundary on entry, and bit 9 of the
// stacked xPSR records whether it had to move. Return puts back exactly what
// entry took. Getting that wrong misaligns the stack by four bytes *only on
// interrupts that happen to arrive at an odd word*, so it survives every test
// that fires one exception and corrupts a program that runs for a while --
// which is why it is checked against the oracle rather than against a reading.
//
// `../rp2040js/src/cortex-m0-core.ts`, `exceptionEntry` and `exceptionReturn`,
// is that oracle. It is already this project's Armv6-M reference for the
// instruction set; using a second source for the exception model would be
// blending two, which `docs/architectures.md` rules out.
//
// ## The extended frame, under Armv7E-M with the FPU (OH-271)
//
// A context with CONTROL.FPCA set -- one that has executed an FP instruction
// since it began -- stacks 0x68 bytes instead: the eight words, S0-S15 at
// +0x20, FPSCR at +0x60, and a reserved word. EXC_RETURN bit 4 is clear to say
// so (0xFFFFFFE9, 0xFFFFFFE1), FPCA is cleared for the handler, and return
// sets it back from that bit. This is ARM DDI0403E B1.5.7-B1.5.8, PushStack,
// UpdateFPCCR and PopStack, and `tests/cortexm0/test_vfp.py` holds it to them
// by hand: rp2040js is an M0+ and has no FPU to compare against.
//
// Under FPCCR.LSPEN, the reset value, the FP part is **reserved and not
// written**. FPCCR.LSPACT and FPCAR record where; the handler's first FP
// instruction fills it (`vfp.cc`), and a return that finds LSPACT still set
// knows the registers were never disturbed and reads nothing back. Under
// Armv6-M the extended frame does not exist, and an EXC_RETURN asking for it
// is refused.

#ifndef OPENHARDWARE_CORTEXM0_EXCEPTION_H
#define OPENHARDWARE_CORTEXM0_EXCEPTION_H

#include "cpu.h"

namespace cortexm0 {

/// Take exception `number`: stack the interrupted frame and enter its handler.
///
/// False when the vector fetch or a stack write would fault, having changed
/// nothing: the vector is read and every frame word asked before any is
/// written (OH-293). On a real part that is a HardFault escalating
/// to lockup; here it is a `MemoryFault` naming the address, which is the more
/// useful of the two when a board's map is what is actually wrong.
bool EnterException(Cpu& cpu, unsigned number);

/// Undo it. `exc_return` is the value that reached PC.
///
/// False when the frame could not be read, when `exc_return` has a clear bit
/// in 27:5 and so is not an EXC_RETURN at all (OH-293), when it names the
/// process stack -- see the header note on why that is refused rather than
/// approximated -- when it names the extended frame under Armv6-M, or when it
/// returns to Thread mode with another handler still active, or to Handler
/// mode with none.
bool ReturnFromException(Cpu& cpu, uint32_t exc_return);

/// What `ServicePending` did.
enum class Service {
    /// Nothing was due, or nothing due could pre-empt: run the instruction.
    None,
    /// An exception was taken. **No instruction ran** and the caller must not
    /// execute one: PC names the handler's first, and stepping would skip it.
    Taken,
    /// One was due and could not be stacked or vectored. The request is still
    /// pending and the fault address is recorded; the caller stops.
    Fault,
};

/// Take the highest-priority pending exception, if it can pre-empt.
Service ServicePending(Cpu& cpu);

/// SVC: enter SVCall from the SVC's own step, with PC already past it.
/// `Unimplemented`, untouched, when it could not pre-empt or is in an IT block.
StepResult CallSupervisor(Cpu& cpu);

}  // namespace cortexm0

#endif  // OPENHARDWARE_CORTEXM0_EXCEPTION_H
