---
id: OH-553
title: listing_view's docstring still says riscv32 has no disasm module
status: blocked
priority: P2
created: '2026-12-25'
---

The docstring of `listing_view` in `webui/api.py` (about line 1272) says riscv32 is built and has no `disasm` module. It has one, `core/riscv32/disasm.py`, and `listing_view` shows its listing. Found by the code review of OH-303.

Correct the sentence to what the function does today; no behaviour changes. No claim is made here because OH-161 holds `webui/api.py`: once OH-161 is done or gives the file up, claim it and make the edit. Any other ticket that edits `webui/api.py` first may take this with it.

**Note 2026-12-25:** Skipped in a batch of small tickets (2026-12-25) and set P2: the sentence to correct is in webui/api.py, which OH-161 (in progress) still claims. Nothing was changed. It waits for OH-161.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## The patch

It changes the one sentence in `webui/api.py` and no code. Apply it with `git apply --3way`.

```diff
diff --git a/webui/api.py b/webui/api.py
index b5894f82..767e6c9a 100644
--- a/webui/api.py
+++ b/webui/api.py
@@ -1269,8 +1269,9 @@ def listing_view(runtime: Runtime, cpu: Core, at: int,
     **A core with no disassembler says so, exactly as a board with no UART
     does.** An empty listing reads as "there is no code there", which is a
     claim about the image; `present: false` is a claim about this repository,
-    and they are different facts. `riscv32` is built and has no `disasm` module
-    today, so this is a live case rather than a hypothetical.
+    and they are different facts. `avr`, the Arduino Uno's core, is built and
+    has no `disasm` module today, so this is a live case rather than a
+    hypothetical.
 
     **The address is flat, and that is a board-shaped assumption rather than a
     universal one.** `core/cortexm0/disasm.py` takes `(cpu, address, count)`;
```

## Milestones

- [x] 1. The corrected sentence is written as a patch that applies to origin/master and changes `listing_view`'s docstring in `webui/api.py` and no code
- [x] 2. Each core the new sentence names is as it says, and tests/webui/test_emulator_session.py passes with the patch
- [x] 3. A reviewer who did not write the patch approves it
- [ ] 4. The corrected sentence is on origin/master, in `webui/api.py`

**Note 2026-12-25:** Milestones 1 to 3 ticked; blocked on OH-161, which holds webui/api.py. 1: `git apply --check` takes the patch above on master, and the file's syntax tree is the same before and after but for listing_view's docstring. 2: core/avr has no disasm.py and core/riscv32 has; tests/webui/test_emulator_session.py gives 14 passed with the patch, and its test of which cores have the module fails the day avr gains one. No test reads the sentence itself. 3: an architect reviewer approved it. Once OH-161 is done or gives webui/api.py up: claim webui/api.py with `tickets set --touch`, apply the patch, run tests/webui/test_emulator_session.py (build the cores first), land, tick 4 and set this done. The same stale sentence in webui/static/emulator.js is OH-591, waiting on OH-536.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/api.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
