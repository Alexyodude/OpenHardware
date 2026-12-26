// OpenHardware — the AVR core's C ABI.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.

#include "abi.h"

#include "cpu.h"
#include "exec.h"

namespace {

struct Handle {
    avr::Cpu cpu;
    // The word the most recent avr_step began at, for avr_step_entry
    // (OH-223). Kept here rather than in avr::Cpu: it is a fact about the
    // ABI's calls, not about the part.
    uint32_t step_pc = 0;
};

inline Handle* as_handle(AvrCpu* cpu) { return reinterpret_cast<Handle*>(cpu); }
inline const Handle* as_handle(const AvrCpu* cpu) {
    return reinterpret_cast<const Handle*>(cpu);
}

/// The bytes a peripheral has sent, by the arrangement `avr_usart_output`
/// states: the true length always, and at most `max` of them into `out`.
uint32_t copy_out(const std::vector<uint8_t>& sent, uint8_t* out, uint32_t max) {
    const uint32_t length = static_cast<uint32_t>(sent.size());
    if (out != nullptr) {
        const uint32_t take = length < max ? length : max;
        for (uint32_t i = 0; i < take; ++i) {
            out[i] = sent[i];
        }
    }
    return length;
}

}  // namespace

extern "C" {

int avr_abi_version(void) { return AVR_ABI_VERSION; }

AvrCpu* avr_new(void) { return reinterpret_cast<AvrCpu*>(new Handle()); }
void avr_free(AvrCpu* cpu) { delete as_handle(cpu); }
void avr_reset(AvrCpu* cpu) { as_handle(cpu)->cpu.reset(); }

void avr_configure(AvrCpu* cpu, uint32_t program_words, uint32_t data_bytes) {
    as_handle(cpu)->cpu.configure(program_words, data_bytes);
}
uint32_t avr_program_words(const AvrCpu* cpu) {
    return as_handle(cpu)->cpu.program_words();
}
uint32_t avr_data_bytes(const AvrCpu* cpu) {
    return as_handle(cpu)->cpu.data_bytes();
}

int avr_read_program(const AvrCpu* cpu, uint32_t address, uint16_t* out) {
    return as_handle(cpu)->cpu.read_program(address, *out) ? 1 : 0;
}
int avr_write_program(AvrCpu* cpu, uint32_t address, uint16_t value) {
    return as_handle(cpu)->cpu.write_program(address, value) ? 1 : 0;
}
int avr_read_data(const AvrCpu* cpu, uint16_t address, uint8_t* out) {
    return as_handle(cpu)->cpu.read_data(address, *out) ? 1 : 0;
}
int avr_write_data(AvrCpu* cpu, uint16_t address, uint8_t value) {
    return as_handle(cpu)->cpu.write_data(address, value) ? 1 : 0;
}

int avr_write_program_block(AvrCpu* cpu, uint32_t address, const uint8_t* data,
                            uint32_t length) {
    // Odd lengths are refused rather than rounded. Program memory is words,
    // and half a word is a question about what the other half holds that the
    // caller has to answer.
    if ((length & 1u) != 0) {
        return 0;
    }
    avr::Cpu& core = as_handle(cpu)->cpu;
    const uint32_t words = length / 2;
    // Checked whole before anything is written, so an image that overruns the
    // space leaves flash untouched rather than half-loaded.
    if (address > core.program_words() || words > core.program_words() - address) {
        return 0;
    }
    for (uint32_t i = 0; i < words; ++i) {
        core.write_program(address + i,
                           static_cast<uint16_t>(data[i * 2] |
                                                 (data[i * 2 + 1] << 8)));
    }
    return 1;
}

// Checked here and not in `Cpu::reg`, which every instruction uses: past r31
// that reads the IO registers and SRAM, and on a small machine past them all.
uint8_t avr_reg(const AvrCpu* cpu, uint8_t index) {
    return index < 32 ? as_handle(cpu)->cpu.reg(index) : 0;
}
void avr_set_reg(AvrCpu* cpu, uint8_t index, uint8_t value) {
    if (index < 32) {
        as_handle(cpu)->cpu.set_reg(index, value);
    }
}
uint8_t avr_sreg(const AvrCpu* cpu) { return as_handle(cpu)->cpu.sreg(); }
uint16_t avr_sp(const AvrCpu* cpu) { return as_handle(cpu)->cpu.sp(); }
uint32_t avr_pc(const AvrCpu* cpu) { return as_handle(cpu)->cpu.pc(); }
void avr_set_pc(AvrCpu* cpu, uint32_t value) { as_handle(cpu)->cpu.set_pc(value); }
uint64_t avr_executed(const AvrCpu* cpu) { return as_handle(cpu)->cpu.executed(); }

int avr_map_compare_timer(AvrCpu* cpu, uint16_t counter, uint16_t control_a,
                          uint16_t control_b, uint16_t compare_a,
                          uint16_t compare_b, uint16_t flag, uint16_t enable,
                          uint32_t compare_a_vector, uint32_t compare_b_vector,
                          uint32_t overflow_vector, const uint16_t prescalers[8],
                          uint16_t pad_a_pin, uint8_t pad_a_mask,
                          uint16_t pad_b_pin, uint8_t pad_b_mask) {
    avr::CompareTimer timer;
    timer.counter = counter;
    timer.control_a = control_a;
    timer.control_b = control_b;
    timer.compare_a = compare_a;
    timer.compare_b = compare_b;
    timer.flag = flag;
    timer.enable = enable;
    timer.compare_a_vector = compare_a_vector;
    timer.compare_b_vector = compare_b_vector;
    timer.overflow_vector = overflow_vector;
    for (int i = 0; i < 8; ++i) {
        timer.prescalers[i] = prescalers[i];
    }
    timer.pad_a = {pad_a_pin, pad_a_mask};
    timer.pad_b = {pad_b_pin, pad_b_mask};
    return as_handle(cpu)->cpu.map_compare_timer(timer) ? 1 : 0;
}

int avr_map_timer16(AvrCpu* cpu, uint16_t registers, uint16_t flag,
                    uint16_t enable, uint32_t capture_vector,
                    uint32_t compare_a_vector, uint32_t compare_b_vector,
                    uint32_t overflow_vector, uint16_t pad_a_pin,
                    uint8_t pad_a_mask, uint16_t pad_b_pin, uint8_t pad_b_mask) {
    avr::Timer16 timer;
    timer.registers = registers;
    timer.flag = flag;
    timer.enable = enable;
    timer.capture_vector = capture_vector;
    timer.compare_a_vector = compare_a_vector;
    timer.compare_b_vector = compare_b_vector;
    timer.overflow_vector = overflow_vector;
    timer.pad_a = {pad_a_pin, pad_a_mask};
    timer.pad_b = {pad_b_pin, pad_b_mask};
    return as_handle(cpu)->cpu.map_timer16(timer) ? 1 : 0;
}

int avr_map_usart(AvrCpu* cpu, uint16_t data, uint16_t status, uint16_t control,
                  uint8_t enable_bit, uint8_t ready_mask) {
    avr::Usart usart;
    usart.data = data;
    usart.status = status;
    usart.control = control;
    usart.enable_bit = enable_bit;
    usart.ready_mask = ready_mask;
    return as_handle(cpu)->cpu.map_usart(usart) ? 1 : 0;
}

uint32_t avr_usart_output(const AvrCpu* cpu, uint8_t* out, uint32_t max) {
    return copy_out(as_handle(cpu)->cpu.usart_output(), out, max);
}

int avr_map_twi(AvrCpu* cpu, uint16_t status, uint16_t address, uint16_t data,
                uint16_t control, uint32_t vector) {
    avr::Twi twi;
    twi.status = status;
    twi.address = address;
    twi.data = data;
    twi.control = control;
    twi.vector = vector;
    return as_handle(cpu)->cpu.map_twi(twi) ? 1 : 0;
}

int avr_map_watchdog(AvrCpu* cpu, uint16_t control, uint16_t status,
                     uint32_t vector, uint32_t instructions,
                     int bootloader_clears) {
    avr::Watchdog watchdog;
    watchdog.control = control;
    watchdog.status = status;
    watchdog.vector = vector;
    watchdog.instructions = instructions;
    watchdog.bootloader_clears = bootloader_clears != 0;
    return as_handle(cpu)->cpu.map_watchdog(watchdog) ? 1 : 0;
}

int avr_map_port(AvrCpu* cpu, uint16_t pin, uint16_t direction, uint16_t output) {
    return as_handle(cpu)->cpu.map_port(pin, direction, output) ? 1 : 0;
}

int avr_drive_port(AvrCpu* cpu, uint16_t pin, uint8_t driven, uint8_t levels) {
    return as_handle(cpu)->cpu.drive_port(pin, driven, levels) ? 1 : 0;
}

int avr_map_eeprom(AvrCpu* cpu, uint16_t control, uint16_t data,
                   uint16_t address_low, uint16_t address_high, uint32_t vector,
                   uint32_t write_steps, uint32_t split_steps, uint32_t bytes) {
    avr::Eeprom eeprom;
    eeprom.control = control;
    eeprom.data = data;
    eeprom.address_low = address_low;
    eeprom.address_high = address_high;
    eeprom.vector = vector;
    eeprom.write_steps = write_steps;
    eeprom.split_steps = split_steps;
    return as_handle(cpu)->cpu.map_eeprom(eeprom, bytes) ? 1 : 0;
}

int avr_hold_port(AvrCpu* cpu, uint16_t pin, uint8_t held, uint8_t high,
                  uint8_t low) {
    return as_handle(cpu)->cpu.hold_port(pin, held, high, low) ? 1 : 0;
}

int avr_map_adc(AvrCpu* cpu, uint16_t data, uint16_t control, uint16_t mux,
                uint32_t vector) {
    avr::Adc adc;
    adc.data = data;
    adc.control = control;
    adc.mux = mux;
    adc.vector = vector;
    return as_handle(cpu)->cpu.map_adc(adc) ? 1 : 0;
}

int avr_hold_adc(AvrCpu* cpu, const uint16_t* codes) {
    return as_handle(cpu)->cpu.hold_adc(codes) ? 1 : 0;
}

int avr_map_adc_pad(AvrCpu* cpu, uint8_t channel, uint16_t pin, uint8_t bit) {
    return as_handle(cpu)->cpu.map_adc_pad(channel, pin, bit) ? 1 : 0;
}

int avr_map_spi(AvrCpu* cpu, uint16_t control, uint16_t status, uint16_t data,
                uint16_t miso_pin, uint8_t miso_bit, uint32_t vector) {
    avr::Spi spi;
    spi.control = control;
    spi.status = status;
    spi.data = data;
    spi.miso_pin = miso_pin;
    spi.miso_bit = miso_bit;
    spi.vector = vector;
    return as_handle(cpu)->cpu.map_spi(spi) ? 1 : 0;
}

uint32_t avr_spi_output(const AvrCpu* cpu, uint8_t* out, uint32_t max) {
    return copy_out(as_handle(cpu)->cpu.spi_output(), out, max);
}

int avr_map_external_interrupt(AvrCpu* cpu, uint16_t flag, uint16_t enable,
                               uint8_t bit, uint32_t vector, uint16_t pin,
                               uint8_t pin_bit, uint16_t sense) {
    avr::PinInterrupt interrupt;
    interrupt.flag = flag;
    interrupt.enable = enable;
    interrupt.bit = bit;
    interrupt.vector = vector;
    interrupt.pin = pin;
    interrupt.pin_bit = pin_bit;
    interrupt.select = sense;
    return as_handle(cpu)->cpu.map_pin_interrupt(interrupt) ? 1 : 0;
}

int avr_map_pin_change(AvrCpu* cpu, uint16_t flag, uint16_t enable, uint8_t bit,
                       uint32_t vector, uint16_t pin, uint16_t mask,
                       uint8_t last_bit) {
    avr::PinInterrupt interrupt;
    interrupt.kind = avr::PinInterrupt::Kind::Change;
    interrupt.flag = flag;
    interrupt.enable = enable;
    interrupt.bit = bit;
    interrupt.vector = vector;
    interrupt.pin = pin;
    interrupt.pin_bit = last_bit;
    interrupt.select = mask;
    return as_handle(cpu)->cpu.map_pin_interrupt(interrupt) ? 1 : 0;
}

int avr_interrupt_inhibited(const AvrCpu* cpu) {
    return as_handle(cpu)->cpu.interrupt_inhibited() ? 1 : 0;
}

int avr_step(AvrCpu* cpu) {
    Handle* handle = as_handle(cpu);
    avr::Cpu& core = handle->cpu;
    // Recorded before stepping, which advances the PC before it executes: if
    // the core then faults on the host, the PC no longer says which
    // instruction it was, and this does.
    handle->step_pc = core.pc();
    const avr::StepResult result = avr::step(core);
    if (result == avr::StepResult::Ok) {
        core.note_executed();
    }
    return static_cast<int>(result);
}

int avr_run(AvrCpu* cpu, uint32_t limit, volatile uint32_t* retired) {
    // The count is kept here and only stored through `retired`, which is
    // volatile so that the store of every step is really made.
    uint32_t taken = 0;
    *retired = taken;
    while (taken < limit) {
        const int result = avr_step(cpu);
        if (result != 0) {
            return result;
        }
        *retired = ++taken;
    }
    return 0;
}

uint32_t avr_step_entry(const AvrCpu* cpu) { return as_handle(cpu)->step_pc; }

uint32_t avr_fault_address(const AvrCpu* cpu) {
    return as_handle(cpu)->cpu.fault_address();
}
int avr_fault_was_program(const AvrCpu* cpu) {
    return as_handle(cpu)->cpu.fault_was_program() ? 1 : 0;
}
const char* avr_fault_reason(const AvrCpu* cpu) {
    return as_handle(cpu)->cpu.refusal().c_str();
}

}  // extern "C"
