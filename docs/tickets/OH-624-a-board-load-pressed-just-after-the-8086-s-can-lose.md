---
id: OH-624
title: A board Load pressed just after the 8086's can lose the panes to it
status: blocked
priority: P2
owner: worker/oh-624
created: '2026-12-25'
---

Found by OH-596's reviewer, who ran both in the probe of tests/webui/test_refused_state_load.py, which runs the page's own webui/static/emulator.js against a fake server. Both are the same before and after OH-596, which settles only an 8086 Load pressed after a board's.

First: press the 8086's Load, then a board Load while the 8086's answer is out. The board is drawn, and then the 8086's answer arrives and draws the 8086 over it, so the machine shown is not the one asked for last.

Second: press the 8086's Load, and once /api/load has answered but /api/state has not, press a board Load. The board is drawn, and then the state arrives: the 8086's registers and count are written into panes that are the board's, and the 8086's Step is on. refresh in emulator.js checks who has the panes only before it asks; asking again once the answer is here fixed it when the reviewer tried it.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-596, whose patch changes loadSelected.

Done when a test presses the 8086's Load with its answer held back, and again with its state held back, then each board Load and Build, lets the answer go, and the panes, the count and the buttons are the board's.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-596's local branch oh-596-owner (974934a3), which waits for the same file.

## Milestones

- [x] 1. A test presses the 8086's Load with its answer held back, then each board Load and Build, lets the answer go, and finds the board's registers, count and buttons. It fails without the fix.
- [x] 2. The same holds with the 8086's state held back, by a test that fails if who has the panes is asked only before the state is asked for.
- [x] 3. The other order still holds: every test OH-596 added passes, and an 8086 Load whose board Load after it was refused still draws the 8086.
- [x] 4. The whole of tests/webui passes over OH-596's branch, or fails only where that branch fails without this change.
- [x] 5. An opus reviewer who did not write it approves the change.

## The fix

Every press of a Load or Build, the 8086's too, now gets the next number, and the page remembers the highest-numbered press that has loaded. When the 8086's program has loaded and a board pressed after it has already loaded, the 8086 leaves the panes, the buttons and that board's clock alone. The same number replaces OH-596's `overtaken` mark, so one rule settles both orders. It is a load that counts, not a press: a board Load that was refused leaves the panes to the 8086. The page's own first load of the 8086 has number 0, before every press.

For the second race, `refresh` asks who has the panes a second time, once the 8086's state is in.

### What was checked

- Two tests in tests/webui/test_refused_state_load.py, on a page for each of the two Loads and Build. They hold the 8086's answer, its state and the page's own first load, load the board, let the 8086's go, and read the machine, the registers, the count, the board's buttons and the 8086's toolbar. They also press Run on the board before the 8086's answer, which must not stop it, and refuse the board's load. With OH-596's emulator.js the first of the two fails. The refused one passes there too, and guards what already worked.
- Ten single changes to the fix. Nine are each caught by at least one test, among them leaving out the second question in `refresh`, always giving the 8086 the panes, stopping the clock regardless, and counting the press and not the load. The tenth, `>` for `>=` in `loadSelected`, changes only the page's own first load with nothing else loaded, where the panes are the 8086's already.
- The whole of tests/webui in the copy: 1104 passed, 383 skipped, none failed. OH-596's branch gives 1102 and none failed, two fewer for the two new tests. check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass; the three that read PICSimLab's source said SKIPPED.
- An opus reviewer who did not write it approved it. They let held answers go in random order on the same fake server: 1200 runs of Loads, with refusals and a board Step or Run already out, left the panes to the right machine every time, where OH-596's emulator.js got 78 of 1200 wrong.
- OH-455's two commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch each go on over it without conflict, and test_board_reset.py passes with OH-455 on, less what it skips. OH-593's patch does not go on, as it does not over OH-596.

It was not tried in a real browser.

### What it does not cover

- When a board loads and then both of its state requests are lost, an 8086 Load pressed before it no longer takes the panes, as it did. The older board stays drawn, and the error line says what was lost.
- Two of the 8086's own states answered out of order still leave the older one drawn. It was so before, and is OH-626.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595 and OH-596, in that order; this patch sits on top of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-624 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-624-owner`, 2ef4fcbb, or take the patch out of this file and `git apply --3way` it. That branch holds the eight earlier patches too, on master at 358ebc85.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index b34a1d82..299d26d2 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -4,7 +4,8 @@
 # A press with nothing picked is still explained once a running board ticks (OH-549),
 # and a Step still out when a button is pressed lands before it (OH-557). Stop
 # pressed once a Step or the 8086's Load has stopped the clock is Stop (OH-595).
-# The 8086's Load pressed while a board's is out keeps the panes (OH-596).
+# The 8086's Load pressed while a board's is out keeps the panes (OH-596), and
+# a board's pressed while the 8086's is out keeps them too (OH-624).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -86,6 +87,10 @@ GIVES_WAY = [["board-step"], ["board-go", "board-step"],
 #: the other way round, with the 8086's refused, and with it answered last. Then
 #: do it with a word watched, counting what the bench panel asks for. Last, let
 #: the page's own first load of the 8086 go while the server has the button's.
+#:
+#: And with the 8086's Load held, or its state, press the button, let it finish,
+#: and let the 8086's go; and with that Load held, press Run on the new board
+#: first, have the button's load refused, and hold the page's own load instead.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -140,6 +145,7 @@ let loadHeld = null;
 let tickHeld = null;
 let refuseStep = false;
 let sampleHeld = null;
+let sampleStateHeld = null;
 let refuseSample = false;
 /** What holds the next Step, its `run` or its `state`, or a load's `state`. */
 const stepHeld = {};
@@ -214,6 +220,7 @@ globalThis.fetch = async (url, options = {}) => {
     return refused ? says400("sample refused") : says200({});
   }
   if (url.startsWith("/api/state?")) {
+    await sampleStateHeld?.shut;
     return says200({ registers: Object.fromEntries(
       vm.runInContext("REGISTER_ORDER", page).map((name) => [name, 0x86])), flags: {},
       disassembly: [], memory: { address: 0, bytes: [] }, status: "running", steps: 86 });
@@ -341,6 +348,7 @@ const landed = async (name, pressed, held = {}) => {
                   error: $("board-error").textContent,
                   machine: vm.runInContext("panes", page),
                   registers: text($("registers")), count: $("counter").textContent,
+                  toolbar: ["step", "run", "stop", "reset", "at"].map((id) => $(id).disabled),
                   go: $("board-go").textContent, disabled: disabled(), held };
   over = true;          // ends a clock left going, so a miss is red and not a hang
   await quiet();
@@ -540,6 +548,39 @@ samplesListed.open();
 await quiet();
 answer.open();
 await landed("the page's own 8086", null);
+for (const name of ["load", "state"]) {
+  // Over the 8086, so its panes are there to be written.
+  await tap("load");
+  const held = gate();
+  if (name === "load") sampleHeld = held;
+  else sampleStateHeld = held;
+  tap("load");
+  await quiet();
+  await press("again");
+  held.open();
+  sampleHeld = sampleStateHeld = null;
+  await landed(`board over the 8086's ${name}`, null);
+}
+sample = sampleHeld = gate();
+tap("load");
+await press("again");
+tap("board-go");
+await quiet();
+sample.open();
+await landed("board running over the 8086's load", null);
+await until(() => $("board-go").textContent === "Run");
+sample = sampleHeld = gate();
+tap("load");
+refuseLoad = true;
+await press("again");
+refuseLoad = false;
+sample.open();
+await landed("board refused over the 8086's load", null);
+sample = sampleHeld = gate();
+vm.runInContext("loadSelected()", page);
+await press("again");
+sample.open();
+await landed("board over the page's own 8086", null);
 console.log(JSON.stringify(after));
 """
 
@@ -802,3 +843,29 @@ def test_a_board_load_not_overtaken_draws_its_board(seen):
             assert told["machine"] == BOARD, (button, press, told)
             assert told["registers"] == f"pc{told['session']:08X}", (button, press, told)
             assert told["count"] == "0 steps", (button, press, told)
+
+
+def test_a_board_load_pressed_over_the_8086_load_keeps_the_panes(seen):
+    """Before OH-624 the 8086's answer, or its state, was drawn over the board
+    asked for after it."""
+    for button, *_ in LOADS:
+        for name in ("board over the 8086's load", "board over the 8086's state",
+                     "board over the page's own 8086"):
+            told = seen[button][name]
+            assert told["machine"] == BOARD, (button, name, told)
+            assert told["registers"] == f"pc{told['session']:08X}", (button, name, told)
+            assert told["count"] == "0 steps", (button, name, told)
+            assert told["toolbar"] == [True] * 5, (button, name, told)
+            assert told["disabled"] == [False] * 5, (button, name, told)
+
+        # Nor is a board that was set running since stopped by it.
+        told = seen[button]["board running over the 8086's load"]
+        assert (told["machine"], told["go"]) == (BOARD, "Stop"), (button, told)
+
+
+def test_a_refused_board_load_leaves_the_panes_to_the_8086_load_before_it(seen):
+    for button, *_ in LOADS:
+        told = seen[button]["board refused over the 8086's load"]
+        assert told["machine"] == "i8086", (button, told)
+        assert told["registers"].startswith("ax0086"), (button, told)
+        assert told["count"] == "86 steps", (button, told)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index cd59ce90..5df6859e 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -221,6 +221,8 @@ async function refresh(rememberPrevious = true) {
   // loop, so `runContinuously` never dereferences the null this returns.
   if (panes !== "i8086") return null;
   const state = await api(`/api/state?at=${watching}&len=256`);
+  // And a board can have been drawn while the answer was on its way (OH-624).
+  if (panes !== "i8086") return null;
   renderRegisters(state.registers);
   renderFlags(state.flags);
   renderListing(state.disassembly);
@@ -522,8 +524,14 @@ function boardStatus(board) {
 /** The last successful load, or null. Enables Run and names what is on. */
 let boardImage = null;
 
-/** The Load or sketch build under way, or null; see `whileReplacing`. It is
- *  `overtaken` once the 8086's Load, pressed after it, has loaded (OH-596). */
+/** Every press of a Load or Build, the 8086's too, is numbered in turn, and
+ *  `lastLoaded` is the last pressed of those that have loaded. A load that finds a
+ *  later one there leaves the panes to it (OH-596, OH-624). */
+let presses = 0;
+let lastLoaded = 0;
+
+/** The number of the Load or sketch build under way, or null; see
+ *  `whileReplacing`. */
 let replacing = null;
 
 /** Why the last press of a Load failed, until a run starts or is stopped. With
@@ -581,7 +589,7 @@ async function replaceBoard(route, request) {
  *  until it is done: a Run would go on into the board that replaces this one,
  *  and a second replacement would race the first (OH-528, OH-547). */
 async function whileReplacing(replace) {
-  replacing = { overtaken: false };
+  replacing = ++presses;
   for (const id of ["board-load", "artefact-load", "board-go", "board-step"]) {
     $(id).disabled = true;
   }
@@ -655,6 +663,7 @@ async function loadBoardImage() {
  *  it. */
 async function drawLoadedBoard() {
   previousBoard = null;
+  lastLoaded = Math.max(lastLoaded, replacing);
   try {
     drawUnlessOvertaken(await api(boardStateUrl()));
   } catch (error) {
@@ -669,7 +678,7 @@ async function drawLoadedBoard() {
  *  is on its way (OH-596). The watched words and the bench's parts are in no
  *  pane, so they are the new board's either way. */
 function drawUnlessOvertaken(state) {
-  if (!replacing.overtaken) return renderBoardState(state);
+  if (replacing === lastLoaded) return renderBoardState(state);
   renderWatchedWords(state.words);
   window.boardPins?.levels();
 }
@@ -1387,23 +1396,25 @@ async function fillSamples() {
   }));
 }
 
-/** Load the picked sample, over `board`: the board's load that was under way
- *  when this one was pressed. One pressed later is not overtaken, and the page's
- *  own first load, which nobody pressed, overtakes none (OH-596). */
-async function loadSelected(board = null) {
+/** Load the picked sample. The panes stay a board's where its Load or Build was
+ *  pressed after this one and has loaded (OH-624). The page's own first load,
+ *  which nobody pressed, is before them all. */
+async function loadSelected(press = 0) {
   const sample = SAMPLES[Number($("sample").value)];
   // No origin: the server decides, and it puts programs clear of the
   // interrupt vector table. Naming one here overrode that -- and did it
   // with the very address the server had just been corrected away from.
   await api("/api/load", { hex: sample.hex });
-  if (board) board.overtaken = true;
   watching = sample.watch;
   $("at").value = hex(watching, 4);
   previous = null;
-  // A board clock left going would redraw the board over these panes on its
-  // next tick, and write its count over the 8086's (OH-232).
-  await stopBoardClock();
-  showMachine("i8086");
+  if (press >= lastLoaded) {
+    lastLoaded = press;
+    // A board clock left going would redraw the board over these panes on its
+    // next tick, and write its count over the 8086's (OH-232).
+    await stopBoardClock();
+    showMachine("i8086");
+  }
   await refresh();
 }
 
@@ -1453,7 +1464,7 @@ function wire() {
     previous = null;
     await refresh();
   });
-  $("load").addEventListener("click", () => loadSelected(replacing).catch(report));
+  $("load").addEventListener("click", () => loadSelected(++presses).catch(report));
   // These report into their own panel, not through `report`, which writes to
   // the disassembly panel's detail line -- invisible from the view this
   // control lives in.
```

**Note 2026-12-25:** Blocked on OH-536, which holds webui/static/emulator.js, and on the eight patches before this one, OH-503 to OH-596. The fix is written, tested and approved: local branch `oh-624-owner`, commit 2ef4fcbb, files webui/static/emulator.js and tests/webui/test_refused_state_load.py. The patch is above.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-596 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
