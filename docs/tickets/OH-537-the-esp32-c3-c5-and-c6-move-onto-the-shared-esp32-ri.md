---
id: OH-537
title: The ESP32-C3, C5 and C6 move onto the shared ESP32 RISC-V module
status: in-progress
priority: P2
owner: worker/oh-537
created: '2026-12-25'
---

OH-535 adds `webui/boards/esp32_riscv.py`, one behaviour module for these
chips, and leaves the three hand-written files as they are because OH-161
claims them. They are then the copies: nine commits have already had to change
all three together. Move each onto the shared module, one chip a commit, its
own tests unchanged. The C5 breaks two constants the module holds as shared,
the plain-GPIO output select (256 against 128) and its mask (9 bits against
8), and `espressif/svd` publishes no file for it, so those become fields and
its facts stay hand-written.

Blocked until OH-535 lands and OH-161 gives the three files back.

## Milestones

- [ ] An ESP32-C6 is installed by the shared module with the same core calls, in the same order, as the hand-written `esp32c6.py` made, and answers each I2C, pin, voltage, time and UART case the same; a test holds it to a recording taken before the move, and fails when the shared module is changed
- [ ] The same for the ESP32-C5, whose output select (256), mask (9 bits) and other differences are fields, with its facts still hand-written
- [ ] The same for the ESP32-C3
- [ ] No file under `tests/riscv32/` changes, and every test of the three chips and their boards passes
- [ ] None of `esp32c3.py`, `esp32c5.py` and `esp32c6.py` holds a copy of `serve_i2c`, `i2c_pad`, `adc_code` or an `install_*` body, and a test holds that
- [ ] An opus reviewer who did not write the change approves it, one chip a commit
- [ ] The change is on origin/master, or, while OH-161 and OH-544 claim its files, it applies to origin/master from the branch this ticket names and its tests pass from there

**Note 2026-12-25:** Reopened by MOI's blocked sweep: what it waited on holds: OH-535 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-537: webui/boards/esp32c3.py, esp32c5.py and esp32c6.py are still in OH-161's touches (in-progress). The blocked sweep reopened it because OH-535 is done, but the second wait, OH-161 giving the three files back, does not hold. OH-544 (blocked) also claims webui/boards/esp32_riscv.py, the module the chips move onto. No source file changed.
