---
id: OH-596
title: An 8086 Load pressed while a board Load is out loses the panes to the board
status: open
priority: P2
owner: worker/oh-596
created: '2026-12-25'
---

Found by OH-557's reviewer and seen again by its worker, in a probe that runs the page's own webui/static/emulator.js against a fake server. Press Load for a board, and before the server answers press the 8086's Load. The panes show the 8086 program, and then the board's answer arrives and draws the board over it, so the machine shown is not the one asked for last. It is the same before and after OH-557, which only made the 8086's Load wait for a Step or a tick that is out. loadSelected does not go through whileReplacing, so nothing makes it wait for a board Load.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-557. The probe in tests/webui/test_refused_state_load.py, in those patches, already holds a load back and answers the 8086's.

Done when a test presses each board Load and Build with the answer held back, then the 8086's Load, lets the answer go, and the panes are the 8086's.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch worker/batch-oh-596, no code changed. The fix needs webui/static/emulator.js, which OH-536 (in progress) claims, read with tickets owner today, and it also says to go in after OH-557, which is still blocked.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-595's local branch oh-595-owner (788dcc16), which waits for the same file.

## Milestones

- [x] 1. A test presses each board Load and Build with the answer held back, then the 8086's Load, lets the answer go, and finds the 8086's name, registers and count in the panes. It fails without the fix.
- [x] 2. The same holds when the 8086's Load is pressed while the new board's state is on its way back, by a test that fails if the choice is made before the state arrives.
- [x] 3. The board is loaded all the same: its report names it, its buttons are on, and its next Step draws it. A board Load pressed after the 8086's, and one pressed when the 8086's Load is refused, still draws the board.
- [x] 4. The whole of tests/webui passes over OH-595's branch, or fails only where that branch fails without this change.
- [x] 5. An opus reviewer who did not write it approves the change.

## The fix

A board Load or Build draws the board when its answer arrives, and nothing told it that the 8086's Load had been pressed and had loaded in the meantime. The load under way is now an object, and the 8086's Load marks the one that was out when it was pressed as overtaken once it has loaded itself. An overtaken load does everything else as before: its report names the board, its buttons come on and the bench is told. It leaves the panes, the count and the toolbar to the 8086, and the board's next Run or Step draws it. The watched words and what the bench's parts report are in no pane, so they are still read for the new board. The page's own first load of the 8086, which nobody pressed, overtakes nothing.

### What was checked

- Three tests in tests/webui/test_refused_state_load.py, on a page for each of the two Loads and Build. They press the 8086's Load with the board's answer held back, with its state held back, and with its state held back after a refused one; press the two the other way round, with the 8086's refused and at the page's start; and watch a word over an overtaken load. With the emulator.js of OH-595's branch, the test that the 8086 keeps the panes fails.
- Eight single changes to the fix, each caught by at least one of the tests: choosing before the state arrives, always drawing after a refused state, marking whatever load is out when the 8086 answers, marking at the press, letting the start-up load overtake, leaving out the watched words, leaving out the panel's read, and leaving the Build button's old test of the flag.
- The whole of tests/webui in the copy: 1132 passed, 353 skipped, none failed. The skips want PICSimLab, a RISC-V compiler or fetched models and board files. check_deltas, check_banned_symbols, check_licenses and check_board_claims pass; the three that read PICSimLab's source said SKIPPED.
- An opus reviewer who did not write it approved the first version with two small faults, the start-up load and the watched words, both taken, and approved the amended commit.
- OH-455's two commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch each go on over it without conflict. OH-593's patch does not, and does not go on over OH-595 either.

It was not tried in a real browser by itself. OH-455's Chromium tests ran over the first version of it: three of them fail there and over OH-595 alike, because OH-590 has since folded `#board-base` into a closed `details`, and pass on both once the test opens it.

### What it does not cover

- A board Load pressed after the 8086's can still lose the panes when the 8086's answer or state arrives last. It did before this change too, and is OH-624.
- After an overtaken load, a Step with the watch box naming an address the server refuses still draws nothing and says why, as any such Step does.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557 and OH-595, in that order; this patch sits on top of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-596 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-596-owner`, or take the patch out of this file and `git apply --3way` it. That branch holds the seven earlier patches too, on master at 358ebc85.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index 9b0ea8d2..b34a1d82 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -4,6 +4,7 @@
 # A press with nothing picked is still explained once a running board ticks (OH-549),
 # and a Step still out when a button is pressed lands before it (OH-557). Stop
 # pressed once a Step or the 8086's Load has stopped the clock is Stop (OH-595).
+# The 8086's Load pressed while a board's is out keeps the panes (OH-596).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -79,6 +80,12 @@ GIVES_WAY = [["board-step"], ["board-go", "board-step"],
 #:
 #: And with a run's tick held, press each of `GIVES_WAY`, then the Run button,
 #: and let the tick go. `held` is then what that button said when pressed.
+#:
+#: And with the load, its state, or its state after a refused one held, press the
+#: 8086's Load, let the board's answer go, and press Step; and press the two Loads
+#: the other way round, with the 8086's refused, and with it answered last. Then
+#: do it with a word watched, counting what the bench panel asks for. Last, let
+#: the page's own first load of the 8086 go while the server has the button's.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -126,10 +133,15 @@ const gate = () => {
   return { shut, open };
 };
 const boardsListed = gate();
+const samplesListed = gate();
+/** How often the state was asked for with no watch, as the bench panel does. */
+let unwatched = 0;
 let loadHeld = null;
 let tickHeld = null;
 let refuseStep = false;
-/** What holds the next Step: its `run` or its `state`. */
+let sampleHeld = null;
+let refuseSample = false;
+/** What holds the next Step, its `run` or its `state`, or a load's `state`. */
 const stepHeld = {};
 const through = async (half) => {
   const held = stepHeld[half];
@@ -186,12 +198,29 @@ globalThis.fetch = async (url, options = {}) => {
     if (loseAnswer) throw new TypeError("answer lost");
     return says200(url.endsWith("compile") ? { ok: true, bytes: 4 * session, board: image() } : image());
   }
+  if (url === "/api/samples") {
+    await samplesListed.shut;
+    return says200({ samples: [{ name: "first", hex: "", watch: 0, listing: [] }] });
+  }
   if (url === "/api/board/state") {
+    unwatched += 1;
     const answer = says200(state());
     await through("state");
     return answer;
   }
-  if (url === "/api/load") return says200({});
+  if (url === "/api/load") {
+    const refused = refuseSample;
+    await sampleHeld?.shut;
+    return refused ? says400("sample refused") : says200({});
+  }
+  if (url.startsWith("/api/state?")) {
+    return says200({ registers: Object.fromEntries(
+      vm.runInContext("REGISTER_ORDER", page).map((name) => [name, 0x86])), flags: {},
+      disassembly: [], memory: { address: 0, bytes: [] }, status: "running", steps: 86 });
+  }
+  if (url === "/api/board/state?words=0x2") {
+    return says200({ ...state(), words: [{ address: 2, value: session }] });
+  }
   if (url.startsWith("/api/board/state?words=")) return says400("words refused");
   if (url.startsWith("/api/board/pins?")) return says200(pins);
   return says400("unrouted " + url);
@@ -311,6 +340,7 @@ const landed = async (name, pressed, held = {}) => {
   after[name] = { session, ran: ran.slice(before), report: $("board-report").textContent,
                   error: $("board-error").textContent,
                   machine: vm.runInContext("panes", page),
+                  registers: text($("registers")), count: $("counter").textContent,
                   go: $("board-go").textContent, disabled: disabled(), held };
   over = true;          // ends a clock left going, so a miss is red and not a hang
   await quiet();
@@ -390,7 +420,7 @@ if (unpicked.length) {
   await ended("stopped again");
 }
 
-vm.runInContext('SAMPLES = [{ hex: "", watch: 0 }]; refresh = async () => {};', page);
+vm.runInContext('SAMPLES = [{ hex: "", watch: 0 }];', page);
 $("sample").value = "0";
 const behindAStep = async (name, half, ...buttons) => {
   const held = stepHeld[half] = gate();
@@ -447,6 +477,69 @@ for (const buttons of givesWay) {
   held.open();
   await landed(`Stop after ${buttons}`, null, label);
 }
+/** Press the button and wait until the server has its load, or its state. */
+const pressHeld = async (half) => {
+  const held = gate();
+  during = null;
+  if (half === "load") loadHeld = held;
+  else stepHeld.state = held;
+  tap(button);
+  await until(() => half === "load" ? during !== null : !("state" in stepHeld));
+  loadHeld = null;
+  return held;
+};
+for (const [name, half, watch] of [["load", "load", ""], ["state", "state", ""],
+                                   ["state after a refused one", "state", "0x1"]]) {
+  await press("again");
+  $("board-watch").value = watch;
+  const held = await pressHeld(half);
+  tap("load");
+  await quiet();
+  held.open();
+  await landed(`8086 over a ${name}`, null);
+  $("board-watch").value = "";
+  await press(`stepped, 8086 over a ${name}`, "board-step");
+}
+await press("again");
+let sample = sampleHeld = gate();
+tap("load");
+let answer = await pressHeld("load");
+sample.open();
+await quiet();
+answer.open();
+await landed("the board's after the 8086's", null);
+sampleHeld = null;
+answer = await pressHeld("load");
+refuseSample = true;
+tap("load");
+await quiet();
+refuseSample = false;
+answer.open();
+await landed("8086 refused", null);
+sample = sampleHeld = gate();
+answer = await pressHeld("load");
+tap("load");
+answer.open();
+await quiet();
+sample.open();
+await landed("8086 answered last", null);
+sampleHeld = null;
+$("board-watch").value = "0x2";
+await press("again");
+answer = await pressHeld("load");
+tap("load");
+await quiet();
+unwatched = 0;
+answer.open();
+await landed("8086, with a word watched", null);
+Object.assign(after["8086, with a word watched"],
+              { watched: $("board-watch-note").textContent, unwatched });
+$("board-watch").value = "";
+answer = await pressHeld("load");
+samplesListed.open();
+await quiet();
+answer.open();
+await landed("the page's own 8086", null);
 console.log(JSON.stringify(after));
 """
 
@@ -668,3 +761,44 @@ def test_stop_pressed_after_the_clock_was_told_to_give_way_is_not_run(seen):
             # Nothing but the step itself, where there was one.
             steps = buttons.count("board-step")
             assert told["ran"] == [told["session"]] * steps, (button, buttons, told)
+
+
+def test_the_8086_load_pressed_over_a_board_load_keeps_the_panes(seen):
+    """Before OH-596 the board's answer drew the board over the program asked
+    for after it. The board is loaded all the same."""
+    for button, *_ in LOADS:
+        for name in ("load", "state", "state after a refused one"):
+            told = seen[button][f"8086 over a {name}"]
+            assert told["machine"] == "i8086", (button, name, told)
+            assert told["registers"].startswith("ax0086"), (button, name, told)
+            assert told["count"] == "86 steps", (button, name, told)
+            loaded = f"{4 * told['session']} bytes of bin on {BOARD}"
+            assert loaded in told["report"], (button, name, told)
+            assert told["disabled"] == [False] * 5, (button, name, told)
+            stepped = seen[button][f"stepped, 8086 over a {name}"]
+            assert stepped["panes"][0] == f"pc{told['session']:08X}", (button, name, stepped)
+
+        # The board was drawn first, before OH-596 too, and then the 8086.
+        told = seen[button]["8086 answered last"]
+        assert told["registers"].startswith("ax0086"), (button, told)
+
+
+def test_an_overtaken_board_still_has_its_watched_words_and_its_parts_read(seen):
+    """Neither is in a pane the 8086 has, and both would be the last board's."""
+    for button, *_ in LOADS:
+        told = seen[button]["8086, with a word watched"]
+        assert told["machine"] == "i8086", (button, told)
+        assert told["watched"] == f"0x2 = 0x{told['session']:08x}", (button, told)
+        assert told["unwatched"] == 1, (button, told)
+
+
+def test_a_board_load_not_overtaken_draws_its_board(seen):
+    """The 8086's Load pressed first, or refused, leaves the panes to the board,
+    and so does the first one, which is the page's and nobody's press."""
+    for button, *_ in LOADS:
+        for press in ("the board's after the 8086's", "8086 refused",
+                      "the page's own 8086"):
+            told = seen[button][press]
+            assert told["machine"] == BOARD, (button, press, told)
+            assert told["registers"] == f"pc{told['session']:08X}", (button, press, told)
+            assert told["count"] == "0 steps", (button, press, told)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 0ec12776..cd59ce90 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -423,7 +423,7 @@ const BUILDABLE = new Map();
 function reflectBuildability() {
   const picked = $("board-pick").value;
   const can = BUILDABLE.get(picked) ?? false;
-  $("sketch-build").disabled = !can || replacing;
+  $("sketch-build").disabled = !can || replacing !== null;
   $("sketch-build").title = can
     ? ""
     : `no compile recipe for ${picked || "this board"}'s chip -- the Build ` +
@@ -522,8 +522,9 @@ function boardStatus(board) {
 /** The last successful load, or null. Enables Run and names what is on. */
 let boardImage = null;
 
-/** Whether a Load or a sketch build is under way; see `whileReplacing`. */
-let replacing = false;
+/** The Load or sketch build under way, or null; see `whileReplacing`. It is
+ *  `overtaken` once the 8086's Load, pressed after it, has loaded (OH-596). */
+let replacing = null;
 
 /** Why the last press of a Load failed, until a run starts or is stopped. With
  *  nothing picked a running board runs on, and each tick writes the error line
@@ -580,7 +581,7 @@ async function replaceBoard(route, request) {
  *  until it is done: a Run would go on into the board that replaces this one,
  *  and a second replacement would race the first (OH-528, OH-547). */
 async function whileReplacing(replace) {
-  replacing = true;
+  replacing = { overtaken: false };
   for (const id of ["board-load", "artefact-load", "board-go", "board-step"]) {
     $(id).disabled = true;
   }
@@ -588,7 +589,7 @@ async function whileReplacing(replace) {
   try {
     await replace();
   } finally {
-    replacing = false;
+    replacing = null;
     $("board-load").disabled = $("artefact-load").disabled = false;
     $("board-go").disabled = $("board-step").disabled = !boardImage;
     reflectBuildability();
@@ -647,19 +648,32 @@ async function loadBoardImage() {
  *  The watch box can name an address the server refuses, and the load stands
  *  all the same. So the board is then drawn without the watch, and the refusal
  *  still thrown for the button to show (OH-511). `reload()` runs either way:
- *  it is what tells the new session what the bench drives (OH-503). */
+ *  it is what tells the new session what the bench drives (OH-503).
+ *
+ *  The panes are left to the 8086 where its Load was pressed after this one and
+ *  has loaded. The board is loaded all the same, and its next Run or Step draws
+ *  it. */
 async function drawLoadedBoard() {
   previousBoard = null;
   try {
-    renderBoardState(await api(boardStateUrl()));
+    drawUnlessOvertaken(await api(boardStateUrl()));
   } catch (error) {
-    renderBoardState(await api("/api/board/state"));
+    drawUnlessOvertaken(await api("/api/board/state"));
     throw error;
   } finally {
     window.boardPins?.reload();
   }
 }
 
+/** Asked once the state is here, since the 8086's Load can be pressed while it
+ *  is on its way (OH-596). The watched words and the bench's parts are in no
+ *  pane, so they are the new board's either way. */
+function drawUnlessOvertaken(state) {
+  if (!replacing.overtaken) return renderBoardState(state);
+  renderWatchedWords(state.words);
+  window.boardPins?.levels();
+}
+
 /** Builds this server was told it may look for, keyed by their path. */
 let artefacts = new Map();
 
@@ -1283,14 +1297,7 @@ function renderBoardState(state) {
   // from the same entry so an AVR's word-counting PC prints as four digits.
   const pc = state.registers.find((register) => register.name === "pc");
   $("where").textContent = hex(pc.value, pc.width / 4);
-  // The watched words, beside the box that asked for them (OH-140).
-  $("board-watch-note").textContent = (state.words ?? [])
-    .map((word) => (word.value == null
-      // `why` is the core's sentence and already names the address.
-      ? (word.why ?? `0x${word.address.toString(16)} has no value`)
-      : `0x${word.address.toString(16)} = 0x${word.value
-        .toString(16).padStart(8, "0")}`))
-    .join("  ");
+  renderWatchedWords(state.words);
   // Optional by design. `board3d-panel.js` is a module loaded separately, so a
   // page where it failed -- no WebGL, a vendored three.js that would not parse
   // -- behaves exactly as this file did before the pin view existed.
@@ -1312,6 +1319,17 @@ function renderBoardState(state) {
   showBoardSteps(state.retired);
 }
 
+/** The watched words, beside the box that asked for them (OH-140). */
+function renderWatchedWords(words) {
+  $("board-watch-note").textContent = (words ?? [])
+    .map((word) => (word.value == null
+      // `why` is the core's sentence and already names the address.
+      ? (word.why ?? `0x${word.address.toString(16)} has no value`)
+      : `0x${word.address.toString(16)} = 0x${word.value
+        .toString(16).padStart(8, "0")}`))
+    .join("  ");
+}
+
 /** What the board printed, or why there is nothing to print.
  *
  *  **An empty console is not the same as a board that cannot print**, and this
@@ -1369,12 +1387,16 @@ async function fillSamples() {
   }));
 }
 
-async function loadSelected() {
+/** Load the picked sample, over `board`: the board's load that was under way
+ *  when this one was pressed. One pressed later is not overtaken, and the page's
+ *  own first load, which nobody pressed, overtakes none (OH-596). */
+async function loadSelected(board = null) {
   const sample = SAMPLES[Number($("sample").value)];
   // No origin: the server decides, and it puts programs clear of the
   // interrupt vector table. Naming one here overrode that -- and did it
   // with the very address the server had just been corrected away from.
   await api("/api/load", { hex: sample.hex });
+  if (board) board.overtaken = true;
   watching = sample.watch;
   $("at").value = hex(watching, 4);
   previous = null;
@@ -1431,7 +1453,7 @@ function wire() {
     previous = null;
     await refresh();
   });
-  $("load").addEventListener("click", () => loadSelected().catch(report));
+  $("load").addEventListener("click", () => loadSelected(replacing).catch(report));
   // These report into their own panel, not through `report`, which writes to
   // the disassembly panel's detail line -- invisible from the view this
   // control lives in.
@@ -1521,4 +1543,4 @@ wire();
 // them would leave the selector empty whenever a sample failed.
 fillTargets().catch(report);
 fillBoards().catch(report);
-fillSamples().then(loadSelected).catch(report);
+fillSamples().then(() => loadSelected()).catch(report);
```

**Note 2026-12-25:** Landing came back at claim check: the filing of OH-624 was checked as OH-596, and a filed ticket lands in its own push under its own id. Nothing was pushed; the filing was put first in the branch and the two landed one after the other.

**Note 2026-12-25:** Blocked: waits for webui/static/emulator.js, which OH-536 (in progress, lent by OH-161) claims, and for OH-595 and the six before it, which wait for the same file. The patch above is written, tested and approved; it is the last commit (974934a3) of the local branch `oh-596-owner`. It changes webui/static/emulator.js and tests/webui/test_refused_state_load.py. The older races are filed as OH-624.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-595 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims webui/static/emulator.js.
