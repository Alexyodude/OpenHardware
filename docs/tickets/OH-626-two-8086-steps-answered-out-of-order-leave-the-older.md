---
id: OH-626
title: Two 8086 Steps answered out of order leave the older state drawn
status: blocked
priority: P2
owner: worker/oh-626
created: '2026-12-25'
---

Raised by OH-624's reviewer by reading, and then run on 2026-12-25 in the probe of tests/webui/test_refused_state_load.py, which runs the page's own webui/static/emulator.js against a fake server. It is the same with and without OH-624's fix.

Press the 8086's Step, and press it again while the first press waits for its /api/state. When the second state arrives first and the first one last, the page draws the second and then the first over it: the probe showed 4 steps, then 2 steps with the older registers. The panes then show a state the 8086 has already left, until the next redraw. The Address box and the end of a run ask through the same refresh, so by reading they can do the same.

refresh in emulator.js draws whatever answer arrives, and asks only whether the panes are the 8086's. Numbering each question and dropping an answer older than one already drawn would do.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-624, whose patch changes refresh. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses the 8086's Step twice with the first press's state held back, lets it go last, and finds the second's registers and count still drawn, and fails without the fix.

**Note 2026-12-25:** Handed back unstarted by a batch run: the fix needs webui/static/emulator.js, which OH-536 (in-progress) still claims, and it goes in after OH-624, which is blocked on the same ticket. No code or test was changed. Set to P2 as a skipped ticket; hand it out again once OH-536 is done and OH-624 has landed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-624's local branch oh-624-owner (2ef4fcbb), which waits for the same file.

## Milestones

- [x] 1. A test presses the 8086's Step twice with the first press's state held back, lets it go last, and finds the second's registers and count still drawn. It fails without the fix.
- [x] 2. The same holds for a new address typed while an older state is out, and a run whose own state is overtaken that way goes on to its end without an error.
- [x] 3. An older answer is still drawn when no later one has been, so a later question that is refused loses nothing.
- [x] 4. The whole of tests/webui passes over OH-624's nine patches on current master, or fails only where that fails without this change.
- [x] 5. An opus reviewer who did not write it approves the change.

## The fix

`refresh` in webui/static/emulator.js, the one redraw of the 8086's panes, now numbers each state it asks for and remembers the highest number it has drawn. An answer asked for before the one already drawn is not drawn. It is still returned, because a run reads from it whether the 8086 is still going.

### What was checked

- Three tests in tests/webui/test_refused_state_load.py, on a page for each of the two board Loads and Build. They hold the state a Step or a Run asks for, then Step again or type an address, let the held one go last, and read the registers, count, memory, status and buttons. Without the fix the first test fails (88 steps, then 87 drawn over it) and the other two pass, as they guard what the fix must not break.
- Six single changes to the fix, each caught: no drop, returning null for a dropped answer, never recording what was drawn, drawing only the newest asked for, the comparison turned round, and recording before the answer is in.
- The whole of tests/webui in the copy, over OH-624's nine patches on master at ac50e6c3, run in four parts: 1140 passed, 353 skipped, 9 expected failures, none failed. check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. check_layering, check_board_contract and check_part_schemas were SKIPPED, as there was no PICSimLab source.
- An opus reviewer who did not write it approved it. They let answers go in random order for 1500 runs, once with refusals and once without: an older state was drawn over a newer one 2114 and 1131 times before the fix and never after it. They asked for two clearer comments and a tidier test, which were made after the approval; the tests above were run again after that.
- OH-455's two commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch each go on over it without conflict. With OH-455 on, three tests in test_board_reset.py fail, and they fail the same without this change: `#board-base` is now inside a closed `<details class="compiled">` (OH-590), and they pass once the test opens it. OH-455 needs that when it lands.

It was not tried in a real browser.

### What it does not cover

An older question that is refused after a newer one was drawn still writes its error and ends a run, and an older answer still clears a newer refusal's message. It was so before, and is OH-642.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596 and OH-624, in that order; this patch sits on top of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-626 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-626-owner`, 42bdeff1, or take the patch out of this file and `git apply --3way` it. That branch holds the nine earlier patches too, on master at ac50e6c3.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index 299d26d2..65309c29 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -5,7 +5,8 @@
 # and a Step still out when a button is pressed lands before it (OH-557). Stop
 # pressed once a Step or the 8086's Load has stopped the clock is Stop (OH-595).
 # The 8086's Load pressed while a board's is out keeps the panes (OH-596), and
-# a board's pressed while the 8086's is out keeps them too (OH-624).
+# a board's pressed while the 8086's is out keeps them too (OH-624). An older
+# answer about the 8086 is not drawn over a newer one (OH-626).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -91,6 +92,10 @@ GIVES_WAY = [["board-step"], ["board-go", "board-step"],
 #: And with the 8086's Load held, or its state, press the button, let it finish,
 #: and let the 8086's go; and with that Load held, press Run on the new board
 #: first, have the button's load refused, and hold the page's own load instead.
+#:
+#: And with the 8086 loaded, hold the state a Step asks for, then Step again, or
+#: type an address, or type one whose state is refused, and let the first go. Then
+#: hold a Run's state, type an address, let it go, and let the run end.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -147,6 +152,12 @@ let refuseStep = false;
 let sampleHeld = null;
 let sampleStateHeld = null;
 let refuseSample = false;
+let refuseSampleState = false;
+let sampleOver = false;
+/** How many Steps and bursts of a Run the 8086 has been asked for. */
+let sampleSteps = 0;
+/** The first byte of each 8086 state asked for to be drawn. */
+const askedAt = [];
 /** What holds the next Step, its `run` or its `state`, or a load's `state`. */
 const stepHeld = {};
 const through = async (half) => {
@@ -220,10 +231,23 @@ globalThis.fetch = async (url, options = {}) => {
     return refused ? says400("sample refused") : says200({});
   }
   if (url.startsWith("/api/state?")) {
+    const asked = new URL(url, "http://page").searchParams;
+    const at = Number(asked.get("at"));
+    // As the 8086 is now, and not as it is once the answer is let go.
+    const answer = refuseSampleState ? says400("state refused") : says200({
+      registers: Object.fromEntries(
+        vm.runInContext("REGISTER_ORDER", page).map((name) => [name, 0x86 + sampleSteps])),
+      flags: {}, disassembly: [], memory: { address: at, bytes: [0] },
+      status: sampleOver ? "halted" : "running", steps: 86 + sampleSteps });
+    // A Step asks for one byte first, for the registers it moves from.
+    if (asked.get("len") === "1") return answer;
+    askedAt.push(at);
     await sampleStateHeld?.shut;
-    return says200({ registers: Object.fromEntries(
-      vm.runInContext("REGISTER_ORDER", page).map((name) => [name, 0x86])), flags: {},
-      disassembly: [], memory: { address: 0, bytes: [] }, status: "running", steps: 86 });
+    return answer;
+  }
+  if (url === "/api/step" || url === "/api/run") {
+    sampleSteps += 1;
+    return says200({ steps: 1 });
   }
   if (url === "/api/board/state?words=0x2") {
     return says200({ ...state(), words: [{ address: 2, value: session }] });
@@ -249,6 +273,7 @@ await load("board3d-panel.js");
 window.BoardClock = await load("clock.js");
 const page = vm.createContext({
   document, window, fetch, console, setTimeout, performance,
+  requestAnimationFrame: (then) => setTimeout(then, 1),
   FileReader: class {
     readAsDataURL() { this.result = "data:;base64,AAAA"; this.onload(); }
   },
@@ -581,6 +606,51 @@ vm.runInContext("loadSelected()", page);
 await press("again");
 sample.open();
 await landed("board over the page's own 8086", null);
+sampleHeld = null;
+/** What the 8086's panes show, and what the page said of an error. */
+const shown = () => ({ registers: text($("registers")), count: $("counter").textContent,
+                       memory: text($("hexdump")), detail: $("detail").textContent,
+                       status: $("status").textContent,
+                       toolbar: ["step", "run", "stop"].map((id) => $(id).disabled) });
+/** Press `id` on the 8086 and wait until the state it draws from is held. */
+const holdState = async (id) => {
+  const before = askedAt.length;
+  const held = sampleStateHeld = gate();
+  tap(id);
+  await until(() => askedAt.length > before);
+  sampleStateHeld = null;
+  return held;
+};
+const typeAddress = (at) => {
+  $("at").value = at;
+  $("at").handlers.change();
+};
+for (const [name, then] of [["step", () => tap("step")],
+                            ["address", () => typeAddress("0x300")],
+                            ["refused address", () => {
+                              refuseSampleState = true;
+                              typeAddress("0x300");
+                            }]]) {
+  await tap("load");
+  const held = await holdState("step");
+  then();
+  await quiet();
+  refuseSampleState = false;
+  const before = shown();
+  held.open();
+  await quiet();
+  after[`8086 step, then ${name}`] = { before, after: shown(), steps: 86 + sampleSteps };
+}
+await tap("load");
+const heldRun = await holdState("run");
+typeAddress("0x300");
+await quiet();
+heldRun.open();
+await quiet();
+const during8086 = shown();
+sampleOver = true;
+await quiet();
+after["8086 run, then address"] = { during: during8086, after: shown(), steps: 86 + sampleSteps };
 console.log(JSON.stringify(after));
 """
 
@@ -869,3 +939,36 @@ def test_a_refused_board_load_leaves_the_panes_to_the_8086_load_before_it(seen):
         assert told["machine"] == "i8086", (button, told)
         assert told["registers"].startswith("ax0086"), (button, told)
         assert told["count"] == "86 steps", (button, told)
+
+
+def test_an_older_8086_state_is_not_drawn_over_a_newer_one(seen):
+    """Before OH-626 the answer that came last was drawn, so two Steps answered
+    out of order left the first one's registers and count up."""
+    for button, *_ in LOADS:
+        for then in ("step", "address"):
+            told = seen[button][f"8086 step, then {then}"]
+            assert told["after"] == told["before"], (button, then, told)
+            assert told["after"]["count"] == f"{told['steps']} steps", (button, then, told)
+            assert f"ax{told['steps'] + 0x86 - 86:04x}" in told["after"]["registers"], (
+                button, then, told)
+        told = seen[button]["8086 step, then address"]["after"]
+        assert told["memory"].startswith("00300"), (button, told)
+
+
+def test_an_8086_state_is_drawn_when_the_newer_one_was_refused(seen):
+    for button, *_ in LOADS:
+        told = seen[button]["8086 step, then refused address"]
+        assert told["before"]["count"] != told["after"]["count"], (button, told)
+        assert told["after"]["count"] == f"{told['steps']} steps", (button, told)
+
+
+def test_an_8086_run_goes_on_past_a_state_it_did_not_draw(seen):
+    """The run asks `refresh` whether the 8086 still runs, drawn or not."""
+    for button, *_ in LOADS:
+        told = seen[button]["8086 run, then address"]
+        assert told["during"]["toolbar"] == [False, True, False], (button, told)
+        end = told["after"]
+        assert end["count"] == f"{told['steps']} steps", (button, told)
+        assert (end["status"], end["detail"]) == ("halted", ""), (button, told)
+        assert end["toolbar"] == [True, True, True], (button, told)
+        assert end["memory"].startswith("00300"), (button, told)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 5df6859e..e7c1f223 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -213,6 +213,13 @@ let watching = 0x0200;
 //: is. It changes only through `showMachine`.
 let panes = "i8086";
 
+/** Every 8086 state asked for to be drawn is numbered in turn, and `drawn` is
+ *  the latest asked for of those that have been. The answers can come in any
+ *  order, and one asked for before what is drawn may be a state the 8086 has
+ *  left, or of an address no longer watched (OH-626). */
+let asked = 0;
+let drawn = 0;
+
 async function refresh(rememberPrevious = true) {
   // The 8086's redraw, and it refuses while a board owns the panes: a run
   // burst that was in flight when the board loaded would otherwise land its
@@ -220,9 +227,13 @@ async function refresh(rememberPrevious = true) {
   // leaves "i8086" only through `showMachine`, which also stops the run
   // loop, so `runContinuously` never dereferences the null this returns.
   if (panes !== "i8086") return null;
+  const question = ++asked;
   const state = await api(`/api/state?at=${watching}&len=256`);
   // And a board can have been drawn while the answer was on its way (OH-624).
   if (panes !== "i8086") return null;
+  // Not drawn, but still answered: `runContinuously` reads its status.
+  if (question < drawn) return state;
+  drawn = question;
   renderRegisters(state.registers);
   renderFlags(state.flags);
   renderListing(state.disassembly);
```

**Note 2026-12-25:** Blocked on OH-536, which holds webui/static/emulator.js, and on the nine patches before this one, OH-503 to OH-624. The fix is written, tested and approved: local branch `oh-626-owner`, commit 42bdeff1, files webui/static/emulator.js and tests/webui/test_refused_state_load.py. The patch is above.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-624 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
