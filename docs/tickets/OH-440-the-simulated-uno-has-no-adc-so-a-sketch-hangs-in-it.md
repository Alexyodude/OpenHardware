---
id: OH-440
title: The simulated Uno has no ADC, so a sketch hangs in its first analogRead
status: in-progress
priority: P2
owner: worker/oh-440
created: '2026-12-24'
touches:
- tests/avr/test_adc.py
- tests/avr/arduino/analog.cpp
- core/avr/abi.cc
- core/avr/machine.py
- webui/boards/atmega328p.py
- tests/avr/test_ports.py
- core/avr/exec.cc
- core/avr/cpu.h
- core/avr/cpu.cc
- core/avr/abi.h
- core/avr/abi.py
---

Split out of OH-435. analogRead sets ADSC in ADCSRA and spins until the hardware clears it (cores/arduino/wiring_analog.c: `while (bit_is_set(ADCSRA, ADSC));`). ADCSRA is a plain byte in core/avr, so the bit stays set and the sketch hangs there, which is worse than a wrong reading. Measured 2026-12-24: a sketch that calls analogRead(A0) and then sets pin 13 had not set it after 3,000,000 instructions. Needs: a conversion that finishes, ADCL and ADCH with the ADLAR bit, the ADMUX channel and reference, and a voltage per channel that the board can state, as webui/boards/esp32c3.py's hold_volts does. A channel nothing drives needs a stated answer rather than an invented one. Done when a compiled sketch's analogRead(A0) returns 512 for half of the reference held on A0 and the sketch goes on. Files it needs: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.

## Milestones

- [x] In core/avr, setting ADSC starts a conversion that clears ADSC by itself after the 13 ADC clocks (25 for the first) that ADPS asks for, sets ADIF, and leaves the result in ADCL and ADCH either way round ADLAR says: tests/avr/test_adc.py passes, and fails on the core as it was.
- [x] A finished conversion takes the ADC vector when ADIE and I are set, and clears ADIF when it is taken: a test in tests/avr/test_adc.py passes.
- [x] On the Uno a held voltage on A0 to A5 converts to the datasheet's Vin x 1024 / Vref for the reference REFS picks, the bandgap and GND channels answer, and a channel nothing drives has a stated answer the board's code gives the reason for: tests in tests/avr/test_adc.py pass.
- [x] A compiled Arduino sketch's analogRead(A0) returns 512 for half of the reference held on A0, and the sketch goes on: a test in tests/avr/test_adc.py passes, and fails on the core as it was.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's change in it.

**Note 2026-12-24:** OH-435 holds core/avr and webui/boards/atmega328p.py while it lands the input pins, and OH-436 to OH-439 wait for the same files. This ticket claims only its new test files until they are free; its core change is built on OH-435's commit in the meantime and does not land before it.

**Note 2026-12-24:** The change is written and waits for its files. It is on the local branch oh-440-adc, not on master, on top of OH-437 and OH-445. Milestones 1 to 4 are ticked from it: tests/avr passes with tests/avr/test_adc.py in it, and on the core as it was the compiled sketch prints nothing and is still inside `analogRead` with ADSC set after 600,000 instructions. The whole suite passes too; the only checker that fails is the claim check, for the files OH-442 holds. An opus architect approved it, and its findings are fixed: an interrupt's vector is now chosen before the return address is pushed, because a push onto the flag could change the choice. OH-436's ticket records the landing order OH-442, 436, 438, 441; this one has proposed to follow OH-441 and to claim core/avr and the board file then.

**Note 2026-12-24:** Decided. The core knows no volts: the board hands it a code for each reference and channel, and starting a conversion on one with no code faults with the reason. A pad nobody holds reads 0, a stated choice and not a measurement. The AREF pin, the temperature sensor and the reserved channels have no answer, and neither has the auto trigger. For OH-444: `hold_volts(cpu, {HEADER["A0"]: 2.5})` is keyed by port and bit as `drive_gpio` is, and each call states every pad.

**Note 2026-12-24:** Landing order agreed with OH-443 and OH-446, following the one OH-436 records: OH-442, OH-436, OH-438, OH-441, then this one, OH-439, OH-443, OH-446. A ticket that is not ready at its turn says so in its ticket and the next ready one goes. This one takes the next ABI version after OH-441's, and its interrupt becomes a row in OH-436's list. Filed from it: OH-456 (the auto trigger), OH-457 (a store to TCNT0 refused with a false reason), OH-458 (the ADC does not see a pull-up).

**Note 2026-12-24, after OH-441:** This ticket is next for the AVR core files, and holds the ones nobody else does. Two short fixes claimed the rest first: OH-448 has core/avr/abi.h, abi.py, cpu.cc and cpu.h, and OH-461 has core/avr/exec.cc. OH-461 has since given exec.cc back and this ticket holds it. OH-448 is done, so this ticket holds every core file and lands now, with ABI version 10. tools/checkall.py passes on the change on top of both, except the three checkers that skip here for want of a PICSimLab source checkout, and an architect review approved that version.
