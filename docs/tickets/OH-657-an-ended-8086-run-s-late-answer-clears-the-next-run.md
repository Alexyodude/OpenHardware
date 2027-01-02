---
id: OH-657
title: An ended 8086 run's late answer clears the next run's error
status: blocked
priority: P2
owner: worker/oh-657
created: '2026-12-25'
---

Found by OH-652's reviewer, and reproduced on 2026-12-25 in a copy of the probe of tests/webui/test_run_loops.py, over OH-652's patch and again with OH-650's under it. The reviewer found it without OH-652's patch too.

Press Run in webui/static/emulator.js's page, end it with Escape while its burst is out, and press Run again. The second run's burst is refused and the detail line says why. Then the first run's burst is answered, its redraw is the newest, and it blanks the detail line. So the refusal is gone before it can be read, and nothing says why the run ended.

OH-650 makes Reset and Load wait for the presses before them, for the same reason; Run does not wait.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-650 and OH-652. No claim is made here, because the claim check allows a file one open ticket.

Done when a test plays that order and finds the refusal still on the detail line; that a later press still clears it; and that it fails without the fix.

**Note 2026-12-25:** Skipped by batch-oh-656 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (lent by OH-161; checked with tickets.py owner). Nothing is claimed or written. It goes in after OH-650 and OH-652, whose patches are on the local branches oh-650-owner and oh-652-owner and have not landed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branch oh-650-owner with OH-652's patch over it; both wait for the same file.

## Milestones

- [x] 1. A test ends a run with Escape while its burst is out, starts another whose burst is refused, lets the first burst go, and finds the refusal still on the detail line. It fails without the fix.
- [x] 2. A test finds that a later press that is taken clears that refusal.
- [x] 3. In a real Chromium on the served page, the refusal is still up after the ended run's late answer, and is not without the fix.
- [x] 4. The whole of tests/webui passes over OH-650's and OH-652's patches and the ones under them, or fails only where that fails without this change.
- [x] 5. The waiting patches of OH-455, OH-471, OH-591 and OH-655 still go on over it, or their conflicts are named in this ticket.
- [x] 6. An opus reviewer who did not write it approves the change.

## The fix

`runContinuously` in webui/static/emulator.js now waits for the 8086 presses before it, as Reset and Load do since OH-650, before it asks for its first burst. So an ended run's late answer is drawn before the next run can be refused, and the refusal is the last thing written. The run counts as going from its press, so a second press during the wait still starts nothing (OH-652). It drops the snapshot that registers are marked against after the wait, because an earlier press can set it during the wait.

A Step still out when Run is pressed had the same fault, and the same wait mends it.

### What was checked

- tests/webui/test_refused_state_load.py plays Run, Escape, Run with the first run's burst held and the second refused, and the same with a Step held in place of the burst. The refusal stays after the held answer, Step and Run are on and Stop is off, and a Step that is taken then clears it. Without the wait it fails, for the burst and for the Step alike.
- A second new test there presses Reset, or Load, and then Run over a burst, and finds that the ended run asks for no burst before them. It holds OH-652's guard in the loop, which the new wait would otherwise leave untested.
- tests/webui/test_run_loops.py now expects one burst out where OH-652 had two, and finds no register marked by the new run after Reset as well as after Escape.
- Seven single changes to the fix and to the two guards round it, each caught by at least one test.
- Chromium, on the page webui/emulator_server.py serves, by the button and by F5: "run refused" stays after the ended run's late answer, and the next Step clears it. Without the fix the line is empty after that answer.
- The whole of tests/webui in the copy: 1156 passed, 353 skipped, 9 expected failures, none failed. tests/rules, check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. The three checks that need PICSimLab's source and checkall were not run.
- An opus reviewer who did not write it approved commit 8f425ce4.

### The other waiting patches

Each was put over this one, and all of these together too; tests/webui's test_refused_state_load.py, test_run_loops.py, test_editor.py and test_clock.py pass on every one.

- OH-455's two commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch go on without conflict.
- OH-655 (`oh-655-over-650`, 189bf2ac) conflicts only in the opening comment of test_refused_state_load.py. Keep: "with Ctrl, Alt or Command held (OH-649), or Shift (OH-655), they are the browser's. The 8086's Reset, Load and Run wait for what was pressed before them (OH-650, OH-657)."
- OH-651 (`oh-651-owner`, 9bb114ff) conflicts in that comment, where both sentences stay, and with OH-652 in `runContinuously`'s `finally`: keep `if (run === runs) {` with `running = false;` and OH-651's whole try/catch inside it.
- OH-653 (`oh-653-owner`, e792e799) conflicts in that comment, where both sentences stay, and in the one above `pressed8086`: keep "what went wrong dealt with, so it never rejects" and "Reset, Load and Run wait ... (OH-650, OH-657)".
- OH-656 (`oh-656-over-657`, 3c524c4e) was resolved over an earlier commit of this fix with the same page code. Over 8f425ce4 only the docstring of test_a_run_ended_with_its_burst_out_gives_way_to_the_next conflicts: "The old one does not end the new run, nor leaves a snapshot for it to mark registers against." From `oh-656-owner` (f985d092) the counts in test_run_loops.py conflict too: keep `[1, 0, 0, 0, 1]`.

### What it does not cover

- A refused Step or address over an ended run's late answer still loses its reason: OH-663.
- Run, Escape, Run, Escape, with the first run's burst then refused: the second run, ended while it waited, still redraws once at its end and can clear that refusal. The reviewer rated it low and not new, and that redraw can be what puts Run and Stop right.
- With this patch, a Step whose state is still out when Run is pressed loses its marks at the new run's first redraw. OH-656 and OH-662 are about the marks.

### To land it

1. Land OH-650 and OH-652, and what is under them; this patch sits on top of both.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-26 OH-536 does, lent by OH-161), then `tickets.py set OH-657 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py tests/webui/test_run_loops.py`.
3. Cherry-pick the last commit of the local branch `oh-657-owner`, 8f425ce4, or take the patch out of this file and `git apply --3way` it. That branch holds the earlier patches too.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index 11ae64ec..3d54c2c9 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -9,8 +9,8 @@
 # answer about the 8086 is not drawn over a newer one (OH-626), and an older
 # refusal is not reported over one, nor a newer refusal lost to an older answer
 # (OH-642). The Run and Step keys do only what their buttons would (OH-647), and
-# with Ctrl, Alt or Command held they are the browser's (OH-649). The 8086's Reset
-# and Load wait for what was pressed before them (OH-650).
+# with Ctrl, Alt or Command held they are the browser's (OH-649). The 8086's Reset,
+# Load and Run wait for what was pressed before them (OH-650, OH-657).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -109,9 +109,11 @@ MODIFIERS = ["ctrlKey", "altKey", "metaKey"]
 #: the held state refused instead of let go: over a newer one, over nothing newer,
 #: and over a board.
 #:
-#: And hold a Run's burst or its state, a Step's state, an address's, the page's own
-#: first load's, or a burst with an address typed and answered since, press the
-#: 8086's Reset, then its Load, and have each refused and then taken.
+#: And hold a Run's burst or its state, a Step or its state, an address's, the page's
+#: own first load's, or a burst with an address typed and answered since, press the
+#: 8086's Reset, then its Load, and have each refused and then taken. Over a burst
+#: alone, press Run after them. And over a burst or a Step, press Escape and then
+#: Run, and have it refused and a Step then taken.
 #:
 #: And with a board loaded, then with the 8086 back, its Run held between two
 #: bursts, and its program over, press each of `KEYS`. Over the board and with the
@@ -181,6 +183,7 @@ let burstHeld = null;
 let refuseSample = false;
 let refuseSampleState = false;
 let refuseReset = false;
+let refuseRun = false;
 let sampleOver = false;
 /** How many Steps and bursts of a Run the 8086 has been asked for. */
 let sampleSteps = 0;
@@ -282,6 +285,7 @@ globalThis.fetch = async (url, options = {}) => {
     sampleSteps = 0;
     return says200({ status: "running" });
   }
+  if (url === "/api/run" && refuseRun) return says400("run refused");
   if (url === "/api/step" || url === "/api/run") {
     sampleSteps += 1;
     await burstHeld?.shut;
@@ -735,14 +739,15 @@ await reset("8086 reset");
 const [firstLoad] = readFileSync(path.join(STATIC, "emulator.js"), "utf-8").match(/^fillSamples\(\).*$/m);
 /** Leave the 8086 with something `out`, and return what lets it go. */
 const leave = {
-  burst: async () => {
+  burst: async (id = "run") => {
     const held = burstHeld = gate();
     const asked = sampleSteps;
-    tap("run");
+    tap(id);
     await until(() => sampleSteps > asked);
     burstHeld = null;
     return held;
   },
+  step: () => leave.burst("step"),
   "run's state": () => holdState("run"),
   "step's state": () => holdState("step"),
   "first load's state": () => holdState(null, () => vm.runInContext(firstLoad, page)),
@@ -784,6 +789,31 @@ for (const id of ["reset", "load"]) {
   held.open();
   await quiet();
   after[`8086 ${id} over a burst`] = { fetched: fetched.slice(from), after: shown() };
+  await tap("load");
+  const first = await leave.burst();
+  const since = fetched.length;
+  refuseRun = true;  // so that whichever run asks next asks once
+  tap(id);
+  tap("run");
+  first.open();
+  await quiet();
+  refuseRun = false;
+  after[`8086 ${id}, then run, over a burst`] = fetched.slice(since);
+}
+for (const out of ["burst", "step"]) {
+  await tap("load");
+  const held = await leave[out]();
+  for (const hear of keydowns) hear({ key: "Escape", target: element() });
+  refuseRun = true;
+  tap("run");
+  await quiet();
+  held.open();
+  await quiet();
+  refuseRun = false;
+  after[`8086 run refused over a ${out}`] = shown();
+  await tap("step");
+  await quiet();
+  after[`8086 step after a run refused over a ${out}`] = shown();
 }
 await tap("load");
 const overtaken = await holdState("step");
@@ -1170,7 +1200,7 @@ def test_an_8086_reset_or_load_refused_over_an_earlier_press_says_why(seen):
     cleared its reason from the detail line."""
     for button, *_ in LOADS:
         for pressed, reason in (("reset", "reset refused"), ("load", "sample refused")):
-            for out in ("burst", "run's state", "step's state", "address's state",
+            for out in ("burst", "step", "run's state", "step's state", "address's state",
                         "first load's state", "burst, and an address done since"):
                 told = seen[button][f"8086 {pressed} refused over a {out}"]
                 assert told["after"]["detail"] == reason, (button, pressed, out, told)
@@ -1183,6 +1213,18 @@ def test_an_8086_reset_or_load_refused_over_an_earlier_press_says_why(seen):
                 assert taken["detail"] == "", (button, pressed, out, taken)
 
 
+def test_an_8086_run_refused_over_an_earlier_press_says_why(seen):
+    """Before OH-657 the state after an ended run's burst, or after a Step, drawn
+    after the next run's refusal, cleared its reason from the detail line."""
+    for button, *_ in LOADS:
+        for out in ("burst", "step"):
+            told = seen[button][f"8086 run refused over a {out}"]
+            assert told["detail"] == "run refused", (button, out, told)
+            assert told["toolbar"] == [False, False, True], (button, out, told)
+            taken = seen[button][f"8086 step after a run refused over a {out}"]
+            assert taken["detail"] == "", (button, out, taken)
+
+
 def test_no_8086_run_goes_on_into_what_reset_or_load_left(seen):
     """Before OH-650 a Run went on into the program a Load brought."""
     for button, *_ in LOADS:
@@ -1194,6 +1236,16 @@ def test_no_8086_run_goes_on_into_what_reset_or_load_left(seen):
             assert told["after"]["toolbar"] == [False, False, True], (button, pressed, told)
 
 
+def test_an_8086_run_ended_by_reset_or_load_does_not_go_on_as_the_next(seen):
+    """Run pressed after them waits for them, and the run they ended asks for no
+    burst before them, which it would if the new run kept it going (OH-652)."""
+    for button, *_ in LOADS:
+        for pressed in ("reset", "load"):
+            asked = seen[button][f"8086 {pressed}, then run, over a burst"]
+            assert [url for url in asked if url in (f"/api/{pressed}", "/api/run")] == [
+                f"/api/{pressed}", "/api/run"], (button, pressed, asked)
+
+
 def test_an_8086_run_goes_on_past_a_state_it_did_not_draw(seen):
     """The run asks `refresh` whether the 8086 still runs, drawn or not. Before
     OH-642 it ended where that state was refused, though a newer one was up."""
diff --git a/tests/webui/test_run_loops.py b/tests/webui/test_run_loops.py
index f9382966..9dbdbb7b 100644
--- a/tests/webui/test_run_loops.py
+++ b/tests/webui/test_run_loops.py
@@ -142,16 +142,16 @@ def test_run_can_be_pressed_again_once_a_run_has_ended(tmp_path):
 
 
 def test_a_run_ended_with_its_burst_out_gives_way_to_the_next(tmp_path):
-    """Its burst's answer is drawn, and it neither asks again nor ends the new
-    run, nor leaves a snapshot for the new run to mark registers against."""
+    """The new run waits for its burst's answer to be drawn (OH-657). The old one
+    does not end the new run, and neither it nor Reset leaves a snapshot for the
+    new run to mark registers against."""
     for press in PRESSES:
         for end in ENDS:
             seen = play(tmp_path, [press], [end], [press], ["answer"], ["answer"],
                         ["answer"])
-            assert [bursts for bursts, *_ in seen] == [1, 1, 2, 1, 1, 1], (press, end, seen)
+            assert [bursts for bursts, *_ in seen] == [1] * 6, (press, end, seen)
             assert [going for _, going, _ in seen[3:]] == [True] * 3, (press, end, seen)
-            if end == "Escape":  # Reset takes a snapshot of its own.
-                assert [marked for *_, marked in seen[3:]] == [0] * 3, (press, seen)
+            assert [marked for *_, marked in seen[3:]] == [0] * 3, (press, end, seen)
 
 
 def test_a_run_ended_between_two_bursts_asks_for_no_more(tmp_path):
@@ -163,4 +163,4 @@ def test_a_run_ended_between_two_bursts_asks_for_no_more(tmp_path):
         assert [bursts for bursts, *_ in seen] == [1, 0, 0, 0], (press, seen)
         assert [going for _, going, _ in seen] == [False, True, False, False], (press, seen)
         seen = play(tmp_path, *ended, [press], ["frame"])
-        assert [bursts for bursts, *_ in seen] == [1, 0, 0, 1, 1], (press, seen)
+        assert [bursts for bursts, *_ in seen] == [1, 0, 0, 0, 1], (press, seen)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index c4d0a5bb..719f959a 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -266,8 +266,8 @@ async function refresh(rememberPrevious = true) {
 
 /** Every press so far of the 8086's Step, Run, Reset, Load and Address, and the
  *  page's own first load: done, and what went wrong reported, so it never rejects.
- *  Reset and Load wait for those before them, or an earlier one's state would clear
- *  their refusal (OH-650). */
+ *  Reset, Load and Run wait for those before them, or an earlier one's state would
+ *  clear their refusal (OH-650, OH-657). */
 let pressed8086 = Promise.resolve();
 
 function press8086(work) {
@@ -291,12 +291,14 @@ async function stepOnce() {
  *
  *  Run can be pressed while a run is going: it stays on until the first burst
  *  is answered and drawn, and Load can turn it on again. Such a press starts
- *  nothing (OH-652). */
+ *  nothing (OH-652). A run is going from its press, though its first burst waits
+ *  for what was pressed before it (OH-657). */
 async function runContinuously() {
   if (running) return;
   running = true;
   const run = ++runs;
-  previous = null;
+  await pressed8086;
+  previous = null;  // after the wait, as an earlier press can set it
   try {
     while (running && run === runs) {
       const result = await api("/api/run", { steps: 20000 });
```

**Note 2026-12-26:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-657-owner`, commit 8f425ce4, files webui/static/emulator.js, tests/webui/test_refused_state_load.py and tests/webui/test_run_loops.py. It goes in after OH-650 and OH-652. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-650 to be done, OH-652 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-650 to be done, OH-652 to be done, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
