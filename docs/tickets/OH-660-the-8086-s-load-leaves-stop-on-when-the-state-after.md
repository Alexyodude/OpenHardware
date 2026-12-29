---
id: OH-660
title: The 8086's Load leaves Stop on when the state after it is refused
status: in-progress
priority: P2
owner: worker/oh-660
created: '2026-12-25'
touches:
- tests/webui/test_load_leaves_stop.py
- webui/static/emulator.js
---

Found by OH-651's reviewer, and reproduced on 2026-12-25 in a copy of the probe of tests/webui/test_refused_state_load.py, over the thirteen patches under OH-651 and its own. The reviewer found it without OH-651's patch too.

Press the 8086's Load, with nothing running or with a board loaded, and have the /api/state fetched after it refused. Stop is then left on, with nothing for it to stop, until the next state is drawn. `showMachine("i8086")` in webui/static/emulator.js turns all five of the 8086's controls on, and leaves it to the next redraw to turn Stop off, which a refused state never does. Pressing Stop there does nothing, so the harm is a button that says something is running.

Step and Run are on there too, which is right: the program did load.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-651, which adds tests to the same file. No claim is made here, because the claim check allows a file one open ticket. Not tried: have `showMachine` turn Stop on only while `running` is set.

Done when a test presses Load with nothing running, and again over a board, has the state after it refused, and finds Stop off and Step and Run on each time; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-660 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). No claim is made and nothing is written for it. On master, showMachine still turns Stop on with the other four of the 8086's controls; it goes in after OH-651, as the body says.

**Note 2026-12-26:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branches of the patches that wait for the same file.

## Milestones

- [ ] 1. A test of its own file presses the 8086's Load with nothing running and has the state after it refused: Stop is off, Step and Run on. It fails on master's emulator.js.
- [ ] 2. The same test does it over a loaded board. It fails on master's emulator.js.
- [ ] 3. A test has a Load's state refused while a run goes on: Stop stays on, and pressing it stops the run. It fails where Stop is always turned off.
- [ ] 4. tests/webui passes with the change, or fails only where master does.
- [ ] 5. A reviewer who did not write the change approves it.
- [ ] 6. The change is on origin/master.

## Milestones of the version on oh-660-owner, all met on 2026-12-26

- 1. A test presses the 8086's Load with nothing running, has the state after it refused, and finds Stop off and Step and Run on. It fails without the fix.
- 2. The same over a loaded board. It fails without the fix.
- 3. A test presses Run while a Load is out, has the state after that Load refused, and finds Stop still on, and that pressing it stops the run.
- 4. In a real Chromium on the served page, Stop is off after such a Load, and on without the fix.
- 5. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- 6. An opus reviewer who did not write it approves the change.

Milestone 3 said "presses Load during a run" at first. Over OH-650 a Load ends the run it is pressed over, so that order never gets to the line this adds. Run pressed while the Load is out does, with OH-650 and without.

## The fix

`showMachine` in webui/static/emulator.js now sets Stop from `running` after it has turned the five controls on: on over a run, off where there is nothing to stop. It is one line. For a board Stop is off either way, because `running` is false by then. The loop's list keeps "stop", because tests/webui/test_editor.py holds that exact list.

### What was checked

All on 2026-12-26, on the local branch `oh-660-owner`, commit 3079bc9c, over OH-651's 9bb114ff.

- Two tests in tests/webui/test_refused_state_load.py. One presses Load with nothing running, over a program that is not over, over one that is, and over a board, and finds Stop off and Step and Run on. It fails without the fix, and so does its board case alone. The other is milestone 3's. It passes without the fix, and is there to catch a fix that turns Stop off always.
- Each of these, made alone, is caught by one of the two: Stop always off, Step and Run off as well, a Stop button that does nothing, and a state that is never refused.
- The whole of tests/webui passes, run in five parts: 1152 passed, 353 skipped, 9 expected failures. The skips are for what the copy did not have: PICSimLab, a RISC-V compiler, the vendors' pin files and the composed board models.
- In a real Chromium on the page emulator_server.py serves, with Playwright refusing /api/state: after a Load with nothing running, and after one over an Adafruit QT Py ESP32-C3, Stop is off with the fix and on without it. Step and Run are on each time. After a Load during a run Stop is on, with the fix and without.
- An opus reviewer who did not write it approved the first version, and also pressed the buttons in 6000 random orders: with the fix Stop never disagreed with `running` once the page had settled, and without it, it often did. An opus reviewer approved the reordered test too. That reviewer found that its check of the detail line could not fail, and the one line they named to mend that is in.

### What it does not cover

- A Load pressed during a run, its state refused, also leaves Run on until the next state is drawn. Pressing it there starts a second loop, and OH-652 makes that press do nothing. Over OH-650 the Load ends the run, so Run on is right.
- Stop is off from the press of Run until the run's first state is drawn. OH-652's ticket records it.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, OH-649 and OH-651. The branch holds all of them, on master at 73a209c4. OH-651 has to be in first: without it a run whose last state is refused leaves Stop on, whatever this does.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-26 OH-536 does, lent by OH-161), then `tickets.py set OH-660 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-660-owner`, 3079bc9c, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

The other waiting patches may go in before or after it. In webui/static/emulator.js none of them conflicts. In tests/webui/test_refused_state_load.py the opening comment, the comment over `PROBE`, the end of the probe and the end of the file can conflict: keep both sides, and put this ticket's part of the probe last, with `refuseSampleState` and `sampleOver` both false before it. With that done, test_refused_state_load.py passes over each of these: OH-646, OH-652, OH-653, OH-655 (`oh-655-over-650`), OH-656 (`oh-656-over-657`), OH-657, OH-658 (`oh-658-over-653` and `oh-658-over-656`), OH-659, OH-455 (from `oh-455-over-547`), OH-471's part of emulator.js and OH-591. None of those with OH-650 under them holds OH-651, so the two together with this one were not tried. OH-653 and OH-658 do not mend this fault: the first test still fails over both without this line.

OH-661, OH-662, OH-663 and OH-664 had no branch to try.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index e4982356..78ca3643 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -10,7 +10,8 @@
 # refusal is not reported over one, nor a newer refusal lost to an older answer
 # (OH-642). The Run and Step keys do only what their buttons would (OH-647), and
 # with Ctrl, Alt or Command held they are the browser's (OH-649). A run whose
-# last state is refused turns Run back on (OH-651).
+# last state is refused turns Run back on (OH-651). The 8086's Load turns Stop on
+# only over a run, though the state after it is refused (OH-660).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -118,6 +119,10 @@ MODIFIERS = ["ctrlKey", "altKey", "metaKey"]
 #: it over, then press Run and each of its keys. And press Run while a run's last
 #: state is out, and refuse that. And refuse a run's states with a board loaded
 #: before the first refusal.
+#:
+#: And press the 8086's Load with nothing running and the state after it refused:
+#: over a program that is not over, over one that is, and over a board. And press
+#: Run before such a Load is answered, then Stop.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -805,6 +810,44 @@ lost.open("state refused");
 await landed("board over a run whose states are refused", null);
 Object.assign(after["board over a run whose states are refused"],
               { before: beforeLost, after: shown() });
+refuseSampleState = false;
+const loadRefused = async (name) => {
+  refuseSampleState = true;
+  tap("load");
+  await quiet();
+  after[`8086 loaded ${name}, its state refused`] = shown();
+  refuseSampleState = false;
+};
+await tap("load");
+await loadRefused("over one not over");
+sampleOver = true;
+await tap("load");
+await loadRefused("over one that is over");
+sampleOver = false;
+await press("again");
+await loadRefused("over a board");
+await tap("load");
+sample = sampleHeld = gate();
+tap("load");
+await quiet();
+const loadedOver = sampleStateHeld = gate();
+tap("run");
+await quiet();
+const loadsState = sampleStateHeld = gate();
+sample.open();
+await quiet();
+sampleHeld = null;
+const waitedFor = sampleStateHeld = gate();
+loadsState.open("state refused");
+await quiet();
+after["8086 loaded under a run, its state refused"] = shown();
+tap("stop");
+loadedOver.open();
+waitedFor.open();
+await quiet();
+after["stopped after that"] = shown();
+sampleOver = true;
+await quiet();
 console.log(JSON.stringify(after));
 """
 
@@ -1232,3 +1275,23 @@ def test_a_board_over_a_run_whose_states_are_refused_keeps_the_8086_off(seen):
         told = seen[button]["board over a run whose states are refused"]
         assert told["toolbar"] == [True] * 5, (button, told)
         assert told["after"] == told["before"], (button, told)
+
+
+def test_the_8086s_load_leaves_stop_off_when_the_state_after_it_is_refused(seen):
+    """Before OH-660 Stop was turned on with the rest, and only a redraw turned it
+    off. Step and Run are on, as the program did load."""
+    for button, *_ in LOADS:
+        for over in ("one not over", "one that is over", "a board"):
+            told = seen[button][f"8086 loaded over {over}, its state refused"]
+            assert told["detail"] == "state refused", (button, over, told)
+            assert told["toolbar"] == [False, False, True], (button, over, told)
+
+
+def test_the_8086s_load_with_run_pressed_before_it_is_answered_leaves_stop_on(seen):
+    """There is a run to stop, and Stop stops it."""
+    for button, *_ in LOADS:
+        told = seen[button]["8086 loaded under a run, its state refused"]
+        assert told["detail"] == "state refused", (button, told)
+        assert told["toolbar"][2] is False, (button, told)
+        told = seen[button]["stopped after that"]
+        assert told["toolbar"] == [False, False, True], (button, told)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 23ca546b..846f3a7f 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -199,7 +199,9 @@ function showMachine(name) {
     $(id).disabled = board;
   }
   // Handing the panes BACK re-enables all five; `renderStatus` re-derives
-  // step/run/stop from the run state on the next 8086 redraw.
+  // step/run/stop from the run state on the next 8086 redraw. A refused state
+  // never redraws, so Stop with nothing to stop goes off here (OH-660).
+  $("stop").disabled = !running;
 }
 
 // --- the loop -----------------------------------------------------------------
```

**Note 2026-12-26:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-660-owner`, commit 3079bc9c, files webui/static/emulator.js and tests/webui/test_refused_state_load.py. It goes in after OH-651. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2026-12-30:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims webui/static/emulator.js.

**Note 2026-12-30:** Taken again. OH-511 holds webui/static/emulator.js and is landing, so nothing is claimed yet. The one line goes on master without waiting for OH-651 and the twelve before it: the fault OH-651 mends, a run whose last state is refused, is another one, and `running` means the same on master. The tests go in a new file, tests/webui/test_load_leaves_stop.py, so that they conflict with none of the waiting patches, which all change test_refused_state_load.py.
