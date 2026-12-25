#!/usr/bin/env python3
# OpenHardware - the ATmega328P as two sized address spaces over the AVR core.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Describe an ATmega328P to a `core.avr` CPU.

The third board here and the first that is not Arm, which makes it the one
worth reading against the other two. `webui/boards/rp2040.py` and `samd21.py`
are 400 and 230 lines of memory-mapped registers; this is half that, and almost
none of it is registers. That difference is the architecture and not an
omission -- see "The peripherals this maps, and why only these" below.

## Where these numbers come from

The toolchain's own `iom328p.h`, which is Microchip's, shipped inside
`toolchain-atmelavr@3.70300.220127` and fetched with PlatformIO:

    ~/.platformio/packages/toolchain-atmelavr/avr/include/avr/iom328p.h

Every constant below cites the file and line it was read from, the same shape
`samd21.py` cites its CMSIS headers. There is no research directory for this
part; the header *is* the source, and it is generated from the same device
description the datasheet is.

The board is the **Arduino Uno**, per `webui/boards/catalogue.py`'s `IRREGULAR`
table -- the one board in the catalogue that is not a Seeed XIAO.

## Two spaces, sized rather than mapped

`install(cpu)` calls `configure(program_words, data_bytes)` and then maps the
peripherals below. There is no `add_region`, because there are no
regions: an AVR has exactly two address spaces, both starting at zero, and the
only thing a board chooses is how big each is. A Cortex-M0+ board must place
flash (0x00000000 on a SAMD21, 0x10000000 on an RP2040) because that part is
genuinely a decision; here it is not.

**The data space is one span and not three.** 0x0000-0x001F is the register
file, 0x0020-0x00FF is the IO window, and SRAM starts at `RAMSTART` 0x0100 --
but they are consecutive addresses in one space, and `lds r0, 0x0025` reads
PORTB exactly as `in r0, 0x05` does. Modelling them separately would invent a
boundary the instruction set does not have.

## The peripherals this maps, and why only these

`rp2040.py` and `samd21.py` both spend most of their length on `map_register`
and `map_alias`, and this file has neither. On this part it mostly does not
need them: `DDRB` and `PORTB` are bytes of the data space, so a write to 0x24
stores and a read returns what was stored, which is what the silicon does for
those two registers.

**OH-70 is what that claim buys.** Making all three ports answer for their
pins added nine constants and no mapping at all, because `DDRC`, `PORTC`,
`DDRD` and `PORTD` were already storing correctly -- the sketch that proved it
is quoted beside them. A board on either Arm part would have needed the
registers built first.

**A few peripherals are the exception.** `TCNT0` has to count, or `delay()`
never returns. OH-59 measured that: with the instruction set
complete, a stock Arduino Blink reached `loop()`, drove PB5 high, and then
spun in `micros()` forever. So `core/avr` grew timer 0, and this file is where
the addresses for it are written down. Since OH-449 it follows its own
registers: the prescaler, the mode and the count are what the program wrote.

**USART0 is another**, added by OH-63 for the same reason: a
`Serial.println` sketch wrote into a data register that stored the byte and
told nobody. See `core/avr/cpu.h`'s `CompareTimer` and `Usart` for what each
models and what neither does.

**Timer 2 is the third**, added by OH-436 for `tone()`, which toggles its pin
from this timer's compare interrupt and was silent without it. It and timer 0
are one mechanism in the core. `ASSR`'s external clock, `GTCCR`'s prescaler
reset and `PRR`'s switches for the timers store what is written and do nothing.

**The timers drive their six pads** (OH-449, OH-470, and OH-469 for timer 1's
two). A program that reads `PINx` on a pad `analogWrite` has taken sees it go
high and low, as it does on the part. So does one that has timer 0 or 2 toggle,
clear or set the pad on a match, which timer 1 does not do here yet.
`core/avr/cpu.h`'s `CompareTimer` and `Timer16` say what moves a pad.

**Timer 1 is the fourth**, added by OH-438 for the libraries that own it:
`Servo` moves its pins from this timer's compare interrupt, and `TimerOne`
calls the sketch back from its overflow. It follows its own registers as timer
2 does, and the 16-bit ones go through the byte the datasheet calls TEMP, so a
count read in two halves is one count. Nothing is wired to its capture pin or
its clock pin. `core/avr/cpu.h`'s `Timer16` lists what else it leaves out.

**The three ports are the fifth**, added by OH-435. `PINB`, `PINC` and `PIND`
read the *electrical level on the pins*: a pin driven as an output follows its
`PORTx`, and an input follows whatever is wired to it, or its pull-up. They
used to be stored zeroes, so `digitalRead` answered low about every pin
whatever was on it. `map_port` in `core/avr` answers for them now, and
`drive_gpio` and `hold_volts` below say what is wired to the header.

**A pad the USART, the TWI or the SPI holds is still read from its port.** The
pads in `USART_PINS`, `TWI_PINS` and `SPI_MASTER_OUTPUTS` are `unknown` to
`pin_states` once a peripheral has them, and a program reading `PINx` on one of
those gets the port's answer instead, because the core has no level for them.
`core/avr/cpu.h`'s `Port` lists what else it does not model.

**The TWI is another**, added by OH-442. `Wire` waits for its interrupt
without a timeout, so with none the first `endTransmission()` never returned.
`map_twi` answers as a bus with nothing on it: every address goes
unacknowledged, a scanner finds nothing, and no operation takes any time.
A device to find is a further step.

**The EEPROM is another**, added by OH-441. `EEPROM.read` answered whatever
was last put in `EEDR`, and a second `EEPROM.write` waited forever for `EEPE`
to clear.

**Loading a program here is a new Uno, with an erased EEPROM.** On a real one
the cells outlive an upload, so a sketch that counts its own starts counts up,
and here it always starts from 0xFF. `webui/api.py` builds a new machine for
each load, and cells carried from one load to the next would be an input to the
run that the page does not show. The core does keep them across `reset` and
across another image written into the same machine, as the part does; the page
offers neither for a board.

**The ADC is another**, added by OH-440. `analogRead` sets a start bit and
waits for it to clear, and a stored bit never does, so every sketch that read a
sensor stopped there. `hold_volts` below says what is on `A0` to `A5`, and
`ADC_REFERENCE_VOLTS` which references this board can put a number to. A
conversion against any other is refused where it starts.

**The ADC and the ports look at one pad**, since OH-458, as on the part. A pad
the sketch drives high, or pulls up with nothing on it, converts to 1023, and
5 V held on A0 with `hold_volts` reads high through `digitalRead`. The core
decides which of them the pad is at, because only it has DDRx and PORTx
(`Port` in core/avr/cpu.h lists the order). This module turns volts into codes
and levels, because only it has the volts. `INPUT_HIGH_VOLTS` below says what a
voltage that is neither level reads as.

**The watchdog is another**, added by OH-439. `WDTCSR` was a stored byte, so
`wdt_enable(WDTO_15MS)` followed by `for (;;)` spun forever where the part
restarts. It restarts here now, and `wdt_reset()` holds it off. The program,
SRAM and everything `Serial` printed are still there afterwards. See
`core/avr/cpu.h`'s `Watchdog`.

**A watchdog restart ends as the Uno's bootloader ends it** (OH-452). Optiboot
runs before the sketch, clears `MCUSR` and turns the watchdog off, so the
sketch finds both at zero and cannot tell what restarted it. The image that
`boards.txt` names for the Uno, in ArduinoCore-avr 1.8.8, passes the cause on
in no register. `install` asks the core for that with `bootloader_clears`.

Optiboot itself is not here, because it is GPL and this tree is MIT. Running
it over the same restart (`tests/avr/test_optiboot_start.py`) shows what is
left out: r1, r24, r25, r30, r31 and SREG hold what its code left in them, SP
is 0x08FD and not 0x08FF, and four bytes of its stack stay at 0x08FC. So a
value a program keeps in those five registers or those four bytes outlives a
restart here and not on an Uno. The second it waits for an upload after the
reset button is left out as well.

A chip programmed without a bootloader differs: there `WDRF` reads set and
the watchdog is still running at its shortest time-out. For that part, map the
watchdog again after `install`, without `bootloader_clears`.

**The SPI is another**, added by OH-443, because `SPI.transfer` waits for a
flag nothing set and so never returned. It is a master with nothing on the
bus: `spi_output` below is every byte sent, and the byte that comes back is
0xFF or 0x00 by the level on pin 12. `core/avr/cpu.h`'s `Spi` lists what it
does not model: a slave, the time a byte takes and the mode fault among them.

**The pin interrupts are the last**, added by OH-446. `attachInterrupt` stored
its handler and its mode, and then nothing called the handler. INT0, INT1 and
the three pin change interrupts now watch the ports' pins; `core/avr/cpu.h`'s
`PinInterrupt` says what raises each and what is not modelled.

## What is deliberately absent

A clock from the T0 or T1 pin, USART reception and the analog comparator, so the
ADC's auto trigger refuses it. Same growth rule the other two boards keep: a
peripheral is added when a real image needs it and not before -- timer 0 is here
because a real image spun forever without it, and USART0's transmitter is here
because a real image printed into a register nothing read.

Reception is absent on purpose rather than by omission: nothing is wired to
the other end, so `Serial.available()` answering false forever is the truth
and not a gap.

**`sleep` works in idle mode and in power-down.** Power-down stops the timers
and the ADC, and so `millis()`. A sleep that nothing here could end is refused
at the instruction. In idle that is with no interrupt already due and none that
a watched pin or anything running could raise, or interrupts off altogether,
with the watchdog not set to restart the part. In power-down it is with the
watchdog off, or set only to interrupt with interrupts off: a pin interrupt ends
one sooner, but does not count towards this, though on the part it alone is
enough. Timer 1's capture interrupt counts only in the modes ICR1 is the top of,
because nothing drives the capture pin. Every other mode is refused, though on
the part timer 2 can run on and end power-save and extended standby, and the
watchdog or a pin interrupt can end them all.

**A power-down does not cut serial output off here** (OH-555). The transmitter
finishes a byte before the next instruction, so a sketch that sleeps without
`Serial.flush()` still prints its whole line. On the part the USART runs from
the IO clock, which power-down stops: the byte then on the wire can be garbled,
and those still queued wait for a wake, or are lost to a watchdog reset. That
is reasoned from the datasheet's sleep mode table, not measured on a part.

Here the rule bites differently, because a missing peripheral on this core
does not fault -- it reads zero, or whatever the program stored there. A
program that waits on such a register waits for ever.
"""

from __future__ import annotations

import sys
import typing

#: Flash, from `iom328p.h:889`:
#:
#:     #define FLASHEND     0x7FFF
#:
#: The last **byte** address, so 32 KB, so 16,384 sixteen-bit words. The core
#: is configured in words because that is what the program counter counts.
FLASH_BYTES = 0x8000
PROGRAM_WORDS = FLASH_BYTES // 2

#: The data space, from `iom328p.h:883-884`:
#:
#:     #define RAMSTART     (0x100)
#:     #define RAMEND       0x8FF     /* Last On-Chip SRAM Location */
#:
#: `RAMEND` is the last address in the whole data space, not the last address
#: of SRAM alone -- the register file and the IO window are below `RAMSTART`
#: and are part of the same space. So the size is `RAMEND + 1`, which is 2,304
#: bytes: 32 registers, 64 IO registers, 160 extended IO registers, and 2 KB of
#: SRAM.
RAMSTART = 0x0100
RAMEND = 0x08FF
DATA_BYTES = RAMEND + 1

#: Where SP comes up. Not configured here -- `core/avr/cpu.cc`'s `restart()`
#: derives it from the size above -- but named because a bare-metal image built
#: with `-nostartfiles` never writes SP itself, so this is the value the first
#: `push` uses and a test asserts it.
STACK_TOP = RAMEND

#: The three ports and their nine registers, as **data** addresses. From
#: `iom328p.h:54,64,74`, `:84,93,102` and `:111,121,131`:
#:
#:     #define PINB  _SFR_IO8(0x03)    #define PINC  _SFR_IO8(0x06)
#:     #define DDRB  _SFR_IO8(0x04)    #define DDRC  _SFR_IO8(0x07)
#:     #define PORTB _SFR_IO8(0x05)    #define PORTC _SFR_IO8(0x08)
#:
#:     #define PIND  _SFR_IO8(0x09)
#:     #define DDRD  _SFR_IO8(0x0A)
#:     #define PORTD _SFR_IO8(0x0B)
#:
#: `_SFR_IO8(x)` is `x + 0x20` in the data space, so an `in`/`out` instruction
#: uses the small number and everything else uses the one below. **That +0x20
#: is the likeliest off-by-something in an AVR model**, which is why both forms
#: are written out here rather than one being derived at the call site.
#:
#: **Nine registers and not one line of new mapping**, which is the whole
#: shape of OH-70 and worth reading beside `samd21.py`'s twenty-seven. A
#: sketch driving pin 7, pin 3 and A0 was built and run before any of this was
#: written (2026-08-26, 1,766 bytes, 200,000 instructions, no fault) and it
#: left `DDRD` at 0b10001000 and `DDRC` at 0b00000001 -- correct, because on
#: this part they were already bytes of the data space that store what is
#: written to them. The gap OH-70 closed was a label table, not a peripheral.
#: That holds for the six the sketch writes. The three it reads, `PIN{B,C,D}`,
#: needed a peripheral, which OH-435 added.
PINB_IO, PINB = 0x03, 0x23
DDRB_IO, DDRB = 0x04, 0x24
PORTB_IO, PORTB = 0x05, 0x25

PINC_IO, PINC = 0x06, 0x26
DDRC_IO, DDRC = 0x07, 0x27
PORTC_IO, PORTC = 0x08, 0x28

PIND_IO, PIND = 0x09, 0x29
DDRD_IO, DDRD = 0x0A, 0x2A
PORTD_IO, PORTD = 0x0B, 0x2B

#: Port letter -> its input, direction and output registers, in that order.
#:
#: **The letter is the key rather than an index**, unlike `samd21.py`'s
#: `PORTA`/`PORTB` integers, and the difference is that this part's ports are
#: not evenly spaced -- `webui/boards/samd21.py` computes a group base with
#: arithmetic and this cannot. Keying by the letter the datasheet uses also
#: makes `PIN_NAMES` a one-line derivation and a `HEADER` row read as its own
#: documentation: `("D", 7)` is PD7 and needs no lookup to check.
#:
PORTS: dict[str, tuple[int, int, int]] = {
    "B": (PINB, DDRB, PORTB),
    "C": (PINC, DDRC, PORTC),
    "D": (PIND, DDRD, PORTD),
}

#: Timer 0, as **data** addresses. From `iom328p.h:141,221,229,237,438`:
#:
#:     #define TIFR0  _SFR_IO8(0x15)
#:     #define TCCR0A _SFR_IO8(0x24)
#:     #define TCCR0B _SFR_IO8(0x25)
#:     #define TCNT0  _SFR_IO8(0x26)
#:     #define TIMSK0 _SFR_MEM8(0x6E)
#:
#: **Read that list twice.** Four of them are `_SFR_IO8`, which adds 0x20, and
#: `TIMSK0` is `_SFR_MEM8`, which does not -- so TIMSK0 is 0x6E in the data
#: space and TIFR0 is 0x35 rather than 0x15. The two registers hold the same
#: bit number for the same event, which makes the asymmetry easy to smooth
#: over: TOV0 is bit 0 of TIFR0 and TOIE0 is bit 0 of TIMSK0.
TIFR0_IO, TIFR0 = 0x15, 0x35
TCCR0A_IO, TCCR0A = 0x24, 0x44
TCCR0B_IO, TCCR0B = 0x25, 0x45
TCNT0_IO, TCNT0 = 0x26, 0x46
TIMSK0 = 0x6E

#: Timer 0's two compare registers, as **data** addresses. From
#: `iom328p.h:247,257`: `#define OCR0A _SFR_IO8(0x27)` and
#: `#define OCR0B _SFR_IO8(0x28)`.
OCR0A_IO, OCR0A = 0x27, 0x47
OCR0B_IO, OCR0B = 0x28, 0x48

#: The waveform mode is `WGM02:WGM01:WGM00`, and its top bit is in the other
#: register: `WGM00 0` and `WGM01 1` in TCCR0A (`iom328p.h:222-223`), `WGM02 3`
#: in TCCR0B (233). The clock select is TCCR0B's low three bits (230-232).
WGM0_LOW_MASK = 0b11
WGM02 = 3
CS0_MASK = 0b111

#: Clock cycles per tick of TCNT0 for each value of `CS02:CS00`, 0 where the
#: timer is stopped. From the datasheet's clock select table for timer 0. Six
#: and seven clock it from the T0 pin, which nothing here drives.
#:
#: Used as retired instructions, on the approximation `INSTRUCTIONS_PER_TICK`
#: below states.
TIMER0_PRESCALERS = (0, 1, 8, 64, 256, 1024, 0, 0)

#: Two more ways to stop timer 0. `PRR _SFR_MEM8(0x64)` with `PRTIM0 5`
#: (`iom328p.h:370,375`) shuts it down. `GTCCR _SFR_IO8(0x23)` with `TSM 7` and
#: `PSRSYNC 0` (216-219) holds its prescaler in reset.
PRR, PRTIM0 = 0x64, 5
GTCCR_IO, GTCCR = 0x23, 0x43
PRESCALER_HELD = (1 << 7) | (1 << 0)

#: The other two timers' control register A, for `TIMER_PINS` below, which
#: reads them to find out whether a compare output has taken a pad away from
#: its port. The rest of each timer follows.
#:
#: `#define TCCR1A _SFR_MEM8(0x80)` at `iom328p.h:516` and
#: `#define TCCR2A _SFR_MEM8(0xB0)` at 625. **Both are `_SFR_MEM8`, so the
#: number in the header is already the data-space address** -- unlike
#: `TCCR0A`, which is `_SFR_IO8(0x24)` and therefore 0x44. That is the same
#: 0x20 trap `TIFR0` records above, in the other direction.
TCCR1A = 0x80
TCCR2A = 0xB0

#: The rest of timer 1, as **data** addresses. From
#: `iom328p.h:146,443,524,537,559,581,603`:
#:
#:     #define TIFR1  _SFR_IO8(0x16)
#:     #define TIMSK1 _SFR_MEM8(0x6F)
#:     #define TCCR1B _SFR_MEM8(0x81)
#:     #define TCNT1  _SFR_MEM16(0x84)
#:     #define ICR1   _SFR_MEM16(0x86)
#:     #define OCR1A  _SFR_MEM16(0x88)
#:     #define OCR1B  _SFR_MEM16(0x8A)
#:
#: `TIFR1` is the only one that takes the 0x20. The last four are 16 bits, low
#: byte first, and the address is the low byte's.
TIFR1_IO, TIFR1 = 0x16, 0x36
TIMSK1 = 0x6F
TCCR1B = 0x81
TCNT1 = 0x84
ICR1 = 0x86
OCR1A = 0x88
OCR1B = 0x8A

#: Bit numbers within those, from `iom328p.h:147-150` and 528. The flags have
#: the same numbers as their enables in TIMSK1, at 444-447.
TOV1 = 0
OCF1A = 1
OCF1B = 2
ICF1 = 5
WGM12 = 3    #: in TCCR1B; alone, it is CTC up to OCR1A

#: The rest of timer 2, as **data** addresses. From
#: `iom328p.h:152,449,633,641,651,661`:
#:
#:     #define TIFR2  _SFR_IO8(0x17)
#:     #define TIMSK2 _SFR_MEM8(0x70)
#:     #define TCCR2B _SFR_MEM8(0xB1)
#:     #define TCNT2  _SFR_MEM8(0xB2)
#:     #define OCR2A  _SFR_MEM8(0xB3)
#:     #define OCR2B  _SFR_MEM8(0xB4)
#:
#: `TIFR2` is the only one that takes the 0x20.
TIFR2_IO, TIFR2 = 0x17, 0x37
TIMSK2 = 0x70
TCCR2B = 0xB1
TCNT2 = 0xB2
OCR2A = 0xB3
OCR2B = 0xB4

#: Clock cycles per tick of TCNT2 for each value of `CS22:CS20`, 0 where the
#: timer is stopped. From the datasheet's clock select table for timer 2, and
#: `Tone.cpp` picks from the same list. **Not timer 0's list**, which has no 32
#: or 128 and takes an external clock at 6 and 7.
TIMER2_PRESCALERS = (0, 1, 8, 32, 64, 128, 256, 1024)

#: The two `COMnx1:COMnx0` bits of one compare output, as a mask.
#:
#: `00` leaves the pin to its port, `10` and `11` give it to the timer, and
#: what `01` does depends on the waveform mode: see `COM_01_PORT_MODES`.
#:
#: The same two pairs of bit numbers in all three timers -- `COM0B0 4`,
#: `COM0B1 5`, `COM0A0 6`, `COM0A1 7` at `iom328p.h:224-227`, repeated exactly
#: at 519-522 for timer 1 and 628-631 for timer 2.
COM_B_MASK = (1 << 4) | (1 << 5)
COM_A_MASK = (1 << 6) | (1 << 7)

#: `COMnx0` alone, for both channels: what `COMnx1:COMnx0 = 01` leaves set.
COM_01 = (1 << 4) | (1 << 6)

#: `#define TOV0 0` at `iom328p.h:142` and `#define TOIE0 0` at 439. The same
#: number in both registers, as every event of the three timers is.
TOV0 = TOIE0 = 0

#: `#define TIMER0_OVF_vect _VECTOR(16)` at `iom328p.h:848`.
#:
#: A part with more than 8 KB of flash uses four-byte vectors -- a `jmp`, not
#: an `rjmp` -- so vector 16 is at byte 64 and **word 32**. Confirmed against a
#: real image rather than derived: `avr-objdump` on an Arduino sketch shows
#: `40: 0c 94 98 00  jmp 0x130  ; <__vector_16>`.
TIMER0_OVF_VECTOR_NUMBER = 16
VECTOR_WORDS = 2
TIMER0_OVF_VECTOR = TIMER0_OVF_VECTOR_NUMBER * VECTOR_WORDS

#: `TIMER0_COMPA_vect _VECTOR(14)` and `TIMER0_COMPB_vect _VECTOR(15)` at
#: `iom328p.h:842,845`.
TIMER0_COMPA_VECTOR = 14 * VECTOR_WORDS
TIMER0_COMPB_VECTOR = 15 * VECTOR_WORDS

#: `TIMER2_COMPA_vect _VECTOR(7)`, `TIMER2_COMPB_vect _VECTOR(8)` and
#: `TIMER2_OVF_vect _VECTOR(9)` at `iom328p.h:821,824,827`. All three are below
#: timer 0's, so when both timers are pending timer 2 is served first.
TIMER2_COMPA_VECTOR = 7 * VECTOR_WORDS
TIMER2_COMPB_VECTOR = 8 * VECTOR_WORDS
TIMER2_OVF_VECTOR = 9 * VECTOR_WORDS

#: `TIMER1_CAPT_vect _VECTOR(10)`, `TIMER1_COMPA_vect _VECTOR(11)`,
#: `TIMER1_COMPB_vect _VECTOR(12)` and `TIMER1_OVF_vect _VECTOR(13)` at
#: `iom328p.h:830,833,836,839`. Between timer 2's and timer 0's.
TIMER1_CAPT_VECTOR = 10 * VECTOR_WORDS
TIMER1_COMPA_VECTOR = 11 * VECTOR_WORDS
TIMER1_COMPB_VECTOR = 12 * VECTOR_WORDS
TIMER1_OVF_VECTOR = 13 * VECTOR_WORDS

#: The pin interrupts' registers, as **data** addresses. From
#: `iom328p.h:157,162,166,398,403,409,419,428`:
#:
#:     #define PCIFR  _SFR_IO8(0x1B)
#:     #define EIFR   _SFR_IO8(0x1C)
#:     #define EIMSK  _SFR_IO8(0x1D)
#:     #define PCICR  _SFR_MEM8(0x68)
#:     #define EICRA  _SFR_MEM8(0x69)
#:     #define PCMSK0 _SFR_MEM8(0x6B)
#:     #define PCMSK1 _SFR_MEM8(0x6C)
#:     #define PCMSK2 _SFR_MEM8(0x6D)
#:
#: Timer 0's split again: the first three take the +0x20 and the rest do not.
PCIFR_IO, PCIFR = 0x1B, 0x3B
EIFR_IO, EIFR = 0x1C, 0x3C
EIMSK_IO, EIMSK = 0x1D, 0x3D
PCICR = 0x68
EICRA = 0x69
PCMSK0 = 0x6B
PCMSK1 = 0x6C
PCMSK2 = 0x6D

#: Each external interrupt: its bit, its vector, and its port and pin.
#:
#: The bit is `INTF0 0` and `INTF1 1` at `iom328p.h:163-164` and the same two
#: numbers for `INT0` and `INT1` at 167-168. The core finds each one's mode in
#: EICRA at twice its bit: `ISC00 0` and `ISC10 2` at 404-407. The vectors are
#: `_VECTOR(1)` and `_VECTOR(2)` at 803 and 806. The pins are PD2 and PD3, which
#: the header prints as 2 and 3: `digitalPinToInterrupt` in
#: `variants/standard/pins_arduino.h`.
EXTERNAL_INTERRUPTS = (
    (0, 1 * VECTOR_WORDS, "D", 2),
    (1, 2 * VECTOR_WORDS, "D", 3),
)

#: Each pin change interrupt: its bit, its vector, its port, its mask and the
#: last bit that mask has.
#:
#: `PCIF0 0` to `PCIF2 2` at `iom328p.h:158-160`, the same numbers for `PCIE0`
#: to `PCIE2` at 399-401, and `_VECTOR(3)` to `_VECTOR(5)` at 809-815. PCINT0-7
#: are port B, PCINT8-14 port C and PCINT16-23 port D:
#: `digitalPinToPCMSK` in `pins_arduino.h`. Bit 7 of PCMSK1 is reserved and
#: reads zero: the ATmega328P datasheet, DS40002061B section 13.2.7.
PIN_CHANGE_INTERRUPTS = (
    (0, 3 * VECTOR_WORDS, "B", PCMSK0, 7),
    (1, 4 * VECTOR_WORDS, "C", PCMSK1, 6),
    (2, 5 * VECTOR_WORDS, "D", PCMSK2, 7),
)

#: How many retired instructions make one tick of TCNT0 in an Arduino sketch.
#:
#: **A stated approximation, and not a measurement** -- the same one
#: `webui/boards/rp2040.py` makes for its TIMER, and it is worth reading that
#: file's paragraph beside this one. Arduino's `init()` sets timer 0's
#: prescaler to 64 (`sbi(TCCR0B, CS01); sbi(TCCR0B, CS00);`), so on the silicon
#: TCNT0 advances once per 64 clock cycles. This core models no cycle costs at
#: all, so 64 is exactly right only if every AVR instruction took one cycle --
#: which it does not: loads, stores and taken branches take two or three.
#:
#: So virtual time here runs somewhere around 1.5x slow against a real Uno, and
#: **this model does not claim cycle accuracy**. What it does guarantee is what
#: a busy-wait needs: time that is monotonic, deterministic, and an integer.
#:
#: This is the prescaler `init()` chooses and not a rule about the timer: a
#: sketch that sets another gets the one it set, from `TIMER0_PRESCALERS`.
INSTRUCTIONS_PER_TICK = 64

#: USART0, as **data** addresses. From `iom328p.h:737,747,757,771,781,787`:
#:
#:     #define UCSR0A _SFR_MEM8(0xC0)
#:     #define UCSR0B _SFR_MEM8(0xC1)
#:     #define UCSR0C _SFR_MEM8(0xC2)
#:     #define UBRR0L _SFR_MEM8(0xC4)
#:     #define UBRR0H _SFR_MEM8(0xC5)
#:     #define UDR0   _SFR_MEM8(0xC6)
#:
#: All six are `_SFR_MEM8`, so none of them takes the +0x20 that PORTB and the
#: timer registers do. That is the opposite trap to timer 0's, where four of
#: five were `_SFR_IO8` and one was not.
UCSR0A = 0xC0
UCSR0B = 0xC1
UCSR0C = 0xC2
UBRR0L = 0xC4
UBRR0H = 0xC5
UDR0 = 0xC6

#: Bit numbers within those, from `iom328p.h:739,743,744,751,752`.
U2X0 = 1     #: double-speed; halves the divisor, so it changes the baud rate
UDRE0 = 5    #: data register empty -- what Arduino's fast path tests
TXC0 = 6     #: transmit complete -- what `flush()` waits for
TXEN0 = 3    #: transmitter enable, in UCSR0B
RXEN0 = 4    #: receiver enable, in UCSR0B; see `USART_PINS`, not `map_usart`

#: The bits of UCSR0A that always read set here, and the reason this board can
#: print at all.
#:
#: **Measured 2026-08-26.** `HardwareSerial::write` has two paths. If the ring
#: buffer is empty and UDRE0 is set it writes the byte straight to UDR0 and
#: returns; otherwise it queues the byte and enables the USART_UDRE interrupt to
#: drain it. With UDRE0 reading clear, a `Serial.println` sketch took the second
#: path, set UDRIE0, and waited forever for an interrupt this core does not
#: raise -- UCSR0B read 0xB8 and nothing was ever transmitted.
#:
#: TXC0 is here for `flush()`, which spins until transmission completes.
#:
#: Both are true of a transmitter whose byte is gone before the next
#: instruction, which is what this models. See `core/avr/cpu.h`'s `Usart`.
USART_READY = (1 << UDRE0) | (1 << TXC0)

#: The TWI, as **data** addresses. From `iom328p.h:690,699,709,719`:
#:
#:     #define TWSR _SFR_MEM8(0xB9)
#:     #define TWAR _SFR_MEM8(0xBA)
#:     #define TWDR _SFR_MEM8(0xBB)
#:     #define TWCR _SFR_MEM8(0xBC)
#:
#: `TWBR`, at 0xB8, and `TWAMR`, at 0xBD, are not here because they need no
#: mapping: they are bytes that store what is written, and the bus takes no
#: time for the one to set.
TWSR = 0xB9
TWAR = 0xBA
TWDR = 0xBB
TWCR = 0xBC

#: `#define TWEN 2` at `iom328p.h:721`: the TWI has the two pads of `TWI_PINS`.
TWEN = 2

#: `#define TWI_vect _VECTOR(24)` at `iom328p.h:872`.
TWI_VECTOR_NUMBER = 24
TWI_VECTOR = TWI_VECTOR_NUMBER * VECTOR_WORDS

#: The EEPROM's registers, as **data** addresses. From
#: `iom328p.h:180,188,200,210`:
#:
#:     #define EECR  _SFR_IO8(0x1F)
#:     #define EEDR  _SFR_IO8(0x20)
#:     #define EEARL _SFR_IO8(0x21)
#:     #define EEARH _SFR_IO8(0x22)
#:
#: All four are `_SFR_IO8`, so all four take the +0x20.
EECR_IO, EECR = 0x1F, 0x3F
EEDR_IO, EEDR = 0x20, 0x40
EEARL_IO, EEARL = 0x21, 0x41
EEARH_IO, EEARH = 0x22, 0x42

#: 1 KB, from `#define E2END 0x3FF` at `iom328p.h:887`.
EEPROM_BYTES = 0x0400

#: `#define EE_READY_vect _VECTOR(22)` at `iom328p.h:866`.
EE_READY_VECTOR = 22 * VECTOR_WORDS

#: The ADC, as **data** addresses. From `iom328p.h:459,479,495`:
#:
#:     #define ADCL   _SFR_MEM8(0x78)
#:     #define ADCSRA _SFR_MEM8(0x7A)
#:     #define ADMUX  _SFR_MEM8(0x7C)
#:
#: ADCH is 0x79, the byte after ADCL, and ADCSRB is 0x7B, the byte after
#: ADCSRA (`iom328p.h:489`). All `_SFR_MEM8`, so no +0x20.
ADCL = 0x78
ADCSRA = 0x7A
ADCSRB = 0x7B
ADMUX = 0x7C

#: `#define ADC_vect _VECTOR(21)` at `iom328p.h:863`, so word 42.
ADC_VECTOR = 21 * VECTOR_WORDS

#: The internal reference, typical. ATmega328P datasheet 7810D, section 28.9:
#: it is 1.0 to 1.2 V on a real part.
ADC_INTERNAL_VOLTS = 1.1

#: The watchdog, as **data** addresses. From `iom328p.h:328,353`:
#:
#:     #define MCUSR  _SFR_IO8(0x34)
#:     #define WDTCSR _SFR_MEM8(0x60)
#:
#: One takes the +0x20 and the other does not, as with timer 0.
MCUSR_IO, MCUSR = 0x34, 0x54
WDTCSR = 0x60

#: `#define WDT_vect _VECTOR(6)` at `iom328p.h:818`.
WDT_VECTOR_NUMBER = 6
WDT_VECTOR = WDT_VECTOR_NUMBER * VECTOR_WORDS

#: The SPI, as **data** addresses. From `iom328p.h:287,297,302`:
#:
#:     #define SPCR _SFR_IO8(0x2C)
#:     #define SPSR _SFR_IO8(0x2D)
#:     #define SPDR _SFR_IO8(0x2E)
#:
#: All three are `_SFR_IO8`, so all three take the +0x20 the USART's do not.
SPCR_IO, SPCR = 0x2C, 0x4C
SPSR_IO, SPSR = 0x2D, 0x4D
SPDR_IO, SPDR = 0x2E, 0x4E

#: Bit numbers within SPCR, from `iom328p.h:292,294`.
MSTR = 4    #: master, and clear for a slave
SPE = 6     #: SPI enable

#: `#define SPI_STC_vect _VECTOR(17)` at `iom328p.h:851`.
SPI_VECTOR_NUMBER = 17
SPI_VECTOR = SPI_VECTOR_NUMBER * VECTOR_WORDS

#: The Uno's crystal. A fact about the BOARD, not the chip -- an ATmega328P
#: runs from 1 MHz internal by default and the Uno puts a 16 MHz crystal beside
#: it. Named because `baud_rate` divides by it.
F_CPU_HZ = 16_000_000

#: How long an EEPROM write takes, in retired instructions: 3.4 ms to erase and
#: write a cell and 1.8 ms to do either alone, from Table 7-1 of the ATmega328P
#: datasheet, 7810D-AVR-01/15.
#:
#: One instruction is taken as one clock, as `INSTRUCTIONS_PER_TICK` takes it,
#: so `millis()` sees the write last as long as it should.
EEPROM_WRITE_STEPS = F_CPU_HZ * 34 // 10_000
EEPROM_SPLIT_STEPS = F_CPU_HZ * 18 // 10_000

#: The watchdog's shortest time-out, `WDTO_15MS`, in instructions: 256,000.
#:
#: 2,048 cycles of its own 128 kHz oscillator, from the datasheet's table of
#: watchdog prescalers (Atmel 7810D, Table 10-3), which is 16 ms. As a
#: number of clocks at `F_CPU_HZ`, counting an instruction as a clock the way
#: `INSTRUCTIONS_PER_TICK` does, so `delay()` and the watchdog agree.
WATCHDOG_INSTRUCTIONS = 2048 * F_CPU_HZ // 128_000

#: The Uno's user LED. From Arduino's own variant file,
#: `framework-arduino-avr/variants/standard/pins_arduino.h:54`, which defines
#: `LED_BUILTIN` as 13, and its pinout comment at line 99: `PB5 (D 13)`.
#:
#: A fact about the board rather than the chip, kept here because the blink
#: test needs a pin and an arbitrary one would prove less.
LED_PIN = 5

#: The component on the board that the `13` pin lights, as Arduino's own board
#: file names it, mapped to the header label that drives it.
#:
#: **Traced rather than known** (OH-169), because an Uno carries four LEDs and
#: three of them are not the user's: `ON` is power, `RX` and `TX` are the
#: serial bridge. Lighting the wrong one would be a picture that lies while
#: reporting success. From `third_party/arduino-uno/UNO-TH_Rev3e.brd`:
#:
#:   `ZU4` pad 19    the ATmega328P's PB5, which is digital 13
#:     -> net `SCK`, also reaching `ICSP.3`, `IOH.6` and a test point that the
#:        file itself names `TP_13`
#:     -> `U5` pad 5, the LMV358's input: Arduino buffers this pin so the LED
#:        does not load it, which is why the trace is five hops and not one
#:   `U5` pads 6 and 7
#:     -> net `L13`, and a test point named `TP_LCMD`
#:     -> `RN2` pad 8, a resistor network
#:   `RN2` pad 1
#:     -> net `N$1` -> `L` pad A, the LED's anode. `L` pad C is on `GND`.
#:
#: Two of those net names, `L13` and `TP_13`, state the pin number in the
#: vendor's own file, so this is a reading and not a recollection.
#:
#: A board with no entry here draws no LED and says nothing, which is
#: twenty-five of the twenty-six on the day this was written -- see the
#: ticket for which boards lack a modelled LED and which lack a traced one.
LED_PARTS = {"L": "13"}

#: Header label -> the port letter and bit behind it.
#:
#: **From Arduino's own tables**, not from a pinout picture:
#: `framework-arduino-avr/variants/standard/pins_arduino.h:150-194`, where
#: `digital_pin_to_port_PGM` gives `PD` for digital 0-7, `PB` for 8-13 and `PC`
#: for 14-19, and `digital_pin_to_bit_mask_PGM` gives `_BV(0)` upwards within
#: each. The labels are the ones `webui/boards/Arduino Uno.json` carries --
#: bare numbers, because that is what the silkscreen says, and `A0`-`A5` and
#: `SDA`/`SCL` because that is what it says there too.
#:
#: **`SDA` and `SCL` are `A4` and `A5`**, not extra pins. `pins_arduino.h:48-51`
#: makes them digital 18 and 19, which is PC4 and PC5, and the R3 header simply
#: brings the same two pads out a second time beside `AREF`. Two labels, one
#: piece of silicon each, and a sketch driving `A4` moves both rows of the
#: picture -- which is the truth about the board rather than a duplication bug.
#:
#: **Twenty-two of thirty-two pads, and the other ten are the point.** `AREF`,
#: `NC`, `IOREF`, `3V3`, `5V`, `VIN` and three `GND`s are no port pin, and
#: `RESET` is one this module does not number, so there is no level of theirs
#: for this module to read; they are absent here and `webui.api.pin_view`
#: reports them `unknown` -- a sentence about this board, where `low` would be
#: a sentence about the program.
#:
#: Not a port pin does not mean no pin. In Arduino's own board file and
#: schematic, `UNO-TH_Rev3e.brd` and `.sch`, the ATmega is ZU4: `AREF` is on
#: the net of its AREF pin, `RESET` on its RESET pin's, `5V` and `IOREF` on its
#: VCC pin's, and the `GND`s on its GND and AGND pins'. Only `NC`, `3V3` and
#: `VIN` reach no pin of it, as the board file's `pindefs.derivation` also
#: records.
#:
#: That RESET pin is ZU4's pad 1 in the board file, the package's pin 1,
#: which the pinout comment in the same `pins_arduino.h`, at line 90, draws as
#: `PC6`. The two tables above give port C bits 0 to 5 only, as digital 14 to
#: 19, so no row here numbers PC6.
#:
#: `13` is the one that matters most: it is `LED_BUILTIN`, it is PB5, and it is
#: what a stock Blink drives.
HEADER: dict[str, tuple[str, int]] = {
    "0": ("D", 0),    # RX -- see USART_PINS
    "1": ("D", 1),    # TX -- see USART_PINS
    "2": ("D", 2),
    "3": ("D", 3),
    "4": ("D", 4),
    "5": ("D", 5),
    "6": ("D", 6),
    "7": ("D", 7),
    "8": ("B", 0),
    "9": ("B", 1),
    "10": ("B", 2),
    "11": ("B", 3),
    "12": ("B", 4),
    "13": ("B", LED_PIN),
    "A0": ("C", 0),
    "A1": ("C", 1),
    "A2": ("C", 2),
    "A3": ("C", 3),
    "A4": ("C", 4),
    "A5": ("C", 5),
    "SDA": ("C", 4),  # the same pad as A4
    "SCL": ("C", 5),  # the same pad as A5
}

#: The same table read the other way: label -> the pin as the datasheet spells
#: it, `13` -> `PB5`. Derived from `HEADER` so the two cannot disagree.
#:
#: One digit and not two, unlike the SAMD21's: `iom328p.h` writes `PB5`, and
#: matching each part's own spelling matters more than matching each other.
PIN_NAMES: dict[str, str] = {
    label: f"P{port}{bit}" for label, (port, bit) in HEADER.items()
}

#: What a pin of this part can actually drive, so that a circuit can be solved.
#:
#: **Read out of the PDFs on 2026-08-27, not recalled.** `webui/api.py` sends
#: this to the page beside the pad map and `webui/static/circuit.js` builds a
#: netlist from it; a board that does not publish one gets no circuit and the
#: panel says so rather than showing a part lighting for reasons nobody can
#: state.
#:
#: **Every resistance here is an UPPER bound, and that is the whole design.**
#: Each is derived from a *guaranteed* corner of the datasheet -- the worst
#: output voltage at the stated test current -- so the real output resistance
#: is at most this, so the current computed through it is at LEAST what the
#: page reports. A lower bound over a rating is a fact; a lower bound under one
#: says nothing. That is why `circuit.js` may warn and may never reassure.
#:
#: `volts` is a fact about the BOARD and the rest are facts about the chip.
#: They are together because the Arduino Uno is the only ATmega328P board here
#: and splitting them would be a second file to keep in step for no reader's
#: benefit -- but the day a 3.3 V ATmega328P board arrives, `volts` is the
#: field that moves and the two 3 V rows quoted below are what it moves to.
SUPPLY: dict[str, object] = {
    "chip": "ATmega328P",
    "volts": 5.0,
    "source_ohms": 40.0,
    "sink_ohms": 45.0,
    "rated_amps": 0.020,
    "absolute_amps": 0.040,
    "cited": {
        "volts": (
            "Arduino's own tech specs for the UNO R3, `I/O Voltage: 5V` under "
            "`Power` -- `content/hardware/uno/boards/uno-rev3/tech-specs.yml` in "
            "`arduino/docs-content`, read 2026-10-09 at commit dab66ec, the "
            "last to touch it; first read 2026-08-27 at "
            "`content/hardware/02.uno/...`, a path the repository no longer has. "
            "A fact about the board rather than the chip, which runs from "
            "1.8 V to 5.5 V"
        ),
        "source_ohms": (
            "derived: (5.0 - 4.2) / 0.020. ATmega48A/PA/88A/PA/168A/PA/328/P "
            "datasheet DS40002061B (Microchip, 2020), Table 30-1 on page 323: "
            "VOH, Output High Voltage except RESET pin, min 4.2 V at "
            "IOH = -20 mA, VCC = 5 V, TA = 85 C. A MINIMUM output voltage is a "
            "MAXIMUM resistance. The 3 V row of the same table is "
            "IOH = -10 mA, VOH min 2.3 V -> 70 ohm"
        ),
        "sink_ohms": (
            "derived: 0.9 / 0.020. Same datasheet, Table 30-1 on page 322: "
            "VOL, Output Low Voltage except RESET pin, max 0.9 V at "
            "IOL = 20 mA, VCC = 5 V, TA = 85 C. The 3 V row is IOL = 10 mA, "
            "VOL max 0.6 V -> 60 ohm"
        ),
        "rated_amps": (
            "Arduino's tech specs again, `DC Current per I/O Pin: 20 mA`. It "
            "agrees with the datasheet's own test condition -- notes 3 and 4 "
            "of Table 30-1 say a port can source or sink more than 20 mA at "
            "VCC = 5 V but that VOH and VOL are then not ensured"
        ),
        "absolute_amps": (
            "DS40002061B section 30.1, Absolute Maximum Ratings, page 322: "
            "`DC Current per I/O Pin . . . 40.0mA`. A stress rating -- the "
            "page above it says operation at these conditions is not implied"
        ),
    },
}

#: REFS1:0, in place in ADMUX (`REFS0` 6 and `REFS1` 7, `iom328p.h:501-502`),
#: to the volts each selects. ATmega328P datasheet 7810D, Table 23-3, page 217.
#:
#: **Two of the four are missing on purpose.** 00 is the AREF pin, and what a
#: user wires to that header pin is not stated anywhere here. 10 is reserved.
#: AVCC is the board's supply: on the Uno it is the same 5 V as VCC.
ADC_REFERENCE_VOLTS: dict[int, float] = {
    0b01 << 6: SUPPLY["volts"],
    0b11 << 6: ADC_INTERNAL_VOLTS,
}

#: MUX3:0 to the header pad it converts, from Table 23-4 of the same datasheet,
#: page 218: ADC0 to ADC5 are PC0 to PC5.
ADC_PADS: dict[int, tuple[str, int]] = {
    channel: HEADER[f"A{channel}"] for channel in range(6)
}

#: The voltage from which an input is ensured to read high, and the one up to
#: which it is ensured to read low: 0.6 and 0.3 of VCC. Datasheet DS40002061B,
#: Table 30-1, page 322, VIH and VIL for VCC at 2.4 V to 5.5 V.
#:
#: **Between the two, a pad reads as an open one does: its pull-up, or low.**
#: The part promises neither answer there. This one is the page bench's, which
#: posts such a pad as open and still posts its voltage. The ADC converts the
#: voltage either way.
INPUT_HIGH_VOLTS = 3.0
INPUT_LOW_VOLTS = 1.5

#: MUX3:0 to volts, for the selections that reach no header pad. ADC6 and ADC7
#: have no pin on the DIP-28 the Uno carries, and read 0 here as an open pad
#: does. 14 and 15 are the table's own 1.1 V and 0 V. **8 is the temperature
#: sensor and 9 to 13 are reserved**: this board states no temperature, so none
#: of those is here and converting one is refused.
ADC_FIXED_VOLTS: dict[int, float] = {
    6: 0.0,
    7: 0.0,
    14: ADC_INTERNAL_VOLTS,
    15: 0.0,
}

#: Header label -> the `UCSR0B` bit that takes the pad away from PORTD.
#:
#: **`Serial.begin()` never writes `DDRD`, and this is the measurement that
#: says so.** 2026-08-26: a sketch calling `Serial.begin(9600)` and
#: `Serial.println` was built through `webui/compile.py`, run for 200,000
#: instructions, printed `hi`, and finished with `UCSR0B` at 0b10011000 --
#: `RXEN0` and `TXEN0` both set -- and `DDRD` still at 0b00000000. On the
#: silicon the USART has taken PD0 and PD1 by then; in the direction register
#: there is no trace of it.
#:
#: So without this, pins 0 and 1 would report `input`, which reads as "nobody
#: is driving this" about a pin the transmitter is driving. `unknown` is the
#: honest answer and the vocabulary already has it: `webui/api.py`'s four
#: states separate a claim about the program from a claim about this model,
#: and what this model cannot say is what the USART is doing to the pad.
#:
#: Bit numbers from `iom328p.h:751-752`.
USART_PINS: dict[str, int] = {"0": RXEN0, "1": TXEN0}

#: label -> the control register and COM mask of the compare output wired to
#: that pad. The six pins an Uno's silkscreen marks with a tilde.
#:
#: **The same argument `USART_PINS` makes, for a second peripheral.** A timer
#: that has taken a pad drives it from its compare output, so `PORTx` says
#: nothing about the level -- and reading `PORTx` anyway answers `low` about a
#: pin carrying a square wave. Measured 2026-08-26: `analogWrite(3, 128)` leaves
#: `DDRD` 0b00001000, `PORTD` 0b00000000 and `TCCR2A` 0b00100001, `COM2B1` set.
#:
#: **`unknown` is the answer about the LEVEL.** `core/avr` drives these pads in
#: the PWM modes, all but timer 1's toggle, so `PINx` has the level at this
#: instant there. But a view that samples a square wave now and then would show a
#: steady `high` or `low` that the pad does not have, and reporting `low` is the
#: confident wrong answer this ranks below a loud one. OH-71. How long the pad
#: is high is another question, and `pin_duties` answers it for the two pads of
#: timer 0.
#:
#: **Which pad belongs to which output is the vendor's own table**, not a
#: recollection: `digital_pin_to_timer_PGM` in
#: `framework-arduino-avr/variants/standard/pins_arduino.h:196-232` gives
#: TIMER2B, TIMER0B, TIMER0A, TIMER1A, TIMER1B and TIMER2A for 3, 5, 6, 9, 10
#: and 11, and nothing for the other fourteen.
TIMER_PINS: dict[str, tuple[int, int]] = {
    "3": (TCCR2A, COM_B_MASK),    # OC2B, PD3
    "5": (TCCR0A, COM_B_MASK),    # OC0B, PD5
    "6": (TCCR0A, COM_A_MASK),    # OC0A, PD6
    "9": (TCCR1A, COM_A_MASK),    # OC1A, PB1
    "10": (TCCR1A, COM_B_MASK),   # OC1B, PB2
    "11": (TCCR2A, COM_A_MASK),   # OC2A, PB3
}

#: label -> the waveform modes in which `COMnx1:COMnx0 = 01` leaves the pad to
#: its port (OH-450). From the datasheet's compare output mode tables (7810D):
#: 14-3 and 14-4 for OC0A, 15-3 and 15-4 for timer 1, 17-3 and 17-4 for OC2A,
#: each of which says "normal port operation" of these and no others. Tables
#: 14-8, 15-5 and 17-8 number the modes.
#:
#: Pins 3 and 5 have no row. For OC2B and OC0B `01` toggles the pad in normal
#: and CTC modes, and the tables call it "Reserved" in the PWM modes, which is
#: no answer about the pad.
COM_01_PORT_MODES: dict[str, frozenset[int]] = {
    "6": frozenset({1, 3}),
    "9": frozenset({1, 2, 3, 5, 6, 7, 8, 10}),
    "10": frozenset({1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 14, 15}),
    "11": frozenset({1, 3}),
}

#: label -> the compare register behind that pad and the position of its COM
#: bits in TCCR0A. Timer 0's two pads only: nothing reads a duty from timer 1
#: or timer 2.
DUTY_PINS: dict[str, tuple[int, int]] = {
    "5": (OCR0B, 4),    # OC0B, COM0B1:0
    "6": (OCR0A, 6),    # OC0A, COM0A1:0
}

#: The pads the TWI takes from port C while `TWEN` is set, as `HEADER` gives
#: them: PC4 is SDA and PC5 is SCL. The bus holds them whatever `DDRC` says, so
#: this is `USART_PINS`' argument a third time.
TWI_PINS = (HEADER["SDA"], HEADER["SCL"])

#: The labels of the four pads the SPI takes, and which way it turns them.
#:
#: Which pad is which is `pins_arduino.h:38-41`: SS 10, MOSI 11, MISO 12 and
#: SCK 13. Which way is the datasheet's SPI pin overrides table: an enabled
#: SPI makes a master's MISO an input whatever DDRB says, and a slave's MOSI,
#: SCK and SS. The rest are outputs only where DDRB says so.
#:
#: A pad in `_OUTPUTS` that DDRB makes an output is driven from the shift
#: register or the clock and not from PORTB, so it is `unknown` for the reason
#: `USART_PINS` gives. A master's SS is in neither: it stays the port's pin,
#: which is how a sketch selects a chip with it.
SPI_MASTER_INPUTS = ("12",)
SPI_MASTER_OUTPUTS = ("11", "13")
SPI_SLAVE_INPUTS = ("10", "11", "13")
SPI_SLAVE_OUTPUTS = ("12",)


class Cpu(typing.Protocol):
    """What this module needs of a core.

    On this part almost every register really is a byte of the data space that
    stores what was written to it. The exceptions are the `map_` calls below.
    """

    def configure(self, program_words: int, data_bytes: int) -> None: ...
    def map_compare_timer(
        self, *, counter: int, control_a: int, control_b: int, compare_a: int,
        compare_b: int, flag: int, enable: int, compare_a_vector: int,
        compare_b_vector: int, overflow_vector: int,
        prescalers: typing.Sequence[int], pad_a: tuple[int, int],
        pad_b: tuple[int, int]) -> None: ...
    def map_timer16(
        self, *, registers: int, flag: int, enable: int, capture_vector: int,
        compare_a_vector: int, compare_b_vector: int, overflow_vector: int,
        pad_a: tuple[int, int], pad_b: tuple[int, int]) -> None: ...
    def map_usart(self, *, data: int, status: int, control: int,
                  enable_bit: int, ready_mask: int) -> None: ...
    def usart_output(self) -> bytes: ...
    def map_twi(self, *, status: int, address: int, data: int, control: int,
                vector: int) -> None: ...
    def map_watchdog(self, *, control: int, status: int, vector: int,
                     instructions: int, bootloader_clears: bool) -> None: ...
    def map_port(self, *, pin: int, direction: int, output: int) -> None: ...
    def drive_port(self, pin: int, *, driven: int, levels: int) -> None: ...
    def hold_port(self, pin: int, *, held: int, high: int,
                  low: int) -> None: ...
    def map_eeprom(self, *, control: int, data: int, address_low: int,
                   address_high: int, vector: int, write_steps: int,
                   split_steps: int, size: int) -> None: ...
    def map_adc(self, *, data: int, control: int, mux: int,
                vector: int) -> None: ...
    def hold_adc(self, codes: typing.Mapping[int, int]) -> None: ...
    def map_adc_pad(self, channel: int, *, pin: int, bit: int) -> None: ...
    def map_spi(self, *, control: int, status: int, data: int, miso_pin: int,
                miso_bit: int, vector: int) -> None: ...
    def spi_output(self) -> bytes: ...
    def map_external_interrupt(self, *, flag: int, enable: int, bit: int,
                               vector: int, pin: int, pin_bit: int,
                               sense: int) -> None: ...
    def map_pin_change(self, *, flag: int, enable: int, bit: int, vector: int,
                       pin: int, mask: int, last_bit: int) -> None: ...
    def read_data(self, address: int) -> int: ...


def _pad(label: str) -> tuple[int, int]:
    """Where `PINx` reads a header pad: the register, and the pad's bit mask."""
    port, bit = HEADER[label]
    return PORTS[port][0], 1 << bit


def install(cpu: Cpu) -> None:
    """Size both address spaces, and map every peripheral above.

    **Postcondition, and `core/avr/machine.py` depends on it:** `configure`
    resets the machine -- data zeroed, program filled with the erased word
    0xFFFF, SP at `STACK_TOP`. `webui/api.py` writes the image *after* calling
    this and enters afterwards, so the order is install, load, enter, and
    reversing the first two would erase the image.

    **Everything is mapped after `configure` and not before.** The core checks
    each address against the size `configure` gave it, and `configure` drops
    everything mapped. The SPI and the pin interrupts are mapped after the ports
    because they watch pins of them.
    """
    cpu.configure(program_words=PROGRAM_WORDS, data_bytes=DATA_BYTES)
    cpu.map_compare_timer(
        counter=TCNT0,
        control_a=TCCR0A,
        control_b=TCCR0B,
        compare_a=OCR0A,
        compare_b=OCR0B,
        flag=TIFR0,
        enable=TIMSK0,
        compare_a_vector=TIMER0_COMPA_VECTOR,
        compare_b_vector=TIMER0_COMPB_VECTOR,
        overflow_vector=TIMER0_OVF_VECTOR,
        prescalers=TIMER0_PRESCALERS,
        pad_a=_pad("6"),
        pad_b=_pad("5"),
    )
    cpu.map_compare_timer(
        counter=TCNT2,
        control_a=TCCR2A,
        control_b=TCCR2B,
        compare_a=OCR2A,
        compare_b=OCR2B,
        flag=TIFR2,
        enable=TIMSK2,
        compare_a_vector=TIMER2_COMPA_VECTOR,
        compare_b_vector=TIMER2_COMPB_VECTOR,
        overflow_vector=TIMER2_OVF_VECTOR,
        prescalers=TIMER2_PRESCALERS,
        pad_a=_pad("11"),
        pad_b=_pad("3"),
    )
    cpu.map_timer16(
        registers=TCCR1A,
        flag=TIFR1,
        enable=TIMSK1,
        capture_vector=TIMER1_CAPT_VECTOR,
        compare_a_vector=TIMER1_COMPA_VECTOR,
        compare_b_vector=TIMER1_COMPB_VECTOR,
        overflow_vector=TIMER1_OVF_VECTOR,
        pad_a=_pad("9"),
        pad_b=_pad("10"),
    )
    cpu.map_usart(
        data=UDR0,
        status=UCSR0A,
        control=UCSR0B,
        enable_bit=TXEN0,
        ready_mask=USART_READY,
    )
    cpu.map_twi(
        status=TWSR, address=TWAR, data=TWDR, control=TWCR, vector=TWI_VECTOR,
    )
    cpu.map_watchdog(
        control=WDTCSR,
        status=MCUSR,
        vector=WDT_VECTOR,
        instructions=WATCHDOG_INSTRUCTIONS,
        bootloader_clears=True,
    )
    for pin, direction, output in PORTS.values():
        cpu.map_port(pin=pin, direction=direction, output=output)
    cpu.map_eeprom(
        control=EECR,
        data=EEDR,
        address_low=EEARL,
        address_high=EEARH,
        vector=EE_READY_VECTOR,
        write_steps=EEPROM_WRITE_STEPS,
        split_steps=EEPROM_SPLIT_STEPS,
        size=EEPROM_BYTES,
    )
    cpu.map_adc(data=ADCL, control=ADCSRA, mux=ADMUX, vector=ADC_VECTOR)
    for channel, (port, bit) in ADC_PADS.items():
        cpu.map_adc_pad(channel, pin=PORTS[port][0], bit=bit)
    hold_volts(cpu, {})
    miso_port, miso_bit = HEADER["12"]
    cpu.map_spi(
        control=SPCR,
        status=SPSR,
        data=SPDR,
        miso_pin=PORTS[miso_port][0],
        miso_bit=miso_bit,
        vector=SPI_VECTOR,
    )
    for bit, vector, port, pin_bit in EXTERNAL_INTERRUPTS:
        cpu.map_external_interrupt(
            flag=EIFR, enable=EIMSK, bit=bit, vector=vector,
            pin=PORTS[port][0], pin_bit=pin_bit, sense=EICRA,
        )
    for bit, vector, port, mask, last_bit in PIN_CHANGE_INTERRUPTS:
        cpu.map_pin_change(
            flag=PCIFR, enable=PCICR, bit=bit, vector=vector,
            pin=PORTS[port][0], mask=mask, last_bit=last_bit,
        )


def drive_gpio(
    cpu: Cpu, levels: typing.Mapping[tuple[str, int], bool]
) -> None:
    """Hold the pins in `levels` at those levels from outside the chip.

    Keyed by the port letter and bit that `HEADER` gives a label, so a caller
    writes `HEADER["2"]`. Not by the label, because `A4` and `SDA` are one pad
    and a caller could then drive it high and low in one call.

    A whole statement, not an edit: a pin left out of `levels` is no longer
    driven, and reads its pull-up or low. A pin that is not on the header is
    refused. A pad `hold_volts` holds is at that voltage, whatever this says.

    Named `drive_gpio` and not `drive_pins` because `webui/api.py` offers a
    board's `drive_pins` to the page, and the page's bench needs more than
    this board states yet (OH-444).
    """
    unknown = set(levels) - set(HEADER.values())
    if unknown:
        raise ValueError(f"no header pin of the Uno is {sorted(unknown, key=repr)}")
    for letter, (pin, _, _) in PORTS.items():
        driven = high = 0
        for (port, bit), level in levels.items():
            if port == letter:
                driven |= 1 << bit
                high |= bool(level) << bit
        cpu.drive_port(pin, driven=driven, levels=high)


def adc_code(volts: float, reference: float) -> int:
    """The ten-bit code for `volts`: `VIN * 1024 / VREF`, from section 23.7 of
    datasheet 7810D, and 0x3FF for anything above the reference. Section
    23.5.2 says such a voltage gives a code close to 0x3FF.

    Rounded to a millionth of a code before it is cut down to a whole one,
    because 0.825 V of 1.1 V is 768 and floating point makes it 767.99.
    """
    return int(min(1023, round(float(volts) * 1024 / reference, 6)))


def hold_volts(
    cpu: Cpu, volts: typing.Mapping[tuple[str, int], float]
) -> None:
    """Hold the pads in `volts` at those voltages, for the ADC and for PINx.

    Keyed as `drive_gpio` is, by `HEADER["A0"]`, and a whole statement as that
    is too. A pad left out is at whatever `drive_gpio` or the sketch puts on
    it. **With neither, it converts to 0**, which is a decision and not a
    measurement: an open pad on the part floats and reads whatever it last saw.
    `webui/boards/esp32c3.py` makes the same one.

    A voltage on a pad with no ADC channel converts nowhere, as on the part,
    and still reads high or low. A pin that is not on the header is refused, and
    so is a voltage that is negative or not a finite number.
    """
    unknown = set(volts) - set(HEADER.values())
    if unknown:
        raise ValueError(f"no header pin of the Uno is {sorted(unknown, key=repr)}")
    for pad, value in volts.items():
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not 0 <= value <= sys.float_info.max):
            raise ValueError(
                f"an ADC converts a finite voltage of 0 V or more, got {value!r} "
                f"on {pad!r}")
    on = ADC_FIXED_VOLTS | {
        channel: volts.get(pad, 0.0) for channel, pad in ADC_PADS.items()}
    cpu.hold_adc({
        selection | channel: adc_code(value, reference)
        for selection, reference in ADC_REFERENCE_VOLTS.items()
        for channel, value in on.items()
    })
    for letter, (pin, _, _) in PORTS.items():
        held = high = low = 0
        for (port, bit), value in volts.items():
            if port == letter:
                held |= 1 << bit
                high |= (value >= INPUT_HIGH_VOLTS) << bit
                low |= (value <= INPUT_LOW_VOLTS) << bit
        cpu.hold_port(pin, held=held, high=high, low=low)


def uart0_output(cpu: Cpu) -> bytes:
    """Everything USART0 has transmitted, oldest byte first.

    **The name is the contract.** `webui/api.py`'s `uart_view` finds this by
    `getattr(description, "uart0_output", None)` and reports `present: false`
    when it is absent -- which is a claim about the *model* rather than about
    the program, and is why an empty console and an unmodelled UART are
    different answers. `webui/boards/rp2040.py` exports the same name for the
    same reason.
    """
    return cpu.usart_output()


def spi_output(cpu: Cpu) -> bytes:
    """Every byte the SPI has sent as a master, oldest first.

    What the shift register sent, whether or not `DDRB` makes MOSI and SCK
    outputs. `pin_states` says whether they are.
    """
    return cpu.spi_output()


def waveform_mode(cpu: Cpu, control: int) -> int:
    """The mode number of the timer whose `TCCRnA` is at `control`.

    `TCCRnB` is the next address on all three timers and holds the mode's high
    bits in bits 4:3. Bit 4 is timer 1's alone: timers 0 and 2 read it as zero.
    """
    return (cpu.read_data(control) & WGM0_LOW_MASK
            | (cpu.read_data(control + 1) >> WGM02 & 0b11) << 2)


def pin_states(cpu: Cpu) -> dict[str, str]:
    """What every header pin this board knows about is doing, right now.

    The same contract `webui/boards/samd21.py` documents at length, and found
    the same way -- `getattr(description, "pin_states", None)`. Two boards over
    two different cores export one name, which is what keeps `webui/api.py`
    free of chip knowledge.

    **The direction register decides before the output register does.** On an
    AVR the same bit of `PORTx` means "drive high" for an output and "enable
    the pull-up" for an input, so reading it without `DDRx` reports a pull-up
    as a driven high -- a plausible, wrong answer of exactly the kind this
    repository ranks below a loud one. `input` is as far as this can honestly
    go: what is on the pin is the far end's doing and not the program's.

    **A pad the USART has taken is `unknown` and not `input`.** See
    `USART_PINS` for the measurement: `Serial.begin` leaves no trace in `DDRD`,
    so the direction register alone would answer confidently and wrongly about
    the two pins a `Serial` sketch is using.

    **So is a pad the TWI has taken**, for the same reason: `Wire.begin()`
    leaves `DDRC` alone, and pulls the two pads up through `PORTC`.

    **And a pad a TIMER has taken is `unknown` too** (OH-71), which is the
    same argument for a second peripheral: `analogWrite(3, 128)` sets `DDRD`
    bit 3, leaves `PORTD` bit 3 clear and hands the pad to timer 2's compare
    output, so reading `PORTD` answers `low` about a pin carrying a square
    wave. See `TIMER_PINS` for the six pads and the vendor table they come
    from, and `COM_01_PORT_MODES` for the one setting that leaves a pad to its
    port in some modes (OH-450).

    **The direction register is asked FIRST, and that is not just ordering.**
    A compare output only reaches the pin when the DDR bit says output -- the
    datasheet is explicit that "the Data Direction Register bit for the OCnx
    pin must be set as output before the OCnx value is visible on the pin" --
    so a pad with `COM` bits set and DDR clear really is an input, and saying
    `unknown` about it would be this function's own confident wrong answer.

    **The pads an enabled SPI makes inputs are asked with it**, because they are
    inputs whatever DDRB says. The ones it drives come after, since DDRB has to
    make them outputs. See `SPI_MASTER_OUTPUTS` for which.
    """
    usart = cpu.read_data(UCSR0B)
    twi_on = cpu.read_data(TWCR) & (1 << TWEN)
    spi = cpu.read_data(SPCR)
    spi_inputs: tuple[str, ...] = ()
    spi_outputs: tuple[str, ...] = ()
    if spi & (1 << SPE):
        if spi & (1 << MSTR):
            spi_inputs, spi_outputs = SPI_MASTER_INPUTS, SPI_MASTER_OUTPUTS
        else:
            spi_inputs, spi_outputs = SPI_SLAVE_INPUTS, SPI_SLAVE_OUTPUTS
    states: dict[str, str] = {}
    for label, (port, bit) in HEADER.items():
        mask = 1 << bit
        enable = USART_PINS.get(label)
        if enable is not None and usart & (1 << enable):
            states[label] = "unknown"
            continue
        if twi_on and (port, bit) in TWI_PINS:
            states[label] = "unknown"
            continue
        _, direction, output = PORTS[port]
        if label in spi_inputs or not cpu.read_data(direction) & mask:
            states[label] = "input"
            continue
        if label in spi_outputs:
            states[label] = "unknown"
            continue
        timer = TIMER_PINS.get(label)
        if timer is not None:
            control, channel = timer
            com = cpu.read_data(control) & channel
            left_to_port = (
                com == channel & COM_01
                and waveform_mode(cpu, control) in COM_01_PORT_MODES.get(label, ())
            )
            if com and not left_to_port:
                states[label] = "unknown"
                continue
        states[label] = "high" if cpu.read_data(output) & mask else "low"
    return states


def pin_duties(cpu: Cpu) -> dict[str, tuple[int, int]]:
    """How much of each PWM period a pad is high: label -> (high, period).

    Both numbers are timer counts, so `analogWrite(6, 128)` is `(129, 256)`.
    `pin_states` still calls the pad `unknown`, because a duty is not a level.

    **Read from the registers, and not from the waveform the core makes.** So
    it holds at any prescaler, and a new `OCR0x` is reported at once where the
    part waits for the next period. The datasheet
    (ATmega328P, 7810D, sections 14.7.3 and 14.7.4) fixes the waveform from the
    mode, `OCR0x` and the COM bits. Fast PWM (mode 3) sets the pad at zero and
    clears it on the match, `OCR0x + 1` counts later, of 256. Phase-correct PWM
    (mode 1) counts up and back down, `OCR0x` of 255. COM 3 inverts either.

    **A pad with no entry has no duty this can state**: an input, a pad COM
    leaves to its port or toggles, a mode that is not PWM to 0xFF, or a timer
    that is stopped or clocked from the T0 pin.
    """
    control = cpu.read_data(TCCR0A)
    clock = cpu.read_data(TCCR0B)
    mode = waveform_mode(cpu, TCCR0A)
    select = clock & CS0_MASK
    held = cpu.read_data(GTCCR) & PRESCALER_HELD == PRESCALER_HELD
    # Select 1 is the undivided clock, which does not go through the prescaler.
    running = select == 1 or (2 <= select <= 5 and not held)
    if mode not in (1, 3) or not running or cpu.read_data(PRR) & 1 << PRTIM0:
        return {}
    duties: dict[str, tuple[int, int]] = {}
    for label, (compare, shift) in DUTY_PINS.items():
        port, bit = HEADER[label]
        com = control >> shift & 0b11
        if com < 2 or not cpu.read_data(PORTS[port][1]) & 1 << bit:
            continue
        high, period = cpu.read_data(compare), 255
        if mode == 3:
            high, period = high + 1, 256
        duties[label] = (high if com == 2 else period - high, period)
    return duties


def baud_rate(cpu: Cpu) -> int:
    """The baud rate the program asked for, from UBRR0 and U2X0.

    Reported rather than ignored, because the divisor is the one thing a
    `Serial.begin()` actually configures that this model could otherwise drop
    on the floor -- and a wrong baud rate is the classic reason a console shows
    nothing on real hardware. Reading it back is what makes the difference
    between modelling the register and merely accepting writes to it.

    `F_CPU / ((u2x ? 8 : 16) * (UBRR0 + 1))`, per the datasheet's own table.
    `Serial.begin(9600)` on a 16 MHz Uno gives UBRR0 = 207 with U2X0 set, which
    is 9,615 -- the 0.16% error the part really has, not 9,600.
    """
    divisor = cpu.read_data(UBRR0L) | (cpu.read_data(UBRR0H) << 8)
    prescale = 8 if cpu.read_data(UCSR0A) & (1 << U2X0) else 16
    return F_CPU_HZ // (prescale * (divisor + 1))
