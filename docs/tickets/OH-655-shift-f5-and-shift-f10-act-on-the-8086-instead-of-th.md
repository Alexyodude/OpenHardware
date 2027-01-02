---
id: OH-655
title: Shift+F5 and Shift+F10 act on the 8086 instead of the browser
status: blocked
priority: P2
owner: worker/oh-655
created: '2026-12-25'
---

The Shift+F5 half was found by OH-649's reviewer. Both halves were then run on 2026-12-25 with real key presses in a windowed Chromium, on the page webui/emulator_server.py serves, with OH-649's patch in.

In a browser Shift+F5 reloads the page without its cache, and Shift+F10 opens the context menu, which is how a keyboard without a menu key opens it. The `keydown` handler in `wire` in webui/static/emulator.js looks at F5 and F10 and not at Shift. So Shift+F5 asked for /api/run and did not reload, and Shift+F10 asked for /api/step. The default of both was prevented.

OH-649's patch gives a key held with Ctrl, Alt or Command back to the browser. It leaves Shift out, because its ticket named only those three. By reading, Shift+R and Shift+S already do nothing, as the key is then R or S and the handler compares with r and s. With Caps Lock on, Shift+R gives r again.

Over a loaded board a bare F5 is prevented on purpose, as a reload would lose the board (OH-647). Whether Shift+F5 should reload there is for this ticket to settle.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-649. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses F5 and F10 with Shift held, and finds that the 8086 was asked for nothing and the browser's own action was not prevented; that the bare keys still work; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by its batch worker, nothing written. The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161). It also goes in after OH-649, which is itself blocked on that file: its fix is commit f5f27e7f on the local branch oh-649-owner. Raised to P2 as the batch's rule for a skipped ticket. Untested suggestion for whoever takes it: on top of OH-649, add event.shiftKey to the line that returns for Ctrl, Alt and Command, which stays below the Escape line. That gives Shift+F5 back to the browser over a loaded board too, where a hard reload is asked for on purpose; the bare F5 stays prevented there.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-649's local branch, which waits for the same file. Settled: Shift+F5 over a loaded board is given back to the browser too, as Ctrl+F5 is after OH-649. Only the bare F5 is prevented there.

## Milestones

- [x] 1. A test presses F5 and F10 with Shift held, over a loaded board and with the 8086 back, and finds that the 8086 was asked for nothing and the press's default was not prevented. It fails without the fix.
- [x] 2. The test of the bare keys still passes: r, s, F5 and F10 run and step the 8086, and their default is prevented.
- [x] 3. In a real Chromium on the served page, Shift+F5 reloads the page and the server gets no /api/run, and Shift+F10 is not prevented and gets no /api/step. Both fail without the fix.
- [x] 4. The whole of tests/webui passes over OH-649's patch and the ones under it, or fails only where that fails without this change.
- [x] 5. An opus reviewer who did not write it approves the change.

## The fix

The `keydown` handler in webui/static/emulator.js returns before it looks for its own keys when Shift is held, as it does for Ctrl, Alt and Command since OH-649's patch. So the 8086 is asked for nothing, nothing is prevented, and the browser does what it does with that key. Escape is looked at first, so it still ends a run with Shift held.

Two things follow from that:

- Over a loaded board Shift+F5 reloads the page, and the board is lost, as with Ctrl+F5 and the browser's own button. A bare F5 there is still prevented (OH-647).
- With Caps Lock on, Shift+R and Shift+S, which arrive as r and s, now do nothing, as they do with Caps Lock off.

### What was checked

- tests/webui/test_refused_state_load.py, on a page for each of the two board Loads and Build: each of F5, F10, r and s with Shift held, over a loaded board and with the 8086 back, asks the server for nothing, is not prevented and changes nothing on the page. It fails without the fix. The tests of the bare keys pass.
- Five single changes to the fix, each caught by that test: Shift left out, "and" for "or", F5 only, F10 only, and the default prevented.
- Real key presses, sent by xdotool to a windowed Chromium, on the page webui/emulator_server.py serves, with the 8086 loaded and with an Uno loaded. With the fix Shift+F5 reloaded the page and Shift+F10 opened the context menu, and neither asked for /api/run or /api/step. Without it neither happened, both were prevented, and with the 8086 loaded they asked for /api/run and /api/step. Bare F5 and F10 are prevented as before; they run and step the 8086, and over the Uno ask for nothing.
- The whole of tests/webui in the copy, over OH-649's patch and the twelve under it on master at 73a209c4, in five parts: 1141 passed, 359 skipped, 9 expected failures, none failed. From there to b9ec4769 the one change on master under webui, tests/webui, core and tools is a new file, tests/webui/test_register_marks.py (OH-654); its 2 tests pass with this fix. check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. The three checks that need PICSimLab's source and checkall were not run.
- An opus reviewer who did not write it approved it, with its own Chromium run with and without the fix.
- OH-646's commit goes on over it without conflict, and so do OH-455's two commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch together. test_refused_state_load.py passes with each of the two sets.
- OH-650's local branch, which was still being worked on, changes the same line of that test file's opening comment, so one of the two conflicts there whichever goes first. Nothing else conflicts. The local branch `oh-655-over-650`, commit 189bf2ac, has it resolved over OH-650's 976933da, and the test file passes there.

### To land it

1. Land OH-649 first, with the patches its "To land it" names. OH-646 and OH-650 may go in before or after this one.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-655 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-655-owner`, b6f3c2b4, or of `oh-655-over-650` where OH-650 is in, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index cb8bdc10..4422ce34 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -9,7 +9,8 @@
 # answer about the 8086 is not drawn over a newer one (OH-626), and an older
 # refusal is not reported over one, nor a newer refusal lost to an older answer
 # (OH-642). The Run and Step keys do only what their buttons would (OH-647), and
-# with Ctrl, Alt or Command held they are the browser's (OH-649).
+# with Ctrl, Alt or Command held (OH-649), or Shift (OH-655), they are the
+# browser's.
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -57,8 +58,8 @@ GIVES_WAY = [["board-step"], ["board-go", "board-step"],
 #: The keys that press a button of the 8086's, and the button.
 KEYS = {"F10": "step", "s": "step", "F5": "run", "r": "run"}
 
-#: What makes a key the browser's when held with it: Ctrl, Alt and Command.
-MODIFIERS = ["ctrlKey", "altKey", "metaKey"]
+#: What makes a key the browser's when held with it: Ctrl, Alt, Command and Shift.
+MODIFIERS = ["ctrlKey", "altKey", "metaKey", "shiftKey"]
 
 #: For each of `LOADS`, on a page of its own: press it with each of `UNPICKED`
 #: before the boards are listed; list them; press it with a load the server
@@ -1135,8 +1136,9 @@ def test_a_key_does_nothing_where_its_button_is_off(seen):
             assert told["after"] == told["before"], (button, name, told)
 
 
-def test_a_key_held_with_ctrl_alt_or_command_is_the_browsers(seen):
-    """Before OH-649 Ctrl+R ran the 8086 to its end and the page did not reload."""
+def test_a_key_held_with_a_modifier_is_the_browsers(seen):
+    """Before OH-649 Ctrl+R ran the 8086 to its end and the page did not reload,
+    and before OH-655 Shift+F5 did the same."""
     for button, *_ in LOADS:
         for when in ("over a board", "with the 8086 back"):
             for name in [f"{modifier} {key} {when}" for modifier in MODIFIERS for key in KEYS]:
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index ea036436..c4f76688 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -1567,8 +1567,9 @@ function wire() {
     // targets list is showing would advance a processor the reader cannot see.
     if (document.body.dataset.view !== "emulator") return;
     if (event.key === "Escape") running = false;
-    // With one of these held it is the browser's: Ctrl+R reloads (OH-649).
-    if (event.ctrlKey || event.altKey || event.metaKey) return;
+    // With one of these held it is the browser's: Ctrl+R reloads (OH-649), and
+    // Shift+F10 opens the context menu (OH-655).
+    if (event.ctrlKey || event.altKey || event.metaKey || event.shiftKey) return;
     // So a key presses its button, and `click` does nothing on a disabled one,
     // as Step and Run are while a board has the panes (OH-647).
     if (event.key === "F10" || event.key === "s") { event.preventDefault(); $("step").click(); }
```

**Note 2026-12-25:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-655-owner`, commit b6f3c2b4, files webui/static/emulator.js and tests/webui/test_refused_state_load.py. It goes in after OH-649. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-649 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-649 to be done, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
