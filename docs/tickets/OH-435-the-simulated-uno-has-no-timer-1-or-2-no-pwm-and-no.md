---
id: OH-435
title: The simulated Uno has no timer 1 or 2, no PWM and no input pins, so tone, analogWrite
  and digitalRead do nothing
status: in-progress
priority: P2
owner: worker/oh-435
created: '2026-12-24'
touches:
- core/avr/cpu.h
- core/avr/cpu.cc
- core/avr/abi.h
- core/avr/abi.cc
- core/avr/abi.py
- core/avr/exec.cc
- core/avr/machine.py
- webui/boards/atmega328p.py
- tests/avr/test_uno_board.py
- tests/avr/test_ports.py
- tests/avr/test_arduino_sketch.py
- tests/avr/arduino/inputs.cpp
---

Found while OH-430 made ordinary sketches run. On the simulated Uno: tone() makes no sound, because it needs timer 2; analogWrite has no PWM, because no timer drives a pin; digitalRead always reads LOW, because PINx is not modelled, and shiftIn returns 0 for the same reason; a sketch that waits for the watchdog to restart it never restarts. analogRead, EEPROM, Wire and SPI are not modelled either. Read core/avr and webui/boards/atmega328p.py before starting, and split this into one ticket per peripheral: input pins first, since a button is the commonest thing a beginner wires. Do not start with timers.

## Milestones

- [x] Every other missing peripheral has its own ticket on origin/master: OH-436 timer 2 and tone, OH-437 PWM, OH-438 timer 1, OH-439 the watchdog reset, OH-440 the ADC, OH-441 the EEPROM, OH-442 Wire, OH-443 SPI, OH-444 the page bench, OH-445 sbi and cbi on TIFR0, OH-446 pin interrupts.
- [x] In core/avr, a mapped PINx reads the level on each pin (its PORTx bit for an output, what drives it or its pull-up for an input) through in, lds, ld, sbis and sbic, and writing it toggles only the PORTx bits written: tests/avr/test_ports.py passes, and fails on the core as it was.
- [x] On the Uno every header pin reads high when driven high and low when driven low, with no other pin moving, and a pin the header does not carry is refused: tests/avr/test_uno_board.py passes.
- [x] A compiled Arduino sketch's digitalRead sees a driven pin, an INPUT_PULLUP pin and its own output, and shiftIn returns the byte clocked in: tests/avr/test_arduino_sketch.py passes, and its new tests fail on the core as it was.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master, but for check_layering, check_board_contract and check_part_schemas, which say SKIPPED here because this machine has no PICSimLab source.

**Note 2026-12-24:** Plan, confirmed by an opus critic 2026-12-24 with five changes, all taken. core/avr grows a Port (PINx, DDRx, PORTx) mapped by map_port and driven by drive_port, ABI 5; sbi and cbi go through one Cpu::write_bit so that sbi on PINx toggles one bit and cbi none; the board gets drive_gpio, keyed by HEADER's (port, bit) so that A4 and SDA cannot be driven two ways. It is not named drive_pins, which would put the board on the page bench before it states input levels: that is OH-444. Not modelled and said so in the code: MCUCR's PUD, the synchronizer's delay, and the level of a pad a timer or the USART holds.

**Note 2026-12-24:** Input pins are built. PINB, PINC and PIND read the level on the pin, writing them toggles PORTx, and drive_gpio in webui/boards/atmega328p.py says what is wired to the header. Checked by breaking a copy of the core and board nine ways: each break fails at least one test. The page does not offer the header's pins as inputs yet; that is OH-444.

**Note 2026-12-24:** For the holders of two tickets split out of this one, found by the review and left out of their tickets because they hold them. OH-444: the docstring of test_a_board_whose_supply_states_no_input_levels_gets_no_inputs in tests/webui/test_circuit.py says the Uno's PINx are a stored zero, which stopped being true here. OH-440: while a bit of DIDR0 is set, that pad's PINC bit reads zero on the part; core/avr/cpu.h's Port says it is not modelled.
