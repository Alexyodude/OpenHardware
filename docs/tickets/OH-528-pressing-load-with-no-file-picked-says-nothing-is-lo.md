---
id: OH-528
title: Pressing Load with no file picked says nothing is loaded over a board that
  still steps
status: open
priority: P2
owner: worker/oh-528
created: '2026-12-25'
---

Found by OH-511's reviewer and seen in Chromium: load an image, clear the file picker and press Load. The report line reads "Nothing loaded yet." beside "Choose a compiled image first.", while Run and Step stay enabled and Step still steps the loaded board. loadBoardImage() and loadArtefact() in webui/static/emulator.js write that line in their early returns (no board picked, no file or build picked) without looking at boardImage, which they have not cleared. With OH-511's change a file that cannot be read after that keeps the wrong line, since it keeps whatever the report says.

The other half, also seen in Chromium: a load the server refuses clears boardImage, so the page says "Nothing loaded yet." and disables Run and Step, but the server still holds the board from before and answers /api/board/state with it. Decide which of the two is right there, and say so in the code. Done when a test presses Load and the artefact Load with nothing picked over a loaded board and sees the report still name the loaded image beside the reason, and says "Nothing loaded yet." only when nothing is.

**Note 2026-12-25:** Waits for OH-161, whose webui/static/emulator.js the fix needs (the claim check refuses it in this ticket's touches), and for OH-503 and then OH-511, whose patches change the same lines. Add it with `tickets.py set OH-528 --touch` once those are done. tests/webui/test_refused_state_load.py, in their patches, already presses all three buttons.

**Note 2026-12-25:** Skipped by the batch-oh-524 worker, no code changed. The reason in the note above still holds: in-progress OH-161 claims webui/static/emulator.js, and OH-503 and OH-511, whose patches change the same lines, are both still blocked.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still OH-161's, so nothing is claimed. The fix is built and tested in a copy outside the repository, over OH-503's and OH-511's changes, which wait for the same file.

**The choice:** the server is right. A load it refuses leaves the board it had, as a build that fails does, so the page keeps that board too: its report, its count, its console, Run and Step. A load whose answer never comes is different: the server may hold either board, so the page says "Nothing loaded yet." and names none.

## The fix

- **The early returns throw their reason** in `loadBoardImage` and `loadArtefact` of webui/static/emulator.js.
- **`pressLoad` handles a press of either Load.** Run, Step and both Loads are off from the press until the load is done. If the load throws, it writes the reason and keeps the report while a board is loaded. It takes the place of OH-511's `loadThrew`.
- **`replaceBoard` asks the server for the new image in both loads.** It forgets the loaded board only when no answer came.
- **`api()` marks an error the server answered with** as `refused`, which is how `replaceBoard` tells the two apart.
- **tests/webui/test_clock.py changed with it**: it expected a refused load to clear the count, and now expects the count kept.

### What was checked

- **In Chromium**, before and after: this ticket's sequence, the artefact Load with no address, and a load the server refuses all said "Nothing loaded yet." before, and now keep the Feather's report, with Step going on from where it was. A load whose answer was dropped after the server had done it says nothing is loaded, and loading again recovers. Load, Load and Run pressed at once over a running board sends one load, and the new board is not running after it. No page errors.
- **The tests fail** on OH-511's code and on each of 23 versions with one part of the fix taken out or altered.
- **tests/webui passes** with the change. The core suites and tests/rules passed on an earlier version; what changed after that is only emulator.js and tests/webui/test_refused_state_load.py.
- **OH-471's emulator.js patch applies over it.**
- **OH-455's does not**: both change the lines that switch Run and Step off. It is resolved and tested on the local branch `oh-455-over-528`. In `pressLoad`, `if (panes !== "i8086") $("reset").disabled = true;` goes before the `try`, and `if (panes !== "i8086") $("reset").disabled = !boardImage?.reset_keeps;` ends the `finally`. OH-455's own page test must also wait for the drawing, since the report has come before it from OH-503's patch on; it fails without that with or without OH-528.
- **Not checked here**: layering, board contract and part schemas, which need a PICSimLab source and were skipped.

### What it does not cover

- The reason beside the report is overwritten at the next tick while the board runs: OH-549.
- Run pressed during a sketch build runs on into the new board, and a build whose answer is lost still names the old one: OH-547.
- An image of odd length for an AVR board gets no answer at all, so the page now says nothing is loaded: OH-548.
- If the drawing after a load is neither answered nor refused, the four buttons stay off until the page is reloaded. The reviewer saw this with a fake server that never answers; a server that dies fails the request, and the buttons come back. Switching them on before the drawing would let a Run race it.
- A freshly opened page says "Nothing loaded yet." though the server may still hold a board from before, and after a server restart a refused load leaves the page naming a board the server no longer has. Both were read in the code and not run, and neither is new.

### To land it

1. Land OH-503, then OH-511; this patch sits on top of both.
2. Check that OH-161 no longer claims webui/static/emulator.js, then `tickets.py set OH-528 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py tests/webui/test_clock.py`.
3. Cherry-pick 6a6a4b6a, the last commit of the local branch `oh-528-owner`, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.
5. When OH-455 lands after it, use `oh-455-over-528` or the two lines above.

## Milestones

- [x] 1. A test presses Load with no board and with no file picked, and the artefact Load with no board and with no address for a raw .bin, over a loaded board; the report still names the loaded image beside the reason, and the test fails on the code before
- [x] 2. A load the server refuses over a loaded board leaves the report, the count and the console of that board, with Run and Step enabled, and a Step after it steps that board
- [x] 3. With no board loaded, each of those presses says "Nothing loaded yet." beside the reason, and Run and Step stay disabled
- [x] 4. tests/webui passes with the change over OH-511's, or fails only where its base does, OH-471's emulator.js patch applies over it, and OH-455's applies or has a tested resolution
- [x] 5. The sequence in this ticket is seen fixed in Chromium
- [x] 6. An opus reviewer who did not write the change approves it
- [x] 7. The change is on origin/master, or, while OH-161 claims its file, the patch in this ticket applies to origin/master with OH-503's and OH-511's and its tests pass from it

**Note 2026-12-25:** Written, tested and approved by an opus reviewer who did not write it. It waits for OH-161, which claims webui/static/emulator.js, then for OH-503 and OH-511, which go in first. The commit is 6a6a4b6a on the local branch `oh-528-owner`: webui/static/emulator.js, tests/webui/test_refused_state_load.py and tests/webui/test_clock.py. The same patch is below. Taken from the three ticket files, OH-503's, OH-511's and this patch apply in that order to master at c4db6ab3, and the 23 tests of the last two files pass there.

## The patch

To webui/static/emulator.js, tests/webui/test_refused_state_load.py and tests/webui/test_clock.py, over OH-503's and OH-511's.

```diff
diff --git a/tests/webui/test_clock.py b/tests/webui/test_clock.py
index 5a94a031..5439f52c 100644
--- a/tests/webui/test_clock.py
+++ b/tests/webui/test_clock.py
@@ -549,7 +549,7 @@ def test_the_top_bars_counter_shows_the_boards_instructions(tmp_path):
     * `race`: Run, Stop, Run with the first tick still in flight when the
       second Run is pressed, held by the fake until after that press;
     * `reload`: the same zeroing through load-artefact and through compile;
-    * `refused`: a load the server refuses clears the old board's count;
+    * `refused`: a load the server refuses leaves the old board and its count (OH-528);
     * `own` (OH-233): the count is the board's own, from its state reply, and
       not a sum the page keeps. The fake board counts what its run replies
       said and also what the page never saw (`bump`: a drive's stepping, a
@@ -864,7 +864,7 @@ def test_the_top_bars_counter_shows_the_boards_instructions(tmp_path):
     for route, before, after in result["viaRoutes"]:
         assert before != "0 steps" and after == "0 steps", (route, result)
     assert result["beforeRefusal"] != "0 steps", result
-    assert result["afterRefusal"] == "0 steps", result
+    assert result["afterRefusal"] == result["beforeRefusal"], result
     # The counter is whatever the board's state said at that moment, written
     # by the page as it came. `retiredNow` is the fake board's own number,
     # which includes the 5,000 and the 300 no reply carried.
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index 1e01c4bf..d88a0a66 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -1,4 +1,5 @@
-# OpenHardware — a load whose state fetch is refused is still a load (OH-503, OH-511).
+# OpenHardware — a load whose state fetch is refused is still a load (OH-503, OH-511),
+# and one that never happened leaves the board there was (OH-528).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -24,12 +25,27 @@ LOADS = [["board-load", "/api/board/load", "board-error", ""],
          ["sketch-build", "/api/board/compile", "sketch-report",
           f"4 bytes on {BOARD}, entered at 0x00000000. Press Run."]]
 
-#: For each of `LOADS`, on a page of its own: draw the board, load it with a
-#: state the server answers, load it again with one it refuses, then have the
-#: load itself refused. Prints, after each, the drives posted so far as
-#: `[board, session]`, the text of the error element and of the report line, and
-#: the three panes. Each session's image is four bytes longer than the last,
-#: and its panes name it.
+#: What stops a button before it asks the server anything: the reason shown, and
+#: what an element holds then. `b.bin` is a build that needs a load address.
+UNPICKED = {"board-load": [["Pick a board first.", {"board-pick": ""}],
+                           ["Choose a compiled image first.", {"board-file": ""}]],
+            "artefact-load": [["Pick a board first.", {"board-pick": ""}],
+                              [("b.bin is a raw .bin, which cannot say where it "
+                                "belongs. Give a load address above."),
+                               {"artefact-pick": "build/b.bin"}]],
+            "sketch-build": []}
+
+#: For each of `LOADS`, on a page of its own: press it with each of `UNPICKED`
+#: and with a load the server refuses, before anything is loaded; load the board
+#: with a state the server answers, then again with one it refuses; have the
+#: load itself refused, press with each of `UNPICKED` again, press Step without
+#: the watch, then load once more with the server's answer lost.
+#: Prints, after each, the drives posted so far as `[board, session]`, the text
+#: of the error element and of the report line, the three panes, the console,
+#: the top bar's count, and which of the two Loads, Run and Step are disabled,
+#: then, as soon as the button was pressed, and while the server had the load.
+#: The last answer is lost once more with the 8086 showing. Each session's image
+#: is four bytes longer than the last, and its panes name it.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -39,7 +55,7 @@ import vm from "node:vm";
 
 const [STATIC, HOOKS, CASE] = process.argv.slice(2);
 register(pathToFileURL(HOOKS).href, { data: { static: STATIC } });
-const { board, pins, button, route, says } = JSON.parse(readFileSync(CASE, "utf-8"));
+const { board, pins, button, route, says, unpicked } = JSON.parse(readFileSync(CASE, "utf-8"));
 
 const paint = () => new Proxy({}, {
   get: (_, name) => name === "measureText" ? () => ({ width: 0 }) : () => {},
@@ -65,6 +81,10 @@ globalThis.window = { addEventListener() {}, matchMedia: () => ({ matches: false
 
 let session = 0;
 let refuseLoad = false;
+let loseAnswer = false;
+let during = null;
+const disabled = () => ["board-load", "artefact-load", "board-go", "board-step"].map(
+  (id) => $(id).disabled);
 const posted = [];
 const image = () => ({ board, chip: "c6", core: "rv32", format: "bin",
                        bytes: 4 * session, entry: 0, notes: [] });
@@ -81,9 +101,17 @@ globalThis.fetch = async (url, options = {}) => {
     posted.push([JSON.parse(options.body).board, session]);
     return says200({});
   }
+  if (url === "/api/board/run") return says200({ steps: 1, status: "running", detail: "" });
+  if (url === "/api/board/artefacts") {
+    return says200({ enabled: true, roots: ["build"], artefacts: ["a.bin", "b.bin"].map(
+      (name) => ({ path: `build/${name}`, name, target: "c6", role: "app", bytes: 4,
+                   needs_base: name === "b.bin" })) });
+  }
   if (url === route) {
+    during = disabled();
     if (refuseLoad) return says400("load refused");
     session += 1;
+    if (loseAnswer) throw new TypeError("answer lost");
     return says200(url.endsWith("compile") ? { ok: true, bytes: 4 * session, board: image() } : image());
   }
   if (url === "/api/board/state") return says200(state());
@@ -105,12 +133,13 @@ const grey = new THREE.Color(0.5, 0.5, 0.5);
 view.palette = { surface: grey, line: grey, halt: grey, ground: grey,
                  states: { unknown: grey, high: grey, low: grey, input: grey } };
 await load("board3d-panel.js");
-vm.runInNewContext(readFileSync(path.join(STATIC, "emulator.js"), "utf-8"), {
+const page = vm.createContext({
   document, window, fetch, console, setTimeout,
   FileReader: class {
     readAsDataURL() { this.result = "data:;base64,AAAA"; this.onload(); }
   },
   localStorage: { getItem: () => null } });
+vm.runInContext(readFileSync(path.join(STATIC, "emulator.js"), "utf-8"), page);
 
 /** Every request here is answered at once, so a few turns of the event loop
  *  see everything a press sets off through, the table's rebuild included. */
@@ -124,20 +153,51 @@ await quiet();
 $("board-pick").value = board;
 $("board-file").files = [{ name: "a.bin" }];
 $("artefact-pick").value = "build/a.bin";
+// As emulator.html has them.
+$("board-load").disabled = $("artefact-load").disabled = false;
+$("board-go").disabled = $("board-step").disabled = true;
 
 const after = {};
-const press = async (name) => {
-  await $(button).handlers.click();
+const press = async (name, pressed = button) => {
+  during = null;
+  const done = $(pressed).handlers.click();
+  const atOnce = disabled();
+  await done;
   await quiet();
   after[name] = { posted: structuredClone(posted), says: $(says).textContent,
                   report: $("board-report").textContent,
-                  panes: ["registers", "listing", "hexdump"].map((id) => text($(id))) };
+                  panes: ["registers", "listing", "hexdump"].map((id) => text($(id))),
+                  console: $("board-console").textContent,
+                  count: $("counter").textContent, disabled: disabled(), atOnce, during };
+};
+const pressUnpicked = async (when) => {
+  for (const [reason, blanks] of unpicked) {
+    const kept = Object.keys(blanks).map((id) => [$(id), $(id).value, $(id).files]);
+    for (const [id, value] of Object.entries(blanks)) Object.assign($(id), { value, files: [] });
+    await press(`${when}: ${reason}`);
+    for (const [node, value, files] of kept) Object.assign(node, { value, files });
+  }
 };
+await pressUnpicked("empty");
+refuseLoad = true;
+await press("never");
+refuseLoad = false;
 await press("answered");
 $("board-watch").value = "0x1";
 await press("refused");
 refuseLoad = true;
+$("board-console").textContent = "printed";
 await press("unloaded");
+await pressUnpicked("loaded");
+$("board-watch").value = "";
+await press("stepped", "board-step");
+refuseLoad = false;
+loseAnswer = true;
+$("counter").textContent = "9 steps";
+await press("lost");
+vm.runInContext('showMachine("i8086")', page);
+$("counter").textContent = "7 steps";
+await press("lost, 8086 showing");
 console.log(JSON.stringify(after));
 """
 
@@ -159,7 +219,8 @@ def seen(tmp_path_factory):
     printed = {}
     for button, route, says, _ in LOADS:
         case.write_text(json.dumps({"board": BOARD, "pins": pins, "button": button,
-                                    "route": route, "says": says}), encoding="utf-8")
+                                    "route": route, "says": says,
+                                    "unpicked": UNPICKED[button]}), encoding="utf-8")
         done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(case)],
                               capture_output=True, text=True, check=False, timeout=120)
         assert done.returncode == 0, f"{button}: {done.stderr}"
@@ -193,8 +254,56 @@ def test_a_load_with_a_refused_state_is_reported_and_drawn_as_loaded(seen):
             assert f"  {session:02X}  " in memory, (button, told)
 
 
-def test_a_load_the_server_refuses_still_says_nothing_is_loaded(seen):
-    """A refused build is apart: it leaves the board it had, so its report stays."""
+def test_a_load_that_did_not_happen_leaves_the_board_there_was(seen):
+    """Before OH-528 a press with nothing picked said "Nothing loaded yet." over
+    a board Step still stepped, and so did a load the server refused, which
+    leaves the server the board it had."""
+    for button, *_ in LOADS:
+        after = seen[button]
+        kept = after["refused"]
+        reasons = [reason for reason, _ in UNPICKED[button]]
+        for press in ["unloaded", *(f"loaded: {reason}" for reason in reasons)]:
+            told = after[press]
+            assert told["report"] == kept["report"], (button, press, told)
+            assert told["panes"] == kept["panes"], (button, press, told)
+            assert told["console"] == "printed", (button, press, told)
+            assert told["disabled"] == [False] * 4, (button, press, told)
+        for reason in reasons:
+            assert after[f"loaded: {reason}"]["says"] == reason, (button, after)
+        assert after["stepped"]["report"] == f"{BOARD}: stepped. pc 0x00000002", (button, after)
+
+
+def test_nothing_is_loaded_until_a_load_works(seen):
+    """The build's reason goes to the sketch's own report, so only its Run and
+    Step are looked at."""
+    for button, *_ in LOADS:
+        after = seen[button]
+        reasons = [reason for reason, _ in UNPICKED[button]]
+        for press, says in [("never", "load refused"),
+                            *((f"empty: {reason}", reason) for reason in reasons)]:
+            told = after[press]
+            assert told["says"] == says, (button, press, told)
+            assert told["disabled"] == [False, False, True, True], (button, press, told)
+            if button != "sketch-build":
+                assert told["report"] == "Nothing loaded yet.", (button, press, told)
+
+
+def test_a_load_whose_answer_is_lost_names_no_board(seen):
+    """The server may hold the board before it or the new one."""
     for button in ("board-load", "artefact-load"):
-        assert seen[button]["unloaded"]["report"] == "Nothing loaded yet.", (button, seen)
-    assert "8 bytes of bin" in seen["sketch-build"]["unloaded"]["report"], seen
+        told = seen[button]["lost"]
+        assert told["report"] == "Nothing loaded yet.", (button, told)
+        assert told["says"] == "answer lost", (button, told)
+        assert (told["console"], told["count"]) == ("", "0 steps"), (button, told)
+        assert told["disabled"] == [False, False, True, True], (button, told)
+        # The count is then the 8086's.
+        assert seen[button]["lost, 8086 showing"]["count"] == "7 steps", (button, seen)
+
+
+def test_the_loads_run_and_step_are_off_from_the_press_to_the_answer(seen):
+    """A Run pressed then would go on into the board that replaces this one, and
+    a second load refused then would switch Run on."""
+    for button in ("board-load", "artefact-load"):
+        for press in ("never", "answered", "refused", "unloaded"):
+            told = seen[button][press]
+            assert (told["atOnce"], told["during"]) == ([True] * 4,) * 2, (button, press, told)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index f8e51d66..6e827d24 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -44,7 +44,8 @@ async function api(path, body) {
     try {
       reason = (await response.json()).error || reason;
     } catch { /* not JSON; the status is the story */ }
-    throw new Error(reason);
+    // `refused` tells an answer from no answer; see `replaceBoard`.
+    throw Object.assign(new Error(reason), { refused: true });
   }
   const data = await response.json();
   return data;
@@ -543,17 +544,54 @@ function boardSays(report, error) {
   $("board-error").textContent = error || "";
 }
 
+/** Ask the server to put another image on the board.
+ *
+ *  A load the server refuses leaves the board it had, as a build that fails
+ *  does, and `/api/board/state` still answers with it. So the page keeps that
+ *  board too: `boardImage`, its report, count and console, and its Run and
+ *  Step (OH-528). With no answer the server may hold either board, so the page
+ *  names none. */
+async function replaceBoard(route, request) {
+  try {
+    boardImage = await api(route, request);
+  } catch (error) {
+    if (!error.refused) {
+      boardImage = null;
+      $("board-console").textContent = "";
+      // With the 8086 showing, the count is not the board's.
+      if (panes !== "i8086") showBoardSteps(0);
+    }
+    throw error;
+  }
+}
+
+/** One press of either Load, with Run, Step and both Loads off until it is
+ *  done: a Run would go on into the board that replaces this one, and a second
+ *  load refused would switch Run on under the first.
+ *
+ *  A load throws because nothing was picked, the server refused it or did not
+ *  answer, or the drawing after it failed. A board that is loaded keeps its
+ *  report (OH-511, OH-528). */
+async function pressLoad(load) {
+  for (const id of ["board-load", "artefact-load", "board-go", "board-step"]) {
+    $(id).disabled = true;
+  }
+  try {
+    await load();
+  } catch (error) {
+    boardSays(boardImage ? $("board-report").textContent : "Nothing loaded yet.",
+              String(error.message || error));
+  } finally {
+    $("board-load").disabled = $("artefact-load").disabled = false;
+    $("board-go").disabled = $("board-step").disabled = !boardImage;
+  }
+}
+
 async function loadBoardImage() {
   const board = $("board-pick").value;
   const file = $("board-file").files[0];
-  if (!board) {
-    boardSays("Nothing loaded yet.", "Pick a board first.");
-    return;
-  }
-  if (!file) {
-    boardSays("Nothing loaded yet.", "Choose a compiled image first.");
-    return;
-  }
+  if (!board) throw new Error("Pick a board first.");
+  if (!file) throw new Error("Choose a compiled image first.");
 
   // Before anything is read or sent. A clock still running would land one more
   // tick on the image about to be displaced, and the report would then describe
@@ -567,22 +605,7 @@ async function loadBoardImage() {
   // would have to guess about -- the thing it exists not to do.
   if (base) request.base = base;
 
-  boardImage = null;
-  // A refused load leaves the old board's count beside "Nothing loaded yet."
-  // unless it is cleared here; with the 8086 showing, its count is not ours.
-  if (panes !== "i8086") showBoardSteps(0);
-  $("board-go").disabled = true;
-  $("board-step").disabled = true;
-  try {
-    boardImage = await api("/api/board/load", request);
-  } catch (error) {
-    $("board-console").textContent = "";
-    boardSays("Nothing loaded yet.", error.message);
-    return;
-  }
-
-  $("board-go").disabled = false;
-  $("board-step").disabled = false;
+  await replaceBoard("/api/board/load", request);
   $("board-console").textContent = "";
   $("board-console-note").textContent = "nothing transmitted yet";
   const notes = boardImage.notes.length ? ` — ${boardImage.notes.join("; ")}` : "";
@@ -617,13 +640,6 @@ async function drawLoadedBoard() {
   }
 }
 
-/** Say why a load threw. The report above it keeps naming the image while a
- *  board is loaded: the drawing failed, or the file could not be read (OH-511). */
-function loadThrew(error) {
-  boardSays(boardImage ? $("board-report").textContent : "Nothing loaded yet.",
-            String(error.message || error));
-}
-
 /** Builds this server was told it may look for, keyed by their path. */
 let artefacts = new Map();
 
@@ -679,34 +695,23 @@ async function offerArtefacts() {
 async function loadArtefact() {
   const board = $("board-pick").value;
   const path = $("artefact-pick").value;
-  if (!board) {
-    boardSays("Nothing loaded yet.", "Pick a board first.");
-    return;
-  }
+  if (!board) throw new Error("Pick a board first.");
   const chosen = artefacts.get(path);
   const request = { board, path };
   if (chosen && chosen.needs_base) {
     const base = $("board-base").value.trim();
     if (!base) {
-      boardSays(
-        "Nothing loaded yet.",
+      throw new Error(
         `${chosen.name} is a raw .bin, which cannot say where it belongs. ` +
         `Give a load address above.`,
       );
-      return;
     }
     request.base = base;
   }
 
   running = false;
   await stopBoardClock();
-  boardImage = null;
-  if (panes !== "i8086") showBoardSteps(0);
-  $("board-go").disabled = true;
-  $("board-step").disabled = true;
-  boardImage = await api("/api/board/load-artefact", request);
-  $("board-go").disabled = false;
-  $("board-step").disabled = false;
+  await replaceBoard("/api/board/load-artefact", request);
   $("board-console").textContent = "";
   $("board-console-note").textContent = "nothing transmitted yet";
   boardSays(
@@ -1402,7 +1407,7 @@ function wire() {
   $("board-step").addEventListener("click", () =>
     stepLoadedBoard().catch((error) => boardSays($("board-report").textContent, String(error.message || error))));
   $("board-load").addEventListener("click", () =>
-    loadBoardImage().catch(loadThrew));
+    pressLoad(loadBoardImage));
   $("board-go").addEventListener("click", () =>
     runLoadedBoard().catch((error) => boardSays($("board-report").textContent, String(error.message || error))));
   // The sketch survives a reload (OH-140): localStorage held only the
@@ -1417,7 +1422,7 @@ function wire() {
     } catch { /* private mode: the page still works, the sketch does not keep */ }
   });
   $("artefact-load").addEventListener("click", () =>
-    loadArtefact().catch(loadThrew));
+    pressLoad(loadArtefact));
   // Asked for once at start-up. The answer only changes when somebody
   // rebuilds, and a page that polled the filesystem would walk it every
   // second for a list that is almost always the same.
```

**Note 2026-12-30:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: OH-503 is done, OH-511 is done, nobody claims webui/static/emulator.js.
