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
- core/avr/cpu.h
- core/avr/cpu.cc
- core/avr/exec.cc
- core/avr/abi.h
- core/avr/abi.cc
- core/avr/abi.py
- core/avr/machine.py
- webui/boards/atmega328p.py
- tests/avr/test_ports.py
---

Split out of OH-435. EECR, EEDR and EEARL/EEARH are plain bytes in core/avr. A read strobes EERE and takes EEDR, which holds whatever was last put there. A write sets EEPE and the next access polls it until the hardware clears it, so the second access never returns. Measured 2026-12-24: one EEPROM.write in setup() returned, and a second one had not after 3,000,000 instructions. Needs: 1 KB that starts erased at 0xFF, EERE, the EEMPE then EEPE sequence, and a decision, written down, on whether the contents survive a reset and a reload (on the part they do). Done when a compiled sketch reads 0xFF from a fresh cell, writes a value, reads it back, and carries on. Files it needs: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.

## Milestones

- [x] In core/avr, a mapped EEPROM starts erased at 0xFF, EERE reads the cell EEAR names into EEDR, EEPE writes only within four clocks of EEMPE and clears itself after a stated time, and EEPM's erase-only and write-only modes do what they say: tests/avr/test_eeprom.py passes, and fails on the core as it was.
- [x] The EEPROM ready interrupt fires while EERIE and I are set and no write is in progress: a test in tests/avr/test_eeprom.py passes.
- [x] What survives a reset and a reload is decided and written down in the code, and tests in tests/avr/test_eeprom.py hold it.
- [x] A compiled Arduino sketch reads 0xFF from a fresh cell, writes twice, reads both back and carries on: a test in tests/avr/test_eeprom.py passes, and fails on the core as it was.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's change in it.

**Note 2026-12-24:** OH-435 holds core/avr and webui/boards/atmega328p.py while it lands the input pins. This ticket claims only its new test files until they are free; its core change is built on OH-435's commit in the meantime and does not land before it.

**Note 2026-12-24, later:** the change is written, committed on the branch oh-441 of its own worktree, and not on master. Checked there, on OH-435's commit: tests/avr passes, the compiled sketch included; the new tests fail on the core as it was, where the sketch prints one line of its three and then hangs; and each of the faults put into cpu.cc by hand was caught by tests/avr/test_eeprom.py. The first four milestones are ticked on that. Decided: a reset keeps the cells, as the part does, and a load starts them erased, because a load builds a new machine. What it waits for is files others hold: core/avr/cpu.cc and tests/avr/test_timer.py (OH-445), webui/boards/atmega328p.py (OH-437), and core/avr/{cpu.h,exec.cc,abi.h,abi.cc,abi.py} with tests/avr/{test_ports,test_arduino_sketch,test_usart,test_datasheet_edges}.py (OH-442). It raises the core's ABI number by one, as those do, so whoever lands later renumbers.

**Note 2026-12-24:** An opus architect approved the change on branch oh-441. Its findings are fixed there: a byte stored in the four registers before the EEPROM was mapped could name a cell outside it, or leave EEPE set for good. It lands after OH-437, OH-442, OH-436 and OH-438, in the order OH-436 records, and takes the next ABI version after OH-438's. OH-436 turns the choice of interrupt into one list sorted by vector, so EE_READY becomes a row in that list. This ticket claims the core and board files once those four are done.

**Note 2026-12-24:** The four are done, and the change is one commit on OH-438's: the EEPROM's interrupt is a row in OH-436's list, the core's ABI is 9, and `python3 tools/checkall.py` exits 0 on it with the compiled sketches run. Three of its checkers skipped, because this machine has no PICSimLab source. The page cannot yet reset a loaded board, so nothing there shows the cells surviving one; that is OH-455.
