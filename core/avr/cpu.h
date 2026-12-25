// OpenHardware — ATmega328P-class AVR state, and its two address spaces.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// ## Harvard, and why that is the whole shape of this file
//
// `core/i8086`, `core/cortexm0` and `core/riscv32` all have ONE address space:
// an instruction and a byte of data are fetched from the same place, and a
// core needs one `read` and one `write`. An AVR does not. Program memory and
// data memory are separate spaces with overlapping addresses, so 0x0100 is a
// flash word *and* a byte of SRAM, and which one you meant depends entirely on
// the instruction asking.
//
// So this core has `program_` and `data_` and no way to confuse them, and
// **the PC indexes words rather than bytes**. `rjmp .-22` moves the PC by 11,
// not 22, and getting that wrong lands halfway through an instruction — which
// on a variable-length encoding is not a fault but a different program.
//
// ## The registers ARE data memory
//
// R0-R31 live at data addresses 0x00-0x1F. Not "are copied to" — they are the
// same storage, and `lds r0, 0x0001` reads R1. So the registers are held in
// `data_` and `reg()` is an accessor rather than a second array, because two
// arrays that must agree are two arrays that will not.
//
// The IO registers sit above them, which is why `in`/`out` take an address 32
// lower than the one a data access uses: `PORTB` is `_SFR_IO8(0x05)` to `in`
// and `out`, and 0x25 to everything else. That +0x20 is the single most likely
// off-by-something in an AVR model, so it has a named constant and a test.
//
// ## What this deliberately is not
//
// A conformance-grade core. `docs/architectures.md` records that AVR's
// candidate oracles — simavr, avr-gdb — are neither of them hardware-captured,
// so this cannot reach the standard `core/i8086` meets against SST8088 and
// must not claim to. What it can do is what the RP2040 and SAMD21 did: run a
// real compiled image and be watched doing the right thing.

#ifndef OPENHARDWARE_AVR_CPU_H
#define OPENHARDWARE_AVR_CPU_H

#include <stdint.h>

#include <array>
#include <string>
#include <vector>

namespace avr {

/// SREG bit positions, as the datasheet numbers them.
constexpr uint8_t kFlagC = 1u << 0;
constexpr uint8_t kFlagZ = 1u << 1;
constexpr uint8_t kFlagN = 1u << 2;
constexpr uint8_t kFlagV = 1u << 3;
constexpr uint8_t kFlagS = 1u << 4;
constexpr uint8_t kFlagH = 1u << 5;
constexpr uint8_t kFlagT = 1u << 6;
constexpr uint8_t kFlagI = 1u << 7;

/// Where the register file, the IO window and the stack pointer live in the
/// data space. From the ATmega328P datasheet's register summary, and matching
/// the toolchain's own `iom328p.h`.
constexpr uint16_t kRegisterBase = 0x0000;
constexpr uint16_t kIoBase = 0x0020;   //< `in`/`out` address + this = data address
constexpr uint16_t kSramBase = 0x0100;   //< the first byte that is not a register
constexpr uint16_t kSmcr = 0x0053;
constexpr uint16_t kSpl = 0x005D;
constexpr uint16_t kSph = 0x005E;
constexpr uint16_t kSreg = 0x005F;
/// The accessors of SP and SREG index the data space without a check, so it is
/// never smaller than this.
constexpr uint32_t kSmallestData = kSreg + 1;
/// The most of each space an AVR has: a data address is 16 bits, and the
/// longest program counter in the family 22.
constexpr uint32_t kLargestData = 0x10000;
constexpr uint32_t kLargestProgram = 1u << 22;

/// SMCR, the sleep mode control register: SE, and the three SM bits, which
/// read zero for idle mode.
constexpr uint8_t kSleepEnable = 1u << 0;
constexpr uint8_t kSleepModeMask = 0x0E;
constexpr uint8_t kSleepPowerDown = 0x04;

/// TWCR, the TWI control register. Bit 1 is reserved and reads zero, and
/// TWEA (6) is stored and has no effect here.
constexpr uint8_t kTwie = 1u << 0;
constexpr uint8_t kTwen = 1u << 2;
constexpr uint8_t kTwwc = 1u << 3;
constexpr uint8_t kTwsto = 1u << 4;
constexpr uint8_t kTwsta = 1u << 5;
constexpr uint8_t kTwint = 1u << 7;

/// TWSR: the status in bits 7..3, bit 2 reads zero, the prescaler below.
constexpr uint8_t kTwiStatusMask = 0xF8;
constexpr uint8_t kTwiPrescalerMask = 0x03;

/// WDTCSR, the watchdog's control register. WDP3 is not beside the other
/// three: it is bit 5, above WDCE.
constexpr uint8_t kWdif = 1u << 7;
constexpr uint8_t kWdie = 1u << 6;
constexpr uint8_t kWdp3 = 1u << 5;
constexpr uint8_t kWdce = 1u << 4;
constexpr uint8_t kWde = 1u << 3;
constexpr uint8_t kWdpLow = 0x07;

/// MCUSR's flag for a reset the watchdog made.
constexpr uint8_t kWdrf = 1u << 3;

/// The X, Y and Z pointer pairs, by their low register number.
///
/// They are ordinary registers -- r26 through r31 -- and the only thing that
/// makes them pointers is that some encodings name them implicitly. Z is the
/// one that reaches the *other* address space: `lpm` reads program memory
/// through it, by byte address.
constexpr uint8_t kX = 26;
constexpr uint8_t kY = 28;
constexpr uint8_t kZ = 30;

/// What `step` did. Same three-valued contract the other cores keep, and for
/// the same reason: an unimplemented encoding must leave the machine untouched
/// rather than behave like a no-op that a test could pass through.
enum class StepResult : int {
    Ok = 0,
    Unimplemented = 1,
    MemoryFault = 2,
};

/// One interrupt source: the bit that asks, the bit that allows it, and where
/// the machine goes.
///
/// The peripherals below each add theirs when they are mapped. The table is
/// kept in vector order, because that is the part's priority: of two sources
/// pending at once, the one with the lower vector is taken first.
struct Interrupt {
    /// TIFRn, EIFR, PCIFR, TWCR, SPSR, EECR, ADCSRA or WDTCSR, as a DATA
    /// address.
    uint16_t flag = 0;
    uint8_t flag_mask = 0;
    /// TIMSKn, EIMSK, PCICR, SPCR, or the flag's own again.
    uint16_t enable = 0;
    uint8_t enable_mask = 0;
    uint32_t vector = 0;        //< the handler, as a WORD address
    /// Taking the vector clears the flag. The TWI's is false: TWINT stays set
    /// until the program clears it.
    /// EEPROM ready's is false because it has no flag: it asks for as long as
    /// it is enabled and no write is under way, so `flag` is the enable bit.
    bool vector_clears = true;
    /// Writing a one to the flag clears it. False for the TWI, where that write
    /// starts the next operation and `write_twi_control` has it, for the SPI,
    /// whose SPIF is read-only, and for EEPROM ready, whose `flag` is its
    /// enable.
    bool one_clears = true;
    /// The entry of `pin_interrupts_` this came from, or -1. A low level is due
    /// without a flag, so the pin has to be asked.
    int pin = -1;
};

/// A pad a timer drives when its compare output is connected: OCnA or OCnB.
struct ComparePad {
    uint16_t pin = 0;    //< the PINx that reads the pad, as a DATA address
    uint8_t mask = 0;    //< the pad's bit in it; zero is a pad not wired up
};

/// An 8-bit timer that a program configures. Timers 0 and 2 are both one.
///
/// It is one struct rather than a call each for the counter, the flags, the
/// interrupts and the pads, because those are one mechanism. **The flag byte
/// is what couples them**: the counter sets it and the interrupt reads it, so
/// a `map_counter` that did not own the flag could not raise anything and a
/// `map_interrupt` that did not own the counter could never be raised.
///
/// Everything it does is read out of its registers as they stand: the clock
/// select bits pick a prescaler or stop it, the waveform mode says where it
/// turns, and the count is a byte the program may write. Nothing here knows
/// what Arduino's `init()` puts in them.
///
/// ## A flag is set on the tick that LEAVES the value
///
/// A counter in clear-on-compare mode with OCRnA at 249 holds each value from
/// 0 to 249 for one tick, so its period is 250. The compare flag goes up on
/// the tick that takes it from 249 back to 0, not the one that brought it to
/// 249, and the overflow flag works the same way. Raising it on arrival gives
/// the same period and makes the first interval after a start one tick short.
///
/// ## The pads, and what moves them
///
/// Each compare unit has a bit of its own, the datasheet's OCnx register, and
/// a pad whose compare output is connected reads it where its DDRx bit is set.
/// It is zero at reset. A match moves it, on the tick that raises the flag, and
/// so do the turns of the PWM modes and the FOCnx strobes. Nothing else does:
/// a write of OCRnx, TCNTn, COMnx or the mode leaves the bit where it was until
/// the next of those. A write that connects or disconnects the output does
/// switch the pad at once, between the bit and its port.
///
/// In the PWM modes OCRnx is buffered: what a program writes there is compared
/// with the count from the next wrap, or the next top in phase correct, so a
/// change of duty cycle never makes a pulse of neither length. Leaving those
/// modes ends the wait.
///
/// The datasheet leaves five things open, and these are choices. COMnB of one
/// is "reserved" in the PWM modes, and the pad is its port's there. Modes 4 and
/// 6 are reserved, and count and drive as normal mode does. A phase-correct
/// compare above TOP holds the pad where a compare equal to it does. A strobe
/// just before the tick of a match is a second match, so it toggles twice. And
/// fast PWM that missed its top wraps at 0xFF as at any other: it turns the
/// pad, raises TOVn and loads OCRnx, where timer 1 below does neither of the
/// last two.
///
/// ## What it does not model
///
/// - A clock on the T0 pin, ASSR's external clock, GTCCR's prescaler reset,
///   and PRR switching the timer off. Those registers store what is written,
///   and this timer reads none of them.
struct CompareTimer {
    uint16_t counter = 0;          //< TCNTn; all seven are DATA addresses
    uint16_t control_a = 0;        //< TCCRnA: WGMn1:0 in 1:0, COMn in 7:4
    uint16_t control_b = 0;        //< TCCRnB: WGMn2 in bit 3, CSn2:0 in 2:0
    uint16_t compare_a = 0;        //< OCRnA
    uint16_t compare_b = 0;        //< OCRnB
    uint16_t flag = 0;             //< TIFRn
    uint16_t enable = 0;           //< TIMSKn
    uint32_t compare_a_vector = 0; //< all three are WORD addresses
    uint32_t compare_b_vector = 0;
    uint32_t overflow_vector = 0;
    /// Instructions per tick for each value of the clock select bits: zero
    /// where they stop the counter, otherwise a power of two.
    uint16_t prescalers[8] = {};
    ComparePad pad_a;              //< OCnA
    ComparePad pad_b;              //< OCnB
};

/// A 16-bit timer: the count, the two compare units, and the byte they share.
///
/// ## Why this is not `CompareTimer` with a wider counter
///
/// It has registers the 8-bit timers have not: an input capture that can also
/// be the top, and the shared byte below.
///
/// ## The shared byte
///
/// The data bus is eight bits wide and the count is sixteen, so the part has
/// one TEMP byte that every 16-bit register goes through. Reading the low half
/// of the count puts the high half of that moment in TEMP, and reading the
/// high half answers TEMP. Writing goes the other way: the high half waits in
/// TEMP and the low half commits both. An OCR1x read is the exception, and
/// answers the register.
///
/// ## What is modelled
///
/// The prescaler, all fifteen waveform modes as far as they decide where the
/// count turns round, the double buffering of OCR1x in the PWM ones, both
/// compare flags, the overflow flag, and ICF1 where ICR1 is the top. A match
/// sets its flag one count later, which is the datasheet's timing and why
/// clear-on-compare takes OCR1A + 1 counts.
///
/// In a PWM mode a pad whose compare output is non-inverting or inverting reads
/// the level the count makes with the OCR1x in force, where its DDRx bit is
/// set. It is worked out when the pad is read, so a program that writes TCNT1
/// or the mode in the middle of a period, or that never starts the clock, sees
/// at once a level the part would reach later or not at all.
///
/// ## What is not
///
/// - The other compare outputs: a toggle in any mode, and a set or clear on
///   match in the modes that are not PWM. A pad given one reads its PORTx.
/// - Input capture. Nothing is wired to ICP1.
/// - The T1 pin: a clock select naming it is a stopped timer.
/// - The force-compare strobes, which only act on the outputs above. They read
///   zero, as they do on the part.
/// - GTCCR's prescaler reset, and PRR's bit that stops this timer's clock.
///
/// Three cases the datasheet leaves open. A 0 written to a count on its way
/// down is taken for the bottom. A two-slope mode entered above its top, going
/// up, goes on to 0xFFFF as after any missed top. And fast PWM that missed its
/// top wraps at 0xFFFF without TOV1 and without loading OCR1x, though its pads
/// start a new period there.
struct Timer16 {
    /// TCCR1A, as a DATA address. The rest of the block follows it at the
    /// offsets below, on every part of this family.
    uint16_t registers = 0;
    uint16_t flag = 0;             //< TIFR1
    uint16_t enable = 0;           //< TIMSK1, with the same bit numbers
    uint32_t capture_vector = 0;   //< WORD addresses, all four
    uint32_t compare_a_vector = 0;
    uint32_t compare_b_vector = 0;
    uint32_t overflow_vector = 0;
    ComparePad pad_a;              //< OC1A
    ComparePad pad_b;              //< OC1B
};

/// Where a timer's events sit in its flag and enable registers. The first
/// three are the same for every timer, and only timer 1 has the fourth.
constexpr uint8_t kOverflowBit = 0;   //< TOVn, TOIEn
constexpr uint8_t kCompareABit = 1;   //< OCFnA, OCIEnA
constexpr uint8_t kCompareBBit = 2;   //< OCFnB, OCIEnB
constexpr uint8_t kCaptureBit = 5;    //< ICF1, ICIE1

/// A transmitter: somewhere for a program's bytes to go.
///
/// One struct and one call, for the reason `CompareTimer` gives above -- the
/// data register, the status register and the enable are one peripheral, and a
/// mapping that owned only one of them could not answer for the others.
///
/// ## The whole model is "transmission finishes before the next instruction"
///
/// `ready_mask` is what makes that true. Arduino's `HardwareSerial::write`
/// takes a fast path when `UDRE0` is set -- it puts the byte straight in the
/// data register and returns -- and falls back to a ring buffer drained by the
/// USART_UDRE interrupt when it is clear. **Measured 2026-08-26**: with `UDRE0`
/// reading clear, a `Serial.println` sketch queued its byte, set `UDRIE0`, and
/// waited forever for an interrupt this core does not raise. With `UDRE0`
/// reading set, the byte arrives here and no USART interrupt is needed at all.
///
/// `TXC0` reads set for the same reason, and `flush()` is what needs it: it
/// spins until transmission completes, and here it already has.
///
/// So this models a UART with an infinitely fast sink. That is an
/// approximation and it is stated rather than implied: nothing here takes any
/// time, so a program timing its own output would measure zero.
///
/// ## What is not modelled
///
/// Reception. `UDR0` reads as zero and `RXC0` is not in `ready_mask`, so
/// `Serial.available()` answers false forever -- which is the truth, because
/// nothing is wired to the other end. The three USART interrupts are likewise
/// absent, and the fast path above is the reason none is needed.
///
/// The frame format. UCSR0C is stored, and comes up at 0x06, eight data bits,
/// but a byte is sent whole whatever it says.
struct Usart {
    uint16_t data = 0;        //< UDR0: a write is a byte of output
    uint16_t status = 0;      //< UCSR0A, with UCSR0C two above it
    uint16_t control = 0;     //< UCSR0B, holding the transmit enable
    uint8_t enable_bit = 0;   //< TXEN0 in `control`
    uint8_t ready_mask = 0;   //< bits of `status` that always read set
};

/// One port's pads: what its input register answers.
///
/// ## The level on the pin, not a byte of storage
///
/// PINx is not a latch a program writes. It is what the pad is at, and the
/// first of these that applies says so:
///
///     1. the port's own PORTx bit, or the timer's level on a pad a timer
///        drives, where DDRx makes the pad an output
///     2. a voltage held outside, `hold_port`
///     3. a level held outside, `drive_port`
///     4. the pull-up, which on this part is PORTx set while DDRx is clear
///     5. nothing, which reads low
///
/// **The ADC asks the same question of the same pad** (OH-458), so a channel
/// `map_adc_pad` gave a pad converts what PINx reads. Only rule 2 has more to
/// say to it than high or low.
///
/// **A voltage between the input levels is not a level**, so for PINx rule 2
/// is passed over with rule 3, and the pad reads as an open one does: its
/// pull-up, or low. The part promises neither answer. This is the one the
/// page's bench gives (`readInputs`, webui/static/circuit.js), which calls such
/// a pad open.
///
/// **An open input with no pull-up reads low, and the silicon does not promise
/// that.** A floating pin reads noise. Zero is this repository's answer because
/// `rules/determinism.md` forbids the honest one, so a sketch that only works
/// because a floating pin happened to read low works here too.
///
/// Writing a one to a PINx bit toggles that PORTx bit, and a zero does
/// nothing: the datasheet's "Toggling the Pin".
///
/// ## What is not modelled
///
/// - A pad that the USART or the SPI has taken over still reads its PORTx and
///   DDRx here. TXD reads as the port left it, not as the byte going out. The
///   timers' pads read their waveform: see `CompareTimer` and `Timer16`.
/// - MCUCR's PUD bit, which turns every pull-up off at once.
/// - The synchronizer, which makes a pin read one clock after it changed.
/// - DIDR0 and DIDR1, which make the PINx bits of the analog pads they name
///   read zero.
/// - Any resistance. A pull-up does not lift a voltage held through a weak
///   source, and an output shorted to one reads its PORTx bit.
/// - Which bits are bonded to a pin. PC7 does not exist on the part, and here
///   it reads its PORTC bit, or what a board drives it to.
struct Port {
    uint16_t pin = 0;         //< PINx, as a DATA address
    uint16_t direction = 0;   //< DDRx: set is an output
    uint16_t output = 0;      //< PORTx: the level driven, or the pull-up
    uint8_t driven = 0;       //< pins something outside is driving
    uint8_t levels = 0;       //< and what it drives them to
    uint8_t held = 0;         //< pins something outside holds at a voltage
    uint8_t high = 0;         //< of those, the ones that read high
    uint8_t low = 0;          //< and low; one in neither is between the levels
    uint8_t seen = 0;         //< what the pins were last at, to see an edge by
};

/// An interrupt a pin raises, mapped after the port it watches.
///
/// There are two kinds. An `Edge` one, INT0 or INT1, watches one pin, and the
/// two bits of EICRA from `2 * bit` up say what counts: 0 is the pin being
/// low, 1 either edge, 2 a falling edge and 3 a rising one. A `Change` one,
/// PCINT0 to PCINT2, watches the pins of a port its PCMSKn names, and either
/// edge on any of them counts.
///
/// **An edge sets the flag whether or not the interrupt is enabled**, and
/// whoever made it: the datasheet gives a program that drives its own pin as
/// the way to raise one from software.
///
/// **A low level sets no flag.** INTFn reads zero in that mode, and the
/// interrupt is due for as long as the pin is low, so a handler that returns
/// to a pin still held low runs again.
///
/// ## What is not modelled
///
/// - How long a level or pulse must last to be noticed. Every edge is.
/// - A flag that changing EICRA or a PCMSKn sets by itself, which the
///   datasheet warns of for EICRA.
/// - The pads `Port` above says it does not model: an edge the USART
///   or the SPI makes on a pad it has taken over raises nothing.
struct PinInterrupt {
    enum class Kind : uint8_t { Edge, Change };

    Kind kind = Kind::Edge;
    uint16_t flag = 0;     //< EIFR or PCIFR, as a DATA address
    uint16_t enable = 0;   //< EIMSK or PCICR
    uint8_t bit = 0;       //< this interrupt's bit, the same in both
    uint32_t vector = 0;   //< the handler, as a WORD address
    uint16_t pin = 0;      //< PINx of the port watched
    uint8_t pin_bit = 0;   //< `Edge`: the pin watched. `Change`: the last
                           //< bit PCMSKn has, and those past it read zero
    uint16_t select = 0;   //< EICRA, or the PCMSKn
};

/// The two-wire interface, as a master on a bus with nothing on it.
///
/// Arduino's `Wire` does everything from the TWI interrupt: each operation
/// ends by setting TWINT, and the handler reads TWSR to choose the next one.
/// `endTransmission()` waits for that without a timeout, so with no TWI it
/// never returned (OH-442).
///
/// Taking the vector leaves TWINT set. The program clears it by writing a one
/// to it, which is what starts the next operation:
///
///     START                          0x08, or 0x10 while holding the bus
///     an address, to write           0x20, not acknowledged
///     an address, to read            0x48, not acknowledged
///     a data byte after 0x20         0x30, not acknowledged
///     STOP                           0xF8, and TWINT stays clear
///
/// After 0x48 the datasheet offers only a START or a STOP. A program that
/// goes on to clock a byte is refused, as a write that faults.
///
/// **Each operation finishes before the next instruction**, as a byte leaves
/// `Usart`. TWBR and the prescaler are stored and change nothing.
///
/// ## What is not modelled
///
/// - A device on the bus, so nothing ever acknowledges, and slave mode, so
///   TWEA, TWAR and TWAMR have no effect.
/// - The levels on SDA and SCL. Both lines are taken to be pulled up and
///   free: a pin held low through `drive_port` does not hold the bus, and
///   PINx still reads the port while the TWI has the pad.
/// - PRR's PRTWI bit, which stops the TWI's clock.
struct Twi {
    uint16_t status = 0;      //< TWSR, as a DATA address
    uint16_t address = 0;     //< TWAR, for the value it resets to
    uint16_t data = 0;        //< TWDR
    uint16_t control = 0;     //< TWCR
    uint32_t vector = 0;      //< the handler, as a WORD address
};

/// The analog converter: a start bit, a wait, and ten bits of answer.
///
/// ## Why the wait is modelled
///
/// Arduino's `analogRead` sets ADSC and spins until it reads clear. As plain
/// storage the bit stayed set and the sketch never came back (OH-440). So a
/// conversion here takes the ADC clocks the datasheet gives it, times the
/// prescaler ADPS asks for, counted on the IO clock as timer 0 is.
///
/// ## The core knows no volts
///
/// A board hands `hold_adc` a code for each selection ADMUX can make, because
/// the voltage on a pad and on the reference are facts about the board. **A
/// selection with no code is refused where the conversion starts**: the store
/// faults and `refusal` says which one. An invented number would read as a
/// measurement.
///
/// **A pad is one thing to the ADC and to its port**, so a channel with a pad
/// uses that code only while a voltage is held on the pad and the sketch is not
/// driving it. Otherwise it converts the level PINx reads. A high is VCC, which
/// no reference can exceed, so it is full scale on every one of them and the
/// core needs no volts to say it.
///
/// ## The auto trigger
///
/// With ADATE set, ADTS in ADCSRB picks what starts a conversion: the end of
/// the last one, which is free running, or the rise of a flag (Table 23-6):
/// INT0's, timer 0's compare match A or overflow, or timer 1's compare match B,
/// overflow or capture. Timer 0 is the mapped 8-bit timer whose counter has the
/// lowest address, so a board that maps timer 2 must map it too. Only the rise
/// counts, so a flag nothing clears starts one conversion. **A source nothing here
/// raises is refused by name**, at whichever store completes the pair, because a
/// sketch waiting on it would wait forever. That is the analog comparator, or a
/// unit the board has not mapped. It is the source and not its mode: the capture
/// flag is accepted, and never rises while ICR1 is not timer 1's top, nor INT0's
/// while it asks for a low level.
///
/// A conversion that starts by itself on a selection with no code has no store
/// to fault, so the step after it is refused, and every one after that until
/// the selection has an answer or ADCSRA is written.
///
/// A power-down stops the converter's clock, so an edge on INT0 during one
/// starts its conversion once the part is awake, or never if a watchdog reset is
/// what ends it.
///
/// ## What is not modelled
///
/// - The three CPU clocks that synchronise a trigger.
/// - The lock that reading ADCL puts on the data register until ADCH is read.
///   A sketch that reads them the wrong way round, or ADCL alone, loses
///   results on the part and not here.
/// - The wait for the next edge of the ADC clock, and a prescaler changed while
///   a conversion runs, which here changes the next one.
/// - The input is taken when the conversion starts, not 1.5 ADC clocks later
///   (13.5 the first time), and a reference or the bandgap channel is settled
///   at once, where the part's first answer after switching may be wrong.
/// - PRADC, which would stop it, and DIDR0.
/// - ADC noise reduction sleep, which `step` refuses. Idle sleep starts a
///   conversion as section 23.6 says, in single conversion mode and **only
///   with ADIE set**. Section 9.3 starts one whenever ADEN is, and Arduino's
///   `init()` leaves ADEN set in every sketch, so a sketch that only sleeps
///   would be refused for a channel it never asked about. With ADATE set the
///   trigger alone starts one.
struct Adc {
    uint16_t data = 0;        //< ADCL, as a DATA address; ADCH is the next one
    uint16_t control = 0;     //< ADCSRA; ADCSRB is the next one
    uint16_t mux = 0;         //< ADMUX
    uint32_t vector = 0;      //< the handler, as a WORD address
};

/// ADCSRA's, ADCSRB's and ADMUX's bits. ATmega328P datasheet 7810D, sections
/// 23.9.1, 23.9.2 and 23.9.4, pages 217 to 220.
constexpr uint8_t kAdcPrescaler = 0x07;    //< ADPS2:0
constexpr uint8_t kAdcInterrupt = 1u << 3; //< ADIE
constexpr uint8_t kAdcFlag = 1u << 4;      //< ADIF
constexpr uint8_t kAdcAutoTrigger = 1u << 5; //< ADATE
constexpr uint8_t kAdcStart = 1u << 6;     //< ADSC, reads one while converting
constexpr uint8_t kAdcEnable = 1u << 7;    //< ADEN
constexpr uint8_t kAdcSource = 0x07;       //< ADTS2:0
constexpr uint8_t kAdcComparatorMux = 1u << 6;  //< ACME, stored and no more
constexpr uint8_t kAdcReservedMux = 1u << 4;  //< "will always read as zero"
constexpr uint8_t kAdcLeftAdjust = 1u << 5;   //< ADLAR
/// What picks an answer: REFS1:0 and MUX3:0.
constexpr uint8_t kAdcSelection = 0xCF;

/// How long a conversion takes, in halves of an ADC clock. Table 23-1, page
/// 210: 25 clocks for the first after ADEN is set, which also initialises the
/// analog circuitry, then 13, or 13.5 for one a trigger started.
constexpr uint32_t kAdcFirstHalfClocks = 50;
constexpr uint32_t kAdcHalfClocks = 26;
constexpr uint32_t kAdcTriggeredHalfClocks = 27;

/// `hold_adc`'s table: one entry for each value of ADMUX, and the entry that
/// says there is no answer. Ten bits is the most an answer can be.
constexpr uint32_t kAdcSelections = 256;
constexpr uint16_t kAdcNoAnswer = 0xFFFF;
constexpr uint16_t kAdcMaxCode = 0x3FF;
constexpr uint8_t kAdcChannels = 16;       //< MUX3:0

/// The watchdog: a counter that restarts the part unless `wdr` restarts it.
///
/// ## Its clock is this core's
///
/// The silicon's runs from an oscillator of its own, near 128 kHz. Here the
/// time-out is a number of instructions, counted by `executed()`, so a program
/// bites at the same instruction every run. `executed()` goes on through every
/// sleep; the timers count the IO clock, which stops in power-down.
///
/// ## WDTCSR is not a byte that stores what is written
///
/// - **Clearing WDE or changing WDP takes the timed sequence**: WDCE and WDE
///   written as ones together, then the new value with WDCE clear, within
///   four clocks. A clock is an instruction here. Outside it, setting WDE and
///   writing WDIE work and the rest of the write is ignored, as on the part.
/// - WDE stays set while MCUSR's WDRF is set, so a program must clear WDRF
///   before it can turn off the watchdog that restarted it.
/// - WDIF is cleared by writing a one.
/// - A WDP the datasheet reserves (10 to 15) is refused as a fault.
///
/// ## A time-out
///
/// With WDIE set it sets WDIF and the interrupt is taken from there. With WDE
/// set too, taking it clears WDIE, so the next time-out restarts the part;
/// and so does a time-out that finds the last one's interrupt still waiting.
/// With WDE alone the first time-out restarts the part.
///
/// With WDIE alone, taking the interrupt leaves WDIE set. That is a reading of
/// the datasheet, which describes the clearing only for WDE and WDIE together.
///
/// ## A bootloader that hides the restart
///
/// Optiboot runs before the program, clears MCUSR and stops the watchdog.
/// With `bootloader_clears` set, a bite ends with both registers at zero, as
/// the program after Optiboot finds them. Nothing else a bootloader does is
/// modelled, and the board description says what that leaves out.
///
/// ## What is not modelled
///
/// - The WDTON fuse, which forces the watchdog on. The Uno leaves it unset.
/// - That a stopped watchdog's counter is not at zero when it is started.
/// - MCUSR's other flags. A new machine reads 0, where power-on sets PORF.
struct Watchdog {
    uint16_t control = 0;       //< WDTCSR, as a DATA address
    uint16_t status = 0;        //< MCUSR, holding WDRF
    uint32_t vector = 0;        //< the interrupt handler, as a WORD address
    uint32_t instructions = 0;  //< the time-out with WDP 0; each step doubles it
    bool bootloader_clears = false;  //< a bite leaves neither WDRF nor WDE
};

/// How a waveform mode moves the 16-bit count. Defined in cpu.cc.
struct Waveform;

/// The EEPROM: memory a program reaches one byte at a time, by registers.
///
/// EEAR names a cell. Setting EERE copies it into EEDR, and setting EEPE
/// writes it -- only just after EEMPE was set, so that a stray store cannot --
/// after which EEPE reads set until the write is over. A program that writes
/// two cells waits for that, and with EEPE a stored byte it waited forever.
///
/// ## What outlives what
///
/// The cells outlive `reset`, as they do on the part, and so they outlive
/// loading another program into the same machine: a new sketch finds what the
/// last one wrote. A write under way at a `reset` is complete at once, and one
/// under way when the watchdog restarts the part runs on to its end.
/// `configure` drops the EEPROM, and `map_eeprom` makes a new one: every cell
/// 0xFF and its four registers zero.
///
/// ## Times are counted in instructions
///
/// A write is timed by `executed()`, which goes on through every sleep, so it
/// takes the number of instructions a board gives, and the four CLOCKS the part
/// allows between EEMPE and EEPE are four INSTRUCTIONS. A program a little too
/// slow for the part therefore writes here. Taking an interrupt between the two
/// does lose the write, as the datasheet warns.
///
/// ## What is not modelled
///
/// - The four clocks the CPU halts for on a read, and the two on a write.
/// - A write spoiled by low voltage, and wear.
/// - EEPM set to its reserved value: such a write never starts.
/// - Waking from ADC noise reduction, which this interrupt also does on the
///   part: `sleep` refuses that mode.
struct Eeprom {
    uint16_t control = 0;        //< EECR, as a DATA address
    uint16_t data = 0;           //< EEDR
    uint16_t address_low = 0;    //< EEARL
    uint16_t address_high = 0;   //< EEARH
    uint32_t vector = 0;         //< EE_READY's handler, as a WORD address
    uint32_t write_steps = 0;    //< an erase and a write, in instructions
    uint32_t split_steps = 0;    //< an erase alone, or a write alone
};

/// SPCR and SPSR bit positions, as the datasheet numbers them.
constexpr uint8_t kSpiMaster = 1u << 4;    //< MSTR in SPCR
constexpr uint8_t kSpiEnable = 1u << 6;    //< SPE in SPCR
constexpr uint8_t kSpiInterrupt = 1u << 7;  //< SPIE in SPCR
constexpr uint8_t kSpiDouble = 1u << 0;    //< SPI2X in SPSR
constexpr uint8_t kSpiComplete = 1u << 7;  //< SPIF in SPSR

/// The SPI as a master: a byte out, and the byte that came back with it.
///
/// ## A transfer finishes before the next instruction
///
/// As `Usart` does it. Arduino's `SPI.transfer` stores to SPDR and spins until
/// SPIF is set, so a store here records the byte, puts the byte received in
/// SPDR and sets SPIF. Nothing takes any time, so WCOL -- a store made while a
/// byte is still going out -- is never set, and a sketch that stores without
/// waiting has every byte recorded here and loses some on the part.
///
/// ## The byte received is the level on MISO, eight times
///
/// MISO cannot move during a transfer that takes no time, so the byte is 0xFF
/// or 0x00 and DORD cannot change it. The level is the one something outside
/// drives; with nothing driving, the pull-up's, which PORTx controls whatever
/// DDRx says, because a master's MISO is always an input; and low with
/// neither, which is `Port`'s answer for a floating pin.
///
/// ## SPIF is cleared by its vector or by two accesses, and not by a write
///
/// The two are a load of SPSR with SPIF set, then a load or a store of SPDR.
/// That is the program's load and not a debugger's, which is why `load_data`
/// exists.
///
/// ## What is not modelled
///
/// - A slave. With MSTR clear nothing arrives to clock a byte through, so a
///   store sends nothing and SPIF never sets.
/// - The mode fault: SS low as an input should clear MSTR and set SPIF.
/// - The pads. A byte is recorded as sent whether or not DDRx makes MOSI and
///   SCK outputs; on the part it reaches the wire only if it does.
/// - The clock: SPR, CPOL, CPHA and SPI2X are stored and read by nothing, and
///   PRR's PRSPI bit, which stops it, is not looked at.
/// - Any device on the bus, a wire from MOSI to MISO included.
struct Spi {
    uint16_t control = 0;     //< SPCR, as a DATA address
    uint16_t status = 0;      //< SPSR
    uint16_t data = 0;        //< SPDR: a store sends, a load is what came back
    uint16_t miso_pin = 0;    //< the PINx that MISO is a bit of
    uint8_t miso_bit = 0;     //< and which bit
    uint32_t vector = 0;      //< the handler, as a WORD address
};

class Cpu {
public:
    Cpu();

    /// A new machine: both spaces erased, and the clock back at zero. **Not
    /// what the part's own resets do** -- those keep the program and SRAM.
    /// See `Watchdog`.
    void reset();

    // --- the two address spaces ------------------------------------------

    /// Give the machine `words` of program memory and `bytes` of data.
    ///
    /// Both are sized rather than mapped, because unlike the Arm cores this
    /// one models a single part family whose spaces start at zero. A board
    /// description here chooses sizes, not bases. Data below
    /// `kSmallestData` or above `kLargestData`, or a program above
    /// `kLargestProgram`, is refused, and changes nothing.
    void configure(uint32_t program_words, uint32_t data_bytes);

    uint32_t program_words() const { return static_cast<uint32_t>(program_.size()); }
    uint32_t data_bytes() const { return static_cast<uint32_t>(data_.size()); }

    /// One 16-bit instruction word. `address` is a WORD index, as the PC is.
    bool read_program(uint32_t address, uint16_t& out) const;
    bool write_program(uint32_t address, uint16_t value);

    /// What a register holds, to somebody looking from outside. Changes
    /// nothing, so a memory panel cannot disturb the program it is watching.
    /// The high half of the 16-bit count answers the live byte, not TEMP.
    bool read_data(uint16_t address, uint8_t& out) const;

    /// A program's own read. The same answer, except that the two halves of
    /// the 16-bit timer's count and capture registers go through TEMP, and
    /// what the silicon does because it was loaded: see `Spi` for SPIF.
    bool load_data(uint16_t address, uint8_t& out);

    /// A store, whoever makes it: a debugger's to SPDR sends a byte too.
    bool write_data(uint16_t address, uint8_t value);

    // --- the register file, which is the bottom of the data space ---------

    uint8_t reg(uint8_t index) const { return data_[kRegisterBase + index]; }
    void set_reg(uint8_t index, uint8_t value) { data_[kRegisterBase + index] = value; }

    /// A register pair, low byte first — the shape `adiw` and the X/Y/Z
    /// pointers use.
    uint16_t reg_pair(uint8_t low) const {
        return static_cast<uint16_t>(reg(low)) |
               static_cast<uint16_t>(reg(low + 1)) << 8;
    }
    void set_reg_pair(uint8_t low, uint16_t value) {
        set_reg(low, static_cast<uint8_t>(value));
        set_reg(low + 1, static_cast<uint8_t>(value >> 8));
    }

    uint8_t sreg() const { return data_[kSreg]; }
    void set_sreg(uint8_t value) { data_[kSreg] = value; }
    bool flag(uint8_t mask) const { return (sreg() & mask) != 0; }
    void set_flag(uint8_t mask, bool on) {
        set_sreg(on ? (sreg() | mask) : static_cast<uint8_t>(sreg() & ~mask));
    }

    uint16_t sp() const {
        return static_cast<uint16_t>(data_[kSpl]) |
               static_cast<uint16_t>(data_[kSph]) << 8;
    }
    void set_sp(uint16_t value) {
        data_[kSpl] = static_cast<uint8_t>(value);
        data_[kSph] = static_cast<uint8_t>(value >> 8);
    }

    uint32_t pc() const { return pc_; }
    void set_pc(uint32_t value) { pc_ = value; }

    // --- the timers, and the interrupts they raise ------------------------

    /// Give this machine an 8-bit timer. Call after `configure`, which drops
    /// them. Mapping one whose counter is already mapped replaces it.
    ///
    /// Returns false and maps nothing if any address or vector is outside its
    /// space, or a prescaler is neither zero nor a power of two. Checked here
    /// because the step path indexes `data_` without bounds checks and cannot
    /// afford to.
    bool map_compare_timer(const CompareTimer& timer);

    /// Give this machine timer 1. Call after `configure`, which drops it.
    ///
    /// Returns false and maps nothing if the register block, the flag, the
    /// enable or a pad's PINx is outside the data space, or a vector outside
    /// program memory.
    bool map_timer16(const Timer16& timer);

    /// Give this machine a pin interrupt. Call after `map_port`, for the port
    /// it watches; `configure` drops both.
    ///
    /// Returns false and maps nothing if any address is outside the sized
    /// space, `pin` is no mapped port, a bit is not a bit, or the vector is
    /// outside program memory. Mapping a vector this has mapped already
    /// replaces it.
    bool map_pin_interrupt(const PinInterrupt& interrupt);

    /// True when something modelled could interrupt: SREG's I is set, and an
    /// enabled source is pending, has a clock that will bring it round, watches
    /// a pin, is an ADC that is converting, that `sleep` will start, or whose
    /// trigger can still rise, or is EEPROM ready, because the write holding it
    /// back always ends.
    bool interrupt_possible() const;

    /// The source whose vector the next step must take instead of the next
    /// instruction, or null. Its flag is set or its pin held low, its enable is
    /// set, and SREG's I is set. All three, which is the ordering a program
    /// relies on when it clears I around a read of a shared counter. EEPROM
    /// ready has no flag: its enable stands in for one, and it waits for a write
    /// under way to end. It does not end a power-down.
    const Interrupt* pending_interrupt() const;

    /// Clear the source's flag when its vector is taken, where the hardware does,
    /// and disarm an EEPROM write that EEMPE had just allowed.
    /// **Not the enable and not I** — those are the program's business, and
    /// `reti` is what restores I. The one exception is the datasheet's: with
    /// WDE set, taking the watchdog's vector clears WDIE.
    void acknowledge_interrupt(const Interrupt& source);

    // --- the converter ----------------------------------------------------

    /// Give this machine an ADC. Call after `configure`, which drops it.
    ///
    /// Returns false and maps nothing if a register is outside the sized space,
    /// two are the same, or the vector is outside program memory. Every
    /// selection starts with no answer.
    bool map_adc(const Adc& adc);

    /// What each selection converts to: `codes[ADMUX & kAdcSelection]`, or
    /// `kAdcNoAnswer`. For a channel `map_adc_pad` gave a pad, that is while a
    /// voltage is held there and the program does not drive it. A whole
    /// statement of `kAdcSelections` entries, and like `drive_port`'s it
    /// survives `reset`.
    ///
    /// Returns false, keeping what was held, if no ADC is mapped or a code is
    /// more than ten bits.
    bool hold_adc(const uint16_t* codes);

    /// Say which pad a channel converts: bit `bit` of the port whose PINx is
    /// `pin`. A channel never given one converts its code and nothing else.
    /// Call after `map_adc`, which drops them.
    ///
    /// Returns false if no ADC or no such port is mapped, or the channel or
    /// the bit does not exist.
    bool map_adc_pad(uint8_t channel, uint16_t pin, uint8_t bit);

    /// `sei`, `reti` and a store to SREG that sets I protect exactly one
    /// following instruction from an interrupt, which stops a handler that
    /// re-enables early from re-entering before it has made any progress. The
    /// datasheet states it of `sei` and `reti`; `store_data` in exec.cc says why
    /// a store.
    void inhibit_interrupts() { inhibit_ = true; }
    bool interrupt_inhibited() const { return inhibit_; }
    void allow_interrupts() { inhibit_ = false; }

    /// Asleep: `step` runs no instruction, though it still counts in
    /// `executed()`, until an interrupt is pending or the watchdog restarts the
    /// part. The PC is already past the `sleep`, because that is where the
    /// handler returns to.
    ///
    /// Falling asleep starts a conversion if the ADC and its interrupt are
    /// enabled and ADATE is clear. False, and awake, if that conversion is
    /// refused.
    ///
    /// `power_down` stops the IO clock instead, and with it the timers and a
    /// conversion under way. The watchdog has an oscillator of its own and
    /// counts on.
    bool sleep(bool power_down);
    void wake() { sleeping_ = io_stopped_ = false; }
    bool sleeping() const { return sleeping_; }

    /// True when something modelled could end an idle sleep: an interrupt, or
    /// the watchdog restarting the part, which it does with I clear too.
    bool can_wake() const;

    /// The watchdog's part of that, and all that a power-down is accepted for.
    bool watchdog_can_wake() const;

    // --- the watchdog -----------------------------------------------------

    /// Give this machine a watchdog. Call after `configure`, which drops it.
    ///
    /// Returns false and maps nothing if either address is outside the sized
    /// space, the two are the same, the time-out is zero, or the vector is
    /// outside program memory.
    bool map_watchdog(const Watchdog& watchdog);

    /// Count the time-out from here, or from `after` instructions on: `wdr` is
    /// itself still to be counted, so it passes 1. Harmless with none mapped.
    void restart_watchdog(uint32_t after = 0) {
        watchdog_start_ = executed_ + after;
    }

    // --- the transmitter --------------------------------------------------

    /// Give this machine a USART. Call after `configure`, which drops it.
    ///
    /// Returns false and maps nothing if any address is outside the sized
    /// space or the enable bit is not a bit -- same contract as
    /// `map_compare_timer` and for the same reason.
    bool map_usart(const Usart& usart);

    bool has_usart() const { return has_usart_; }

    /// Every byte transmitted, oldest first. Cumulative and never drained:
    /// `webui/api.py`'s `uart_view` reports what is true rather than a delta,
    /// because two browser tabs polling a delta would each consume bytes the
    /// other never saw.
    const std::vector<uint8_t>& usart_output() const { return usart_output_; }

    // --- the two-wire interface -------------------------------------------

    /// Give this machine a TWI. Call after `configure`, which drops it.
    ///
    /// Returns false and maps nothing if any address is outside the sized
    /// space, two are the same, or the vector is outside program memory.
    bool map_twi(const Twi& twi);

    // --- the ports --------------------------------------------------------

    /// Give this machine a port. Call after `configure`, which drops them.
    ///
    /// Returns false and maps nothing if any address is outside the sized
    /// space or two of the three are the same. Mapping a PINx that is mapped
    /// already replaces it, and forgets what was driving it.
    bool map_port(uint16_t pin, uint16_t direction, uint16_t output);

    /// Say which pins of a mapped port are held at a level: for each bit set in
    /// `driven`, its bit of `levels`. A bit clear in `driven` is a pin held at
    /// none, so this is a whole statement of the levels and not an edit. A
    /// voltage from `hold_port` is a statement of its own, and decides a pin
    /// that has both.
    ///
    /// It survives `reset`, unlike the Arm and RISC-V cores' input levels: the
    /// wire is outside the chip, and resetting the chip does not unplug it.
    ///
    /// Returns false if `pin` is not a mapped PINx.
    bool drive_port(uint16_t pin, uint8_t driven, uint8_t levels);

    /// Say which pins of a mapped port are held at a voltage, and which of
    /// those voltages read high and which low. `hold_adc` has what they convert
    /// to. A whole statement that survives `reset`, as `drive_port`'s is, and
    /// neither changes the other: a pin in both is at its voltage.
    ///
    /// Returns false, changing nothing, if `pin` is not a mapped PINx, or a pin
    /// is both high and low, or either without being held.
    bool hold_port(uint16_t pin, uint8_t held, uint8_t high, uint8_t low);

    // --- the EEPROM -------------------------------------------------------

    /// Give this machine `bytes` of erased EEPROM. Call after `configure`,
    /// which drops it.
    ///
    /// Returns false and maps nothing if a register is outside the sized space
    /// or two are the same, the vector is outside program memory, a time is
    /// zero, or `bytes` is not a power of two that EEAR can address.
    bool map_eeprom(const Eeprom& eeprom, uint32_t bytes);

    // --- the SPI ----------------------------------------------------------

    /// Give this machine an SPI. Call after `map_port` has mapped the port
    /// MISO is on, and again after `configure`, which drops both.
    ///
    /// Returns false and maps nothing if any address is outside the sized
    /// space, two of the three registers are the same, `miso_pin` is not a
    /// mapped PINx, the bit is not a bit, or the vector is outside program
    /// memory.
    bool map_spi(const Spi& spi);

    /// Every byte sent, oldest first. Cumulative and never drained, as
    /// `usart_output` is.
    const std::vector<uint8_t>& spi_output() const { return spi_output_; }

    /// Set or clear one bit of an IO register, as `sbi` and `cbi` do.
    ///
    /// Not a read and a write at the call site, because on PINx that is a
    /// different instruction: reading the port and writing it back with one
    /// more bit set would toggle every pin that was high.
    bool write_bit(uint16_t address, uint8_t bit, bool on);

    /// Make the start the ADC's auto trigger asked for and could not have.
    /// False while the selection still has no answer. A power-down puts it off.
    bool start_due_conversion();

    /// Instructions retired. The other cores grew this for a timer; here it is
    /// the only way a test can say how far a program got — and it is the clock
    /// of the watchdog and the EEPROM, so a step spent asleep counts too, in
    /// every mode.
    uint64_t executed() const { return executed_; }
    void note_executed();

    /// The address of the most recent refused access, for the message.
    uint32_t fault_address() const { return fault_address_; }
    bool fault_was_program() const { return fault_was_program_; }
    /// `why` is a peripheral's own words, for an address inside the space.
    void note_fault(uint32_t address, bool program, const std::string& why = "") const {
        fault_address_ = address;
        fault_was_program_ = program;
        refusal_ = why;
    }

    /// Why a peripheral refused the most recent refused access. Empty when the
    /// address was the reason.
    const std::string& refusal() const { return refusal_; }

private:
    /// What every reset of the part does: PC to zero, the IO registers to what
    /// they are on a new machine, SP to the top. Program memory, r0 to r31, SRAM,
    /// the EEPROM and `executed_` are left alone, and so is what is outside the
    /// chip: the bytes the USART and the SPI have sent, the wires on the ports and
    /// the codes on the ADC's pads. An EEPROM write under way goes on, EEPE and
    /// EEPM with it.
    void restart();

    bool write_watchdog(uint8_t value);
    void clock_io();
    void clock_watchdog();
    void reset_twi();
    void reset_usart();
    bool write_twi_control(uint8_t value);
    bool eeprom_busy() const { return executed_ < eeprom_busy_until_; }
    bool eeprom_armed() const { return executed_ < eeprom_armed_until_; }
    void write_eeprom_control(uint8_t value);
    bool write_adc_control(uint8_t value);
    bool write_adc_trigger(uint8_t value);
    bool start_conversion(uint8_t control, uint32_t half_clocks);
    void raise_flags(uint16_t address, uint8_t raised);
    void tick_adc();
    bool adc_awaits_trigger() const;
    void start_by_itself(uint32_t half_clocks);
    const Interrupt* adc_trigger(uint8_t source) const;
    bool adc_trigger_is_up(uint8_t source) const;
    /// False, with the refusal noted, for a source nothing here raises.
    bool can_auto_trigger(uint8_t source) const;
    void refuse_adc(const std::string& why) const;

    /// The level on each of a port's pins, which is what its PINx reads.
    uint8_t pin_levels(const Port& port) const;

    /// Look at a port's pins again, and flag what their edges raise.
    void note_pins(Port& port);

    /// What an INTn's two bits of EICRA say.
    uint8_t mode(const PinInterrupt& interrupt) const;

    /// True while an INTn is in low level mode, and while its pin is low too.
    bool level_mode(const PinInterrupt& interrupt) const;
    bool held_low(const PinInterrupt& interrupt) const;

    /// True for a pin change interrupt whose mask names no pin.
    bool watches_nothing(const PinInterrupt& interrupt) const;

    const Port* find_port(uint16_t pin) const;
    Port* find_port(uint16_t pin);

    std::vector<uint16_t> program_;
    std::vector<uint8_t> data_ = std::vector<uint8_t>(kSmallestData);
    uint32_t pc_ = 0;
    uint64_t executed_ = 0;
    /// Steps the IO clock has run since the part was last reset. The timers and
    /// the ADC count these and not `executed_`, which goes on through a
    /// power-down.
    uint64_t io_clock_ = 0;

    /// Half of a `CompareTimer`: one compare register and its output.
    struct CompareUnit {
        /// What the count is compared with. Different from OCRnx only in the
        /// PWM modes, from a write until the next wrap or top.
        uint8_t compare = 0;
        /// The OCnx register: the level the timer gives the pad.
        bool level = false;

        /// A match, or a strobe standing in for one, by the COMnx bits.
        void match(uint8_t connection, bool rising);
    };

    /// A `CompareTimer`, and what it holds that `data_` does not.
    struct MappedCompareTimer {
        CompareTimer map;
        /// Counting down, in the two phase correct modes.
        bool counting_down = false;
        /// The program has just written the count, which hides the next
        /// compare.
        bool count_written = false;
        CompareUnit a{};
        CompareUnit b{};
    };
    std::vector<MappedCompareTimer> compare_timers_;

    /// Set by a tick or a register write that may have moved a timer's pad.
    /// `note_executed` clears it and looks for the edges that made.
    bool timers_moved_ = false;

    Timer16 timer16_;
    bool has_timer16_ = false;
    /// What timer 1 holds that `data_` does not.
    struct Timer16State {
        uint16_t count = 0;           //< TCNT1
        uint8_t temp = 0;             //< the byte the 16-bit registers share
        bool counting_down = false;
        /// The program has just written the count, and that beats the clock it
        /// lands on.
        bool written = false;
        /// And the count after it matches nothing, a top held in a register
        /// included.
        bool match_blocked = false;
        /// What the count is compared with. Different from OCR1A and OCR1B
        /// only in the PWM modes, from a write until the mode next loads
        /// them: at the wrap, the top or the bottom.
        uint16_t compare_a = 0;
        uint16_t compare_b = 0;
    };
    Timer16State timer16_state_;

    /// The pin interrupts, as they were mapped.
    std::vector<PinInterrupt> pin_interrupts_;

    /// Those and every mapped peripheral's sources, lowest vector first.
    std::vector<Interrupt> interrupts_;

    /// Rebuild `interrupts_` from what is mapped.
    void list_interrupts();
    /// Instructions per tick as the timer's clock select bits stand; zero when
    /// they stop it.
    uint16_t compare_timer_prescaler(const CompareTimer& timer) const;
    /// WGMn2:0, as the datasheet's table numbers the modes.
    uint8_t compare_timer_mode(const CompareTimer& timer) const;
    /// COMnA or COMnB, and zero where the mode leaves the pad to its port.
    uint8_t connection_a(const CompareTimer& timer) const;
    uint8_t connection_b(const CompareTimer& timer) const;
    void load_compares(MappedCompareTimer& mapped) const;
    /// A write of a control or compare register of the timer.
    void write_compare_timer(MappedCompareTimer& mapped, uint16_t address,
                             uint8_t value);
    void tick_compare_timer(MappedCompareTimer& mapped);
    /// `output`, a port's PORTx, with the bits of the pads the 8-bit timers
    /// are driving replaced by the levels they drive.
    uint8_t with_compare_outputs(uint16_t pin, uint8_t output) const;

    bool in_timer16(uint16_t address) const;
    /// Instructions per count of timer 1; zero when its clock is stopped.
    uint16_t timer16_prescaler() const;
    const Waveform& waveform() const;
    /// `output`, a port's PORTx, with the bits of the pads timer 1 is driving
    /// replaced by the levels its count makes.
    uint8_t with_timer16_outputs(uint16_t pin, uint8_t output) const;
    /// One of timer 1's 16-bit registers as `data_` holds it.
    uint16_t timer16_word(uint16_t offset) const;
    /// Put OCR1A and OCR1B in force.
    void load_timer16_compares();
    void write_timer16(uint16_t offset, uint8_t value);
    void tick_timer16();
    /// Whether anything running, or a pin, could ever raise this source. EEPROM
    /// ready has neither a flag nor a clock, and is always true: a write under
    /// way always ends.
    bool can_be_raised(const Interrupt& source) const;

    bool inhibit_ = false;
    bool sleeping_ = false;
    bool io_stopped_ = false;

    Usart usart_;
    bool has_usart_ = false;
    std::vector<uint8_t> usart_output_;

    Twi twi_;
    bool has_twi_ = false;

    std::vector<Port> ports_;

    Eeprom eeprom_;
    /// Empty when no EEPROM is mapped.
    std::vector<uint8_t> cells_;
    /// EEPE reads set before the first of these steps and EEMPE before the
    /// second. Compared with `executed_` when asked, so neither is counted
    /// down.
    uint64_t eeprom_busy_until_ = 0;
    uint64_t eeprom_armed_until_ = 0;

    // A conversion is running exactly while ADSC is set in ADCSRA, so there is
    // no second flag for it here.
    Adc adc_;
    bool has_adc_ = false;
    std::vector<uint16_t> adc_codes_;
    struct AdcPad {
        uint16_t pin = 0;     //< PINx of its port
        uint8_t mask = 0;     //< its bit there, or 0 for a channel with no pad
    };
    std::array<AdcPad, kAdcChannels> adc_pads_{};
    bool adc_warm_ = false;      //< one has started since ADEN was set
    uint16_t adc_sample_ = 0;    //< what the running conversion will give
    uint16_t adc_result_ = 0;    //< what the data register holds
    uint64_t adc_done_at_ = 0;   //< `io_clock_` when the running one ends
    uint32_t adc_due_ = 0;       //< half clocks of an automatic start not made yet
    Watchdog watchdog_;
    bool has_watchdog_ = false;
    uint64_t watchdog_start_ = 0;   //< `executed_` when the time-out began
    uint64_t watchdog_unlocked_ = 0;   //< and when WDCE was last written

    /// The second half of clearing SPIF: SPDR has been loaded or stored.
    void spi_data_accessed();

    Spi spi_;
    bool has_spi_ = false;
    /// The program has loaded SPSR with SPIF set, so its next access to SPDR
    /// clears SPIF.
    bool spi_complete_seen_ = false;
    std::vector<uint8_t> spi_output_;

    // `mutable` because the read path is const and a fault address is a
    // diagnostic rather than state the program can see — the same reasoning
    // core/cortexm0/cpu.h gives for its own.
    mutable uint32_t fault_address_ = 0;
    mutable bool fault_was_program_ = false;
    mutable std::string refusal_;
};

}  // namespace avr

#endif
