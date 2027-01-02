---
id: OH-547
title: Run pressed during a sketch build keeps running into the newly built board
status: blocked
priority: P2
owner: worker/oh-547
created: '2026-12-25'
---

Found in OH-528, by its worker and its reviewer, and seen in Chromium. `buildSketch` in `webui/static/emulator.js` stops the clock and then waits for `/api/board/compile` with Run, Step and both Loads enabled, so three things go wrong around the answer:

- **Run pressed during the build runs on into the new board.** Load an image on a Feather ESP32-C6, press Build for an Arduino Uno and press Run while the button says "Building...": when the build lands the report reads "Arduino Uno: 3,600,000 instructions" beside 1,400,000 steps, because it counts the old board's too, and "Built from the sketch: ..." is gone at the next tick.
- **A build whose answer is lost keeps naming the old board**, though the server may hold the new one. The reviewer saw Step report the old board as stepped while the server held the other.
- **A build that lands while a Load is in flight switches Run and Step on under it.** Read in the code, not run.

OH-528's patch has the two pieces for this: `pressLoad` switches the four buttons off from the press until the load is done and gives Run and Step back when a board is loaded, and `replaceBoard` tells a refusal from no answer. A build that fails must also give the buttons back. One line of `buildSketch` is indented wrongly.

The fix needs `webui/static/emulator.js`, which OH-161 claims, and goes in after OH-503, OH-511 and OH-528, whose patches change the same lines.

Done when a test presses Run during a build and the new board is not running afterwards, with the report saying what was built; when a build whose answer is lost says "Nothing loaded yet."; and when a build the server refuses keeps the loaded board with Run and Step enabled.

**Note 2026-12-25:** OH-528's reviewer found one more way in, with the real emulator.js against a fake server. Press Stop, then Run, then Load, all while one tick is still out: the clock is then running on the new board. The queued Run, waiting for that tick in `runLoadedBoard`, wakes first and starts a new clock, and the load replaces the board under it. `pressLoad` cannot stop it, because Run was pressed before Load. It is so with and without OH-528. Test this order too.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is now claimed by OH-536, to which OH-161 lent it, so nothing is claimed here. The fix is built and tested in a copy outside the repository, over OH-503's, OH-511's and OH-528's changes, which wait for the same file.

## The fix

- **`whileReplacing` handles both Loads and the sketch build** in webui/static/emulator.js. Run, Step, both Loads and Build are off from the press until the answer is drawn. `pressLoad`, from OH-528, is now built on it.
- **A Run that was already waiting gives up.** `runLoadedBoard` waits for the last tick of the clock before it; when it wakes and a Load or build has begun, it does nothing. That is the Stop, Run, Load order. The Run is dropped even if the server then refuses the Load: press it again.
- **A build asks through `replaceBoard`**, as the Loads do, so a build whose answer is lost says "Nothing loaded yet." and names no board, and one that is refused or does not compile keeps the board.
- **Picking another board, or the board list arriving, does not switch Build on** while something is being loaded.
- **Two tests changed with it.** test_editor.py had a test that read the source for `button.disabled = true`; a test that presses the button takes its place. test_board_session_fault.py copies `runLoadedBoard` out of the page and needed the new flag beside it.

### What was checked

- **In Chromium**, with a real server and avr-gcc on the Uno, before and after: before, only Build was off during the build, and after it the report read "Arduino Uno: 2,600,000 instructions" with the new board running. Now all five are off, and it ends at "Built from the sketch: 2402 bytes of bin on Arduino Uno", stopped. No page errors.
- **The tests fail** without the fix (5 of 7 in test_refused_state_load.py), and on each of 11 versions with one part of it taken out or altered. Three of those fail because the page never gets that far, not at an assertion.
- **tests/webui passes** on the final commit: 1103 passed, 351 skipped (no RISC-V compiler, no fetched board packages, no PICSimLab), 4 expected failures. tests/rules passed too.
- **An opus reviewer who did not write it approved it.** Their random-order test made about 6,200 presses with no run into a new board and no button in the wrong state; the code before failed it 392 times in 700 rounds. Their two remarks on the tests were taken after that.
- **OH-455 is resolved over it** on the local branch `oh-455-over-547`, and its tests pass there. OH-471's emulator.js patch applies over both.
- **Not checked here**: layering, board contract and part schemas, which need a PICSimLab source and were skipped; and the page in the static site, where compiling runs in the browser.

### What it does not cover

- A Step still out when Load or Build is pressed writes its report over the new board's: OH-557.
- If a Load or build is neither answered nor refused, the five buttons stay off until the page is reloaded. OH-528 has the same limit for its four.
- Two comments are now out of date: webui/static/inpage/compile.js near line 272 (OH-244's file) and tools/build_site.py near line 511 (OH-246's) say that emulator.js does not set the Build button when the board list first arrives. It does now. What the code there does is still right.

### To land it

1. Land OH-503, OH-511 and OH-528, in that order; this patch sits on top of them. OH-503's needs `git apply --3way` since OH-542.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-547 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py tests/webui/test_editor.py tests/webui/test_board_session_fault.py`.
3. Cherry-pick 348c6c71, the last commit of the local branch `oh-547-owner`, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.
5. When OH-455 lands after it, use `oh-455-over-547`. By hand: in `whileReplacing`, `if (panes !== "i8086") $("reset").disabled = true;` goes before the `try`, and `if (panes !== "i8086") $("reset").disabled = !boardImage?.reset_keeps;` ends the `finally`.

## Milestones

- [x] A test presses Run during a sketch build, over a running board and over a stopped one: the new board is not running afterwards, and the report says what was built.
- [x] A test loses the answer to a build: the report says "Nothing loaded yet.", with Run and Step off.
- [x] A test has the server refuse a build, and has one fail to compile: the loaded board keeps its report, with Run and Step on.
- [x] A test presses Stop, Run and then Load, and then Build, while one tick is out: the new board is not running afterwards.
- [x] A test holds a Load and a build in flight in turn: Run, Step, both Loads and Build are all off until it is done, and picking another board meanwhile does not switch Build on.
- [x] tests/webui passes with the change, and each new test fails without the part of the fix it holds.
- [x] The reviewed patch applies over OH-503, OH-511 and OH-528 on the current master, and this ticket says how to land it.

**Note 2026-12-25:** Written, tested and approved by an opus reviewer who did not write it. It waits for OH-536, which claims webui/static/emulator.js (lent by OH-161), then for OH-503, OH-511 and OH-528, which go in first. The commit is 348c6c71 on the local branch `oh-547-owner`: webui/static/emulator.js, tests/webui/test_refused_state_load.py, tests/webui/test_editor.py and tests/webui/test_board_session_fault.py. The same patch is below. Taken from the four ticket files, the patches apply in that order to master at f25e26dd with `git apply --3way`, and tests/webui passes there, 1104 tests. Without `--3way`, OH-503's no longer applies: OH-542 changed lines near its comment in webui/static/board3d-panel.js.

## The patch

To those four files, over OH-503's, OH-511's and OH-528's.

```diff
diff --git a/tests/webui/test_board_session_fault.py b/tests/webui/test_board_session_fault.py
index fd848de8..59d8a40e 100644
--- a/tests/webui/test_board_session_fault.py
+++ b/tests/webui/test_board_session_fault.py
@@ -653,6 +653,7 @@ const $ = (id) => (elements[id] ??= { textContent: "", value: "" });
 let boardImage = { board: "XIAO-RP2040-DIP" };
 let boardClock = null;
 let boardRunning = null;
+let replacing = false;
 let boardSteps = 0;
 let replies = [];
 let ticks = [];
diff --git a/tests/webui/test_editor.py b/tests/webui/test_editor.py
index 4f28e148..d5ce38a4 100644
--- a/tests/webui/test_editor.py
+++ b/tests/webui/test_editor.py
@@ -169,22 +169,6 @@ def test_the_script_parses():
     assert node.returncode == 0, node.stderr
 
 
-def test_the_build_button_is_disabled_for_the_whole_round_trip():
-    """Two compilers racing for one temporary directory is what a second press
-    would buy, and a build takes a second or two — long enough to press again.
-
-    Checked as source because Python cannot click it: the handler must disable
-    the button and re-enable it in a `finally`, so a thrown request does not
-    leave it dead for the rest of the session.
-    """
-    script = SCRIPT.read_text(encoding="utf-8")
-    handler = script[script.index("async function buildSketch"):]
-    handler = handler[:handler.index("\nasync function runLoadedBoard")]
-    assert "button.disabled = true" in handler
-    assert "finally" in handler
-    assert handler.index("finally") < handler.index("button.disabled = false")
-
-
 def test_a_build_stops_the_machine_before_it_replaces_the_image():
     """Stop, load, enter — and the order is the point. A free-running machine
     whose flash is replaced underneath it executes half of one program and
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index d88a0a66..e90ebf45 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -1,5 +1,6 @@
 # OpenHardware — a load whose state fetch is refused is still a load (OH-503, OH-511),
-# and one that never happened leaves the board there was (OH-528).
+# and one that never happened leaves the board there was (OH-528). A sketch build
+# is held to the same, and no Run outlives the board it was pressed for (OH-547).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -25,27 +26,38 @@ LOADS = [["board-load", "/api/board/load", "board-error", ""],
          ["sketch-build", "/api/board/compile", "sketch-report",
           f"4 bytes on {BOARD}, entered at 0x00000000. Press Run."]]
 
+#: Said of a press with no board picked. With none, there is nothing to build
+#: for either, so Build is off.
+NO_BOARD = "Pick a board first."
+
 #: What stops a button before it asks the server anything: the reason shown, and
 #: what an element holds then. `b.bin` is a build that needs a load address.
-UNPICKED = {"board-load": [["Pick a board first.", {"board-pick": ""}],
+UNPICKED = {"board-load": [[NO_BOARD, {"board-pick": ""}],
                            ["Choose a compiled image first.", {"board-file": ""}]],
-            "artefact-load": [["Pick a board first.", {"board-pick": ""}],
+            "artefact-load": [[NO_BOARD, {"board-pick": ""}],
                               [("b.bin is a raw .bin, which cannot say where it "
                                 "belongs. Give a load address above."),
                                {"artefact-pick": "build/b.bin"}]],
             "sketch-build": []}
 
 #: For each of `LOADS`, on a page of its own: press it with each of `UNPICKED`
-#: and with a load the server refuses, before anything is loaded; load the board
+#: before the boards are listed; list them; press it with a load the server
+#: refuses, before anything is loaded; load the board
 #: with a state the server answers, then again with one it refuses; have the
-#: load itself refused, press with each of `UNPICKED` again, press Step without
+#: load itself refused, or the sketch not compile, press with each of `UNPICKED`
+#: again, press Step without
 #: the watch, then load once more with the server's answer lost.
 #: Prints, after each, the drives posted so far as `[board, session]`, the text
 #: of the error element and of the report line, the three panes, the console,
-#: the top bar's count, and which of the two Loads, Run and Step are disabled,
-#: then, as soon as the button was pressed, and while the server had the load.
-#: The last answer is lost once more with the 8086 showing. Each session's image
-#: is four bytes longer than the last, and its panes name it.
+#: the top bar's count, and which of the two Loads, Run, Step and Build are
+#: disabled, then, as soon as the button was pressed, and while the server had
+#: the load. The last answer is lost once more with the 8086 showing. Each
+#: session's image is four bytes longer than the last, and its panes name it.
+#:
+#: Then, with the board stopped and with it running, press the button and, while
+#: the server has it, pick another board and press Run; and press Run, Stop, Run
+#: and the button behind one held tick. Prints, after each, the session loaded,
+#: the sessions run since the answer, the report line and Run's label.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -82,9 +94,21 @@ globalThis.window = { addEventListener() {}, matchMedia: () => ({ matches: false
 let session = 0;
 let refuseLoad = false;
 let loseAnswer = false;
+let failBuild = false;
 let during = null;
-const disabled = () => ["board-load", "artefact-load", "board-go", "board-step"].map(
-  (id) => $(id).disabled);
+let over = false;
+const ran = [];
+/** A promise and what settles it. */
+const gate = () => {
+  let open;
+  const shut = new Promise((resolve) => { open = resolve; });
+  return { shut, open };
+};
+const boardsListed = gate();
+let loadHeld = null;
+let tickHeld = null;
+const BUTTONS = ["board-load", "artefact-load", "board-go", "board-step", "sketch-build"];
+const disabled = () => BUTTONS.map((id) => $(id).disabled);
 const posted = [];
 const image = () => ({ board, chip: "c6", core: "rv32", format: "bin",
                        bytes: 4 * session, entry: 0, notes: [] });
@@ -98,10 +122,22 @@ const says400 = (error) => ({ ok: false, status: 400, json: async () => ({ error
 globalThis.fetch = async (url, options = {}) => {
   if (url === "/models/index.json") return says200({ boards: {} });
   if (url === "/api/board/drive") {
+    if (!session) return says400("nothing loaded");
     posted.push([JSON.parse(options.body).board, session]);
     return says200({});
   }
-  if (url === "/api/board/run") return says200({ steps: 1, status: "running", detail: "" });
+  if (url === "/api/boards") {
+    await boardsListed.shut;
+    return says200({ boards: [board, "Another board"].map(
+      (name) => ({ name, runnable: true, buildable: true })), waiting: [] });
+  }
+  if (url === "/api/board/run") {
+    ran.push(session);
+    await tickHeld?.shut;
+    // A turn of the event loop, or a clock left going would never yield one.
+    await new Promise((resolve) => setTimeout(resolve, 1));
+    return says200({ steps: 1, status: over ? "stopped" : "running", detail: "" });
+  }
   if (url === "/api/board/artefacts") {
     return says200({ enabled: true, roots: ["build"], artefacts: ["a.bin", "b.bin"].map(
       (name) => ({ path: `build/${name}`, name, target: "c6", role: "app", bytes: 4,
@@ -109,7 +145,9 @@ globalThis.fetch = async (url, options = {}) => {
   }
   if (url === route) {
     during = disabled();
+    await loadHeld?.shut;
     if (refuseLoad) return says400("load refused");
+    if (failBuild) return says200({ ok: false, diagnostics: "sketch.ino:1:1: error: no" });
     session += 1;
     if (loseAnswer) throw new TypeError("answer lost");
     return says200(url.endsWith("compile") ? { ok: true, bytes: 4 * session, board: image() } : image());
@@ -133,8 +171,9 @@ const grey = new THREE.Color(0.5, 0.5, 0.5);
 view.palette = { surface: grey, line: grey, halt: grey, ground: grey,
                  states: { unknown: grey, high: grey, low: grey, input: grey } };
 await load("board3d-panel.js");
+window.BoardClock = await load("clock.js");
 const page = vm.createContext({
-  document, window, fetch, console, setTimeout,
+  document, window, fetch, console, setTimeout, performance,
   FileReader: class {
     readAsDataURL() { this.result = "data:;base64,AAAA"; this.onload(); }
   },
@@ -156,6 +195,10 @@ $("artefact-pick").value = "build/a.bin";
 // As emulator.html has them.
 $("board-load").disabled = $("artefact-load").disabled = false;
 $("board-go").disabled = $("board-step").disabled = true;
+$("sketch-build").disabled = false;
+$("board-go").textContent = "Run";
+$("sketch-build").textContent = "Build and run";
+$("board-report").textContent = "Nothing loaded yet.";
 
 const after = {};
 const press = async (name, pressed = button) => {
@@ -165,7 +208,7 @@ const press = async (name, pressed = button) => {
   await done;
   await quiet();
   after[name] = { posted: structuredClone(posted), says: $(says).textContent,
-                  report: $("board-report").textContent,
+                  report: $("board-report").textContent, label: $("sketch-build").textContent,
                   panes: ["registers", "listing", "hexdump"].map((id) => text($(id))),
                   console: $("board-console").textContent,
                   count: $("counter").textContent, disabled: disabled(), atOnce, during };
@@ -179,6 +222,10 @@ const pressUnpicked = async (when) => {
   }
 };
 await pressUnpicked("empty");
+boardsListed.open();
+await quiet();
+after.listed = { disabled: disabled() };
+$("board-pick").value = board;
 refuseLoad = true;
 await press("never");
 refuseLoad = false;
@@ -188,7 +235,15 @@ await press("refused");
 refuseLoad = true;
 $("board-console").textContent = "printed";
 await press("unloaded");
+if (button === "sketch-build") {
+  refuseLoad = false;
+  failBuild = true;
+  await press("failed");
+  failBuild = false;
+  refuseLoad = true;
+}
 await pressUnpicked("loaded");
+$("board-pick").handlers.change();
 $("board-watch").value = "";
 await press("stepped", "board-step");
 refuseLoad = false;
@@ -198,6 +253,58 @@ await press("lost");
 vm.runInContext('showMachine("i8086")', page);
 $("counter").textContent = "7 steps";
 await press("lost, 8086 showing");
+loseAnswer = false;
+
+/** As a browser has it: a disabled button hears nothing. */
+const tap = (id) => $(id).disabled ? undefined : $(id).handlers.click();
+const until = async (what) => {
+  for (let turn = 0; !what(); turn++) {
+    if (turn === 2000) throw new Error(`never: ${what}`);
+    await new Promise((resolve) => setTimeout(resolve, 1));
+  }
+};
+const landed = async (name, pressed, held = {}) => {
+  const before = ran.length;
+  await pressed;
+  await quiet();
+  after[name] = { session, ran: ran.slice(before), report: $("board-report").textContent,
+                  go: $("board-go").textContent, disabled: disabled(), held };
+  over = true;          // ends a clock left going, so a miss is red and not a hang
+  await quiet();
+  over = false;
+};
+for (const going of [false, true]) {
+  await press("again");
+  if (going) {
+    const before = ran.length;
+    tap("board-go");
+    await until(() => ran.length > before + 1);
+  }
+  during = null;
+  loadHeld = gate();
+  const pressed = tap(button);
+  await until(() => during !== null);
+  $("board-pick").value = "Another board";
+  $("board-pick").handlers.change();
+  const held = disabled();
+  tap("board-go");
+  await quiet();
+  loadHeld.open();
+  loadHeld = null;
+  await landed(going ? "over a running board" : "over a stopped board", pressed, held);
+  $("board-pick").value = board;
+  $("board-pick").handlers.change();
+}
+await press("again");
+tickHeld = gate();
+tap("board-go");
+await until(() => $("board-go").textContent === "Stop");
+tap("board-go");
+tap("board-go");
+const queued = tap(button);
+tickHeld.open();
+tickHeld = null;
+await landed("behind a held tick", queued);
 console.log(JSON.stringify(after));
 """
 
@@ -233,8 +340,8 @@ def test_a_reload_with_a_refused_state_states_the_bench_to_the_new_session(seen)
     second session was never told what the bench drives."""
     first, second = [BOARD, 1], [BOARD, 2]
     for button, _, _, worked in LOADS:
-        after = {press: (told["posted"], told["says"])
-                 for press, told in seen[button].items()}
+        after = {press: (seen[button][press]["posted"], seen[button][press]["says"])
+                 for press in ("answered", "refused", "unloaded")}
         assert after["answered"] == ([first], worked), (button, seen)
         assert after["refused"] == ([first, second], "words refused"), (button, seen)
         # A load the server refuses leaves the session it had, already told.
@@ -262,20 +369,22 @@ def test_a_load_that_did_not_happen_leaves_the_board_there_was(seen):
         after = seen[button]
         kept = after["refused"]
         reasons = [reason for reason, _ in UNPICKED[button]]
-        for press in ["unloaded", *(f"loaded: {reason}" for reason in reasons)]:
+        failed = ["failed"] if button == "sketch-build" else []
+        for press in ["unloaded", *failed, *(f"loaded: {reason}" for reason in reasons)]:
             told = after[press]
             assert told["report"] == kept["report"], (button, press, told)
             assert told["panes"] == kept["panes"], (button, press, told)
             assert told["console"] == "printed", (button, press, told)
-            assert told["disabled"] == [False] * 4, (button, press, told)
+            assert told["disabled"] == [False] * 4 + [NO_BOARD in press], (button, press, told)
+            assert told["label"] == "Build and run", (button, press, told)
+        for press in failed:
+            assert after[press]["says"] == "Did not compile. The board is unchanged.", after[press]
         for reason in reasons:
             assert after[f"loaded: {reason}"]["says"] == reason, (button, after)
         assert after["stepped"]["report"] == f"{BOARD}: stepped. pc 0x00000002", (button, after)
 
 
 def test_nothing_is_loaded_until_a_load_works(seen):
-    """The build's reason goes to the sketch's own report, so only its Run and
-    Step are looked at."""
     for button, *_ in LOADS:
         after = seen[button]
         reasons = [reason for reason, _ in UNPICKED[button]]
@@ -283,27 +392,47 @@ def test_nothing_is_loaded_until_a_load_works(seen):
                             *((f"empty: {reason}", reason) for reason in reasons)]:
             told = after[press]
             assert told["says"] == says, (button, press, told)
-            assert told["disabled"] == [False, False, True, True], (button, press, told)
-            if button != "sketch-build":
-                assert told["report"] == "Nothing loaded yet.", (button, press, told)
+            # Nothing can be built until the boards are listed.
+            assert told["disabled"] == [False, False, True, True, press != "never"], (
+                button, press, told)
+            assert told["report"] == "Nothing loaded yet.", (button, press, told)
+        assert after["listed"]["disabled"] == [False, False, True, True, False], (button, after)
 
 
 def test_a_load_whose_answer_is_lost_names_no_board(seen):
-    """The server may hold the board before it or the new one."""
-    for button in ("board-load", "artefact-load"):
+    """The server may hold the board before it or the new one. Before OH-547 a
+    build whose answer was lost left the report naming the board before it."""
+    for button, *_ in LOADS:
         told = seen[button]["lost"]
         assert told["report"] == "Nothing loaded yet.", (button, told)
         assert told["says"] == "answer lost", (button, told)
         assert (told["console"], told["count"]) == ("", "0 steps"), (button, told)
-        assert told["disabled"] == [False, False, True, True], (button, told)
+        assert told["disabled"] == [False, False, True, True, False], (button, told)
         # The count is then the 8086's.
         assert seen[button]["lost, 8086 showing"]["count"] == "7 steps", (button, seen)
 
 
-def test_the_loads_run_and_step_are_off_from_the_press_to_the_answer(seen):
+def test_every_button_is_off_from_the_press_to_the_answer(seen):
     """A Run pressed then would go on into the board that replaces this one, and
-    a second load refused then would switch Run on."""
-    for button in ("board-load", "artefact-load"):
+    a second load refused then would switch Run on. Picking another board used
+    to switch Build on."""
+    for button, *_ in LOADS:
         for press in ("never", "answered", "refused", "unloaded"):
             told = seen[button][press]
-            assert (told["atOnce"], told["during"]) == ([True] * 4,) * 2, (button, press, told)
+            assert (told["atOnce"], told["during"]) == ([True] * 5,) * 2, (button, press, told)
+        for press in ("over a stopped board", "over a running board"):
+            assert seen[button][press]["held"] == [True] * 5, (button, press, seen[button])
+
+
+def test_no_run_goes_on_into_the_board_that_replaced_its_own(seen):
+    """Before OH-547 a Run pressed during a build, or left waiting behind a
+    stopped clock's last tick when a load or a build was pressed, ran the new
+    board, and the run's own line hid what had been loaded."""
+    for button, *_ in LOADS:
+        for press in ("over a stopped board", "over a running board", "behind a held tick"):
+            told = seen[button][press]
+            assert told["session"] not in told["ran"], (button, press, told)
+            assert f"{4 * told['session']} bytes of bin on {BOARD}" in told["report"], (
+                button, press, told)
+            assert told["go"] == "Run", (button, press, told)
+            assert told["disabled"] == [False] * 5, (button, press, told)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 6e827d24..9e291f91 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -418,11 +418,12 @@ async function fillBoards() {
 //: own `buildable` flag (OH-140). Read by `reflectBuildability` below.
 const BUILDABLE = new Map();
 
-/** Grey the Build button when the picked board has no compile recipe. */
+/** Grey the Build button when the picked board has no compile recipe, and
+ *  while the board is being replaced. */
 function reflectBuildability() {
   const picked = $("board-pick").value;
   const can = BUILDABLE.get(picked) ?? false;
-  $("sketch-build").disabled = !can;
+  $("sketch-build").disabled = !can || replacing;
   $("sketch-build").title = can
     ? ""
     : `no compile recipe for ${picked || "this board"}'s chip -- the Build ` +
@@ -478,8 +479,9 @@ function fillBoardPicker(boards) {
   // a classic script and the panel is a module.
   api("/api/board/pins")
     .then((view) => { if (view.board) select.value = view.board; })
-    .then(() => reflectBuildability())
     .catch(() => {})
+    // Refused too: a Load pressed before the boards were listed has greyed it.
+    .then(() => reflectBuildability())
     .finally(() => window.boardPins?.reload().catch(() => {}));
 }
 
@@ -520,6 +522,9 @@ function boardStatus(board) {
 /** The last successful load, or null. Enables Run and names what is on. */
 let boardImage = null;
 
+/** Whether a Load or a sketch build is under way; see `whileReplacing`. */
+let replacing = false;
+
 /** Base64 of a File, without the `data:` prefix the reader puts in front. */
 function fileAsBase64(file) {
   return new Promise((resolve, reject) => {
@@ -544,7 +549,7 @@ function boardSays(report, error) {
   $("board-error").textContent = error || "";
 }
 
-/** Ask the server to put another image on the board.
+/** Ask the server to put another image on the board, and return its answer.
  *
  *  A load the server refuses leaves the board it had, as a build that fails
  *  does, and `/api/board/state` still answers with it. So the page keeps that
@@ -553,10 +558,11 @@ function boardSays(report, error) {
  *  names none. */
 async function replaceBoard(route, request) {
   try {
-    boardImage = await api(route, request);
+    return await api(route, request);
   } catch (error) {
     if (!error.refused) {
       boardImage = null;
+      boardSays("Nothing loaded yet.", "");
       $("board-console").textContent = "";
       // With the 8086 showing, the count is not the board's.
       if (panes !== "i8086") showBoardSteps(0);
@@ -565,28 +571,35 @@ async function replaceBoard(route, request) {
   }
 }
 
-/** One press of either Load, with Run, Step and both Loads off until it is
- *  done: a Run would go on into the board that replaces this one, and a second
- *  load refused would switch Run on under the first.
- *
- *  A load throws because nothing was picked, the server refused it or did not
- *  answer, or the drawing after it failed. A board that is loaded keeps its
- *  report (OH-511, OH-528). */
-async function pressLoad(load) {
+/** Do one Load or one sketch build with Run, Step, both Loads and Build off
+ *  until it is done: a Run would go on into the board that replaces this one,
+ *  and a second replacement would race the first (OH-528, OH-547). */
+async function whileReplacing(replace) {
+  replacing = true;
   for (const id of ["board-load", "artefact-load", "board-go", "board-step"]) {
     $(id).disabled = true;
   }
+  reflectBuildability();
   try {
-    await load();
-  } catch (error) {
-    boardSays(boardImage ? $("board-report").textContent : "Nothing loaded yet.",
-              String(error.message || error));
+    await replace();
   } finally {
+    replacing = false;
     $("board-load").disabled = $("artefact-load").disabled = false;
     $("board-go").disabled = $("board-step").disabled = !boardImage;
+    reflectBuildability();
   }
 }
 
+/** One press of either Load.
+ *
+ *  A load throws because nothing was picked, the server refused it or did not
+ *  answer, or the drawing after it failed. The report stands: it names the
+ *  board that is loaded, or says that none is (OH-511, OH-528). */
+function pressLoad(load) {
+  return whileReplacing(load).catch((error) =>
+    boardSays($("board-report").textContent, String(error.message || error)));
+}
+
 async function loadBoardImage() {
   const board = $("board-pick").value;
   const file = $("board-file").files[0];
@@ -605,7 +618,7 @@ async function loadBoardImage() {
   // would have to guess about -- the thing it exists not to do.
   if (base) request.base = base;
 
-  await replaceBoard("/api/board/load", request);
+  boardImage = await replaceBoard("/api/board/load", request);
   $("board-console").textContent = "";
   $("board-console-note").textContent = "nothing transmitted yet";
   const notes = boardImage.notes.length ? ` — ${boardImage.notes.join("; ")}` : "";
@@ -711,7 +724,7 @@ async function loadArtefact() {
 
   running = false;
   await stopBoardClock();
-  await replaceBoard("/api/board/load-artefact", request);
+  boardImage = await replaceBoard("/api/board/load-artefact", request);
   $("board-console").textContent = "";
   $("board-console-note").textContent = "nothing transmitted yet";
   boardSays(
@@ -855,25 +868,19 @@ async function buildSketch() {
 
   running = false;
   await stopBoardClock();
-  // Disabled for the whole round trip. A build takes a second or two, and two
-  // compilers racing for one temporary directory is the failure a second press
-  // would buy.
-  button.disabled = true;
   const wasLabel = button.textContent;
   button.textContent = "Building…";
   $("sketch-report").textContent = `Building for ${board}…`;
   $("sketch-errors").hidden = true;
 
   try {
-    const built = await api("/api/board/compile", { board, source });
+    const built = await replaceBoard("/api/board/compile", { board, source });
     if (!built.ok) {
       $("sketch-report").textContent = "Did not compile. The board is unchanged.";
       renderDiagnostics(built.diagnostics, source);
       return;
     }
     boardImage = built.board;
-    $("board-go").disabled = false;
-  $("board-step").disabled = false;
     $("board-console").textContent = "";
     $("board-console-note").textContent = "nothing transmitted yet";
     $("sketch-report").textContent =
@@ -887,8 +894,7 @@ async function buildSketch() {
     await drawLoadedBoard();
   } finally {
     // In `finally` so a thrown request -- an unknown board, a missing
-    // toolchain -- does not leave the button dead for the rest of the session.
-    button.disabled = false;
+    // toolchain -- does not leave the button saying it is still building.
     button.textContent = wasLabel;
   }
 }
@@ -1073,9 +1079,11 @@ async function runLoadedBoard() {
 
   // Run, Stop, Run: `stop()` clears `running` at once, but the last tick is
   // still in flight. Wait for it, so two presses behind one held tick make one
-  // clock and not two.
+  // clock and not two. A Load or Build pressed behind this one waits for the
+  // same tick, and the board it brings is not the one Run was pressed for
+  // (OH-547).
   await boardRunning?.catch(() => {});
-  if (boardClock?.running) return;
+  if (replacing || boardClock?.running) return;
   boardClock = new window.BoardClock.Clock({
     run: (steps) => api("/api/board/run", { steps }),
     now: () => performance.now(),
@@ -1428,7 +1436,7 @@ function wire() {
   // second for a list that is almost always the same.
   offerArtefacts().catch(() => {});
   $("sketch-build").addEventListener("click", () =>
-    buildSketch().catch((error) => {
+    whileReplacing(buildSketch).catch((error) => {
       // A refusal the server made before compiling -- an unknown board, or a
       // toolchain it does not have. It is not a diagnostic, so it goes in the
       // report line rather than the errors pane, which is for gcc's words.
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-528 to be done, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
