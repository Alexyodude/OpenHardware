---
id: OH-562
title: An address past 32 bits is cut short, so a board loads an image at a base it
  does not have
status: in-progress
priority: P2
owner: worker/oh-562
created: '2026-12-25'
touches:
- core/cortexm0/abi.py
- tests/webui/test_wide_addresses.py
---

Found by OH-548, which gave every core's load path odd, negative and over-wide addresses. `/api/board/load` for an XIAO-RP2040-DIP at base `0x110000100` answers 200: the image goes to `0x10000100`, the board enters there and runs, and its report lists a segment at 4563403008 (`0x110000100`). An XIAO-ESP32-C3-DIP at `0x142000000` loads too, and reports its entry as `0x142000000`, an address no 32-bit core has. So do a SAMD21, an RP2040 and an nRF52840 at `1 << 32`, `1 << 64` and `1 << 70` where the low 32 bits are on their map, and an ESP32-C3, C5 or C6 with a `vector_table` of `0x142000000`. The AVR refuses each base like these, and its machine ignores a `vector_table`. The two boards were posted to a live server; the rest went through `load_firmware`.

The cause is `in_range` in `core/cortexm0/abi.py` and `core/riscv32/abi.py`. Each passes the address to a `c_uint32` argument, and ctypes keeps the low 32 bits without a word, so `refuses` in each core's `machine.py` hears that a wrong address is on the map. `write_block`, `read_block`, `is_mapped` and the word and halfword calls beside them take an address the same way. OH-467 closed the same hole in the AVR, and `core/avr/abi.py` is the model: `write_program_block` there checks `0 <= address < 1 << 32` before the call.

The better fix is probably the check in the bindings, since every caller goes through them, and not only in `refuses`.

`core/cortexm0/abi.py` is unclaimed. `core/riscv32/abi.py` is claimed by OH-161, so this ticket claims nothing yet and the RISC-V half waits for that one.

Done when a test posts an image at `0x110000100` for an RP2040 board and at `0x142000000` for an ESP32-C3 board and gets a 400 naming the address, when the same is true of a vector table past 32 bits, and when a direct test of each binding shows that an address past 32 bits or below zero is never answered for its low 32 bits.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [ ] 1. A test posts an image at `0x110000100` for an XIAO-RP2040-DIP to `/api/board/load` on a live server and gets a 400 naming that address, and fails on the code before
- [ ] 2. A direct test of the Cortex-M binding shows each memory call and each question about an address refusing one past 32 bits or below zero, never answering for its low 32 bits, and fails on the code before
- [ ] 3. The RISC-V half is written and passes the same tests for an ESP32-C3 at `0x142000000`, its `vector_table` included, on `core/riscv32/abi.py` as it is today; if OH-161 still claims that file, it is kept here as a patch and the tests wait as strict xfails
- [ ] 4. tests/cortexm0, tests/riscv32 and tests/webui pass with the change, or fail only where its base does
- [ ] 5. A reviewer who did not write the change approves it
- [ ] 6. The change is on origin/master
