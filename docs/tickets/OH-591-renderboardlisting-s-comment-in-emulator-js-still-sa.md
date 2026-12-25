---
id: OH-591
title: renderBoardListing's comment in emulator.js still says riscv32 has no disassembler
status: open
priority: P2
created: '2026-12-25'
---

The comment over `renderBoardListing` in `webui/static/emulator.js` (about line 1166) says "`riscv32` is built and has no disassembler today". It has one, `core/riscv32/disasm.py`; the core without one is `avr`, the Arduino Uno's. It is the page's half of OH-553, which corrects the same sentence in `webui/api.py`. Found by the review of OH-553.

Say `avr`, the Arduino Uno's core, in place of `riscv32`; no behaviour changes. No claim is made here because OH-536 holds `webui/static/emulator.js`: once OH-536 is done or gives the file up, claim it and make the edit. Any other ticket that edits `webui/static/emulator.js` first may take this with it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
