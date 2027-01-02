---
id: OH-653
title: An 8086 button refused after a board is loaded writes its error on the board's
  line
status: blocked
priority: P2
owner: worker/oh-653
created: '2026-12-25'
---

Raised by OH-646's reviewer, who ran it on 2026-12-25 in the probe of tests/webui/test_refused_state_load.py, over OH-646's patch.

Press the 8086's Reset, load a board while /api/reset is still out, and have the Reset refused. 'reset refused' then comes up on the board's detail line, though the panes are the board's and the 8086 is not shown. Before OH-646 nothing came up, because a refused Reset said nothing at all. By reading, a refused /api/step or /api/run does the same, and did before.

`report` in webui/static/emulator.js writes to the detail line whoever has the panes. OH-642 already drops a refused 8086 state once a board has them; the button's own request is what is left. Fix it for all the 8086's buttons at once.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-646. No claim is made here, because the claim check allows a file one open ticket.

Done when a test holds the 8086's Reset, Step and Run requests in turn, loads a board, refuses each, and finds the board's detail line as it was, and fails without the fix.

**Note 2026-12-25:** Skipped by batch-oh-652 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). Nothing is written for it. It waits for that claim, and goes in after OH-646.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-650's local branch oh-650-owner, which holds OH-646's patch and sends every 8086 button through one function.

## Milestones

- [x] 1. A test holds the 8086's Reset, Step and Run requests in turn, loads a board, refuses each, and finds the board's detail line as it was. It fails without the fix.
- [x] 2. The same holds for the 8086's Load and Address, pressed before the board's Load.
- [x] 3. A test finds that the 8086's Load refused still says why when it was pressed after the board's, whether the board had loaded by then or not.
- [x] 4. In a real Chromium on the served page, a Reset refused after a board has loaded leaves the board's detail line as it was, and does not without the fix.
- [x] 5. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [x] 6. An opus reviewer who did not write it approves the change.

## The fix

Every one of the 8086's buttons goes through `press8086` in webui/static/emulator.js since OH-650, and so does the page's own first load. That one function now writes a refusal on the detail line only while the 8086 has the panes.

There is one exception: an 8086 Load pressed after the board's. It would have taken the panes, so its refusal is still said, as it was before.

### What was checked

- Two tests in tests/webui/test_refused_state_load.py. The first holds the request of each of Reset, Step, Run, Load, Address and the page's first load, loads a board, refuses the request, and finds the page as it was. It also has a Reset that is pressed while the board loads and refused once the board is up. The second finds that an 8086 Load pressed after the board's says why it was refused.
- Without the fix the first test fails, on Reset, Step, Run, Load and the first load. Address was silent already, since OH-642, so that case guards what was there. The second passes either way: it guards the exception, and fails if the exception is taken out.
- Each of these changes to the fix is caught by a failed test: asking only who has the panes, letting every Load speak, taking the first load out of `press8086`, and three that break OH-650's waiting.
- Chromium on the page webui/emulator_server.py serves, with the refusals made by Playwright. With the fix a Reset, a Step, a Run and the page's first load, each refused over an Adafruit QT Py ESP32-C3, leave the line as it was. Without it each writes "late refused" there. An 8086 Load refused over the board says why in both.
- The whole of tests/webui in the copy, over OH-650's patch and the ones under it on master at 73a209c4, run in five parts: 1152 passed, 353 skipped, 9 expected failures, none failed. OH-654's tests/webui/test_register_marks.py, on master since, passes over the fix. ruff on the test file, check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. The three checks that need PICSimLab's source and checkall were not run.
- An opus reviewer who did not write it approved it, on an earlier form and again on this commit.
- OH-455's two commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch go on over it without conflict, and test_refused_state_load.py and test_editor.py pass with all of them.

### What it does not cover

- A Reset refused while the board is still loading is said on the line, because the 8086 is still shown. The reason then stays there once the board comes up, as before: OH-661.
- Where the list of programs, /api/samples, is refused after a board is up, the reason still goes on the board's line. By reading, not run. Without the list the 8086's Load cannot work, and nothing else says so.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, OH-646, OH-649 and OH-650, in that order; this patch sits on top of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-653 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-653-owner`, e792e799, or take the patch out of this file and `git apply --3way` it. That branch holds the fifteen earlier patches too, on master at 73a209c4.
4. OH-651, OH-652 and OH-655 may go in before or after this one. Each was tried over it, and test_refused_state_load.py passes with it:
   - OH-652 (`oh-652-owner`, 62b5bc46) goes on without conflict.
   - OH-651 (`oh-651-owner`, 9bb114ff) and OH-655 (`oh-655-over-650`, 189bf2ac, tried with OH-652 under it): only the comment at the top of the test file conflicts. Keep both sentences.
5. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index 11ae64ec..2899ff69 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -10,7 +10,8 @@
 # refusal is not reported over one, nor a newer refusal lost to an older answer
 # (OH-642). The Run and Step keys do only what their buttons would (OH-647), and
 # with Ctrl, Alt or Command held they are the browser's (OH-649). The 8086's Reset
-# and Load wait for what was pressed before them (OH-650).
+# and Load wait for what was pressed before them (OH-650), and what an 8086 button
+# is refused is not said on the line of a board loaded since (OH-653).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -113,6 +114,10 @@ MODIFIERS = ["ctrlKey", "altKey", "metaKey"]
 #: first load's, or a burst with an address typed and answered since, press the
 #: 8086's Reset, then its Load, and have each refused and then taken.
 #:
+#: And hold each of the 8086's requests, load a board, and refuse it; and hold the
+#: board's load first, press the 8086's Reset or Load, and refuse that once the
+#: board is up. Then press the 8086's Load over a board, and have it refused.
+#:
 #: And with a board loaded, then with the 8086 back, its Run held between two
 #: bursts, and its program over, press each of `KEYS`. Over the board and with the
 #: 8086 back, press each with each of `MODIFIERS` held first. Prints what each
@@ -257,9 +262,9 @@ globalThis.fetch = async (url, options = {}) => {
     return answer;
   }
   if (url === "/api/load") {
-    const refused = refuseSample;
-    await sampleHeld?.shut;
-    return refused ? says400("sample refused") : says200({});
+    const refused = refuseSample && "sample refused";
+    const reason = await sampleHeld?.shut || refused;
+    return reason ? says400(reason) : says200({});
   }
   if (url.startsWith("/api/state?")) {
     const asked = new URL(url, "http://page").searchParams;
@@ -278,14 +283,16 @@ globalThis.fetch = async (url, options = {}) => {
     return reason ? says400(reason) : answer;
   }
   if (url === "/api/reset") {
-    if (refuseReset) return says400("reset refused");
+    const refused = refuseReset && "reset refused";
+    const reason = await burstHeld?.shut || refused;
+    if (reason) return says400(reason);
     sampleSteps = 0;
     return says200({ status: "running" });
   }
   if (url === "/api/step" || url === "/api/run") {
     sampleSteps += 1;
-    await burstHeld?.shut;
-    return says200({ steps: 1 });
+    const reason = await burstHeld?.shut;
+    return reason ? says400(reason) : says200({ steps: 1 });
   }
   if (url === "/api/board/state?words=0x2") {
     return says200({ ...state(), words: [{ address: 2, value: session }] });
@@ -792,6 +799,41 @@ const beforeRefusal = shown();
 overtaken.open("older refused");
 await quiet();
 after["8086 step refused after board"] = { before: beforeRefusal, after: shown() };
+/** Press the 8086's `id` and wait until the server has its request, held. */
+const pressSampleHeld = async (id) => {
+  const from = fetched.length;
+  const held = burstHeld = sampleHeld = sampleStateHeld = gate();
+  if (id === "at") typeAddress("0x300");
+  else if (id === "first load") vm.runInContext(firstLoad, page);
+  else tap(id);
+  const asked = { at: "/api/state?", "first load": "/api/load" }[id] ?? `/api/${id}`;
+  await until(() => fetched.slice(from).some((url) => url.startsWith(asked)));
+  burstHeld = sampleHeld = sampleStateHeld = null;
+  return held;
+};
+/** Refuse what is held, now that a board has the panes. */
+const refuseOverABoard = async (name, held) => {
+  $("detail").textContent = "the board's";
+  const before = shown();
+  held.open("late refused");
+  await quiet();
+  after[name] = { before, after: shown(), machine: vm.runInContext("panes", page) };
+};
+for (const id of ["reset", "step", "run", "load", "at", "first load"]) {
+  await tap("load");
+  const held = await pressSampleHeld(id);
+  await press("again");
+  await refuseOverABoard(`8086 ${id} refused over a board`, held);
+}
+for (const id of ["reset", "load"]) {
+  await tap("load");
+  const loading = await pressHeld("load");
+  const held = await pressSampleHeld(id);
+  loading.open();
+  await quiet();
+  await refuseOverABoard(`8086 ${id} pressed while a board loads`, held);
+}
+await refuseOverABoard("8086 load pressed over a board", await pressSampleHeld("load"));
 const pressKey = async (when, key, modifier) => {
   const before = shown();
   const asked = fetched.length;
@@ -1227,6 +1269,31 @@ def test_an_8086_refusal_with_nothing_newer_drawn_is_reported(seen):
         assert ended["toolbar"] == [False, False, True], (button, ended)
 
 
+def test_an_8086_button_refused_over_a_board_leaves_its_line(seen):
+    """Before OH-653 "reset refused" came up on the line of a board that has no
+    such button, even where Reset was pressed after the board's Load, and so did the
+    page's own first load. Address was silent already, since OH-642."""
+    for button, *_ in LOADS:
+        for name in [*(f"{pressed} refused over a board"
+                       for pressed in ("reset", "step", "run", "load", "at",
+                                       "first load")),
+                     "reset pressed while a board loads"]:
+            told = seen[button][f"8086 {name}"]
+            assert told["machine"] == BOARD, (button, name, told)
+            assert told["before"]["detail"] == "the board's", (button, name, told)
+            assert told["after"] == told["before"], (button, name, told)
+
+
+def test_an_8086_load_pressed_after_a_boards_says_why_it_was_refused(seen):
+    """It would have taken the panes, and they are still the board's."""
+    for button, *_ in LOADS:
+        for when in ("while a board loads", "over a board"):
+            told = seen[button][f"8086 load pressed {when}"]
+            assert told["machine"] == BOARD, (button, when, told)
+            assert told["after"] == {**told["before"], "detail": "late refused"}, (
+                button, when, told)
+
+
 def test_the_run_and_step_keys_do_nothing_over_a_board(seen):
     """Before OH-647 they ran and stepped the 8086 nobody sees, and Run wrote an
     error on the board's detail line."""
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index ce719753..2ce90583 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -262,13 +262,19 @@ async function refresh(rememberPrevious = true) {
 }
 
 /** Every press so far of the 8086's Step, Run, Reset, Load and Address, and the
- *  page's own first load: done, and what went wrong reported, so it never rejects.
+ *  page's own first load: done, and what went wrong dealt with, so it never rejects.
  *  Reset and Load wait for those before them, or an earlier one's state would clear
  *  their refusal (OH-650). */
 let pressed8086 = Promise.resolve();
 
-function press8086(work) {
-  const done = work.catch(report);
+/** Once a board has the panes the detail line is not the 8086's, so a refusal is
+ *  not written there (OH-653). The exception is an 8086 Load pressed after the
+ *  board's, which would have taken the panes. `load` is that press's number, and
+ *  0 for the other buttons and the first load. */
+function press8086(work, load = 0) {
+  const done = work.catch((error) => {
+    if (panes === "i8086" || load >= lastLoaded) report(error);
+  });
   const before = pressed8086;
   pressed8086 = done.then(() => before);
   return done;
@@ -1515,7 +1521,10 @@ function wire() {
     running = false;
     await press8086(resetSample());
   });
-  $("load").addEventListener("click", () => press8086(loadSelected(++presses)));
+  $("load").addEventListener("click", async () => {
+    const press = ++presses;
+    await press8086(loadSelected(press), press);
+  });
   // These report into their own panel, not through `report`, which writes to
   // the disassembly panel's detail line -- invisible from the view this
   // control lives in.
```

**Note 2026-12-25:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-653-owner`, commit e792e799, files webui/static/emulator.js and tests/webui/test_refused_state_load.py. It goes in after OH-650. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-650 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-650 to be done, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
