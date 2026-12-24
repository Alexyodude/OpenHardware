---
id: OH-440
title: The simulated Uno has no ADC, so a sketch hangs in its first analogRead
status: open
priority: P2
created: '2026-12-24'
---

Split out of OH-435. analogRead sets ADSC in ADCSRA and spins until the hardware clears it (cores/arduino/wiring_analog.c: `while (bit_is_set(ADCSRA, ADSC));`). ADCSRA is a plain byte in core/avr, so the bit stays set and the sketch hangs there, which is worse than a wrong reading. Measured 2026-12-24: a sketch that calls analogRead(A0) and then sets pin 13 had not set it after 3,000,000 instructions. Needs: a conversion that finishes, ADCL and ADCH with the ADLAR bit, the ADMUX channel and reference, and a voltage per channel that the board can state, as webui/boards/esp32c3.py's hold_volts does. A channel nothing drives needs a stated answer rather than an invented one. Done when a compiled sketch's analogRead(A0) returns 512 for half of the reference held on A0 and the sketch goes on. Files it needs: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.
