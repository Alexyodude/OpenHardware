// OpenHardware — ATmega328P-class AVR state.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.

#include "cpu.h"

#include <algorithm>
#include <iterator>

namespace avr {

Cpu::Cpu() { reset(); }

void Cpu::reset() {
    pc_ = 0;
    executed_ = 0;
    timer_ticks_ = 0;
    inhibit_ = false;
    sleeping_ = false;
    // A reset is a new run of the program, so what the last one printed is not
    // this one's output. The MAPPING survives -- a board wires the peripheral
    // once -- but the bytes do not.
    usart_output_.clear();
    fault_address_ = 0;
    fault_was_program_ = false;
    std::fill(data_.begin(), data_.end(), static_cast<uint8_t>(0));
    std::fill(program_.begin(), program_.end(), static_cast<uint16_t>(0xFFFF));
    // The stack pointer comes up at the top of data memory, which on this part
    // is RAMEND. avr-libc's startup code writes it again, and a bare-metal
    // image built with -nostartfiles does not -- so a model that left SP at
    // zero would push the first `push` off the bottom of the space and fault
    // on an image the silicon runs.
    if (!data_.empty()) {
        set_sp(static_cast<uint16_t>(data_.size() - 1));
    }
    if (has_twi_) {
        reset_twi();
    }
}

void Cpu::configure(uint32_t program_words, uint32_t data_bytes) {
    // 0xFFFF is an erased flash word AND is not a defined AVR opcode, so a
    // program that runs off the end of its image stops rather than executing
    // something plausible. The same argument core/cortexm0 makes for filling
    // flash with 0xFF, arriving here as a word rather than a byte.
    program_.assign(program_words, 0xFFFF);
    data_.assign(data_bytes, 0);
    // The ports and the TWI were checked against the old size, and `data_` is
    // indexed through them without checking again -- by `reset`, below, too.
    ports_.clear();
    has_twi_ = false;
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
    // The counter is computed, never stored. One compare on the read path,
    // which is the cost of a register that answers something other than what
    // was last written to it.
    if (has_timer_ && address == timer_.counter) {
        out = timer_count();
        return true;
    }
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
    for (const Port& port : ports_) {
        if (address == port.pin) {
            const uint8_t direction = data_[port.direction];
            const uint8_t output = data_[port.output];
            // What an input sees: the driven level, or its pull-up.
            const uint8_t input = static_cast<uint8_t>(
                (port.levels & port.driven) | (output & ~port.driven));
            out = static_cast<uint8_t>((output & direction) | (input & ~direction));
            return true;
        }
    }
    if (address >= data_.size()) {
        note_fault(address, false);
        return false;
    }
    out = data_[address];
    return true;
}

bool Cpu::write_data(uint16_t address, uint8_t value) {
    // **A write to the counter is refused, and the silicon allows it.**
    //
    // Deliberate. This model has nowhere to put the value: the count is
    // derived from `executed()`, so accepting a write would mean either
    // ignoring it or carrying an origin nothing has asked for. Ignoring it is
    // the load-and-report-success failure this repository ranks worst -- a
    // program that reset TCNT0 to zero would read back an unrelated number and
    // conclude its own arithmetic was wrong.
    //
    // Nothing in `framework-arduino-avr` writes TCNT0; `analogWrite` touches
    // OCR0A and OCR0B, and `Tone` uses timer 2. The day something does, this
    // faults and names the address, which is the loud answer.
    if (has_timer_ && address == timer_.counter) {
        note_fault(address, false);
        return false;
    }
    // **The flag register is write-one-to-clear.** Not a quirk of this model:
    // the datasheet says TOV0 "is cleared by writing a logic one to the flag",
    // and every AVR interrupt flag register works that way. A model that
    // stored the byte would let a program *set* a pending interrupt by writing
    // the bit it meant to acknowledge -- the exact inversion, and one that
    // would show up as a handler that fires forever.
    if (has_timer_ && address == timer_.flag) {
        data_[address] &= static_cast<uint8_t>(~value);
        return true;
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
    for (const Port& port : ports_) {
        if (address == port.pin) {
            data_[port.output] ^= value;
            return true;
        }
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
    if (address >= data_.size()) {
        note_fault(address, false);
        return false;
    }
    data_[address] = value;
    return true;
}

// --- the interrupts ----------------------------------------------------------

bool Cpu::timer_due() const {
    const uint8_t mask = static_cast<uint8_t>(1u << timer_.bit);
    return has_timer_ && (data_[timer_.enable] & data_[timer_.flag] & mask) != 0;
}

bool Cpu::twi_due() const {
    const uint8_t both = kTwint | kTwie;
    return has_twi_ && (data_[twi_.control] & both) == both;
}

bool Cpu::interrupt_pending() const {
    return flag(kFlagI) && (timer_due() || twi_due());
}

uint32_t Cpu::acknowledge_interrupt() {
    if (twi_due() && !(timer_due() && timer_.vector < twi_.vector)) {
        return twi_.vector;
    }
    data_[timer_.flag] &= static_cast<uint8_t>(~(1u << timer_.bit));
    return timer_.vector;
}

// --- timer 0 -----------------------------------------------------------------

bool Cpu::map_timer(const Timer& timer) {
    // `note_executed` and `timer_due` index `data_` without bounds
    // checks -- they run on every step and a check there would be paid a
    // hundred million times to catch a mistake that can only be made once.
    // So it is caught once, here, and refused rather than trusted.
    const uint32_t size = static_cast<uint32_t>(data_.size());
    if (timer.counter >= size || timer.flag >= size || timer.enable >= size ||
        timer.bit > 7 || timer.instructions_per_tick == 0 ||
        timer.vector >= program_.size()) {
        return false;
    }
    timer_ = timer;
    has_timer_ = true;
    timer_ticks_ = 0;
    return true;
}

uint8_t Cpu::timer_count() const {
    return static_cast<uint8_t>(executed_ / timer_.instructions_per_tick);
}

void Cpu::note_executed() {
    ++executed_;
    if (!has_timer_) {
        return;
    }
    // The overflow flag is set **whether or not the interrupt is enabled**,
    // because that is what makes `micros()` correct: it reads the flag
    // directly to notice an overflow that has happened but not yet been
    // serviced, and adds one to the count itself.
    const uint64_t now = executed_ / timer_.instructions_per_tick;
    if ((now >> 8) != (timer_ticks_ >> 8)) {
        data_[timer_.flag] |= static_cast<uint8_t>(1u << timer_.bit);
    }
    timer_ticks_ = now;
}

bool Cpu::interrupt_enabled() const {
    return has_timer_ && flag(kFlagI) &&
           (data_[timer_.enable] & (1u << timer_.bit)) != 0;
}

// --- the transmitter ---------------------------------------------------------

bool Cpu::map_usart(const Usart& usart) {
    // Checked once here rather than on every access, the same trade `map_timer`
    // makes: `write_data` indexes `data_[usart_.control]` without a bounds
    // check and is on the path of every store a program makes.
    const uint32_t size = static_cast<uint32_t>(data_.size());
    if (usart.data >= size || usart.status >= size || usart.control >= size ||
        usart.enable_bit > 7) {
        return false;
    }
    usart_ = usart;
    has_usart_ = true;
    usart_output_.clear();
    return true;
}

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
                    note_fault(twi_.control, false);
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
    if (pin >= size || direction >= size || output >= size ||
        pin == direction || pin == output || direction == output) {
        return false;
    }
    Port port;
    port.pin = pin;
    port.direction = direction;
    port.output = output;
    for (Port& mapped : ports_) {
        if (mapped.pin == pin) {
            mapped = port;
            return true;
        }
    }
    ports_.push_back(port);
    return true;
}

bool Cpu::drive_port(uint16_t pin, uint8_t driven, uint8_t levels) {
    for (Port& port : ports_) {
        if (port.pin == pin) {
            port.driven = driven;
            port.levels = levels;
            return true;
        }
    }
    return false;
}

bool Cpu::write_bit(uint16_t address, uint8_t bit, bool on) {
    const uint8_t mask = static_cast<uint8_t>(1u << bit);
    for (const Port& port : ports_) {
        if (address == port.pin) {
            return on ? write_data(address, mask) : true;
        }
    }
    // The datasheet's section 7.5, "I/O Memory" (7810D, page 19): "unlike most
    // other AVR, the CBI and SBI instructions will only operate on the
    // specified bit, and can therefore be used on registers containing such
    // status flags". So `sbi` clears the flag it names and `cbi` clears none;
    // writing the byte back whole would clear every flag that was pending.
    if (has_timer_ && address == timer_.flag) {
        return on ? write_data(address, mask) : true;
    }
    uint8_t value = 0;
    if (!read_data(address, value)) {
        return false;
    }
    return write_data(address, static_cast<uint8_t>(on ? value | mask : value & ~mask));
}

}  // namespace avr
