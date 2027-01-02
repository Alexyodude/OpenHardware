---
id: OH-506
title: While the session runs another board the bench says nothing, and drawing a
  board the session has left still posts for it
status: blocked
priority: P2
owner: worker/oh-506
created: '2026-12-25'
---

Left over from OH-499, whose fix has the panel call sessionLeft() of webui/static/board3d.js once a state names another board than the drawn one. Both were found by that ticket's reviewer. (1) While the session is away the bench posts nothing and its note does not say so, so a wire drawn then looks as if it had been told to the board. (2) The page learns that the session left only from a state poll. When the session moves and the page draws its board again (reload()) before the next poll, the pins answer read_levels: false, yet showBoard calls clearBench, which still posts for the board that was left; the server refuses it with a 400 (OH-479). The reviewer stopped (2) in a copy with one line after layout = view; in webui/static/board3d-panel.js: if (scene && !view.read_levels) scene.sessionLeft(); that line needs a test in tests/webui/test_bench_board_change.py. Done when a test sees nothing posted for (2), and another sees the bench note say, while the session is away, that the board is not being told.

**Note 2026-12-25:** Waits for OH-499, whose fix it builds on, and for the files that one waits for: webui/static/board3d.js is OH-161's (in progress) and webui/static/board3d-panel.js is OH-487's, so the claim check refuses them in this ticket's touches. Add them with `tickets.py set OH-506 --touch` once OH-499 is done.

**Note 2026-12-25:** Skipped by batch OH-506..511. Both halves build on sessionLeft() from OH-499, which is not on master (checked at 6b16c2b2): OH-499 is blocked, its fix on local branch oh-499-owner, commit 0343a039, waiting for OH-161 to give up webui/static/board3d.js. Take this after OH-499 is done; files then: webui/static/board3d.js, webui/static/board3d-panel.js, tests/webui/test_bench_board_change.py.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. OH-499 is still blocked and webui/static/board3d.js is still OH-161's, so nothing but this ticket is claimed. The fix is being written and tested in a /tmp clone, on top of OH-499's commit 0343a039.

## Milestones

- [x] A test moves the session, draws the left board again before any poll, and sees nothing posted for it; it fails on OH-499's commit.
- [x] A test sees the bench note say, while the session is away, that the board is not being told, and stop saying it once the session is back; it fails on OH-499's commit.
- [x] tests/webui passes with the change, or fails only where its base does.
- [x] An opus reviewer who did not write the change approves it.
- [ ] The change is on origin/master.

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below, over OH-499's. OH-499 waits for OH-161 (in progress), which claims webui/static/board3d.js and tests/webui/test_bench_drive.py, so this ticket is `blocked` and claims nothing.

### What it does

- `showBoard` in webui/static/board3d.js reads `read_levels` from the pins fetched for the drawing, before `clearBoard` takes the old wires off and solves the bench. False means the session runs no program on this board, so nothing is posted for it. Before, that solve posted for the board that was left and the server refused it with a 400.
- `circuit()` also returns `away`, and the bench note leads with "No program is loaded on this board, so it is not being told what the bench drives." while that is so and at least one wire is drawn. What the note said before follows it.
- The line the reviewer of OH-499 tried, in the panel after `layout = view;`, was not used: `showBoard` set `away` back to false, so the note had nothing to go on after a redraw. A halted program is polled no more, so no later poll puts that right.
- tests/webui/test_bench_drive.py: one test's "running" board said `read_levels` false, which `/api/board/pins` never sends for a running board. It now says true.

### What was run

- **Four new tests** in tests/webui/test_bench_board_change.py. Three fail on OH-499's commit: the redraw before any poll, the note through a move and back, and the note on a board drawn without its session. The fourth passes before and after: picking another board while the session still runs the one being left still tells that one its wires came off.
- **Each line of the change is needed:** taking out or altering any one fails at least one test.
- **tests/webui** fails nothing its base does not. The one test it did break, in tests/webui/test_bench_drive.py, is the one named above.
- **In Chromium**, against a throwaway server with a wired Feather drawn, a second client loading the Uno and the Feather drawn again before a poll. Before: one post for the Feather, refused with a 400, and a wire drawn next left that refusal in the note. After: no post, and the note says that the board is not being told. Once the Feather was loaded again, one post (200) in both.
- The licence, delta, banned-symbol and board-claim checks pass. `tools/check_layering.py`, `check_board_contract.py` and `check_part_schemas.py` skip for want of a PICSimLab source checkout. Ruff and `tools/checkall.py` were not run.
- **Reviewed** by an opus reviewer who did not write it: fed93cb0 approved.

### What it does not cover

- After a move that no poll has seen, picking ANOTHER board still posts once for the board that was left, and the server refuses it. The page cannot tell that from the post that lets go of the pins of a board still running, which has to go out.
- A wire drawn between the move and the next poll is still posted and refused, as in OH-499. If a poll then sees the move, the note gives the new sentence and that old refusal after it, until a post is accepted.
- The sentence stays after the session comes back for as long as the page does not hear of it: while its clock is stopped and nothing redraws, or if the server cannot read the pins and answers `pins: null`. The board is not being told in either case, but "No program is loaded" is then wrong.

### Over the other waiting patches

- **OH-460, OH-475, OH-484, OH-486, OH-503, OH-509:** their branches merge cleanly with this one.
- **OH-471:** conflicts in webui/static/board3d.js, the panel and tests/webui/test_board3d.py, in the places where OH-499's commit alone does. OH-499's ticket gives the lines to keep.

### To land it

1. Check that OH-499 is done and that OH-161 no longer claims webui/static/board3d.js and tests/webui/test_bench_drive.py. Then `tickets.py set OH-506 --touch webui/static/board3d.js webui/static/board3d-panel.js tests/webui/test_bench_board_change.py tests/webui/test_bench_drive.py`.
2. Cherry-pick fed93cb0, the last commit of the local branch `oh-506-owner` (the commit under it is OH-499's, moved onto master), or take the patch out of this file and `git apply --3way` it.
3. Run tests/webui, then `python tools/checkall.py`.

## The patch

It goes on top of OH-499's.

```diff
diff --git a/tests/webui/test_bench_board_change.py b/tests/webui/test_bench_board_change.py
index 32f0859c..5e4deef0 100644
--- a/tests/webui/test_bench_board_change.py
+++ b/tests/webui/test_bench_board_change.py
@@ -62,7 +62,8 @@ export async function load(url, context, next) {
 #: and then waits, for a case that sets `holdModels`. `run` has the session run
 #: a board from then on, `waiting` records how many of a board's pins requests
 #: are unanswered, and `lose` has one of them fail. `wire` adds a resistor and
-#: wires it from the pad it names to GND.
+#: wires it from the pad it names to GND, `short` puts both wires on one
+#: lead, and `note` records the bench note.
 #: After each step `after` records the board on the canvas and the board of
 #: every drive posted so far.
 PROBE = r"""
@@ -117,7 +118,10 @@ globalThis.fetch = async (url, options = {}) => {
 const load = (name) => import(pathToFileURL(path.join(STATIC, name)).href);
 const THREE = await load("vendor/three.module.js");
 const { addPart, connect, __probe: { view, settled } } = await load("board3d.js");
-view.renderer = { capabilities: { getMaxAnisotropy: () => 1 } };
+// The panel redraws its bench on this canvas's `wires-changed`.
+const { addEventListener: _, ...rest } = element();
+const canvas = found["board-pins-canvas"] = Object.assign(new EventTarget(), rest);
+view.renderer = { capabilities: { getMaxAnisotropy: () => 1 }, domElement: canvas };
 view.scene = new THREE.Scene();
 view.camera = new THREE.PerspectiveCamera();
 view.controls = { target: new THREE.Vector3(), update() {} };
@@ -151,10 +155,12 @@ for (const [verb, what, board = runs] of given.steps) {
     state = { board, pins: what, devices: {} };
     await window.boardPins.levels(state.pins, state.devices);
   }
-  if (verb === "wire") {
+  if (verb === "wire" || verb === "short") {
     const part = await addPart("probe_resistor");
     connect(what, part, "lead A");
-    connect("GND", part, "lead B");
+    connect("GND", part, verb === "wire" ? "lead B" : "lead A");
+    // What the end of a drag tells the panel.
+    canvas.dispatchEvent(new Event("wires-changed"));
   }
   if (verb === "run") runs = what;
   if (verb === "lose") held[what].shift()(true);
@@ -162,6 +168,12 @@ for (const [verb, what, board = runs] of given.steps) {
     after.push(held[what].length);
     continue;
   }
+  if (verb === "note") {
+    // The panel redraws its bench a turn after a poll.
+    await new Promise((turn) => setTimeout(turn, 0));
+    after.push(document.getElementById("bench-note").textContent);
+    continue;
+  }
   await settled();
   after.push({ canvas: view.board?.userData.board ?? null, posted: [...posted] });
 }
@@ -361,3 +373,58 @@ def test_a_session_that_comes_back_with_a_redraw_is_posted_before_any_poll(tmp_p
     ], runs=OLD, running=running)
     assert after[2]["posted"] == [OLD], after
     assert after[-1] == {"canvas": OLD, "posted": [OLD, OLD]}, after
+
+
+def test_drawing_a_board_the_session_has_left_posts_nothing_for_it(tmp_path):
+    """No poll has said that the session moved, only the pins fetched for the
+    drawing: `read_levels` is false. Taking the old wires off solves the bench,
+    and that was posted for the board that was left (OH-506)."""
+    after = run_page(tmp_path, [
+        ["pick", OLD], ["answer", OLD], ["poll", {"A0": "input"}], ["wire", "A0"],
+        ["run", NEW], ["pick", OLD], ["answer", OLD], ["wire", "A0"],
+    ], runs=OLD)
+    assert after[3]["posted"] == [OLD, OLD], after
+    assert after[-1] == {"canvas": OLD, "posted": [OLD, OLD]}, after
+
+
+def test_picking_another_board_still_tells_the_running_one_its_wires_came_off(tmp_path):
+    """The session has not moved, only the reader has. The board being left
+    holds A0 low until it is told that the wire is gone (OH-506)."""
+    after = run_page(tmp_path, [
+        ["pick", OLD], ["answer", OLD], ["poll", {"A0": "input"}], ["wire", "A0"],
+        ["pick", NEW], ["answer", NEW],
+    ], runs=OLD)
+    assert after[3]["posted"] == [OLD, OLD], after
+    assert after[-1] == {"canvas": NEW, "posted": [OLD] * 3}, after
+
+
+UNTOLD = "No program is loaded on this board, so it is not being told what the bench drives. "
+
+
+def test_the_bench_note_says_when_the_board_is_not_being_told(tmp_path):
+    """While the session runs another board a wire looks as if the board had
+    been told of it, so the note says otherwise until the session is back
+    (OH-506). What the note said before still follows."""
+    poll = ["poll", {"A0": "input"}]
+    after = run_page(tmp_path, [
+        ["pick", OLD], ["answer", OLD], poll, ["wire", "A0"], ["note"],
+        ["poll", NEW_STATE, NEW], ["note"], poll, ["note"],
+    ], runs=OLD)
+    told, away, back = after[4], after[6], after[8]
+    assert told and UNTOLD not in told, after
+    assert (away, back) == (UNTOLD + told, told), after
+
+
+def test_the_bench_note_says_so_on_a_board_drawn_without_its_session(tmp_path):
+    """A halted program is polled no more, so no state comes to say the session
+    is elsewhere: the drawing has to (OH-506). Parts with no wire on them give
+    the board nothing to be told, and the note then says how to wire them."""
+    after = run_page(tmp_path, [
+        ["pick", OLD], ["answer", OLD], ["poll", {"A0": "input"}], ["wire", "A0"],
+        ["run", NEW], ["pick", OLD], ["answer", OLD], ["note"], ["wire", "A0"], ["note"],
+        ["short", "3.3V"], ["note"],
+    ], runs=OLD)
+    unwired, wired, short = after[7], after[9], after[11]
+    assert unwired.startswith("Drag from a pad to a terminal."), after
+    assert wired.startswith(UNTOLD), after
+    assert short.startswith(UNTOLD) and "wired to another supply" in short, after
diff --git a/tests/webui/test_bench_drive.py b/tests/webui/test_bench_drive.py
index 17d4b8c7..e878172b 100644
--- a/tests/webui/test_bench_drive.py
+++ b/tests/webui/test_bench_drive.py
@@ -413,11 +413,10 @@ def test_drawing_a_board_rearms_the_post_and_states_the_bench_once_where_it_runs
     only then -- the bench is stated once, and polls after it post nothing
     new. Drawn again, it is stated again. Where the drawn board is not
     running, its pads carry no level and nothing is posted."""
+    from webui import api
     idle = layout()
-    running = layout()
-    for pad in running["pads"]:
-        if pad["pin"] in ("D1", "D2"):
-            pad["state"] = "input"
+    running = api.pad_view(BOARD, api.description_for(BOARD),
+                           {"D1": "input", "D2": "input"})
     got = run_page(tmp_path, STEPS, {"layouts": [idle, running], "steps": [
         ["show", 1],                               # 1: drawn, running: stated
         ["levels", {"D1": "input", "D2": "input"}],
diff --git a/webui/static/board3d-panel.js b/webui/static/board3d-panel.js
index 11645e49..c0a6873a 100644
--- a/webui/static/board3d-panel.js
+++ b/webui/static/board3d-panel.js
@@ -905,6 +905,11 @@ function renderSummary() {
   const joined = scene.connections();
   const onBench = scene.parts();
   const solved = scene.circuit();
+  // A wire drawn while the session runs no program on this board looks like
+  // any other, and the board is not told of it (OH-506).
+  const untold = solved?.away && joined.length
+    ? "No program is loaded on this board, so it is not being told what the bench drives. "
+    : "";
   $(UNWIRE).disabled = joined.length === 0;
   if (!onBench.length) {
     $(BENCH_NOTE).textContent =
@@ -918,14 +923,14 @@ function renderSummary() {
   // a part with no published model, a short. A count is what to say when there
   // is nothing more interesting to say.
   if (solved?.note) {
-    $(BENCH_NOTE).textContent = solved.note;
+    $(BENCH_NOTE).textContent = untold + solved.note;
     return;
   }
   const loose = onBench.length - new Set(joined.map((w) => w.part)).size;
-  $(BENCH_NOTE).textContent = loose
+  $(BENCH_NOTE).textContent = untold + (loose
     ? `${loose} part${loose === 1 ? "" : "s"} not wired yet. Drag from a pad ` +
       `to a terminal.`
-    : "Every part is wired. Drag from another pad to wire another.";
+    : "Every part is wired. Drag from another pad to wire another.");
 }
 
 /** Wire up the bench controls. Called once, when this module loads. */
diff --git a/webui/static/board3d.js b/webui/static/board3d.js
index 645b651b..7a584eab 100644
--- a/webui/static/board3d.js
+++ b/webui/static/board3d.js
@@ -674,9 +674,10 @@ const view = {
   //: (OH-161) or `sessionLeft`. A refused post is still recorded here, so it is
   //: not retried every poll; `refusal` is what says it was refused.
   posted: null,
-  //: Whether the session has moved to another board than the one drawn
-  //: (OH-499). The pads then keep levels it no longer has, so nothing solved
-  //: from them is posted. See `sessionLeft`.
+  //: Whether the session runs no program on the drawn board: it has moved to
+  //: another (OH-499, `sessionLeft`), or never ran this one (OH-506,
+  //: `showBoard`). The pads may keep levels it no longer has, so nothing solved
+  //: from them is posted, and `circuit()` lets the bench note say so.
   away: false,
   //: The sentence for the last post the board refused or never received, or
   //: null once one is accepted. `circuit()` puts it in the bench note.
@@ -1289,6 +1290,12 @@ function releasePart(part) {
  */
 export function showBoard(layout, model = null) {
   if (!view.renderer) return;
+  // The session may have left since the last poll, and `clearBoard` solves the
+  // bench as it takes the wires off, so this is known before it runs (OH-506).
+  // No layout says nothing: the board being left may still run, and is told
+  // that its wires came off.
+  const away = layout?.read_levels === false;
+  view.away ||= away;
   clearBoard();
   // **Re-armed: whatever was posted before was posted to a session this
   // drawing may not be looking at** (OH-161's review). `reload` draws after
@@ -1296,7 +1303,7 @@ export function showBoard(layout, model = null) {
   // may have changed; `applyCircuit` below then states the bench once where
   // the drawn board is the running one.
   view.posted = null;
-  view.away = false;
+  view.away = away;
   view.refusal = null;
   view.supply = supplyOf(layout);
   if (!layout || !layout.width || !layout.height) return;
@@ -2881,11 +2888,12 @@ export function parts() {
  *
  *  **And what the board said back** (OH-161's review): a refused drive is
  *  the bench's to explain, and the note is the one sentence of it the page
- *  shows, so the refusal leads it until a post is accepted. */
+ *  shows, so the refusal leads it until a post is accepted. `away` is
+ *  whether the board is being told nothing at all (OH-506). */
 export function circuit() {
   if (!view.circuit) return null;
   const note = [view.refusal, view.circuit.note].filter(Boolean).join(" ");
-  return { ok: view.circuit.ok, note: note || null, supply: view.supply,
+  return { ok: view.circuit.ok, note: note || null, supply: view.supply, away: view.away,
            refused: view.refusal !== null && !view.unreached,
            unreached: view.refusal !== null && view.unreached };
 }
```

**Note 2026-12-25:** Blocked, waiting for OH-499 to land, which itself waits for OH-161 to give up webui/static/board3d.js; OH-161 also holds tests/webui/test_bench_drive.py. The fix is finished and approved: branch `oh-506-owner`, commit fed93cb0, also the patch above, which applies after OH-499's to master at fa93dc43. Files: webui/static/board3d.js, webui/static/board3d-panel.js, tests/webui/test_bench_board_change.py, tests/webui/test_bench_drive.py. The steps are under "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-499 to be done, OH-161 to stop claiming webui/static/board3d.js, OH-161 to stop claiming tests/webui/test_bench_drive.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
