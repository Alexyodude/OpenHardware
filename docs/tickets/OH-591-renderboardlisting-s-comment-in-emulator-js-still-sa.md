---
id: OH-591
title: renderBoardListing's comment in emulator.js still says riscv32 has no disassembler
status: done
priority: P2
owner: worker/oh-591
created: '2026-12-25'
---

The comment over `renderBoardListing` in `webui/static/emulator.js` (about line 1166) says "`riscv32` is built and has no disassembler today". It has one, `core/riscv32/disasm.py`; the core without one is `avr`, the Arduino Uno's. It is the page's half of OH-553, which corrects the same sentence in `webui/api.py`. Found by the review of OH-553.

Say `avr`, the Arduino Uno's core, in place of `riscv32`; no behaviour changes. No claim is made here because OH-536 holds `webui/static/emulator.js`: once OH-536 is done or gives the file up, claim it and make the edit. Any other ticket that edits `webui/static/emulator.js` first may take this with it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## The patch

It changes one comment in `webui/static/emulator.js` and no code. Apply it with `git apply --3way`.

```diff
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 232e89e9..665cd2d5 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -1163,9 +1163,10 @@ function renderBoardFlags(flags) {
  *
  *  **An empty listing is not the same as a core that cannot disassemble**, and
  *  that is why `listing.present` is on the wire — the same distinction
- *  `uart.present` draws. `riscv32` is built and has no disassembler today, so
- *  this is a live case: the board still steps and its registers still read,
- *  and saying so beats an empty pane that reads as "no code here". */
+ *  `uart.present` draws. `avr`, the Arduino Uno's core, is built and has no
+ *  disassembler today, so this is a live case: the board still steps and its
+ *  registers still read, and saying so beats an empty pane that reads as "no
+ *  code here". */
 function renderBoardListing(listing) {
   const host = $("listing");
   if (!listing.present) {
```

## Milestones

- [x] 1. The corrected comment is written as a patch that applies to origin/master and changes only the comment over `renderBoardListing` in `webui/static/emulator.js`
- [x] 2. Each core the new comment names is as it says, and tests/webui/test_emulator_session.py and test_editor.py pass with the patch
- [x] 3. A reviewer who did not write the patch approves it
- [x] 4. The corrected comment is on origin/master, in `webui/static/emulator.js`

**Note 2026-12-25:** Milestones 1 to 3 ticked; blocked on OH-536, which holds webui/static/emulator.js and is in progress. 1: `git apply --check` takes the patch above, read back out of this ticket, on master; it replaces three comment lines with four and changes no code. 2: core/avr has no disasm.py and core/riscv32 has; tests/webui/test_emulator_session.py and test_editor.py give 31 passed and 6 skipped (no avr-gcc) with the patch, and the first of them fails the day avr gains the module. No test reads the comment itself. 3: an architect reviewer approved it and found no other such sentence in webui/static. Once OH-536 is done or gives webui/static/emulator.js up: claim it with `tickets set --touch`, apply the patch, run those two files (build the cores first), land, tick 4 and set this done. The branches queued for the same file (oh-503-owner, oh-511-owner, oh-528-owner, oh-547-owner) still carry the stale comment, so any of them may take the patch along. The same sentence in webui/api.py is OH-553, waiting on OH-161.

**Note 2026-12-29:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims webui/static/emulator.js.

**Note 2026-12-30:** The sweep's note was overtaken: OH-511 claimed webui/static/emulator.js on master on 2026-12-30, before this ticket was taken. The patch still applies on master and on oh-511-owner. OH-511's worker has been asked to take it along; otherwise this ticket claims the file once OH-511 is done.

**Note 2026-12-30:** Done: landed as c961b6b2, taken along by OH-511, which held webui/static/emulator.js. The landed diff is the reviewed patch, comment lines only, and an architect reviewer approved it again. On that master tests/webui/test_emulator_session.py gives 14 passed, and test_editor.py 17 passed and 6 skipped (no avr-gcc). The same sentence in webui/api.py is still OH-553's.
