---
id: OH-595
title: Pressing Stop just after Step starts the board again
status: blocked
priority: P2
owner: worker/oh-595
created: '2026-12-25'
---

Found by OH-557's reviewer and seen again by its worker, in a probe that runs the page's own webui/static/emulator.js against a fake server. Press Run, then Step while a tick is still out, then the Run button while it still says Stop. The Step has already stopped the clock, so runLoadedBoard finds no clock running and takes the press as Run: once the tick lands, the board runs again, although the button said Stop when it was pressed. It is the same before and after OH-557.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-557, whose patch changes the same lines. The probe in tests/webui/test_refused_state_load.py, in those patches, already holds a tick back and presses the buttons.

Done when a test presses Run, then Step with a tick held back, then the button while it says Stop, lets the tick go, and the board is not running and the button says Run.

**Note 2026-12-25:** Skipped by batch worker/batch-oh-568, no code changed. The fix needs webui/static/emulator.js, which OH-536 (in progress) claims, read with tickets owner today, and it also says to go in after OH-557, which is still blocked.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-557's local branch oh-557-owner (5e1f0699), which waits for the same file.

## Milestones

- [x] 1. A test presses Run, then Step with a tick held back, then the button while it says Stop, lets the tick go, and finds the board not running and the button saying Run. It fails without the fix.
- [x] 2. The same press after Run and the 8086's own Load does not start the board again, by a test that fails without the fix.
- [x] 3. Run pressed while it says Run, with a Step still out, still starts the board, and Run, Stop, Run behind one held tick still makes one clock: OH-557's and OH-549's tests pass unchanged.
- [x] 4. The whole of tests/webui passes over OH-557's branch, or fails only where that branch fails without this change.
- [x] 5. An opus reviewer who did not write it approves the change.

## The fix

A Step stops the clock at once, but the button goes on saying Stop until the last tick lands, and `runLoadedBoard` asked only whether the clock was running. `stopBoardClock` now notes that the run there is has been told to make way (`boardGivesWay`), and until that run ends a press of the button is Stop and does nothing more. The 8086's own Load stops the clock the same way and had the same fault.

### What was checked

- The new test in tests/webui/test_refused_state_load.py holds a tick back and presses the button after a Step, after Stop and Step, after Stop, Run and Step, and after the 8086's Load, on a page for each of the two Loads and Build. With the guard taken out, all twelve leave the board running and the button saying Stop; with it, none does.
- The whole suite in the copy, over the six earlier patches on master at a782db60: tests/webui 1128 passed and 353 skipped, the rest 2653 passed and 474 skipped, none failed. The test file was then corrected, and the four files that read emulator.js passed again (77).
- An opus reviewer who did not write it asked for one change, taken: the 8086 case first passed without the fix. The reviewer also pressed the buttons in 1,500 random orders on each page and found no press lost and no Run left dead. The amended commit is approved.
- OH-455's commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch each go on over it without conflict.

It was not tried in a real browser.

### What it does not cover

Run, Stop, then the button again behind one held tick still runs the board, although the button says Stop at that press. That is deliberate and tested (OH-547, OH-549), and is left as it is.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549 and OH-557, in that order; this patch sits on top of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-595 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py tests/webui/test_board_session_fault.py`.
3. Cherry-pick the last commit of the local branch `oh-595-owner`, or take the patch out of this file and `git apply --3way` it. That branch holds the six earlier patches too, on master at a782db60.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_board_session_fault.py b/tests/webui/test_board_session_fault.py
index c0e44b48..b0c5e3fc 100644
--- a/tests/webui/test_board_session_fault.py
+++ b/tests/webui/test_board_session_fault.py
@@ -655,6 +655,7 @@ let boardClock = null;
 let boardRunning = null;
 let boardStepping = null;
 let boardStops = 0;
+let boardGivesWay = false;
 let loadFailure = "";
 let boardSteps = 0;
 let replies = [];
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index 0393dbbd..9b0ea8d2 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -2,7 +2,8 @@
 # and one that never happened leaves the board there was (OH-528). A sketch build
 # is held to the same, and no Run outlives the board it was pressed for (OH-547).
 # A press with nothing picked is still explained once a running board ticks (OH-549),
-# and a Step still out when a button is pressed lands before it (OH-557).
+# and a Step still out when a button is pressed lands before it (OH-557). Stop
+# pressed once a Step or the 8086's Load has stopped the clock is Stop (OH-595).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -42,6 +43,11 @@ UNPICKED = {"board-load": [[NO_BOARD, {"board-pick": ""}],
                                {"artefact-pick": "build/b.bin"}]],
             "sketch-build": []}
 
+#: What is pressed over a run to make its clock give way: Step, alone and behind
+#: a Stop and a Run still waiting, and the 8086's Load.
+GIVES_WAY = [["board-step"], ["board-go", "board-step"],
+             ["board-go", "board-go", "board-step"], ["load"]]
+
 #: For each of `LOADS`, on a page of its own: press it with each of `UNPICKED`
 #: before the boards are listed; list them; press it with a load the server
 #: refuses, before anything is loaded; load the board
@@ -70,6 +76,9 @@ UNPICKED = {"board-load": [[NO_BOARD, {"board-pick": ""}],
 #: press it with no board picked, press Run, press Run and Step, and press the
 #: 8086's Load, and let the Step go once each has done all it can. Then press
 #: the button behind a Step the server refuses.
+#:
+#: And with a run's tick held, press each of `GIVES_WAY`, then the Run button,
+#: and let the tick go. `held` is then what that button said when pressed.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -79,7 +88,7 @@ import vm from "node:vm";
 
 const [STATIC, HOOKS, CASE] = process.argv.slice(2);
 register(pathToFileURL(HOOKS).href, { data: { static: STATIC } });
-const { board, pins, button, route, says, unpicked } = JSON.parse(readFileSync(CASE, "utf-8"));
+const { board, pins, button, route, says, unpicked, givesWay } = JSON.parse(readFileSync(CASE, "utf-8"));
 
 const paint = () => new Proxy({}, {
   get: (_, name) => name === "measureText" ? () => ({ width: 0 }) : () => {},
@@ -423,6 +432,21 @@ const overtaking = landed("a Run overtaken by a Step", tap("board-step"));
 tickHeld.open();
 tickHeld = null;
 await overtaking;
+for (const buttons of givesWay) {
+  await press("again");
+  const before = ran.length;
+  const held = tickHeld = gate();
+  tap("board-go");
+  await until(() => ran.length > before);
+  buttons.forEach(tap);
+  await quiet();        // the 8086's Load asks the server before it stops the clock
+  const label = $("board-go").textContent;
+  // Not awaited: taken for Run, it is over only when that run is.
+  tap("board-go");
+  tickHeld = null;
+  held.open();
+  await landed(`Stop after ${buttons}`, null, label);
+}
 console.log(JSON.stringify(after));
 """
 
@@ -445,7 +469,8 @@ def seen(tmp_path_factory):
     for button, route, says, _ in LOADS:
         case.write_text(json.dumps({"board": BOARD, "pins": pins, "button": button,
                                     "route": route, "says": says,
-                                    "unpicked": UNPICKED[button]}), encoding="utf-8")
+                                    "unpicked": UNPICKED[button],
+                                    "givesWay": GIVES_WAY}), encoding="utf-8")
         done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(case)],
                               capture_output=True, text=True, check=False, timeout=120)
         assert done.returncode == 0, f"{button}: {done.stderr}"
@@ -630,3 +655,16 @@ def test_a_run_and_a_step_pressed_together_never_overlap(seen):
             assert told["ran"] == [told["session"]] * steps, (button, press, told)
             assert told["go"] == "Run", (button, press, told)
             assert told["report"].startswith(f"{BOARD}: stepped."), (button, press, told)
+
+
+def test_stop_pressed_after_the_clock_was_told_to_give_way_is_not_run(seen):
+    """Before OH-595 a Step or the 8086's Load had already stopped the clock, so
+    Stop pressed before the last tick landed was taken for Run."""
+    for button, *_ in LOADS:
+        for buttons in GIVES_WAY:
+            told = seen[button][f"Stop after {','.join(buttons)}"]
+            assert told["held"] == "Stop", (button, buttons, told)
+            assert told["go"] == "Run", (button, buttons, told)
+            # Nothing but the step itself, where there was one.
+            steps = buttons.count("board-step")
+            assert told["ran"] == [told["session"]] * steps, (button, buttons, told)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 982305bf..0ec12776 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -1039,6 +1039,10 @@ let boardStepping = null;
  *  on after its wait has been overtaken, and does not start (OH-557). */
 let boardStops = 0;
 
+/** Whether the run there is has been told to make way by something other than
+ *  its own button, which says Stop until the last tick lands (OH-595). */
+let boardGivesWay = false;
+
 /** Wait for the tick and the Step that are out **now**: both are read before
  *  the first wait, so a Step can ask this without waiting for itself. */
 function boardSettled() {
@@ -1059,6 +1063,7 @@ function boardSettled() {
 async function stopBoardClock() {
   loadFailure = "";
   boardStops += 1;
+  boardGivesWay = boardRunning !== null;
   // No early return on `running`: `stop()` clears it at once while the tick
   // in flight is still on its way, and a caller that did not wait for it
   // would have that tick's steps land after its own zeroing (OH-232).
@@ -1090,6 +1095,9 @@ async function runLoadedBoard() {
     return;
   }
   loadFailure = "";
+  // A Step or the 8086's Load has stopped the clock already, and the button
+  // still says Stop: taken for Run, the board would run on (OH-595).
+  if (boardGivesWay) return;
   if (boardClock?.running) {
     boardClock.stop();
     return;
@@ -1133,6 +1141,7 @@ async function runLoadedBoard() {
     // In `finally` so a dead server leaves a button that says Run rather than
     // one that says Stop over a board doing nothing.
     boardRunning = null;
+    boardGivesWay = false;
     showBoardRunning(false);
   }
 }
```

**Note 2026-12-25:** Written, tested and approved by an opus reviewer who did not write it. It waits for OH-536, which claims webui/static/emulator.js (lent by OH-161), then for OH-503, OH-511, OH-528, OH-547, OH-549 and OH-557, which go in first. The commit is 788dcc16, the last of the local branch oh-595-owner: webui/static/emulator.js, tests/webui/test_refused_state_load.py and tests/webui/test_board_session_fault.py. The same patch is in this file.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-528 to be done, OH-547 to be done, OH-549 to be done, OH-557 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
