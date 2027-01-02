---
id: OH-656
title: An 8086 run can mark registers against the last run's or Reset's snapshot
status: blocked
priority: P2
owner: worker/oh-656
created: '2026-12-25'
---

Found by OH-652's reviewer, and reproduced on 2026-12-25 in a copy of the probe of tests/webui/test_run_loops.py, over OH-652's patch and again with OH-650's under it. The reviewer found it without OH-652's patch too.

`runContinuously` in webui/static/emulator.js clears `previous` as it starts, so that no register is marked as moved during a run. The last redraw of an ended run, and Reset's, set `previous` when their state is answered. When Run is pressed while that state is still out, it is set after the new run cleared it, and from its next redraw on every register that differs from that snapshot stays marked for the whole run.

Two ways there: Run, Escape, the burst and its redraw answered, Run pressed while the ended run's last /api/state is out; and Reset, then Run before Reset's state is answered.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-652. No claim is made here, because the claim check allows a file one open ticket. The reviewer's suggestion, not tried: set `previous` after a redraw only while nothing is running.

Done when a test plays both ways and finds no register marked in the new run; that a Step after a run still marks what it moved; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-656 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (lent by OH-161; checked with tickets.py owner). Nothing is claimed or written. It goes in after OH-652, whose patch is on the local branch oh-652-owner and has not landed.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-652's local branch, which waits for the same file.

## Milestones

- [x] 1. A test presses Run while the ended run's last state is out, and finds no register marked in the new run. It fails without the fix.
- [x] 2. A test presses Reset, then Run before Reset's state is answered, and finds no register marked in the new run. It fails without the fix.
- [x] 3. A test finds that a Step after a run marks what it moved, and only that.
- [x] 4. In a real Chromium on the served page, both ways mark registers without the fix and none with it.
- [x] 5. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [x] 6. An opus reviewer who did not write it approves the change.

## The fix

Only a Step now sets `previous`, and Run, Reset and Load clear it. `refresh()` no longer keeps the state it draws, so its `rememberPrevious` argument is gone. After a run, a Reset or a Load, what it kept only ever equalled what was on the screen, so no mark is lost by it.

The suggestion in the body, to set `previous` after a redraw only while nothing is running, was not taken: by reading, it still leaves a snapshot behind for Run, Escape, Run, Escape.

Load had the same fault as Reset, which the body does not say. The fix and the test cover it.

## What was checked

All over OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, OH-649, OH-646, OH-650 and OH-652.

- tests/webui/test_run_loops.py: 6 passed. With the page as it was, 2 fail, on `ax` marked in the new run. Each of the three ways (after a run, Reset, Load), with each of the three ways to press Run, marks `ax` without the fix and nothing with it.
- Mutations: taking the clearing of `previous` out of Run, Reset or Load each fails the Step test. So did a Step that keeps nothing, and a redraw that keeps its state again fails the others.
- Real Chromium on the served page, with a program that never ends: after the end of a run, and after Reset, 5 of 6 redraws of the new run were marked without the fix, and 0 of 6 with it. A Step after it still marked registers. Load was not tried there. This ran on the first version of the commit; only a comment in emulator.js changed after it.
- The whole of tests/webui: 1156 passed, 353 skipped, 9 expected failures, none failed. Without this commit: 1154, 353 and 9. The skips are for tools and builds this copy does not have.
- check_deltas, check_banned_symbols, check_licenses, check_board_claims and check_facts pass. check_layering, check_board_contract and check_part_schemas skip, having no PICSimLab source here.
- An opus reviewer who did not write it approved f985d092. Its four minor findings on the version before are taken: three in the commit, one in OH-662.

## What it does not cover

- A Step pressed during a run marks registers for the rest of it: OH-662. This patch makes those marks last longer, until the next Step, Run, Reset or Load.
- A Step whose state is still out when Run is pressed marks registers for the whole of the new run, with and without this patch. OH-657's patch mends it: the probe finds the mark gone at the new run's first redraw.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, OH-649 and OH-652; this patch needs OH-652's test file. OH-646 and OH-650 are under it on the branch.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-656 --touch webui/static/emulator.js tests/webui/test_run_loops.py`.
3. Cherry-pick the last commit of the local branch `oh-656-owner`, f985d092, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

How it goes with the other waiting patches:

- **OH-657** (d4a471e1 on 2026-12-25; it may still change): emulator.js merges, test_run_loops.py conflicts. The local branch `oh-656-over-657`, 3c524c4e, has it resolved: this side of both conflicts, with the bursts `[1] * 6` and `[1, 0, 0, 0, 1]`, as Run then waits for the old burst. 37 passed there in test_run_loops.py and test_refused_state_load.py. **With OH-657's page alone all 6 tests pass**, so once OH-657 is in, its waiting already cures the ways this ticket names, and this patch only takes out the snapshot behind them. It is then worth landing for that and for its tests, and is no longer urgent.
- OH-655 (from `oh-655-over-650`) goes under it, and OH-455's two commits, OH-471's emulator.js part and OH-591's patch go on over it, without conflict. 38 passed there in test_run_loops.py, test_refused_state_load.py and test_register_marks.py.
- OH-651 conflicts with OH-652 itself, in `runContinuously`, and that was not resolved here.

## The patch

```diff
diff --git a/tests/webui/test_run_loops.py b/tests/webui/test_run_loops.py
index f9382966..e7dd8cfa 100644
--- a/tests/webui/test_run_loops.py
+++ b/tests/webui/test_run_loops.py
@@ -30,7 +30,8 @@ ENDS = ["Escape", "reset"]
 #: move is a way to press Run, a button's id, a key, "address" for the memory
 #: panel's, whose change redraws the page, or "answer" or "refuse" for the burst
 #: that has been out longest. "hold" keeps the frames the page asks for from
-#: coming, and "frame" lets them come again.
+#: coming, and "frame" lets them come again. After "late" each state asked for is
+#: held as well, and "state" answers the one that has been out longest.
 PROBE = r"""
 import { readFileSync } from "node:fs";
 import vm from "node:vm";
@@ -60,16 +61,21 @@ const registers = Object.fromEntries(
    "ip", "flags"].map((name) => [name, 0]));
 const out = [];
 let held = null;
+let late = null;
 const routes = {
   "/api/samples": () => ({ samples: [
     { name: "a sample", hex: "40", watch: 512, listing: [] }] }),
   "/api/load": () => ({}),
   "/api/reset": () => ({}),
+  "/api/step": () => { registers.bx += 1; return {}; },
   "/api/run": () => new Promise((answer, refuse) => out.push({
     answer() { registers.ax += 1; answer({ steps: 20000 }); }, refuse })),
-  "/api/state": () => ({ status: "running", steps: 0, detail: "",
-    registers: { ...registers }, flags: {}, disassembly: [],
-    memory: { address: 512, bytes: [] } }),
+  "/api/state": () => {
+    const state = { status: "running", steps: 0, detail: "",
+      registers: { ...registers }, flags: {}, disassembly: [],
+      memory: { address: 512, bytes: [] } };
+    return late ? new Promise((answer) => late.push(() => answer(state))) : state;
+  },
 };
 
 vm.runInNewContext(readFileSync(SCRIPT, "utf-8"), {
@@ -94,8 +100,10 @@ const move = (name) => {
   else if (name === "refuse") out.shift().refuse(new Error("refused"));
   else if (name === "hold") held = [];
   else if (name === "frame") { held.forEach(setImmediate); held = null; }
+  else if (name === "late") late = [];
+  else if (name === "state") late.shift()();
   else if (name === "click") $("run").click();
-  else if (["stop", "reset"].includes(name)) $(name).click();
+  else if (["stop", "reset", "load", "step"].includes(name)) $(name).click();
   else if (name === "address") { $("at").value = "512"; $("at").handlers.change(); }
   else keydown({ key: name, target: element(), preventDefault() {} });
 };
@@ -107,7 +115,8 @@ for (const step of JSON.parse(MOVES)) {
   step.forEach(move);
   await quiet();
   seen.push([out.length, !$("stop").disabled, $("registers").children
-    .filter((cell) => cell.classes.includes("moved")).length]);
+    .filter((cell) => cell.classes.includes("moved"))
+    .map((cell) => cell.children[0].textContent)]);
 }
 console.log(JSON.stringify(seen));
 """
@@ -150,8 +159,7 @@ def test_a_run_ended_with_its_burst_out_gives_way_to_the_next(tmp_path):
                         ["answer"])
             assert [bursts for bursts, *_ in seen] == [1, 1, 2, 1, 1, 1], (press, end, seen)
             assert [going for _, going, _ in seen[3:]] == [True] * 3, (press, end, seen)
-            if end == "Escape":  # Reset takes a snapshot of its own.
-                assert [marked for *_, marked in seen[3:]] == [0] * 3, (press, seen)
+            assert [marked for *_, marked in seen[3:]] == [[]] * 3, (press, end, seen)
 
 
 def test_a_run_ended_between_two_bursts_asks_for_no_more(tmp_path):
@@ -164,3 +172,27 @@ def test_a_run_ended_between_two_bursts_asks_for_no_more(tmp_path):
         assert [going for _, going, _ in seen] == [False, True, False, False], (press, seen)
         seen = play(tmp_path, *ended, [press], ["frame"])
         assert [bursts for bursts, *_ in seen] == [1, 0, 0, 1, 1], (press, seen)
+
+
+def test_a_run_marks_nothing_against_a_state_that_was_out_as_it_began(tmp_path):
+    """Run pressed while the last state of the run before it, or Reset's or Load's,
+    is still out (OH-656). Each burst moves a register."""
+    before = {"a run": [["click"], ["late", "Escape", "answer"], ["state"]],
+              "reset": [["late", "reset"]], "load": [["late", "load"]]}
+    for press in PRESSES:
+        for what, steps in before.items():
+            seen = play(tmp_path, *steps, [press], ["state"],
+                        ["answer"], ["state"], ["answer"], ["state"])
+            assert seen[-1][:2] == [1, True], (press, what, seen)
+            assert [marked for *_, marked in seen] == [[]] * len(seen), (press, what, seen)
+
+
+def test_a_step_after_a_run_marks_what_it_moved(tmp_path):
+    """And not what the run moved. A redraw with nothing moved keeps the mark, and
+    the next run, Reset or Load drops it."""
+    for drop in (["click"], ["answer"]), (["reset"],), (["load"],):
+        seen = play(tmp_path, ["click"], ["Escape", "answer"], ["step"], ["address"],
+                    *drop)
+        marks = [marked for *_, marked in seen]
+        assert marks[:4] == [[], [], ["bx"], ["bx"]], (drop, seen)
+        assert marks[-1] == [], (drop, seen)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index c4d0a5bb..0c13602d 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -8,8 +8,8 @@
 // the screen shows.
 //
 // The one piece of state kept here rather than asked for is `previous`, the
-// last register snapshot -- because "which registers just changed" is a fact
-// about two instants and the server only ever describes one.
+// registers before the last Step -- because "which registers just changed" is a
+// fact about two instants and the server only ever describes one.
 
 "use strict";
 
@@ -71,6 +71,10 @@ const REGISTER_ORDER = [
   "ip", "flags",
 ];
 
+/** The registers before the last Step, which those it moved are marked against.
+ *  Run, Reset and Load clear it, and only a Step sets it: the last redraw of an
+ *  ended run, or of a Reset or a Load, can come after Run was pressed, and what it
+ *  kept would mark registers for the whole of the new run (OH-656). */
 let previous = null;
 
 function renderRegisters(registers) {
@@ -227,7 +231,7 @@ let drawn = 0;
 let latest = null;
 let refused = 0;
 
-async function refresh(rememberPrevious = true) {
+async function refresh() {
   // The 8086's redraw, and it refuses while a board owns the panes: a run
   // burst that was in flight when the board loaded would otherwise land its
   // ax/bx/cx/dx over the board's registers -- the OH-137 desync. `panes`
@@ -260,7 +264,6 @@ async function refresh(rememberPrevious = true) {
   renderStatus(state);
   // A newer question's refusal still says why its state is not the one shown.
   if (question < refused) $("detail").textContent = said;
-  if (rememberPrevious) previous = state.registers;
   return state;
 }
 
@@ -280,7 +283,7 @@ function press8086(work) {
 async function stepOnce() {
   previous = (await api("/api/state?at=0&len=1")).registers;
   await api("/api/step", {});
-  await refresh(false);
+  await refresh();
 }
 
 /** Run in bounded bursts, redrawing between them.
@@ -300,7 +303,7 @@ async function runContinuously() {
   try {
     while (running && run === runs) {
       const result = await api("/api/run", { steps: 20000 });
-      const state = await refresh(false);
+      const state = await refresh();
       if (!running || state.status !== "running" || result.steps === 0) break;
       await new Promise((resolve) => requestAnimationFrame(resolve));
     }
@@ -1584,7 +1587,7 @@ function wire() {
     }
     $("memnote").textContent = "";
     watching = parsed;
-    press8086(refresh(false));
+    press8086(refresh());
   });
 
   document.addEventListener("keydown", (event) => {
```

**Note 2026-12-26:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-656-owner`, commit f985d092, files webui/static/emulator.js and tests/webui/test_run_loops.py. It goes in after OH-652. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-652 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-652 to be done, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
