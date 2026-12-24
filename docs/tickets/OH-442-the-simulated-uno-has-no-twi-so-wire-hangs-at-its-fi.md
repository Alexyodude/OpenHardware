---
id: OH-442
title: The simulated Uno has no TWI, so Wire hangs at its first transmission
status: done
priority: P2
owner: worker/oh-442
created: '2026-12-24'
touches:
- tests/avr/test_twi.py
- core/avr/cpu.h
- core/avr/exec.cc
- core/avr/abi.h
- core/avr/abi.cc
- core/avr/abi.py
- tests/avr/arduino/scanner.cpp
- tests/avr/test_arduino_sketch.py
- tests/avr/test_uno_board.py
- tests/avr/test_ports.py
- tests/avr/test_usart.py
- tests/avr/test_datasheet_edges.py
- core/avr/cpu.cc
- tests/avr/test_timer.py
- webui/boards/atmega328p.py
---

Split out of OH-435. Wire is driven wholly by the TWI interrupt (libraries/Wire/src/utility/twi.c), and core/avr has no TWI: TWCR is a plain byte and no TWI vector is ever taken, so endTransmission() waits on twi_state forever, its timeout being off by default. Measured 2026-12-24: a sketch had not returned from it after 3,000,000 instructions. Needs: TWCR, TWSR, TWDR, TWBR and the interrupt, with at the least the answer of an empty bus, an address not acknowledged (status 0x20), so that an I2C scanner sketch finishes and finds nothing. A simulated device on the bus is a further step. Done when a compiled sketch's Wire.beginTransmission(0x3C); Wire.endTransmission() returns 2, address NACK. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.

## Milestones

- [x] In core/avr, a START and then an address on an empty bus set TWINT with status 0x08 and then 0x20 (0x48 for a read), a second START without a STOP reports 0x10, and a STOP clears TWSTO and does not set TWINT: tests/avr/test_twi.py passes, and fails on the core as it was.
- [x] The TWI vector is taken when TWINT, TWIE and I are set, TWINT stays set until the program writes a one to it, and a timer 0 overflow pending at the same time goes first: tests in tests/avr/test_twi.py pass.
- [x] A compiled Arduino sketch's Wire.beginTransmission(0x3C); Wire.endTransmission() returns 2, and a scanner over every address finishes and finds nothing: tests in tests/avr/test_arduino_sketch.py pass, and fail on the core as it was.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's change in it.

**Note 2026-12-24:** OH-435 holds core/avr and webui/boards/atmega328p.py while it lands the input pins, and OH-436 to OH-440 wait for the same files. This ticket claims only its new test files until they are free; its core change is built on OH-435's commit in the meantime and does not land before it.

**Note 2026-12-24:** OH-435 is done, so the files are claimed here. core/avr/cpu.cc and webui/boards/atmega328p.py are not: OH-445 and OH-437 hold them, both near landing, and this change lands after them. The new sketch is tests/avr/arduino/scanner.cpp and its tests sit beside the other sketches' in tests/avr/test_arduino_sketch.py.

**Note 2026-12-24:** The change is written and in review. OH-436 (timer 2) edits the same core files and has agreed to land after this one and take the next ABI number.

**Note 2026-12-24:** OH-445 is done and OH-437 let go of the board file, so both are claimed here and the change is rebased onto them. The whole suite passes on it, and so does every checker of tools/checkall.py except check_layering, check_board_contract and check_part_schemas, which say SKIPPED because no PICSimLab source is on this machine. An empty bus is all this models: a simulated device to find on it is still a further step.

**Note 2026-12-24:** Landing came back once, after the code was already on origin/master: the push that sets this ticket done stopped at tests/rules/test_build_core.py, because the rebase had rewritten core/avr/cpu.h after libavr was built. No code was at fault. `python tools/build_core.py` after each rebase clears it. The reviewer also ran the three checkers that skip on this machine against a fresh PICSimLab clone (7a863de), and all three pass.
