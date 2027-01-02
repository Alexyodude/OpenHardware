---
id: OH-651
title: The 8086's Run stays off after the connection is lost during a run
status: blocked
priority: P2
owner: worker/oh-651
created: '2026-12-25'
---

Found by OH-647's reviewer and reproduced on 2026-12-25 over OH-647's patch.

`runContinuously` in webui/static/emulator.js ends with a `refresh` that puts its Run button back. When the connection is lost during a run, so that both the run's last state request and that `refresh` fail, nothing redraws the toolbar. Run stays disabled, though nothing is running any more, until a Step redraws it. The button behaved so before OH-647. Since OH-647's patch the keys F5 and r press that button, so they no longer start the run again either.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-647. No claim is made here, because the claim check allows a file one open ticket.

Done when a test lets a run start, fails every state request from then on, and finds Run enabled and Stop disabled once the run has ended, with the error still on the detail line; and when it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by its batch worker, no code written. The wait is webui/static/emulator.js, which OH-536 claims (lent by OH-161). The fix also goes in after OH-647, itself blocked on that file: commit 63a84336 on the local branch oh-647-owner, where runContinuously is the same as on master. Untested suggestion for whoever takes it: the refresh() in the finally block is the only redraw after a run, so when it throws, renderStatus never runs. Set Run and Stop there whether or not that refresh succeeds, but only while the 8086 owns the panes, since showMachine disables all five over a loaded board.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branches of the patches that wait for the same file.

## Milestones

- [x] 1. A test lets a run start, refuses every 8086 state from then on, and once the run has ended finds Run on, Stop off and the refusal on the detail line. It fails without the fix.
- [x] 2. A test finds that the button and the F5 and r keys start the run again after that.
- [x] 3. A test loads a board while such a run is out, and finds the 8086's five controls still off and the board's detail line as it was.
- [x] 4. In a real Chromium on the served page, with the server stopped during a run, Run comes back on. It fails without the fix.
- [x] 5. The whole of tests/webui passes over the patches this one sits on, or fails only where that fails without this change.
- [x] 6. An opus reviewer who did not write it approves the change.

## The fix

`runContinuously` in webui/static/emulator.js ends with a `refresh`, which is all that turns Run back on. When that one is refused, the `finally` block now sets the two buttons itself, by the rule `renderStatus` has: Stop is on only while something runs, and Run is off while something runs or where Step is off, as it is once a program that is over has been drawn. The error is thrown on as before, so the detail line still says why.

The buttons are not set before that `refresh`, though it would be shorter. After a run that a refusal ended, Run could then be pressed while the last state is still out, and that state's answer would mark registers in the new run (OH-656). After Stop or Escape that way is open already.

Over a loaded board `refresh` gives null instead of throwing, so the board's own toolbar is left alone.

### What was checked

- tests/webui/test_refused_state_load.py: a run is started, its first state drawn, and every 8086 state refused from then on. Run ends on, Stop off and the refusal is on the detail line, and the button, F5 and r each start the run again. Where that first state said the program was over, Run stays off as Step does. It fails without the fix. A second test loads a board while such a run is out and finds the 8086's five controls off and the board's detail line as it was; it passes without the fix too, so it only guards against a fix that sets the buttons over a board. A third presses Run while an ended run's last state is out, has that state refused, and finds the new run's Stop on.
- Six single changes to the fix, each caught by the first or the third of those tests: no Run line, no Stop line, the error not thrown on, Run set without looking at Step, Run set without looking for a newer run, and Stop always off.
- A real headless Chromium on the page webui/emulator_server.py serves, with `jmp $` running and the server killed. With the fix Run came back on, Stop went off, the detail line said "Failed to fetch" and r asked for /api/run again. Without it Run stayed off and Stop on, and r asked for nothing.
- The whole of tests/webui in the copy, over the thirteen patches under it on master at 73a209c4, run in five parts: 1144 passed, 359 skipped, 9 expected failures, none failed. check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. The three checks that need PICSimLab's source and checkall were not run.
- An opus reviewer who did not write it approved it, after running the tests, six changes to the fix and thousands of random orders of presses and answers. They found that a late refusal could turn Stop off during a newer run. That was fixed, with the third test above, and they ran the same again on the final commit and approved it.
- Over it, OH-646's commit, OH-455's two commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch go on together without conflict, and test_refused_state_load.py, test_editor.py and test_clock.py pass.

### What it does not cover

After the 8086's Load, when the state fetched next is refused, Stop is left on with nothing running, with this patch and without it. That is OH-660.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647 and OH-649, in that order; this patch sits on top of them. OH-646 may go in before or after it.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-651 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-651-owner`, 9bb114ff, or take the patch out of this file and `git apply --3way` it. That branch holds the thirteen earlier patches too, on master at 73a209c4.
4. Three patches beside this one meet it. Each was tried with it in a copy, and test_refused_state_load.py, test_editor.py and test_clock.py pass over each, with OH-652's test_run_loops.py over that one:
   - OH-650 (`oh-650-owner`, cfe6bdc1) and OH-655 (`oh-655-owner`, b6f3c2b4): only the comment at the top of test_refused_state_load.py conflicts. Keep both sentences.
   - OH-652 (`oh-652-owner`, 62b5bc46): it puts the `finally` block's two lines inside `if (run === runs) { … }`. Keep that `if`, with `running = false;` and this patch's whole `try`/`catch` inside it.
5. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index cb8bdc10..e4982356 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -9,7 +9,8 @@
 # answer about the 8086 is not drawn over a newer one (OH-626), and an older
 # refusal is not reported over one, nor a newer refusal lost to an older answer
 # (OH-642). The Run and Step keys do only what their buttons would (OH-647), and
-# with Ctrl, Alt or Command held they are the browser's (OH-649).
+# with Ctrl, Alt or Command held they are the browser's (OH-649). A run whose
+# last state is refused turns Run back on (OH-651).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -112,6 +113,11 @@ MODIFIERS = ["ctrlKey", "altKey", "metaKey"]
 #: bursts, and its program over, press each of `KEYS`. Over the board and with the
 #: 8086 back, press each with each of `MODIFIERS` held first. Prints what each
 #: asked the server for, and the panes before and after.
+#:
+#: And refuse every state once a Run is out, with the program still going and with
+#: it over, then press Run and each of its keys. And press Run while a run's last
+#: state is out, and refuse that. And refuse a run's states with a board loaded
+#: before the first refusal.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -744,6 +750,61 @@ for (const key of keys) {
   for (const again of keys) await pressKey("once halted", again);
   sampleOver = false;
 }
+for (const [name, halted] of [["8086 states refused in a run", false],
+                              ["8086 states refused as a run ends", true]]) {
+  await tap("load");
+  sampleOver = halted;
+  const held = await holdState("run");
+  refuseSampleState = true;
+  held.open();
+  await quiet();
+  after[name] = shown();
+  sampleOver = refuseSampleState = false;
+}
+for (const pressed of ["Run", "F5", "r"]) {
+  await tap("load");
+  let held = await holdState("run");
+  refuseSampleState = true;
+  held.open();
+  await quiet();
+  refuseSampleState = false;
+  const asked = fetched.length;
+  held = sampleStateHeld = gate();
+  if (pressed === "Run") tap("run");
+  else await pressKey("after refused states", pressed);
+  await quiet();
+  after[`${pressed} after refused states`] = fetched.slice(asked);
+  sampleStateHeld = null;
+  sampleOver = true;
+  held.open();
+  await quiet();
+  sampleOver = false;
+}
+await tap("load");
+const burst = await holdState("run");
+const ending = sampleStateHeld = gate();
+burst.open("state refused");
+await quiet();
+const next = sampleStateHeld = gate();
+tap("run");
+await quiet();
+sampleStateHeld = null;
+ending.open("state refused");
+await quiet();
+after["a run's last state refused in the next run"] = shown();
+sampleOver = true;
+next.open();
+await quiet();
+sampleOver = false;
+await tap("load");
+const lost = await holdState("run");
+await press("again");
+const beforeLost = shown();
+refuseSampleState = true;
+lost.open("state refused");
+await landed("board over a run whose states are refused", null);
+Object.assign(after["board over a run whose states are refused"],
+              { before: beforeLost, after: shown() });
 console.log(JSON.stringify(after));
 """
 
@@ -1144,3 +1205,30 @@ def test_a_key_held_with_ctrl_alt_or_command_is_the_browsers(seen):
                 assert not told["prevented"], (button, name, told)
                 assert told["fetched"] == [], (button, name, told)
                 assert told["after"] == told["before"], (button, name, told)
+
+
+def test_a_run_whose_last_state_is_refused_turns_run_back_on(seen):
+    """Before OH-651 nothing redrew the toolbar, so Run stayed off, and its keys
+    dead, with nothing running. Over a halted program it stays off, as Step does."""
+    for button, *_ in LOADS:
+        for name, toolbar in (("8086 states refused in a run", [False, False, True]),
+                              ("8086 states refused as a run ends", [True, True, True])):
+            told = seen[button][name]
+            assert told["toolbar"] == toolbar, (button, name, told)
+            assert told["detail"] == "state refused", (button, name, told)
+        for press in ("Run", "F5", "r"):
+            asked = seen[button][f"{press} after refused states"]
+            assert "/api/run" in asked, (button, press, asked)
+
+
+def test_a_run_whose_last_state_is_refused_leaves_the_next_runs_stop_on(seen):
+    for button, *_ in LOADS:
+        told = seen[button]["a run's last state refused in the next run"]
+        assert told["toolbar"] == [False, True, False], (button, told)
+
+
+def test_a_board_over_a_run_whose_states_are_refused_keeps_the_8086_off(seen):
+    for button, *_ in LOADS:
+        told = seen[button]["board over a run whose states are refused"]
+        assert told["toolbar"] == [True] * 5, (button, told)
+        assert told["after"] == told["before"], (button, told)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index ea036436..23ca546b 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -284,7 +284,16 @@ async function runContinuously() {
     }
   } finally {
     running = false;
-    await refresh();
+    try {
+      await refresh();
+    } catch (error) {
+      // Nothing was drawn, so the toolbar can still be the run's (OH-651). Step
+      // is off where the state drawn last was of a program that is over, and
+      // another run can have begun since this one ended.
+      $("run").disabled = $("step").disabled || running;
+      $("stop").disabled = !running;
+      throw error;
+    }
   }
 }
 
```

**Note 2026-12-25:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-651-owner`, commit 9bb114ff, files webui/static/emulator.js and tests/webui/test_refused_state_load.py. It goes in after OH-649. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-649 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-649 to be done, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
