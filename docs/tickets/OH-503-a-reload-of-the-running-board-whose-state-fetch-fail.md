---
id: OH-503
title: A reload of the running board whose state fetch fails never tells the new session
  what the bench drives
status: in-progress
priority: P2
owner: worker/oh-503
created: '2026-12-25'
touches:
- webui/static/emulator.js
- webui/static/board3d-panel.js
- tests/webui/test_refused_state_load.py
---

Found by OH-487's reviewer, in a page. Load a board, run it, then press Load again for the same board with an address in the watch box that the server refuses. The load succeeds, but the line `renderBoardState(await api(boardStateUrl()))` throws before `window.boardPins?.reload()`, so the page never redraws the board. Its pins already say the session runs it, so OH-487's re-fetch on a poll does not fire either, and `view.posted` in webui/static/board3d.js still holds the statement the previous session was given. Seen: 0 posts to /api/board/drive after that load and 0 after Run, where a load whose state fetch works makes 1. The pin table looks right while the new session runs without the bench's inputs (that last effect is read from `BoardSession.inputs` belonging to each session, not run). The code before OH-487 does the same. OH-499 does not cover it: there the session leaves the drawn board, and here it never does. A fix the reviewer tried: put the state fetch in `try/finally` at the three load sites in webui/static/emulator.js, with `reload()` in the `finally`; the refused load then made 1 pins request and 1 post. Done when a test reloads the running board with a refused state fetch and sees the bench posted once to the new session.

**Note 2026-12-25:** Waits for OH-161: the fix needs webui/static/emulator.js, which OH-161 (in progress) claims, so the claim check refuses it in this ticket's touches. Add it with `tickets.py set OH-503 --touch` once OH-161 is done.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still OH-161's, so nothing is claimed. The fix is built and tested in a copy outside the repository, on origin/master and over OH-487's change and the patches waiting for the same file.

## The fix

- **The three loads** (`loadBoardImage`, `loadArtefact` and `buildSketch` in webui/static/emulator.js) call `reload()` in a `finally` round the state fetch, so a refused address in the watch box no longer skips it. The refusal is still shown.
- **One comment in webui/static/board3d-panel.js** said that a load whose state fetch failed never reaches its `reload()`. It now names the cases that are left.
- **The test**, tests/webui/test_refused_state_load.py, runs the page's own emulator.js, board3d-panel.js and board3d.js under node and presses Load, the artefact Load and Build, each on a page of its own.

### Why not another shape

- One helper for the three sites would leave three literal `api(boardStateUrl())` where tests/webui/test_editor.py asks for four or more.
- `reload()` before the state fetch would have the bench's post race the read that shows the board at its reset vector.

### What was checked

- **In Chromium**, on the sequence above with the Adafruit Feather ESP32-C6 and `0x1zz` in the watch box: the second load makes 1 post with the fix and 0 without.
- **The test fails** with the old code at any one site, with the refusal swallowed at any one site, and with the drawing broken at any one site.
- **Every suite passes** with the change, as before it.
- **The other patches waiting for webui/static/emulator.js:** OH-455's applies over this one and tests/webui/test_refused_state_load.py, test_bench_board_change.py and test_editor.py pass with both. OH-471's emulator.js part applies too, as do all of OH-499's files. OH-471's board3d-panel.js part conflicts with master itself, with or without this change.

### What it does not cover

- The page then says "Nothing loaded yet." although the board is loaded: OH-511.
- A `reload()` whose own pins request fails still leaves the new session untold: OH-512.

### To land it

1. Check that OH-161 no longer claims webui/static/emulator.js, then `tickets.py set OH-503 --touch webui/static/emulator.js webui/static/board3d-panel.js tests/webui/test_refused_state_load.py`.
2. Cherry-pick 593b359b, the last commit of the local branch `oh-503-owner`, or take the patch out of this file and `git apply --3way` it.
3. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## Milestones

- [x] A test runs the page's own emulator.js, board3d-panel.js and board3d.js, reloads the running board with a state fetch the server refuses, and sees the bench posted once to the new session; it fails on the code before
- [x] The same holds for each of the three load sites (Load, a listed artefact, Build), and taking the fix out of any one fails the test
- [x] A refused state fetch is still reported in the board panel, and a refused load still posts nothing
- [x] The change applies over the patches waiting for webui/static/emulator.js, and tests/webui passes with it or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its file, the patch in this ticket applies to origin/master and its tests pass from it
- [ ] The three files themselves are on origin/master, with tests/webui and `tools/checkall.py` failing only where master alone fails

**Note 2026-12-25:** Landing came back twice. Four tests of tests/webui/test_editor.py failed in a fresh clone that had no built cores. After `python tools/build_core.py` there, all 33 pass. Then the claim check refused OH-511 and OH-512 in one push with this ticket, so each was landed alone under its own id.

**Note 2026-12-25:** Written, tested and approved by an opus reviewer who did not write it; it waits only for OH-161, which claims webui/static/emulator.js. The commit is 593b359b on the local branch `oh-503-owner`: webui/static/emulator.js, webui/static/board3d-panel.js (a comment) and tests/webui/test_refused_state_load.py. The same patch is below; it was applied to origin/master at 91fceba6 from this file and its tests passed. The two things the reviewer found beside it are OH-511 and OH-512.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
new file mode 100644
index 00000000..ac49610b
--- /dev/null
+++ b/tests/webui/test_refused_state_load.py
@@ -0,0 +1,166 @@
+# OpenHardware — a load whose state fetch is refused still states the bench (OH-503).
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# The watch box can name an address the server refuses, and the load before it
+# has already replaced the session. These run the page's own `emulator.js`,
+# `board3d-panel.js` and `board3d.js` together under node and press its buttons.
+
+import json
+import shutil
+import subprocess
+
+import pytest
+
+from tests.webui.test_bench_board_change import HOOKS, STATIC
+
+BOARD = "Adafruit Feather ESP32-C6"
+
+#: Each button that loads a board: its id, the route it posts to, the element
+#: its errors are shown in, and what that reads once a load has worked.
+LOADS = [["board-load", "/api/board/load", "board-error", ""],
+         ["artefact-load", "/api/board/load-artefact", "board-error", ""],
+         ["sketch-build", "/api/board/compile", "sketch-report",
+          f"4 bytes on {BOARD}, entered at 0x00000000. Press Run."]]
+
+#: For each of `LOADS`, on a page of its own: draw the board, load it with a
+#: state the server answers, load it again with one it refuses, then have the
+#: load itself refused. Prints, after each, the drives posted so far as
+#: `[board, session]` and the text of the error element.
+PROBE = r"""
+import { register } from "node:module";
+import { pathToFileURL } from "node:url";
+import { readFileSync } from "node:fs";
+import path from "node:path";
+import vm from "node:vm";
+
+const [STATIC, HOOKS, CASE] = process.argv.slice(2);
+register(pathToFileURL(HOOKS).href, { data: { static: STATIC } });
+const { board, pins, button, route, says } = JSON.parse(readFileSync(CASE, "utf-8"));
+
+const paint = () => new Proxy({}, {
+  get: (_, name) => name === "measureText" ? () => ({ width: 0 }) : () => {},
+  set: () => true });
+const element = () => {
+  const handlers = {};
+  return {
+    textContent: "", hidden: false, value: "", dataset: {}, style: {},
+    classList: { toggle() {} }, handlers,
+    addEventListener(name, handler) { handlers[name] = handler; },
+    append() {}, replaceChildren() {}, scrollIntoView() {}, getContext: paint };
+};
+const found = {};
+const $ = (id) => (found[id] ??= element());
+globalThis.document = {
+  getElementById: $, createElement: element, body: element(),
+  documentElement: element(), addEventListener() {} };
+globalThis.window = { addEventListener() {}, matchMedia: () => ({ matches: false }) };
+
+let session = 0;
+let refuseLoad = false;
+const posted = [];
+const image = { board, chip: "c6", core: "rv32", format: "bin", bytes: 4,
+                entry: 0, notes: [] };
+const state = { board, chip: "c6", status: "running", detail: "", retired: 0,
+                registers: [{ name: "pc", value: 0, width: 32 }], flags: [],
+                memory: { at: 0, bytes: [] }, words: [], pins: { A0: "input" },
+                devices: {}, uart: { present: false, note: "" },
+                listing: { present: false, note: "" } };
+const says200 = (body) => ({ ok: true, status: 200, json: async () => structuredClone(body) });
+const says400 = (error) => ({ ok: false, status: 400, json: async () => ({ error }) });
+globalThis.fetch = async (url, options = {}) => {
+  if (url === "/models/index.json") return says200({ boards: {} });
+  if (url === "/api/board/drive") {
+    posted.push([JSON.parse(options.body).board, session]);
+    return says200({});
+  }
+  if (url === route) {
+    if (refuseLoad) return says400("load refused");
+    session += 1;
+    return says200(url.endsWith("compile") ? { ok: true, bytes: 4, board: image } : image);
+  }
+  if (url === "/api/board/state") return says200(state);
+  if (url.startsWith("/api/board/state?words=")) return says400("words refused");
+  if (url.startsWith("/api/board/pins?")) return says200(pins);
+  return says400("unrouted " + url);
+};
+
+const load = (name) => import(pathToFileURL(path.join(STATIC, name)).href);
+const THREE = await load("vendor/three.module.js");
+const { view, settled } = (await load("board3d.js")).__probe;
+view.renderer = { capabilities: { getMaxAnisotropy: () => 1 } };
+view.scene = new THREE.Scene();
+view.camera = new THREE.PerspectiveCamera();
+view.controls = { target: new THREE.Vector3(), update() {} };
+view.bench = new THREE.Group();
+view.scene.add(view.bench);
+const grey = new THREE.Color(0.5, 0.5, 0.5);
+view.palette = { surface: grey, line: grey, halt: grey, ground: grey,
+                 states: { unknown: grey, high: grey, low: grey, input: grey } };
+await load("board3d-panel.js");
+vm.runInNewContext(readFileSync(path.join(STATIC, "emulator.js"), "utf-8"), {
+  document, window, fetch, console, setTimeout,
+  FileReader: class {
+    readAsDataURL() { this.result = "data:;base64,AAAA"; this.onload(); }
+  },
+  localStorage: { getItem: () => null } });
+
+/** Every request here is answered at once, so a few turns of the event loop
+ *  see everything a press sets off through, the table's rebuild included. */
+const quiet = async () => {
+  for (let turn = 0; turn < 20; turn++) {
+    await new Promise((resolve) => setTimeout(resolve, 2));
+    await settled();
+  }
+};
+await quiet();
+$("board-pick").value = board;
+$("board-file").files = [{ name: "a.bin" }];
+$("artefact-pick").value = "build/a.bin";
+
+const after = {};
+const press = async (name) => {
+  await $(button).handlers.click();
+  await quiet();
+  after[name] = { posted: structuredClone(posted), says: $(says).textContent };
+};
+await press("answered");
+$("board-watch").value = "0x1";
+await press("refused");
+refuseLoad = true;
+await press("unloaded");
+console.log(JSON.stringify(after));
+"""
+
+
+def test_a_reload_with_a_refused_state_states_the_bench_to_the_new_session(tmp_path):
+    """Before OH-503 the refused state fetch threw past `reload()`, so the
+    second session was never told what the bench drives. One page per button,
+    since each has its own copy of the lines that draw a loaded board."""
+    node = shutil.which("node")
+    if node is None:
+        pytest.skip("no node on PATH; the page is JavaScript and needs one to run")
+    from webui import api
+    pins = api.pad_view(BOARD, api.description_for(BOARD), {"A0": "input"})
+    hooks, script, case = (tmp_path / name
+                           for name in ("hooks.mjs", "probe.mjs", "case.json"))
+    hooks.write_text(HOOKS, encoding="utf-8")
+    script.write_text(PROBE, encoding="utf-8")
+    seen = {}
+    for button, route, says, _ in LOADS:
+        case.write_text(json.dumps({"board": BOARD, "pins": pins, "button": button,
+                                    "route": route, "says": says}), encoding="utf-8")
+        done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(case)],
+                              capture_output=True, text=True, check=False, timeout=120)
+        assert done.returncode == 0, f"{button}: {done.stderr}"
+        seen[button] = json.loads(done.stdout.strip().splitlines()[-1])
+    first, second = [BOARD, 1], [BOARD, 2]
+    for button, _, _, worked in LOADS:
+        after = seen[button]
+        assert after["answered"] == {"posted": [first], "says": worked}, (button, seen)
+        assert after["refused"] == {"posted": [first, second],
+                                    "says": "words refused"}, (button, seen)
+        # A load the server refuses leaves the session it had, already told.
+        assert after["unloaded"] == {"posted": [first, second],
+                                     "says": "load refused"}, (button, seen)
diff --git a/webui/static/board3d-panel.js b/webui/static/board3d-panel.js
index c8ed3eff..520bdce5 100644
--- a/webui/static/board3d-panel.js
+++ b/webui/static/board3d-panel.js
@@ -570,8 +570,8 @@ async function levels() {
     renderCount();
     if (scene) scene.setLevels(state.pins);
   }
-  // A load whose own state fetch failed never reached its `reload()`, and the
-  // session runs the drawn board all the same (OH-487).
+  // A load in another tab, or one whose `reload()` failed, leaves the session
+  // running the drawn board with nothing here to say so (OH-487).
   if (layout && !layout.read_levels && state.board === layout.board && !reloading) {
     reload().catch(() => {});  // the next poll asks again
   }
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 232e89e9..bab6c145 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -590,8 +590,14 @@ async function loadBoardImage() {
   // an i8086, or the previous board -- which reads as this board's state
   // rather than as a stale pane.
   previousBoard = null;
-  renderBoardState(await api(boardStateUrl()));
-  window.boardPins?.reload();
+  // `reload()` whether or not that state could be read, here and in the two
+  // loads below: the watch box can name an address the server refuses, and it
+  // is the redraw that tells the new session what the bench drives (OH-503).
+  try {
+    renderBoardState(await api(boardStateUrl()));
+  } finally {
+    window.boardPins?.reload();
+  }
   const notes = boardImage.notes.length ? ` — ${boardImage.notes.join("; ")}` : "";
   boardSays(
     `${file.name}: ${boardImage.bytes} bytes of ${boardImage.format} on ` +
@@ -687,8 +693,11 @@ async function loadArtefact() {
   $("board-console").textContent = "";
   $("board-console-note").textContent = "nothing transmitted yet";
   previousBoard = null;
-  renderBoardState(await api(boardStateUrl()));
-  window.boardPins?.reload();
+  try {
+    renderBoardState(await api(boardStateUrl()));
+  } finally {
+    window.boardPins?.reload();
+  }
   boardSays(
     `${chosen ? chosen.name : path}: ${boardImage.bytes} bytes of ` +
     `${boardImage.format} on ${boardImage.board}, a ${boardImage.chip} on the ` +
@@ -851,8 +860,11 @@ async function buildSketch() {
     $("board-console").textContent = "";
     $("board-console-note").textContent = "nothing transmitted yet";
     previousBoard = null;
-    renderBoardState(await api(boardStateUrl()));
-  window.boardPins?.reload();
+    try {
+      renderBoardState(await api(boardStateUrl()));
+    } finally {
+      window.boardPins?.reload();
+    }
     $("sketch-report").textContent =
       `${built.bytes} bytes on ${boardImage.board}, entered at ` +
       `0x${boardImage.entry.toString(16).padStart(8, "0")}. Press Run.`;
```

**Note 2026-12-26:** No blocker MOI can check, per MOI's blocked sweep: MOI cannot tell what it waits on: The latest note (2026-12-25) says the ticket is taken and nothing is claimed, so it no longer waits on OH-161's claim. The fix is built and tested in a copy outside the repository, but the ticket does not say when or how it lands in the repository, or whether the patches also waiting on emulator.js. The sweep rechecks it on 2027-01-02; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.

**Note 2026-12-29:** Nothing blocks this now, so it is open again: OH-536 gave webui/static/emulator.js back today, and this ticket claims it with its other two files. Commit 593b359b of the local branch oh-503-owner was cherry-picked onto master at 5ed8f745 today without conflict, and tests/webui/test_refused_state_load.py passes there; the rest of tests/webui and checkall were not run on it alone. Go on from step 2 of "To land it". It is first of a queue that needs the same file: when it lands, set it done, which frees the file for OH-511, the next. OH-694 lands before OH-511. OH-649's last note has the whole order.

**Note 2026-12-29:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-29:** Taken to land it. The first six milestones were proved on 2026-12-25; the seventh is this landing's own.

**Note 2026-12-29:** On master as cherry-picked 593b359b. tests/webui/test_refused_state_load.py passes, and fails with webui/static/emulator.js as it was, with the fix out of any one of the three sites, and with the refusal swallowed at any one. The full pytest run has no failure, and the checkall checkers pass, or skip for want of a PICSimLab source. A sonnet reviewer who did not write it approved it. When this is done webui/static/emulator.js is free for OH-511; OH-694, which had to land before that, is done.
