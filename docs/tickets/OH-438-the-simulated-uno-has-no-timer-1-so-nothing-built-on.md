---
id: OH-438
title: The simulated Uno has no timer 1, so nothing built on its interrupts or its
  count runs
status: in-progress
priority: P2
owner: worker/oh-438
created: '2026-12-24'
touches:
- tests/avr/test_timer1.py
- tests/avr/arduino/timer1.cpp
- core/avr/cpu.h
- core/avr/cpu.cc
- core/avr/abi.h
- core/avr/abi.cc
- core/avr/abi.py
- core/avr/exec.cc
- webui/boards/atmega328p.py
- tests/avr/test_ports.py
---

Split out of OH-435. Timer 1's registers (TCCR1A/B, TCNT1, OCR1A/B, ICR1, TIMSK1, TIFR1) are plain bytes in core/avr: TCNT1 never advances and no TIMER1 interrupt is raised, so the Servo library, a sketch with ISR(TIMER1_COMPA_vect), and one timing with TCNT1 all do nothing and report no error. It is 16 bits wide, and reading or writing it goes through the TEMP byte in high-then-low or low-then-high order, which the 8-bit timers do not have. Better after the timer 2 ticket split out of OH-435, which makes room for a second timer. Done when a compiled sketch with a TIMER1_COMPA handler toggles a pin at the rate its OCR1A and prescaler ask for, and a read of TCNT1 in two bytes is consistent. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.

## Milestones

- [x] In core/avr, timer 1 counts sixteen bits at the rate TCCR1B's prescaler asks for, stands still with no clock selected, and in clear-on-compare mode wraps at OCR1A: tests/avr/test_timer1.py passes, and fails on the core as it was.
- [x] A sixteen-bit register read low byte first or written high byte first through TEMP is one consistent value, however the count moves between the two instructions: tests in tests/avr/test_timer1.py pass.
- [x] Compare A, compare B and overflow each set their TIFR1 flag, clear by writing one, and take their own vector in the part's priority order: tests in tests/avr/test_timer1.py pass.
- [x] A compiled Arduino sketch with ISR(TIMER1_COMPA_vect) toggles a pin at the rate its OCR1A and prescaler ask for, and its two-byte TCNT1 reads are consistent: tests/avr/test_timer1.py's sketch test passes, and fails on the core as it was.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's and OH-436's changes in it.

**Note 2026-12-24:** OH-435 holds core/avr and webui/boards/atmega328p.py while it lands the input pins, and OH-436 is next in the same files with the change that makes room for a second timer. This ticket claims only its new test files until both are done; its core change goes on top of theirs and does not land before them.

**Note 2026-12-24:** The timer is written and waits for its files. On a scratch copy of OH-436's branch, tests/avr passes with tests/avr/test_timer1.py in it, and breaking the core one line at a time fails a test each time. An opus critic confirmed the design: one map_timer16 for the register block, a program's own reads going through TEMP while a memory panel's do not, compare registers held back in the PWM modes only, and all sixteen waveform modes from one table. Not modelled: the output pins, input capture from its pin, and the T1 clock pin. It lands after OH-437 and OH-442, which share these files with OH-436, and takes the next ABI version after OH-436's.

**Note 2026-12-24:** The note above was wrong that breaking the core one line at a time failed a test each time. A review found eight breaks the tests let through, among them the compare B and overflow vectors swapped, and one fault: in modes 9 and 11 a top of 0 stopped the count for good, so a sketch that chose the mode before it wrote OCR1A had a dead timer. Both are put right on the scratch copy, all 45 breaks tried there now fail a test, and the reviewer approved it. The change waits for OH-442 and then OH-436. OH-437 has let go of the board file.

**Note 2026-12-24:** Rebased onto OH-442's and OH-436's changes, where a new interrupt source is a row in `list_interrupts` and, if it can stop, a rule in `can_be_raised`. All fifteen waveform modes are modelled; the note above that says sixteen counts mode 13, which is reserved and counts like mode 0. A last review found two breaks the tests let through, both hidden because the board also maps timer 0 and the TWI, and a test that maps timer 1 alone now catches them. All 47 breaks tried fail a test, and tools/checkall.py passes. The ABI is version 8. Not modelled: the pins OC1A and OC1B, input capture from its pin, and the T1 clock pin.
