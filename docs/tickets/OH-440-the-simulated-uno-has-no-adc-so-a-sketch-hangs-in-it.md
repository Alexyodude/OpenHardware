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
---

Split out of OH-435. analogRead sets ADSC in ADCSRA and spins until the hardware clears it (cores/arduino/wiring_analog.c: `while (bit_is_set(ADCSRA, ADSC));`). ADCSRA is a plain byte in core/avr, so the bit stays set and the sketch hangs there, which is worse than a wrong reading. Measured 2026-12-24: a sketch that calls analogRead(A0) and then sets pin 13 had not set it after 3,000,000 instructions. Needs: a conversion that finishes, ADCL and ADCH with the ADLAR bit, the ADMUX channel and reference, and a voltage per channel that the board can state, as webui/boards/esp32c3.py's hold_volts does. A channel nothing drives needs a stated answer rather than an invented one. Done when a compiled sketch's analogRead(A0) returns 512 for half of the reference held on A0 and the sketch goes on. Files it needs: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.

## Milestones

- [ ] In core/avr, setting ADSC starts a conversion that clears ADSC by itself after the 13 ADC clocks (25 for the first) that ADPS asks for, sets ADIF, and leaves the result in ADCL and ADCH either way round ADLAR says: tests/avr/test_adc.py passes, and fails on the core as it was.
- [ ] A finished conversion takes the ADC vector when ADIE and I are set, and clears ADIF when it is taken: a test in tests/avr/test_adc.py passes.
- [ ] On the Uno a held voltage on A0 to A5 converts to the datasheet's Vin x 1024 / Vref for the reference REFS picks, the bandgap and GND channels answer, and a channel nothing drives has a stated answer the board's code gives the reason for: tests in tests/avr/test_adc.py pass.
- [ ] A compiled Arduino sketch's analogRead(A0) returns 512 for half of the reference held on A0, and the sketch goes on: a test in tests/avr/test_adc.py passes, and fails on the core as it was.
- [ ] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's change in it.

**Note 2026-12-24:** OH-435 holds core/avr and webui/boards/atmega328p.py while it lands the input pins, and OH-436 to OH-439 wait for the same files. This ticket claims only its new test files until they are free; its core change is built on OH-435's commit in the meantime and does not land before it.
