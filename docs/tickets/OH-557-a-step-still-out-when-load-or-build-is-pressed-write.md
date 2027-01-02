---
id: OH-557
title: A Step still out when Load or Build is pressed writes over the new board's
  report
status: open
priority: P2
owner: worker/oh-557
created: '2026-12-25'
---

Found by OH-547's reviewer, and seen by its worker in a probe that runs the page's own `webui/static/emulator.js` against a fake server. Load and Build wait for the clock's last tick before they ask for the new board, but not for a Step. So three things can go wrong when Load or Build is pressed while a Step is still out:

- **The report is lost.** When the Step's answer comes after the new board's, the report reads "<new board>: stepped. pc ..." and the line that said what was loaded or built is gone. This was seen, and it is the same before and after OH-547.
- **The step can run on the new board**, if its request reaches the server after the load. The reviewer saw this too.
- **The Step can throw**, if the answer to that load is lost: `stepLoadedBoard` then reads `boardImage.board` with `boardImage` null. This was read in the code and not run.

The reviewer saw one more, with a Run instead of a Load: a Step that lands after a new clock has started calls `showBoardRunning(false)`, so the button says "Run" over a running board.

Likely one fix: Load, Build and Run wait for a Step that is out as they wait for the clock. The 8086's own Load, `loadSelected`, does not go through `whileReplacing` either; check whether it needs the same.

The fix needs `webui/static/emulator.js`, which OH-536 claims (lent by OH-161), and goes in after OH-547, whose patch adds `whileReplacing`. tests/webui/test_refused_state_load.py, in that patch, already holds requests back and presses the buttons.

Done when a test presses Step and then Load, and Step and then Build, with the step answered last, and the report still says what was loaded or built and the new board has taken no step.

**Note 2026-12-25:** Skipped in the OH-554..559 batch (2026-12-25): the fix needs webui/static/emulator.js, which OH-536 (in progress) claims. Nothing was changed. Set open at P2 to be taken once OH-536 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, over OH-503's, OH-511's, OH-528's, OH-547's and OH-549's changes, which wait for the same file.

## The fix

- **Load, Build, Run and the 8086's Load wait for a Step that is out**, as they wait for the clock's last tick. In webui/static/emulator.js the Step button keeps its promise in `boardStepping`, and `boardSettled` waits for that and for the tick. It reads both before its first wait, so a Step never waits for itself.
- **A Run that was waiting gives way** to whatever stopped the clock after it: Load, Build, Step or the 8086's Load. `stopBoardClock` counts in `boardStops`, and a Run that finds the count moved does not start. This replaces OH-547's check of `replacing` in `runLoadedBoard`.
- **A Step that lands keeps the reason** that OH-549's `loadFailure` holds, so "Pick a board first." is still there after it.
- **The 8086's Load was affected**: a Step that landed after it drew the board over the 8086's panes. It already calls `stopBoardClock`, so the same change covers it.
- **Not done by turning the buttons off** during a Step: that would take the keyboard focus off the button and make it flicker, and would not cover the 8086's Load.

### What was checked

- **The new tests fail** on the code before, both of them and no other. Each press in them went wrong there by itself. Ten versions of the fix with one part taken out or changed each fail too.
- **tests/webui passes** with the five earlier patches and this one on master at b4f13dd5: 1117 passed, 298 skipped, 7 expected failures. tests/rules passes too: 1054.
- **In Chromium**, with a real server and a loaded Uno: before, Step and then Load left "Arduino Uno: stepped. pc 0x0000" over the load, both when the step's own answer was late and when its state was. Now the load's report stays. Step and then Run says Stop over the running board. Build was not tried in the browser, only in the node tests.
- **An opus reviewer who did not write it approved it**, twice: the first version, and the one here, which changes tests and comments only. It pressed the buttons in about 2,850 random orders with slow and refused answers and found no two of its runs, loads or builds at once and no button left off. The old code fails within 150.
- **OH-455's resolved commits** (`oh-455-over-547`) go over this one with no conflict, and the page tests pass there. OH-471's emulator.js patch and OH-591's apply over it with `git apply --3way`.

### What it does not cover

- A Step that the server refuses writes its own reason over "Pick a board first." when Load was pressed after it with nothing picked. A refused Run does the same.
- Pressing Stop just after Step starts the board again: OH-595. An 8086 Load pressed while a board Load is out loses the panes to it: OH-596. Both were there before.
- No test holds the counter or the register pane after these presses, nor a refused Step followed by Run, Step or the 8086's Load. The reviewer tried those three by hand and they were right.
- Not run: `tools/checkall.py` with the change, tests/webui/test_site_browser.py, and the checks that need a PICSimLab source.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547 and OH-549, in that order; this patch sits on top of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-557 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py tests/webui/test_board_session_fault.py`.
3. Cherry-pick 5e1f0699, the last commit of the local branch `oh-557-owner`, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## Milestones

- [x] A test presses Step and then each Load and Build with the step answered last, and the report still says what was loaded or built.
- [x] The same test shows that the new board has taken no step, with the step's request held back until after the press.
- [x] A test presses Step and then a Load whose answer is lost, and the Step throws nothing of its own.
- [x] A test presses Step and then Run, and the button says Stop over the running board.
- [x] The 8086's own Load is checked against a Step that is out, and is either held by a test or written down here as not affected.
- [x] The new tests fail on the code before, and tests/webui passes with the change over the five earlier patches on the current master.
- [x] A reviewer who did not write the change approves it, and this ticket says how to land it.

**Note 2026-12-25:** Landing came back at claim check: the files of OH-595 and OH-596, filed from here, were checked while holding OH-557, and each belongs to its own ticket. Nothing had been pushed. The three commits land one at a time, each checked under its own id.

**Note 2026-12-25:** Written, tested and approved by an opus reviewer who did not write it. It waits for OH-536, which claims webui/static/emulator.js (lent by OH-161), then for OH-503, OH-511, OH-528, OH-547 and OH-549, which go in first. The commit is 5e1f0699 on the local branch `oh-557-owner`: webui/static/emulator.js, tests/webui/test_refused_state_load.py and tests/webui/test_board_session_fault.py. The same patch is below.

## The patch

To those three files, over OH-503's, OH-511's, OH-528's, OH-547's and OH-549's.

```diff
diff --git a/tests/webui/test_board_session_fault.py b/tests/webui/test_board_session_fault.py
index b41986e9..c0e44b48 100644
--- a/tests/webui/test_board_session_fault.py
+++ b/tests/webui/test_board_session_fault.py
@@ -653,7 +653,8 @@ const $ = (id) => (elements[id] ??= { textContent: "", value: "" });
 let boardImage = { board: "XIAO-RP2040-DIP" };
 let boardClock = null;
 let boardRunning = null;
-let replacing = false;
+let boardStepping = null;
+let boardStops = 0;
 let loadFailure = "";
 let boardSteps = 0;
 let replies = [];
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index 28c3f80d..0393dbbd 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -1,7 +1,8 @@
 # OpenHardware — a load whose state fetch is refused is still a load (OH-503, OH-511),
 # and one that never happened leaves the board there was (OH-528). A sketch build
 # is held to the same, and no Run outlives the board it was pressed for (OH-547).
-# A press with nothing picked is still explained once a running board ticks (OH-549).
+# A press with nothing picked is still explained once a running board ticks (OH-549),
+# and a Step still out when a button is pressed lands before it (OH-557).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -63,6 +64,12 @@ UNPICKED = {"board-load": [[NO_BOARD, {"board-pick": ""}],
 #: Last, for a Load: press it with each of `UNPICKED` over a running board, and
 #: end that run by Stop, by the core, by a build that is refused and by a load
 #: that works; then press it behind Run, Stop, Run and one held tick.
+#:
+#: And with a Step held, first on its way to the server and then with its state
+#: on the way back: press the button, press it with the load's answer lost,
+#: press it with no board picked, press Run, press Run and Step, and press the
+#: 8086's Load, and let the Step go once each has done all it can. Then press
+#: the button behind a Step the server refuses.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -81,7 +88,7 @@ const element = () => {
   const handlers = {};
   return {
     textContent: "", children: [], hidden: false, value: "", dataset: {}, style: {},
-    classList: { toggle() {} }, handlers,
+    classList: { add() {}, toggle() {} }, handlers,
     addEventListener(name, handler) { handlers[name] = handler; },
     append(...added) { this.children.push(...added); },
     replaceChildren(...added) { this.children = added; },
@@ -112,6 +119,14 @@ const gate = () => {
 const boardsListed = gate();
 let loadHeld = null;
 let tickHeld = null;
+let refuseStep = false;
+/** What holds the next Step: its `run` or its `state`. */
+const stepHeld = {};
+const through = async (half) => {
+  const held = stepHeld[half];
+  delete stepHeld[half];
+  await held?.shut;
+};
 const BUTTONS = ["board-load", "artefact-load", "board-go", "board-step", "sketch-build"];
 const disabled = () => BUTTONS.map((id) => $(id).disabled);
 const posted = [];
@@ -137,6 +152,10 @@ globalThis.fetch = async (url, options = {}) => {
       (name) => ({ name, runnable: true, buildable: true })), waiting: [] });
   }
   if (url === "/api/board/run") {
+    if (JSON.parse(options.body).steps === 1) {
+      await through("run");
+      if (refuseStep) return says400("step refused");
+    }
     ran.push(session);
     await tickHeld?.shut;
     // A turn of the event loop, or a clock left going would never yield one.
@@ -158,7 +177,12 @@ globalThis.fetch = async (url, options = {}) => {
     if (loseAnswer) throw new TypeError("answer lost");
     return says200(url.endsWith("compile") ? { ok: true, bytes: 4 * session, board: image() } : image());
   }
-  if (url === "/api/board/state") return says200(state());
+  if (url === "/api/board/state") {
+    const answer = says200(state());
+    await through("state");
+    return answer;
+  }
+  if (url === "/api/load") return says200({});
   if (url.startsWith("/api/board/state?words=")) return says400("words refused");
   if (url.startsWith("/api/board/pins?")) return says200(pins);
   return says400("unrouted " + url);
@@ -276,6 +300,8 @@ const landed = async (name, pressed, held = {}) => {
   await pressed;
   await quiet();
   after[name] = { session, ran: ran.slice(before), report: $("board-report").textContent,
+                  error: $("board-error").textContent,
+                  machine: vm.runInContext("panes", page),
                   go: $("board-go").textContent, disabled: disabled(), held };
   over = true;          // ends a clock left going, so a miss is red and not a hang
   await quiet();
@@ -354,6 +380,49 @@ if (unpicked.length) {
   tap("board-go");
   await ended("stopped again");
 }
+
+vm.runInContext('SAMPLES = [{ hex: "", watch: 0 }]; refresh = async () => {};', page);
+$("sample").value = "0";
+const behindAStep = async (name, half, ...buttons) => {
+  const held = stepHeld[half] = gate();
+  tap("board-step");
+  await until(() => !(half in stepHeld));
+  const before = ran.length;
+  // Not awaited: a press of Run is over only when its run is.
+  buttons.forEach(tap);
+  await quiet();
+  const end = landed(`${half}: ${name}`, null, ran.slice(before));
+  held.open();
+  await end;
+};
+for (const half of ["run", "state"]) {
+  await press("again");
+  await behindAStep("replaced", half, button);
+  await behindAStep("run", half, "board-go");
+  await behindAStep("run and stepped", half, "board-go", "board-step");
+  $("board-pick").value = "";
+  await behindAStep("unpicked", half, button);
+  $("board-pick").value = board;
+  $("board-pick").handlers.change();
+  loseAnswer = true;
+  await behindAStep("lost", half, button);
+  loseAnswer = false;
+  await press("again");
+  await behindAStep("8086", half, "load");
+}
+await press("again");
+refuseStep = true;
+await behindAStep("refused, then replaced", "run", button);
+refuseStep = false;
+tickHeld = gate();
+tap("board-go");
+await until(() => $("board-go").textContent === "Stop");
+tap("board-go");
+tap("board-go");
+const overtaking = landed("a Run overtaken by a Step", tap("board-step"));
+tickHeld.open();
+tickHeld = null;
+await overtaking;
 console.log(JSON.stringify(after));
 """
 
@@ -513,3 +582,51 @@ def test_that_reason_goes_when_the_board_stops_or_starts_or_a_load_works(seen):
         assert after["replaced"]["says"] == "", (button, after["replaced"])
         assert " bytes of bin on " in after["replaced"]["report"], (
             button, after["replaced"])
+
+
+def test_a_step_still_out_lands_before_what_was_pressed_after_it(seen):
+    """Before OH-557 its answer wrote "stepped" over what had been loaded or
+    built, and a Step whose request came late stepped the new board."""
+    for button, _, _, _ in LOADS:
+        for press in ("run: replaced", "state: replaced", "run: refused, then replaced"):
+            told = seen[button][press]
+            assert f"{4 * told['session']} bytes of bin on {BOARD}" in told["report"], (
+                button, press, told)
+            assert told["error"] == "", (button, press, told)
+            assert told["session"] not in told["ran"], (button, press, told)
+            assert told["disabled"] == [False] * 5, (button, press, told)
+
+        for half in ("run", "state"):
+            # It read the board's name, and there was then no board.
+            told = seen[button][f"{half}: lost"]
+            assert told["report"] == "Nothing loaded yet.", (button, half, told)
+            assert told["error"] == ("" if button == "sketch-build" else "answer lost"), (
+                button, half, told)
+
+            # The 8086's own Load, whose panes it drew the board over.
+            told = seen[button][f"{half}: 8086"]
+            assert told["machine"] == "i8086", (button, half, told)
+
+            if button != "sketch-build":
+                told = seen[button][f"{half}: unpicked"]
+                assert told["error"] == NO_BOARD, (button, half, told)
+
+
+def test_a_run_and_a_step_pressed_together_never_overlap(seen):
+    """Before OH-557 a Run started under a Step still out, and one left waiting
+    started under the Step pressed after it, which then left the button saying
+    "Run" over a running board."""
+    for button, *_ in LOADS:
+        for half in ("run", "state"):
+            told = seen[button][f"{half}: run"]
+            assert told["held"] == [], (button, half, told)
+            assert told["go"] == "Stop", (button, half, told)
+            assert " instructions" in told["report"], (button, half, told)
+
+        # Only the steps: the one held on its way out, and the one after it.
+        for press, steps in (("run: run and stepped", 2), ("state: run and stepped", 1),
+                             ("a Run overtaken by a Step", 1)):
+            told = seen[button][press]
+            assert told["ran"] == [told["session"]] * steps, (button, press, told)
+            assert told["go"] == "Run", (button, press, told)
+            assert told["report"].startswith(f"{BOARD}: stepped."), (button, press, told)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 0b9c802e..982305bf 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -1032,23 +1032,38 @@ function showBoardRunning(on) {
   $("board-go").textContent = on ? "Stop" : "Run";
 }
 
-/** Stop the clock and wait for the tick already in flight to land.
+/** The last press of Step, which never rejects: its button's `.catch` is in it. */
+let boardStepping = null;
+
+/** How often the clock has been told to make way. A Run that finds this moved
+ *  on after its wait has been overtaken, and does not start (OH-557). */
+let boardStops = 0;
+
+/** Wait for the tick and the Step that are out **now**: both are read before
+ *  the first wait, so a Step can ask this without waiting for itself. */
+function boardSettled() {
+  // A rejection here belongs to whoever pressed Run, and the click handler
+  // that started it has already reported it. Observing it a second time would
+  // put one failure on the page twice.
+  return Promise.all([boardRunning?.catch(() => {}), boardStepping]);
+}
+
+/** Stop the clock and wait for the tick or Step already in flight to land.
  *
- *  **Awaited rather than merely asked**, because every caller is about to
+ *  **Awaited rather than merely asked**, because most callers are about to
  *  replace the image on the board. `stop()` takes effect at the END of the
  *  tick in flight, so a caller that did not wait would let one more
  *  200,000-instruction request through -- and the page would then say "entered
- *  at 0x00000000" beside a board that had already run past it. */
+ *  at 0x00000000" beside a board that had already run past it. A Step still
+ *  out would do the same, and write over what was loaded (OH-557). */
 async function stopBoardClock() {
   loadFailure = "";
+  boardStops += 1;
   // No early return on `running`: `stop()` clears it at once while the tick
   // in flight is still on its way, and a caller that did not wait for it
   // would have that tick's steps land after its own zeroing (OH-232).
   boardClock?.stop();
-  // A rejection here belongs to whoever pressed Run, and the click handler
-  // that started it has already reported it. Observing it a second time would
-  // put one failure on the page twice.
-  await boardRunning?.catch(() => {});
+  await boardSettled();
 }
 
 /** Press Run and the board keeps going; press it again and it stops.
@@ -1090,9 +1105,11 @@ async function runLoadedBoard() {
   // still in flight. Wait for it, so two presses behind one held tick make one
   // clock and not two. A Load or Build pressed behind this one waits for the
   // same tick, and the board it brings is not the one Run was pressed for
-  // (OH-547).
-  await boardRunning?.catch(() => {});
-  if (replacing || boardClock?.running) return;
+  // (OH-547). A Step out is waited for too, or it would land on a running
+  // board and say that it had stopped (OH-557).
+  const stops = boardStops;
+  await boardSettled();
+  if (boardStops !== stops || boardClock?.running) return;
   boardClock = new window.BoardClock.Clock({
     run: (steps) => api("/api/board/run", { steps }),
     now: () => performance.now(),
@@ -1138,7 +1155,7 @@ async function stepLoadedBoard() {
   const state = await api(boardStateUrl());
   renderBoardState(state);
   boardSays(stepLine(boardImage.board, state, $("where").textContent),
-            stopDetail(state.status, state.detail));
+            stopDetail(state.status, state.detail) || loadFailure);
 }
 
 /** The previous board register snapshot, keyed by name, for the "changed"
@@ -1423,7 +1440,7 @@ function wire() {
     window.boardPins?.reload().catch(() => {});
   });
   $("board-step").addEventListener("click", () =>
-    stepLoadedBoard().catch((error) => boardSays($("board-report").textContent, String(error.message || error))));
+    boardStepping = stepLoadedBoard().catch((error) => boardSays($("board-report").textContent, String(error.message || error))));
   $("board-load").addEventListener("click", () =>
     pressLoad(loadBoardImage));
   $("board-go").addEventListener("click", () =>
```

**Note 2027-01-02:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims webui/static/emulator.js.
