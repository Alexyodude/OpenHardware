---
id: OH-553
title: listing_view's docstring still says riscv32 has no disasm module
status: in-progress
priority: P2
owner: worker/oh-553
created: '2026-12-25'
---

The docstring of `listing_view` in `webui/api.py` (about line 1272) says riscv32 is built and has no `disasm` module. It has one, `core/riscv32/disasm.py`, and `listing_view` shows its listing. Found by the code review of OH-303.

Correct the sentence to what the function does today; no behaviour changes. No claim is made here because OH-161 holds `webui/api.py`: once OH-161 is done or gives the file up, claim it and make the edit. Any other ticket that edits `webui/api.py` first may take this with it.

**Note 2026-12-25:** Skipped in a batch of small tickets (2026-12-25) and set P2: the sentence to correct is in webui/api.py, which OH-161 (in progress) still claims. Nothing was changed. It waits for OH-161.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [ ] 1. The corrected sentence is written as a patch that applies to origin/master and changes `listing_view`'s docstring in `webui/api.py` and no code
- [ ] 2. Each core the new sentence names is as it says, and tests/webui/test_emulator_session.py passes with the patch
- [ ] 3. A reviewer who did not write the patch approves it
- [ ] 4. The corrected sentence is on origin/master, in `webui/api.py`
