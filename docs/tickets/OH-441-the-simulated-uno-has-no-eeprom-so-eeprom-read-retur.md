---
id: OH-441
title: The simulated Uno has no EEPROM, so EEPROM.read returns zero and a second EEPROM.write
  hangs
status: in-progress
priority: P2
owner: worker/oh-441
created: '2026-12-24'
touches:
- tests/avr/test_eeprom.py
- tests/avr/arduino/eeprom.cpp
---

Split out of OH-435. EECR, EEDR and EEARL/EEARH are plain bytes in core/avr. A read strobes EERE and takes EEDR, which holds whatever was last put there. A write sets EEPE and the next access polls it until the hardware clears it, so the second access never returns. Measured 2026-12-24: one EEPROM.write in setup() returned, and a second one had not after 3,000,000 instructions. Needs: 1 KB that starts erased at 0xFF, EERE, the EEMPE then EEPE sequence, and a decision, written down, on whether the contents survive a reset and a reload (on the part they do). Done when a compiled sketch reads 0xFF from a fresh cell, writes a value, reads it back, and carries on. Files it needs: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.

## Milestones

- [ ] In core/avr, a mapped EEPROM starts erased at 0xFF, EERE reads the cell EEAR names into EEDR, EEPE writes only within four clocks of EEMPE and clears itself after a stated time, and EEPM's erase-only and write-only modes do what they say: tests/avr/test_eeprom.py passes, and fails on the core as it was.
- [ ] The EEPROM ready interrupt fires while EERIE and I are set and no write is in progress: a test in tests/avr/test_eeprom.py passes.
- [ ] What survives a reset and a reload is decided and written down in the code, and tests in tests/avr/test_eeprom.py hold it.
- [ ] A compiled Arduino sketch reads 0xFF from a fresh cell, writes twice, reads both back and carries on: a test in tests/avr/test_eeprom.py passes, and fails on the core as it was.
- [ ] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's change in it.

**Note 2026-12-24:** OH-435 holds core/avr and webui/boards/atmega328p.py while it lands the input pins. This ticket claims only its new test files until they are free; its core change is built on OH-435's commit in the meantime and does not land before it.
