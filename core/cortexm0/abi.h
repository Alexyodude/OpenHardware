// OpenHardware — the Cortex-M0+ core's C ABI.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// The same contract the i8086 core's abi.h keeps, and for the same reason: a
// struct declared on both sides of a ctypes boundary is a shape agreed twice,
// and a field added to one side and not the other neither fails to compile nor
// fails to load -- it silently reads the wrong bytes. `cortexm0_abi_version`
// and `cortexm0_regs_size` exist so Python can assert the two agree before
// running anything.

#ifndef OPENHARDWARE_CORTEXM0_ABI_H
#define OPENHARDWARE_CORTEXM0_ABI_H

#include <stdint.h>

#if defined(_WIN32)
#define CORTEXM0_API __declspec(dllexport)
#else
#define CORTEXM0_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

/// Bumped whenever this header's shape changes. Python refuses to run against
/// a library that disagrees, which turns a silent struct mismatch into a clear
/// failure at import.
#define CORTEXM0_ABI_VERSION 25

/// r0-r15, then the flags.
///
/// The register array is indexed, not named, because the corpus delivers
/// `regs` as a 16-element list and every crossing is positional there. That is
/// the opposite of the i8086 core's by-name convention, and it is deliberate:
/// matching the corpus's own shape is what removes the translation step where
/// a transcription error would live.
///
/// r13 is SP, r14 is LR, r15 is PC. `apsr` carries N, Z, C and V in bits 31
/// down to 28 and nothing else -- the unmodelled bits are dropped on write
/// rather than stored, so they cannot round-trip and look supported.
typedef struct {
    uint32_t r[16];
    uint32_t apsr;
} CortexM0Registers;

/// The floating-point extension's registers (OH-271): S0-S31, FPSCR, and the
/// extension's own CONTROL bit, FPCA (bit 2) -- the only bit of `control` this
/// struct reads or writes. The whole of CONTROL, with SPSEL, is
/// `CortexM0SystemRegisters`'s. A struct of its own rather than fields on
/// CortexM0Registers, whose shape every board and test agrees on.
/// `fpscr` keeps only the bits FPv4-SP has, as `apsr` keeps only NZCV.
typedef struct {
    uint32_t s[32];
    uint32_t fpscr;
    uint32_t control;
} CortexM0FpRegisters;

/// The special registers an RTOS port reads and writes with MRS and MSR
/// (OH-288, OH-366): both stack pointers, BASEPRI, FAULTMASK, and CONTROL.
///
/// `msp` and `psp` are the two stacks by name, whichever one R13 is. `control`
/// is CONTROL as MRS reads it: SPSEL in bit 1 and FPCA in bit 2 (FPCA only
/// under Armv7E-M), nPRIV (bit 0) not modelled and always zero. `basepri` is
/// held to the bits a priority field implements. On write the order is
/// SPSEL, then the stacks, so `msp` and `psp` land on the right registers
/// whichever stack the new SPSEL selects; SPSEL is not changed in Handler
/// mode, as MSR CONTROL does not.
typedef struct {
    uint32_t msp;
    uint32_t psp;
    uint32_t basepri;
    uint32_t faultmask;
    uint32_t control;
} CortexM0SystemRegisters;

typedef struct CortexM0Cpu CortexM0Cpu;

CORTEXM0_API int cortexm0_abi_version(void);
/// sizeof(CortexM0Registers), so Python can check its mirror matches.
CORTEXM0_API uint32_t cortexm0_regs_size(void);
/// sizeof(CortexM0FpRegisters), checked the same way.
CORTEXM0_API uint32_t cortexm0_fp_regs_size(void);
/// sizeof(CortexM0SystemRegisters), checked the same way.
CORTEXM0_API uint32_t cortexm0_system_regs_size(void);

CORTEXM0_API CortexM0Cpu* cortexm0_new(void);
CORTEXM0_API void cortexm0_free(CortexM0Cpu* cpu);
CORTEXM0_API void cortexm0_reset(CortexM0Cpu* cpu);

CORTEXM0_API void cortexm0_get_regs(const CortexM0Cpu* cpu, CortexM0Registers* out);
CORTEXM0_API void cortexm0_set_regs(CortexM0Cpu* cpu, const CortexM0Registers* in);
CORTEXM0_API void cortexm0_get_fp(const CortexM0Cpu* cpu, CortexM0FpRegisters* out);
CORTEXM0_API void cortexm0_set_fp(CortexM0Cpu* cpu, const CortexM0FpRegisters* in);
CORTEXM0_API void cortexm0_get_system(const CortexM0Cpu* cpu, CortexM0SystemRegisters* out);
CORTEXM0_API void cortexm0_set_system(CortexM0Cpu* cpu, const CortexM0SystemRegisters* in);

/// 0 on a fault, having read or written nothing. Not a zero-filled read: an
/// address this core does not model is not the same as an address holding
/// zero, and a conformance harness has to be able to tell them apart.
CORTEXM0_API int cortexm0_read_word(const CortexM0Cpu* cpu, uint32_t address,
                                    uint32_t* out);
CORTEXM0_API int cortexm0_write_word(CortexM0Cpu* cpu, uint32_t address, uint32_t value);
CORTEXM0_API int cortexm0_write_halfword(CortexM0Cpu* cpu, uint32_t address,
                                         uint16_t value);

/// Bulk transfer, so a conformance case's scratch words are one call rather
/// than one per word. The corpus has thousands of cases.
CORTEXM0_API int cortexm0_write_block(CortexM0Cpu* cpu, uint32_t address,
                                      const uint8_t* data, uint32_t length);
CORTEXM0_API int cortexm0_read_block(const CortexM0Cpu* cpu, uint32_t address,
                                     uint8_t* out, uint32_t length);

CORTEXM0_API void cortexm0_clear_memory(CortexM0Cpu* cpu);
/// Forget every mapped register. Separate from clearing memory contents.
CORTEXM0_API void cortexm0_clear_registers(CortexM0Cpu* cpu);

/// A readable, writable region of `size` bytes at `base`. `executable` 0 makes
/// a fetch from it fault while data reads still answer -- what a stub standing
/// in for contents this project cannot ship needs. See cpu.h.
/// 0 when it overlaps a region already added, having added nothing.
CORTEXM0_API int cortexm0_add_region(CortexM0Cpu* cpu, uint32_t base,
                                     uint32_t size, int executable,
                                     uint8_t fill);
CORTEXM0_API void cortexm0_clear_regions(CortexM0Cpu* cpu);

/// Make one memory-mapped word respond, reads-as-written. See cpu.h: only
/// registered addresses respond, so an unmodelled peripheral still faults
/// rather than reading as zero and hanging a poll loop.
CORTEXM0_API void cortexm0_map_register(CortexM0Cpu* cpu, uint32_t address,
                                        uint32_t value);
CORTEXM0_API int cortexm0_is_mapped(const CortexM0Cpu* cpu, uint32_t address);

/// `op`: 0 store, 1 set, 2 clear, 3 xor. An address whose write applies `op`
/// to `target`'s word -- the RP2040's atomic aliases, STM32's BSRR. The
/// offsets that mean "set" on a given chip are the caller's business.
/// `readable` 0 makes it read as zero: a dedicated write-only register such as
/// SIO's GPIO_OUT_SET, as against a bus alias window which reads through to the
/// register it aliases. See cpu.h.
CORTEXM0_API void cortexm0_map_alias(CortexM0Cpu* cpu, uint32_t address,
                                     uint32_t target, int op, int readable);

/// An address whose read derives from `source`, optionally inverted and
/// masked. RP2040's RESET_DONE is `~RESET`; a driver polls it in a loop, so a
/// mirror that did not follow would spin forever.
CORTEXM0_API void cortexm0_map_mirror(CortexM0Cpu* cpu, uint32_t address,
                                      uint32_t source, int invert, uint32_t mask);

/// A register of its own whose bit 0 is bit `shift` of `target`'s word: the
/// nRF52840's `PIN_CNF[n].DIR`, which the PS says is the same bit as the
/// port's `DIR` bit n. A write stores the word and copies bit 0 across; a read
/// answers the word with bit 0 taken from `target`. See cpu.h.
CORTEXM0_API void cortexm0_map_field(CortexM0Cpu* cpu, uint32_t address,
                                     uint32_t target, uint32_t shift);

/// A word that resets to `value` and keeps only the bits of `mask`: a read
/// answers `stored & mask`, so a field register such as the nRF52840's TEMP
/// A0 reads zeros above its 12 bits whatever was written. See cpu.h.
CORTEXM0_API void cortexm0_map_masked(CortexM0Cpu* cpu, uint32_t address,
                                      uint32_t value, uint32_t mask);

/// An address whose reads answer `value` and whose writes are ignored: a
/// read-only status register. `cortexm0_map_mirror` cannot stand in, because a
/// mirror reads from a source register and a constant has none.
CORTEXM0_API void cortexm0_map_constant(CortexM0Cpu* cpu, uint32_t address,
                                        uint32_t value);

/// An address whose writes append a byte to a captured stream: a TX FIFO,
/// where a plain register would keep only the last character written.
///
/// Captured only while `enable_address & enable_mask` is non-zero -- a disabled
/// UART transmits nothing, and a model without the gate lets firmware appear to
/// print before it enabled the peripheral. See cpu.h.
CORTEXM0_API void cortexm0_map_stream(CortexM0Cpu* cpu, uint32_t address,
                                      uint32_t enable_address,
                                      uint32_t enable_mask);

/// Copy up to `capacity` bytes of the stream at `address` into `out`, and
/// return how many bytes the stream holds.
///
/// The return value is the true length, not the number copied, so a caller
/// that passed too small a buffer can tell -- rather than silently reading a
/// truncated prefix as if it were the whole output.
CORTEXM0_API uint32_t cortexm0_stream(const CortexM0Cpu* cpu, uint32_t address,
                                      uint8_t* out, uint32_t capacity);

/// An address whose read answers `executed / instructions_per_tick`: a
/// free-running counter such as the RP2040's TIMERAWL, which pico-sdk's
/// `timer_busy_wait_us_32()` spins on. A register that does not advance makes
/// that loop run forever, and unlike a missing register it cannot be made loud
/// -- the address is modelled and the read does answer. `instructions_per_tick`
/// is a stated approximation; this core has no cycle model. The count wraps
/// at `width` bits, as an nRF52 RTC's 24-bit COUNTER does; 0 or past 32 is
/// the whole word. See cpu.h.
CORTEXM0_API void cortexm0_map_counter(CortexM0Cpu* cpu, uint32_t address,
                                       uint32_t instructions_per_tick,
                                       uint32_t width);

/// Attach a compare to the `cortexm0_map_counter` at `counter`: when the count
/// becomes the word at `compare`, `event`'s word is set to 1 and, while
/// `enable & enable_mask` is non-zero, NVIC line `irq` pends -- as it does
/// when a write sets that gate while the event reads 1. Returns 1, or 0
/// having attached nothing when `counter` does not count, any of the three
/// words is not a plain `cortexm0_map_register` word, or `irq` is past this
/// profile's NVIC lines. See cpu.h.
CORTEXM0_API int cortexm0_map_compare(CortexM0Cpu* cpu, uint32_t counter,
                                      uint32_t compare, uint32_t event,
                                      uint32_t irq, uint32_t enable,
                                      uint32_t enable_mask);

/// Attach an overflow to the `cortexm0_map_counter` at `counter`: when the
/// count wraps to 0 at its width, `event`'s word is set to 1 and, while
/// `enable & enable_mask` is non-zero, NVIC line `irq` pends -- an nRF52
/// RTC's EVENTS_OVRFLW. Returns 1, or 0 having attached nothing for the
/// reasons `cortexm0_map_compare` gives, less the compare word. See cpu.h.
CORTEXM0_API int cortexm0_map_overflow(CortexM0Cpu* cpu, uint32_t counter,
                                       uint32_t event, uint32_t irq,
                                       uint32_t enable, uint32_t enable_mask);

/// Bind three write-only task words to the `cortexm0_map_counter` at `counter`
/// and stop it at 0: a write with bit 0 set to `start`, `stop` or `clear` runs
/// the count, holds it, or sets it to 0 -- an nRF52 RTC's TASKS_START,
/// TASKS_STOP and TASKS_CLEAR. Returns 1, or 0 having bound nothing when
/// `counter` does not count or the words are not three addresses other than
/// the counter's own. See cpu.h.
CORTEXM0_API int cortexm0_map_counter_tasks(CortexM0Cpu* cpu, uint32_t counter,
                                            uint32_t start, uint32_t stop,
                                            uint32_t clear);

/// A read-only register whose read answers the level on each pin in `pads`:
/// 0 where `pad & connect_mask` is not `connect_value`, the pad being the
/// word at `pad_base + n * pad_stride`; `out`'s bit where `enable`'s is set;
/// the `cortexm0_drive_input` level where one drives the pin; 1 where
/// `pad & pull_mask` is `pull_up_value`; 0 otherwise. An nRF52840's GPIO IN
/// over PIN_CNF. See cpu.h.
CORTEXM0_API void cortexm0_map_input(CortexM0Cpu* cpu, uint32_t address,
                                     uint32_t out, uint32_t enable,
                                     uint32_t pad_base, uint32_t pad_stride,
                                     uint32_t pads, uint32_t connect_mask,
                                     uint32_t connect_value, uint32_t pull_mask,
                                     uint32_t pull_up_value);

/// What the outside drives onto the pins of the input register at `address`:
/// `driven` which pins, `levels` to what, replacing the last call's whole
/// statement. Returns 1, or 0 having changed nothing when `address` is no
/// `cortexm0_map_input` register.
CORTEXM0_API int cortexm0_drive_input(CortexM0Cpu* cpu, uint32_t address,
                                      uint32_t driven, uint32_t levels);

/// Instructions retired since the core was created. Virtual time's only source.
CORTEXM0_API uint64_t cortexm0_executed(const CortexM0Cpu* cpu);

/// Execute one instruction at PC, advancing PC past it.
///
/// Returns 0 on success, 1 for an encoding this core does not implement,
/// 2 when memory refused the access -- either an address no region covers, or
/// a fetch from a region that exists and is not executable; ask
/// `cortexm0_fault_address` and `cortexm0_in_range` which -- 3 for a
/// floating-point instruction while CPACR denies the FPU, the part's NOCP
/// UsageFault (OH-271), and 4 when the firmware asked for a reset: a keyed
/// write to AIRCR setting SYSRESETREQ, VECTCLRACTIVE or VECTRESET, which the
/// core refuses and reports as itself rather than as 2 (OH-327).
///
/// On 1, 2, 3 and 4 the processor is untouched, PC included -- so a caller can
/// report exactly which instruction stopped it, and a conformance case can
/// never pass by accident because an unwritten encoding behaved like a NOP.
///
/// 2 is separate from 1 because they mean different things to whoever is
/// watching: 1 is a hole in this emulator's instruction set, 2 is a program
/// that ran off into space this core does not model. 4 is separate from 2 for
/// the same reason: `NVIC_SystemReset` is a program doing what it means to,
/// and a missing register is a board that is not finished.
CORTEXM0_API int cortexm0_step(CortexM0Cpu* cpu);

/// Step up to `limit` times, stopping at the first cortexm0_step that does not
/// return 0, and return what the last one returned; 0 when all `limit`
/// were taken, or `limit` is 0 (OH-681).
///
/// `*retired` is how many returned 0. It is zeroed first and written after
/// every step rather than once at the end, so if the core faults on the host
/// and this never returns, it still says how many had finished.
///
/// A loop over cortexm0_step and nothing more, so a run and as many steps leave
/// the same machine: what it saves is the caller's crossing into the core.
CORTEXM0_API int cortexm0_run(CortexM0Cpu* cpu, uint32_t limit,
                              volatile uint32_t* retired);

/// The PC the most recent cortexm0_step began at; zero before the first.
///
/// For when the core faults on the host part-way through a step (OH-225): a
/// step advances PC before executing, so afterwards PC names the next
/// instruction rather than the one that faulted. Recorded before a due
/// SysTick's entry too, so on a step that entered the handler it is the
/// instruction that was interrupted. Every step records it, at the cost of
/// one store, so a caller need not read PC before each step to have it.
CORTEXM0_API uint32_t cortexm0_step_entry(const CortexM0Cpu* cpu);

/// The architecture profile `cortexm0_step` decodes for: 0 Armv6-M, the
/// default and what `cortexm0_reset` restores, and 1 Armv7E-M (OH-64). Any
/// other value is ignored rather than stored, so the profile is always one
/// the core has. See `Profile` in cpu.h for why it is one core with a switch.
CORTEXM0_API void cortexm0_set_profile(CortexM0Cpu* cpu, int profile);
CORTEXM0_API int cortexm0_profile(const CortexM0Cpu* cpu);

/// EPSR's IT[7:0]: zero outside an IT block. Readable so a test can see a
/// block open and close, and writable so a caller that loads a register
/// snapshot taken mid-block can restore it. Kept out of CortexM0Registers so
/// that struct's shape, which every board and test already agrees on, stays
/// as it is.
CORTEXM0_API uint32_t cortexm0_itstate(const CortexM0Cpu* cpu);
CORTEXM0_API void cortexm0_set_itstate(CortexM0Cpu* cpu, uint32_t itstate);

/// The address of the most recent failed access, and whether it was a fetch.
/// Only meaningful straight after a step returned 2. See cpu.h for why the
/// address is the diagnostic that matters when bringing up firmware.
CORTEXM0_API uint32_t cortexm0_fault_address(const CortexM0Cpu* cpu);
CORTEXM0_API int cortexm0_fault_was_fetch(const CortexM0Cpu* cpu);

/// Whether `address` falls in any region. Lets a caller tell the two fetch
/// failures apart: an address that does not exist, and one that exists but is
/// not executable. They mean different things -- a missing memory map versus a
/// jump into a stub -- and one message for both sends the reader the wrong way.
CORTEXM0_API int cortexm0_in_range(const CortexM0Cpu* cpu, uint32_t address,
                                   uint32_t bytes);

#ifdef __cplusplus
}  // extern "C"
#endif

#endif
