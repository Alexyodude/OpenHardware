---
id: OH-475
title: Clearing the page's bench while a wire is being drawn leaves the board unable
  to turn
status: blocked
priority: P2
owner: worker/oh-475
created: '2026-12-24'
---

Found in OH-460. A press on a pad sets `view.controls.enabled = false` and captures the pointer, and `onPointerUp` gives both back. `clearBench` in webui/static/board3d.js sets `view.dragging = null` without doing either, so when the bench is cleared in the middle of a drag, `onPointerUp` returns early and the picture can no longer be turned. It does so before OH-460's patch as well. That patch gives the same two back for a held button, in `letGo`. Done when a test in tests/webui/test_bench_drive.py clears the bench in the middle of a drag and finds the controls enabled and the pointer released, and it fails on the code before. Files it needs: webui/static/board3d.js and tests/webui/test_bench_drive.py. OH-161 claims them now, so touches is empty and this waits for it.

**Note 2026-12-24:** Skipped by batch-oh-472 and set open at P2. It needs webui/static/board3d.js and tests/webui/test_bench_drive.py, which OH-161 (in progress) still claims on origin/master. Nothing was changed. Take it once OH-161 gives those files up.

**Note 2026-12-24:** Taken. webui/static/board3d.js and tests/webui/test_bench_drive.py are still OH-161's (in-progress, held by no session here), and OH-479 claims webui/static/board3d-panel.js, so nothing is claimed. The fix is built and tested in a copy outside the repository and kept here as a patch.

## Milestones

- [x] A test in tests/webui/test_bench_drive.py presses a pad, clears the bench in the middle of the drag, and finds the controls enabled and the pointer released; it fails on master's board3d.js
- [x] A drag that ends by itself, on a terminal or in mid-air, still gives both back once, and a clear with no drag running releases nothing
- [x] In Chromium, a board whose bench was cleared in the middle of a drag turns again, and does not turn before the change
- [x] tests/webui passes with the change, or fails only where master does
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it

## Where it stands, 2026-12-24

**The fix is written, reviewed and tested, and it is not on master.** It is the patch below, and this ticket is `blocked`: OH-161 claims webui/static/board3d.js and tests/webui/test_bench_drive.py.

### What it does

- A new `endDrag` gives back what the press took, the camera and the pointer, and clears `view.dragging`. `discardWire` calls it when the wire it drops is the one being drawn. Clearing the bench, drawing another board, unwiring and removing the part the wire began on all go through there.
- A wire that lands on a terminal ends its drag by the same function.
- The wire remembers which pointer drew it, since `clearBench` has no event to read that from.
- `test_the_drag_in_progress_does_not_survive_a_cleared_bench` in tests/webui/test_board3d.py is deleted. It looked for the text `view.dragging = null` inside `clearBench`, which has moved. The new test runs the page and checks that the drag is gone.

### What was run

- **The three new tests:** with master's board3d.js the one that clears the bench fails, with the camera disabled and pointer 7 still held. The one for a drag that ends by itself passes there too, as it should. The one that takes another wire off in the middle of a drag also passes on master, and fails if `discardWire` ends the drag for any wire.
- **Chromium:** press on a pad, then clear the bench or draw another board, then let go and drag beside the board. Before the change the picture does not turn either way, and with it the picture turns both ways. No page errors.
- **All of `tools/checkall.py`,** the suites included, on master at 1ac68c8a with the patch and the cores built: nothing fails. Three rows skip for want of a PICSimLab source checkout.
- **The patch taken out of this file** applies to that master, and test_bench_drive.py and test_board3d.py pass from it: 141 pass, 8 skip.
- **Over the waiting patches**, each with its own cores, running test_bench_drive.py and test_board3d.py:
  - `oh-444-owner` and `oh-459-owner`: applies cleanly, nothing fails.
  - `oh-460-owner`: one conflict, the `pointer:` line of `HOOKS` in test_bench_drive.py. Keep OH-460's line. Nothing fails then.
  - `oh-471-owner`: the same conflict and the same answer. `test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it` fails there, and it fails without this patch as well.
- **An opus review approved it** and found the missing test for taking another wire off, which was then added.
- Found on the way: a second press on a pad during a drag leaves the first wire on the bench. It was so before this change, and has its own ticket.

### To land it

1. Check that OH-161 no longer claims the two files, then `tickets.py set OH-475 --touch webui/static/board3d.js tests/webui/test_bench_drive.py tests/webui/test_board3d.py`.
2. Take the patch out of this file and `git apply --3way` it, or cherry-pick the local branch `oh-475-owner`. It can go before or after the other waiting patches.
3. Run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_bench_drive.py b/tests/webui/test_bench_drive.py
index 17d4b8c7..f001ffcf 100644
--- a/tests/webui/test_bench_drive.py
+++ b/tests/webui/test_bench_drive.py
@@ -15,7 +15,8 @@
 # `addPart`, `connect`, `disconnect` and `setLevels`, through hooks that
 # resolve the page's import map, the way OH-215's tests in `test_board3d.py`
 # and OH-227's in `test_board_led.py` do. The file on disk is not touched: the
-# hooks append one line naming `view` and the chain of posts.
+# hooks append one line naming `view`, the chain of posts and the two pointer
+# handlers a drag is made of.
 #
 # The part is a resistor GLB written here, carrying the electrical model
 # `tools/import_3d_model.py`'s `RESISTOR_ELECTRICAL` gives the real one (the
@@ -40,8 +41,9 @@ REPO = pathlib.Path(__file__).resolve().parents[2]
 STATIC = REPO / "webui" / "static"
 BOARD = "XIAO-ESP32-C3-DIP"
 
-#: Node module hooks: the page's import map, and the probe's handle on `view`
-#: and on the chain of drives in flight, appended to board3d.js as it loads.
+#: Node module hooks: the page's import map, and the probe's handle on `view`,
+#: on the chain of drives in flight and on the pointer handlers, appended to
+#: board3d.js as it loads.
 #: `typeof` so that a page with no such chain loads and is seen to post
 #: nothing, rather than failing to load at all.
 HOOKS = r"""
@@ -69,7 +71,8 @@ export async function load(url, context, next) {
     ? result.source : new TextDecoder().decode(result.source);
   return { ...result, format: "module", shortCircuit: true,
            source: text + "\nexport const __probe = { view, settled: () => " +
-                   "(typeof posting === 'undefined' ? Promise.resolve() : posting) };\n" };
+                   "(typeof posting === 'undefined' ? Promise.resolve() : posting), " +
+                   "pointer: { down: onPointerDown, up: onPointerUp } };\n" };
 }
 """
 
@@ -679,6 +682,109 @@ def test_two_terminals_a_pitch_apart_have_targets_that_do_not_overlap(tmp_path):
     assert got["resistor"]["radius"] == 0.55, got["resistor"]
 
 
+#: A press on D1's pad, `given.then`, and what the press took: whether the
+#: camera turns, which pointers the canvas still holds, and the wires left.
+#: `up` lets go in mid-air and `land` on the resistor's lead A.
+DRAG = r"""
+api = async () => ({ ok: true, json: async () => ({}) });
+page.showBoard(given.layout, null);
+await page.addPart("probe_resistor");
+const { pointer } = page.__probe;
+const held = new Set();
+const calls = [];
+const canvas = new EventTarget();
+canvas.style = {};
+canvas.getBoundingClientRect = () => ({ left: 0, top: 0, width: 800, height: 600 });
+canvas.setPointerCapture = (id) => { held.add(id); calls.push(["take", id]); };
+canvas.releasePointerCapture = (id) => { held.delete(id); calls.push(["give", id]); };
+view.renderer.domElement = canvas;
+view.controls.enabled = true;
+// Straight above `object`, so nothing stands between it and the pointer.
+const over = (object) => {
+  view.scene.updateMatrixWorld(true);
+  const at = object.getWorldPosition(new THREE.Vector3());
+  view.camera.position.copy(at).add(new THREE.Vector3(0, 20, 0.01));
+  view.camera.lookAt(at);
+  view.camera.updateMatrixWorld(true);
+};
+const event = (clientX) => ({ button: 0, pointerId: 7, clientX, clientY: 300,
+                              stopPropagation() {}, preventDefault() {} });
+const seen = () => ({ turns: view.controls.enabled, held: [...held],
+                      dragging: view.dragging !== null, wires: view.wires.length });
+let other = null;
+const steps = {
+  wire: () => { other = page.connect("GND", view.parts[0], "lead B"); },
+  unwire: () => page.disconnect(other.id),
+  clear: () => page.clearBench(),
+  show: () => page.showBoard(given.layout, null),
+  remove: () => page.removePart(0),
+  up: () => pointer.up(event(0)),
+  land: () => {
+    over(view.parts[0].userData.terminals.get("lead A"));
+    pointer.up(event(400));
+  },
+  press: () => {
+    over(given.from === "part" ? view.parts[0].userData.terminals.get("lead A")
+                               : view.pads.get("D1")[0]);
+    pointer.down(event(400));
+  },
+};
+const after = [];
+for (const step of given.steps) {
+  steps[step]();
+  after.push(seen());
+}
+console.log(JSON.stringify({ after, calls, joined: page.connections().length }));
+"""
+
+#: What `DRAG` sees while a wire is being drawn, and once nothing is.
+DRAWING = {"turns": False, "held": [7], "dragging": True, "wires": 1}
+IDLE = {"turns": True, "held": [], "dragging": False, "wires": 0}
+
+
+def test_a_wire_dropped_from_under_the_pointer_gives_the_camera_back(tmp_path):
+    """**A press on a pad stops the camera and captures the pointer**, and only
+    the pointerup gave them back (OH-475). Clearing the bench or drawing
+    another board left it no drag to end, and the board could not be turned
+    again. Those two and removing the part the wire began on each drop the
+    wire, and each gives both back once. The drag goes with the wire (OH-133),
+    so the late pointerup does nothing, and the next press draws one as the
+    first did."""
+    for ending, start in (("clear", "pad"), ("show", "pad"), ("remove", "part")):
+        directory = tmp_path / ending
+        directory.mkdir()
+        steps = ["press", ending, "up"] + ["press"] * (ending != "remove")
+        got = run_page(directory, DRAG, {"layout": layout(), "from": start,
+                                         "steps": steps})
+        assert got["after"] == [DRAWING, IDLE, IDLE, DRAWING][:len(steps)], (ending, got)
+        assert got["calls"][:3] == [["take", 7], ["give", 7], ["take", 7]][:len(steps) - 1], (
+            ending, got)
+
+
+def test_a_drag_that_ends_by_itself_gives_the_camera_back_once(tmp_path):
+    """In mid-air the wire is dropped and on a terminal it stays, and either
+    way the pointer is released once. A clear with no wire being drawn has
+    nothing to release."""
+    for ending, left in (("up", 0), ("land", 1)):
+        directory = tmp_path / ending
+        directory.mkdir()
+        got = run_page(directory, DRAG, {"layout": layout(),
+                                         "steps": ["press", ending, "clear"]})
+        assert got["after"] == [DRAWING, {**IDLE, "wires": left}, IDLE], (ending, got)
+        assert got["calls"] == [["take", 7], ["give", 7]], (ending, got)
+
+
+def test_taking_another_wire_off_leaves_the_drag_running(tmp_path):
+    """Only the wire being drawn ends the drag. Ending it for any other would
+    leave the drawn one on the bench, joined to nothing."""
+    got = run_page(tmp_path, DRAG, {"layout": layout(),
+                                    "steps": ["wire", "press", "unwire", "land"]})
+    assert got["after"] == [{**IDLE, "wires": 1}, {**DRAWING, "wires": 2}, DRAWING,
+                            {**IDLE, "wires": 1}], got
+    assert got["calls"] == [["take", 7], ["give", 7]], got
+    assert got["joined"] == 1, got
+
+
 def test_a_part_whose_terminals_are_at_one_point_is_refused_naming_them(tmp_path):
     """Two terminals at one point would get a target of radius zero and no
     target at all, silently. The part is refused, by the names of the two and
diff --git a/tests/webui/test_board3d.py b/tests/webui/test_board3d.py
index 85cdc771..f5201abc 100644
--- a/tests/webui/test_board3d.py
+++ b/tests/webui/test_board3d.py
@@ -2491,19 +2491,6 @@ def test_a_wires_colour_is_keyed_off_its_id_and_not_the_live_count():
     )
 
 
-def test_the_drag_in_progress_does_not_survive_a_cleared_bench():
-    """A pointer held across a board change kept writing to a wire whose
-    mesh `clearBench` had just released, and the pointerup discarded it a
-    second time (OH-133). The drag is one of the bench's wires, so it dies
-    with them."""
-    source = RENDERER.read_text(encoding="utf-8")
-    body = source.split("export function clearBench(", 1)[1].split("\n}", 1)[0]
-    code = stripped(body)
-    assert "view.dragging = null" in code, (
-        "the drag survives clearBench and writes to a released wire"
-    )
-
-
 def test_removing_a_part_releases_only_what_is_the_parts_own():
     """**`release` over a part's whole tree disposed buffers the part never
     owned** (OH-133): `loadPart` hands out `clone(true)` of the cached
diff --git a/webui/static/board3d.js b/webui/static/board3d.js
index 7897eb47..219932ba 100644
--- a/webui/static/board3d.js
+++ b/webui/static/board3d.js
@@ -2996,8 +2996,9 @@ function beginWire(pad, end = null) {
   return wire;
 }
 
-/** Drop a wire that never reached a terminal. */
+/** Drop a wire, and end the drag if it was the one being drawn. */
 function discardWire(wire) {
+  if (wire === view.dragging) endDrag();
   const at = view.wires.indexOf(wire);
   if (at >= 0) view.wires.splice(at, 1);
   view.bench.remove(wire.mesh);
@@ -3133,6 +3134,15 @@ function capture(event, take) {
   }
 }
 
+/** End the drag, and give back what its press took: the camera and the
+ *  pointer. A wire can go before its pointerup -- a board change, `clearBench`,
+ *  a part removed -- and `onPointerUp` then finds no drag to end (OH-475). */
+function endDrag() {
+  capture(view.dragging, false);
+  view.controls.enabled = true;
+  view.dragging = null;
+}
+
 /** Tell the page a wire appeared or went away, so it can redraw its list --
  *  and since OH-161, that the board refused or accepted a drive: the panel
  *  redraws the bench note on this one event, and the note says which. */
@@ -3156,6 +3166,7 @@ function onPointerDown(event) {
   event.preventDefault();
   view.controls.enabled = false;
   view.dragging = beginWire(pad);
+  view.dragging.pointerId = event.pointerId;
   // The plane the loose end slides on: through the pad, facing the camera, so
   // that dragging up the screen lifts the wire whatever angle the board is
   // seen from.
@@ -3188,6 +3199,7 @@ function onPointerUp(event) {
     view.dragging.rope.moveTail(vecArray(terminalPoint(terminal)));
     view.dragging.rope.slacken();
     applyColliders(view.dragging);
+    endDrag();
     applyCircuit();
   } else {
     // **Dropped in mid-air is dropped.** A wire left dangling would be a
@@ -3195,9 +3207,6 @@ function onPointerUp(event) {
     // that everything drawn stands for something read.
     discardWire(view.dragging);
   }
-  view.dragging = null;
-  view.controls.enabled = true;
-  capture(event, false);
   // **The page cannot know a wire was made with a pointer**, because the drag
   // happens entirely inside the canvas. An event rather than a callback so
   // that the renderer still knows nothing about the page.
@@ -3368,11 +3377,10 @@ function postInputs(levels, volts = {}, devices = {}) {
  * nobody's but the reader's.
  */
 export function clearBench({ parts: alsoParts = false } = {}) {
+  // The drag in progress is one of these wires, and goes with it (OH-133): a
+  // pointer held across a board change otherwise keeps writing to a wire whose
+  // mesh was just released, and the pointerup then discards it a second time.
   for (const wire of [...view.wires]) discardWire(wire);
-  // The drag in progress was one of those wires (OH-133): a pointer held
-  // across a board change otherwise keeps writing to a wire whose mesh was
-  // just released, and the pointerup then discards it a second time.
-  view.dragging = null;
   if (alsoParts) {
     for (const part of view.parts) {
       releasePart(part);
```

**Note 2026-12-24:** Waits for OH-161 to give back its files, and for nothing else. The branch is `oh-475-owner` at 8e696fea, local to this machine. Files: webui/static/board3d.js, tests/webui/test_bench_drive.py and tests/webui/test_board3d.py.

**Note 2026-12-31:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/static/board3d.js, OH-161 to stop claiming tests/webui/test_bench_drive.py, and nothing new on that has been written on the ticket since 2026-12-24. The sweep rechecks it on 2027-01-07; if that is not what blocks it, add a note saying what does.
