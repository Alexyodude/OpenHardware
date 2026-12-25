// OpenHardware — Cortex-M0+ registers, flags, and whatever memory a board gives it.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// ## The core owns no memory map
//
// Not one address in this file names a chip. Memory exists because a *board*
// called `add_region`, and a core with no board has no memory at all -- the
// first fetch faults, saying so.
//
// It was not always this way, and the reason it changed is worth keeping. An
// earlier version hardcoded flash at 0x10000000 and SRAM at 0x20000000 as
// `constexpr`, with a comment claiming every Armv6-M part this project targets
// puts them there. That comment was wrong: the SAMD21 -- which shares this
// very core, and which the board catalogue names as the proof that one core
// serves several boards -- puts its flash at 0x00000000. So the claim "RP2040
// and SAMD21 are both expressible over this core" was false while those
// constants existed, and no test noticed, because the tests all used an
// RP2040.
//
// **Anything outside every added region faults, and is never read as zero.**
// That deliberately includes peripheral space: firmware polls a clock's ready
// bit within its first few hundred instructions, and a zero answer spins
// forever, which looks like a hang rather than a missing feature.
//
// ## Cortex-M0+, not Cortex-M0
//
// The distinction is load-bearing and the previous handoff records why: M0 has
// no VTOR and no `CONTROL.nPRIV`, so an M0 corpus is a strict subset derivable
// from an M0+ one and never the reverse. QEMU cannot model M0+ at all -- its
// `arm_v7m_cpus[]` has m0, m3, m4, m7, m33 and m55 -- which is the reason the
// oracle here is rp2040js.
//
// Neither register is reachable from the 16-bit Thumb map, so nothing here
// depends on it yet. It is recorded because the choice of oracle already does.

#ifndef OPENHARDWARE_CORTEXM0_CPU_H
#define OPENHARDWARE_CORTEXM0_CPU_H

#include <stdint.h>

#include <array>
#include <cstddef>
#include <unordered_map>
#include <utility>
#include <vector>

namespace cortexm0 {

/// Bit positions of the flags inside APSR, as the architecture numbers them.
constexpr uint32_t kFlagN = 1u << 31;
constexpr uint32_t kFlagZ = 1u << 30;
constexpr uint32_t kFlagC = 1u << 29;
constexpr uint32_t kFlagV = 1u << 28;
/// Armv7E-M's two more: the sticky saturation flag, and the DSP extension's
/// four greater-than-or-equal flags. Armv6-M has neither.
constexpr uint32_t kFlagQ = 1u << 27;
constexpr uint32_t kApsrGe = 0xFu << 16;

/// What a write to a mapped address does to its target.
///
/// `Store` is the ordinary case. The other three exist because a peripheral
/// register that modifies another register is not a rarity to be special-cased
/// -- it is how every modern part offers an atomic bit change without a
/// read-modify-write the interrupt handler can tear.
enum class WriteOp : uint8_t { Store, Set, Clear, Xor };

/// Register numbers that mean something beyond "general purpose".
constexpr unsigned kSp = 13;
constexpr unsigned kLr = 14;
constexpr unsigned kPc = 15;

// --- the System Control Space -----------------------------------------------
//
// **The addresses below are the only ones in this file, and they are not an
// exception to the rule at the top of it.** "The core owns no memory map"
// means no address here names a *chip*: flash is where a board says, SIO is an
// RP2040's word for it. 0xE000E000 names none -- the System Control Space is
// Armv6-M itself, at the same address on an RP2040, a SAMD21 and every other
// Cortex-M0+ ever made. Pushing it into the board files would put one
// architectural constant into each of them and make two boards disagree about
// a register neither of them owns.
//
// Only what an image actually reaches is here. Measured on 2026-08-26 against
// a real Arduino-core SAMD21 sketch: it demands SYST_CSR, SYST_RVR, SYST_CVR,
// ICSR and SHPR3, and nothing else in the space.

/// SysTick's three registers, plus the calibration word.
constexpr uint32_t kSystCsr = 0xE000E010u;
constexpr uint32_t kSystRvr = 0xE000E014u;
constexpr uint32_t kSystCvr = 0xE000E018u;
constexpr uint32_t kSystCalib = 0xE000E01Cu;

/// SYST_CSR bits.
constexpr uint32_t kSystEnable = 1u << 0;
constexpr uint32_t kSystTickInt = 1u << 1;
constexpr uint32_t kSystClkSource = 1u << 2;
constexpr uint32_t kSystCountFlag = 1u << 16;

/// The System Control Block words a vectored core needs.
///
/// `VTOR` is on a Cortex-M0+ and not on a Cortex-M0, which this file's header
/// already records as the reason the two are not the same part.
constexpr uint32_t kScbIcsr = 0xE000ED04u;
constexpr uint32_t kScbVtor = 0xE000ED08u;
constexpr uint32_t kScbAircr = 0xE000ED0Cu;
constexpr uint32_t kScbShpr2 = 0xE000ED1Cu;
constexpr uint32_t kScbShpr3 = 0xE000ED20u;

/// AIRCR, ARM DDI0403E B3.2.6 (OH-312). It reads `VECTKEYSTAT` in the top
/// halfword, `ENDIANNESS` clear for little-endian, and `PRIGROUP`. A write
/// counts only with `VECTKEY` in the top halfword, which only a whole-word
/// write can carry; any other is ignored, as the part ignores it.
constexpr uint32_t kAircrVectKey = 0x05FAu;
constexpr uint32_t kAircrVectKeyStat = 0xFA05u << 16;
constexpr unsigned kAircrPrigroupShift = 8;
constexpr uint32_t kAircrPrigroup = 7u << kAircrPrigroupShift;
/// `SYSRESETREQ`, `VECTCLRACTIVE` and `VECTRESET`: the three that ask for a
/// reset of some kind -- two under Armv6-M, where bit 0 is reserved and so
/// ignored (DDI0419 B3.2.6). A keyed write setting any of them is **refused**,
/// so the step stops naming AIRCR: a core that took it as a reset would
/// restart an image no caller asked to restart, and one that ignored it
/// would run on past the line the firmware expected never to return from.
constexpr uint32_t kAircrResetRequests = 7u;
constexpr uint32_t kAircrResetRequestsV6m = 6u;

/// ICSR bits. `PENDSTSET` reads as whether SysTick is waiting to be taken and
/// writes as a request to make it so; `PENDSTCLR` only writes. `PENDSVSET` and
/// `PENDSVCLR` are the same pair for PendSV (OH-310).
constexpr uint32_t kIcsrPendstClr = 1u << 25;
constexpr uint32_t kIcsrPendstSet = 1u << 26;
constexpr uint32_t kIcsrPendsvClr = 1u << 27;
constexpr uint32_t kIcsrPendsvSet = 1u << 28;
/// The exception number currently executing, which is IPSR.
constexpr uint32_t kIcsrVectActive = 0x1FFu;

/// The floating-point extension's control words (OH-271), on an Armv7E-M core
/// only: an Armv6-M part has no FPU, and these addresses fault there as every
/// other unmodelled one does.
///
/// `CPACR` grants the coprocessors; FPv4-SP is CP10 and CP11, bits 23:20, and
/// nothing else in the word is implemented. `FPCCR`, `FPCAR` and `FPDSCR` are
/// the context-control block exception entry and return consult -- see
/// `exception.h` for the lazy stacking they configure.
constexpr uint32_t kScbCpacr = 0xE000ED88u;
constexpr uint32_t kFpFpccr = 0xE000EF34u;
constexpr uint32_t kFpFpcar = 0xE000EF38u;
constexpr uint32_t kFpFpdscr = 0xE000EF3Cu;

/// CPACR's two fields this core has. CP10 and CP11 are meant to be written
/// alike; access is decided on CP10, as the ARM ARM's ExecuteFPCheck does.
constexpr uint32_t kCpacrCp10Cp11 = 0xFu << 20;
constexpr unsigned kCpacrCp10Shift = 20;

/// FPCCR, ARM DDI0403E B3.2.23.
constexpr uint32_t kFpccrAspen = 1u << 31;
constexpr uint32_t kFpccrLspen = 1u << 30;
constexpr uint32_t kFpccrMonrdy = 1u << 8;
constexpr uint32_t kFpccrBfrdy = 1u << 6;
constexpr uint32_t kFpccrMmrdy = 1u << 5;
constexpr uint32_t kFpccrHfrdy = 1u << 4;
constexpr uint32_t kFpccrThread = 1u << 3;
constexpr uint32_t kFpccrUser = 1u << 1;
constexpr uint32_t kFpccrLspact = 1u << 0;
constexpr uint32_t kFpccrWritable = kFpccrAspen | kFpccrLspen | kFpccrMonrdy |
                                    kFpccrBfrdy | kFpccrMmrdy | kFpccrHfrdy |
                                    kFpccrThread | kFpccrUser | kFpccrLspact;
/// ASPEN and LSPEN: automatic state preservation, lazily. The reset value.
constexpr uint32_t kFpccrReset = kFpccrAspen | kFpccrLspen;
/// FPCAR holds an eight-byte-aligned address.
constexpr uint32_t kFpcarWritable = 0xFFFFFFF8u;
/// FPDSCR: the AHP, DN, FZ and RMode a new floating-point context starts with.
constexpr uint32_t kFpdscrWritable = 0x1Fu << 22;

/// The NVIC (ARM DDI0403E B3.4, DDI0419 B3.4), OH-310. Each of the four set
/// and clear banks is one bit per external interrupt, thirty-two to a word;
/// the priority bank is one byte per interrupt.
constexpr uint32_t kNvicIser = 0xE000E100u;
constexpr uint32_t kNvicIcer = 0xE000E180u;
constexpr uint32_t kNvicIspr = 0xE000E200u;
constexpr uint32_t kNvicIcpr = 0xE000E280u;
constexpr uint32_t kNvicIpr = 0xE000E400u;
/// External interrupt lines this core models: 64 under Armv7E-M, which covers
/// the nRF52840's 48, and 32 under Armv6-M, which is all that profile allows.
constexpr unsigned kNvicLines = 64;
constexpr unsigned kNvicLinesV6m = 32;

/// Exception numbers. The vector table entry for each is at `4 * number`, and
/// external interrupt n is exception `kExceptionIrq0 + n`.
constexpr unsigned kExceptionSvcall = 11;
constexpr unsigned kExceptionPendsv = 14;
constexpr unsigned kExceptionSysTick = 15;
constexpr unsigned kExceptionIrq0 = 16;
constexpr unsigned kExceptionCount = kExceptionIrq0 + kNvicLines;

/// The lowest value that means "return from an exception" rather than "branch
/// here". Armv6-M reserves 0xF0000000 upwards for it, and every EXC_RETURN
/// this core produces is at or above 0xFFFFFFE0.
constexpr uint32_t kExcReturnBase = 0xF0000000u;
/// Return to Thread mode on the main stack.
constexpr uint32_t kExcReturnThread = 0xFFFFFFF9u;
/// Return to Thread mode on the process stack: the frame was stacked on PSP,
/// is unstacked from it, and CONTROL.SPSEL is set again (OH-288).
constexpr uint32_t kExcReturnThreadProcess = 0xFFFFFFFDu;
/// Return to Handler mode on the main stack: an exception taken while another
/// was already running, which priority arbitration makes reachable (OH-310).
constexpr uint32_t kExcReturnHandler = 0xFFFFFFF1u;

/// EPSR.T, which is set in every xPSR an Armv6-M part stacks: there is no ARM
/// state to return to, so a cleared T on an exception return is a fault on
/// real silicon rather than a mode switch.
constexpr uint32_t kEpsrThumb = 1u << 24;
/// Bit 9 of a stacked xPSR: whether entry had to move SP down four bytes to
/// reach an eight-byte boundary. Return puts back exactly what entry took.
constexpr uint32_t kXpsrFrameAlign = 1u << 9;

/// Everything the System Control Space holds, which is not everything it has.
///
/// A struct rather than five `map_register` calls because three of these are
/// not words: `SYST_CVR` counts, `SYST_CSR.COUNTFLAG` clears when it is read,
/// and `ICSR.PENDSTSET` is a request in one direction and a report in the
/// other. `map_register`'s own comment sends exactly those elsewhere.
struct SystemControl {
    uint32_t systick_csr = 0;
    uint32_t systick_reload = 0;
    uint32_t systick_current = 0;
    /// Where the vector table is. Zero at reset, which is where every image
    /// this repository runs links its own.
    uint32_t vector_table = 0;
    /// SHPR2 and SHPR3: SVCall's priority in SHPR2's top byte, PendSV's and
    /// SysTick's in SHPR3's top two. Only those bytes, and only their
    /// implemented high bits, are kept; the rest read as zero (OH-310).
    uint32_t handler_priority[2] = {0, 0};
    /// The NVIC: enable and pending, one bit per line, and each line's
    /// priority byte with only its implemented high bits kept.
    uint32_t irq_enabled[kNvicLines / 32] = {};
    uint32_t irq_pending[kNvicLines / 32] = {};
    uint8_t irq_priority[kNvicLines] = {};
    /// PendSV requested through ICSR.PENDSVSET and not yet taken.
    bool pendsv_pending = false;
    /// AIRCR.PRIGROUP: priority bits [7:PRIGROUP+1] are the group, which is
    /// all that pre-empts (B1.5.4). Zero at reset, and always zero under
    /// Armv6-M, which has no such field (DDI0419 B3.2.6).
    uint8_t prigroup = 0;
    /// Which exceptions are active: entered and not yet returned from. More
    /// than one when a handler has been pre-empted, and the lowest priority
    /// among them is what a pending exception has to beat (B1.5.4).
    bool active[kExceptionCount] = {};
    /// SysTick reached zero since this was last read. Cleared by the read.
    bool countflag = false;
    /// SysTick wrapped with TICKINT set and the exception has not been taken.
    bool systick_pending = false;
    /// PRIMASK: `CPSID i` sets it and `CPSIE i` clears it.
    bool primask = false;
    /// BASEPRI (Armv7-M only): a nonzero value raises the execution priority
    /// to its own group, as an active exception does. Holds only the bits a
    /// priority field implements.
    uint8_t basepri = 0;
    /// FAULTMASK (Armv7-M only): raises the execution priority to -1, above
    /// every configurable priority. `CPSID f` sets it and any exception
    /// return clears it.
    bool faultmask = false;
    /// CONTROL.SPSEL: Thread mode runs on the process stack. Always clear in
    /// Handler mode, which runs on the main one.
    ///
    /// Here and not on `Cpu` with the other core registers, and with the
    /// stack pointer that is not in use beside it, because the tests share
    /// one core and reset it between them with `clear_registers` -- which
    /// resets this struct and nothing else. A selection that outlived it
    /// would stack every later test's exceptions on a process stack it never
    /// asked for, so the selection and the exception state reset together.
    /// Afterwards R13 is the main stack, as it is out of reset, and the main
    /// stack keeps the value it had: `clear_registers` swaps it back first.
    bool spsel = false;
    /// The stack pointer that is not R13: PSP while SPSEL is clear, MSP
    /// while it is set. R13 is always the one in use, so every SP path in
    /// the core -- push, pop, the ABI's set_regs -- reaches the right one
    /// without asking which it is.
    uint32_t banked_sp = 0;
    /// IPSR: 0 in Thread mode, the exception number in Handler mode.
    uint32_t ipsr = 0;
    /// CPACR. **Zero at reset, so the FPU is off** -- the architecture's
    /// value, and the one `SystemInit` exists to change. A core that came up
    /// with it granted would run a sketch that forgot to enable the FPU,
    /// which the part does not.
    uint32_t cpacr = 0;
    uint32_t fpccr = kFpccrReset;
    uint32_t fpcar = 0;
    uint32_t fpdscr = 0;
};

/// What `step` did, and the only way a caller learns an instruction was not
/// executed.
///
/// `Unimplemented` leaves the processor **completely untouched, PC included**,
/// the same contract the i8086 core keeps. A core that advanced past an
/// encoding it did not know would let a conformance case pass by accident
/// whenever the unwritten instruction happened to behave like a NOP.
enum class StepResult : int {
    Ok = 0,
    Unimplemented = 1,
    MemoryFault = 2,
    /// A floating-point instruction with CPACR's CP10 not granting access: the
    /// part's NOCP UsageFault (OH-271). This core takes no UsageFault, so it
    /// stops, and the processor is untouched exactly as for the two above --
    /// separate from `Unimplemented` because the encoding is known and the
    /// program, not the emulator, is what is missing something.
    UsageFault = 3,
    /// A keyed AIRCR write asking for a reset -- SYSRESETREQ, VECTCLRACTIVE
    /// or VECTRESET -- which the core refuses (OH-312, `kAircrResetRequests`)
    /// and reports as itself (OH-327). It used to come back as `MemoryFault`
    /// naming 0xE000ED0C, the answer an unmapped peripheral gets, so a caller
    /// could not tell "the firmware asked to be reset" from "the board is
    /// missing a register" without parsing the text. The store is refused, so
    /// the processor is untouched exactly as for the three above: whether a
    /// board acts on the request is the caller's to decide, and no board here
    /// does yet.
    ResetRequested = 4,
};

/// Which architecture profile `step` decodes for (OH-64).
///
/// One core with a switch rather than a second core, because Armv7E-M is a
/// strict superset of Armv6-M in everything this core models: the same
/// registers, the same flags, the same exception entry and return, the same
/// sixteen-bit encodings meaning the same things. What the wider profile adds
/// is the rest of Thumb-2 -- the 32-bit data-processing, load/store, multiply
/// and branch groups -- plus IT, CBZ and CBNZ among the narrow ones. A copy of
/// the core would be a copy of every one of those shared paths, and the two
/// would drift.
///
/// `V6M` is the default and what `reset` restores, so every board that never
/// asks for the wider profile -- each one built before it existed -- decodes
/// exactly as it did. A board selects `V7EM` in its `install`, after the
/// reset that clears it.
///
/// `V7EM` has the FPv4-SP floating-point extension, as the Cortex-M4F every
/// board that selects it is (OH-271): a coprocessor-space encoding is the FPU
/// under it, gated by CPACR, and `Unimplemented` under `V6M`. The DSP
/// extension's saturating and SIMD groups are part of neither.
enum class Profile : int {
    V6M = 0,
    V7EM = 1,
};

class Cpu {
public:
    Cpu();

    void reset();

    uint32_t reg(unsigned index) const { return regs_[index]; }
    void set_reg(unsigned index, uint32_t value) { regs_[index] = value; }

    uint32_t apsr() const { return apsr_; }
    void set_apsr(uint32_t value) {
        // Only the profile's own flags are kept -- NZCV, and under Armv7E-M Q
        // and GE[3:0] -- so the rest is dropped rather than stored. Keeping
        // bits the profile lacks would let them round-trip through get/set
        // and look supported.
        apsr_ = value & apsr_bits();
    }
    /// Which APSR bits this profile has.
    uint32_t apsr_bits() const {
        const uint32_t nzcv = kFlagN | kFlagZ | kFlagC | kFlagV;
        return profile_ == Profile::V7EM ? nzcv | kFlagQ | kApsrGe : nzcv;
    }

    bool n() const { return (apsr_ & kFlagN) != 0; }
    bool z() const { return (apsr_ & kFlagZ) != 0; }
    bool c() const { return (apsr_ & kFlagC) != 0; }
    bool v() const { return (apsr_ & kFlagV) != 0; }

    void set_n(bool on) { set_flag(kFlagN, on); }
    void set_z(bool on) { set_flag(kFlagZ, on); }
    void set_c(bool on) { set_flag(kFlagC, on); }
    void set_v(bool on) { set_flag(kFlagV, on); }

    /// N and Z from a result, which every flag-setting instruction here does
    /// identically. C and V are the ones that differ, so they are never
    /// touched by this.
    void set_nz(uint32_t result) {
        set_n((result & 0x80000000u) != 0);
        set_z(result == 0);
    }

    Profile profile() const { return profile_; }
    /// The priority bits this core implements, as a mask on a priority byte:
    /// two under Armv6-M, as every Cortex-M0+ has, and three under Armv7E-M,
    /// the nRF52840's `__NVIC_PRIO_BITS`. The low bits read as zero.
    uint8_t priority_mask() const { return profile_ == Profile::V7EM ? 0xE0u : 0xC0u; }
    /// External interrupt lines, which is how far the NVIC banks reach.
    unsigned nvic_lines() const {
        return profile_ == Profile::V7EM ? kNvicLines : kNvicLinesV6m;
    }
    void set_profile(Profile value) {
        // A profile change drops any IT block in flight. ITSTATE has no
        // meaning under Armv6-M, and carrying one across a switch would make
        // the first instruction decoded under the new profile conditional on
        // a block the old one opened.
        profile_ = value;
        itstate_ = 0;
        apsr_ &= apsr_bits();
        // PRIGROUP likewise: Armv6-M has none, and one carried across would
        // go on splitting priorities there (OH-312).
        if (value != Profile::V7EM) {
            scs_.prigroup = 0;
            // So are BASEPRI and FAULTMASK, which Armv6-M cannot write and so
            // could never lower again. SPSEL is cleared as reset clears it:
            // no part changes profile, so whatever selected the process stack
            // was code written for the other one.
            scs_.basepri = 0;
            scs_.faultmask = false;
            set_spsel(false);
        }
    }

    /// The IT block in progress: EPSR's IT[7:0], in the architecture's own
    /// packing -- the base condition in [7:5] and the mask in [4:0] -- so the
    /// advance in `step` is ITAdvance() from the ARM ARM as written. Zero
    /// outside a block, and always zero under Armv6-M.
    ///
    /// Kept apart from `apsr` on purpose. `set_apsr` masks to NZCV and its
    /// callers -- the ABI's set_regs above all -- write the flags without
    /// meaning to touch execution state, so folding IT into that word would
    /// let a debugger's register write cancel an IT block.
    uint8_t itstate() const { return itstate_; }
    void set_itstate(uint8_t value) { itstate_ = value; }

    /// The floating-point extension's registers (OH-271): S0-S31, FPSCR, and
    /// CONTROL.FPCA. D<n> is S<2n+1>:S<2n>, so there is one array.
    ///
    /// Stored under both profiles and reached only under `V7EM`; `reset`
    /// zeroes them. FPSCR keeps only the bits FPv4-SP has, as `set_apsr` keeps
    /// only NZCV, so an unmodelled bit cannot round-trip and look supported.
    static constexpr size_t kSingleRegisters = 32;
    uint32_t sreg(unsigned index) const { return sregs_[index]; }
    void set_sreg(unsigned index, uint32_t value) { sregs_[index] = value; }
    uint32_t fpscr() const { return fpscr_; }
    void set_fpscr(uint32_t value);
    /// CONTROL.FPCA: the current context has used the FPU since it began, so
    /// exception entry has its registers to preserve. Not in a CONTROL word
    /// with SPSEL, which lives in the System Control Space for the reason
    /// given there; nPRIV waits on a privilege model.
    bool fpca() const { return fpca_; }
    void set_fpca(bool on) { fpca_ = on; }
    /// The two stack pointers (B1.4.1). R13 is whichever one SPSEL selects,
    /// and the other is kept aside; selecting the other swaps them.
    bool spsel() const { return scs_.spsel; }
    void set_spsel(bool on) {
        if (on != scs_.spsel) {
            std::swap(regs_[kSp], scs_.banked_sp);
            scs_.spsel = on;
        }
    }
    uint32_t msp() const { return scs_.spsel ? scs_.banked_sp : regs_[kSp]; }
    uint32_t psp() const { return scs_.spsel ? regs_[kSp] : scs_.banked_sp; }
    void set_msp(uint32_t value) { (scs_.spsel ? scs_.banked_sp : regs_[kSp]) = value; }
    void set_psp(uint32_t value) { (scs_.spsel ? regs_[kSp] : scs_.banked_sp) = value; }
    /// The local exclusive monitor (Armv7-M A3.4): open from an `LDREX` until
    /// the `STREX` or `CLREX` that closes it, or an exception entry or return,
    /// holding the address and size the `LDREX` marked. Armv6-M has no
    /// exclusives, so under it the monitor is never opened.
    struct Exclusive {
        bool open = false;
        uint32_t address = 0;
        unsigned size = 0;
    };
    const Exclusive& exclusive() const { return exclusive_; }
    void mark_exclusive(uint32_t address, unsigned size) { exclusive_ = {true, address, size}; }
    void clear_exclusive() { exclusive_ = {}; }

    bool in_range(uint32_t address, uint32_t bytes) const;

    /// Whether an instruction may be fetched from `address`. See `add_region`.
    bool executable_at(uint32_t address) const;

    /// False on a fault, having read or written nothing. The caller turns that
    /// into `StepResult::MemoryFault`.
    bool read_word(uint32_t address, uint32_t& out) const;
    bool write_word(uint32_t address, uint32_t value);
    bool read_halfword(uint32_t address, uint16_t& out) const;
    bool write_halfword(uint32_t address, uint16_t value);
    bool read_byte_checked(uint32_t address, uint8_t& out) const;
    bool write_byte_checked(uint32_t address, uint8_t value);

    /// Whether `write_word(address, value)` would succeed, having written
    /// nothing. Where it would not, the fault is noted exactly as the write
    /// would have noted it, so a store that asks first still names the word.
    ///
    /// **The value is a parameter because one refusal depends on it**: a
    /// keyed AIRCR write is refused when it asks for a reset and accepted when
    /// it sets PRIGROUP. Nothing else does. Whether a mapped word accepts is
    /// otherwise decided by which addresses a board mapped -- a stream's gate,
    /// a mirror's target -- and never by a value any write stores, which is
    /// what makes asking every word of a store before writing any of them an
    /// exact answer rather than a guess: writing the first cannot change
    /// whether the second accepts.
    bool accepts_word(uint32_t address, uint32_t value) const;

    /// `count` words at ascending addresses from `address`, every one of them
    /// or none (OH-292).
    ///
    /// Every multi-word store goes through this -- STM, PUSH, STRD, VSTM,
    /// VPUSH and lazy FP preservation -- because each used to write a word at
    /// a time and fault on the first that refused, leaving the words before
    /// it written. That breaks `StepResult`'s contract in memory, and a
    /// mapped word's write is not always one a restart overwrites: a stream's
    /// is a byte already sent down a UART. Checking `is_mapped` or `in_range`
    /// first was not enough, because a mapped word can still turn the write
    /// down -- see `accepts_word`.
    ///
    /// The architecture would leave them written: an STM that faults partway
    /// is restarted from its first word (ARM DDI0403E B1.5, the exception
    /// model), which is safe because rewriting the words is harmless to
    /// memory. This core takes no BusFault; it stops, and a stop
    /// promises the caller the state it can restart from.
    bool write_words(uint32_t address, const uint32_t* values, size_t count);

    /// Byte access for bulk transfer. Unchecked on purpose: the only callers
    /// are the ABI's block functions, which range-check the whole span first
    /// so that a block overrunning a region writes none of it rather than half
    /// of it. Checking again per byte would make a partial write the failure
    /// mode instead.
    uint8_t read_byte(uint32_t address) const;
    void write_byte(uint32_t address, uint8_t value);

    void clear_memory();

    /// Make one word of memory-mapped IO respond, at `address`.
    ///
    /// **The mechanism is here; the map is not.** Which addresses an RP2040
    /// calls SIO or RESETS is a fact about a board, and this directory is the
    /// architecture. A caller registers the registers it wants modelled, so
    /// `core/cortexm0` never learns a chip's memory map.
    ///
    /// **Only registered addresses respond. Everything else still faults**,
    /// and that is the whole point. A peripheral window that read as zero
    /// would turn every "wait until this clock is ready" poll into an infinite
    /// loop -- firmware that hangs rather than firmware that says what is
    /// missing. `docs/research/peripheral-layer/design.md` calls this out as
    /// the failure mode that wastes the most time.
    ///
    /// A register that clears on read is a *modelled peripheral* rather than a
    /// mapped word, and has no home here yet.
    ///
    /// This paragraph used to send a register that *counts* to "the layer that
    /// owns the map" as well, and that layer is Python, which cannot serve a
    /// read -- so the sentence named a place that does not exist. `map_counter`
    /// below is where counting went, on this file's actual principle: the
    /// mechanism is architecture-neutral and belongs here, while the address
    /// and the rate are chip facts and stay in the board.
    void map_register(uint32_t address, uint32_t value);

    /// An address whose write applies `op` to another address's word.
    ///
    /// This is the RP2040's atomic SET/CLR/XOR aliases, and equally STM32's
    /// BSRR: one register that modifies another rather than holding its own
    /// value. **The offsets are not here.** That +0x2000 means "set" on an
    /// RP2040 is a fact about that chip's bus; the caller passes both
    /// addresses, so this stays architecture-only.
    ///
    /// `readable` separates two things that write identically and read
    /// differently, and conflating them gives a wrong answer rather than a
    /// loud one:
    ///
    ///  * A **bus alias window** is a second view of the register, so reading
    ///    it returns that register. The RP2040's +0x1000/+0x2000/+0x3000
    ///    windows are these, and the oracle agrees -- its read path masks the
    ///    offset back to the base register.
    ///  * A **dedicated write-only register** is its own address that happens
    ///    to modify another. SIO's `GPIO_OUT_SET` is one, and hardware reads
    ///    it as zero. Returning `GPIO_OUT` there is not a missing feature, it
    ///    is a wrong value, which is the failure this file otherwise refuses.
    ///
    /// Zero from a `readable == false` register is the *architecture's* answer,
    /// not this model shrugging -- the distinction the rest of this class
    /// spends its comments on.
    void map_alias(uint32_t address, uint32_t target, WriteOp op,
                   bool readable = true);

    /// An address whose read is derived from another's word.
    ///
    /// `RESET_DONE` on an RP2040 is `~RESET`: a block is done when its reset
    /// bit is clear. Driver code polls it in a loop, so a mirror that did not
    /// follow its source would spin forever -- the exact hang this module's
    /// fault-rather-than-zero rule exists to prevent, arriving by a different
    /// door.
    ///
    /// Writes to a mirror are inert, as hardware ignores writes to a
    /// read-only register. There is no flag for that: a mirror's write lands
    /// in its own word and its read comes from `source`, so the stored value
    /// is never read back. An explicit `read_only` branch was tried and
    /// removed -- mutation testing showed that deleting it changed no
    /// observable behaviour, which makes it a field that looks load-bearing
    /// and is not.
    void map_mirror(uint32_t address, uint32_t source, bool invert,
                    uint32_t mask = 0xFFFFFFFFu);

    /// A register of its own whose bit 0 IS bit `shift` of another register.
    ///
    /// The nRF52840's `PIN_CNF[n]` is the case that asked for it. Its bit 0 is
    /// `DIR`, and the product specification (nRF52840 PS v1.7, 6.9.2) says the
    /// port's `DIR` register bit n "is the same as" it: one bit, two
    /// addresses. Nordic's HAL configures an output through `PIN_CNF`, and
    /// `DIRSET`/`DIRCLR` change the same bit from the other side, so each view
    /// has to see what the other wrote.
    ///
    /// **Neither existing behaviour can say this.** A mirror's write is inert
    /// and an alias holds no bits of its own, and `PIN_CNF` is both: its other
    /// fields -- INPUT, PULL, DRIVE, SENSE -- are its own storage, and its bit
    /// 0 is somebody else's. Modelling it as a plain register and having the
    /// board OR the two together when it reads a pin was the alternative, and
    /// it answers wrongly: a `DIRCLR` after a `PIN_CNF` write leaves the pin an
    /// input on the part and an output in that model.
    ///
    /// So a write stores the word and copies its bit 0 into the target's bit
    /// `shift`, and a read answers the stored word with bit 0 replaced by the
    /// target's. The bit is held in exactly one place, the target, and the
    /// copy in this entry's own word is never read -- the shape that cannot
    /// drift. A write whose byte mask misses byte 0 (`STRB` to byte 1) leaves
    /// the target alone, because it did not address the bit.
    ///
    /// One bit, at bit 0, because that is what the case is. A general
    /// field-to-field map would be a parameter nothing passes.
    void map_field(uint32_t address, uint32_t target, uint32_t shift);

    /// A register that resets to `value` and keeps only the bits of `mask`:
    /// a field register that reads zeros above its field (OH-316).
    ///
    /// The nRF52840's TEMP coefficients are the case -- A0-A5 keep 12 bits,
    /// B0-B5 14 and T0-T4 8, each resetting to the value PS v1.7's TEMP table
    /// prints -- and errata 66's workaround writes each from a FICR word whose
    /// upper bits are all ones, so on the part A0 reads 0x320 after it.
    /// `map_register` keeps the whole word, and `map_mirror` of the address
    /// over itself masks the read but starts at zero, losing the reset.
    ///
    /// **The mask is applied where the word is read, not where it is
    /// written**: a store keeps the whole word, as `map_register`'s does, and
    /// every read of this address answers `value & mask`. The bits above the
    /// field are never read back, so masking the write as well would be a
    /// branch that changes nothing -- the argument `map_mirror` makes about
    /// its own write. A mirror, alias or field whose source is this word would
    /// see them; nothing maps one onto a field register. Not a plain word, so
    /// `map_compare` refuses it.
    void map_masked(uint32_t address, uint32_t value, uint32_t mask);

    /// A register whose reads answer `value` and whose writes are ignored.
    ///
    /// Hardware's read-only status register. `map_mirror` cannot stand in for
    /// it: a mirror reads from a *source register*, and a constant has none --
    /// pointing one at itself makes the write land where the read comes from,
    /// which is `map_register` with extra steps.
    ///
    /// The RP2040's `UARTFR` is the case that asked for it. In the model this
    /// core can express -- a TX that always accepts and an RX with nothing
    /// wired to it -- `TXFF`, `RXFE` and `BUSY` do not move, so a constant is
    /// the honest shape rather than a shortcut. What it cannot express is FIFO
    /// backpressure, and `webui/boards/rp2040.py` says so where it calls this.
    void map_constant(uint32_t address, uint32_t value);

    /// A register whose writes append a byte to a captured stream: a TX FIFO.
    ///
    /// The fourth behaviour, and the first that is not a word at all.
    /// `map_register` holds one value, so a second write destroys the first --
    /// which for a UART data register means every character but the last is
    /// lost. `docs/research/peripheral-layer/rp2040_v2/rp2040_uart.json` names
    /// this exactly: "Queue-op semantics, not a plain register store -- the
    /// canonical reason this whole peripheral is coded:".
    ///
    /// **Gated, and the gate is the load-bearing part.** Writes are captured
    /// only while `enable_address & enable_mask` is non-zero, which for a PL011
    /// is `UARTCR.UARTEN`. A disabled UART transmits nothing, and the same
    /// research file names the alternative as a silent lie: "A model letting
    /// TXFF/BUSY move before UARTEN==1 lets firmware appear to print
    /// successfully before the UART is enabled -- silently wrong the same way
    /// FUNCSEL errors are silently wrong." Answering wrongly rather than
    /// loudly is the one failure this file spends its comments refusing, so
    /// the gate is not an option on the primitive; it is the primitive.
    ///
    /// Reads answer zero. On a real PL011 a read pops the RX FIFO, and nothing
    /// in this project drives RX, so the board pairs this with an `RXFE` that
    /// reads empty forever -- a truthful model of a pin with no wire on it.
    void map_stream(uint32_t address, uint32_t enable_address,
                    uint32_t enable_mask);

    /// Everything written to a `map_stream` address so far, oldest first.
    /// Empty for an address that is not one, which is the same answer as a
    /// stream nothing has written to -- the caller registered it and knows.
    const std::vector<uint8_t>& stream(uint32_t address) const;

    /// A register whose read answers `executed() / instructions_per_tick`: a
    /// free-running counter.
    ///
    /// The fifth behaviour, and the one `map_register`'s own comment sends
    /// elsewhere -- "a register that clears on read, or counts, is a *modelled
    /// peripheral* rather than a mapped word, and belongs in the layer that
    /// owns the map". That layer is Python and cannot serve a read, so as
    /// written the sentence names a place that does not exist. It lands here
    /// on the same principle the rest of this class follows: **the mechanism
    /// is here and the map is not.** Counting is architecture-neutral; which
    /// address counts, and how fast, are chip facts and stay in the board.
    ///
    /// Why anything needs it: `timer_busy_wait_us_32()` in pico-sdk's timer.c
    /// spins `while (timer->timerawl - start < delay_us)`. A register that
    /// does not advance makes that loop run forever, which is the hang class
    /// `docs/architectures.md` §3 is about -- and unlike a missing register it
    /// cannot be made loud, because the address *is* modelled and the read
    /// *does* answer. Only the answer never changes.
    ///
    /// **`instructions_per_tick` is a stated approximation, not a
    /// measurement.** This core has no cycle model, so virtual time is counted
    /// in retired instructions. See `webui/boards/rp2040.py`, which picks the
    /// number and says what it does and does not claim.
    ///
    /// **`width` is the register's, and the count wraps at it** (OH-323): an
    /// nRF52 RTC's COUNTER is 24 bits and goes from 0xFFFFFF to 0 (PS v1.7,
    /// §6.22), so a read answers the low `width` bits and a `map_compare`
    /// matches against those, reaching its CC again a period later. A width
    /// of 0 or past 32 is read as the whole word -- the binding refuses both
    /// before they get here, and zero bits would be the hang above again.
    void map_counter(uint32_t address, uint32_t instructions_per_tick,
                     unsigned width);

    /// Attach a compare to the `map_counter` at `counter`: when the count
    /// *becomes* the word at `compare`, `event`'s word is set to 1, and while
    /// `enable & enable_mask` is non-zero NVIC line `irq` pends too. The
    /// nRF52's RTC is the shape -- CC[n], EVENTS_COMPARE[n], INTEN -- and
    /// FreeRTOS takes its tick from it (OH-311). The line is a level, so a
    /// write that sets the gate while the event reads 1 pends it as well
    /// (OH-325, `pend_gated_compares`).
    ///
    /// **Attached rather than a wider `map_counter`**, because an RTC has
    /// several CC registers on one COUNTER, and four counters would be four
    /// origins that drift apart on a remap.
    ///
    /// **Refused, attaching nothing, rather than answering wrongly later**:
    /// a `counter` that does not count; a `compare`, `event` or `enable` that
    /// is not a plain `map_register` word -- an alias keeps its write in its
    /// target and a counter answers from the clock, so the compare would read
    /// a word nothing writes; and an `irq` this profile's NVIC does not have,
    /// which would latch and never be taken. Which line a peripheral raises is
    /// the board's fact and is never derived here. A word mapped over after
    /// the compare attached is held to the same rule while it runs
    /// (`compare_serves`, OH-326).
    bool map_compare(uint32_t counter, uint32_t compare, uint32_t event,
                     unsigned irq, uint32_t enable, uint32_t enable_mask);

    /// Attach an overflow to the `map_counter` at `counter`: when the count
    /// wraps to 0 at its width, `event`'s word is set to 1, and while
    /// `enable & enable_mask` is non-zero NVIC line `irq` pends -- an nRF52
    /// RTC's EVENTS_OVRFLW and INTEN.OVRFLW, the wrap from 0xFFFFFF to 0
    /// (PS v1.7, §6.22 and §6.22.10; OH-328).
    ///
    /// **A compare whose CC is 0 and is no word**, so it is one: held in
    /// `compares_`, matched by `tick_compares`, gated as a level by
    /// `pend_gated_compares` and dropped by `clear_registers`. The count is 0
    /// at the map call and first *becomes* 0 at the wrap, which is the same
    /// rule that keeps a CC of 0 from firing at the start.
    ///
    /// Refused, attaching nothing, as `map_compare` refuses, less the
    /// compare word this does not have.
    bool map_overflow(uint32_t counter, uint32_t event, unsigned irq,
                      uint32_t enable, uint32_t enable_mask);

    /// Bind three task words to the `map_counter` at `counter`, and stop it at
    /// 0: a write with bit 0 set to `start`, `stop` or `clear` runs the count,
    /// holds it, or sets it to 0 -- an nRF52 RTC's TASKS_START, TASKS_STOP and
    /// TASKS_CLEAR, whose COUNTER is still until started (PS v1.7, §6.22;
    /// OH-324). A clear leaves the counter running or stopped as it was, a
    /// write of 0 does nothing, and the words are write-only, reading 0.
    /// Compares and the overflow follow, because they match the same count.
    /// Binding replaces a counter or a stream already mapped at a task word.
    ///
    /// Refused, binding nothing: a `counter` that does not count, and words
    /// that are not three addresses other than the counter's own.
    bool map_counter_tasks(uint32_t counter, uint32_t start, uint32_t stop,
                           uint32_t clear);

    /// A read-only register whose read answers the level on each pin: the
    /// nRF52840's GPIO `IN` (OH-274), ported from riscv32's.
    ///
    /// Bit `n` is pin `n`, for each pin named in `pads`, and is decided in
    /// this order, where `pad` is the word at `pad_base + n * pad_stride`:
    ///
    ///  1. 0 where `pad & connect_mask` is not `connect_value`: the input
    ///     buffer is disconnected.
    ///  2. bit `n` of `out_address` where bit `n` of `enable_address` is set:
    ///     an output reads back what it drives.
    ///  3. what `drive_input` last said, where it drives pin `n`.
    ///  4. 1 where `pad & pull_mask` is `pull_up_value`; 0 otherwise -- a
    ///     pull-down, or no pull at all.
    ///
    /// **The pad tests are (mask, value) pairs rather than riscv32's bare
    /// masks**, because the nRF's are not single set bits: PIN_CNF.INPUT
    /// connects the buffer when it is CLEAR, and PULL is a two-bit field
    /// whose pull-up is 3 (PS v1.7, §6.9.2). A board whose bit connects when
    /// set gives `connect_value == connect_mask`.
    ///
    /// The last case of 4 is a FLOATING pin, and its 0 is stated rather than
    /// measured: the board that maps this says where the number comes from.
    /// A pin not in `pads` reads 0 and its pad register is never asked.
    ///
    /// **Every pad register must be readable**, and `out_address` and
    /// `enable_address` too: a read through one that is not faults naming
    /// `address`, the address the instruction used. Writes to `address` are
    /// ignored, as a read-only register ignores them. Mapping the same
    /// address again replaces it and forgets its drive, and so does mapping
    /// anything else there (`forget_input`).
    void map_input(uint32_t address, uint32_t out_address,
                   uint32_t enable_address, uint32_t pad_base,
                   uint32_t pad_stride, uint32_t pads, uint32_t connect_mask,
                   uint32_t connect_value, uint32_t pull_mask,
                   uint32_t pull_up_value);

    /// What the world outside the chip drives onto the pins of the input
    /// register at `address`: `driven` says which pins, `levels` to what.
    ///
    /// Replaces the previous call's whole statement rather than adding to it,
    /// so a pin left out is a pin nothing drives. **The only way a level from
    /// outside enters this core**, so a run is reproduced by its image and
    /// the sequence of these calls. False, having changed nothing, where
    /// `address` is no input register.
    bool drive_input(uint32_t address, uint32_t driven, uint32_t levels);

    /// Instructions retired since construction. The only source of virtual
    /// time, and deliberately an integer: `rules/determinism.md` §3 notes that
    /// accumulating simulated time in a float makes step size affect results.
    uint64_t executed() const { return executed_; }

    /// Called around every step. **A task an instruction stores waits for
    /// `end_step`** (OH-324): the store itself is counted, and its compares
    /// matched, before the counter starts, stops or clears. That is the
    /// boundary a host's write lands on, so the two cannot differ by one.
    void begin_step() { stepping_ = true; }
    void end_step(bool retired);

    /// Called by `end_step` once an instruction has actually retired -- never on
    /// a fault, so a program stopped by one does not age while it is stopped.
    ///
    /// **SysTick advances here and nowhere else**, which is what makes the
    /// approximation a single visible line rather than a scattered one: this
    /// core has no cycle model, so a SysTick tick *is* a retired instruction.
    /// See `tick_systick`.
    void note_executed() {
        ++executed_;
        tick_systick();
        tick_compares();
    }

    /// Every `map_compare` whose counter moved on the instruction that just
    /// retired. Pends rather than takes, for the reason `tick_systick` gives.
    void tick_compares();

    /// Pend the line of every `map_compare` gated by the word at `written`
    /// whose event reads 1 and whose gate bit now does (OH-325). An nRF52
    /// peripheral's interrupt is a level, EVENTS_x AND INTEN.x (PS v1.7,
    /// §6.22.9), so an INTENSET after the event pends at once -- not at the
    /// next match, a whole period away. Called by `mmio_write` for the word a
    /// store or an alias landed in, which for INTENSET is INTEN, its target.
    /// A `map_field` whose bit 0 is a gate's bit is not a shape any board
    /// maps, so its write does not ask.
    void pend_gated_compares(uint32_t written);

    /// The System Control Space: SysTick, IPSR, PRIMASK and the vector table.
    ///
    /// Exposed rather than private because `exception.cc` drives all of it and
    /// `exec.cc` reads PRIMASK and IPSR. A friend declaration would name two
    /// files instead, which is a longer way of saying the same thing.
    const SystemControl& scs() const { return scs_; }
    SystemControl& scs() { return scs_; }

    /// One SysTick tick. Counts down, reloads at zero, and raises the
    /// exception when TICKINT says to.
    ///
    /// **The rate is an approximation and this is where it is made.** rp2040js,
    /// which is this core's oracle, drives SysTick from simulated clock cycles;
    /// there is no cycle model here, so one retired instruction is one tick.
    /// The two therefore agree on *what happens at a wrap* and cannot agree on
    /// *when the wrap happens* -- so a lockstep must compare the former. Same
    /// trade, and the same wording, as `map_counter`.
    void tick_systick();

    bool is_mapped(uint32_t address) const;

    /// Add a readable, writable region of `size` bytes at `base`.
    ///
    /// **This is the only way memory comes to exist.** The core ships with
    /// none, so a board describes its whole map and two boards over the same
    /// core can differ -- which is what an RP2040 and a SAMD21 do, one putting
    /// flash at 0x10000000 and the other at zero.
    ///
    /// `fill` is the byte an untouched location reads. It defaults to zero,
    /// and flash should pass 0xFF: that is what erased flash reads on real
    /// parts, and it is also the loud answer, because 0xFFFF is not a valid
    /// Thumb encoding and stops the core. Zero-filled flash executes as a
    /// million `MOVS r0, r0` and looks like progress.
    ///
    /// `executable` is the field that earns this API. A stub region -- one
    /// standing in for contents this project cannot ship, like the RP2040 boot
    /// ROM -- must answer *data* reads, because firmware reads its function
    /// table and the oracle answers zero there too. But a *jump* into it would
    /// execute zeros, which decode as `MOVS r0, r0` and run quietly off the
    /// end. Marking it non-executable turns the one dangerous case loud while
    /// leaving the harmless one working.
    ///
    /// There are no built-in regions to sit alongside. An earlier version of
    /// this comment said flash and SRAM were "still hardcoded because every
    /// Armv6-M part this project targets has them at the same addresses" --
    /// which was false when written, since the SAMD21 shares this core and
    /// puts flash at zero. The constants are gone; the sentence is kept
    /// inverted so the next person does not re-derive the same excuse.
    /// False when it overlaps a region already added, having added nothing.
    bool add_region(uint32_t base, uint32_t size, bool executable,
                    uint8_t fill = 0);

    /// Forget every region. Paired with `clear_registers` in `reset`, because
    /// a reset machine has no board.
    void clear_regions();

    /// Forget every mapped register, and reset the System Control Space.
    ///
    /// Separate from `clear_memory`, which clears memory *contents*. Which
    /// registers exist is configuration -- which board this is -- and a
    /// conformance run that zeroes RAM between cases must not also
    /// un-install the board.
    ///
    /// **The System Control Space is not un-installed, it is reset**, because
    /// it is not a board's and cannot be absent. It goes here rather than only
    /// in `reset` because a session-scoped core reused across tests would
    /// otherwise carry an enabled SysTick -- and a pending exception -- into
    /// the next test, which is the leak `streams_` and `counters_` each had
    /// before them.
    void clear_registers();

    /// The address of the most recent failed access, and whether it was an
    /// instruction fetch.
    ///
    /// Diagnostics, not architecture -- a real part raises a HardFault and
    /// this core has no exceptions yet. It exists because "MemoryFault" alone
    /// is nearly useless when bringing up firmware: the address is what says
    /// *which peripheral is missing*, and 0xD0000000 versus 0x40034000 is the
    /// difference between SIO and a UART.
    uint32_t fault_address() const { return fault_address_; }
    bool fault_was_fetch() const { return fault_was_fetch_; }
    /// Whether the most recent failed access was a refused reset request
    /// rather than a fault (OH-327). `step` turns a `MemoryFault` it caused
    /// into `StepResult::ResetRequested`.
    ///
    /// Held with the address rather than passed back through every accessor,
    /// because a write's answer is a bool the whole executor already carries;
    /// a reason beside it would be a second return value threaded through
    /// every store for one register. Any other fault noted clears it.
    bool fault_was_reset_request() const { return fault_was_reset_request_; }
    /// Forget the reason, keeping the address. `step` calls this first, because
    /// some refusals note no address -- an exception return the frame or
    /// EXC_RETURN rules out -- and the reason a previous step left must not
    /// name this one.
    void forget_reset_request() { fault_was_reset_request_ = false; }
    /// Record that a *fetch* failed at `address`.
    ///
    /// Takes the address rather than only setting the flag, because the two
    /// ways a fetch can fail reach here differently: an absent address is
    /// recorded by the read that failed, but a *present but non-executable*
    /// one has no failed read to record it -- the read succeeded. Setting only
    /// the flag left that case reporting whatever address had faulted last,
    /// which for a freshly-installed board is zero. The diagnostic that exists
    /// to say which address a program wanted was naming a different one.
    void note_fetch_fault(uint32_t address) { note_fault(address, true); }

private:
    void note_fault(uint32_t address, bool fetch) const {
        fault_address_ = address;
        fault_was_fetch_ = fetch;
        fault_was_reset_request_ = false;
    }
    void note_reset_request(uint32_t address) const {
        note_fault(address, false);
        fault_was_reset_request_ = true;
    }

    void set_flag(uint32_t mask, bool on) {
        apsr_ = on ? (apsr_ | mask) : (apsr_ & ~mask);
    }

    /// The region a given address falls in, or nullptr. One lookup used by
    /// every access, so the map is stated once rather than repeated in each
    /// read and write.
    const std::vector<uint8_t>* region_for(uint32_t address, uint32_t bytes,
                                           uint32_t& offset) const;
    std::vector<uint8_t>* region_for(uint32_t address, uint32_t bytes,
                                     uint32_t& offset);

    std::array<uint32_t, 16> regs_{};
    uint32_t apsr_ = 0;
    Profile profile_ = Profile::V6M;
    uint8_t itstate_ = 0;
    std::array<uint32_t, kSingleRegisters> sregs_{};
    uint32_t fpscr_ = 0;
    bool fpca_ = false;
    Exclusive exclusive_{};
    /// Every region there is. A vector rather than a map because there are a
    /// handful and every access scans them; a hash lookup per byte would cost
    /// more than the scan saves.
    struct Extra {
        uint32_t base;
        uint32_t size;
        bool executable;
        uint8_t fill;
        std::vector<uint8_t> bytes;
    };
    std::vector<Extra> regions_;

    // `mutable` because the read path is const and this is a diagnostic, not
    // state the program can observe. Recorded at the single choke point where
    // an address fails to resolve, so no individual read or write has to
    // remember to set it.
    mutable uint32_t fault_address_ = 0;
    mutable bool fault_was_fetch_ = false;
    mutable bool fault_was_reset_request_ = false;

    /// `mutable` for exactly one field of it: **`SYST_CSR.COUNTFLAG` clears
    /// when it is read.** That is genuinely a read that changes state, so it
    /// cannot be served from a `const` path without it -- and the alternative,
    /// a COUNTFLAG that never clears, reports a wrap that already happened as
    /// if it were new. This class spends its comments refusing wrong answers
    /// in favour of loud ones, and there is no loud option here: the address is
    /// modelled and the read does answer. Nothing else in here is written by a
    /// read.
    mutable SystemControl scs_;

    /// Whether `address` is one of the System Control Space words modelled
    /// above. Consulted by `is_mapped`, so every accessor -- word, halfword
    /// and byte alike -- reaches the SCS by the path it already takes to
    /// reach a peripheral.
    bool in_system_control(uint32_t address) const;
    bool scs_read(uint32_t address, uint32_t& out) const;
    bool scs_write(uint32_t address, uint32_t value, uint32_t byte_mask);
    /// Which word of its NVIC bank `address` is, or -1 when it is in none --
    /// including a bank word past the lines this profile has.
    int nvic_word(uint32_t address) const;

    /// One mapped word. `target` and `source` name the address whose storage
    /// a write changes and a read derives from; for a plain register both are
    /// the address itself, which is what keeps the lookup uniform.
    struct Mapped {
        uint32_t value = 0;
        uint32_t target = 0;
        uint32_t source = 0;
        WriteOp op = WriteOp::Store;
        bool invert = false;
        bool readable = true;
        /// False for `map_constant`. A mirror does not need it -- its write
        /// lands in its own word while its read comes from `source`, so the
        /// stored value is never read back. A constant reads its own word, so
        /// for it the difference is observable.
        bool writable = true;
        uint32_t mask = 0xFFFFFFFFu;
        /// `map_field`: whether this word's bit 0 lives in `target`'s bit
        /// `shift` rather than here. `target` is the word's own address
        /// otherwise, so a plain register is unchanged by the field.
        bool field = false;
        uint32_t shift = 0;
    };

    /// A `map_stream` address: what gates it, and what has been written.
    ///
    /// Held beside `mmio_` rather than inside `Mapped` because a stream is the
    /// one behaviour that is not a word. Three fields on every mapped register
    /// to serve one of them would be the tail wagging the dog, and `Mapped` is
    /// copied on every lookup.
    struct Stream {
        uint32_t enable = 0;
        uint32_t enable_mask = 0;
        std::vector<uint8_t> bytes;
    };
    std::unordered_map<uint32_t, Stream> streams_;

    /// A `map_counter` address: its rate, and where it started counting. The
    /// count is `held` plus, while `running`, the ticks since `origin`.
    ///
    /// **`origin` is what makes a board's timer start at zero.** Without it a
    /// counter reads the machine's whole lifetime, so installing a board on a
    /// core that has already run gives its timer a head start -- and a test
    /// suite sharing one core watches each test's clock carry into the next.
    /// That is the same leak `streams_` had, arriving by a different door.
    /// Installing a board is this model's power-on, so counting from the map
    /// call is both the fix and the more accurate reading.
    struct Counter {
        uint32_t instructions_per_tick = 1;
        uint64_t origin = 0;
        /// The low `width` bits `map_counter` was given; what a read answers
        /// and a compare matches is the count under this.
        uint32_t mask = 0xFFFFFFFFu;
        uint32_t held = 0;
        bool running = true;
    };
    std::unordered_map<uint32_t, Counter> counters_;

    /// What a read of `counter` answers now.
    uint32_t count(const Counter& counter) const;

    /// A `map_counter_tasks` word: which counter it acts on, and how.
    enum class TaskKind { Start, Stop, Clear };
    struct Task {
        uint32_t counter = 0;
        TaskKind kind = TaskKind::Start;
    };
    std::unordered_map<uint32_t, Task> tasks_;
    void trigger(const Task& task);

    /// Tasks the current step has stored, in order. See `begin_step`.
    std::vector<Task> pending_tasks_;
    bool stepping_ = false;

    /// A `map_compare`: every field an address, plus the line it raises.
    ///
    /// **The counter is held by address and looked up on every tick**, so a
    /// `map_counter` over it -- which restarts its origin and may change its
    /// rate -- is followed rather than compared against a stale copy.
    struct Compare {
        uint32_t counter = 0;
        uint32_t compare = 0;
        uint32_t event = 0;
        uint32_t enable = 0;
        uint32_t enable_mask = 0;
        unsigned irq = 0;
        /// `map_overflow`: matched against 0 rather than a word, and
        /// `compare` is unused.
        bool overflow = false;
    };
    std::vector<Compare> compares_;

    /// Whether `attached`'s compare (an overflow has none), event and gate
    /// are still plain words
    /// (OH-326). `map_compare` refuses any that is not, and a board may map
    /// over one afterwards -- a mirror answers from its source, so an event
    /// set in its own word would never be read. Asked on every match and
    /// gate write rather than dropping the compare at the remap, so a compare
    /// follows the map as it follows its counter: a plain word mapped back
    /// serves again.
    bool compare_serves(const Compare& attached) const;

    /// A `map_input`: where its inputs are, which pins have pads, the two
    /// pad tests, and what the outside last drove.
    ///
    /// Beside `mmio_` for the reason `Counter` is: its read is computed from
    /// other registers, and a word per address cannot say that. Registered
    /// in `mmio_` too, as a word that ignores writes, so `is_mapped` answers
    /// for it and a write lands nowhere.
    struct Input {
        uint32_t out = 0;
        uint32_t enable = 0;
        uint32_t pad_base = 0;
        uint32_t pad_stride = 0;
        uint32_t pads = 0;
        uint32_t connect_mask = 0;
        uint32_t connect_value = 0;
        uint32_t pull_mask = 0;
        uint32_t pull_up_value = 0;
        uint32_t driven = 0;
        uint32_t levels = 0;
    };
    std::unordered_map<uint32_t, Input> inputs_;

    /// The level of every pin of `input`, or false having noted a fault at
    /// `address` where a register it is computed from cannot be read or is
    /// itself an input, which would read itself without end. See
    /// `map_input` for the order each bit is decided in.
    bool input_levels(const Input& input, uint32_t address, uint32_t& out) const;

    /// Forget the input at `at`, drive and all. Every `map_*` calls it for
    /// the address it maps, so anything mapped over an input replaces it --
    /// `mmio_read` asks `inputs_` before the stored word, and an input left
    /// behind would go on answering for an address it no longer owns.
    void forget_input(uint32_t at) { inputs_.erase(at); }

    /// Whether `address` is a word `map_register` made and nothing has made
    /// into anything else since -- the only kind whose stored value is what
    /// a read answers and a write changes.
    bool is_plain_word(uint32_t address) const;

    /// Retired instructions. Virtual time's only source; see `executed()`.
    uint64_t executed_ = 0;

    /// Word-aligned address to behaviour. A map rather than a range, so an
    /// unmodelled register inside a modelled peripheral still faults.
    std::unordered_map<uint32_t, Mapped> mmio_;

    bool mmio_read(uint32_t address, uint32_t& out) const;

    /// Whether `mmio_write` would take this write, noting the fault where it
    /// would not. **Every refusal a mapped word makes is decided here and
    /// nowhere else**: `mmio_write` asks this first and then only acts, so the
    /// answer `accepts_word` gives a multi-word store and the one the store's
    /// own writes meet cannot drift apart.
    bool mmio_accepts(uint32_t address, uint32_t value, uint32_t byte_mask) const;

    /// `byte_mask` selects which bytes of the word the write touches, so a
    /// `STRB` reaches a mapped register without disturbing its neighbours.
    ///
    /// **A mask rather than a read-modify-write, and the difference is not
    /// cosmetic.** RMW would read the word, replace one byte and store the
    /// result -- and storing a whole word through a `Set` alias sets every bit
    /// that happened to be in the value read, rather than the eight the
    /// instruction addressed. The mask keeps the untouched bytes contributing
    /// zero, which is the identity for set, clear and xor alike.
    bool mmio_write(uint32_t address, uint32_t value,
                    uint32_t byte_mask = 0xFFFFFFFFu);
};

}  // namespace cortexm0

#endif
