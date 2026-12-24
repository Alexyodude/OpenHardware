---
id: OH-441
title: The simulated Uno has no EEPROM, so EEPROM.read returns zero and a second EEPROM.write
  hangs
status: open
priority: P2
created: '2026-12-24'
---

Split out of OH-435. EECR, EEDR and EEARL/EEARH are plain bytes in core/avr. A read strobes EERE and takes EEDR, which holds whatever was last put there. A write sets EEPE and the next access polls it until the hardware clears it, so the second access never returns. Measured 2026-12-24: one EEPROM.write in setup() returned, and a second one had not after 3,000,000 instructions. Needs: 1 KB that starts erased at 0xFF, EERE, the EEMPE then EEPE sequence, and a decision, written down, on whether the contents survive a reset and a reload (on the part they do). Done when a compiled sketch reads 0xFF from a fresh cell, writes a value, reads it back, and carries on. Files it needs: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.
