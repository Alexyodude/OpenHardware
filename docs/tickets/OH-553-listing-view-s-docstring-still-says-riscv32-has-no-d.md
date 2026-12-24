---
id: OH-553
title: listing_view's docstring still says riscv32 has no disasm module
status: open
priority: P3
created: '2026-12-25'
---

The docstring of `listing_view` in `webui/api.py` (about line 1272) says riscv32 is built and has no `disasm` module. It has one, `core/riscv32/disasm.py`, and `listing_view` shows its listing. Found by the code review of OH-303.

Correct the sentence to what the function does today; no behaviour changes. No claim is made here because OH-161 holds `webui/api.py`: once OH-161 is done or gives the file up, claim it and make the edit. Any other ticket that edits `webui/api.py` first may take this with it.
