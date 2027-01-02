---
id: OH-663
title: A refused 8086 Step or address over an ended run's late answer loses its reason
status: blocked
priority: P2
owner: worker/oh-663
created: '2026-12-26'
---

Found by OH-657's reviewer, and reproduced on 2026-12-26 in a copy of the probe of tests/webui/test_refused_state_load.py, over OH-657's patch, with each of the three ways the probe loads a board.

Press Run in webui/static/emulator.js's page and end it with Escape while its burst is out. Then press Step, or change the memory address, and have it refused. The detail line says why. Then the run's burst is answered, its redraw is the newest, and it blanks the detail line. So the refusal is gone before it can be read.

Since OH-650 the 8086's Reset and Load wait for the presses before them, and since OH-657 so does Run. A Step and an address do not. OH-658 is to have a Step wait for a Reset or a Load that is out, but not for a burst, because a Step pressed during a run steps at once (OH-662 is about that). So this needs its own answer: for example, wait only for a run that has already ended, or have an ended run's last redraw leave a newer refusal alone.

The reviewer also saw that a Step pressed during a run can blank that run's own refusal. I did not run that one.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-657, whose patch is in its ticket and on the local branch oh-657-owner. No claim is made here, because the claim check allows a file one open ticket.

Done when a test ends a run with Escape while its burst is out, has a Step and then an address refused, lets the burst go, and finds the refusal still on the detail line; that a later press that is taken still clears it; and that it fails without the fix.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branch oh-657-owner, which holds the earlier patches waiting for the same file.

## Milestones

- [x] 1. A test ends a run with Escape while its burst is out, has a Step refused, lets the burst go, and finds the refusal still on the detail line. It fails without the fix.
- [x] 2. The same for an address, and it fails without the fix.
- [x] 3. A test finds that a later press that is taken clears each refusal.
- [x] 4. In a real Chromium on the served page, each refusal is still up after the ended run's late answer, and is not without the fix.
- [x] 5. The whole of tests/webui passes over OH-657's patch and the ones under it, or fails only where that fails without this change.
- [x] 6. The other patches waiting for the same file still go on over it, or their conflicts are named in this ticket.
- [x] 7. An opus reviewer who did not write it approves the change.

## The fix

Once a run has ended, and until its last redraw is drawn, a Step and the redraw for an address typed in the memory panel wait for every press before them (`ended8086`). Their refusal is then written after the redraws that used to blank it.

- A run still going is not waited for: a Step pressed during one steps at once, as before.
- A Step with a Reset or a Load out waits for that instead (OH-658), and is dropped with it if it is refused.
- An address with a Reset or a Load out goes at once, as before: OH-664.
- Once the ended run is done, nothing waits for it (`ran8086` is let go).

Two shorter rules are wrong. Waiting for every earlier press at all times fails three tests of OH-626 and OH-642, because presses that overlap would then no longer overlap. Waiting for the ended run alone lets a Step and an address behind it go together, and the Step's redraw clears the address's refusal: the reviewer found that one.

### What was checked

All over OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, OH-646, OH-649, OH-650, OH-652, OH-657 and OH-658.

- tests/webui/test_run_loops.py and tests/webui/test_refused_state_load.py: 44 passed. With the page as it was, three of the four new tests fail. The fourth, an address behind a refused Reset or Load, passes either way and holds the choice of what not to wait for.
- Mutations: 10, all caught by those two files.
- Real Chromium on the served page: with the fix the reason for a refused Step and for a refused address is up after the ended run's late answer, and a later address that is taken clears each. Without it each reason shows at once and is blank after the late answer.
- The whole of tests/webui: 1164 passed, 353 skipped, 9 expected failures, none failed. The skips are for tools and builds this copy does not have. tests/rules: 1060 passed, 392 skipped, 1 expected failure.
- check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass.
- An opus reviewer who did not write it approved 2fe8e4b9, then the change made for their findings, 07ff70d5. 4ed34af7 differs from that in one comment, which they asked for. In 12000 random orders of presses, half of them with random delays, none hung or left a stale view. In 204 the page kept a refusal it used to lose. In 42 it lost one it used to keep: 35 are the first item below, and of the other 7 the reviewer read three, all the second item.

Two older tests changed. In test_refused_state_load.py the address is typed through `holdState`, because it asks for its state a moment later than it did. In test_run_loops.py's test of a run ended between two bursts, the address is now typed before Escape, because one typed after it waits for the frame that test holds back. That second change hides one thing the page now does differently: the third item below.

### What it does not cover

- The ended run's own refusal, if its burst is refused, is cleared by a Step or an address that waited for it, once that is taken. The page used to keep it. A choice: it was pressed later and it was taken.
- Run, Escape, a Step, then an address in the few requests between the ended run's last redraw and the Step's, and refused: the Step's redraw clears the reason. The page used to keep it, as the Step had not waited. About 1 random order in 1700 did this. Two presses that overlap with no run about lose a reason in the same way, before and after this.
- After Escape or Stop, a Step or an address shows nothing until the ended run's burst is answered, or its next frame comes. A burst is one request, so that is short unless the server is slow. An address typed after Escape used to turn Run back on early; now Run stays off and Stop on until the ended run is done.
- Run, Reset, Escape, then a Step that is refused can still lose its reason, but only when the run's final state is answered after the Step's requests.
- A Step or an address refused while a run is going is still blanked by that run's next redraw, as before. That includes Run, Escape, Run again, and then the Step.
- An address typed while a Reset or a Load waits: OH-664.

### To land it

1. Land the patches named under "What was checked" first. The Step's part uses OH-658's `replacing8086`.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-26 OH-536 does, lent by OH-161), then `tickets.py set OH-663 --touch webui/static/emulator.js tests/webui/test_run_loops.py tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-663-owner`, 4ed34af7, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

How it goes with the other waiting patches, each tried alone with this one, with the two test files passing:

- OH-659, OH-455's two commits, OH-471's emulator.js part and OH-591's patch go on over it without conflict.
- **OH-653** conflicts in two comments and at the Load listener, all with OH-657 and OH-658. The local branch `oh-653-over-663`, aa85c617, has it resolved.
- **OH-656** conflicts at the address listener and in test_run_loops.py. The local branch `oh-656-over-663`, 6bf0bd91, has it resolved.
- **OH-664** (196bc523): this one over it and OH-657 conflicts in test_run_loops.py only. The local branch `oh-663-over-664-r2`, d1721fa7, has it resolved by keeping both sides. It replaces `oh-663-over-664`, f0857f94, which holds an earlier form of this fix.
- **OH-655** (from `oh-655-over-650`) conflicts only in the opening comment of test_refused_state_load.py, with OH-657. OH-657's ticket has the wording.
- OH-651 conflicts with OH-650 and OH-652 themselves, and that was not resolved here. OH-660 stands on OH-651, so it was not tried. OH-661 and OH-662 were still being worked on.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index 3d54c2c9..062458bc 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -686,6 +686,11 @@ for (const [name, then] of [["step", () => tap("step")],
 await tap("step");
 await quiet();
 after["8086 step after a refused address"] = shown();
+// A run that is over holds back nothing pressed from here on (OH-663).
+sampleOver = true;
+await tap("run");
+await quiet();
+sampleOver = false;
 for (const [name, then] of [["step", () => tap("step")],
                             ["address", () => typeAddress("0x300")],
                             ["nothing", () => {}]]) {
@@ -751,12 +756,7 @@ const leave = {
   "run's state": () => holdState("run"),
   "step's state": () => holdState("step"),
   "first load's state": () => holdState(null, () => vm.runInContext(firstLoad, page)),
-  "address's state": async () => {
-    const held = sampleStateHeld = gate();
-    typeAddress("0x300");
-    sampleStateHeld = null;
-    return held;
-  },
+  "address's state": () => holdState(null, () => typeAddress("0x300")),
   "burst, and an address done since": async () => {
     const held = await leave.burst();
     typeAddress("0x200");
diff --git a/tests/webui/test_run_loops.py b/tests/webui/test_run_loops.py
index 9958227d..e7158850 100644
--- a/tests/webui/test_run_loops.py
+++ b/tests/webui/test_run_loops.py
@@ -1,5 +1,6 @@
-# OpenHardware — however the 8086's Run is pressed, one loop runs it (OH-652), and
-# a Step pressed after Reset or Load goes after it (OH-658).
+# OpenHardware — however the 8086's Run is pressed, one loop runs it (OH-652), a
+# Step pressed after Reset or Load goes after it (OH-658), and an ended run's late
+# answer does not clear the refusal of a Step or an address (OH-663).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -35,9 +36,10 @@ REPLACES = {"reset": "reset", "load": "load", "first load": "load"}
 #: panel's, whose change redraws the page, or "answer" or "refuse" for the burst
 #: that has been out longest. "hold" keeps the frames the page asks for from
 #: coming, and "frame" lets them come again. "first load" is the load the page does
-#: on its own when it opens. "refuse reset" and "refuse load" refuse the next one,
-#: and "hold load" has the next answered as a burst is. With ASKED it prints
-#: instead what each move had the page ask of the 8086, and the detail line.
+#: on its own when it opens. "refuse reset", "refuse load" and "refuse step" refuse
+#: the next one, "refuse address" the next state that no run or Step asks for, and
+#: "hold load" has the next answered as a burst is. With ASKED it prints instead
+#: what each move had the page ask of the 8086, and the detail line.
 PROBE = r"""
 import { readFileSync } from "node:fs";
 import vm from "node:vm";
@@ -83,12 +85,16 @@ const routes = {
     return new Promise((answer) => out.push({ answer: () => answer({}) }));
   },
   "/api/reset": unless("reset"),
-  "/api/step": () => ({}),
+  "/api/step": unless("step"),
   "/api/run": () => new Promise((answer, refuse) => out.push({
     answer() { registers.ax += 1; answer({ steps: 20000 }); }, refuse })),
-  "/api/state": () => ({ status: "running", steps: 0, detail: "",
-    registers: { ...registers }, flags: {}, disassembly: [],
-    memory: { address: 512, bytes: [] } }),
+  "/api/state": () => {
+    // A run, a Step and an address ask for the same state, so by who asks.
+    if (!/runContinuously|stepOnce/.test(new Error().stack)) unless("address")();
+    return { status: "running", steps: 0, detail: "",
+      registers: { ...registers }, flags: {}, disassembly: [],
+      memory: { address: 512, bytes: [] } };
+  },
 };
 
 const source = readFileSync(SCRIPT, "utf-8");
@@ -204,6 +210,47 @@ def test_a_step_pressed_during_a_run_goes_at_once(tmp_path):
     assert [asked for asked, _ in seen] == [["run"], ["step"]], seen
 
 
+def test_a_step_or_address_refused_over_an_ended_run_says_why(tmp_path):
+    """Before OH-663 the ended run's last redraw cleared the reason. What is
+    pressed next and taken still clears it."""
+    # A run's own redraw is not what "refuse address" refuses.
+    assert play(tmp_path, ["click"], ["refuse address", "answer"], asked=True)[-1] == [
+        ["run"], ""]
+    for pressed in ("step", "address"):
+        # Ended with its burst out, or while it waits for the frame before the next.
+        for ended, late in ((["Escape"], "answer"), (["hold", "answer", "Escape"], "frame")):
+            for then in ("step", "address"):
+                # Then Run pressed twice, where the second starts nothing and is done
+                # at once, and one run pressed over another and outlasting it.
+                for runs in ([["click"]], [["click", "click"]],
+                             [["click"], ["Escape", "click"], ["answer"]]):
+                    seen = play(tmp_path, *runs, ended, [f"refuse {pressed}", pressed],
+                                [late], [then], asked=True)
+                    assert [detail for _, detail in seen[-2:]] == [f"{pressed} refused", ""], (
+                        pressed, late, then, runs, seen)
+
+
+def test_an_address_refused_behind_a_step_over_an_ended_run_says_why(tmp_path):
+    """Both wait for the run, and the Step's redraw is not drawn after the refusal."""
+    seen = play(tmp_path, ["click"], ["Escape", "step", "refuse address", "address"],
+                ["answer"], asked=True)
+    assert seen[-1] == [["step"], "address refused"], seen
+
+
+def test_a_run_pressed_after_a_step_that_waits_for_the_last_run_goes_after_it(tmp_path):
+    seen = play(tmp_path, ["click"], ["Escape", "step", "click"], ["answer"], asked=True)
+    assert [asked for asked, _ in seen] == [["run"], [], ["step", "run"]], seen
+
+
+def test_an_address_typed_behind_a_refused_reset_or_load_leaves_its_reason(tmp_path):
+    """It does not wait for the run they ended, or its state would be drawn after
+    the refusal, and clear it."""
+    for button, work in REPLACES.items():
+        seen = play(tmp_path, ["click"], [f"refuse {work}", button], ["address"],
+                    ["answer"], asked=True)
+        assert seen[-1] == [[work], f"{work} refused"], (button, seen)
+
+
 def test_a_run_ended_with_its_burst_out_gives_way_to_the_next(tmp_path):
     """The new run waits for its burst's answer to be drawn (OH-657). The old one
     does not end the new run, and neither it nor Reset leaves a snapshot for the
@@ -221,7 +268,7 @@ def test_a_run_ended_between_two_bursts_asks_for_no_more(tmp_path):
     """Ended while it waits for the frame before its next burst, with Run pressed
     again before that comes or not. A redraw is what turns Run back on."""
     for press in PRESSES:
-        ended = [[press], ["hold", "answer"], ["Escape", "address"]]
+        ended = [[press], ["hold", "answer"], ["address", "Escape"]]
         seen = play(tmp_path, *ended, ["frame"])
         assert [bursts for bursts, *_ in seen] == [1, 0, 0, 0], (press, seen)
         assert [going for _, going, _ in seen] == [False, True, False, False], (press, seen)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 6cfa4baf..2b54cc84 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -288,15 +288,32 @@ function replace8086(work) {
   return done;
 }
 
+/** Every press up to the 8086's last Run, that run's last redraw among them, while
+ *  any is out. */
+let ran8086 = null;
+
+/** What a Step or an address waits for over a run that has ended: every press before
+ *  it, as that run's last redraw, or a press behind it, would clear their refusal
+ *  (OH-663). Over a run still going, or none, they go at once. */
+const ended8086 = () => (running || !ran8086 ? null : pressed8086);
+
 /** Waits for a Reset or a Load pressed before it, and is refused with it, but not
- *  for a run, which it steps along with (OH-658). */
+ *  for a run it steps along with (OH-658). What it waits for is settled as it is
+ *  pressed: read later, that would be this press itself, or one waiting for it. */
 async function stepOnce() {
-  await replacing8086;
+  await (replacing8086 ?? ended8086());
   previous = (await api("/api/state?at=0&len=1")).registers;
   await api("/api/step", {});
   await refresh(false);
 }
 
+/** Draw the address typed. With a Reset or a Load out it waits for nothing: right
+ *  behind them, its state would clear their refusal (OH-664 is about that). */
+async function drawAddress() {
+  if (!replacing8086) await ended8086();
+  await refresh(false);
+}
+
 /** Run in bounded bursts, redrawing between them.
  *
  *  Not one long request: a program with a loop that never exits would hold
@@ -1536,7 +1553,12 @@ function wire() {
   $("tab-targets").addEventListener("click", () => showView("targets"));
 
   $("step").addEventListener("click", () => press8086(stepOnce()));
-  $("run").addEventListener("click", () => press8086(runContinuously()));
+  $("run").addEventListener("click", () => {
+    press8086(runContinuously());
+    // Not that press alone: Run pressed again while a run is going is done at once.
+    const run = ran8086 = pressed8086;
+    run.then(() => { if (ran8086 === run) ran8086 = null; });
+  });
   $("stop").addEventListener("click", () => { running = false; });
   $("reset").addEventListener("click", async () => {
     running = false;
@@ -1600,7 +1622,7 @@ function wire() {
     }
     $("memnote").textContent = "";
     watching = parsed;
-    press8086(refresh(false));
+    press8086(drawAddress());
   });
 
   document.addEventListener("keydown", (event) => {
```

**Note 2026-12-26:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161; checked with tickets.py owner today). The fix is written, tested and reviewed: local branch `oh-663-owner`, commit 4ed34af7, files webui/static/emulator.js, tests/webui/test_run_loops.py and tests/webui/test_refused_state_load.py. It goes in after OH-657 and OH-658, by "To land it" above. Nothing of it is on master, and no claim is made here.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-657 to be done, OH-658 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-657 to be done, OH-658 to be done, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
