// OpenHardware — ATmega328P-class AVR state.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.

#include "cpu.h"

#include <algorithm>
#include <iterator>
#include <utility>

namespace avr {

namespace {

/// Timer 1's registers, as offsets from TCCR1A.
constexpr uint16_t kControlB = 1;
constexpr uint16_t kControlC = 2;
constexpr uint16_t kCount = 4;
constexpr uint16_t kInputCapture = 6;
constexpr uint16_t kCompareA = 8;
constexpr uint16_t kCompareB = 10;
constexpr uint16_t kTimer16Bytes = 12;

enum class Slope { Clear, Fast, PhaseCorrect, PhaseFrequencyCorrect };

}  // namespace

/// Where the count turns round, and what OCR1x does about it.
struct Waveform {
    enum Top { Fixed, CompareA, Capture } top;
    uint16_t fixed;
    Slope slope;
};

namespace {

/// The datasheet's table of waveform generation modes, by WGM13:0.
constexpr Waveform kWaveforms[16] = {
    {Waveform::Fixed, 0xFFFF, Slope::Clear},
    {Waveform::Fixed, 0x00FF, Slope::PhaseCorrect},
    {Waveform::Fixed, 0x01FF, Slope::PhaseCorrect},
    {Waveform::Fixed, 0x03FF, Slope::PhaseCorrect},
    {Waveform::CompareA, 0xFFFF, Slope::Clear},
    {Waveform::Fixed, 0x00FF, Slope::Fast},
    {Waveform::Fixed, 0x01FF, Slope::Fast},
    {Waveform::Fixed, 0x03FF, Slope::Fast},
    {Waveform::Capture, 0xFFFF, Slope::PhaseFrequencyCorrect},
    {Waveform::CompareA, 0xFFFF, Slope::PhaseFrequencyCorrect},
    {Waveform::Capture, 0xFFFF, Slope::PhaseCorrect},
    {Waveform::CompareA, 0xFFFF, Slope::PhaseCorrect},
    {Waveform::Capture, 0xFFFF, Slope::Clear},
    {Waveform::Fixed, 0xFFFF, Slope::Clear},  // reserved: counts as mode 0
    {Waveform::Capture, 0xFFFF, Slope::Fast},
    {Waveform::CompareA, 0xFFFF, Slope::Fast},
};

/// EECR's bits, from `iom328p.h:181-186`. Bits 6 and 7 are reserved.
constexpr uint8_t kEere = 1u << 0;
constexpr uint8_t kEepe = 1u << 1;
constexpr uint8_t kEempe = 1u << 2;
constexpr uint8_t kEerie = 1u << 3;
constexpr uint8_t kEepmShift = 4;
constexpr uint8_t kEepm = 3u << kEepmShift;

/// EEPE works in the four instructions after the one that set EEMPE.
constexpr uint64_t kEempeSteps = 4;

/// UCSRnC, counted from UCSRnA, and its initial value: UCSZn1 and UCSZn0 set,
/// which is eight data bits (datasheet 7810D, 19.10.4).
constexpr uint32_t kUsartFormat = 2;
constexpr uint8_t kEightDataBits = 0x06;

/// What each pin of `port` reads as an input, by the rules `Port` lists after
/// its first.
uint8_t input_levels(const Port& port, uint8_t output) {
    const uint8_t driven = port.driven & ~port.held;
    const uint8_t known = port.high | port.low | driven;
    return static_cast<uint8_t>(port.high | (port.levels & driven) |
                                (output & ~known));
}

}  // namespace

Cpu::Cpu() { reset(); }

void Cpu::reset() {
    executed_ = 0;
    // A reset is a new run of the program, so what the last one printed is not
    // this one's output. The MAPPING survives -- a board wires the peripheral
    // once -- but the bytes do not.
    usart_output_.clear();
    spi_output_.clear();
    // The cells are not touched: they are what a reset does not erase. A write
    // under way put its byte in when it started, so it is complete at once.
    eeprom_busy_until_ = 0;
    note_fault(0, false);
    std::fill(data_.begin(), data_.end(), static_cast<uint8_t>(0));
    std::fill(program_.begin(), program_.end(), static_cast<uint16_t>(0xFFFF));
    restart();
}

void Cpu::restart() {
    pc_ = 0;
    inhibit_ = false;
    wake();
    io_clock_ = 0;
    for (MappedCompareTimer& mapped : compare_timers_) {
        mapped = {mapped.map};
    }
    timer16_state_ = {};
    spi_complete_seen_ = false;
    watchdog_start_ = executed_;
    eeprom_armed_until_ = 0;
    // What is on the ADC's pads survives, as `drive_port`'s levels do.
    adc_warm_ = false;
    adc_sample_ = 0;
    adc_result_ = 0;
    adc_done_at_ = 0;
    adc_due_ = 0;
    // An EEPROM write under way goes on to its end, and EEPM is then not reset.
    const uint8_t mode = eeprom_busy() ? data_[eeprom_.control] & kEepm : 0;
    for (uint32_t at = kIoBase; at < kSramBase && at < data_.size(); ++at) {
        data_[at] = 0;
    }
    if (eeprom_busy()) {
        data_[eeprom_.control] = mode;
    }
    // The stack pointer comes up at the top of data memory, which on this part
    // is RAMEND. avr-libc's startup code writes it again, and a bare-metal
    // image built with -nostartfiles does not -- so a model that left SP at
    // zero would push the first `push` off the bottom of the space and fault
    // on an image the silicon runs.
    set_sp(static_cast<uint16_t>(data_.size() - 1));
    if (has_twi_) {
        reset_twi();
    }
    if (has_usart_) {
        reset_usart();
    }
    // What is wired to a pin outlives a reset, so the pins are at some level
    // already and coming up there is not an edge.
    for (Port& port : ports_) {
        port.seen = pin_levels(port);
    }
}

void Cpu::configure(uint32_t program_words, uint32_t data_bytes) {
    if (data_bytes < kSmallestData || data_bytes > kLargestData ||
        program_words > kLargestProgram) {
        return;
    }
    // 0xFFFF is an erased flash word AND is not a defined AVR opcode, so a
    // program that runs off the end of its image stops rather than executing
    // something plausible. The same argument core/cortexm0 makes for filling
    // flash with 0xFF, arriving here as a word rather than a byte.
    program_.assign(program_words, 0xFFFF);
    data_.assign(data_bytes, 0);
    // Everything mapped was checked against the old size, and `data_` is
    // indexed through it without checking again -- by `reset`, below, too.
    ports_.clear();
    pin_interrupts_.clear();
    has_timer16_ = false;
    compare_timers_.clear();
    has_usart_ = false;
    has_twi_ = false;
    cells_.clear();
    has_adc_ = false;
    has_watchdog_ = false;
    has_spi_ = false;
    list_interrupts();
    reset();
}

bool Cpu::read_program(uint32_t address, uint16_t& out) const {
    if (address >= program_.size()) {
        note_fault(address, true);
        return false;
    }
    out = program_[address];
    return true;
}

bool Cpu::write_program(uint32_t address, uint16_t value) {
    if (address >= program_.size()) {
        note_fault(address, true);
        return false;
    }
    program_[address] = value;
    return true;
}

bool Cpu::read_data(uint16_t address, uint8_t& out) const {
    if (has_usart_) {
        // The status register reads back what was written, plus the bits that
        // are always true of a transmitter that has already finished. Storing
        // them instead would not survive `HardwareSerial::write`, which writes
        // the register back with only U2X0 and TXC0 preserved -- and would
        // therefore clear UDRE0 and drop the program into the interrupt path.
        if (address == usart_.status) {
            out = static_cast<uint8_t>(data_[address] | usart_.ready_mask);
            return true;
        }
        // Nothing is wired to the receiver, so there is nothing to read.
        if (address == usart_.data) {
            out = 0;
            return true;
        }
    }
    // ADLAR moves the ten bits when they are read, not when they are stored:
    // changing it "will affect the ADC data register immediately".
    if (has_adc_ && (address == adc_.data || address == adc_.data + 1)) {
        const bool left = (data_[adc_.mux] & kAdcLeftAdjust) != 0;
        const uint16_t shown = static_cast<uint16_t>(adc_result_ << (left ? 6 : 0));
        out = static_cast<uint8_t>(address == adc_.data ? shown : shown >> 8);
        return true;
    }
    if (const Port* port = find_port(address)) {
        out = pin_levels(*port);
        return true;
    }
    if (in_timer16(address)) {
        const uint16_t offset = static_cast<uint16_t>(address - timer16_.registers);
        if (offset == kCount) {
            out = static_cast<uint8_t>(timer16_state_.count);
            return true;
        }
        if (offset == kCount + 1) {
            out = static_cast<uint8_t>(timer16_state_.count >> 8);
            return true;
        }
    }
    if (!cells_.empty() && address == eeprom_.control) {
        out = static_cast<uint8_t>(
            data_[address] | (eeprom_busy() ? kEepe : 0) |
            (eeprom_armed() ? kEempe : 0));
        return true;
    }
    if (address >= data_.size()) {
        note_fault(address, false);
        return false;
    }
    out = data_[address];
    return true;
}

bool Cpu::load_data(uint16_t address, uint8_t& out) {
    if (in_timer16(address)) {
        const uint16_t offset = static_cast<uint16_t>(address - timer16_.registers);
        if (offset == kCount + 1 || offset == kInputCapture + 1) {
            out = timer16_state_.temp;
            return true;
        }
        if (offset == kCount) {
            timer16_state_.temp = static_cast<uint8_t>(timer16_state_.count >> 8);
        } else if (offset == kInputCapture) {
            timer16_state_.temp = data_[address + 1];
        }
    }
    if (!read_data(address, out)) {
        return false;
    }
    if (has_spi_ && address == spi_.status) {
        spi_complete_seen_ = (out & kSpiComplete) != 0;
    } else if (has_spi_ && address == spi_.data) {
        spi_data_accessed();
    }
    return true;
}

bool Cpu::write_data(uint16_t address, uint8_t value) {
    for (MappedCompareTimer& mapped : compare_timers_) {
        // The datasheet hides a compare match on the timer clock that follows
        // a write to the count.
        if (address == mapped.map.counter) {
            mapped.count_written = true;
        }
        if (address == mapped.map.control_a || address == mapped.map.control_b ||
            address == mapped.map.compare_a || address == mapped.map.compare_b) {
            timers_moved_ = true;
            write_compare_timer(mapped, address, value);
            return true;
        }
    }
    if (in_timer16(address)) {
        write_timer16(static_cast<uint16_t>(address - timer16_.registers), value);
        timers_moved_ = true;
        return true;
    }
    if (has_adc_) {
        // Ahead of the flag registers below: ADIF shares ADCSRA with plain bits.
        if (address == adc_.control) {
            return write_adc_control(value);
        }
        if (address == adc_.control + 1) {
            return write_adc_trigger(value);
        }
        if (address == adc_.mux) {
            data_[address] = static_cast<uint8_t>(value & ~kAdcReservedMux);
            return true;
        }
        // The data register is read only.
        if (address == adc_.data || address == adc_.data + 1) {
            return true;
        }
    }
    // WDTCSR holds WDIF beside the watchdog's controls, so it is not one of the
    // flag registers below.
    if (has_watchdog_ && address == watchdog_.control) {
        return write_watchdog(value);
    }
    // **The flag registers are write-one-to-clear.** Not a quirk of this model:
    // the datasheet says TOV0 "is cleared by writing a logic one to the flag",
    // and so is every flag register here whose row has `one_clears`. A model
    // that stored the byte would let a program *set* a pending interrupt by
    // writing the bit it meant to acknowledge -- the exact inversion, and one
    // that would show up as a handler that fires forever.
    for (const Interrupt& source : interrupts_) {
        if (source.one_clears && address == source.flag) {
            data_[address] &= static_cast<uint8_t>(~value);
            return true;
        }
    }
    // A write to the data register is a byte transmitted -- **but only while
    // the transmitter is enabled.** A write made before `Serial.begin()` is
    // discarded, which is what the silicon does and what
    // `webui/boards/rp2040.py` already models for its own UART: "the emulated
    // data register discards writes made while UARTEN is clear". Buffering
    // them instead would make a missing `begin()` invisible, and a missing
    // `begin()` is the commonest mistake there is in an Arduino sketch.
    if (has_usart_ && address == usart_.data) {
        if (data_[usart_.control] & (1u << usart_.enable_bit)) {
            usart_output_.push_back(value);
        }
        return true;
    }
    // MCUSR's flags say what reset the part. A program clears one by writing
    // a zero to it and cannot set one.
    if (has_watchdog_ && address == watchdog_.status) {
        data_[address] &= value;
        return true;
    }
    if (has_spi_ && address == spi_.status) {
        // SPIF and WCOL are read-only, and `SPI.beginTransaction` stores to
        // this register on every transaction.
        data_[address] = static_cast<uint8_t>((data_[address] & ~kSpiDouble) |
                                              (value & kSpiDouble));
        return true;
    }
    if (has_spi_ && address == spi_.data) {
        spi_data_accessed();
        // Both bits, or nothing is clocked out and SPDR keeps the last byte
        // that arrived.
        constexpr uint8_t kSending = kSpiEnable | kSpiMaster;
        if ((data_[spi_.control] & kSending) == kSending) {
            spi_output_.push_back(value);
            const Port& port = *find_port(spi_.miso_pin);
            const uint8_t levels = input_levels(port, data_[port.output]);
            data_[address] = (levels & (1u << spi_.miso_bit)) ? 0xFF : 0x00;
            data_[spi_.status] |= kSpiComplete;
        }
        return true;
    }
    for (Port& port : ports_) {
        if (address == port.pin) {
            data_[port.output] ^= value;
        } else if (address == port.direction || address == port.output) {
            data_[address] = value;
        } else {
            continue;
        }
        note_pins(port);
        return true;
    }
    if (has_twi_) {
        if (address == twi_.control) {
            return write_twi_control(value);
        }
        if (address == twi_.status) {
            // The status is the hardware's to write and the prescaler is not.
            data_[address] = static_cast<uint8_t>(
                (data_[address] & kTwiStatusMask) | (value & kTwiPrescalerMask));
            return true;
        }
        if (address == twi_.data) {
            // Only while TWINT is set is the register the program's to write.
            // A write at any other time is lost, and TWWC says so.
            if (data_[twi_.control] & kTwint) {
                data_[address] = value;
                data_[twi_.control] &= static_cast<uint8_t>(~kTwwc);
            } else {
                data_[twi_.control] |= kTwwc;
            }
            return true;
        }
    }
    if (!cells_.empty()) {
        if (address == eeprom_.control) {
            write_eeprom_control(value);
            return true;
        }
        if (address == eeprom_.address_low || address == eeprom_.address_high) {
            // Held while a write is using it. Bits past the last cell do not
            // exist, and read zero.
            if (!eeprom_busy()) {
                const uint32_t last = static_cast<uint32_t>(cells_.size()) - 1;
                data_[address] = static_cast<uint8_t>(
                    value & (address == eeprom_.address_low ? last : last >> 8));
            }
            return true;
        }
    }
    if (address >= data_.size()) {
        note_fault(address, false);
        return false;
    }
    data_[address] = value;
    for (const PinInterrupt& interrupt : pin_interrupts_) {
        if (address != interrupt.select) {
            continue;
        }
        if (interrupt.kind == PinInterrupt::Kind::Change) {
            data_[address] &= static_cast<uint8_t>(0xFF >> (7 - interrupt.pin_bit));
        } else if (level_mode(interrupt)) {
            // INTFn is always clear in low level mode, so going into it drops
            // an edge that was waiting.
            data_[interrupt.flag] &= static_cast<uint8_t>(~(1u << interrupt.bit));
        }
    }
    return true;
}

// --- the clock ---------------------------------------------------------------

void Cpu::note_executed() {
    ++executed_;
    if (!io_stopped_) {
        ++io_clock_;
        clock_io();
    }
    // Last, because a bite puts the IO clock back to zero.
    if (has_watchdog_) {
        clock_watchdog();
    }
}

void Cpu::clock_io() {
    // First, so that a flag going up on the clock a conversion ends starts the
    // next one.
    if (has_adc_) {
        tick_adc();
    }
    for (MappedCompareTimer& mapped : compare_timers_) {
        // The prescaler runs freely, so a tick falls where the clock since the
        // last reset is a multiple of it and not that long after the clock was
        // selected.
        const uint16_t prescaler = compare_timer_prescaler(mapped.map);
        if (prescaler != 0 && (io_clock_ & (prescaler - 1u)) == 0) {
            tick_compare_timer(mapped);
        }
    }
    if (has_timer16_) {
        tick_timer16();
    }
    if (timers_moved_) {
        timers_moved_ = false;
        for (Port& port : ports_) {
            note_pins(port);
        }
    }
}

// --- timer 1 -----------------------------------------------------------------

bool Cpu::map_timer16(const Timer16& timer) {
    // Checked once here, for the reason `map_compare_timer` gives.
    const uint32_t size = static_cast<uint32_t>(data_.size());
    if (timer.registers + kTimer16Bytes > size || timer.flag >= size ||
        timer.enable >= size || timer.pad_a.pin >= size ||
        timer.pad_b.pin >= size) {
        return false;
    }
    for (uint32_t vector : {timer.capture_vector, timer.compare_a_vector,
                            timer.compare_b_vector, timer.overflow_vector}) {
        if (vector >= program_.size()) {
            return false;
        }
    }
    timer16_ = timer;
    has_timer16_ = true;
    timer16_state_ = {};
    list_interrupts();
    return true;
}

bool Cpu::in_timer16(uint16_t address) const {
    return has_timer16_ && address >= timer16_.registers &&
           address < timer16_.registers + kTimer16Bytes;
}

uint16_t Cpu::timer16_word(uint16_t offset) const {
    const uint32_t at = static_cast<uint32_t>(timer16_.registers) + offset;
    return static_cast<uint16_t>(data_[at] | data_[at + 1] << 8);
}

uint16_t Cpu::timer16_prescaler() const {
    // CS12:0. Zero is no clock, and so are 6 and 7: both count edges on the
    // T1 pin, and nothing is wired to it.
    constexpr uint16_t kPrescalers[8] = {0, 1, 8, 64, 256, 1024, 0, 0};
    return kPrescalers[data_[timer16_.registers + kControlB] & 0x07];
}

const Waveform& Cpu::waveform() const {
    const uint8_t a = data_[timer16_.registers];
    const uint8_t b = data_[timer16_.registers + kControlB];
    return kWaveforms[(a & 0x03) | ((b >> 1) & 0x0C)];
}

uint8_t Cpu::timer16_connection_a() const {
    const uint8_t connection = data_[timer16_.registers] >> 6;
    // Of the PWM modes, a toggle works where OCR1A is the top, and in fast PWM
    // to ICR1.
    const Waveform& wave = waveform();
    const bool toggles =
        wave.slope == Slope::Clear || wave.top == Waveform::CompareA ||
        (wave.slope == Slope::Fast && wave.top == Waveform::Capture);
    return connection == 1 && !toggles ? 0 : connection;
}

uint8_t Cpu::timer16_connection_b() const {
    const uint8_t connection = (data_[timer16_.registers] >> 4) & 0x03;
    return connection == 1 && waveform().slope != Slope::Clear ? 0 : connection;
}

void Cpu::load_timer16_compares() {
    timer16_state_.a.compare = timer16_word(kCompareA);
    timer16_state_.b.compare = timer16_word(kCompareB);
}

void Cpu::write_timer16(uint16_t offset, uint8_t value) {
    const uint16_t base = timer16_.registers;
    Timer16State& state = timer16_state_;
    switch (offset) {
    case kCount + 1:
    case kInputCapture + 1:
    case kCompareA + 1:
    case kCompareB + 1:
        state.temp = value;
        return;
    case kCount:
        state.count = static_cast<uint16_t>(state.temp << 8 | value);
        state.written = true;
        state.match_blocked = true;
        return;
    case kInputCapture:
        // The capture unit's register, except in the modes it is the top of.
        if (waveform().top != Waveform::Capture) {
            return;
        }
        data_[base + offset + 1] = state.temp;
        break;
    case kCompareA:
    case kCompareB: {
        // Where the top is a constant, the bits above it are written as zero.
        const uint16_t mask = waveform().fixed;
        data_[base + offset + 1] = static_cast<uint8_t>(state.temp & mask >> 8);
        value &= static_cast<uint8_t>(mask);
        break;
    }
    case kControlC:
        // FOC1A and FOC1B, which read zero. Outside the PWM modes a strobe is a
        // match on the pad: it raises no flag and does not clear the count.
        if (waveform().slope == Slope::Clear) {
            if (value & 1u << 7) {
                state.a.match(timer16_connection_a(), true);
            }
            if (value & 1u << 6) {
                state.b.match(timer16_connection_b(), true);
            }
        }
        return;
    case kControlB:
        value &= 0xDF;  // bit 5 here, and 3 and 2 of TCCR1A, are reserved
        break;
    case 0:
        value &= 0xF3;
        break;
    default:
        break;
    }
    data_[base + offset] = value;
    // Outside the PWM modes OCR1x is not buffered: the count is compared with
    // what was written, from now. And only two slopes have a way down.
    const Slope slope = waveform().slope;
    if (slope == Slope::Clear || slope == Slope::Fast) {
        state.counting_down = false;
    }
    if (slope == Slope::Clear) {
        load_timer16_compares();
    }
}

void Cpu::tick_timer16() {
    Timer16State& state = timer16_state_;
    // The prescaler runs whether or not the timer uses it, so selecting a
    // clock does not start a count from zero. Every divisor is a power of two.
    const uint16_t prescaler = timer16_prescaler();
    // A write to the count has priority over the clock it lands on.
    const bool written = state.written;
    state.written = false;
    if (written || prescaler == 0 ||
        (io_clock_ & (prescaler - 1u)) != 0) {
        return;
    }
    timers_moved_ = true;
    const Waveform& wave = waveform();
    const bool matching = !state.match_blocked;
    state.match_blocked = false;

    uint8_t raised = 0;
    const uint16_t left = state.count;
    const bool matched_a = matching && left == state.a.compare;
    if (matched_a) {
        raised |= 1u << kCompareABit;
    }
    const bool matched_b = matching && left == state.b.compare;
    if (matched_b) {
        raised |= 1u << kCompareBBit;
    }

    const uint16_t top = wave.top == Waveform::Fixed      ? wave.fixed
                         : wave.top == Waveform::CompareA ? state.a.compare
                         : timer16_word(kInputCapture);
    // A top held in a register is a match like any other, and a write to the
    // count takes it away too: the datasheet has the count go on to 0xFFFF.
    const bool at_top =
        state.count == top && (matching || wave.top == Waveform::Fixed);
    const bool one_slope = wave.slope == Slope::Clear || wave.slope == Slope::Fast;
    bool reload = false;
    if (one_slope) {
        if (wave.slope == Slope::Fast ? at_top : state.count == 0xFFFF) {
            raised |= 1u << kOverflowBit;
        }
        reload = at_top && wave.slope == Slope::Fast;
        state.count = at_top ? 0 : static_cast<uint16_t>(state.count + 1);
    } else {
        const bool at_bottom = state.counting_down && state.count == 0;
        if (at_bottom) {
            state.counting_down = false;
            raised |= 1u << kOverflowBit;
        } else if (at_top) {
            state.counting_down = true;
        }
        reload = wave.slope == Slope::PhaseCorrect ? at_top : at_bottom;
        // A top of 0 holds the count at 0. Anywhere else it is a missed top,
        // and the count goes on, because only at a turn is OCR1A loaded.
        if (state.count != 0 || top != 0) {
            state.count = static_cast<uint16_t>(
                state.counting_down ? state.count - 1 : state.count + 1);
        }
    }
    if (at_top && wave.top == Waveform::Capture) {
        raised |= 1u << kCaptureBit;
    }
    // A match at the bottom is on the way up, a top of zero included.
    const bool rising = !state.counting_down || left == 0;
    const uint8_t connected_a = timer16_connection_a();
    const uint8_t connected_b = timer16_connection_b();
    if (matched_a) {
        state.a.match(connected_a, rising);
    }
    if (matched_b) {
        state.b.match(connected_b, rising);
    }
    if (reload) {
        load_timer16_compares();
        state.a.turn(connected_a, one_slope, left);
        state.b.turn(connected_b, one_slope, left);
    }
    raise_flags(timer16_.flag, raised);
}

// --- timers 0 and 2 ----------------------------------------------------------

bool Cpu::map_compare_timer(const CompareTimer& timer) {
    // `note_executed` and `pending_interrupt` index `data_` without bounds
    // checks -- they run on every step and a check there would be paid a
    // hundred million times to catch a mistake that can only be made once.
    // So it is caught once, here, and refused rather than trusted.
    for (uint16_t address :
         {timer.counter, timer.control_a, timer.control_b, timer.compare_a,
          timer.compare_b, timer.flag, timer.enable, timer.pad_a.pin,
          timer.pad_b.pin}) {
        if (address >= data_.size()) {
            return false;
        }
    }
    for (uint32_t vector : {timer.compare_a_vector, timer.compare_b_vector,
                            timer.overflow_vector}) {
        if (vector >= program_.size()) {
            return false;
        }
    }
    for (uint16_t prescaler : timer.prescalers) {
        // Zero passes, which is a clock select that stops the counter.
        if ((prescaler & (prescaler - 1)) != 0) {
            return false;
        }
    }
    compare_timers_.erase(
        std::remove_if(compare_timers_.begin(), compare_timers_.end(),
                       [&timer](const MappedCompareTimer& mapped) {
                           return mapped.map.counter == timer.counter;
                       }),
        compare_timers_.end());
    compare_timers_.push_back({timer});
    load_compares(compare_timers_.back());
    list_interrupts();
    return true;
}

uint16_t Cpu::compare_timer_prescaler(const CompareTimer& timer) const {
    return timer.prescalers[data_[timer.control_b] & 0x07];
}

uint8_t Cpu::compare_timer_mode(const CompareTimer& timer) const {
    return static_cast<uint8_t>((data_[timer.control_a] & 0x03) |
                                ((data_[timer.control_b] >> 1) & 0x04));
}

uint8_t Cpu::connection_a(const CompareTimer& timer) const {
    const uint8_t connection = data_[timer.control_a] >> 6;
    // The PWM modes are the odd ones. A toggle there is OCnA's alone, and only
    // in the two whose TOP is OCRnA.
    const uint8_t mode = compare_timer_mode(timer);
    return connection == 1 && (mode == 1 || mode == 3) ? 0 : connection;
}

uint8_t Cpu::connection_b(const CompareTimer& timer) const {
    const uint8_t connection = (data_[timer.control_a] >> 4) & 0x03;
    return connection == 1 && (compare_timer_mode(timer) & 1) ? 0 : connection;
}

uint8_t Cpu::with_compare_outputs(uint16_t pin, uint8_t output) const {
    const auto drive = [&](const ComparePad& pad, uint8_t connection, bool level) {
        if (pad.pin == pin && connection != 0) {
            output = static_cast<uint8_t>(level ? output | pad.mask : output & ~pad.mask);
        }
    };
    for (const MappedCompareTimer& mapped : compare_timers_) {
        drive(mapped.map.pad_a, connection_a(mapped.map), mapped.a.level);
        drive(mapped.map.pad_b, connection_b(mapped.map), mapped.b.level);
    }
    if (has_timer16_) {
        drive(timer16_.pad_a, timer16_connection_a(), timer16_state_.a.level);
        drive(timer16_.pad_b, timer16_connection_b(), timer16_state_.b.level);
    }
    return output;
}

void Cpu::CompareUnit::match(uint8_t connection, bool rising) {
    if (connection == 1) {
        level = !level;
    } else if (connection != 0) {
        // Two clears the pad on the way up and sets it on the way down. Three
        // is the same inverted.
        level = (connection == 3) == rising;
    }
}

void Cpu::CompareUnit::turn(uint8_t connection, bool one_slope, uint16_t count) {
    // One slope starts its period high. Two put the pad on the side of the
    // match that the new compare is on, which is how it comes right when the
    // compare moved past the count. A compare of zero is low throughout, a top
    // of zero included.
    const bool high = one_slope || (compare != 0 && count <= compare);
    if (connection >= 2) {
        level = high == (connection == 2);
    }
}

void Cpu::load_compares(MappedCompareTimer& mapped) const {
    mapped.a.compare = data_[mapped.map.compare_a];
    mapped.b.compare = data_[mapped.map.compare_b];
}

void Cpu::write_compare_timer(MappedCompareTimer& mapped, uint16_t address,
                              uint8_t value) {
    const CompareTimer& timer = mapped.map;
    const bool control_b = address == timer.control_b;
    // FOCnA and FOCnB are strobes that read as zero, and the two bits below
    // them are reserved. Only the mode and the clock select are kept.
    data_[address] = control_b ? value & 0x0F : value;
    if (compare_timer_mode(timer) & 1) {
        return;
    }
    // Outside the PWM modes OCRnx is not buffered, and a strobe is a match on
    // the pad: it raises no flag and does not clear the count.
    load_compares(mapped);
    if (control_b && (value & 1u << 7)) {
        mapped.a.match(connection_a(timer), true);
    }
    if (control_b && (value & 1u << 6)) {
        mapped.b.match(connection_b(timer), true);
    }
}

void Cpu::tick_compare_timer(MappedCompareTimer& mapped) {
    const CompareTimer& timer = mapped.map;
    const uint16_t max = 0xFF;
    const uint16_t compare_a = mapped.a.compare;
    const uint16_t left = data_[timer.counter];
    uint16_t count = left;
    uint8_t raised = 0;

    // Before the count moves: see `CompareTimer` for why a flag belongs to the
    // tick that leaves the value. All three go up **whether or not the
    // interrupt is enabled**, because that is what makes `micros()` correct: it
    // reads the flag directly to notice an overflow that has happened but not
    // yet been serviced, and adds one to the count itself.
    const bool matched_a = !mapped.count_written && count == compare_a;
    if (matched_a) {
        raised |= 1u << kCompareABit;
    }
    const bool matched_b = !mapped.count_written && count == mapped.b.compare;
    if (matched_b) {
        raised |= 1u << kCompareBBit;
    }
    mapped.count_written = false;

    // WGMn2:0 as the datasheet's table numbers the modes. OCRnA is TOP in
    // clear-on-compare (2) and in the second of each PWM pair (5 and 7). Modes
    // 4 and 6 are reserved, and count as normal mode does.
    const uint8_t mode = compare_timer_mode(timer);
    const bool compare_a_is_top = mode == 2 || mode == 5 || mode == 7;
    const bool phase_correct = mode == 1 || mode == 5;
    // The tick that loads the compares: the wrap in fast PWM, and the top.
    bool loads = false;

    if (phase_correct) {
        // Phase correct: up to TOP and back down, overflowing at BOTTOM. The
        // ends are tested before the move, so a counter that enters this mode
        // at 0 goes up and one left above TOP comes down.
        const uint16_t top = compare_a_is_top ? compare_a : max;
        if (count >= top) {
            mapped.counting_down = true;
        }
        // Not while the count is above TOP, where a TOP that shrank leaves it.
        loads = count == top;
        if (count == 0) {
            mapped.counting_down = false;
            raised |= 1u << kOverflowBit;
        }
        if (mapped.counting_down) {
            --count;
        } else if (count < top) {
            ++count;
        }
    } else {
        mapped.counting_down = false;
        // It is the match that clears the count at OCRnA, so a count past it,
        // or one written there, runs on to 0xFF and wraps. Clearing at OCRnA is
        // an overflow in fast PWM and not in clear-on-compare.
        const bool wraps = count == max || (compare_a_is_top && matched_a);
        const bool fast_pwm = mode == 3 || mode == 7;
        if (count == max || (fast_pwm && wraps)) {
            raised |= 1u << kOverflowBit;
        }
        loads = fast_pwm && wraps;
        count = wraps ? 0 : count + 1;
    }

    const uint8_t connected_a = connection_a(timer);
    const uint8_t connected_b = connection_b(timer);
    if (matched_a) {
        mapped.a.match(connected_a, !mapped.counting_down);
    }
    if (matched_b) {
        mapped.b.match(connected_b, !mapped.counting_down);
    }
    if (loads) {
        load_compares(mapped);
        mapped.a.turn(connected_a, !phase_correct, left);
        mapped.b.turn(connected_b, !phase_correct, left);
    }

    data_[timer.counter] = static_cast<uint8_t>(count);
    raise_flags(timer.flag, raised);
    // Keep this last. Where the function ended in the call above, MSVC's x64
    // optimiser (19.30 to 19.38 and 19.44, /O2 /Ob2) jumped to it and spilled
    // `phase_correct` over the saved copy of a register `clock_io`'s loop needs.
    timers_moved_ = true;
}

// --- interrupts --------------------------------------------------------------

void Cpu::list_interrupts() {
    interrupts_.clear();
    const auto add_timer_event = [this](uint16_t flag, uint16_t enable, uint8_t bit,
                                        uint32_t vector) {
        const uint8_t mask = static_cast<uint8_t>(1u << bit);
        interrupts_.push_back({flag, mask, enable, mask, vector, true, true});
    };
    for (size_t i = 0; i < pin_interrupts_.size(); ++i) {
        const PinInterrupt& pin = pin_interrupts_[i];
        const uint8_t mask = static_cast<uint8_t>(1u << pin.bit);
        interrupts_.push_back({pin.flag, mask, pin.enable, mask, pin.vector, true,
                               true, static_cast<int>(i)});
    }
    if (has_timer16_) {
        const Timer16& timer = timer16_;
        add_timer_event(timer.flag, timer.enable, kCaptureBit, timer.capture_vector);
        add_timer_event(timer.flag, timer.enable, kCompareABit, timer.compare_a_vector);
        add_timer_event(timer.flag, timer.enable, kCompareBBit, timer.compare_b_vector);
        add_timer_event(timer.flag, timer.enable, kOverflowBit, timer.overflow_vector);
    }
    for (const MappedCompareTimer& mapped : compare_timers_) {
        const CompareTimer& timer = mapped.map;
        add_timer_event(timer.flag, timer.enable, kCompareABit, timer.compare_a_vector);
        add_timer_event(timer.flag, timer.enable, kCompareBBit, timer.compare_b_vector);
        add_timer_event(timer.flag, timer.enable, kOverflowBit, timer.overflow_vector);
    }
    if (has_twi_) {
        interrupts_.push_back(
            {twi_.control, kTwint, twi_.control, kTwie, twi_.vector, false, false});
    }
    if (has_spi_) {
        interrupts_.push_back({spi_.status, kSpiComplete, spi_.control,
                               kSpiInterrupt, spi_.vector, true, false});
    }
    if (!cells_.empty()) {
        // EEPROM ready has no flag, so its enable stands in for one, and
        // `pending_interrupt` asks whether a write is under way.
        interrupts_.push_back({eeprom_.control, kEerie, eeprom_.control, kEerie,
                               eeprom_.vector, false, false});
    }
    if (has_adc_) {
        interrupts_.push_back(
            {adc_.control, kAdcFlag, adc_.control, kAdcInterrupt, adc_.vector, true,
             true});
    }
    if (has_watchdog_) {
        interrupts_.push_back({watchdog_.control, kWdif, watchdog_.control, kWdie,
                               watchdog_.vector, true, true});
    }
    std::sort(interrupts_.begin(), interrupts_.end(),
              [](const Interrupt& a, const Interrupt& b) { return a.vector < b.vector; });
}

const Interrupt* Cpu::pending_interrupt() const {
    if (!flag(kFlagI)) {
        return nullptr;
    }
    for (const Interrupt& source : interrupts_) {
        if (source.flag == eeprom_.control && (eeprom_busy() || io_stopped_)) {
            continue;
        }
        if ((data_[source.enable] & source.enable_mask) &&
            ((data_[source.flag] & source.flag_mask) ||
             (source.pin >= 0 && held_low(pin_interrupts_[source.pin])))) {
            return &source;
        }
    }
    return nullptr;
}

bool Cpu::can_be_raised(const Interrupt& source) const {
    for (const MappedCompareTimer& mapped : compare_timers_) {
        if (source.flag == mapped.map.flag) {
            return compare_timer_prescaler(mapped.map) != 0;
        }
    }
    if (has_timer16_ && source.flag == timer16_.flag) {
        // Nothing drives the capture pin, so the capture flag only ever goes
        // up where ICR1 is the top.
        return timer16_prescaler() != 0 &&
               (source.flag_mask != 1u << kCaptureBit ||
                waveform().top == Waveform::Capture);
    }
    if (has_adc_ && source.flag == adc_.control) {
        const uint8_t control = data_[adc_.control];
        if ((control & kAdcEnable) == 0) {
            return false;
        }
        if ((control & kAdcStart) || (control & kAdcAutoTrigger) == 0) {
            // Converting, or `sleep` is about to start it.
            return true;
        }
        // Waiting for its trigger. Free running waits for the end of a
        // conversion, and none is running. A low level on INT0 is an interrupt
        // and sets no flag.
        const uint8_t picked = data_[adc_.control + 1] & kAdcSource;
        const Interrupt* trigger = adc_trigger(picked);
        return trigger != nullptr && !adc_trigger_is_up(picked) &&
               !(trigger->pin >= 0 && level_mode(pin_interrupts_[trigger->pin])) &&
               can_be_raised(*trigger);
    }
    if (source.pin >= 0) {
        return !watches_nothing(pin_interrupts_[source.pin]);
    }
    // A TWI operation and an SPI transfer end before the next instruction, so
    // one that is not pending now is not under way either. EEPROM ready has
    // neither a flag nor a clock, and falls through to true, because a write
    // under way always ends.
    return !(has_twi_ && source.flag == twi_.control) &&
           !(has_spi_ && source.flag == spi_.status);
}

bool Cpu::interrupt_possible() const {
    if (pending_interrupt() != nullptr) {
        return true;
    }
    if (!flag(kFlagI)) {
        return false;
    }
    for (const Interrupt& source : interrupts_) {
        if ((data_[source.enable] & source.enable_mask) && can_be_raised(source)) {
            return true;
        }
    }
    return false;
}

bool Cpu::map_pin_interrupt(const PinInterrupt& interrupt) {
    // Checked once here, for the reason `map_compare_timer` gives.
    const uint32_t size = static_cast<uint32_t>(data_.size());
    if (interrupt.flag >= size || interrupt.enable >= size ||
        interrupt.select >= size || interrupt.vector >= program_.size() ||
        interrupt.bit > 7 || interrupt.pin_bit > 7 ||
        find_port(interrupt.pin) == nullptr) {
        return false;
    }
    if (interrupt.kind == PinInterrupt::Kind::Edge && interrupt.bit > 3) {
        return false;  // `select` has two bits for each of four interrupts
    }
    pin_interrupts_.erase(
        std::remove_if(pin_interrupts_.begin(), pin_interrupts_.end(),
                       [&interrupt](const PinInterrupt& old) {
                           return old.vector == interrupt.vector;
                       }),
        pin_interrupts_.end());
    pin_interrupts_.push_back(interrupt);
    list_interrupts();
    return true;
}

void Cpu::acknowledge_interrupt(const Interrupt& source) {
    if (source.vector_clears) {
        data_[source.flag] &= static_cast<uint8_t>(~source.flag_mask);
    }
    // Getting here takes the part the whole four clocks EEMPE has.
    eeprom_armed_until_ = 0;
    if (has_watchdog_ && source.flag == watchdog_.control &&
        (data_[source.flag] & kWde) != 0) {
        data_[source.flag] &= static_cast<uint8_t>(~kWdie);
    }
}

bool Cpu::can_wake() const {
    return interrupt_possible() || watchdog_can_wake();
}

bool Cpu::watchdog_can_wake() const {
    if (!has_watchdog_) {
        return false;
    }
    const uint8_t control = data_[watchdog_.control];
    return (control & kWde) != 0 || ((control & kWdie) != 0 && flag(kFlagI));
}

// --- the watchdog ------------------------------------------------------------

bool Cpu::map_watchdog(const Watchdog& watchdog) {
    // Checked once here rather than on every step, as `map_compare_timer` does.
    const uint32_t size = static_cast<uint32_t>(data_.size());
    if (watchdog.control >= size || watchdog.status >= size ||
        watchdog.control == watchdog.status || watchdog.instructions == 0 ||
        watchdog.vector >= program_.size()) {
        return false;
    }
    watchdog_ = watchdog;
    has_watchdog_ = true;
    watchdog_start_ = executed_;
    list_interrupts();
    return true;
}

namespace {

/// WDP3:0 as one number, out of a WDTCSR value.
uint8_t watchdog_prescale(uint8_t control) {
    return static_cast<uint8_t>(((control & kWdp3) != 0 ? 8 : 0) |
                                (control & kWdpLow));
}

}  // namespace

bool Cpu::write_watchdog(uint8_t value) {
    const uint8_t was = data_[watchdog_.control];
    uint8_t now = static_cast<uint8_t>((was & ~kWdie) | (value & (kWdie | kWde)));
    if ((value & kWdce) != 0) {
        if ((value & kWde) != 0) {
            now |= kWdce;
            watchdog_unlocked_ = executed_;
        }
    } else if ((was & kWdce) != 0) {
        // The second half of the timed sequence: WDE and WDP as written.
        if (watchdog_prescale(value) > 9) {
            note_fault(watchdog_.control, false,
                       "WDP3:0 at " + std::to_string(watchdog_prescale(value)) +
                           " is a watchdog time-out the datasheet reserves");
            return false;
        }
        constexpr uint8_t timed = kWde | kWdp3 | kWdpLow;
        now = static_cast<uint8_t>((now & ~(timed | kWdce)) | (value & timed));
    }
    if ((data_[watchdog_.status] & kWdrf) != 0) {
        now |= kWde;
    }
    now &= static_cast<uint8_t>(~(value & kWdif));
    if ((was & (kWde | kWdie)) == 0) {
        restart_watchdog();   // it was stopped
    }
    data_[watchdog_.control] = now;
    return true;
}

void Cpu::clock_watchdog() {
    uint8_t& control = data_[watchdog_.control];
    if ((control & kWdce) != 0 && executed_ - watchdog_unlocked_ > 4) {
        control &= static_cast<uint8_t>(~kWdce);
    }
    if ((control & (kWde | kWdie)) == 0 ||
        executed_ - watchdog_start_ <
            static_cast<uint64_t>(watchdog_.instructions)
                << watchdog_prescale(control)) {
        return;
    }
    restart_watchdog();
    const bool unanswered = (control & kWde) != 0 && (control & kWdif) != 0;
    if ((control & kWdie) != 0 && !unanswered) {
        control |= kWdif;
        return;
    }
    // The bite.
    const uint8_t causes = data_[watchdog_.status];
    restart();
    if (watchdog_.bootloader_clears) {
        return;   // `restart` has zeroed both registers
    }
    // A bare chip's watchdog runs on at its shortest time-out, because WDRF
    // holds WDE set and every other bit is back at zero.
    data_[watchdog_.status] = static_cast<uint8_t>(causes | kWdrf);
    data_[watchdog_.control] = kWde;
}

// --- the converter -----------------------------------------------------------

bool Cpu::map_adc(const Adc& adc) {
    // Checked once here, as `map_compare_timer` does and for its reason.
    const uint32_t size = static_cast<uint32_t>(data_.size());
    const uint32_t high = adc.data + 1u;
    const uint32_t trigger = adc.control + 1u;
    if (high >= size || trigger >= size || adc.mux >= size ||
        adc.control == adc.data || adc.control == high || trigger == adc.data ||
        adc.mux == adc.data || adc.mux == high || adc.mux == adc.control ||
        adc.mux == trigger || adc.vector >= program_.size()) {
        return false;
    }
    adc_ = adc;
    has_adc_ = true;
    adc_codes_.assign(kAdcSelections, kAdcNoAnswer);
    adc_pads_.fill({});
    adc_warm_ = false;
    adc_result_ = 0;
    adc_due_ = 0;
    data_[adc.control] = 0;
    data_[trigger] = 0;
    list_interrupts();
    return true;
}

bool Cpu::hold_adc(const uint16_t* codes) {
    if (!has_adc_ || std::any_of(codes, codes + kAdcSelections, [](uint16_t code) {
            return code > kAdcMaxCode && code != kAdcNoAnswer;
        })) {
        return false;
    }
    adc_codes_.assign(codes, codes + kAdcSelections);
    return true;
}

bool Cpu::map_adc_pad(uint8_t channel, uint16_t pin, uint8_t bit) {
    if (!has_adc_ || channel >= kAdcChannels || bit > 7 || !find_port(pin)) {
        return false;
    }
    adc_pads_[channel] = {pin, static_cast<uint8_t>(1u << bit)};
    return true;
}

void Cpu::refuse_adc(const std::string& why) const {
    note_fault(adc_.control, false, why);
}

/// The interrupt whose flag ADTS2:0 at `source` watches (Table 23-6), or null
/// for free running and for one nothing here raises.
const Interrupt* Cpu::adc_trigger(uint8_t source) const {
    const auto raising = [this](uint16_t flag, uint8_t bit) -> const Interrupt* {
        for (const Interrupt& one : interrupts_) {
            if (one.flag == flag && one.flag_mask == 1u << bit) {
                return &one;
            }
        }
        return nullptr;
    };
    if (source == 2) {
        for (const PinInterrupt& pin : pin_interrupts_) {
            if (pin.kind == PinInterrupt::Kind::Edge && pin.bit == 0) {
                return raising(pin.flag, pin.bit);
            }
        }
    }
    if ((source == 3 || source == 4) && !compare_timers_.empty()) {
        const MappedCompareTimer& timer0 = *std::min_element(
            compare_timers_.begin(), compare_timers_.end(),
            [](const MappedCompareTimer& a, const MappedCompareTimer& b) {
                return a.map.counter < b.map.counter;
            });
        return raising(timer0.map.flag, source == 3 ? kCompareABit : kOverflowBit);
    }
    if (source >= 5 && has_timer16_) {
        constexpr uint8_t bits[] = {kCompareBBit, kOverflowBit, kCaptureBit};
        return raising(timer16_.flag, bits[source - 5]);
    }
    return nullptr;
}

/// Free running's is ADIF.
bool Cpu::adc_trigger_is_up(uint8_t source) const {
    if (source == 0) {
        return (data_[adc_.control] & kAdcFlag) != 0;
    }
    const Interrupt* trigger = adc_trigger(source);
    return trigger != nullptr && (data_[trigger->flag] & trigger->flag_mask) != 0;
}

bool Cpu::can_auto_trigger(uint8_t source) const {
    if (source == 0 || adc_trigger(source) != nullptr) {
        return true;
    }
    static const char* const names[] = {
        "free running mode",         "the analog comparator",
        "external interrupt 0",      "timer 0's compare match A",
        "timer 0's overflow",        "timer 1's compare match B",
        "timer 1's overflow",        "timer 1's capture event",
    };
    refuse_adc("ADATE with ADTS2:0 at " + std::to_string(source) +
               " starts the ADC on " + names[source] +
               ", and nothing here raises that");
    return false;
}

/// Store ADCSRB. Section 23.9.4: moving from a source whose flag is clear to
/// one whose flag is set is an edge like any other, except into free running.
bool Cpu::write_adc_trigger(uint8_t value) {
    const uint16_t address = static_cast<uint16_t>(adc_.control + 1);
    const uint8_t source = value & kAdcSource;
    const uint8_t control = data_[adc_.control];
    if (control & kAdcAutoTrigger) {
        if (!can_auto_trigger(source)) {
            return false;
        }
        if (source != 0 && adc_trigger_is_up(source) &&
            !adc_trigger_is_up(data_[address] & kAdcSource) &&
            (control & (kAdcEnable | kAdcStart)) == kAdcEnable &&
            !start_conversion(control, kAdcTriggeredHalfClocks)) {
            return false;
        }
    }
    data_[address] = static_cast<uint8_t>(value & (kAdcComparatorMux | kAdcSource));
    return true;
}

/// Set flags for an event, whether or not their interrupts are enabled. One
/// that goes up from zero may be what the ADC is waiting for.
void Cpu::raise_flags(uint16_t address, uint8_t raised) {
    const uint8_t rose = raised & static_cast<uint8_t>(~data_[address]);
    data_[address] |= raised;
    if (rose == 0 || !has_adc_ || !adc_awaits_trigger()) {
        return;
    }
    const Interrupt* trigger = adc_trigger(data_[adc_.control + 1] & kAdcSource);
    if (trigger != nullptr && trigger->flag == address && (trigger->flag_mask & rose)) {
        start_by_itself(kAdcTriggeredHalfClocks);
    }
}

/// An edge while a conversion is still running is ignored (section 23.3), and
/// so is one the trigger is not enabled for.
bool Cpu::adc_awaits_trigger() const {
    const uint8_t armed = kAdcEnable | kAdcAutoTrigger;
    return (data_[adc_.control] & (armed | kAdcStart)) == armed;
}

/// One clock of the converter: end the conversion that is due to end, and in
/// free running mode start the next, "independently of whether the ADC
/// interrupt flag, ADIF is cleared or not".
void Cpu::tick_adc() {
    uint8_t& control = data_[adc_.control];
    if ((control & kAdcStart) == 0 || io_clock_ < adc_done_at_) {
        return;
    }
    adc_result_ = adc_sample_;
    control = static_cast<uint8_t>((control & ~kAdcStart) | kAdcFlag);
    if (adc_awaits_trigger() && (data_[adc_.control + 1] & kAdcSource) == 0) {
        start_by_itself(kAdcHalfClocks);
    }
}

/// No instruction asked for this conversion, so a refusal has none to stop. It
/// stays due, and `step` refuses the next one. In a power-down it stays due too.
void Cpu::start_by_itself(uint32_t half_clocks) {
    adc_due_ = half_clocks;
    start_due_conversion();
}

bool Cpu::start_due_conversion() {
    return adc_due_ == 0 || io_stopped_ || start_conversion(data_[adc_.control], adc_due_);
}

bool Cpu::write_adc_control(uint8_t value) {
    if ((value & kAdcAutoTrigger) &&
        !can_auto_trigger(data_[adc_.control + 1] & kAdcSource)) {
        return false;
    }
    const uint8_t was = data_[adc_.control];
    // ADIF is cleared by writing a one to it, as every interrupt flag here is.
    uint8_t now = static_cast<uint8_t>((value & ~(kAdcFlag | kAdcStart)) |
                                       (was & ~value & kAdcFlag));
    if ((value & kAdcEnable) == 0) {
        // Off, which ends a conversion that was running.
        adc_warm_ = false;
    } else if (was & kAdcStart) {
        // Already converting. Writing a zero to ADSC "has no effect".
        now |= kAdcStart;
    } else if (value & kAdcStart) {
        return start_conversion(now, kAdcHalfClocks);
    }
    adc_due_ = 0;
    data_[adc_.control] = now;
    return true;
}

/// Start converting what ADMUX selects, with ADCSRA at `control` and ADSC, for
/// `half_clocks` unless it is the first since ADEN was set. The channel and
/// reference are taken here, because they are locked "once the conversion
/// starts" (section 23.5).
bool Cpu::start_conversion(uint8_t control, uint32_t half_clocks) {
    const uint8_t mux = data_[adc_.mux];
    uint16_t code = adc_codes_[mux & kAdcSelection];
    if (code == kAdcNoAnswer) {
        refuse_adc("the ADC has no answer for channel " + std::to_string(mux & 0x0F) +
                   " with REFS1:0 at " + std::to_string(mux >> 6) +
                   ", because the board states no voltage for one of them");
        return false;
    }
    const AdcPad& pad = adc_pads_[mux & 0x0F];
    if (pad.mask != 0) {
        const Port& port = *find_port(pad.pin);
        if (pad.mask & (data_[port.direction] | ~port.held)) {
            // No outside voltage decides this pad, so it is at VCC or ground.
            code = pin_levels(port) & pad.mask ? kAdcMaxCode : 0;
        }
    }
    adc_sample_ = code;
    // Table 23-5, page 219: a division factor of 2 for ADPS at 0 and at 1, and
    // two to the power of ADPS after that.
    const uint32_t divide = 1u << std::max<int>(1, control & kAdcPrescaler);
    adc_done_at_ =
        io_clock_ + (adc_warm_ ? half_clocks : kAdcFirstHalfClocks) * divide / 2;
    adc_warm_ = true;
    adc_due_ = 0;
    data_[adc_.control] = static_cast<uint8_t>(control | kAdcStart);
    return true;
}

bool Cpu::sleep(bool power_down) {
    if (has_adc_ && !power_down) {
        const uint8_t control = data_[adc_.control];
        const uint8_t both = kAdcEnable | kAdcInterrupt;
        // Section 23.6 asks for single conversion mode, so not with ADATE set.
        if ((control & (both | kAdcStart | kAdcAutoTrigger)) == both &&
            !start_conversion(control, kAdcHalfClocks)) {
            return false;
        }
    }
    sleeping_ = true;
    io_stopped_ = power_down;
    return true;
}

uint8_t Cpu::mode(const PinInterrupt& interrupt) const {
    return data_[interrupt.select] >> (2 * interrupt.bit) & 3;
}

bool Cpu::level_mode(const PinInterrupt& interrupt) const {
    return interrupt.kind == PinInterrupt::Kind::Edge && mode(interrupt) == 0;
}

bool Cpu::held_low(const PinInterrupt& interrupt) const {
    return level_mode(interrupt) &&
           (find_port(interrupt.pin)->seen & (1u << interrupt.pin_bit)) == 0;
}

bool Cpu::watches_nothing(const PinInterrupt& interrupt) const {
    return interrupt.kind == PinInterrupt::Kind::Change && data_[interrupt.select] == 0;
}

void Cpu::note_pins(Port& port) {
    const uint8_t now = pin_levels(port);
    const uint8_t changed = now ^ port.seen;
    port.seen = now;
    if (changed == 0) {
        return;
    }
    for (const PinInterrupt& interrupt : pin_interrupts_) {
        if (interrupt.pin != port.pin) {
            continue;
        }
        uint8_t raising = 0;  // the edges, of those that happened, that count
        if (interrupt.kind == PinInterrupt::Kind::Change) {
            raising = changed & data_[interrupt.select];
        } else {
            const uint8_t edge = changed & static_cast<uint8_t>(1u << interrupt.pin_bit);
            switch (mode(interrupt)) {
                case 1: raising = edge; break;
                case 2: raising = edge & static_cast<uint8_t>(~now); break;
                case 3: raising = edge & now; break;
                default: break;  // a low level raises no flag; see `held_low`
            }
        }
        if (raising != 0) {
            raise_flags(interrupt.flag, static_cast<uint8_t>(1u << interrupt.bit));
        }
    }
}

// --- the transmitter ---------------------------------------------------------

bool Cpu::map_usart(const Usart& usart) {
    // Checked once here rather than on every access, the same trade
    // `map_compare_timer` makes: `write_data` indexes `data_[usart_.control]`
    // without a bounds check and is on the path of every store a program makes.
    const uint32_t size = static_cast<uint32_t>(data_.size());
    if (usart.data >= size || usart.control >= size || usart.enable_bit > 7 ||
        usart.status + kUsartFormat >= size) {
        return false;
    }
    usart_ = usart;
    has_usart_ = true;
    usart_output_.clear();
    reset_usart();
    return true;
}

void Cpu::reset_usart() { data_[usart_.status + kUsartFormat] = kEightDataBits; }

// --- the two-wire interface --------------------------------------------------

namespace {

/// TWSR's status codes, as `util/twi.h` names them.
constexpr uint8_t kTwStart = 0x08;
constexpr uint8_t kTwRepStart = 0x10;
constexpr uint8_t kTwMtSlaNack = 0x20;
constexpr uint8_t kTwMtDataNack = 0x30;
constexpr uint8_t kTwMrSlaNack = 0x48;
constexpr uint8_t kTwNoInfo = 0xF8;

}  // namespace

bool Cpu::map_twi(const Twi& twi) {
    const uint32_t size = static_cast<uint32_t>(data_.size());
    const uint16_t registers[] = {twi.status, twi.address, twi.data, twi.control};
    for (const uint16_t& one : registers) {
        if (one >= size || std::count(std::begin(registers), std::end(registers), one) != 1) {
            return false;
        }
    }
    if (twi.vector >= program_.size()) {
        return false;
    }
    twi_ = twi;
    has_twi_ = true;
    list_interrupts();
    reset_twi();
    return true;
}

/// The initial values of the datasheet's 21.9; TWCR's is zero.
void Cpu::reset_twi() {
    data_[twi_.status] = kTwNoInfo;
    data_[twi_.address] = 0xFE;
    data_[twi_.data] = 0xFF;
    data_[twi_.control] = 0;
}

bool Cpu::write_twi_control(uint8_t value) {
    uint8_t& control = data_[twi_.control];
    uint8_t& status = data_[twi_.status];
    const uint8_t was = status & kTwiStatusMask;
    uint8_t next = kTwNoInfo;
    bool raise = false;

    if (!(value & kTwen)) {
        // Off: whatever was under way is over and the bus is let go. TWINT
        // goes with it, which the datasheet implies and does not say: it
        // gives 0xF8 as the status of a TWI whose TWINT is clear.
    } else if (control & ~value & kTwint) {
        // TWINT was set and this did not clear it, so nothing starts.
        next = was;
        raise = true;
    } else {
        // Every status but 0xF8 is one of a master holding the bus.
        bool holding = was != kTwNoInfo;
        if (value & kTwsto) {
            holding = false;
            value &= static_cast<uint8_t>(~kTwsto);
        }
        if (value & kTwsta) {
            next = holding ? kTwRepStart : kTwStart;
        } else if (holding) {
            switch (was) {
                case kTwStart:
                case kTwRepStart:
                    next = (data_[twi_.data] & 1) ? kTwMrSlaNack : kTwMtSlaNack;
                    break;
                case kTwMrSlaNack:
                    // The datasheet's Table 21-4 offers only a START or a STOP
                    // here, and does not say what a third choice would do.
                    note_fault(twi_.control, false,
                               "the TWI was asked for a byte after its read address "
                               "went unanswered, where the datasheet offers only a "
                               "START or a STOP");
                    return false;
                default:
                    next = kTwMtDataNack;
            }
        }
        raise = next != kTwNoInfo;
    }
    // TWWC and bit 1 are not the program's to write.
    const uint8_t kept = static_cast<uint8_t>(control & kTwwc);
    control = static_cast<uint8_t>((value & ~(kTwint | kTwwc | 0x02)) | kept |
                                   (raise ? kTwint : 0));
    status = static_cast<uint8_t>(next | (status & kTwiPrescalerMask));
    return true;
}

// --- the ports ---------------------------------------------------------------

bool Cpu::map_port(uint16_t pin, uint16_t direction, uint16_t output) {
    const uint32_t size = static_cast<uint32_t>(data_.size());
    // With no program nothing has configured the machine, and `configure`
    // would drop the port.
    if (program_.empty() || pin >= size || direction >= size || output >= size ||
        pin == direction || pin == output || direction == output) {
        return false;
    }
    Port port;
    port.pin = pin;
    port.direction = direction;
    port.output = output;
    port.seen = pin_levels(port);
    if (Port* mapped = find_port(pin)) {
        *mapped = port;
    } else {
        ports_.push_back(port);
    }
    return true;
}

bool Cpu::drive_port(uint16_t pin, uint8_t driven, uint8_t levels) {
    Port* port = find_port(pin);
    if (!port) {
        return false;
    }
    port->driven = driven;
    port->levels = levels;
    note_pins(*port);
    return true;
}

bool Cpu::hold_port(uint16_t pin, uint8_t held, uint8_t high, uint8_t low) {
    Port* port = find_port(pin);
    if (!port || (high & low) || ((high | low) & ~held)) {
        return false;
    }
    port->held = held;
    port->high = high;
    port->low = low;
    note_pins(*port);
    return true;
}

// --- the EEPROM --------------------------------------------------------------

bool Cpu::map_eeprom(const Eeprom& eeprom, uint32_t bytes) {
    const uint16_t registers[] = {eeprom.control, eeprom.data,
                                  eeprom.address_low, eeprom.address_high};
    for (const uint16_t& address : registers) {
        if (address >= data_.size() ||
            std::count(std::begin(registers), std::end(registers), address) > 1) {
            return false;
        }
    }
    if (eeprom.vector >= program_.size() || eeprom.write_steps == 0 ||
        eeprom.split_steps == 0 || bytes == 0 || bytes > 0x10000 ||
        (bytes & (bytes - 1)) != 0) {
        return false;
    }
    eeprom_ = eeprom;
    cells_.assign(bytes, 0xFF);
    // They were plain bytes until now, and could hold a cell that is not
    // there or an EEPE that nothing would clear.
    for (const uint16_t& address : registers) {
        data_[address] = 0;
    }
    eeprom_busy_until_ = 0;
    eeprom_armed_until_ = 0;
    list_interrupts();
    return true;
}

void Cpu::write_eeprom_control(uint8_t value) {
    const bool busy = eeprom_busy();
    const bool armed = eeprom_armed();
    // The mode cannot change under a write. EEPE and EEMPE are never stored:
    // `read_data` works them out.
    uint8_t& control = data_[eeprom_.control];
    const uint8_t mode_bits = busy ? control : value;
    control = static_cast<uint8_t>((value & kEerie) | (mode_bits & kEepm));

    // `write_data` keeps EEAR inside, but a machine can map it over a byte the
    // core stores to directly, such as SP.
    const size_t named = data_[eeprom_.address_low] |
                         data_[eeprom_.address_high] << 8;
    uint8_t& cell = cells_[named & (cells_.size() - 1)];
    if ((value & kEepe) != 0 && armed && !busy) {
        eeprom_armed_until_ = 0;
        const uint8_t mode = (control & kEepm) >> kEepmShift;
        if (mode == 3) {
            return;
        }
        // Mode 0 erases and writes, 1 only erases, and 2 only writes, which
        // can clear a cell's bits and never set one. The byte goes in now:
        // nothing can read the cell until the write is over.
        const uint8_t before = mode == 2 ? cell : 0xFF;
        const uint8_t written = mode == 1 ? 0xFF : data_[eeprom_.data];
        cell = before & written;
        eeprom_busy_until_ =
            executed_ + (mode == 0 ? eeprom_.write_steps : eeprom_.split_steps);
        return;
    }
    // An `sbi` on another bit writes back the EEPE and EEMPE it read. So a one
    // in EEMPE while armed must not start the four steps again, and a one in
    // EEPE stops EEMPE from arming only when no write put it there.
    if ((value & kEempe) == 0) {
        eeprom_armed_until_ = 0;
    } else if (!armed && (busy || (value & kEepe) == 0)) {
        eeprom_armed_until_ = executed_ + kEempeSteps + 1;
    }
    if ((value & kEere) != 0 && !busy) {
        data_[eeprom_.data] = cell;
    }
}

// --- the SPI -----------------------------------------------------------------

bool Cpu::map_spi(const Spi& spi) {
    const uint32_t size = static_cast<uint32_t>(data_.size());
    if (spi.control >= size || spi.status >= size || spi.data >= size ||
        spi.control == spi.status || spi.control == spi.data ||
        spi.status == spi.data || spi.miso_bit > 7 ||
        find_port(spi.miso_pin) == nullptr || spi.vector >= program_.size()) {
        return false;
    }
    spi_ = spi;
    has_spi_ = true;
    data_[spi.status] = 0;
    spi_complete_seen_ = false;
    spi_output_.clear();
    list_interrupts();
    return true;
}

void Cpu::spi_data_accessed() {
    if (spi_complete_seen_) {
        data_[spi_.status] &= static_cast<uint8_t>(~kSpiComplete);
        spi_complete_seen_ = false;
    }
}

const Port* Cpu::find_port(uint16_t pin) const {
    for (const Port& port : ports_) {
        if (port.pin == pin) {
            return &port;
        }
    }
    return nullptr;
}

Port* Cpu::find_port(uint16_t pin) {
    return const_cast<Port*>(std::as_const(*this).find_port(pin));
}

uint8_t Cpu::pin_levels(const Port& port) const {
    const uint8_t direction = data_[port.direction];
    const uint8_t output = data_[port.output];
    const uint8_t input = input_levels(port, output);
    const uint8_t driven = with_compare_outputs(port.pin, output);
    return static_cast<uint8_t>((driven & direction) | (input & ~direction));
}

bool Cpu::write_bit(uint16_t address, uint8_t bit, bool on) {
    const uint8_t mask = static_cast<uint8_t>(1u << bit);
    if (find_port(address) != nullptr) {
        return on ? write_data(address, mask) : true;
    }
    // The datasheet's section 7.5, "I/O Memory" (7810D, page 19): "unlike most
    // other AVR, the CBI and SBI instructions will only operate on the
    // specified bit, and can therefore be used on registers containing such
    // status flags". So `sbi` clears the flag it names and `cbi` clears none;
    // writing the byte back whole would clear every flag that was pending.
    // ADCSRA is not one of them: section 23.9.2 warns that a read-modify-write
    // of it, `sbi` and `cbi` included, clears a pending ADIF. It is out of their
    // reach on this part and not on every AVR.
    for (const Interrupt& source : interrupts_) {
        if (source.one_clears && address == source.flag &&
            !(has_adc_ && address == adc_.control)) {
            return on ? write_data(address, mask) : true;
        }
    }
    uint8_t value = 0;
    if (!read_data(address, value)) {
        return false;
    }
    return write_data(address, static_cast<uint8_t>(on ? value | mask : value & ~mask));
}

}  // namespace avr
