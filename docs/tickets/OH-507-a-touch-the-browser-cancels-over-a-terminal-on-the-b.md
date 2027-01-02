---
id: OH-507
title: A touch the browser cancels over a terminal on the bench's 3D board joins the
  wire there
status: blocked
priority: P2
owner: worker/oh-507
created: '2026-12-25'
---

Found in OH-501, which fixed the same thing in webui/static/scene3d.js. webui/static/board3d.js binds onPointerUp to pointercancel as well as pointerup, and onPointerUp does not look at the event's type, so a wire whose touch the browser cancels over a terminal is joined there. Read in the code; not run.

Needs: a cancelled drag discards the wire, gives the camera back and joins nothing. Done when a test cancels a wire over a terminal, fails on the code before and passes after.

Files it needs: webui/static/board3d.js and tests/webui/test_board3d.py. OH-161 claims board3d.js now, so touches is empty and this waits for it.

**Note 2026-12-25:** Skipped by batch OH-506..511. The pointercancel binding, the handler and the wire being dragged are all inside webui/static/board3d.js, which OH-161 (in progress) claims, so no change in an unclaimed file can discard the wire. Take this after OH-161 gives the file back; see OH-475 and OH-484, whose waiting patches change the same handlers.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/board3d.js is still OH-161's (in-progress), so nothing is claimed. The fix is built and tested in a copy outside the repository, on top of OH-475's and OH-484's patches, and kept here as a patch.

## Milestones

- [x] A test in tests/webui/test_bench_drive.py cancels a wire over a terminal and finds no wire, the camera given back and the pointer released; it fails with OH-475's and OH-484's patches alone
- [x] A pointerup over the same terminal still joins the wire
- [x] In Chromium, a touch cancelled over a terminal leaves no wire on the bench, and the board turns afterwards; before the change the wire is joined
- [x] tests/webui passes with the change, or fails only where the code before does
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over OH-475's and OH-484's on origin/master and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and it is not on master.** It is the patch below, on top of OH-475's and OH-484's. This ticket is `blocked`: OH-161 claims webui/static/board3d.js and tests/webui/test_bench_drive.py, and OH-475 and OH-484 have to land first.

### What it does

`onPointerUp` looks for a terminal only when the event is not a `pointercancel`. A cancelled drag then takes the path of a wire let go in mid-air: the wire is discarded, and the camera and the pointer are given back. OH-501 did the same in scene3d.js.

webui/static/board3d-panel.js is unclaimed and hears `pointercancel` too, but it could only drop the wire by sending the canvas a made-up `pointerup` away from every terminal. That was not done.

### What was run

- **The test.** `test_a_drag_that_ends_by_itself_gives_the_camera_back_once` has a third ending, a cancel over the resistor's lead A. With OH-475's and OH-484's patches alone it fails, one wire being left; with the change it passes. Its `land` ending still joins the wire.
- **Chromium,** a touch dragged from D6 of the XIAO-ESP32-C3-DIP to a resistor's lead A. The browser's `pointercancel` carries the place of the touch. Before the change the cancelled wire was joined there, and after it no wire is left. Lifting the finger there still joins it, and the board turns afterwards. No page errors.
- **The full pytest** in seven parts, with the three patches on master at 5f1e9f44 and the cores built: nothing fails. The checkers that need no PICSimLab source pass.
- **Over the waiting patches**, on top of OH-475's and OH-484's with their conflicts resolved as those tickets say, running test_bench_drive.py and test_board3d.py: it applies cleanly over `oh-444-owner`, `oh-459-owner`, `oh-460-owner` and `oh-471-owner`, and nothing fails over the first three. Over `oh-471-owner`, `test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it` fails, as OH-475 and OH-484 record it does without these patches.
- **From this file,** the patches of OH-475, OH-484 and this ticket apply cleanly in that order on master at 027bd1ce, and test_bench_drive.py and test_board3d.py pass. Nothing outside docs/tickets changed on master between the two commits.
- **A separate review** found nothing wrong with it. Taking the change out, or turning its test round, fails the tests. It noted that no test hears the canvas's own listeners, so taking the `pointercancel` one out fails nothing; only the Chromium run covers that, and that gap is OH-526.

### To land it

1. Check that OH-161 no longer claims the two files and that OH-475 and OH-484 are on master, then `tickets.py set OH-507 --touch webui/static/board3d.js tests/webui/test_bench_drive.py`.
2. Take the patch out of this file and `git apply --3way` it, or cherry-pick the last commit of the local branch `oh-507-owner` (the two before it are OH-475's and OH-484's).
3. Run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_bench_drive.py b/tests/webui/test_bench_drive.py
index 5263466d..9157cebf 100644
--- a/tests/webui/test_bench_drive.py
+++ b/tests/webui/test_bench_drive.py
@@ -685,8 +685,9 @@ def test_two_terminals_a_pitch_apart_have_targets_that_do_not_overlap(tmp_path):
 
 #: The steps in `given.steps`, a `press` being on D1's pad, and what each left:
 #: whether the camera turns, which pointers the canvas still holds, and the
-#: wires. `up` lets go in mid-air and `land` on the resistor's lead A. A step
-#: is pointer 7's unless it names another, and any other presses GND's pad.
+#: wires. `up` lets go in mid-air and `land` on the resistor's lead A, where
+#: `cancel` is the browser taking the touch away. A step is pointer 7's unless
+#: it names another, and any other presses GND's pad.
 DRAG = r"""
 api = async () => ({ ok: true, json: async () => ({}) });
 page.showBoard(given.layout, null);
@@ -727,6 +728,10 @@ const steps = {
     over(view.parts[0].userData.terminals.get("lead A"));
     pointer.up(event(400));
   },
+  cancel: () => {
+    over(view.parts[0].userData.terminals.get("lead A"));
+    pointer.up({ ...event(400), type: "pointercancel" });
+  },
   press: () => {
     over(given.from === "part" ? view.parts[0].userData.terminals.get("lead A")
                                : view.pads.get(pointerId === 7 ? "D1" : "GND")[0]);
@@ -774,8 +779,9 @@ def test_a_wire_dropped_from_under_the_pointer_gives_the_camera_back(tmp_path):
 def test_a_drag_that_ends_by_itself_gives_the_camera_back_once(tmp_path):
     """In mid-air the wire is dropped and on a terminal it stays, and either
     way the pointer is released once. A clear with no wire being drawn has
-    nothing to release."""
-    for ending, left in (("up", 0), ("land", 1)):
+    nothing to release. **A touch the browser cancelled over a terminal joined
+    the wire there** (OH-507): nobody let go, so it is dropped too."""
+    for ending, left in (("up", 0), ("land", 1), ("cancel", 0)):
         directory = tmp_path / ending
         directory.mkdir()
         got = run_page(directory, DRAG, {"layout": layout(),
diff --git a/webui/static/board3d.js b/webui/static/board3d.js
index a53139b1..2ddd1dd4 100644
--- a/webui/static/board3d.js
+++ b/webui/static/board3d.js
@@ -3197,7 +3197,9 @@ function onPointerMove(event) {
 function onPointerUp(event) {
   if (!view.dragging || isBystander(event)) return;
   aim(event);
-  const terminal = terminalUnder();
+  // A cancel is the browser taking the pointer away, not a drop: it joins
+  // nothing, whatever terminal the wire is over (OH-507).
+  const terminal = event.type === "pointercancel" ? null : terminalUnder();
   // Its own starting anchor is not a landing (OH-116): a wire from a
   // terminal to itself would be a self-loop the solver erases and the page
   // could not explain.
```

**Note 2026-12-25:** Blocked, waiting for OH-161 to give back webui/static/board3d.js and tests/webui/test_bench_drive.py, and for OH-475 then OH-484 to land. The fix is the patch above and the last commit, 15b4a30d, of the local branch `oh-507-owner`; the steps are under "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-475 to be done, OH-484 to be done, OH-161 to stop claiming webui/static/board3d.js, OH-161 to stop claiming tests/webui/test_bench_drive.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
