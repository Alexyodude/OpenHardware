---
id: OH-499
title: The bench keeps another session's levels and posts for the drawn board after
  the session moves away
status: blocked
priority: P2
owner: worker/oh-499
created: '2026-12-25'
---

Found in OH-485's design review, then reproduced by running board3d-panel.js and board3d.js under node with the harness of tests/webui/test_bench_board_change.py. Since OH-485 the panel paints only a state that names the drawn board, but the levels painted before the session moved to another board stay on the drawn pads, and the bench goes on being solved and posted from them. Seen with the Adafruit Feather ESP32-C6 drawn and the session then moved to the Arduino Uno: (1) wiring a resistor from A0 to GND posts A0 low in the Feather's name; (2) with that resistor wired, picking the Uno in the page posts A0 open in the Feather's name, because showBoard calls clearBoard and so clearBench before it sets view.posted to null; (3) with it wired, when the session comes back to the Feather without this page redrawing, nothing is posted, because view.posted still holds the old statement, so a session loaded afresh is never told what the bench drives. The server refuses the first two with a 400 (OH-479), which the bench note then shows. A fix would have the panel tell the renderer that the session has left the drawn board, so that it posts nothing until it is back and then states the bench once. Do not blank the pads with setLevels({}): that solves the bench again and posts (read, not run). The likely files are webui/static/board3d.js, which OH-161 claims, and webui/static/board3d-panel.js. Done when tests show that the first two post nothing and the third posts the bench once.

**Note 2026-12-25:** Waits for OH-161: the fix needs webui/static/board3d.js, which OH-161 (in progress) claims, so the claim check refuses it in this ticket's touches. Add it with `tickets.py set OH-499 --touch` once OH-161 is done.

**Note 2026-12-25:** Taken. webui/static/board3d.js is still OH-161's, and webui/static/board3d-panel.js and tests/webui/test_bench_board_change.py are OH-485's (in progress), so nothing but this ticket is claimed. The fix is being written and tested in a /tmp clone, on top of OH-485's commit.

## Milestones

- [x] A test wires a resistor from A0 to GND on the drawn board after the session moved to another, and sees nothing posted; it fails on the code before the change.
- [x] A test picks the other board in the page with that resistor wired, and sees nothing posted for the board that was left; it fails on the code before the change.
- [x] A test brings the session back to the drawn board without a redraw, and sees the bench posted exactly once over several state polls; it fails on the code before the change.
- [x] tests/webui passes with the change, or fails only where its base does.
- [x] An opus reviewer who did not write the change approves it.
- [ ] The change is on origin/master.

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below. It needs webui/static/board3d.js, which OH-161 (in progress) claims, so this ticket is `blocked` and claims nothing.

### What it does

- **The panel tells the renderer.** `levels()` in webui/static/board3d-panel.js calls the new `sessionLeft()` of webui/static/board3d.js when a state names another board than the drawn one.
- **Nothing is posted while the session is away.** `sessionLeft` sets `view.away`, and `postInputs` returns at once while it is set. `setLevels` (a state of the drawn board) and `showBoard` (a board drawn) clear it.
- **The bench is stated afresh on return.** `sessionLeft` also forgets `view.posted`, because a session that comes back was loaded again and holds no drive.
- **The pads keep the levels they were painted with.** `setLevels({})` is not used.
- A fix in the panel alone was ruled out: case 2 posts from inside `showBoard`, and case 3 depends on `view.posted`.

### What was run

- **Four new tests** in tests/webui/test_bench_board_change.py. The three for the cases above fail on the code before. The fourth draws the board again on return, where the drawing itself has to post, since a halted program is polled no more.
- **Each line of the guard is needed:** taking out any one fails at least one test. The panel's `state.board !== layout.board` can go without a failure: the one other case that reaches it, a board drawn without levels, is drawn again by `reload()` in the same call, which clears `view.away`.
- **tests/webui** fails nothing its base does not. The stand-in renderer in tests/webui/test_board3d.py had to gain `sessionLeft`; two tests failed without it.
- **In Chromium**, against a throwaway server with the Feather drawn, a second client taking the session and Step pressed on the page. Before: wiring A1 to GND posted for the Feather (400), picking the Uno posted for the Feather (400), and nothing was posted when the session came back. After: no post, no post, and one post (200).
- `tools/check_layering.py`, `check_board_contract.py` and `check_part_schemas.py` skip for want of a PICSimLab source checkout; the licence, delta, banned-symbol and board-claim checks pass.
- **Reviewed** by an opus reviewer who did not write it: approved, with nothing blocking. It approved e70682af; 0343a039, the commit below, is the same diff moved onto master once OH-487 had landed, and tests/webui was run again on it.

### What it does not cover

- The page learns of a move only from a poll. A wire drawn between the move and the next poll is still posted, and refused by the server.
- A move away and back between two polls is not seen, nor is a reload of the board already running (OH-503).
- When the session moves and the page draws its board again before the next poll, the drawing still posts once for the board that was left. That, and a bench note that says nothing while the session is away, are OH-506.
- If the session moves with the page's clock stopped and another client loads the drawn board again, a wire posts nothing until the next state read, and then the bench is posted once.

### Over the other waiting patches

- **OH-475, OH-484, OH-460:** webui/static/board3d.js merges cleanly with each.
- **OH-471, and those built on it (OH-474, OH-481, OH-482, OH-483, OH-488, OH-491's branches):** conflicts at the top of `setLevels`, in the panel and in tests/webui/test_board3d.py. Both sides are wanted: the signature `setLevels(levels, pullUps)`, then `view.away = false;` and `view.pullUps = ...` after the early return, with the doc comment taking both sentences. Only OH-471's own patch was tried.

### To land it

1. Check that OH-161 no longer claims webui/static/board3d.js, then `tickets.py set OH-499 --touch webui/static/board3d.js webui/static/board3d-panel.js tests/webui/test_bench_board_change.py tests/webui/test_board3d.py`.
2. Cherry-pick 0343a039, the last commit of the local branch `oh-499-owner`, or take the patch out of this file and `git apply --3way` it.
3. Run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_bench_board_change.py b/tests/webui/test_bench_board_change.py
index 1815570d..32f0859c 100644
--- a/tests/webui/test_bench_board_change.py
+++ b/tests/webui/test_bench_board_change.py
@@ -15,6 +15,8 @@ import subprocess
 
 import pytest
 
+from tests.webui.test_bench_drive import resistor_glb
+
 REPO = pathlib.Path(__file__).resolve().parents[2]
 STATIC = REPO / "webui" / "static"
 OLD = "Adafruit Feather ESP32-C6"
@@ -59,7 +61,8 @@ export async function load(url, context, next) {
 #: `pins` answers without waiting, and `models` answers the held model index
 #: and then waits, for a case that sets `holdModels`. `run` has the session run
 #: a board from then on, `waiting` records how many of a board's pins requests
-#: are unanswered, and `lose` has one of them fail.
+#: are unanswered, and `lose` has one of them fail. `wire` adds a resistor and
+#: wires it from the pad it names to GND.
 #: After each step `after` records the board on the canvas and the board of
 #: every drive posted so far.
 PROBE = r"""
@@ -82,7 +85,7 @@ const element = () => ({
 const found = {};
 globalThis.document = {
   getElementById: (id) => (found[id] ??= element()),
-  createElement: element, addEventListener() {}, activeElement: null };
+  createElement: element, createTextNode: element, addEventListener() {}, activeElement: null };
 globalThis.window = { addEventListener() {} };
 
 const posted = [];
@@ -96,6 +99,9 @@ globalThis.fetch = async (url, options = {}) => {
     if (!given.holdModels) return index;
     return new Promise((answer) => { models = () => answer(index); });
   }
+  if (url.endsWith(".glb")) {
+    return { ok: true, arrayBuffer: async () => new Uint8Array(readFileSync(given.part)).buffer };
+  }
   if (url === "/api/board/drive") {
     posted.push(JSON.parse(options.body).board);
     return { ok: true, json: async () => ({}) };
@@ -110,7 +116,7 @@ globalThis.fetch = async (url, options = {}) => {
 
 const load = (name) => import(pathToFileURL(path.join(STATIC, name)).href);
 const THREE = await load("vendor/three.module.js");
-const { view, settled } = (await load("board3d.js")).__probe;
+const { addPart, connect, __probe: { view, settled } } = await load("board3d.js");
 view.renderer = { capabilities: { getMaxAnisotropy: () => 1 } };
 view.scene = new THREE.Scene();
 view.camera = new THREE.PerspectiveCamera();
@@ -145,6 +151,11 @@ for (const [verb, what, board = runs] of given.steps) {
     state = { board, pins: what, devices: {} };
     await window.boardPins.levels(state.pins, state.devices);
   }
+  if (verb === "wire") {
+    const part = await addPart("probe_resistor");
+    connect(what, part, "lead A");
+    connect("GND", part, "lead B");
+  }
   if (verb === "run") runs = what;
   if (verb === "lose") held[what].shift()(true);
   if (verb === "waiting") {
@@ -175,10 +186,13 @@ def run_page(directory: pathlib.Path, steps: list, runs=None, **case) -> list:
     listing = directory / "case.json"
     hooks.write_text(HOOKS, encoding="utf-8")
     script.write_text(PROBE, encoding="utf-8")
+    part = directory / "part.glb"
+    resistor_glb(part)
     views = {kind: {board: api.pad_view(board, api.description_for(board), live)
                     for board in (OLD, NEW)}
              for kind, live in (("running", {}), ("idle", None))}
-    listing.write_text(json.dumps({"steps": steps, "runs": runs, **views, **case}),
+    listing.write_text(json.dumps({"steps": steps, "runs": runs, "part": str(part),
+                                   **views, **case}),
                        encoding="utf-8")
     done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(listing)],
                           capture_output=True, text=True, check=False, timeout=120)
@@ -298,3 +312,52 @@ def test_a_poll_whose_pins_request_fails_leaves_the_next_poll_to_ask_again(tmp_p
         poll, ["lose", OLD], poll, ["pins", OLD], poll,
     ])
     assert after[-1] == {"canvas": OLD, "posted": [OLD]}, after
+
+
+def test_a_part_wired_once_the_session_has_moved_posts_nothing(tmp_path):
+    """The drawn board's pads keep the levels they were last painted with, so a
+    part wired to them is solved for a session that runs another board
+    (OH-499). The same wire posts while the session runs the drawn one."""
+    poll, wire = ["poll", {"A0": "input"}], ["wire", "A0"]
+    for between, posted in (([], [OLD, OLD]), ([["poll", NEW_STATE, NEW]], [OLD])):
+        after = run_page(tmp_path, [
+            ["pick", OLD], ["answer", OLD], poll, *between, wire], runs=OLD)
+        assert after[2]["posted"] == [OLD], after
+        assert after[-1] == {"canvas": OLD, "posted": posted}, after
+
+
+def test_picking_the_board_the_session_moved_to_posts_nothing_for_the_one_left(tmp_path):
+    """Taking the drawn board off the canvas takes its wires off first, and each
+    one removed solves the bench again (OH-499)."""
+    after = run_page(tmp_path, [
+        ["pick", OLD], ["answer", OLD], ["poll", {"A0": "input"}], ["wire", "A0"],
+        ["poll", NEW_STATE, NEW], ["run", NEW], ["pick", NEW], ["answer", NEW],
+    ], runs=OLD)
+    assert after[3]["posted"] == [OLD, OLD], after
+    assert after[-1] == {"canvas": NEW, "posted": [OLD, OLD]}, after
+
+
+def test_a_session_that_comes_back_is_posted_the_bench_once(tmp_path):
+    """It was loaded again, so it holds no drive, though the bench is the one
+    posted before it left (OH-499)."""
+    poll = ["poll", {"A0": "input"}]
+    after = run_page(tmp_path, [
+        ["pick", OLD], ["answer", OLD], poll, ["wire", "A0"], poll,
+        ["poll", NEW_STATE, NEW], ["poll", NEW_STATE, NEW], poll, poll, poll,
+    ], runs=OLD)
+    assert after[4]["posted"] == [OLD, OLD], after
+    assert after[6]["posted"] == [OLD, OLD], after
+    assert [step["posted"] for step in after[7:]] == [[OLD, OLD, OLD]] * 3, after
+
+
+def test_a_session_that_comes_back_with_a_redraw_is_posted_before_any_poll(tmp_path):
+    """The pins fetched for the redraw carry the levels, and a halted program is
+    polled no more, so the drawing itself has to state the bench (OH-499)."""
+    from webui import api
+    running = {OLD: api.pad_view(OLD, api.description_for(OLD), {"A0": "input"})}
+    after = run_page(tmp_path, [
+        ["pick", OLD], ["answer", OLD], ["poll", NEW_STATE, NEW],
+        ["pick", OLD], ["answer", OLD],
+    ], runs=OLD, running=running)
+    assert after[2]["posted"] == [OLD], after
+    assert after[-1] == {"canvas": OLD, "posted": [OLD, OLD]}, after
diff --git a/tests/webui/test_board3d.py b/tests/webui/test_board3d.py
index c6257ff5..50af7c82 100644
--- a/tests/webui/test_board3d.py
+++ b/tests/webui/test_board3d.py
@@ -3763,6 +3763,7 @@ const s = () => globalThis.__scene;
 export const mount = (...a) => s().mount(...a);
 export const showBoard = (...a) => s().showBoard(...a);
 export const setLevels = (...a) => s().setLevels(...a);
+export const sessionLeft = (...a) => s().sessionLeft(...a);
 export const refreshTheme = (...a) => s().refreshTheme(...a);
 export const connections = (...a) => s().connections(...a);
 export const parts = (...a) => s().parts(...a);
@@ -3881,7 +3882,7 @@ const calls = [];
 globalThis.__scene = {
   // `no_webgl` is a page whose renderer could not start (OH-298).
   mount() { if (given.no_webgl) throw new Error("no WebGL here"); },
-  showBoard() {}, setLevels() {}, refreshTheme() {},
+  showBoard() {}, setLevels() {}, sessionLeft() {}, refreshTheme() {},
   connections: () => wires, circuit: () => circuit, parts: () => bench,
   // The drive lands after `post_delay`, and what the board then reports is
   // `landing`: a refetch made before that sees the old state.
diff --git a/webui/static/board3d-panel.js b/webui/static/board3d-panel.js
index c8ed3eff..11645e49 100644
--- a/webui/static/board3d-panel.js
+++ b/webui/static/board3d-panel.js
@@ -569,6 +569,8 @@ async function levels() {
     renderTable(layout.pads);
     renderCount();
     if (scene) scene.setLevels(state.pins);
+  } else if (layout && scene && state.board !== layout.board) {
+    scene.sessionLeft();
   }
   // A load whose own state fetch failed never reached its `reload()`, and the
   // session runs the drawn board all the same (OH-487).
diff --git a/webui/static/board3d.js b/webui/static/board3d.js
index 7897eb47..645b651b 100644
--- a/webui/static/board3d.js
+++ b/webui/static/board3d.js
@@ -671,9 +671,13 @@ const view = {
   //: What the bench last ATTEMPTED to tell the board it drives, board, levels
   //: and volts as `postInputs` spells them, or null where nothing has been stated
   //: to this session -- the page's first, and after every `showBoard`
-  //: (OH-161). A refused post is still recorded here, so it is not retried
-  //: every poll; `refusal` is what says it was refused.
+  //: (OH-161) or `sessionLeft`. A refused post is still recorded here, so it is
+  //: not retried every poll; `refusal` is what says it was refused.
   posted: null,
+  //: Whether the session has moved to another board than the one drawn
+  //: (OH-499). The pads then keep levels it no longer has, so nothing solved
+  //: from them is posted. See `sessionLeft`.
+  away: false,
   //: The sentence for the last post the board refused or never received, or
   //: null once one is accepted. `circuit()` puts it in the bench note.
   refusal: null,
@@ -1292,6 +1296,7 @@ export function showBoard(layout, model = null) {
   // may have changed; `applyCircuit` below then states the bench once where
   // the drawn board is the running one.
   view.posted = null;
+  view.away = false;
   view.refusal = null;
   view.supply = supplyOf(layout);
   if (!layout || !layout.width || !layout.height) return;
@@ -2239,9 +2244,11 @@ function repaint(post) {
   post.material.color.copy(colour);
 }
 
-/** Recolour without rebuilding. `levels` is `{pinName: state}`. */
+/** Recolour without rebuilding. `levels` is `{pinName: state}`, read from a
+ *  session that runs the drawn board, so the bench may be posted again. */
 export function setLevels(levels) {
   if (!view.renderer || !levels) return;
+  view.away = false;
   for (const [pin, posts] of view.pads) {
     for (const post of posts) {
       post.userData.state = levels[pin] ?? "unknown";
@@ -2260,6 +2267,14 @@ export function setLevels(levels) {
   applyCircuit();
 }
 
+/** The session runs another board than the one drawn (OH-499). Nothing is
+ *  posted until `setLevels` or `showBoard`, and the bench is then stated
+ *  afresh: a session that comes back was loaded again and holds no drive. */
+export function sessionLeft() {
+  view.away = true;
+  view.posted = null;
+}
+
 /** Re-read the stylesheet. Called when the theme changes.
  *
  *  **The pads are repainted here and that is not an afterthought.** The first
@@ -3326,6 +3341,7 @@ export function whenPosted() {
  * the post, so the device is stated the moment a program gives a pad a state.
  */
 function postInputs(levels, volts = {}, devices = {}) {
+  if (view.away) return;
   const board = view.board?.userData.board;
   const stated = JSON.stringify([board,
     Object.entries(levels).filter(([, level]) => level !== "open").sort(),
```

**Note 2026-12-25:** Blocked, waiting only for OH-161 to give up webui/static/board3d.js; OH-487 has landed. The fix is finished and approved: branch `oh-499-owner`, commit 0343a039, also the patch above, which applies to master at 2d34abb8. Files: webui/static/board3d.js, webui/static/board3d-panel.js, tests/webui/test_bench_board_change.py, tests/webui/test_board3d.py. The steps are under "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/static/board3d.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
