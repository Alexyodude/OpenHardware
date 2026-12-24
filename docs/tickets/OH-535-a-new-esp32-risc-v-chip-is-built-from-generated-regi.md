---
id: OH-535
title: A new ESP32 RISC-V chip is built from generated register facts and one shared
  behaviour module, tried on the ESP32-H2
status: in-progress
priority: P1
owner: worker/oh-535
created: '2026-12-25'
touches:
- tools/import_svd.py
- webui/boards/esp32_riscv.py
- webui/boards/esp32h2_regs.py
- webui/boards/esp32h2.py
- webui/boards/catalogue.py
- webui/boards/contract.py
- tests/rules/test_import_svd.py
- tests/webui/test_esp32_riscv.py
- tests/webui/test_esp32h2_board.py
- tests/webui/test_board_catalogue.py
- rules/licence-hygiene.md
- docs/features/chip-library.md
- docs/superpowers/plans/2026-12-25-chip-library.md
avoid:
- webui/boards/esp32c3.py
- webui/boards/esp32c5.py
- webui/boards/esp32c6.py
---

The owner asked for this on 2026-12-25. The C3, C5 and C6 are three
hand-written files of about 520 lines of code, 14 of 18 functions the same
between the C5 and C6, and a fourth chip would be a fourth copy. Slices 1 to 3
of docs/superpowers/plans/2026-12-25-chip-library.md: an importer that reads
Espressif's published SVD files, compares chips and writes a chip's register
facts; one behaviour module, held to esp32c6.py; and the ESP32-H2 on both.
Done when tests/rules/test_import_svd.py, tests/webui/test_esp32_riscv.py and
tests/webui/test_esp32h2_board.py pass. No board and no compiled sketch: that
is the next ticket.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [ ] 1. `tools/import_svd.py` reads Espressif's pinned C6 and H2 files, and a flipped offset, field, reset and a `derivedFrom` are each caught by a named test
- [ ] 2. The H2's register facts are generated, and `--check` and a test hold each to ESP-IDF v5.5's headers, the wrong `FUNC_IN_SEL_CFG` resets included
- [ ] 3. `webui/boards/esp32_riscv.py` on the C6's facts makes the same `install` calls as `esp32c6.py`
- [ ] 4. The two agree on real cores in registers, results and error text, given the same pins, volts, I2C traffic and refusals
- [ ] 5. The ESP32-H2 is in the catalogue, runs code on the RV32 core, and refuses an absent pad (GPIO6) by name
- [ ] 6. `tools/checkall.py` and the full pytest pass, or fail only where master does
