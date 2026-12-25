---
id: OH-537
title: The ESP32-C3, C5 and C6 move onto the shared ESP32 RISC-V module
status: open
priority: P2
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

**Note 2026-12-25:** Reopened by MOI's blocked sweep: what it waited on holds: OH-535 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-537: webui/boards/esp32c3.py, esp32c5.py and esp32c6.py are still in OH-161's touches (in-progress). The blocked sweep reopened it because OH-535 is done, but the second wait, OH-161 giving the three files back, does not hold. OH-544 (blocked) also claims webui/boards/esp32_riscv.py, the module the chips move onto. No source file changed.
