---
id: OH-646
title: A refused 8086 Reset says nothing
status: blocked
priority: P2
owner: worker/oh-646
created: '2026-12-25'
---

Raised by OH-642's reviewer by reading, and then run on 2026-12-25 in a scratch copy of the probe of tests/webui/test_refused_state_load.py, which runs the page's own webui/static/emulator.js against a fake server, over OH-642's patch.

Press the 8086's Reset and have /api/reset refused: the detail line stays empty, and the error is an unhandled rejection. By reading, it is the same when the reset is taken and the state asked for after it is refused. Step, Run, Load and the Address box all end in `.catch(report)`; the Reset button's handler in `wire` has none.

It also leaves a comment of OH-642's not quite true. `refused` is the question refused last, whose error the detail line has, but a Reset's refused state writes no error. An older state drawn after it then keeps whatever the line said before.

Report it as the others do. The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-642. No claim is made here, because the claim check allows a file one open ticket.

Done when a test refuses the 8086's Reset, and then only its state, and finds the reason on the detail line both times, and fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by the batch-oh-646 hand-out, with nothing written. The fix is in webui/static/emulator.js, which OH-536 (in-progress) still claims, and the batch rule skips a ticket whose file another open ticket holds; hence P2. It can be taken once that claim is off the file and OH-642's patch (local branch oh-642-owner) is in. The Reset handler on master f16f2437 still has no .catch(report).

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-642's local branch oh-642-owner (d98574aa), which waits for the same file.

## Milestones

- [x] 1. A test refuses the 8086's Reset and finds the reason on the detail line, with the panes as they were. It fails without the fix.
- [x] 2. A test takes the Reset, refuses only the state asked for after it, and finds the reason on the detail line. It fails without the fix.
- [x] 3. An older state drawn after that refused state leaves the reason on the line, and the next Reset taken clears it.
- [x] 4. In a real Chromium on the served page, a refused Reset shows its reason and leaves no unhandled rejection.
- [x] 5. The whole of tests/webui passes over OH-642's eleven patches on current master, or fails only where that fails without this change.
- [x] 6. An opus reviewer who did not write it approves the change.

## The fix

The Reset button's handler in `wire`, in webui/static/emulator.js, catches what `/api/reset` or the state after it is refused with, and gives it to `report`, as Step, Run, Load and the Address box do. A refused Reset leaves the panes as they were. The catch is inside the handler, not a `.catch` on a function of its own, so OH-455's lines at the top of the handler still go in without a conflict.

OH-642's comment on `refused` is now true of a Reset too: its refused state writes its error, and an older state drawn after it leaves that up.

### What was checked

- `test_a_refused_8086_reset_says_why` in tests/webui/test_refused_state_load.py refuses the Reset, then only its state, then neither, on a page for each of the two board Loads and Build. It fails without the fix. With the fix, the 24 tests in that file pass.
- Four single changes to the fix, each caught. One reports the Reset's refusal but not its state's, and fails only at the second case.
- The whole of tests/webui in the copy, over OH-642's eleven patches on master at 079d69f0, run in four parts: 1144 passed, 353 skipped, 9 expected failures, none failed. check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. The three checks that need PICSimLab's source were not run, nor was ruff.
- In Chromium on the served page, with Playwright refusing the requests: both reasons come up, the page has no unhandled rejection, and the next Reset clears the line. Without the fix the line is empty and both refusals are unhandled rejections.
- OH-647's patch, OH-455's two commits from `oh-455-over-547` and OH-471's emulator.js part go on over it without conflict, and test_refused_state_load.py passes with all three. OH-591's patch applies over that.
- An opus reviewer who did not write it approved it, after eight broken versions of the code, each of which failed the new test.

### What it does not cover

- A Reset or Load refused while a run's burst is out has its reason cleared by the run's own next state, seen in Chromium. So has a Reset refused while a Step's state is out, seen by the reviewer: OH-650.
- A Reset refused after a board has been loaded in the meantime now writes its reason on that board's line, seen by the reviewer. By reading, a refused Step or Run does too: OH-653.
- No test holds the handler's `previous = null`, before or after: OH-654.
- The test file's header does not name OH-646. OH-647's patch changes those lines, and a clause here would conflict with it.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626 and OH-642, in that order; this patch sits on top of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-646 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-646-owner`, c2457531, or take the patch out of this file and `git apply --3way` it. That branch holds the eleven earlier patches too, on master at 079d69f0.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index f5edc15c..576559ab 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -157,6 +157,7 @@ let sampleHeld = null;
 let sampleStateHeld = null;
 let refuseSample = false;
 let refuseSampleState = false;
+let refuseReset = false;
 let sampleOver = false;
 /** How many Steps and bursts of a Run the 8086 has been asked for. */
 let sampleSteps = 0;
@@ -250,6 +251,11 @@ globalThis.fetch = async (url, options = {}) => {
     const reason = await sampleStateHeld?.shut;
     return reason ? says400(reason) : answer;
   }
+  if (url === "/api/reset") {
+    if (refuseReset) return says400("reset refused");
+    sampleSteps = 0;
+    return says200({ status: "running" });
+  }
   if (url === "/api/step" || url === "/api/run") {
     sampleSteps += 1;
     return says200({ steps: 1 });
@@ -680,6 +686,28 @@ const alone = await holdState("run");
 alone.open("older refused");
 await quiet();
 after["8086 run refused after nothing"] = shown();
+// Reset refused, then only its state, over a Step's held one, then neither.
+/** Press Reset, and keep what its handler threw, which a browser tells nobody. */
+const reset = async (name) => {
+  const before = shown();
+  let threw = "";
+  try { await tap("reset"); } catch (error) { threw = error.message; }
+  await quiet();
+  after[name] = { before, after: shown(), threw };
+};
+await tap("load");
+await tap("step");
+refuseReset = true;
+await reset("8086 reset refused");
+refuseReset = false;
+const beforeReset = await holdState("step");
+refuseSampleState = true;
+await reset("8086 reset, state refused");
+refuseSampleState = false;
+beforeReset.open();
+await quiet();
+after["8086 reset, state refused, then an older state"] = shown();
+await reset("8086 reset");
 await tap("load");
 const overtaken = await holdState("step");
 await press("again");
@@ -1008,6 +1036,22 @@ def test_a_refused_address_keeps_its_message_over_an_older_state(seen):
         assert seen[button]["8086 step after a refused address"]["detail"] == "", button
 
 
+def test_a_refused_8086_reset_says_why(seen):
+    """Before OH-646 the button said nothing: not of a Reset refused, nor of one
+    taken whose state was, where an older state drawn after it now leaves the
+    reason up too. The next Reset clears it."""
+    for button, *_ in LOADS:
+        for name, reason in (("8086 reset refused", "reset refused"),
+                             ("8086 reset, state refused", "state refused")):
+            told = seen[button][name]
+            assert told["threw"] == "", (button, name, told)
+            assert told["after"] == {**told["before"], "detail": reason}, (button, name, told)
+        older = seen[button]["8086 reset, state refused, then an older state"]
+        assert older["detail"] == "state refused", (button, older)
+        told = seen[button]["8086 reset"]["after"]
+        assert (told["detail"], told["count"]) == ("", "86 steps"), (button, told)
+
+
 def test_an_8086_run_goes_on_past_a_state_it_did_not_draw(seen):
     """The run asks `refresh` whether the 8086 still runs, drawn or not. Before
     OH-642 it ended where that state was refused, though a newer one was up."""
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 485f1ea7..a8c460be 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -1489,9 +1489,13 @@ function wire() {
   $("stop").addEventListener("click", () => { running = false; });
   $("reset").addEventListener("click", async () => {
     running = false;
-    await api("/api/reset", {});
-    previous = null;
-    await refresh();
+    try {
+      await api("/api/reset", {});
+      previous = null;
+      await refresh();
+    } catch (error) {
+      report(error);
+    }
   });
   $("load").addEventListener("click", () => loadSelected(++presses).catch(report));
   // These report into their own panel, not through `report`, which writes to
```

**Note 2026-12-25:** Blocked on OH-536, which holds webui/static/emulator.js, and on the eleven patches before this one, OH-503 to OH-642. The fix is written, tested and approved: local branch `oh-646-owner`, commit c2457531, files webui/static/emulator.js and tests/webui/test_refused_state_load.py. The patch is above.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-528 to be done, OH-547 to be done, OH-549 to be done, OH-557 to be done, OH-595 to be done, OH-596 to be done, OH-624 to be done, OH-626 to be done, OH-642 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
