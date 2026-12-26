// OpenHardware — the AVR core's C ABI.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// The same contract the other three cores keep. The one shape difference is
// that every accessor names WHICH address space it means, because this machine
// has two and they overlap -- see cpu.h.

#ifndef OPENHARDWARE_AVR_ABI_H
#define OPENHARDWARE_AVR_ABI_H

#include <stdint.h>

#if defined(_WIN32)
#define AVR_API __declspec(dllexport)
#else
#define AVR_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

/// Bumped whenever this header's shape changes.
#define AVR_ABI_VERSION 20

typedef struct AvrCpu AvrCpu;

AVR_API int avr_abi_version(void);

AVR_API AvrCpu* avr_new(void);
AVR_API void avr_free(AvrCpu* cpu);
AVR_API void avr_reset(AvrCpu* cpu);

/// Size the two spaces. `program_words` is in 16-bit WORDS, because that is
/// what the PC counts; `data_bytes` is in bytes. A size past what an AVR has, or
/// fewer than 0x60 bytes of data, which SREG needs, is refused: nothing changes.
AVR_API void avr_configure(AvrCpu* cpu, uint32_t program_words, uint32_t data_bytes);
AVR_API uint32_t avr_program_words(const AvrCpu* cpu);
AVR_API uint32_t avr_data_bytes(const AvrCpu* cpu);

/// Give the machine a 16-bit timer. Call AFTER `avr_configure`, which drops it.
///
/// `registers` is the DATA address of TCCRnA, and the rest of the block --
/// TCCRnB, TCCRnC, TCNTn, ICRn, OCRnA, OCRnB -- follows it as it does on every
/// part of this family. `flag` and `enable` are DATA addresses and the four
/// vectors WORD addresses. Each pad is the PINx that reads OCnA or OCnB, a DATA
/// address, and the pad's mask in it, zero for one that is not wired. Returns 0
/// and maps nothing if any is out of range.
AVR_API int avr_map_timer16(AvrCpu* cpu, uint16_t registers, uint16_t flag,
                            uint16_t enable, uint32_t capture_vector,
                            uint32_t compare_a_vector,
                            uint32_t compare_b_vector,
                            uint32_t overflow_vector, uint16_t pad_a_pin,
                            uint8_t pad_a_mask, uint16_t pad_b_pin,
                            uint8_t pad_b_mask);

/// Give the machine an 8-bit timer. Call AFTER `avr_configure`, which drops
/// it. One whose counter is already mapped is replaced.
///
/// Flat parameters rather than a struct pointer, so the Python binding is
/// ctypes scalars and nothing has to agree about a layout across the boundary
/// -- the same reason every other call here takes its arguments this way.
///
/// `counter` to `enable` are DATA addresses, in the order TCNTn, TCCRnA,
/// TCCRnB, OCRnA, OCRnB, TIFRn and TIMSKn. The three vectors are WORD
/// addresses. Those two spaces overlap on this machine, which is why each is
/// named. `prescalers` is instructions per tick for each value of the clock
/// select bits: 0 where they stop the counter, otherwise a power of two.
/// `pad_a_pin` and `pad_a_mask` say where OCnA is read: a PINx and the pad's
/// bit in it, with a mask of 0 for a pad not wired up. OCnB's are the same.
/// Returns 0 and maps nothing if any of them is out of range.
AVR_API int avr_map_compare_timer(
    AvrCpu* cpu, uint16_t counter, uint16_t control_a, uint16_t control_b,
    uint16_t compare_a, uint16_t compare_b, uint16_t flag, uint16_t enable,
    uint32_t compare_a_vector, uint32_t compare_b_vector,
    uint32_t overflow_vector, const uint16_t prescalers[8], uint16_t pad_a_pin,
    uint8_t pad_a_mask, uint16_t pad_b_pin, uint8_t pad_b_mask);

/// Give the machine a USART. Call AFTER `avr_configure`, which drops it.
///
/// `data`, `status` and `control` are DATA addresses. `ready_mask` is the bits
/// of `status` that always read set -- UDRE0 and TXC0, which is what makes
/// Arduino's fast path fire and its `flush()` return. Returns 0 and maps
/// nothing if any address is out of range or `enable_bit` is not 0-7. UCSRnC is
/// taken to be at `status` + 2, where the ATmega328P has it, and resets to
/// eight data bits.
AVR_API int avr_map_usart(AvrCpu* cpu, uint16_t data, uint16_t status,
                          uint16_t control, uint8_t enable_bit,
                          uint8_t ready_mask);

/// Everything the USART has transmitted, oldest byte first.
///
/// Returns the true length whether or not `out` is null, so a caller asks for
/// the length first and reads second rather than guessing a buffer size --
/// the arrangement `cortexm0_stream` already uses.
AVR_API uint32_t avr_usart_output(const AvrCpu* cpu, uint8_t* out, uint32_t max);

/// Give the machine a TWI, on a bus with nothing on it. Call AFTER
/// `avr_configure`, which drops it.
///
/// `status`, `address`, `data` and `control` are DATA addresses -- TWSR,
/// TWAR, TWDR and TWCR -- and `vector` is a WORD address. Returns 0 and maps
/// nothing if one is out of range or two of the registers are the same.
AVR_API int avr_map_twi(AvrCpu* cpu, uint16_t status, uint16_t address,
                        uint16_t data, uint16_t control, uint32_t vector);

/// Give the machine a watchdog. Call AFTER `avr_configure`, which drops it.
///
/// `control` is WDTCSR and `status` is MCUSR, both DATA addresses; `vector` is
/// a WORD address. `instructions` is the shortest time-out, the one WDP 0
/// asks for. With `bootloader_clears` nonzero, a restart leaves both registers
/// at zero, as Optiboot does, instead of WDRF and WDE set. Returns 0 and maps
/// nothing if an address or the vector is out of range, the two addresses are
/// the same, or `instructions` is zero.
AVR_API int avr_map_watchdog(AvrCpu* cpu, uint16_t control, uint16_t status,
                             uint32_t vector, uint32_t instructions,
                             int bootloader_clears);

/// Make `pin` read the level on each of a port's pins. Call AFTER
/// `avr_configure`, which drops every port.
///
/// All three are DATA addresses: PINx, DDRx and PORTx. Returns 0 and maps
/// nothing if one is out of range or two are the same. Mapping a `pin` that
/// is mapped already replaces it and forgets what was driving it.
AVR_API int avr_map_port(AvrCpu* cpu, uint16_t pin, uint16_t direction,
                         uint16_t output);

/// Hold the pins set in `driven` at their bits of `levels`, and let go of
/// every other pin of that port. Survives `avr_reset`. Returns 0 if `pin` is
/// not a mapped port's.
AVR_API int avr_drive_port(AvrCpu* cpu, uint16_t pin, uint8_t driven,
                           uint8_t levels);

/// Say which pins of a port are held at a voltage, and which of those read
/// `high` and which `low`; one in neither is between the input levels, and
/// reads as an open pin does. Separate from `avr_drive_port`, and it wins where
/// both name a pin. Survives `avr_reset`. Returns 0, changing nothing, if `pin`
/// is not a mapped port's, a pin is in both, or one is not in `held`.
AVR_API int avr_hold_port(AvrCpu* cpu, uint16_t pin, uint8_t held, uint8_t high,
                          uint8_t low);

/// Give the machine `bytes` of EEPROM, every cell 0xFF. Call AFTER
/// `avr_configure`, which drops it. The cells survive `avr_reset`.
///
/// `control`, `data`, `address_low` and `address_high` are DATA addresses, of
/// EECR, EEDR, EEARL and EEARH; `vector` is a WORD address, of the EEPROM
/// ready handler. `write_steps` is how many instructions an erase and write
/// takes, and `split_steps` how many either takes alone. Returns 0 and maps
/// nothing if a register is out of range or two are the same, the vector is
/// out of range, a time is zero, or `bytes` is not a power of two up to 65536.
AVR_API int avr_map_eeprom(AvrCpu* cpu, uint16_t control, uint16_t data,
                           uint16_t address_low, uint16_t address_high,
                           uint32_t vector, uint32_t write_steps,
                           uint32_t split_steps, uint32_t bytes);

/// Give the machine an ADC. Call AFTER `avr_configure`, which drops it.
///
/// `data` is ADCL's DATA address and ADCH is the byte after it; `control` is
/// ADCSRA, ADCSRB is the byte after that, and `mux` is ADMUX. `vector` is a
/// WORD address. Returns 0 and maps nothing if one is out of range or two
/// registers are the same.
AVR_API int avr_map_adc(AvrCpu* cpu, uint16_t data, uint16_t control,
                        uint16_t mux, uint32_t vector);

/// Say what the ADC converts each selection to: 256 entries indexed by ADMUX
/// with ADLAR and its reserved bit clear, each a ten-bit code or 0xFFFF for a
/// selection with no answer. Starting a conversion on one of those is a refused
/// access. A channel given a pad by `avr_map_adc_pad` uses its code only as that
/// says. Survives `avr_reset`. Returns 0, changing nothing, if no ADC is mapped
/// or a code is neither.
AVR_API int avr_hold_adc(AvrCpu* cpu, const uint16_t* codes);

/// Say that ADC `channel`, 0 to 15, converts bit `bit` of the port mapped by
/// `pin`. From then on it converts its `avr_hold_adc` code only while
/// `avr_hold_port` holds that pin and the program does not drive it, and
/// otherwise the level the pin reads. Call AFTER `avr_map_adc`, which drops
/// every one. Returns 0 if there is no such ADC, channel, port or bit.
AVR_API int avr_map_adc_pad(AvrCpu* cpu, uint8_t channel, uint16_t pin,
                            uint8_t bit);

/// Give the machine an SPI master. Call AFTER `avr_map_port` has mapped the
/// port MISO is on; `avr_configure` drops both.
///
/// `control`, `status` and `data` are SPCR, SPSR and SPDR as DATA addresses.
/// `miso_pin` is the PINx that MISO is bit `miso_bit` of, and `vector` the
/// handler as a WORD address. Returns 0 and maps nothing if a register or the
/// vector is out of range, two registers are the same, `miso_pin` is no mapped
/// port's, or `miso_bit` is not 0-7.
AVR_API int avr_map_spi(AvrCpu* cpu, uint16_t control, uint16_t status,
                        uint16_t data, uint16_t miso_pin, uint8_t miso_bit,
                        uint32_t vector);

/// Every byte the SPI has sent, read the way `avr_usart_output` is.
AVR_API uint32_t avr_spi_output(const AvrCpu* cpu, uint8_t* out, uint32_t max);

/// Make a pin raise INT0 or INT1. Call AFTER `avr_map_port` for its port;
/// `avr_configure` drops both.
///
/// `flag`, `enable` and `bit` are EIFR, EIMSK and the interrupt's bit in both.
/// `vector` is a WORD address. `pin` is the port's PINx and `pin_bit` the pin.
/// `sense` is EICRA, whose two bits from `2 * bit` up choose the low level,
/// either edge, a falling edge or a rising one. Returns 0 and maps nothing if
/// an address is out of range, `pin` is no mapped port's, `pin_bit` is not 0-7
/// or `bit` not 0-3. Mapping a vector this or `avr_map_pin_change`
/// has mapped already replaces it.
AVR_API int avr_map_external_interrupt(AvrCpu* cpu, uint16_t flag,
                                       uint16_t enable, uint8_t bit,
                                       uint32_t vector, uint16_t pin,
                                       uint8_t pin_bit, uint16_t sense);

/// Make either edge on some of a port's pins raise its pin change interrupt.
///
/// `flag`, `enable` and `bit` are PCIFR, PCICR and the port's bit in both, and
/// `mask` is the PCMSKn that names the pins watched. `last_bit`, 0-7, is the
/// highest bit it has: those past it read zero. Otherwise as above, with `bit`
/// 0-7.
AVR_API int avr_map_pin_change(AvrCpu* cpu, uint16_t flag, uint16_t enable,
                               uint8_t bit, uint32_t vector, uint16_t pin,
                               uint16_t mask, uint8_t last_bit);

/// 1 while an interrupt cannot be taken on the next step because `sei`, `reti`
/// or a store to SREG just set I. A property of the machine and not an
/// implementation detail: it is the difference between the next step being an
/// instruction and the next step being a vector.
AVR_API int avr_interrupt_inhibited(const AvrCpu* cpu);

/// 0 on a refused access, having read or written nothing.
AVR_API int avr_read_program(const AvrCpu* cpu, uint32_t address, uint16_t* out);
AVR_API int avr_write_program(AvrCpu* cpu, uint32_t address, uint16_t value);
AVR_API int avr_read_data(const AvrCpu* cpu, uint16_t address, uint8_t* out);
AVR_API int avr_write_data(AvrCpu* cpu, uint16_t address, uint8_t value);

/// Load a compiled image into program memory. `length` is in BYTES and must be
/// even; the image is little-endian words, which is what avr-objcopy emits.
AVR_API int avr_write_program_block(AvrCpu* cpu, uint32_t address,
                                    const uint8_t* data, uint32_t length);

/// r0 to r31. An index past r31 reads 0, and writing one changes nothing.
AVR_API uint8_t avr_reg(const AvrCpu* cpu, uint8_t index);
AVR_API void avr_set_reg(AvrCpu* cpu, uint8_t index, uint8_t value);
AVR_API uint8_t avr_sreg(const AvrCpu* cpu);
AVR_API uint16_t avr_sp(const AvrCpu* cpu);
AVR_API uint32_t avr_pc(const AvrCpu* cpu);
AVR_API void avr_set_pc(AvrCpu* cpu, uint32_t value);
AVR_API uint64_t avr_executed(const AvrCpu* cpu);

/// 0 ok, 1 an encoding this core does not implement, 2 a refused access.
AVR_API int avr_step(AvrCpu* cpu);

/// Step up to `limit` times, stopping at the first avr_step that does not
/// return 0, and return what the last one returned; 0 when all `limit`
/// were taken, or `limit` is 0 (OH-681).
///
/// `*retired` is how many returned 0. It is zeroed first and written after
/// every step rather than once at the end, so if the core faults on the host
/// and this never returns, it still says how many had finished.
///
/// A loop over avr_step and nothing more, so a run and as many steps leave
/// the same machine: what it saves is the caller's crossing into the core.
AVR_API int avr_run(AvrCpu* cpu, uint32_t limit, volatile uint32_t* retired);

/// The word the most recent avr_step began at; zero before the first.
///
/// For when the core faults on the host part-way through an instruction
/// (OH-223): avr_step advances the PC before executing, so afterwards the PC
/// names the next instruction rather than the one that faulted. Every step
/// records it, at the cost of one store, so a caller need not read the PC
/// before each step to have it.
AVR_API uint32_t avr_step_entry(const AvrCpu* cpu);

AVR_API uint32_t avr_fault_address(const AvrCpu* cpu);
AVR_API int avr_fault_was_program(const AvrCpu* cpu);

/// Why a peripheral refused the most recent refused access, or "" when the
/// address was outside the space. Owned by the machine and good until the next
/// call on it.
AVR_API const char* avr_fault_reason(const AvrCpu* cpu);

#ifdef __cplusplus
}
#endif

#endif
