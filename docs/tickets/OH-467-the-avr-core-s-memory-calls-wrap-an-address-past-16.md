---
id: OH-467
title: The AVR core's memory calls wrap an address past 16 bits, and a tiny data space
  is written past its end
status: done
priority: P2
owner: worker/oh-467
created: '2026-12-24'
touches:
- tests/avr/test_memory_calls.py
- tests/webui/test_board_runtime_contract.py
- core/avr/abi.py
- core/avr/abi.h
- core/avr/cpu.cc
- core/avr/cpu.h
- webui/boards/atmega328p.py
---

Found by the review of OH-448, which fixed the same thing in map_timer, map_usart and map_timer16. First, read_data, write_data and write_program in core/avr/abi.py hand their addresses straight to ctypes, which keeps the low 16 or 32 bits. Measured 2026-12-24 on a machine of 0x4000 words and 0x900 bytes: write_data(0x10100, 7) writes 0x100, read_data(0x10100) reads it back, and write_program(2**32, 0x1234) writes word 0; write_data(0x900, 1) is a MemoryFault, as each of those should be. read_program was not tried. A value is cut the same way: write_data(0x100, 0x1FF) stores 0xFF, so decide whether that is wanted. Second, by reading only: Cpu::reset calls set_sp whenever the data space is not empty, and set_sp, sreg and set_sreg index data_ at 0x5D to 0x5F without a check, so configure with fewer than 0x60 bytes of data writes past its end. No board does that. Third, the docstring of install in webui/boards/atmega328p.py says configure drops timers 1 and 2, the ports, the TWI and the EEPROM; since OH-448 it drops timer 0 and the USART too, so it is everything mapped. Done when each call raises MemoryFault for an address outside its space, including one ctypes would cut to a good one, a data space too small for SREG is refused, each with a test in tests/avr that fails without it, and the docstring says so. Files it needs: core/avr/abi.py, core/avr/cpu.cc, core/avr/cpu.h, webui/boards/atmega328p.py and a test under tests/avr. They are not claimed here, because OH-440 and OH-448 hold them on 2026-12-24 and the claim check refuses a second claim: take this once the AVR queue has landed.

## Milestones

- [x] `read_data`, `write_data`, `read_program`, `write_program` and `write_program_block` raise MemoryFault for an address outside their space, including one that is good once cut to the width ctypes passes, and change nothing: tests in tests/avr/test_memory_calls.py pass, and fail on the binding as it was.
- [x] A value wider than the byte or word it is written to is refused with AbiError and not cut: a test there passes, and fails on the binding as it was.
- [x] `configure` refuses a data space too small to hold SREG, in the binding and in the core, and leaves the machine as it was: a test for each passes, and fails without it.
- [x] The docstring of `install` in webui/boards/atmega328p.py says `configure` drops everything mapped.
- [x] The whole suite and tools/checkall.py pass on the change rebased onto origin/master.

**Note 2026-12-24:** Skipped by batch-oh-463 on 2026-12-24, nothing changed. The fix needs core/avr/abi.py, cpu.cc and cpu.h, which OH-448 holds, and webui/boards/atmega328p.py, which OH-440 holds. Take it once both are done.

**Note 2026-12-24:** OH-448 and OH-440 are done, so this ticket holds the core files for one short turn. The fix is written on OH-440's commit, reviewed twice, and lands next; the tickets in the landing order go on after it. It changes no ABI version.

**Note 2026-12-24, what was decided:** A value too wide for its cell is refused with AbiError and not cut: nothing in the repository relied on the cutting, and `drive_port` already refused one. `read_io` and `write_io` had the same fault, `read_io(-1)` answering r31, and are fixed here too. `configure` also refuses more than 65,536 bytes of data or 2^22 words of program. A machine nobody configured now has 0x60 bytes, because reading its SREG ended the process. No ABI version changes. `reg`, `set_reg` and `pc` wrap as well, and are OH-472. The whole suite passed on this PC; checkall's three checkers that read PICSimLab's source skipped, as there is no checkout of it here.

**Note 2026-12-24, done:** On origin/master as 3b3a1d2a.
