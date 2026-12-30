---
id: OH-484
title: A second press on a pad while a wire is being drawn leaves the first wire on
  the bench
status: blocked
priority: P2
owner: worker/oh-484
created: '2026-12-24'
---

Found in OH-475. `onPointerDown` in webui/static/board3d.js starts a wire and sets `view.dragging` without looking for a drag already running, and `onPointerUp` does not look at which pointer was lifted. Measured by running the page under node, with OH-475's patch applied: pointer 7 presses a pad, pointer 8 presses a pad, and pointer 7 lets go in mid-air. One wire is then left on the bench, joined to nothing, with no drag running, and it stays after pointer 8 lets go too. With one press, pointer 8 letting go ends pointer 7's drag. The review of OH-475 saw the same wire left on master's code. Two fingers on two pads of a touch screen would do it (reasoned, not tried on a device). Needs: a press during a drag starts no second wire, and only the pointer that began the drag moves or ends it. Done when a test in tests/webui/test_bench_drive.py does both with two pointer ids and fails on the code before; the `DRAG` probe in OH-475's patch drives the handlers. Files it needs: webui/static/board3d.js and tests/webui/test_bench_drive.py. OH-161 claims them now, so touches is empty and this waits for it. OH-475's patch gives the wire the id of its pointer, so take this after it.

**Note 2026-12-24:** Skipped by batch-oh-478, not started, and raised from P3 to P2. It needs webui/static/board3d.js and tests/webui/test_bench_drive.py, which OH-161 (in-progress) claims, so they could not be claimed here and nothing was changed. OH-475, whose patch the text above says to take it after, is blocked. Take it once OH-161 has given those two files back and OH-475 has landed.

**Note 2026-12-24:** Taken. webui/static/board3d.js and tests/webui/test_bench_drive.py are still OH-161's (in-progress, held by no session here), and OH-485 claims webui/static/board3d-panel.js, so nothing is claimed. The fix is built and tested in a copy outside the repository, on top of OH-475's patch, and kept here as a patch.

**Note 2026-12-24:** Blocked, waiting for OH-161 to give back webui/static/board3d.js and tests/webui/test_bench_drive.py, and for OH-475 to land. The fix is done: local branch `oh-484-owner`, commit 2881298c on top of OH-475's, and the same patch is below.

## Milestones

- [x] A test in tests/webui/test_bench_drive.py presses a second pad with a second pointer while a wire is being drawn and finds one wire, still the first pointer's; it fails with OH-475's patch alone
- [x] A test there finds that only the pointer that began the drag moves the wire's end or ends the drag, and it fails with OH-475's patch alone
- [x] In Chromium, two touches on two pads leave no wire on the bench once both are lifted, and the board turns afterwards
- [x] tests/webui passes with the change, or fails only where the code before does
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over OH-475's on origin/master and its tests pass from it

## Where it stands, 2026-12-24

**The fix is written, reviewed and tested, and it is not on master.** It is the patch below, on top of OH-475's, and this ticket is `blocked`: OH-161 claims webui/static/board3d.js and tests/webui/test_bench_drive.py, and OH-475 has to land first.

### What it does

- A press while a wire is being drawn does nothing. The first press has already stopped the camera, so the second finger does not turn the board either.
- `isBystander` says whether an event is from a pointer other than the one drawing the wire. `onPointerMove` and `onPointerUp` ignore those.
- It needs OH-475's patch, which gives the wire the id of its pointer.

### What was run

- **The two new tests** fail with OH-475's patch alone: the second press leaves two wires and both pointers held, and the other pointer's lift ends the drag. Taking out any one of the three guards fails one of them.
- **Chromium,** two touches on two pads of the XIAO-ESP32-C3-DIP, lifted in either order: one wire stays on the bench before the change and none after it. The board turns afterwards. No page errors.
- **The full pytest** in seven parts and every other row of `tools/checkall.py`, with both patches on master at 1829adc4 and the cores built: nothing fails. Three rows skip for want of a PICSimLab source checkout.
- **Over the waiting patches**, OH-475's first and then this one, each with its own cores, running test_bench_drive.py, test_board3d.py and test_scene_geometry.py:
  - `oh-444-owner` and `oh-459-owner`: applies cleanly, nothing fails.
  - `oh-460-owner`: conflicts in the `pointer:` line of `HOOKS`, where OH-460's line is the one to keep, and in the two handlers below. Nothing fails then.
  - `oh-471-owner`: the same conflicts and the same answers. `test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it` fails there, and it fails without these two patches as well.
- **An opus review approved it.** It ran more touches in Chromium: one finger turning the board while another draws, a second finger beside the board, and a cancelled touch. Each ended with no stray wire and a board that turns. It found that a second press by the same pointer was not tested, and that case was added.
- **Left as it is:** a touch whose release the browser never delivers can no longer be ended by another finger, as each touch gets a new id. Drawing another board or removing the part the wire began on ends it (read, not run). A mouse keeps its id, so its next release ends the drag.

### Over OH-460's patch

Both patches guard the same handlers, and both guards are wanted:

- `onPointerDown`: `if (!view.renderer || event.button !== 0 || view.held || view.dragging) return;`, and `if (button && !view.dragging)` below it becomes `if (button)`.
- `onPointerUp`: `if (releaseButton(event) || !view.dragging || isBystander(event)) return;`
- The conflict in front of `takePress` keeps OH-460's side.

### To land it

1. Check that OH-161 no longer claims the two files and that OH-475 is on master, then `tickets.py set OH-484 --touch webui/static/board3d.js tests/webui/test_bench_drive.py`.
2. Take the patch out of this file and `git apply --3way` it, or cherry-pick the last commit of the local branch `oh-484-owner` (the one before it is OH-475's).
3. Run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_bench_drive.py b/tests/webui/test_bench_drive.py
index f001ffcf..5263466d 100644
--- a/tests/webui/test_bench_drive.py
+++ b/tests/webui/test_bench_drive.py
@@ -15,7 +15,7 @@
 # `addPart`, `connect`, `disconnect` and `setLevels`, through hooks that
 # resolve the page's import map, the way OH-215's tests in `test_board3d.py`
 # and OH-227's in `test_board_led.py` do. The file on disk is not touched: the
-# hooks append one line naming `view`, the chain of posts and the two pointer
+# hooks append one line naming `view`, the chain of posts and the three pointer
 # handlers a drag is made of.
 #
 # The part is a resistor GLB written here, carrying the electrical model
@@ -72,7 +72,8 @@ export async function load(url, context, next) {
   return { ...result, format: "module", shortCircuit: true,
            source: text + "\nexport const __probe = { view, settled: () => " +
                    "(typeof posting === 'undefined' ? Promise.resolve() : posting), " +
-                   "pointer: { down: onPointerDown, up: onPointerUp } };\n" };
+                   "pointer: { down: onPointerDown, move: onPointerMove, " +
+                   "up: onPointerUp } };\n" };
 }
 """
 
@@ -682,9 +683,10 @@ def test_two_terminals_a_pitch_apart_have_targets_that_do_not_overlap(tmp_path):
     assert got["resistor"]["radius"] == 0.55, got["resistor"]
 
 
-#: A press on D1's pad, `given.then`, and what the press took: whether the
-#: camera turns, which pointers the canvas still holds, and the wires left.
-#: `up` lets go in mid-air and `land` on the resistor's lead A.
+#: The steps in `given.steps`, a `press` being on D1's pad, and what each left:
+#: whether the camera turns, which pointers the canvas still holds, and the
+#: wires. `up` lets go in mid-air and `land` on the resistor's lead A. A step
+#: is pointer 7's unless it names another, and any other presses GND's pad.
 DRAG = r"""
 api = async () => ({ ok: true, json: async () => ({}) });
 page.showBoard(given.layout, null);
@@ -707,7 +709,8 @@ const over = (object) => {
   view.camera.lookAt(at);
   view.camera.updateMatrixWorld(true);
 };
-const event = (clientX) => ({ button: 0, pointerId: 7, clientX, clientY: 300,
+let pointerId = 7;
+const event = (clientX) => ({ button: 0, pointerId, clientX, clientY: 300,
                               stopPropagation() {}, preventDefault() {} });
 const seen = () => ({ turns: view.controls.enabled, held: [...held],
                       dragging: view.dragging !== null, wires: view.wires.length });
@@ -718,6 +721,7 @@ const steps = {
   clear: () => page.clearBench(),
   show: () => page.showBoard(given.layout, null),
   remove: () => page.removePart(0),
+  move: () => pointer.move(event(pointerId === 7 ? 300 : 600)),
   up: () => pointer.up(event(0)),
   land: () => {
     over(view.parts[0].userData.terminals.get("lead A"));
@@ -725,16 +729,22 @@ const steps = {
   },
   press: () => {
     over(given.from === "part" ? view.parts[0].userData.terminals.get("lead A")
-                               : view.pads.get("D1")[0]);
+                               : view.pads.get(pointerId === 7 ? "D1" : "GND")[0]);
     pointer.down(event(400));
   },
 };
 const after = [];
+const ends = [];
 for (const step of given.steps) {
-  steps[step]();
+  const [what, by] = step.split(" ");
+  pointerId = Number(by ?? 7);
+  steps[what]();
   after.push(seen());
+  ends.push(view.dragging && [...view.dragging.rope.position.slice(-3)]);
 }
-console.log(JSON.stringify({ after, calls, joined: page.connections().length }));
+const wires = page.connections();
+console.log(JSON.stringify({ after, calls, ends, joined: wires.length,
+                             pins: wires.map((wire) => wire.pin) }));
 """
 
 #: What `DRAG` sees while a wire is being drawn, and once nothing is.
@@ -785,6 +795,38 @@ def test_taking_another_wire_off_leaves_the_drag_running(tmp_path):
     assert got["joined"] == 1, got
 
 
+def test_a_second_press_while_a_wire_is_being_drawn_starts_no_wire(tmp_path):
+    """**Two fingers on two pads drew two wires and one drag** (OH-484), and
+    the first wire stayed on the bench with no end and nothing to end it. The
+    second press takes nothing, so both let go in mid-air leave no wire, and
+    the first still lands the one it began. Nor does the same pointer pressing
+    again, as a mouse does whose release the page never saw."""
+    for name, second, lift, idle, pins in (
+            ("dropped", "press 8", "up", IDLE, []),
+            ("landed", "press 8", "land", {**IDLE, "wires": 1}, ["D1"]),
+            ("again", "press", "up", IDLE, [])):
+        directory = tmp_path / name
+        directory.mkdir()
+        got = run_page(directory, DRAG, {"layout": layout(),
+                                         "steps": ["press", second, lift, "up 8"]})
+        assert got["after"] == [DRAWING, DRAWING, idle, idle], (name, got)
+        assert got["calls"] == [["take", 7], ["give", 7]], (name, got)
+        assert got["pins"] == pins, (name, got)
+
+
+def test_only_the_pointer_that_began_a_drag_moves_or_ends_it(tmp_path):
+    """Another pointer moving over the board pulled the wire's end to itself,
+    and lifting it dropped the wire or joined it to whatever was under it
+    (OH-484). Once the drag is over the other pointer can draw its own."""
+    got = run_page(tmp_path, DRAG, {"layout": layout(), "steps": [
+        "press", "move", "move 8", "up 8", "land 8", "up", "press 8", "up 8"]})
+    assert got["after"] == [DRAWING] * 5 + [IDLE, {**DRAWING, "held": [8]}, IDLE], got
+    pressed, moved, *others = got["ends"][:5]
+    assert moved != pressed, got
+    assert others == [moved] * 3, got
+    assert got["calls"] == [["take", 7], ["give", 7], ["take", 8], ["give", 8]], got
+
+
 def test_a_part_whose_terminals_are_at_one_point_is_refused_naming_them(tmp_path):
     """Two terminals at one point would get a target of radius zero and no
     target at all, silently. The part is refused, by the names of the two and
diff --git a/webui/static/board3d.js b/webui/static/board3d.js
index 219932ba..a53139b1 100644
--- a/webui/static/board3d.js
+++ b/webui/static/board3d.js
@@ -3143,6 +3143,11 @@ function endDrag() {
   view.dragging = null;
 }
 
+/** Whether a wire is being drawn by a pointer other than this event's. */
+function isBystander(event) {
+  return view.dragging !== null && event.pointerId !== view.dragging.pointerId;
+}
+
 /** Tell the page a wire appeared or went away, so it can redraw its list --
  *  and since OH-161, that the board refused or accepted a drive: the panel
  *  redraws the bench note on this one event, and the note says which. */
@@ -3152,7 +3157,9 @@ function announce() {
 }
 
 function onPointerDown(event) {
-  if (!view.renderer || event.button !== 0) return;
+  // One wire is drawn at a time: a second finger's press starts nothing, and
+  // the camera, stopped by the first, does not take it either (OH-484).
+  if (!view.renderer || event.button !== 0 || view.dragging) return;
   aim(event);
   // A pad first, a part terminal second (OH-116): the pads carry the
   // levels, so where the two overlap on screen the pad wins, which is also
@@ -3176,7 +3183,7 @@ function onPointerDown(event) {
 }
 
 function onPointerMove(event) {
-  if (!view.renderer) return;
+  if (!view.renderer || isBystander(event)) return;
   aim(event);
   if (!view.dragging) {
     hover();
@@ -3188,7 +3195,7 @@ function onPointerMove(event) {
 }
 
 function onPointerUp(event) {
-  if (!view.dragging) return;
+  if (!view.dragging || isBystander(event)) return;
   aim(event);
   const terminal = terminalUnder();
   // Its own starting anchor is not a landing (OH-116): a wire from a
```

**Note 2026-12-31:** Still waiting, per MOI's blocked sweep: it waits on OH-475 to be done, OH-161 to stop claiming webui/static/board3d.js, OH-161 to stop claiming tests/webui/test_bench_drive.py, and nothing new on that has been written on the ticket since 2026-12-24. The sweep rechecks it on 2027-01-07; if that is not what blocks it, add a note saying what does.
