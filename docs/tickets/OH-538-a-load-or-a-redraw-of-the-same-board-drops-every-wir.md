---
id: OH-538
title: A load or a redraw of the same board drops every wire on the page's bench
status: blocked
priority: P2
owner: worker/oh-538
created: '2026-12-25'
---

Found reviewing OH-512. showBoard in webui/static/board3d.js calls clearBoard on every draw, and clearBoard calls clearBench, which drops every wire because a wire names a pad on the board that goes. board3d-panel.js draws again after every load and every pick, so loading a sketch onto the board already shown drops the wires a person made on it. The new session is then told of the bench without them, and told twice: once from clearBench and once after view.posted is re-armed. The reviewer ran this under node; the call chain was read again. To change: keep the wires when the board drawn again is the same one with the same pads. Done when a test wires a part, reloads the running board and still sees the wire, and its pin in what is posted. It needs webui/static/board3d.js, which OH-161 claims.

**Note 2026-12-25:** Skipped by the OH-530 batch, not started: the fix is in webui/static/board3d.js (showBoard, clearBoard, clearBench), which OH-161 holds and is in progress. Take it once OH-161 is done. Restoring the wires from board3d-panel.js alone was looked at and left: connect() takes a pad by name, so it would lose the pad a person picked and every part-to-part wire, and clearBench would still post the empty bench first.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/board3d.js is still OH-161's (in progress), and webui/static/board3d-panel.js and tests/webui/test_bench_board_change.py are OH-556's, so nothing but this ticket is claimed. The fix is being written and tested in a /tmp clone; its tests go in a new file, tests/webui/test_bench_redraw.py.

## Milestones

- [x] A test wires a part, reloads the running board, and sees the same wires, with the wired pin in the one statement posted after the reload; it fails on the code before the change.
- [x] A test wires the second pad of a name that several pads share, and a lead of one part to a lead of another, and sees both kept on those same ends after a redraw; it fails on the code before the change.
- [x] A test draws another board, and the same board with other pads, and sees every wire dropped, as before the change.
- [x] tests/webui passes with the change, or fails only where its base does.
- [x] A reviewer who did not write the change approves it.
- [ ] The change is on origin/master.

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below. It waits for OH-161 (in progress), which claims webui/static/board3d.js, so this ticket is `blocked` and claims nothing.

### What it does

- `showBoard` in webui/static/board3d.js compares the board it is given with the one drawn: its name, its size, and each pad that has a place on it (pin, place and group, in order). Where they match, every wire stays and is moved to the new drawing of the same pad. Where they do not, every wire goes, as before.
- A wire is moved by the pad's place in the list and not by its name, since an Uno has several pads called GND. A wire from one part to another starts on no pad and is left alone. So is a lead still being pulled when the board is drawn again.
- Pins with no place are left out of the comparison: `/api/board/pins` lists them (`LED`, for one) only while a program runs, so comparing them would drop the wires on the very load this ticket is about.
- `clearBoard` no longer drops the wires. `showBoard` does it where the board is another one, and `dispose`, its other caller, already did it for itself.

### What was run

- **Four new tests** in tests/webui/test_bench_redraw.py. Two fail without the change: the reload, with the wired pin in the one statement posted after it, and the second GND pad with a part-to-part wire. The other two hold before and after: every board's placed pads are the same idle and running, and another board or other pads drop every wire.
- **Each part of the change is needed:** taking out or altering any one of thirteen fails at least one test.
- **tests/webui** fails nothing its base does not, on master at 9906ab4e.
- **In Chromium**, against a throwaway server: a resistor wired from GND to D1 of a XIAO ESP32-C3, then a sketch loaded onto the same board. Before: no wire is left, and the one post says D1 is open. After: both wires are left, and the one post says D1 is low at 0 V. An Uno keeps its wires too. Picking another board drops them in both.
- **`tools/checkall.py`** passes on the same base, before two last edits that only trimmed a test and corrected a docstring. Its layering, board contract and part schema rows are SKIPPED on this machine, which has no PICSimLab source.
- **An opus architect who did not write the change approved it.** One clause they asked for was then added to a docstring. They also drew real vendor meshes under settled wires on an Uno and a XIAO-ESP32-S3-DIP: no wire ended worse than it began.

### What it does not cover

- An Uno still posts nothing for a wired input, before or after: no input thresholds are recorded for it, so the bench does not decide a level. An RP2040 board posts nothing either, having no electrical model.
- **What a reader sees:** a kept wire drops onto the bare slab and settles again while the board's mesh reloads. Returning early from `showBoard` for the same board would avoid that, and would also stop a failed mesh fetch from being tried again, so it was not done.
- Two comments go out of date and are in OH-556's files: in webui/static/board3d-panel.js, near "had the next poll draw the board again, which drops the bench's wires (OH-541)", and a docstring to the same effect in tests/webui/test_bench_board_change.py. A redraw of the same board no longer drops them.

### Over the other waiting patches

A merge was tried with every local branch that changes webui/static/board3d.js. Only OH-506's gains a conflict there. The changed tests of oh-506-owner, oh-475-owner and oh-471-owner were run with this fix merged in, and three of them count on a redraw dropping the wires:

- **OH-506:** in `showBoard`, keep both blocks, its `away` lines first, then this one's from `const outline` to `clearBench()`, then `clearBoard()`. Its comment should then name `clearBench` and not `clearBoard`. In its `test_the_bench_note_says_so_on_a_board_drawn_without_its_session` a pick of the same board no longer clears the note, so add `["pick", NEW], ["answer", NEW],` after `["run", NEW]` and read the later notes at 9, 11 and 13.
- **OH-475, OH-484, OH-507:** merge cleanly. `test_a_wire_dropped_from_under_the_pointer_gives_the_camera_back` draws the same board to have the wire dropped. Have it draw another: `page.showBoard({ ...given.layout, board: "another board" }, null)`.
- **OH-471 and the branches over it:** no new conflict. `test_a_pull_up_reaches_the_solve_from_the_drawing_and_from_the_poll` wires the board again after `["show", 1]`. Drop those two connects and expect the posts `both, held, both, held`, after `[1, 1, 1, 1, 2, 3, 4]`, checking posts 1 and 3.
- **OH-444, OH-459, OH-460, OH-499:** no new conflict. OH-460's changed tests fail the same one test with this fix and without it.
- **OH-304** also changes `showBoard` and `loadModel`, and its ticket holds no patch to try.

### To land it

1. Check that OH-161 no longer claims webui/static/board3d.js. Then `tickets.py set OH-538 --touch webui/static/board3d.js tests/webui/test_bench_redraw.py tests/webui/test_wires.py`.
2. Cherry-pick 2d9fde43, the last commit of the local branch `oh-538-owner`, or take the patch out of this file and `git apply --3way` it.
3. Correct the two out-of-date comments named above if OH-556 no longer claims their files.
4. Run tests/webui, then `python tools/checkall.py`. If one of the patches above has landed first, change its test as said there.

## The patch

```diff
diff --git a/tests/webui/test_bench_redraw.py b/tests/webui/test_bench_redraw.py
new file mode 100644
index 00000000..3482349f
--- /dev/null
+++ b/tests/webui/test_bench_redraw.py
@@ -0,0 +1,169 @@
+# OpenHardware — a bench stays wired when the board under it is drawn again.
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# ## Why these tests run the page
+#
+# `board3d-panel.js` draws the board again after every load and every pick, so
+# loading a sketch onto the board already shown used to drop every wire on it
+# (OH-538). Whether a wire survives is a question about `showBoard`'s own
+# objects -- which pad mesh a wire holds, and what the solver is then handed --
+# so these run `webui/static/board3d.js` under node through
+# `test_bench_drive.py`'s harness.
+
+import copy
+
+from tests.webui import test_bench_drive as drive
+from webui import api
+
+BOARD = drive.BOARD
+
+#: Draws `given.layouts[0]`, puts two resistors on the bench, and wires D1 to
+#: GND through the first with a lead of the second on its far end. Each test
+#: adds its own steps, then prints `state()`. `ends` says for each wire, in
+#: order, what its `post` is: a part's terminal, or the place in the drawn
+#: board's own list of pads, which is null for a pad of a board that has gone.
+BENCH = r"""
+const posted = [];
+api = async (url, options) => {
+  posted.push(JSON.parse(options.body));
+  return { ok: true, json: async () => ({}) };
+};
+const drawnPads = () => [...view.pads.values()].flat();
+const onBoard = (post) => {
+  for (let at = post; at; at = at.parent) if (at === view.scene) return true;
+  return false;
+};
+const endOf = ({ post }) => post.userData.terminal
+  ? { part: view.parts.indexOf(post.userData.part), terminal: post.userData.terminal }
+  : { pin: post.userData.pin,
+      place: onBoard(post) && drawnPads().includes(post) ? drawnPads().indexOf(post) : null };
+const state = () => ({
+  ids: view.wires.map((wire) => wire.id), ends: view.wires.map(endOf),
+  leads: view.wires.map((wire) => wire.terminal?.name ?? null),
+  drawn: view.wires.filter((wire) => wire.mesh.parent === view.bench).length,
+  meshes: view.bench.children.filter((child) => child.isMesh).length,
+  dragging: view.dragging ? view.wires.indexOf(view.dragging) : null,
+  parts: view.parts.length, connections: page.connections() });
+page.showBoard(given.layouts[0], null);
+const one = await page.addPart("probe_resistor");
+const two = await page.addPart("probe_resistor");
+const signal = page.connect("D1", one, "lead A");
+const ground = page.connect("GND", one, "lead B");
+const spare = page.connect("D2", two, "lead B");
+await settled();
+"""
+
+
+def running(board: str, *pins: str) -> dict:
+    """`board` as it is sent while a program runs with `pins` as inputs. Its
+    LED, on no pad, is then listed with no place."""
+    drawn = api.pad_view(board, api.description_for(board),
+                         {**dict.fromkeys(pins, "input"), "LED": "low"})
+    assert drawn["pads"][-1]["pin"] == "LED" and drawn["pads"][-1]["x"] is None
+    return drawn
+
+
+def test_a_reload_of_the_board_shown_keeps_its_wires_and_states_them_once(tmp_path):
+    """**The ticket's own case.** D1 is wired to GND through a resistor on a
+    board nothing runs on, and a sketch is loaded: the panel draws the same
+    board, now running. The three wires are the same wires on the new board's
+    pads, and the new session is told once, with D1 held low."""
+    got = drive.run_page(tmp_path, BENCH + r"""
+    const before = state();
+    page.showBoard(given.layouts[1], null);
+    await settled();
+    console.log(JSON.stringify({ before, after: state(), posted }));
+    """, {"layouts": [drive.layout(), running(BOARD, "D1", "D2")]})
+    assert len(got["before"]["ids"]) == 3, got["before"]
+    assert got["after"] == got["before"]
+    assert all(end["place"] is not None for end in got["after"]["ends"]), got["after"]
+    assert got["posted"] == [{"board": BOARD, "levels": {"D1": "low", "D2": "open"},
+                              "volts": {"D1": 0}, "devices": {}}], got["posted"]
+
+
+def test_a_wire_stays_on_the_pad_it_was_pulled_from_and_not_on_its_name(tmp_path):
+    """Several of an Uno's pads are called GND, and a wire can run from one
+    part to another and start on no pad at all. Each keeps the end it had,
+    and so does a lead still being pulled."""
+    got = drive.run_page(tmp_path, BENCH.replace('"D1"', '"11"').replace('"D2"', '"12"') + r"""
+    const grounds = view.pads.get("GND");
+    ground.post = grounds[1];
+    spare.post = one.userData.terminals.get("lead B");
+    spare.pin = undefined;
+    // A pull in progress, as `onPointerDown` leaves one.
+    signal.terminal = null;
+    view.dragging = signal;
+    const before = state();
+    page.showBoard(given.layouts[1], null);
+    await settled();
+    console.log(JSON.stringify({ before, after: state(),
+      second: view.pads.get("GND").indexOf(view.wires[1]?.post) }));
+    """, {"layouts": [drive.layout("Arduino Uno"), running("Arduino Uno", "11", "12")]})
+    assert got["second"] == 1, got["second"]
+    assert got["after"] == got["before"]
+    assert got["after"]["ends"][2] == {"part": 0, "terminal": "lead B"}, got["after"]
+    assert got["after"]["dragging"] == 0, got["after"]
+
+
+def test_every_board_with_a_pad_map_is_the_same_board_when_it_runs():
+    """What `showBoard` compares is each placed pad's name, place and group.
+    A board whose description moved or renamed one once a program ran would
+    lose its wires on the first load, so no board may."""
+    seen = 0
+    for path in sorted((drive.REPO / "webui" / "boards").glob("*.json")):
+        board = path.stem
+        views = [api.pad_view(board, api.description_for(board), live)
+                 for live in (None, {"LED": "low"})]
+        if not views[0].get("pads"):
+            continue
+        idle, ran = ([(pad["pin"], pad["x"], pad["y"], pad["group"])
+                      for pad in view["pads"] if pad["x"] is not None]
+                     for view in views)
+        assert idle == ran, board
+        seen += 1
+    assert seen, "no board has a pad map to compare"
+
+
+def test_another_board_or_other_pads_drop_every_wire(tmp_path):
+    """A wire names a pad, so it goes with the board that had it: when another
+    board is drawn, and when one comes back with anything `outlineOf` compares
+    changed. The parts stay on the bench."""
+    same = drive.layout()
+
+    def but(pad: dict | None = None, **board) -> dict:
+        other = {**copy.deepcopy(same), **board}
+        other["pads"][0].update(pad or {})
+        return other
+
+    first = same["pads"][0]
+    others = {
+        "another board": drive.layout("XIAO-ESP32-C6-DIP"),
+        "another name for the same pads": but(board="XIAO-ESP32-C3-OTHER"),
+        "wider": but(width=same["width"] + 1),
+        "deeper": but(height=same["height"] + 1),
+        "a pad moved across": but({"x": first["x"] + 1}),
+        "a pad moved along": but({"y": first["y"] + 1}),
+        "a pad renamed": but({"pin": "D99"}),
+        "a pad in another group": but({"group": "elsewhere"}),
+        "a pad gone": {**same, "pads": same["pads"][:-1]},
+    }
+    got = drive.run_page(tmp_path, BENCH + r"""
+    const after = [];
+    for (const other of given.layouts.slice(1)) {
+      page.showBoard(given.layouts[0], null);
+      page.connect("D1", one, "lead A");
+      page.connect("GND", one, "lead B");
+      const wired = view.wires.length;
+      page.showBoard(other, null);
+      after.push({ wired, ...state() });
+    }
+    await settled();
+    console.log(JSON.stringify(after));
+    """, {"layouts": [same, *others.values()]})
+    assert len(got) == len(others)
+    for change, after in zip(others, got):
+        assert after["wired"] >= 2, (change, after)
+        assert (after["ids"], after["meshes"], after["connections"]) == ([], 0, []), (change, after)
+        assert after["parts"] == 2, (change, after)
diff --git a/tests/webui/test_wires.py b/tests/webui/test_wires.py
index 9648fb36..886d89d6 100644
--- a/tests/webui/test_wires.py
+++ b/tests/webui/test_wires.py
@@ -1895,13 +1895,15 @@ def test_a_settled_lead_takes_the_shape_its_two_ends_give_it(tmp_path):
     model was still in flight jumps 4.44 -- six times what a part lifts a lead
     in the fixture below. `carvePins` then swaps that wire's `post` to the
     carved pin, which sits at the model's own millimetre position. Both fire
-    once per board load, for a wire made during the fetch, which is OH-129's
-    case and is tested at `test_board3d.py`'s own OH-129 test.
+    once each time a board is drawn: for a wire made during the fetch, which is
+    OH-129's case and is tested at `test_board3d.py`'s own OH-129 test, and for
+    one kept from the drawing before (OH-538), whose end `showBoard` has first
+    put back on the bare slab's pad.
 
     **That is where a bend memory would have had its best case, and it is
     still not one.** Retention on the pad raise reaches 0.209 units at a rate
     of 0.01, twenty times the 0.0106 the decline rests on. But a lead cannot
-    be dragged into that shape on purpose, it happens once and never again,
+    be dragged into that shape on purpose, it happens only as a board is drawn,
     and what would be remembered is the bend a pad had before it moved to
     where it belongs. A shape nobody asked for, kept from a position that no
     longer exists, is a defect rather than the feature step 3 wanted.
diff --git a/webui/static/board3d.js b/webui/static/board3d.js
index 7897eb47..aa6ba037 100644
--- a/webui/static/board3d.js
+++ b/webui/static/board3d.js
@@ -1274,6 +1274,15 @@ function releasePart(part) {
   });
 }
 
+/** What has to match for a wire to stay on its pad when a board is drawn again:
+ *  the board, its size, and each pad with a place on it, in order. A pin with
+ *  no place is listed only while a program runs, and no wire can start there. */
+function outlineOf(layout) {
+  return JSON.stringify([layout?.board, layout?.width, layout?.height,
+    layout?.pads?.filter(({ x, y }) => x !== null && y !== null)
+      .map(({ pin, x, y, group }) => [pin, x, y, group])]);
+}
+
 /**
  * Draw a board.
  *
@@ -1285,6 +1294,13 @@ function releasePart(part) {
  */
 export function showBoard(layout, model = null) {
   if (!view.renderer) return;
+  // **The same board drawn again keeps its wires** (OH-538): a load or a pick
+  // redraws it, and each wire is moved to the same pad below. On any other
+  // board the wires go, because each one names a pad on the one that went. The
+  // parts stay: they are on the bench, not on the board.
+  const outline = outlineOf(layout);
+  const before = view.board?.userData.outline === outline ? padMeshes() : null;
+  if (!before && view.bench) clearBench();
   clearBoard();
   // **Re-armed: whatever was posted before was posted to a session this
   // drawing may not be looking at** (OH-161's review). `reload` draws after
@@ -1318,6 +1334,7 @@ export function showBoard(layout, model = null) {
   // Which board this group is, so a mesh that arrives after the reader has
   // picked a different one is dropped rather than drawn on the wrong pads.
   view.board.userData.board = layout.board;
+  view.board.userData.outline = outline;
   view.board.add(slab);
 
   // A wire outline in the accent colour, so the courtyard reads as an edge
@@ -1384,6 +1401,12 @@ export function showBoard(layout, model = null) {
     view.board.add(post);
     addPad(pad.pin, post);
   }
+  if (before) {
+    // By place in the list and not by name, which several pads can share. A
+    // wire that starts on a part is in neither list and is left as it is.
+    const after = padMeshes();
+    for (const wire of view.wires) wire.post = after[before.indexOf(wire.post)] ?? wire.post;
+  }
   markPads(layout);
 
   view.scene.add(view.board);
@@ -1400,8 +1423,8 @@ export function showBoard(layout, model = null) {
                 max: [width / 2, BOARD_THICKNESS / 2, depth / 2] };
   refreshColliders();
   frameScene();
-  // The bench against this board's pads and supply, which `clearBoard`
-  // solved against the last board's: and, where this board is the one
+  // The bench against this board's pads and supply, which was last solved
+  // against the board that went: and, where this board is the one
   // running, its pads carry levels and the re-armed post states the bench.
   applyCircuit();
 
@@ -2295,9 +2318,6 @@ export function refreshTheme() {
 
 function clearBoard() {
   dehover();
-  // The wires go with the board, because each one names a pad on it. The
-  // parts stay: they are on the bench, not on the board.
-  if (view.bench) clearBench();
   if (!view.board) return;
   view.board.traverse((object) => {
     if (object.isMesh || object.isLineSegments) release(object);
@@ -3363,9 +3383,9 @@ function postInputs(levels, volts = {}, devices = {}) {
 /**
  * Drop every wire, and every part if asked.
  *
- * A board change drops the wires and keeps the parts: a wire names a pad on
- * the board that has just gone, and a part is on the bench beside it and is
- * nobody's but the reader's.
+ * A change to another board drops the wires and keeps the parts: a wire names a
+ * pad on the board that has just gone, and a part is on the bench beside it and
+ * is nobody's but the reader's.
  */
 export function clearBench({ parts: alsoParts = false } = {}) {
   for (const wire of [...view.wires]) discardWire(wire);
```

**Note 2026-12-25:** Blocked, waiting for OH-161 to give up webui/static/board3d.js. The fix is finished and approved: local branch `oh-538-owner`, commit 2d9fde43, also the patch above, which applies to master at fceb86f9. Files: webui/static/board3d.js, tests/webui/test_bench_redraw.py (new), tests/webui/test_wires.py (a docstring). OH-506, OH-475 and OH-471 each need a small edit beside this one, given under "Over the other waiting patches". The steps are under "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/static/board3d.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
