---
id: OH-662
title: An 8086 Step pressed during a run marks registers for the rest of the run
status: open
priority: P2
owner: worker/oh-662
created: '2026-12-26'
---

Found while OH-656 was fixed, and reproduced on 2026-12-25 with the probe of tests/webui/test_run_loops.py on oh-656-owner. It happens with and without OH-656's patch, and with OH-657's over it.

`stepOnce` in webui/static/emulator.js keeps the registers before a Step in `previous`, for the registers to be marked against. Step stays enabled while a run goes. A Step pressed during a run therefore sets `previous` after the run cleared it, and each later redraw of that run marks every register that differs from that moment. A run is meant to mark nothing.

Shown: Run, one burst answered, Step, then more bursts answered. `bx`, which the Step moved, is marked at once, and `ax`, which the run moves, from the next redraw to the end of the run and after it. OH-656's patch makes the marks last longer: without it, a redraw after the run has ended, such as a change of the memory address, clears them; with it they stay until the next Step, Run, Reset or Load (OH-656's reviewer found this, and the probe shows it).

A Step whose state is still out when Run is pressed is not part of this: OH-657's patch makes Run wait for it, and the probe finds the mark gone there after the new run's first redraw.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-656. No claim is made here, because the claim check allows a file one open ticket. Whether Step should be off during a run, or should leave nothing to mark against, is not decided. OH-658 is about when a Step is asked for, and may touch the same lines.

Done when a test presses Step during a run and finds no register marked in the run's later redraws; that a Step after the run still marks what it moved; and that it fails without the fix.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branch oh-656-owner, which waits for the same file.

## Milestones

- [x] 1. A test presses Step during a run and finds no register marked in the run's later redraws, nor after the run has ended. It fails without the fix.
- [x] 2. A test finds that a Step after that run still marks what it moved, and only that.
- [x] 3. In a real Chromium on the served page, a Step during a run leaves marks in the run's later redraws without the fix and none with it.
- [x] 4. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [x] 5. The other waiting patches for the file still go on with this one, or their conflicts are named in this ticket.
- [x] 6. An opus reviewer who did not write it approves the change.

## The fix

`previous` now also keeps the count of instructions in the state it came with, and how far Steps alone can take the 8086 from there: one more for each Step then on its way. A register is marked only in a state whose count lies between the two. A burst of a run runs up to 20000, so once one has run nothing is marked, during the run or after it. A state older than `previous` marks nothing either. Step stays on during a run, as before.

Three simpler versions fell short, and a test holds each off:

- Clearing `previous` with each burst. The two requests of a Step can overtake a burst's: the state a Step asks for first can be answered after the burst, and `previous` was then set again behind the clearing. OH-665 is why that is not rare.
- No lower bound. A redraw asked for before a burst, and answered after the Step's first state, was marked with what the run had moved.
- Allowing for one Step, or for those out as it was pressed. With the key held, Steps overlap, and some then left no mark.

Having each Step wait for the one before was tried too: a held key then ran at about half its speed and went on after it was let go.

## What was checked

All on 2026-12-26, on the local branch `oh-662-owner`, commit 457d7340, over OH-656's f985d092.

- Eight new tests in tests/webui/test_run_loops.py. Five of them fail without the fix. The other three hold what a simpler fix would break.
- Twelve variants of the code, each put in its place alone, fail at least one test each. Among them: the parent's code; no lower bound; no upper bound; each way of counting the Steps above; a count that a refused Step never leaves; and Run, Reset and Load not clearing `previous`.
- In a real Chromium on the page emulator_server.py serves, over an endless loop: without the fix 9 of the 10 redraws after a Step were marked, and `ax`, `bx` and `flags` after the run had ended. With it none of 11 was, nor was anything after the run; an earlier version of the fix marked 2, the Step's own, before the next burst was drawn. A Step after the run marked `ax`, `ip` and `flags`, which is what it moved, either way.
- In Chromium with Run, Step and Escape pressed at random moments: marks were left after 38 of 60 runs without the fix, and after 0 of 120 with it.
- In Chromium with the Step key held for 60 presses at 33 ms, eight times: 480 instructions ran with the fix and without. A mark was left after 8 of 8 holds with it, and after 7 of 8 without.
- The whole of tests/webui passes, run in six parts: 1134 passed, 383 skipped, 9 expected failures. The skips are for what the copy did not have: PICSimLab, compilers, the vendors' pin files and the board models.

- An opus reviewer who did not write it rejected two earlier versions, for a Step's first state that came late and for a missing lower bound with a held key, and approved 161590e4. Its own random orders of presses and answers, 6000 of them, left no wrong mark. This commit differs from that one only in two comments it asked to have clearer. test_run_loops.py and the whole of tests/webui were run again on this one; the browser checks and the variants were run on 161590e4.

### What it does not cover

- A Step pressed during a run is marked until the next burst has run, which is a few hundredths of a second. It is hardly seen.
- With the key held, a register is marked against the state before one of the Steps that overlap, so what a few of them moved can be marked together. That was so before.
- Where the run's next burst is refused, what the Step moved stays marked: nothing else has moved.
- A Step pressed together with Reset or Load can lose its own mark, where its first state is the old program's. Where the old program has run only a few steps, such a Step can also leave a register marked that the Load moved, until the next Step. That was so before. OH-658's patch makes such a Step wait.

### To land it

1. Land what is under it: OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, OH-646, OH-649, OH-650, OH-652 and OH-656. The branch holds all of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-26 OH-536 does, lent by OH-161), then `tickets.py set OH-662 --touch webui/static/emulator.js tests/webui/test_run_loops.py`.
3. Cherry-pick the last commit of the local branch `oh-662-owner`, 457d7340, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

The other waiting patches may go in before or after it. Each was tried under this one, with test_run_loops.py and test_refused_state_load.py run on the result:

- No conflict, and both files pass: OH-657 (`oh-656-over-657`), OH-655 (`oh-655-over-650`), OH-653 and OH-659, with OH-652 and OH-656 over the last three, OH-455 (from `oh-455-over-547`), OH-471's part of emulator.js, and OH-591's patch.
- OH-658 conflicts, in `stepOnce` and in the probe of test_run_loops.py. The local branch `oh-662-over-658` has it settled, over `oh-658-over-656`, and both files pass. In `stepOnce`, `await replacing8086;` stays the first line, before the Step is counted. In the probe, a Load and a Reset set `steps` to 0 when they are answered and not when refused.
- OH-651 conflicts with OH-650 and OH-652 and not with this one. With that settled this one goes on, and both files pass.
- OH-664 conflicts in the probe of test_run_loops.py only. The local branch `oh-662-over-664` has it settled, over `oh-656-over-664`, and both files pass.
- OH-663 conflicts in `stepOnce` and in the probe. The local branch `oh-662-over-663` has it settled, over `oh-656-over-663`, by keeping both sides, and both files pass. In `stepOnce`, OH-663's wait stays the first line.
- OH-660 changes neither a line nor a test file that this one does, so the two were not run together. OH-661, OH-666 and OH-667 had no branch to try.

### The patch

```diff
diff --git a/tests/webui/test_run_loops.py b/tests/webui/test_run_loops.py
index e7dd8cfa..cc3e7a38 100644
--- a/tests/webui/test_run_loops.py
+++ b/tests/webui/test_run_loops.py
@@ -29,9 +29,11 @@ ENDS = ["Escape", "reset"]
 #: whether the page says a run is going, and the registers marked as moved. A
 #: move is a way to press Run, a button's id, a key, "address" for the memory
 #: panel's, whose change redraws the page, or "answer" or "refuse" for the burst
-#: that has been out longest. "hold" keeps the frames the page asks for from
-#: coming, and "frame" lets them come again. After "late" each state asked for is
-#: held as well, and "state" answers the one that has been out longest.
+#: that has been out longest, or "answer one" where that ran one instruction, and
+#: "refuse steps" for each Step sent in this move of the case. "hold" keeps the
+#: frames the page asks for from coming, and "frame" lets them come again. After
+#: "late" each state asked for is held as well, and "state" answers the one that
+#: has been out longest and "last" the newest.
 PROBE = r"""
 import { readFileSync } from "node:fs";
 import vm from "node:vm";
@@ -59,19 +61,25 @@ let keydown;
 const registers = Object.fromEntries(
   ["ax", "bx", "cx", "dx", "si", "di", "bp", "sp", "cs", "ds", "es", "ss",
    "ip", "flags"].map((name) => [name, 0]));
+let steps = 0;
+let refusing = false;
 const out = [];
 let held = null;
 let late = null;
 const routes = {
   "/api/samples": () => ({ samples: [
     { name: "a sample", hex: "40", watch: 512, listing: [] }] }),
-  "/api/load": () => ({}),
-  "/api/reset": () => ({}),
-  "/api/step": () => { registers.bx += 1; return {}; },
+  "/api/load": () => { registers.ax = registers.bx = steps = 0; return {}; },
+  "/api/reset": () => { registers.ax = registers.bx = steps = 0; return {}; },
+  "/api/step": () => {
+    if (refusing) throw new Error("refused");
+    registers.bx += 1; steps += 1; return {};
+  },
   "/api/run": () => new Promise((answer, refuse) => out.push({
-    answer() { registers.ax += 1; answer({ steps: 20000 }); }, refuse })),
+    answer(taken) { registers.ax += 1; steps += taken; answer({ steps: taken }); },
+    refuse })),
   "/api/state": () => {
-    const state = { status: "running", steps: 0, detail: "",
+    const state = { status: "running", steps, detail: "",
       registers: { ...registers }, flags: {}, disassembly: [],
       memory: { address: 512, bytes: [] } };
     return late ? new Promise((answer) => late.push(() => answer(state))) : state;
@@ -96,12 +104,15 @@ const quiet = async () => {
   for (let i = 0; i < 9; i++) await new Promise((resolve) => setImmediate(resolve));
 };
 const move = (name) => {
-  if (name === "answer") out.shift().answer();
+  if (name === "answer") out.shift().answer(20000);
+  else if (name === "answer one") out.shift().answer(1);
+  else if (name === "refuse steps") refusing = true;
   else if (name === "refuse") out.shift().refuse(new Error("refused"));
   else if (name === "hold") held = [];
   else if (name === "frame") { held.forEach(setImmediate); held = null; }
   else if (name === "late") late = [];
   else if (name === "state") late.shift()();
+  else if (name === "last") late.pop()();
   else if (name === "click") $("run").click();
   else if (["stop", "reset", "load", "step"].includes(name)) $(name).click();
   else if (name === "address") { $("at").value = "512"; $("at").handlers.change(); }
@@ -114,6 +125,7 @@ const seen = [];
 for (const step of JSON.parse(MOVES)) {
   step.forEach(move);
   await quiet();
+  refusing = false;
   seen.push([out.length, !$("stop").disabled, $("registers").children
     .filter((cell) => cell.classes.includes("moved"))
     .map((cell) => cell.children[0].textContent)]);
@@ -196,3 +208,75 @@ def test_a_step_after_a_run_marks_what_it_moved(tmp_path):
         marks = [marked for *_, marked in seen]
         assert marks[:4] == [[], [], ["bx"], ["bx"]], (drop, seen)
         assert marks[-1] == [], (drop, seen)
+
+
+def test_a_run_of_one_instruction_after_a_reset_or_a_load_marks_nothing(tmp_path):
+    """The count is one more than before the Step, but Reset or Load came between."""
+    for start in ("reset", "load"):
+        seen = play(tmp_path, ["step"], [start], ["click"], ["answer one"])
+        assert [marks for *_, marks in seen] == [["bx"], [], [], []], (start, seen)
+
+
+def test_a_step_during_a_run_is_marked_until_the_next_burst_has_run(tmp_path):
+    """The Step's own redraw marks what it moved. A burst moves more, so once it has
+    run nothing is marked, in the run or after it (OH-662), until the next Step."""
+    for press in PRESSES:
+        for rest, marked in (
+                ([["answer"], ["answer"], ["Escape", "answer"], ["address"]], [[]] * 4),
+                ([["Escape"], ["answer"], ["address"]], [["bx"], [], []]),
+                ([["refuse"], ["address"]], [["bx"], ["bx"]])):  # it moved nothing
+            seen = play(tmp_path, [press], ["answer"], ["step"], *rest, ["step"])
+            assert [marks for *_, marks in seen] == (
+                [[], [], ["bx"], *marked, ["bx"]]), (press, rest, seen)
+
+
+def test_a_step_whose_first_state_comes_after_a_burst_marks_nothing(tmp_path):
+    """Two answers of the server can overtake each other, so the state a Step asked
+    for before a burst can come once the burst has been answered (OH-662)."""
+    for press in PRESSES:
+        seen = play(tmp_path, [press], ["answer"], ["late", "step"], ["Escape", "answer"],
+                    *[["state"]] * 4, ["address"], ["state"], ["step"], *[["state"]] * 2)
+        assert [marks for *_, marks in seen] == [[]] * 12 + [["bx"]], (press, seen)
+
+
+def test_a_state_older_than_the_last_step_is_not_marked(tmp_path):
+    """One asked for before a burst, or before the run was over, and answered after
+    the Step's first state; and the new program's, where Reset came before the Step
+    but the Step's first state is the old program's (OH-662)."""
+    for press in PRESSES:
+        seen = play(tmp_path, [press], ["late", "address"], ["answer"], ["step"],
+                    ["last"], ["state"])
+        assert [marks for *_, marks in seen] == [[]] * 6, (press, seen)
+        for start in ("reset", "load"):
+            seen = play(tmp_path, [press], ["Escape", "answer"], ["late", "step", start],
+                        *[["state"]] * 3, ["address"], ["state"])
+            assert not any("ax" in marks for *_, marks in seen), (press, start, seen)
+
+
+def test_a_run_marks_nothing_from_its_start(tmp_path):
+    """Even before its first burst has run: Run drops what the Step kept."""
+    for press in PRESSES:
+        seen = play(tmp_path, ["step"], [press], ["address"])
+        assert [marks for *_, marks in seen] == [["bx"], ["bx"], []], (press, seen)
+
+
+def test_steps_pressed_faster_than_they_are_answered_leave_a_mark(tmp_path):
+    """As with the key held: all three ask for their state before any has stepped.
+    Once they have been answered, a run marks nothing (OH-662)."""
+    seen = play(tmp_path, ["late", "s", "s", "s"], *[["state"]] * 6, ["address"], ["state"])
+    assert seen[-1][2] == ["bx"], seen
+    seen = play(tmp_path, ["late", "s"], ["s"], ["s"], *[["last"]] * 3, *[["state"]] * 3)
+    assert seen[-1][2] == ["bx"], seen  # the first pressed is answered last
+
+
+def test_a_step_that_is_only_being_drawn_is_no_longer_out(tmp_path):
+    """Or a run of one instruction would pass for it, too."""
+    seen = play(tmp_path, ["click"], ["late", "s"], ["state"], ["s"], ["last"],
+                ["answer one"], *[["state"]] * 3)
+    assert seen[-1][2] == [], seen
+
+
+def test_a_refused_step_is_no_longer_out(tmp_path):
+    """Or a run of one instruction after a later Step would pass for that Step's."""
+    seen = play(tmp_path, ["refuse steps", "s"], ["click"], ["s"], ["answer one"])
+    assert [marks for *_, marks in seen] == [[], [], ["bx"], []], seen
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 0c13602d..48763d0a 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -71,18 +71,24 @@ const REGISTER_ORDER = [
   "ip", "flags",
 ];
 
-/** The registers before the last Step, which those it moved are marked against.
+/** The state before the last Step, which the registers it moved are marked against.
  *  Run, Reset and Load clear it, and only a Step sets it: the last redraw of an
  *  ended run, or of a Reset or a Load, can come after Run was pressed, and what it
  *  kept would mark registers for the whole of the new run (OH-656). */
 let previous = null;
 
-function renderRegisters(registers) {
+/** Marks what moved only in a state with a count of steps that Steps alone can have
+ *  reached from `previous`.
+ *  A Step can be pressed during a run, and its first state can be answered after that
+ *  of a later burst, or before an older redraw's, so clearing `previous` with each
+ *  burst is not enough (OH-662). */
+function renderRegisters({ registers, steps }) {
   const host = $("registers");
+  const stepped = previous && steps >= previous.steps && steps <= previous.upTo;
   host.replaceChildren(...REGISTER_ORDER.map((name) => {
     const cell = document.createElement("div");
     cell.className = "reg";
-    if (previous && previous[name] !== registers[name]) cell.classList.add("moved");
+    if (stepped && previous.registers[name] !== registers[name]) cell.classList.add("moved");
     const label = document.createElement("span");
     label.className = "name";
     label.textContent = name;
@@ -257,7 +263,7 @@ async function refresh() {
   drawn = question;
   latest = state;
   const said = $("detail").textContent;
-  renderRegisters(state.registers);
+  renderRegisters(state);
   renderFlags(state.flags);
   renderListing(state.disassembly);
   renderMemory(state.memory);
@@ -280,9 +286,21 @@ function press8086(work) {
   return done;
 }
 
+/** With the key held, Steps overlap. After the state a Step asks for first, the
+ *  server can still run that Step, those unanswered when it was pressed, and those
+ *  pressed before that state came. `upTo` allows for them all. */
+let stepsPressed = 0, stepsAnswered = 0;
+
 async function stepOnce() {
-  previous = (await api("/api/state?at=0&len=1")).registers;
-  await api("/api/step", {});
+  const answered = stepsAnswered;
+  stepsPressed += 1;
+  try {
+    const { registers, steps } = await api("/api/state?at=0&len=1");
+    previous = { registers, steps, upTo: steps + stepsPressed - answered };
+    await api("/api/step", {});
+  } finally {
+    stepsAnswered += 1;
+  }
   await refresh();
 }
 
```

**Note 2026-12-26:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-662-owner`, commit 457d7340, files webui/static/emulator.js and tests/webui/test_run_loops.py. It goes in after OH-656. Nothing is left to do here until that file is free; then follow "To land it". Found on the way and filed as OH-665: each answer of the emulator server after a connection's first takes 41 ms.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-656 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-656 to be done, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims webui/static/emulator.js.
