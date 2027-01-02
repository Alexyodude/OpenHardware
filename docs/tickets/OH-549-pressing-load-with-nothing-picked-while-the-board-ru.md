---
id: OH-549
title: Pressing Load with nothing picked while the board runs loses the reason at
  the next tick
status: blocked
priority: P2
owner: worker/oh-549
created: '2026-12-25'
---

Found in OH-528 and seen in Chromium: run a loaded board, then press Load with no file picked. "Choose a compiled image first." shows beside the report and is gone at the next tick, a fraction of a second later, because the run's `onTick` in `webui/static/emulator.js` writes both lines on every tick: `boardSays(runLine(report), stopDetail(report.status, report.detail))`. The press then looks as if it did nothing. The artefact Load with nothing picked goes the same way. A load that gets as far as the server is not affected, since it stops the clock first.

It is so with OH-528's change and without it. The fix needs `webui/static/emulator.js`, which OH-161 claims, and goes in after OH-503, OH-511 and OH-528, whose patches change the same lines.

Done when a test presses Load with nothing picked while the board runs, lets a tick land, and still sees the reason; and when a load that works, or the board stopping, clears or replaces it.

**Note 2026-12-25:** Skipped in a batch of small tickets (2026-12-25) and set P2: the fix needs webui/static/emulator.js, which OH-536 (in progress) claims today, and it still goes in after OH-503, OH-511 and OH-528, which change the same lines. Nothing was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, over OH-503's, OH-511's, OH-528's and OH-547's changes, which wait for the same file.

## The fix

- **The page keeps the reason.** In webui/static/emulator.js, `pressLoad` puts it in `loadFailure`, and a running board's `onTick` repeats it on the error line, unless the core has a reason of its own for stopping.
- **It goes when a run starts or is stopped.** `runLoadedBoard` clears it, which covers Run and Stop, and so does `stopBoardClock`, which covers a Load that works, a sketch build that fails, and the 8086's Load.
- **One test changed with it.** test_board_session_fault.py copies `runLoadedBoard` out of the page and needed the new variable beside it.

### What was checked

- **In Chromium**, with a real server and a loaded Uno running: before, the error line was empty 1.5 s after a Load with no file picked. Now it says "Choose a compiled image first." while the report goes on counting. Stop, and a Load that works, empty it. The artefact Load was tried only in the node tests, not in the browser.
- **The new tests fail** on the code before, and on each version with one part of the fix taken out or moved, except the one named below.
- **tests/webui passes** on the final commit, over the four earlier patches on master at 6d489894: 1086 passed, 383 skipped, 7 expected failures. tests/rules passed too: 1054.
- **An opus reviewer who did not write it approved it**, after two findings on the first version: a failed build left the reason on a stopped board, and no test held that Run clears it. Both are fixed and tested.
- **OH-455's resolved commits** (`oh-455-over-547`) take this one with no conflict, and OH-455's page tests and this ticket's pass there together. OH-471's emulator.js patch applies over it.

### What it does not cover

- A Step still out when Load, Build or Run is pressed writes over both lines: OH-557.
- No test holds that the 8086's Load clears the reason. It does: the reviewer pressed it. A version that clears in `whileReplacing` instead of `stopBoardClock` leaves the reason there and passes the tests.
- Not run: tests/webui/test_site_browser.py and the checks that need a PICSimLab source, which were skipped here.

### To land it

1. Land OH-503, OH-511, OH-528 and OH-547, in that order; this patch sits on top of them. OH-503's needs `git apply --3way`.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-549 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py tests/webui/test_board_session_fault.py`.
3. Cherry-pick 99a578d9, the last commit of the local branch `oh-549-owner`, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## Milestones

- [x] A test presses Load with nothing picked while the board runs, lets a tick land, and still sees the reason beside the report; the same for a listed artefact's Load with nothing to load.
- [x] A test shows the reason going when a Load works, and when the board stops, by Stop and by the board itself.
- [x] The new tests fail on the code before, and on each version with one part of the fix taken out.
- [x] tests/webui passes with the change, on the current master with the four earlier patches applied.
- [x] An opus reviewer who did not write the change approves it.
- [x] The reviewed patch applies over OH-503, OH-511, OH-528 and OH-547 on the current master, and this ticket says how to land it.

**Note 2026-12-25:** Written, tested and approved by an opus reviewer who did not write it. It waits for OH-536, which claims webui/static/emulator.js (lent by OH-161), then for OH-503, OH-511, OH-528 and OH-547, which go in first. The commit is 99a578d9 on the local branch `oh-549-owner`: webui/static/emulator.js, tests/webui/test_refused_state_load.py and tests/webui/test_board_session_fault.py. The same patch is below. Taken from the five ticket files, the patches apply in that order to master at 6d489894 with `git apply --3way`, and tests/webui passes there.

## The patch

To those three files, over OH-503's, OH-511's, OH-528's and OH-547's.

```diff
diff --git a/tests/webui/test_board_session_fault.py b/tests/webui/test_board_session_fault.py
index c3bec5be..b41986e9 100644
--- a/tests/webui/test_board_session_fault.py
+++ b/tests/webui/test_board_session_fault.py
@@ -654,6 +654,7 @@ let boardImage = { board: "XIAO-RP2040-DIP" };
 let boardClock = null;
 let boardRunning = null;
 let replacing = false;
+let loadFailure = "";
 let boardSteps = 0;
 let replies = [];
 let ticks = [];
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index e90ebf45..28c3f80d 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -1,6 +1,7 @@
 # OpenHardware — a load whose state fetch is refused is still a load (OH-503, OH-511),
 # and one that never happened leaves the board there was (OH-528). A sketch build
 # is held to the same, and no Run outlives the board it was pressed for (OH-547).
+# A press with nothing picked is still explained once a running board ticks (OH-549).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -58,6 +59,10 @@ UNPICKED = {"board-load": [[NO_BOARD, {"board-pick": ""}],
 #: the server has it, pick another board and press Run; and press Run, Stop, Run
 #: and the button behind one held tick. Prints, after each, the session loaded,
 #: the sessions run since the answer, the report line and Run's label.
+#:
+#: Last, for a Load: press it with each of `UNPICKED` over a running board, and
+#: end that run by Stop, by the core, by a build that is refused and by a load
+#: that works; then press it behind Run, Stop, Run and one held tick.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -136,7 +141,8 @@ globalThis.fetch = async (url, options = {}) => {
     await tickHeld?.shut;
     // A turn of the event loop, or a clock left going would never yield one.
     await new Promise((resolve) => setTimeout(resolve, 1));
-    return says200({ steps: 1, status: over ? "stopped" : "running", detail: "" });
+    return says200({ steps: 1, status: over ? "stopped" : "running",
+                     detail: over ? "core refused" : "" });
   }
   if (url === "/api/board/artefacts") {
     return says200({ enabled: true, roots: ["build"], artefacts: ["a.bin", "b.bin"].map(
@@ -206,8 +212,10 @@ const press = async (name, pressed = button) => {
   const done = $(pressed).handlers.click();
   const atOnce = disabled();
   await done;
+  const before = ran.length;
   await quiet();
-  after[name] = { posted: structuredClone(posted), says: $(says).textContent,
+  after[name] = { ticks: ran.length - before, posted: structuredClone(posted),
+                  says: $(says).textContent,
                   report: $("board-report").textContent, label: $("sketch-build").textContent,
                   panes: ["registers", "listing", "hexdump"].map((id) => text($(id))),
                   console: $("board-console").textContent,
@@ -305,6 +313,47 @@ const queued = tap(button);
 tickHeld.open();
 tickHeld = null;
 await landed("behind a held tick", queued);
+
+const started = after.started = [];
+const pressUnpickedOverARun = async () => {
+  const before = ran.length;
+  tap("board-go");
+  await until(() => ran.length > before + 1);
+  started.push($(says).textContent);
+  await pressUnpicked("running");
+};
+const ended = async (name) => {
+  await until(() => $("board-go").textContent === "Run");
+  after[name] = { says: $(says).textContent };
+};
+if (unpicked.length) {
+  await press("again");
+  await pressUnpickedOverARun();
+  tap("board-go");
+  await ended("stopped");
+  await pressUnpickedOverARun();
+  over = true;
+  await ended("ended by the core");
+  over = false;
+  await pressUnpicked("ended");
+  await pressUnpickedOverARun();
+  await press("not built", "sketch-build");
+  await ended("stopped for a build");
+  await pressUnpickedOverARun();
+  await press("replaced");
+  tickHeld = gate();
+  tap("board-go");
+  await until(() => $("board-go").textContent === "Stop");
+  tap("board-go");
+  tap("board-go");
+  await pressUnpicked("held");
+  tickHeld.open();
+  tickHeld = null;
+  await quiet();
+  after.released = { says: $(says).textContent, go: $("board-go").textContent };
+  tap("board-go");
+  await ended("stopped again");
+}
 console.log(JSON.stringify(after));
 """
 
@@ -436,3 +485,31 @@ def test_no_run_goes_on_into_the_board_that_replaced_its_own(seen):
                 button, press, told)
             assert told["go"] == "Run", (button, press, told)
             assert told["disabled"] == [False] * 5, (button, press, told)
+
+
+def test_a_press_with_nothing_picked_is_explained_past_the_next_tick(seen):
+    """Before OH-549 the next tick of a running board emptied the error line,
+    so the press looked as if it had done nothing."""
+    for button, reasons in UNPICKED.items():
+        for reason, _ in reasons:
+            told = seen[button][f"running: {reason}"]
+            assert told["ticks"] > 1, (button, reason, told)
+            assert told["says"] == reason, (button, reason, told)
+            assert " instructions" in told["report"], (button, reason, told)
+        if reasons:
+            # Pressed while a Run waited for the last tick before it.
+            released = seen[button]["released"]
+            assert released == {"says": reasons[-1][0], "go": "Stop"}, (button, released)
+
+
+def test_that_reason_goes_when_the_board_stops_or_starts_or_a_load_works(seen):
+    for button in ("board-load", "artefact-load"):
+        after = seen[button]
+        for when in ("stopped", "stopped for a build", "stopped again"):
+            assert after[when]["says"] == "", (button, when)
+        assert after["started"] and not any(after["started"]), (button, after["started"])
+        assert after["ended by the core"]["says"] == "core refused", (
+            button, after["ended by the core"])
+        assert after["replaced"]["says"] == "", (button, after["replaced"])
+        assert " bytes of bin on " in after["replaced"]["report"], (
+            button, after["replaced"])
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 9e291f91..0b9c802e 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -525,6 +525,11 @@ let boardImage = null;
 /** Whether a Load or a sketch build is under way; see `whileReplacing`. */
 let replacing = false;
 
+/** Why the last press of a Load failed, until a run starts or is stopped. With
+ *  nothing picked a running board runs on, and each tick writes the error line
+ *  anew, so it repeats this (OH-549). */
+let loadFailure = "";
+
 /** Base64 of a File, without the `data:` prefix the reader puts in front. */
 function fileAsBase64(file) {
   return new Promise((resolve, reject) => {
@@ -596,8 +601,10 @@ async function whileReplacing(replace) {
  *  answer, or the drawing after it failed. The report stands: it names the
  *  board that is loaded, or says that none is (OH-511, OH-528). */
 function pressLoad(load) {
-  return whileReplacing(load).catch((error) =>
-    boardSays($("board-report").textContent, String(error.message || error)));
+  return whileReplacing(load).catch((error) => {
+    loadFailure = String(error.message || error);
+    boardSays($("board-report").textContent, loadFailure);
+  });
 }
 
 async function loadBoardImage() {
@@ -1033,6 +1040,7 @@ function showBoardRunning(on) {
  *  200,000-instruction request through -- and the page would then say "entered
  *  at 0x00000000" beside a board that had already run past it. */
 async function stopBoardClock() {
+  loadFailure = "";
   // No early return on `running`: `stop()` clears it at once while the tick
   // in flight is still on its way, and a caller that did not wait for it
   // would have that tick's steps land after its own zeroing (OH-232).
@@ -1066,6 +1074,7 @@ async function runLoadedBoard() {
     boardSays("Nothing loaded yet.", "Load an image before running it.");
     return;
   }
+  loadFailure = "";
   if (boardClock?.running) {
     boardClock.stop();
     return;
@@ -1094,7 +1103,8 @@ async function runLoadedBoard() {
       const state = await api(boardStateUrl());
       renderBoardConsole(state.uart);
       renderBoardState(state);
-      boardSays(runLine(report), stopDetail(report.status, report.detail));
+      boardSays(runLine(report),
+                stopDetail(report.status, report.detail) || loadFailure);
     },
   });
 
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-528 to be done, OH-547 to be done, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
