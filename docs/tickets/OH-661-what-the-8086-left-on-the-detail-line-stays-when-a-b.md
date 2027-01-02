---
id: OH-661
title: What the 8086 left on the detail line stays when a board takes the panes
status: blocked
priority: P2
owner: worker/oh-661
created: '2026-12-25'
---

Raised by OH-653's reviewer, who ran it on 2026-12-25 in the probe of tests/webui/test_refused_state_load.py, over OH-653's patch and over the patches under it, with the same result.

Press the 8086's Reset, then a board's Load. While the board's load, or the state asked for after it, is still out, have the Reset refused. The 8086 is still shown, so the reason goes on the detail line, as it should. Then let the board come up: 'reset refused' stays on the line, now the board's. The same is left where an 8086 Load is refused over one board and a second board is then loaded.

`renderBoardState` in webui/static/emulator.js never writes the detail line, so whatever was there stays. Clearing it in `showMachine` alone is not the answer: an 8086 Load pressed after the board's, and refused before that board is up, would lose its reason, which OH-653's tests want said.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-653. No claim is made here, because the claim check allows a file one open ticket.

Done when a test has a Reset refused while a board is loading, lets the board come up, and finds the detail line empty, while an 8086 Load pressed after the board's keeps its reason, and fails without the fix.

## Milestones

- [x] 1. A Reset refused while a board's load, its state, or the state after a refused one is out leaves the detail line empty once that board is up, and the test for it fails without the fix.
- [x] 2. An 8086 Load refused over one board leaves the line empty once a second board is loaded, and the test for it fails without the fix.
- [x] 3. An 8086 Load pressed after the board's keeps its reason, refused before that board is up or after it, and through a later tick and Step of the board.
- [x] 4. All of tests/webui passes with the fix as it does without it, and each part of the fix, taken out, fails a test.
- [x] 5. The patches waiting for webui/static/emulator.js go on over it, or their conflicts are named in this ticket.
- [x] 6. An opus reviewer who did not write it approves the change.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Skipped by batch-oh-661 and set open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). showMachine, renderBoardState and every write of the detail line are in that file. No claim is made and nothing is written for it. It still goes in after OH-653, as the body says.

**Note 2026-12-26:** Taken by worker/oh-661. OH-536 still claims webui/static/emulator.js (checked with tickets.py owner), so nothing is claimed here. The fix is built and tested in a copy, over OH-653's local branch `oh-653-owner`, e792e799, and only this file is landed.

## The fix

A board that draws into the panes now empties the detail line, in `showMachine`. The exception is the refusal of an 8086 Load pressed after that board's: it would have taken the panes, so its reason stays, whether it is refused before the board is up or after.

To tell the two apart, the line now carries the number of the 8086 Load whose refusal it has, and 0 for anything else. All writes of the line go through one new function, `say`, so the number cannot be left over from an earlier text. An older 8086 state that is answered after a refusal no longer writes the line at all, where before it blanked the reason and then put it back. The 8086 taking the panes empties nothing, so a halt stays until its next state is drawn.

### What was checked

- Four new tests in tests/webui/test_refused_state_load.py. The first has a Reset refused while a board's load is out, while its state is out, and while the state after a refused one is out, and an 8086 Load refused over one board before a second is loaded; each leaves the line empty once the board is up. The second has an 8086 Load pressed after the board's, and finds its reason kept through that board coming up, running and stepping, and gone when a newer board is loaded; the same for an 8086 Load refused once the board is up. The third steps the board loaded before. The fourth has an 8086 halt stay on the line until the next Load's state is drawn.
- Without the fix the first three fail and the fourth passes: it guards what must not change. With the fix the whole file passes, 36 tests.
- Ten changes to the fix each fail a test: no clearing, clearing always, clearing for the 8086 too, `<` for `<=`, an older state writing the line, and five that lose the number or keep an old one.
- Chromium, on the page webui/emulator_server.py serves, over an Adafruit QT Py ESP32-C3, with the board's load held and the refusals made by Playwright. With the fix a refused Reset is gone once the board is up; a refused Load pressed after the board's stays while the board comes up and is stepped, and goes when the board is loaded again. Without the fix all of it stays.
- The whole of tests/webui in the copy, over OH-653's patch and the fifteen under it on master at 73a209c4, in four parts: 1156 passed, 353 skipped, 9 expected failures, none failed. Without the fix: 1152 passed and the rest the same. check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. The three checks that need PICSimLab's source and checkall were not run.
- An opus reviewer who did not write it asked for changes to the first form, ran its own changes against the amended one and approved it, then approved the later step from `>` to `>=`, which moves nothing on this branch and which OH-664 needs.

### What it does not cover

Where the 8086 has the panes, its Load is refused, and the board loaded before is then stepped or run, not loaded, that reason stays on the line until something newer is loaded. A board's Step and Run have no press number to compare. An address typed after an 8086 Load, whose state wipes that Load's reason, is OH-664's.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, OH-646, OH-649, OH-650 and OH-653, in that order; this patch sits on top of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-26 OH-536 does, lent by OH-161), then `tickets.py set OH-661 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-661-owner`, fcafdf47, or take the patch out of this file and `git apply --3way` it.
4. The other waiting patches may go in before or after it. Each was tried over it, and test_refused_state_load.py passes with it:
   - OH-652, OH-659, OH-455's two commits, OH-471's emulator.js part and OH-591 go on without conflict in emulator.js, and so do OH-660 over OH-651, OH-664 (196bc523) over OH-658, and this commit over `oh-653-over-663`, which holds OH-657, OH-658 and OH-663. Over that last one only the comment at the top of the test file conflicts: keep OH-657's "Reset, Load and Run" sentence and this patch's.
   - OH-664 needs the `>=` in `if (question >= refused)`: it gives a refused Reset or Load the number of the next question, and with `>` four tests fail over it.
   - OH-651 (9bb114ff) and OH-655 (189bf2ac): only the comment at the top of the test file conflicts. Keep both sentences.
   - OH-656, OH-657 and OH-658 were tried with OH-652 under them, as they need it.
   - OH-656 (f985d092, or 3c524c4e over OH-657): conflicts in `refresh`. Keep `if (question >= refused) say(state.detail || "");` and drop the `rememberPrevious` line under it.
   - OH-662 (457d7340, over OH-656): conflicts in `refresh`. Keep `renderRegisters(state);` and drop the `const said` line.
   - OH-657 (8f425ce4): the same comment in the test file, and the comment above `pressed8086`, as it does over OH-653. Keep "dealt with" from OH-653 and the "Reset, Load and Run" sentence from OH-657.
   - OH-658 (d3c81bb0): conflicts at the 8086 Load's listener, as it does over OH-653. Keep the `const press = ++presses;` body, call `replace8086(loadSelected(press), press)`, and have `replace8086(work, press)` hand `press` on to `press8086(work, press)`.
   - A test-file conflict in the probe script is two parts added at one place: keep both.
5. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index 2899ff69..2169be38 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -11,7 +11,9 @@
 # (OH-642). The Run and Step keys do only what their buttons would (OH-647), and
 # with Ctrl, Alt or Command held they are the browser's (OH-649). The 8086's Reset
 # and Load wait for what was pressed before them (OH-650), and what an 8086 button
-# is refused is not said on the line of a board loaded since (OH-653).
+# is refused is not said on the line of a board loaded since (OH-653). What the 8086
+# left there goes when a board takes the panes, but not the refusal of a Load pressed
+# after that board's (OH-661).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -118,6 +120,14 @@ MODIFIERS = ["ctrlKey", "altKey", "metaKey"]
 #: board's load first, press the 8086's Reset or Load, and refuse that once the
 #: board is up. Then press the 8086's Load over a board, and have it refused.
 #:
+#: And with the board's load held, its state, or its state after a refused one, have
+#: the 8086's Reset refused, or its Load, pressed after the board's or before it, and
+#: let the board up. Then run and step that board, and load the next. And do it with
+#: the Load refused once the board is up, and with an address's state answered after
+#: the refusal and a newer one refused before it.
+#: And leave each thing on the 8086's line that can be there, and step the board
+#: loaded before. And hold an 8086 Load's state with its program's halt on the line.
+#:
 #: And with a board loaded, then with the 8086 back, its Run held between two
 #: bursts, and its program over, press each of `KEYS`. Over the board and with the
 #: 8086 back, press each with each of `MODIFIERS` held first. Prints what each
@@ -187,6 +197,7 @@ let refuseSample = false;
 let refuseSampleState = false;
 let refuseReset = false;
 let sampleOver = false;
+let sampleDetail = "";
 /** How many Steps and bursts of a Run the 8086 has been asked for. */
 let sampleSteps = 0;
 /** The first byte of each 8086 state asked for to be drawn. */
@@ -274,7 +285,8 @@ globalThis.fetch = async (url, options = {}) => {
       registers: Object.fromEntries(
         vm.runInContext("REGISTER_ORDER", page).map((name) => [name, 0x86 + sampleSteps])),
       flags: {}, disassembly: [], memory: { address: at, bytes: [0] },
-      status: sampleOver ? "halted" : "running", steps: 86 + sampleSteps });
+      status: sampleOver ? "halted" : "running", steps: 86 + sampleSteps,
+      detail: sampleDetail });
     // A Step asks for one byte first, for the registers it moves from.
     if (asked.get("len") === "1") return answer;
     askedAt.push(at);
@@ -834,6 +846,102 @@ for (const id of ["reset", "load"]) {
   await refuseOverABoard(`8086 ${id} pressed while a board loads`, held);
 }
 await refuseOverABoard("8086 load pressed over a board", await pressSampleHeld("load"));
+/** Have the 8086's `id` refused at once. */
+const refuse = async (id) => {
+  refuseReset = refuseSample = true;
+  tap(id);
+  await quiet();
+  refuseReset = refuseSample = false;
+};
+const line = () => [vm.runInContext("panes", page), $("detail").textContent];
+/** The line once the board has run, then stepped, then been loaded again. */
+const linesOfTheBoard = async () => {
+  const before = ran.length;
+  tap("board-go");
+  await until(() => ran.length > before + 1);
+  over = true;
+  await quiet();
+  over = false;
+  const lines = [line()];
+  await tap("board-step");
+  await quiet();
+  lines.push(line());
+  await press("again");
+  return [...lines, line()];
+};
+for (const [out, half, watch] of [["load", "load", ""], ["state", "state", ""],
+                                  ["state after a refused one", "state", "0x1"]]) {
+  for (const [name, id, first] of [["reset", "reset"], ["load", "load"],
+                                   ["load pressed first", "load", true]]) {
+    await tap("load");
+    const early = first && await pressSampleHeld(id);
+    $("board-watch").value = watch;
+    const loading = await pressHeld(half);
+    if (first) early.open("late refused");
+    else await refuse(id);
+    await quiet();
+    const lines = [line()];
+    loading.open();
+    await quiet();
+    lines.push(line());
+    $("board-watch").value = "";
+    after[`line: ${name} refused, board's ${out} out`] =
+      [...lines, ...await linesOfTheBoard()];
+  }
+}
+await refuse("load");
+after["line: load refused over a board"] = [line(), ...await linesOfTheBoard()];
+{
+  await tap("load");
+  const loading = await pressHeld("load");
+  const held = await pressSampleHeld("load");
+  const older = await holdState(null, () => typeAddress("0x300"));
+  refuseSampleState = true;
+  typeAddress("0x300");
+  await quiet();
+  refuseSampleState = false;
+  held.open("late refused");
+  await quiet();
+  older.open();
+  await quiet();
+  const lines = [line()];
+  loading.open();
+  await quiet();
+  after["line: load refused, then an older state drawn"] = [...lines, line()];
+}
+for (const [name, leaves] of [
+  ["a refused reset", () => refuse("reset")],
+  ["a load's refused state", async () => {
+    refuseSampleState = true;
+    await tap("load");
+    refuseSampleState = false;
+  }],
+  ["a halt after a refused load", async () => {
+    await refuse("load");
+    sampleDetail = "halted at hlt";
+    await tap("step");
+    sampleDetail = "";
+  }]]) {
+  await press("again");
+  await tap("load");
+  await leaves();
+  await quiet();
+  const lines = [line()];
+  await tap("board-step");
+  await quiet();
+  after[`line: ${name}, then a board's step`] = [...lines, line()];
+}
+{
+  await tap("load");
+  sampleDetail = "halted at hlt";
+  await tap("step");
+  sampleDetail = "";
+  const held = await holdState("load");
+  const lines = [line()];
+  held.open();
+  await quiet();
+  after["line: a halt, with the next load's state out"] = [...lines, line()];
+}
 const pressKey = async (when, key, modifier) => {
   const before = shown();
   const asked = fetched.length;
@@ -1294,6 +1402,51 @@ def test_an_8086_load_pressed_after_a_boards_says_why_it_was_refused(seen):
                 button, when, told)
 
 
+def test_what_the_8086_left_on_the_line_goes_when_a_board_is_loaded(seen):
+    """Before OH-661 "reset refused" stayed there over the new board. So did the
+    refusal of an 8086 Load pressed before the board's."""
+    for button, *_ in LOADS:
+        for name, said in (("reset", "reset refused"),
+                           ("load pressed first", "late refused")):
+            for out in ("load", "state", "state after a refused one"):
+                lines = seen[button][f"line: {name} refused, board's {out} out"]
+                assert lines == [["i8086", said], *[[BOARD, ""]] * 4], (
+                    button, name, out, lines)
+
+
+def test_an_8086_load_pressed_after_a_boards_keeps_its_reason_until_the_next(seen):
+    """Through that board coming up, its run and its step, and where the Load is
+    refused once the board is up (OH-661)."""
+    for button, *_ in LOADS:
+        for out in ("load", "state", "state after a refused one"):
+            lines = seen[button][f"line: load refused, board's {out} out"]
+            assert lines == [["i8086", "sample refused"],
+                             *[[BOARD, "sample refused"]] * 3, [BOARD, ""]], (
+                button, out, lines)
+        lines = seen[button]["line: load refused over a board"]
+        assert lines == [*[[BOARD, "sample refused"]] * 3, [BOARD, ""]], (button, lines)
+        lines = seen[button]["line: load refused, then an older state drawn"]
+        assert lines == [["i8086", "late refused"], [BOARD, "late refused"]], (
+            button, lines)
+
+
+def test_what_the_8086_left_on_the_line_goes_when_a_board_steps(seen):
+    """The board loaded before the 8086 takes the panes back by its own Step."""
+    for button, *_ in LOADS:
+        for name, said in (("a refused reset", "reset refused"),
+                           ("a load's refused state", "state refused"),
+                           ("a halt after a refused load", "halted at hlt")):
+            lines = seen[button][f"line: {name}, then a board's step"]
+            assert lines == [["i8086", said], [BOARD, ""]], (button, name, lines)
+
+
+def test_an_8086_halt_stays_on_the_line_until_the_next_state_is_drawn(seen):
+    """The 8086 taking the panes, as each Load of its own does, empties nothing."""
+    for button, *_ in LOADS:
+        lines = seen[button]["line: a halt, with the next load's state out"]
+        assert lines == [["i8086", "halted at hlt"], ["i8086", ""]], (button, lines)
+
+
 def test_the_run_and_step_keys_do_nothing_over_a_board(seen):
     """Before OH-647 they ran and stepped the 8086 nobody sees, and Run wrote an
     error on the board's detail line."""
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 2ce90583..a48f3652 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -163,12 +163,20 @@ function renderMemory(memory) {
   dump.replaceChildren(...lines);
 }
 
+/** What the detail line has: the number of the 8086 Load whose refusal it is, and 0
+ *  for anything else. */
+let refusedLoad = 0;
+
+function say(text, load = 0) {
+  $("detail").textContent = text;
+  refusedLoad = load;
+}
+
 function renderStatus(state) {
   const status = $("status");
   status.dataset.state = state.status;
   status.textContent = state.status;
   $("counter").textContent = `${state.steps.toLocaleString()} steps`;
-  $("detail").textContent = state.detail || "";
   $("where").textContent =
     `${hex(state.registers.cs, 4)}:${hex(state.registers.ip, 4)}`;
 
@@ -187,6 +195,10 @@ function renderStatus(state) {
  * overwriting the board's panes on every 20,000-step burst. The sample Load
  * button stays enabled either way, because loading a sample is how the 8086
  * takes the panes back.
+ *
+ * A board that takes the panes empties the detail line of what the 8086 or the
+ * page left there, except the refusal of an 8086 Load pressed after the last Load
+ * or Build that has loaded (OH-661).
  */
 function showMachine(name) {
   panes = name;
@@ -195,6 +207,7 @@ function showMachine(name) {
   // The run loop checks this flag every burst; `refresh` also refuses below,
   // so a burst already in flight lands nowhere instead of on the board.
   if (board) running = false;
+  if (board && refusedLoad <= lastLoaded) say("");
   for (const id of ["step", "run", "stop", "reset", "at"]) {
     $(id).disabled = board;
   }
@@ -249,14 +262,13 @@ async function refresh(rememberPrevious = true) {
   if (question < drawn) return state;
   drawn = question;
   latest = state;
-  const said = $("detail").textContent;
   renderRegisters(state.registers);
   renderFlags(state.flags);
   renderListing(state.disassembly);
   renderMemory(state.memory);
   renderStatus(state);
   // A newer question's refusal still says why its state is not the one shown.
-  if (question < refused) $("detail").textContent = said;
+  if (question >= refused) say(state.detail || "");
   if (rememberPrevious) previous = state.registers;
   return state;
 }
@@ -273,7 +285,7 @@ let pressed8086 = Promise.resolve();
  *  0 for the other buttons and the first load. */
 function press8086(work, load = 0) {
   const done = work.catch((error) => {
-    if (panes === "i8086" || load >= lastLoaded) report(error);
+    if (panes === "i8086" || load >= lastLoaded) report(error, load);
   });
   const before = pressed8086;
   pressed8086 = done.then(() => before);
@@ -1607,8 +1619,8 @@ function wire() {
   });
 }
 
-function report(error) {
-  $("detail").textContent = String(error.message || error);
+function report(error, load = 0) {
+  say(String(error.message || error), load);
 }
 
 applyTheme(startingTheme());
```

**Note 2026-12-26:** The fix is written, tested and reviewed, and waits for OH-536, which claims webui/static/emulator.js (lent by OH-161), and for OH-653, on which it sits. It is commit fcafdf47 on the local branch `oh-661-owner`, over OH-653's e792e799; files webui/static/emulator.js and tests/webui/test_refused_state_load.py. The patch and the way to land it are above. Do not hand this out until OH-536 is done and OH-653 is on master.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-653 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-653 to be done, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
