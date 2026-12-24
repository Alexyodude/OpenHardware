---
id: OH-467
title: The AVR core's memory calls wrap an address past 16 bits, and a tiny data space
  is written past its end
status: open
priority: P2
created: '2026-12-24'
---

Found by the review of OH-448, which fixed the same thing in map_timer, map_usart and map_timer16. First, read_data, write_data and write_program in core/avr/abi.py hand their addresses straight to ctypes, which keeps the low 16 or 32 bits. Measured 2026-12-24 on a machine of 0x4000 words and 0x900 bytes: write_data(0x10100, 7) writes 0x100, read_data(0x10100) reads it back, and write_program(2**32, 0x1234) writes word 0; write_data(0x900, 1) is a MemoryFault, as each of those should be. read_program was not tried. A value is cut the same way: write_data(0x100, 0x1FF) stores 0xFF, so decide whether that is wanted. Second, by reading only: Cpu::reset calls set_sp whenever the data space is not empty, and set_sp, sreg and set_sreg index data_ at 0x5D to 0x5F without a check, so configure with fewer than 0x60 bytes of data writes past its end. No board does that. Third, the docstring of install in webui/boards/atmega328p.py says configure drops timers 1 and 2, the ports, the TWI and the EEPROM; since OH-448 it drops timer 0 and the USART too, so it is everything mapped. Done when each call raises MemoryFault for an address outside its space, including one ctypes would cut to a good one, a data space too small for SREG is refused, each with a test in tests/avr that fails without it, and the docstring says so. Files it needs: core/avr/abi.py, core/avr/cpu.cc, core/avr/cpu.h, webui/boards/atmega328p.py and a test under tests/avr. They are not claimed here, because OH-440 and OH-448 hold them on 2026-12-24 and the claim check refuses a second claim: take this once the AVR queue has landed.

**Note 2026-12-24:** Skipped by batch-oh-463 on 2026-12-24, nothing changed. The fix needs core/avr/abi.py, cpu.cc and cpu.h, which OH-448 holds, and webui/boards/atmega328p.py, which OH-440 holds. Take it once both are done.
