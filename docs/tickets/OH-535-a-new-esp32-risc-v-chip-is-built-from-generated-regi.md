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

- [x] 1. `tools/import_svd.py` reads Espressif's pinned C6 and H2 files, and a flipped offset, field, reset and a `derivedFrom` are each caught by a named test
- [x] 2. The H2's register facts are generated, and `--check` and a test hold each to ESP-IDF v5.5's headers, the wrong `FUNC_IN_SEL_CFG` resets included
- [x] 3. `webui/boards/esp32_riscv.py` on the C6's facts makes the same `install` calls as `esp32c6.py`
- [x] 4. The two agree on real cores in registers, results and error text, given the same pins, volts, I2C traffic and refusals
- [x] 5. The ESP32-H2 is in the catalogue, runs code on the RV32 core, and refuses an absent pad (GPIO6) by name
- [x] 6. `tools/checkall.py` and the full pytest pass, or fail only where master does

**Note 2026-12-25:** Built. `tools/checkall.py` passes: 12 rows, 3 of them
SKIPPED for want of a PICSimLab source checkout, and the full pytest among the
rest. 23 mutants of the importer, the shared module and the H2 were each caught
by a named test, and so were two that Codex added. No sketch has run on an
ESP32-H2 here and no board of one can be loaded: that is OH-536.

**Note 2026-12-25:** Worked as a duel by hand: `moi-duel` is not installed here,
so Codex's half was three `codex exec -s read-only` runs.
- Round 1, the approach: proceed with changes. Taken: H2 tests with literal
  addresses that do not lean on the C6, sources beside the I2C and matrix
  constants, GPIO27's `3*` reset, pads held as a set and not a range. Refused:
  an 8 MiB flash window. The TRM (4.3.3.1), `soc.h` and the linker script all
  give 16 MiB, and Codex agreed on its second reading.
- Round 2, the diff: six findings, four fixed. The importer dropped a
  peripheral's own `resetValue` without a word, checked SCL's input reset and
  not SDA's, two H2 tests passed with a wrong pad reset and a doubled ADC gain,
  and the plan said the GPIO blocks match when `--compare` lists differences.
- Two are not fixed here. The H2's `PCR_I2C0_CONF` has a read-only READY bit
  the core cannot hold; that is written beside the mapping. And a WRITE stops
  at a NACK even with ACK checking off, which `esp32c6.py` does too, so both
  change together in a ticket of their own.
- Round 3 checked those replies; its last four points are fixed.

**Note 2026-12-25:** `esp32h2.py` has no `CPU_HZ`. `test_clock.py` asks the
comments in `clock.js` and `emulator.js` to point at every module that has one,
those comments are about boards a page can load, and OH-161 holds
`emulator.js`. The board's ticket adds `CPU_HZ = CHIP.cpu_hz` and the pointers;
the plan says so.

**Note 2026-12-25:** At 3150da8a: tools/checkall.py passes all 12 checks, 3 of them SKIPPED for want of a PICSimLab source checkout. An opus architect approved every acceptance criterion after one rejection, which was an edit to OH-536's ticket file since taken out. The cleanup pass found no dead names and changed nothing. Two follow-ups get tickets of their own: a WRITE that stops at a NACK with ACK checking disabled, and docs/esp-idf-reference.md not listing components/soc/esp32h2.
