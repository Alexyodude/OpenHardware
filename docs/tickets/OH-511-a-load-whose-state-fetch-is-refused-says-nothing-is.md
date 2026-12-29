---
id: OH-511
title: A load whose state fetch is refused says nothing is loaded, though the board
  is
status: done
priority: P2
owner: worker/oh-511
created: '2026-12-25'
touches:
- webui/static/emulator.js
- webui/static/board3d-panel.js
- tests/webui/test_editor.py
- tests/webui/test_refused_state_load.py
---

Found while fixing OH-503, and seen in Chromium: load an image, type an address the server refuses (0x1zz) in the watch box and press Load again. The load succeeds and the board can be run, yet the report line reads "Nothing loaded yet.", because the click handlers of board-load and artefact-load in wire() of webui/static/emulator.js say that for every throw, the state fetch's included. The registers, the listing and the memory also keep the last board's, since renderBoardState never ran. Done when a test loads a board with a refused state fetch and sees the report name the loaded image, beside the refusal, and a load the server itself refuses still says that nothing was loaded.

**Note 2026-12-25:** Waits for OH-161, whose webui/static/emulator.js the fix needs (the claim check refuses it in this ticket's touches), and for OH-503, whose tests/webui/test_refused_state_load.py already runs these buttons with a refused state fetch. Add both files with `tickets.py set OH-511 --touch` once those are done.

**Note 2026-12-25:** Skipped by the OH-506 batch on 2026-12-25: still waits for OH-161, which claims webui/static/emulator.js, and for OH-503 and its test file, as the note above says. Nothing was changed.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still OH-161's, so nothing is claimed. The fix is built and tested in a copy outside the repository, over OH-503's change, which waits for the same file.

## The fix

- **The report line is written before the board is drawn**, in `loadBoardImage`, `loadArtefact` and `buildSketch` of webui/static/emulator.js, so a refused state fetch can no longer keep the image's name off it.
- **One function, `drawLoadedBoard`, draws after all three loads.** When the server refuses the watch, it draws the board without the watch and still throws the refusal, so the registers, the listing and the memory are the new board's.
- **The Load and artefact Load handlers** say "Nothing loaded yet." only when no board is loaded, and otherwise keep the report and put the reason beside it.
- **Two tests changed with it.** tests/webui/test_refused_state_load.py now also reads the report line and the three panes. tests/webui/test_editor.py forbade any state fetch without the watch, and asked for four with it; it now allows exactly one without and asks for three.

### What was checked

- **In Chromium**, with a Feather ESP32-C6 loaded, then a QT Py ESP32-C3 with `0x1zz` in the watch box. With the fix the report names `qtpy_blink.bin` on the QT Py, the refusal is beside it and the listing is the QT Py's. With OH-503's change alone it says "Nothing loaded yet." over the Feather's listing. Only Load was pressed there; the artefact Load and Build were pressed under node.
- **The test fails** on OH-503's code, and on each of nine versions with one part of the fix taken out or altered.
- **tests/webui passes** with the change, run on the commit below.
- **The emulator.js patches of OH-455 and OH-471 apply over it**, and the 35 tests of test_refused_state_load.py, test_editor.py and test_bench_board_change.py pass with each.

### What it does not cover

- Load pressed with no file picked over a loaded board still says "Nothing loaded yet.": OH-528.
- A `reload()` whose own pins request fails: OH-512.

### To land it

1. Land OH-503 first; this patch sits on top of it.
2. Check that OH-161 no longer claims webui/static/emulator.js, then `tickets.py set OH-511 --touch webui/static/emulator.js webui/static/board3d-panel.js tests/webui/test_editor.py tests/webui/test_refused_state_load.py`.
3. Cherry-pick 61e444b4, the last commit of the local branch `oh-511-owner`, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## Milestones

- [x] A test presses Load and the artefact Load with a state fetch the server refuses, and the report names the image just loaded, beside the refusal; it fails on the code before
- [x] After Build with a refused state fetch, the report line names the image just built and not the one before it
- [x] A load the server itself refuses still says "Nothing loaded yet.", with the server's words beside it
- [x] After a refused state fetch the registers, the listing and the memory are the new board's and not the last one's
- [x] tests/webui passes with the change over OH-503's, or fails only where its base does, and the patches waiting for webui/static/emulator.js still apply
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its file, the patch in this ticket applies to origin/master with OH-503's and its tests pass from it
- [x] On today's master, which has OH-503, OH-694 and OH-302, the two new tests fail on the page as it is there and pass with the change
- [x] tests/webui passes with the change on today's master, or fails only where master does
- [x] The change itself is on origin/master

**Note 2026-12-25:** Written, tested and approved by an opus reviewer who did not write it; the reviewer's three corrections, all to comments, were made after the approval. It waits for OH-161, which claims webui/static/emulator.js, and for OH-503, which goes in first. The commit is 61e444b4 on the local branch `oh-511-owner`: webui/static/emulator.js, webui/static/board3d-panel.js (a comment), tests/webui/test_editor.py and tests/webui/test_refused_state_load.py. The same patch is below; it was applied from this file to origin/master at d0d77b9e, over OH-503's, and its tests passed. What the reviewer found beside it is OH-528.

## The patch

```diff
diff --git a/tests/webui/test_editor.py b/tests/webui/test_editor.py
index 3b399cdf..4f28e148 100644
--- a/tests/webui/test_editor.py
+++ b/tests/webui/test_editor.py
@@ -408,7 +408,7 @@ def test_the_sketch_survives_a_reload_and_the_watch_rides_every_state_fetch():
     """Two page-side affordances, pinned at the source with comments
     stripped (OH-140): the sketch is kept in localStorage on every input
     and read back ahead of DEFAULT_SKETCH, and every /api/board/state
-    fetch goes through `boardStateUrl()` so the words= watch the server
+    fetch but one goes through `boardStateUrl()` so the words= watch the server
     always answered finally rides the wire."""
     source = SCRIPT.read_text(encoding="utf-8")
     code = "\n".join(line for line in source.splitlines()
@@ -419,11 +419,12 @@ def test_the_sketch_survives_a_reload_and_the_watch_rides_every_state_fetch():
     assert 'localStorage.setItem("oh-sketch"' in code, (
         "the sketch is never saved, so the restore reads nothing"
     )
-    assert 'api("/api/board/state")' not in code, (
+    # The one bare fetch draws a loaded board whose watch was refused (OH-511).
+    assert code.count('api("/api/board/state")') == 1, (
         "a state fetch bypasses boardStateUrl, so the watch silently does "
         "not apply there"
     )
-    assert code.count("api(boardStateUrl())") >= 4
+    assert code.count("api(boardStateUrl())") >= 3
     assert 'id="board-watch"' in HTML.read_text(encoding="utf-8")
     assert '$("sketch-build").disabled = !can' in code, (
         "the Build button is not greyed by buildability, so 9 boards 400 "
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index ac49610b..1e01c4bf 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -1,4 +1,4 @@
-# OpenHardware — a load whose state fetch is refused still states the bench (OH-503).
+# OpenHardware — a load whose state fetch is refused is still a load (OH-503, OH-511).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -27,7 +27,9 @@ LOADS = [["board-load", "/api/board/load", "board-error", ""],
 #: For each of `LOADS`, on a page of its own: draw the board, load it with a
 #: state the server answers, load it again with one it refuses, then have the
 #: load itself refused. Prints, after each, the drives posted so far as
-#: `[board, session]` and the text of the error element.
+#: `[board, session]`, the text of the error element and of the report line, and
+#: the three panes. Each session's image is four bytes longer than the last,
+#: and its panes name it.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -45,28 +47,32 @@ const paint = () => new Proxy({}, {
 const element = () => {
   const handlers = {};
   return {
-    textContent: "", hidden: false, value: "", dataset: {}, style: {},
+    textContent: "", children: [], hidden: false, value: "", dataset: {}, style: {},
     classList: { toggle() {} }, handlers,
     addEventListener(name, handler) { handlers[name] = handler; },
-    append() {}, replaceChildren() {}, scrollIntoView() {}, getContext: paint };
+    append(...added) { this.children.push(...added); },
+    replaceChildren(...added) { this.children = added; },
+    scrollIntoView() {}, getContext: paint };
 };
+const text = (node) => node.children
+  ? node.textContent + node.children.map(text).join("") : String(node);
 const found = {};
 const $ = (id) => (found[id] ??= element());
 globalThis.document = {
-  getElementById: $, createElement: element, body: element(),
+  getElementById: $, createElement: element, createDocumentFragment: element, body: element(),
   documentElement: element(), addEventListener() {} };
 globalThis.window = { addEventListener() {}, matchMedia: () => ({ matches: false }) };
 
 let session = 0;
 let refuseLoad = false;
 const posted = [];
-const image = { board, chip: "c6", core: "rv32", format: "bin", bytes: 4,
-                entry: 0, notes: [] };
-const state = { board, chip: "c6", status: "running", detail: "", retired: 0,
-                registers: [{ name: "pc", value: 0, width: 32 }], flags: [],
-                memory: { at: 0, bytes: [] }, words: [], pins: { A0: "input" },
+const image = () => ({ board, chip: "c6", core: "rv32", format: "bin",
+                       bytes: 4 * session, entry: 0, notes: [] });
+const state = () => ({ board, chip: "c6", status: "running", detail: "", retired: 0,
+                registers: [{ name: "pc", value: session, width: 32 }], flags: [],
+                memory: { at: 0, bytes: [session] }, words: [], pins: { A0: "input" },
                 devices: {}, uart: { present: false, note: "" },
-                listing: { present: false, note: "" } };
+                listing: { present: false, note: `listing ${session}` } });
 const says200 = (body) => ({ ok: true, status: 200, json: async () => structuredClone(body) });
 const says400 = (error) => ({ ok: false, status: 400, json: async () => ({ error }) });
 globalThis.fetch = async (url, options = {}) => {
@@ -78,9 +84,9 @@ globalThis.fetch = async (url, options = {}) => {
   if (url === route) {
     if (refuseLoad) return says400("load refused");
     session += 1;
-    return says200(url.endsWith("compile") ? { ok: true, bytes: 4, board: image } : image);
+    return says200(url.endsWith("compile") ? { ok: true, bytes: 4 * session, board: image() } : image());
   }
-  if (url === "/api/board/state") return says200(state);
+  if (url === "/api/board/state") return says200(state());
   if (url.startsWith("/api/board/state?words=")) return says400("words refused");
   if (url.startsWith("/api/board/pins?")) return says200(pins);
   return says400("unrouted " + url);
@@ -123,7 +129,9 @@ const after = {};
 const press = async (name) => {
   await $(button).handlers.click();
   await quiet();
-  after[name] = { posted: structuredClone(posted), says: $(says).textContent };
+  after[name] = { posted: structuredClone(posted), says: $(says).textContent,
+                  report: $("board-report").textContent,
+                  panes: ["registers", "listing", "hexdump"].map((id) => text($(id))) };
 };
 await press("answered");
 $("board-watch").value = "0x1";
@@ -134,33 +142,59 @@ console.log(JSON.stringify(after));
 """
 
 
-def test_a_reload_with_a_refused_state_states_the_bench_to_the_new_session(tmp_path):
-    """Before OH-503 the refused state fetch threw past `reload()`, so the
-    second session was never told what the bench drives. One page per button,
-    since each has its own copy of the lines that draw a loaded board."""
+@pytest.fixture(scope="module")
+def seen(tmp_path_factory):
+    """What `PROBE` printed for each button, one page per button, since each
+    loads a board in lines of its own."""
     node = shutil.which("node")
     if node is None:
         pytest.skip("no node on PATH; the page is JavaScript and needs one to run")
     from webui import api
     pins = api.pad_view(BOARD, api.description_for(BOARD), {"A0": "input"})
-    hooks, script, case = (tmp_path / name
+    folder = tmp_path_factory.mktemp("probe")
+    hooks, script, case = (folder / name
                            for name in ("hooks.mjs", "probe.mjs", "case.json"))
     hooks.write_text(HOOKS, encoding="utf-8")
     script.write_text(PROBE, encoding="utf-8")
-    seen = {}
+    printed = {}
     for button, route, says, _ in LOADS:
         case.write_text(json.dumps({"board": BOARD, "pins": pins, "button": button,
                                     "route": route, "says": says}), encoding="utf-8")
         done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(case)],
                               capture_output=True, text=True, check=False, timeout=120)
         assert done.returncode == 0, f"{button}: {done.stderr}"
-        seen[button] = json.loads(done.stdout.strip().splitlines()[-1])
+        printed[button] = json.loads(done.stdout.strip().splitlines()[-1])
+    return printed
+
+
+def test_a_reload_with_a_refused_state_states_the_bench_to_the_new_session(seen):
+    """Before OH-503 the refused state fetch threw past `reload()`, so the
+    second session was never told what the bench drives."""
     first, second = [BOARD, 1], [BOARD, 2]
     for button, _, _, worked in LOADS:
-        after = seen[button]
-        assert after["answered"] == {"posted": [first], "says": worked}, (button, seen)
-        assert after["refused"] == {"posted": [first, second],
-                                    "says": "words refused"}, (button, seen)
+        after = {press: (told["posted"], told["says"])
+                 for press, told in seen[button].items()}
+        assert after["answered"] == ([first], worked), (button, seen)
+        assert after["refused"] == ([first, second], "words refused"), (button, seen)
         # A load the server refuses leaves the session it had, already told.
-        assert after["unloaded"] == {"posted": [first, second],
-                                     "says": "load refused"}, (button, seen)
+        assert after["unloaded"] == ([first, second], "load refused"), (button, seen)
+
+
+def test_a_load_with_a_refused_state_is_reported_and_drawn_as_loaded(seen):
+    """Before OH-511 the report said "Nothing loaded yet." of a board that was
+    loaded, or named the image before it, and the panes stayed the last one's."""
+    for button, *_ in LOADS:
+        for press, session in (("answered", 1), ("refused", 2)):
+            told = seen[button][press]
+            assert f"{4 * session} bytes of bin on {BOARD}" in told["report"], (button, told)
+            registers, listing, memory = told["panes"]
+            assert registers == f"pc{session:08X}", (button, told)
+            assert listing == f"listing {session}", (button, told)
+            assert f"  {session:02X}  " in memory, (button, told)
+
+
+def test_a_load_the_server_refuses_still_says_nothing_is_loaded(seen):
+    """A refused build is apart: it leaves the board it had, so its report stays."""
+    for button in ("board-load", "artefact-load"):
+        assert seen[button]["unloaded"]["report"] == "Nothing loaded yet.", (button, seen)
+    assert "8 bytes of bin" in seen["sketch-build"]["unloaded"]["report"], seen
diff --git a/webui/static/board3d-panel.js b/webui/static/board3d-panel.js
index 520bdce5..a8ccb7b9 100644
--- a/webui/static/board3d-panel.js
+++ b/webui/static/board3d-panel.js
@@ -558,7 +558,7 @@ async function levels() {
   reported = state;
   // `layout` is read now and not before the wait: the picker may have moved.
   // **`read_levels` is `/api/board/pins` saying the session ran this board,
-  // and a poll never sets it** (OH-164, OH-479). `loadBoardImage` calls this
+  // and a poll never sets it** (OH-164, OH-479). `drawLoadedBoard` calls this
   // one line before `reload()`, so on a board not run before, that paint is
   // skipped unless the new pins land first; `reload()` draws it either way.
   if (layout?.read_levels && state.board === layout.board && state.pins) {
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index bab6c145..f8e51d66 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -585,19 +585,6 @@ async function loadBoardImage() {
   $("board-step").disabled = false;
   $("board-console").textContent = "";
   $("board-console-note").textContent = "nothing transmitted yet";
-  // Draw the machine at its reset vector straight away. Without this the
-  // registers, listing and hexdump keep showing whatever was there before --
-  // an i8086, or the previous board -- which reads as this board's state
-  // rather than as a stale pane.
-  previousBoard = null;
-  // `reload()` whether or not that state could be read, here and in the two
-  // loads below: the watch box can name an address the server refuses, and it
-  // is the redraw that tells the new session what the bench drives (OH-503).
-  try {
-    renderBoardState(await api(boardStateUrl()));
-  } finally {
-    window.boardPins?.reload();
-  }
   const notes = boardImage.notes.length ? ` — ${boardImage.notes.join("; ")}` : "";
   boardSays(
     `${file.name}: ${boardImage.bytes} bytes of ${boardImage.format} on ` +
@@ -605,6 +592,36 @@ async function loadBoardImage() {
     `Entered at 0x${boardImage.entry.toString(16).padStart(8, "0")}${notes}`,
     "",
   );
+  await drawLoadedBoard();
+}
+
+/** Draw a board just loaded, at its reset vector.
+ *
+ *  Without this the registers, listing and hexdump keep showing whatever was
+ *  there before -- an i8086, or the previous board -- which reads as this
+ *  board's state rather than as a stale pane.
+ *
+ *  The watch box can name an address the server refuses, and the load stands
+ *  all the same. So the board is then drawn without the watch, and the refusal
+ *  still thrown for the button to show (OH-511). `reload()` runs either way:
+ *  it is what tells the new session what the bench drives (OH-503). */
+async function drawLoadedBoard() {
+  previousBoard = null;
+  try {
+    renderBoardState(await api(boardStateUrl()));
+  } catch (error) {
+    renderBoardState(await api("/api/board/state"));
+    throw error;
+  } finally {
+    window.boardPins?.reload();
+  }
+}
+
+/** Say why a load threw. The report above it keeps naming the image while a
+ *  board is loaded: the drawing failed, or the file could not be read (OH-511). */
+function loadThrew(error) {
+  boardSays(boardImage ? $("board-report").textContent : "Nothing loaded yet.",
+            String(error.message || error));
 }
 
 /** Builds this server was told it may look for, keyed by their path. */
@@ -692,12 +709,6 @@ async function loadArtefact() {
   $("board-step").disabled = false;
   $("board-console").textContent = "";
   $("board-console-note").textContent = "nothing transmitted yet";
-  previousBoard = null;
-  try {
-    renderBoardState(await api(boardStateUrl()));
-  } finally {
-    window.boardPins?.reload();
-  }
   boardSays(
     `${chosen ? chosen.name : path}: ${boardImage.bytes} bytes of ` +
     `${boardImage.format} on ${boardImage.board}, a ${boardImage.chip} on the ` +
@@ -705,6 +716,7 @@ async function loadArtefact() {
     `0x${boardImage.entry.toString(16).padStart(8, "0")}`,
     "",
   );
+  await drawLoadedBoard();
 }
 
 /** The sketch a person sees before they type anything.
@@ -859,12 +871,6 @@ async function buildSketch() {
   $("board-step").disabled = false;
     $("board-console").textContent = "";
     $("board-console-note").textContent = "nothing transmitted yet";
-    previousBoard = null;
-    try {
-      renderBoardState(await api(boardStateUrl()));
-    } finally {
-      window.boardPins?.reload();
-    }
     $("sketch-report").textContent =
       `${built.bytes} bytes on ${boardImage.board}, entered at ` +
       `0x${boardImage.entry.toString(16).padStart(8, "0")}. Press Run.`;
@@ -873,6 +879,7 @@ async function buildSketch() {
       `${boardImage.board}, a ${boardImage.chip} on the ${boardImage.core} core.`,
       "",
     );
+    await drawLoadedBoard();
   } finally {
     // In `finally` so a thrown request -- an unknown board, a missing
     // toolchain -- does not leave the button dead for the rest of the session.
@@ -981,7 +988,8 @@ function stepLine(board, state, where) {
 
 /** A board route with whatever the watch box asks for riding it.
  *
- *  One builder for every fetch (OH-140): the route, its validation and a
+ *  One builder for every fetch (OH-140) but the one `drawLoadedBoard` makes
+ *  after a refused watch: the route, its validation and a
  *  long docstring argued for `words=` and the page never sent it. The box
  *  is passed through verbatim -- comma-separated, 0x or decimal -- and the
  *  server's refusal for a bad address already names it. The STEP goes
@@ -1394,7 +1402,7 @@ function wire() {
   $("board-step").addEventListener("click", () =>
     stepLoadedBoard().catch((error) => boardSays($("board-report").textContent, String(error.message || error))));
   $("board-load").addEventListener("click", () =>
-    loadBoardImage().catch((error) => boardSays("Nothing loaded yet.", String(error.message || error))));
+    loadBoardImage().catch(loadThrew));
   $("board-go").addEventListener("click", () =>
     runLoadedBoard().catch((error) => boardSays($("board-report").textContent, String(error.message || error))));
   // The sketch survives a reload (OH-140): localStorage held only the
@@ -1409,8 +1417,7 @@ function wire() {
     } catch { /* private mode: the page still works, the sketch does not keep */ }
   });
   $("artefact-load").addEventListener("click", () =>
-    loadArtefact().catch((error) =>
-      boardSays("Nothing loaded yet.", String(error.message || error))));
+    loadArtefact().catch(loadThrew));
   // Asked for once at start-up. The answer only changes when somebody
   // rebuilds, and a page that polled the filesystem would walk it every
   // second for a list that is almost always the same.
```

**Note 2026-12-29:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: OH-503 is done, nobody claims webui/static/emulator.js.

**Note 2026-12-30:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-30:** Taken to land it, now that OH-503 is done and nobody claims the four files. Commit 61e444b4 of `oh-511-owner` was cherry-picked onto master without conflict; the patch above is that commit, as it was on 2026-12-25. With master's emulator.js, two of the three tests in test_refused_state_load.py fail, and so does the changed one in test_editor.py; with the change all pass. The full pytest and the checkers have no failure, on master and with the change alike; the checkers that need PICSimLab's source skip here. In Chromium, an Uno was loaded and then a XIAO ESP32-C3 with `0x1zz` in the watch box. Master says "Nothing loaded yet." and keeps the Uno's listing; with the change the report names the C3's image, the refusal is beside it and the listing is the C3's. An opus reviewer who did not write it approved it. Their four notes are all on the wording of comments, and those are left alone because the patches queued for this file use the lines as context. OH-591's patch, one comment in the same file, goes in with it as a commit of its own, as that ticket allows.

**Note 2026-12-30:** Landed: the fix is 2300d462 on master and OH-591's comment is c961b6b2.
