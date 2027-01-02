---
id: OH-642
title: An older 8086 question refused late writes its error over a newer state and
  ends a run
status: blocked
priority: P2
owner: worker/oh-642
created: '2026-12-25'
---

Raised by OH-626's reviewer by reading, and then run on 2026-12-25 in a scratch copy of the probe of tests/webui/test_refused_state_load.py, which runs the page's own webui/static/emulator.js against a fake server. It is about errors, which OH-626's fix leaves as they were: that fix drops an older 8086 state that arrives after a newer one was drawn.

Three cases, all seen:

- Press the 8086's Step, type an address while its /api/state is out, and have that older request refused after the address has been drawn. The panes are right, but the detail line says 'state refused'.
- The same with Run instead of Step: the run also ends, though the 8086 was still running and the newer state had been drawn.
- Press Step, type an address whose state is refused, and let the Step's older state arrive last. It is rightly drawn, but it clears the refusal's message, so nothing says why the address typed is not shown.

What to do in the second case is a choice: a run that cannot read a state may be right to stop. Then the line should say so once, and not be read as being about the address.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-626, whose patch numbers the questions refresh asks. No claim is made here, because the claim check allows a file one open ticket.

Done when a test holds a Step's and a Run's state, draws a newer one, refuses the older, and finds no error about a state nobody needs any more; and when a refused address still has its message after an older state is drawn. Each fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped in the OH-642/OH-643 batch: the fix needs webui/static/emulator.js, which OH-536 (in-progress) claims today, and it goes in after OH-626's patch in that file's queue. Take it once OH-536 is done and the queue ahead of it has landed. Nothing was changed or tried here.

**Note 2026-12-25:** Taken again. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-626's local branch oh-626-owner (42bdeff1), which waits for the same file.

## Milestones

- [x] 1. A test holds the state a Step asked for, draws a newer one, refuses the older, and finds no error and the newer state still up. It fails without the fix.
- [x] 2. The same with a Run: it goes on, as the newer state says the 8086 does, and ends by itself without an error. It fails without the fix.
- [x] 3. A refused address still has its message after an older state is drawn, and a state asked for later clears it. The first half fails without the fix.
- [x] 4. A state refused with nothing newer drawn still says so, and still ends a run.
- [x] 5. The whole of tests/webui passes over OH-626's ten patches on current master, or fails only where that fails without this change.
- [x] 6. An opus reviewer who did not write it approves the change.

## The fix

In `refresh` in webui/static/emulator.js, a refused question is no longer an error when a state asked for after it has been drawn, or when a board has the panes. The caller gets the newer state instead, so a run goes on for as long as that state says the 8086 is running. That settles the choice above: a run stops only at a refusal with nothing newer drawn, and then the line says why.

`refresh` also remembers the question refused last. An older state drawn after it leaves the detail line as it was, and the next state asked for clears it as before.

### What was checked

- Three tests in tests/webui/test_refused_state_load.py fail without the fix, one for each case above, and a fourth guards that a refusal with nothing newer drawn is still reported and still ends a run. They run on a page for each of the two board Loads and Build.
- Eight single changes to the fix, each caught.
- The whole of tests/webui in the copy, over OH-626's ten patches on master at b4b08371, run in four parts: 1143 passed, 353 skipped, 9 expected failures, none failed. check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. The three checks that need PICSimLab's source were not run.
- An opus reviewer who did not write it approved it. In 20000 random orders of answers and refusals, an older refusal changed the line 3756 times and ended a run 391 times before the fix, and neither happened after it. A newer refusal's message was lost 2535 times before and 95 after.
- OH-455's two commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch go on over it without conflict, and test_refused_state_load.py passes with all three. Three tests in test_board_reset.py fail then, as many as OH-626 records for OH-590's closed `<details>`; the cause was not looked at again.

It was not tried in a real browser.

### What it does not cover

- With three or more questions out and two of them refused out of order, the line can still lose the newest refusal's message, or keep an older one until the next state is drawn. Those are the 95 above, and 16 more. No test pins which.
- An older question refused after a newer one was refused too, with nothing newer drawn, is still reported.
- An error from /api/step or /api/run can still be cleared by an older state drawn after it, as before.
- A refused Reset says nothing, before and after: OH-646. The Run and Step keys act on the 8086 while a board is loaded: OH-647.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624 and OH-626, in that order; this patch sits on top of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-642 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-642-owner`, d98574aa, or take the patch out of this file and `git apply --3way` it. That branch holds the ten earlier patches too, on master at b4b08371.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index 65309c29..f5edc15c 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -6,7 +6,9 @@
 # pressed once a Step or the 8086's Load has stopped the clock is Stop (OH-595).
 # The 8086's Load pressed while a board's is out keeps the panes (OH-596), and
 # a board's pressed while the 8086's is out keeps them too (OH-624). An older
-# answer about the 8086 is not drawn over a newer one (OH-626).
+# answer about the 8086 is not drawn over a newer one (OH-626), and an older
+# refusal is not reported over one, nor a newer refusal lost to an older answer
+# (OH-642).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -95,7 +97,9 @@ GIVES_WAY = [["board-step"], ["board-go", "board-step"],
 #:
 #: And with the 8086 loaded, hold the state a Step asks for, then Step again, or
 #: type an address, or type one whose state is refused, and let the first go. Then
-#: hold a Run's state, type an address, let it go, and let the run end.
+#: hold a Run's state, type an address, let it go, and let the run end. And with
+#: the held state refused instead of let go: over a newer one, over nothing newer,
+#: and over a board.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -242,8 +246,9 @@ globalThis.fetch = async (url, options = {}) => {
     // A Step asks for one byte first, for the registers it moves from.
     if (asked.get("len") === "1") return answer;
     askedAt.push(at);
-    await sampleStateHeld?.shut;
-    return answer;
+    // Opened with a reason, the held state is refused for it.
+    const reason = await sampleStateHeld?.shut;
+    return reason ? says400(reason) : answer;
   }
   if (url === "/api/step" || url === "/api/run") {
     sampleSteps += 1;
@@ -641,16 +646,47 @@ for (const [name, then] of [["step", () => tap("step")],
   await quiet();
   after[`8086 step, then ${name}`] = { before, after: shown(), steps: 86 + sampleSteps };
 }
-await tap("load");
-const heldRun = await holdState("run");
-typeAddress("0x300");
+await tap("step");
 await quiet();
-heldRun.open();
+after["8086 step after a refused address"] = shown();
+for (const [name, then] of [["step", () => tap("step")],
+                            ["address", () => typeAddress("0x300")],
+                            ["nothing", () => {}]]) {
+  await tap("load");
+  const held = await holdState("step");
+  then();
+  await quiet();
+  const before = shown();
+  held.open("older refused");
+  await quiet();
+  after[`8086 step refused after ${name}`] = { before, after: shown() };
+}
+for (const [name, reason] of [["8086 run, then address"],
+                              ["8086 run refused after address", "older refused"]]) {
+  await tap("load");
+  const held = await holdState("run");
+  typeAddress("0x300");
+  await quiet();
+  held.open(reason);
+  await quiet();
+  const during = shown();
+  sampleOver = true;
+  await quiet();
+  after[name] = { during, after: shown(), steps: 86 + sampleSteps };
+  sampleOver = false;
+}
+await tap("load");
+const alone = await holdState("run");
+alone.open("older refused");
 await quiet();
-const during8086 = shown();
-sampleOver = true;
+after["8086 run refused after nothing"] = shown();
+await tap("load");
+const overtaken = await holdState("step");
+await press("again");
+const beforeRefusal = shown();
+overtaken.open("older refused");
 await quiet();
-after["8086 run, then address"] = { during: during8086, after: shown(), steps: 86 + sampleSteps };
+after["8086 step refused after board"] = { before: beforeRefusal, after: shown() };
 console.log(JSON.stringify(after));
 """
 
@@ -962,13 +998,44 @@ def test_an_8086_state_is_drawn_when_the_newer_one_was_refused(seen):
         assert told["after"]["count"] == f"{told['steps']} steps", (button, told)
 
 
+def test_a_refused_address_keeps_its_message_over_an_older_state(seen):
+    """Before OH-642 the older state cleared it, and nothing said why the address
+    typed was not shown. The next state asked for clears it."""
+    for button, *_ in LOADS:
+        told = seen[button]["8086 step, then refused address"]
+        assert told["before"]["detail"] == "state refused", (button, told)
+        assert told["after"]["detail"] == "state refused", (button, told)
+        assert seen[button]["8086 step after a refused address"]["detail"] == "", button
+
+
 def test_an_8086_run_goes_on_past_a_state_it_did_not_draw(seen):
-    """The run asks `refresh` whether the 8086 still runs, drawn or not."""
+    """The run asks `refresh` whether the 8086 still runs, drawn or not. Before
+    OH-642 it ended where that state was refused, though a newer one was up."""
+    for button, *_ in LOADS:
+        for name in ("8086 run, then address", "8086 run refused after address"):
+            told = seen[button][name]
+            assert told["during"]["toolbar"] == [False, True, False], (button, name, told)
+            assert told["during"]["detail"] == "", (button, name, told)
+            end = told["after"]
+            assert end["count"] == f"{told['steps']} steps", (button, name, told)
+            assert (end["status"], end["detail"]) == ("halted", ""), (button, name, told)
+            assert end["toolbar"] == [True, True, True], (button, name, told)
+            assert end["memory"].startswith("00300"), (button, name, told)
+
+
+def test_an_older_8086_refusal_is_not_reported_over_a_newer_state(seen):
+    """Before OH-642 the line said why a state nobody needed any more was refused."""
+    for button, *_ in LOADS:
+        for then in ("step", "address", "board"):
+            told = seen[button][f"8086 step refused after {then}"]
+            assert told["before"]["detail"] == "", (button, then, told)
+            assert told["after"] == told["before"], (button, then, told)
+
+
+def test_an_8086_refusal_with_nothing_newer_drawn_is_reported(seen):
     for button, *_ in LOADS:
-        told = seen[button]["8086 run, then address"]
-        assert told["during"]["toolbar"] == [False, True, False], (button, told)
-        end = told["after"]
-        assert end["count"] == f"{told['steps']} steps", (button, told)
-        assert (end["status"], end["detail"]) == ("halted", ""), (button, told)
-        assert end["toolbar"] == [True, True, True], (button, told)
-        assert end["memory"].startswith("00300"), (button, told)
+        told = seen[button]["8086 step refused after nothing"]["after"]
+        assert told["detail"] == "older refused", (button, told)
+        ended = seen[button]["8086 run refused after nothing"]
+        assert ended["detail"] == "older refused", (button, ended)
+        assert ended["toolbar"] == [False, False, True], (button, ended)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index e7c1f223..485f1ea7 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -216,9 +216,13 @@ let panes = "i8086";
 /** Every 8086 state asked for to be drawn is numbered in turn, and `drawn` is
  *  the latest asked for of those that have been. The answers can come in any
  *  order, and one asked for before what is drawn may be a state the 8086 has
- *  left, or of an address no longer watched (OH-626). */
+ *  left, or of an address no longer watched (OH-626). `latest` is the state
+ *  drawn, and `refused` the question refused last, whose error the detail line
+ *  has (OH-642). */
 let asked = 0;
 let drawn = 0;
+let latest = null;
+let refused = 0;
 
 async function refresh(rememberPrevious = true) {
   // The 8086's redraw, and it refuses while a board owns the panes: a run
@@ -228,17 +232,31 @@ async function refresh(rememberPrevious = true) {
   // loop, so `runContinuously` never dereferences the null this returns.
   if (panes !== "i8086") return null;
   const question = ++asked;
-  const state = await api(`/api/state?at=${watching}&len=256`);
+  let state;
+  try {
+    state = await api(`/api/state?at=${watching}&len=256`);
+  } catch (error) {
+    // Nobody needs a state older than the one drawn, or a board's panes an
+    // 8086 state, so neither is an error. A run goes by the newer state.
+    if (panes !== "i8086") return null;
+    if (question < drawn) return latest;
+    refused = question;
+    throw error;
+  }
   // And a board can have been drawn while the answer was on its way (OH-624).
   if (panes !== "i8086") return null;
   // Not drawn, but still answered: `runContinuously` reads its status.
   if (question < drawn) return state;
   drawn = question;
+  latest = state;
+  const said = $("detail").textContent;
   renderRegisters(state.registers);
   renderFlags(state.flags);
   renderListing(state.disassembly);
   renderMemory(state.memory);
   renderStatus(state);
+  // A newer question's refusal still says why its state is not the one shown.
+  if (question < refused) $("detail").textContent = said;
   if (rememberPrevious) previous = state.registers;
   return state;
 }
```

**Note 2026-12-25:** Blocked on OH-536, which holds webui/static/emulator.js, and on the ten patches before this one, OH-503 to OH-626. The fix is written, tested and approved: local branch `oh-642-owner`, commit d98574aa, files webui/static/emulator.js and tests/webui/test_refused_state_load.py. The patch is above.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-626 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
